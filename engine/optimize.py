"""Rolling day-ahead CP-SAT elective scheduling and stochastic execution in SimPy.
Synthetic V3 only. No clinical scheduling use."""
from __future__ import annotations
import argparse, json, math, hashlib
from collections import defaultdict
from pathlib import Path
import pandas as pd
from ortools.sat.python import cp_model
from simulate import InputData, Model, planned
from compare import PolicyModel, SCENARIOS, ci

STEP=15
SHIFT=36  # 9h
def ceilslot(x): return max(1,math.ceil(x/STEP))

def compatible(kind,pools,flex):
    result=[kind] if pools.get(kind,0) else []
    if flex and kind=='standard':
        result += [k for k in ('robot','hybride') if pools.get(k,0)]
    return result

def expected_pacu(data,c):
    if c['destination_postop']!='SSPI': return 0
    if str(c['source_sspi']).startswith('HUG'):
        # Truncated lognormal mean, same upper bound as Monte Carlo model.
        mu=math.log(135); sig=math.log(194/95)/(2*.6744897501960817)
        phi=lambda x:(1+math.erf(x/math.sqrt(2)))/2
        return math.exp(mu+sig*sig/2)*phi((math.log(360)-mu-sig*sig)/sig)/phi((math.log(360)-mu)/sig)
    return data.params[c['specialite']]['mediane_sspi_min']*math.exp(.48**2/2)

def jobs_from(data,cases,now,pools,flex):
    jobs=[]
    for c in cases:
        kinds=compatible(c['type_salle_requis'],pools,flex)
        if not kinds: continue
        def value(key,fallback): return c[key] if pd.notna(c[key]) else fallback
        total=ceilslot(planned(c))
        before=ceilslot(planned(c)-value('duree_rotation_prevue_min',20))
        # Priority weight balances throughput and age; not a hard maximum delay.
        age=max(0,(now-c['arrival'])//1440)
        jobs.append(dict(id=c['intervention_id'],kinds=kinds,d=total,offset=before,
                         pacu=ceilslot(expected_pacu(data,c)) if c['destination_postop']=='SSPI' else 0,
                         weight=100+min(age,180)*2,age=age))
    return jobs

def starts(job,reserve):
    d=job['d']
    if d>SHIFT:
        return [0] if d<=SHIFT+8 else [] # long-case exception, <=2h planned extension
    # Reserve is a planning buffer near the end of the vacation, not staff capacity.
    # Allow long cases <=shift to start at opening when buffer would exclude them.
    return range(max(0,SHIFT-reserve-d)+1) if d<=SHIFT else []

def greedy(jobs,pools,pacu_cap,reserve):
    roomload={k:[0]* (SHIFT+8) for k in pools}
    pacuload=[0]*(SHIFT+8+32)
    result=[]
    for j in sorted(jobs,key=lambda x:(-x['weight'],x['d'],x['id'])):
        for k in j['kinds']:
            found=False
            for s in starts(j,reserve):
                if s+j['offset']+j['pacu']>len(pacuload): continue
                if max(roomload[k][s:s+j['d']],default=0)>=pools[k]: continue
                v=s+j['offset']
                if j['pacu'] and max(pacuload[v:v+j['pacu']],default=0)>=pacu_cap: continue
                for a in range(s,s+j['d']): roomload[k][a]+=1
                for a in range(v,v+j['pacu']): pacuload[a]+=1
                result.append((j['id'],k,s));found=True;break
            if found: break
    return result

def check_plan(jobs,plan,pools,pacu_cap,reserve):
    lookup={j['id']:j for j in jobs}
    assert len({i for i,k,s in plan})==len(plan)
    rr=defaultdict(int);pp=defaultdict(int)
    for i,k,s in plan:
        j=lookup[i];assert k in j['kinds'] and s in starts(j,reserve)
        for t in range(s,s+j['d']): rr[k,t]+=1;assert rr[k,t]<=pools[k]
        for t in range(s+j['offset'],s+j['offset']+j['pacu']):
            pp[t]+=1;assert pp[t]<=pacu_cap

def solve_day(jobs,pools,pacu_cap,reserve=2,solver_seconds=.5):
    jobs=[j for j in jobs if starts(j,reserve)]
    initial=greedy(jobs,pools,pacu_cap,reserve)
    lookup={j['id']:j for j in jobs}
    score=lambda plan:sum(1000*lookup[i]['weight']-s for i,k,s in plan)
    if not jobs: return [],dict(status='EMPTY',objective=0,bound=None,greedy_objective=0)
    model=cp_model.CpModel()
    iv=defaultdict(list);pacu_iv=[];vars={};terms=[]
    hints={i:(k,s) for i,k,s in initial}
    for j in jobs:
        i=j['id'];d=j['d']
        latest=max(starts(j,reserve))
        st=model.new_int_var(0,latest,'s_'+i)
        active=model.new_bool_var('chosen_'+i)
        choices={}
        for k in j['kinds']:
            a=model.new_bool_var('x_'+i+'_'+k)
            it=model.new_optional_fixed_size_interval_var(st,d,a,'or_'+i+'_'+k)
            iv[k].append(it);choices[k]=a
            model.add_hint(a,int(i in hints and hints[i][0]==k))
        model.add(sum(choices.values())==active)
        model.add(st==0).only_enforce_if(active.Not())
        if j['pacu']:
            p=model.new_optional_fixed_size_interval_var(st+j['offset'],j['pacu'],active,'pacu_'+i)
            pacu_iv.append(p)
        terms.extend([1000*j['weight']*active,-st])
        
        model.add_hint(active,int(i in hints))
        model.add_hint(st,hints[i][1] if i in hints else 0)
        vars[i]=(st,active,choices)
    for k,intervals in iv.items(): model.add_cumulative(intervals,[1]*len(intervals),pools[k])
    if pacu_iv: model.add_cumulative(pacu_iv,[1]*len(pacu_iv),pacu_cap)
    model.maximize(sum(terms))
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=solver_seconds
    solver.parameters.num_search_workers=1
    solver.parameters.random_seed=42
    status=solver.solve(model)
    if status==cp_model.MODEL_INVALID or status==cp_model.INFEASIBLE:
        raise RuntimeError(f'Unexpected model status: {solver.status_name(status)}')
    chosen=initial; label='FALLBACK_GREEDY'
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        result=[(i,k,solver.value(st)) for i,(st,a,opts) in vars.items()
                for k,v in opts.items() if solver.value(v)]
        if score(result)>=score(initial):
            chosen=result;label=solver.status_name(status)
    check_plan(jobs,chosen,pools,pacu_cap,reserve)
    return chosen,dict(status=label,solver_status=solver.status_name(status),
        objective=score(chosen),bound=float(solver.best_objective_bound) if status in (cp_model.OPTIMAL,cp_model.FEASIBLE) else None,
        greedy_objective=score(initial),wall_seconds=solver.wall_time)

class OptimizedModel(Model):
    def __init__(self,*args,flex=True,reserve=2,solver_seconds=.5,candidate_per_room=8,**kwargs):
        super().__init__(*args,**kwargs)
        self.flex=flex;self.reserve=reserve;self.solver_seconds=solver_seconds
        self.candidate_per_room=candidate_per_room
        self.bookings=defaultdict(list)
        self.plan_rows=[];self.solve_rows=[]
        self.started_planned=0; self.cross=0
        self.planning_day=-1

    def trace(self,c,event,room=None): pass

    def wake_at(self,when):
        yield self.env.timeout(max(0,when-self.env.now))
        self.dispatch()

    def planner(self):
        for day in range(self.horizon//1440):
            when=day*1440+480
            yield self.env.timeout(when-self.env.now)
            yield self.env.timeout(0) # collect simultaneous arrivals and room openings
            self.planning_day=day
            self.bookings.clear()
            for zone in self.pacu:
                # only full common daily mixed windows; fail explicitly if V3 calendar changes
                pools=defaultdict(int)
                for room in self.rooms:
                    if room.zone!=zone or room.dedicated or room.current is None: continue
                    if room.current!=(when,when+SHIFT*STEP): raise ValueError('Optimizer requires common 08-17 mixed windows')
                    pools[room.kind]+=1
                if not pools: continue
                candidates=[]
                # oldest bounded candidate pool, separately by equipment
                for kind in ('standard','robot','hybride'):
                    n=sum(pools[k] for k in compatible(kind,pools,self.flex and zone=='adulte'))
                    if n:
                        from itertools import islice
                        candidates.extend(islice(self.queues[(zone,kind,0)],self.candidate_per_room*n))
                jobs=jobs_from(self.data,candidates,when,pools,self.flex and zone=='adulte')
                # Only a forecast of elective SSPI overlap, not a guarantee of actual capacity.
                beds=max(1,self.pacu[zone].capacity-(2 if zone=='adulte' else 1))
                plan,info=solve_day(jobs,pools,beds,self.reserve,self.solver_seconds)
                self.solve_rows.append(dict(day=day+1,zone=zone,candidates=len(jobs),selected=len(plan),**info))
                byid={c['intervention_id']:c for c in candidates}
                for cid,k,s in plan:
                    c=byid[cid]
                    rec=dict(jour=day+1,zone=zone,equipement=k,intervention_id=cid,
                             debut_prevu=when+s*STEP,duree_prevue_min=ceilslot(planned(c))*STEP,demarre=False)
                    self.plan_rows.append(rec)
                    self.bookings[zone,k].append((when+s*STEP,c,rec))
                    if s: self.env.process(self.wake_at(when+s*STEP))
                for k in pools: self.bookings[zone,k].sort(key=lambda row:(row[0],row[1]['arrival'],row[1]['intervention_id']))
            self.dispatch()

    def dispatch_after_batch(self):
        yield self.env.timeout(0)
        self.dispatch_pending=False
        now=self.env.now
        for room in self.rooms:
            if room.busy or room.current is None: continue
            a,b=room.current
            if not a<=now<b: continue
            kinds=[room.kind]
            if self.flex and not room.dedicated and room.zone=='adulte' and room.kind in ('robot','hybride'):
                kinds.append('standard')
            c=None
            for kind in kinds:
                q=self.queues[(room.zone,kind,1)]
                if q: c=q.popleft();break
            if c is None and not room.dedicated and self.planning_day==now//1440:
                records=self.bookings[(room.zone,room.kind)]
                # Plan order is respected: blocked head waits until next available room/day.
                if records and records[0][0]<=now:
                    _,candidate,rec=records[0]
                    e=planned(candidate)
                    if e<=b-now or (room.first and now==a and e>b-a):
                        records.pop(0)
                        q=self.queues[(candidate['zone'],candidate['type_salle_requis'],0)]
                        q.remove(candidate)
                        c=candidate
                        self.started_planned+=1
                        rec['demarre']=True
                        rec['debut_reel']=now
            if c is None: continue
            if c['type_salle_requis']!=room.kind: self.cross+=1
            room.busy=True;room.first=False
            self.env.process(self.operate(c,room))

    def run(self):
        self.env.process(self.planner())
        return super().run()

    def results(self):
        stats,cases,rooms,pacu,events=super().results()
        stats.update(affectations_planifiees=len(self.plan_rows),affectations_demarre_jour=self.started_planned,
             cas_standard_en_salle_specialisee=self.cross,cp_appels=len(self.solve_rows),
             cp_optimal=sum(r['status']=='OPTIMAL' for r in self.solve_rows),
             cp_faisable=sum(r['status']=='FEASIBLE' for r in self.solve_rows),
             cp_repli=sum(r['status']=='FALLBACK_GREEDY' for r in self.solve_rows),
             cp_vides=sum(r['status']=='EMPTY' for r in self.solve_rows),
             attente_salle_borne_electif_p90_min=float(cases.loc[cases.urgence.eq(0),'attente_salle_borne_min'].quantile(.9)) if cases.urgence.eq(0).any() else None)
        assert self.started_planned==int((cases.debut_salle.notna()&cases.urgence.eq(0)).sum())
        return stats,cases,rooms,pacu,events

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True,type=Path)
    p.add_argument('--days',type=int,default=30)
    p.add_argument('--replications',type=int,default=1)
    p.add_argument('--seed',type=int,default=20270101)
    p.add_argument('--solver-seconds',type=float,default=.5)
    p.add_argument('--reserve-min',type=int,default=30,choices=[0,15,30,45,60])
    p.add_argument('--strict',action='store_true',help='No specialist room flexibility; same assumption as S0')
    p.add_argument('--out',type=Path,default=Path('results/optimisation'))
    a=p.parse_args()
    if not 1<=a.days<=365 or a.replications<1 or a.solver_seconds<=0: p.error('invalid days, replication or time limit')
    data=InputData(a.data); a.out.mkdir(parents=True,exist_ok=True)
    metadata=dict(jours=a.days,n_replications=a.replications,seed=a.seed,flex=not a.strict,
        reserve_min=a.reserve_min,solver_seconds=a.solver_seconds,statut='en_cours',
        empreintes_donnees={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in
           [a.data/f'{n}.csv' for n in ('interventions','salles','vacations','capacites_sspi','parametres_specialites')]})
    (a.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
    rows=[]
    for i in range(a.replications):
        for name in ['S0','S3','OPT']:
            if name=='OPT':
                m=OptimizedModel(data,days=a.days,seed=a.seed+i,flex=not a.strict,reserve=a.reserve_min//STEP,
                                 solver_seconds=a.solver_seconds)
            else:
                opts={} if name=='S0' else SCENARIOS['S3_combine']
                m=PolicyModel(data,days=a.days,seed=a.seed+i,**opts)
            stats,cases,rooms,pacu,_=m.run()
            row=dict(scenario=name,replication=i+1,seed=a.seed+i,**{k:v for k,v in stats.items() if not isinstance(v,dict)})
            print(json.dumps(row,ensure_ascii=False),flush=True)
            rows.append(row);pd.DataFrame(rows).to_csv(a.out/'replications.csv',index=False)
            if i==0:
                for n,df in [('interventions',cases),('salles',rooms),('sspi',pacu)]:
                    df.to_csv(a.out/f'{name}_{n}.csv',index=False)
            if name=='OPT':
                pd.DataFrame(m.plan_rows).to_csv(a.out/f'OPT_plan_rep{i+1}.csv',index=False)
                pd.DataFrame(m.solve_rows).to_csv(a.out/f'OPT_solveurs_rep{i+1}.csv',index=False)
    df=pd.DataFrame(rows)
    metrics=['terminees','non_commencees','urgences_non_commencees','attente_urgences_p90_min',
             'attente_electif_p90_min','attente_salle_borne_electif_p90_min','occupation_vacations_pct',
             'heures_hors_vacation','minutes_blocage_sspi','cas_sspi_bloques']
    out=[]
    for ref in ('S0','S3'):
        for name in ('S3','OPT'):
            if name==ref:continue
            for k in metrics:
                diff=df[df.scenario==name].set_index('seed')[k]-df[df.scenario==ref].set_index('seed')[k]
                out.append(dict(reference=ref,scenario=name,indicateur=k,**ci(diff)))
    pd.DataFrame(out).to_csv(a.out/'differences_appariees_ic95.csv',index=False)
    metadata['statut']='termine';(a.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
if __name__=='__main__': main()
