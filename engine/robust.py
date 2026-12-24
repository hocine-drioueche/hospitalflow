"""Multi-criteria rolling CP-SAT scheduling for synthetic HospitalFlow V3."""
from __future__ import annotations
import argparse, json, math, hashlib
from collections import defaultdict
from itertools import islice
from pathlib import Path
import pandas as pd
from ortools.sat.python import cp_model
from simulate import InputData, planned
from compare import PolicyModel, SCENARIOS, ci
from optimize import OptimizedModel, jobs_from, compatible, starts, check_plan, greedy, SHIFT, STEP

CONFIGS={
    'S3': {},
    'OPT_V1': {},
    'R1_equilibre':dict(padding=.10,reserve=3,late_penalty=2000,peak_penalty=2500,swap_limit=3),
    'R2_prudence':dict(padding=.15,reserve=4,late_penalty=5000,peak_penalty=5000,swap_limit=3),
    'S3_SSPI_plus2': {},
}
METRICS=('terminees','non_commencees','urgences_non_commencees','attente_urgences_p90_min',
         'attente_electif_p90_min','attente_salle_borne_electif_p90_min','occupation_vacations_pct',
         'heures_hors_vacation','minutes_blocage_sspi','cas_sspi_bloques',
         'reports_electifs_au_jour_suivant')

def pad_jobs(jobs,padding):
    out=[]
    for j in jobs:
        x=dict(j); x['base_d']=j['d']
        # Never turn an ordinary case into a planned overtime exception.
        x['d']=min(SHIFT,math.ceil(j['d']*(1+padding))) if j['d']<=SHIFT else min(SHIFT+8,math.ceil(j['d']*(1+padding)))
        x['offset']=min(x['d'],math.ceil(j['offset']*(1+padding)))
        out.append(x)
    return out

def parts(jobs,plan,reserve,late_penalty,peak_penalty):
    lookup={j['id']:j for j in jobs};load=defaultdict(int)
    benefit=late=0
    for i,k,s in plan:
        j=lookup[i];benefit+=1000*j['weight']-s
        late+=max(0,s+j['d']-(SHIFT-reserve))
        for t in range(s+j['offset'],s+j['offset']+j['pacu']):load[t]+=1
    peak=max(load.values(),default=0)
    return dict(score=benefit-late_penalty*late-peak_penalty*peak,
                benefice=benefit,exposition_tardive_slots=late,pic_sspi_prevu=peak)

def solve_robust(jobs,pools,pacu_cap,reserve,late_penalty,peak_penalty,solver_seconds=.5):
    jobs=[j for j in jobs if starts(j,reserve)]
    initial=greedy(jobs,pools,pacu_cap,reserve)
    initial_score=parts(jobs,initial,reserve,late_penalty,peak_penalty)
    if not jobs:
        return [],dict(status='EMPTY',objective=0,bound=None,greedy_objective=0,**initial_score)
    model=cp_model.CpModel()
    iv=defaultdict(list);pacu_iv=[];variables={};terms=[]
    hints={i:(k,s) for i,k,s in initial}
    for j in jobs:
        i=j['id'];d=j['d']
        st=model.new_int_var(0,max(starts(j,reserve)),'s_'+i)
        active=model.new_bool_var('chosen_'+i)
        choice={}
        for k in j['kinds']:
            x=model.new_bool_var('x_'+i+'_'+k)
            iv[k].append(model.new_optional_fixed_size_interval_var(st,d,x,'or_'+i+'_'+k))
            choice[k]=x; model.add_hint(x,int(i in hints and hints[i][0]==k))
        model.add(sum(choice.values())==active)
        model.add(st==0).only_enforce_if(active.Not())
        late=model.new_int_var(0,SHIFT+8,'late_'+i)
        model.add(late>=st+d-(SHIFT-reserve)).only_enforce_if(active)
        model.add(late==0).only_enforce_if(active.Not())
        if j['pacu']:
            pacu_iv.append(model.new_optional_fixed_size_interval_var(st+j['offset'],j['pacu'],active,'pacu_'+i))
        terms.extend([1000*j['weight']*active,-st,-late_penalty*late])
        model.add_hint(st,hints[i][1] if i in hints else 0)
        model.add_hint(active,int(i in hints))
        model.add_hint(late,max(0,hints[i][1]+d-(SHIFT-reserve)) if i in hints else 0)
        variables[i]=(st,active,choice)
    for k,intervals in iv.items():model.add_cumulative(intervals,[1]*len(intervals),pools[k])
    peak=model.new_int_var(0,pacu_cap,'pacu_peak')
    if pacu_iv: model.add_cumulative(pacu_iv,[1]*len(pacu_iv),peak)
    else: model.add(peak==0)
    terms.append(-peak_penalty*peak)
    model.add_hint(peak,initial_score['pic_sspi_prevu'])
    model.maximize(sum(terms))
    solver=cp_model.CpSolver()
    solver.parameters.max_time_in_seconds=solver_seconds
    solver.parameters.num_search_workers=1
    solver.parameters.random_seed=42
    status=solver.solve(model)
    if status in (cp_model.MODEL_INVALID,cp_model.INFEASIBLE):
        raise RuntimeError(f'Unexpected model status: {solver.status_name(status)}')
    chosen=initial; label='FALLBACK_GREEDY'
    if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        result=[(i,k,solver.value(st)) for i,(st,a,opts) in variables.items()
                for k,v in opts.items() if solver.value(v)]
        if parts(jobs,result,reserve,late_penalty,peak_penalty)['score']>=initial_score['score']:
            chosen=result;label=solver.status_name(status)
    check_plan(jobs,chosen,pools,pacu_cap,reserve)
    actual=parts(jobs,chosen,reserve,late_penalty,peak_penalty)
    return chosen,dict(status=label,solver_status=solver.status_name(status),objective=actual['score'],
        bound=float(solver.best_objective_bound) if status in (cp_model.OPTIMAL,cp_model.FEASIBLE) else None,
        greedy_objective=initial_score['score'],wall_seconds=solver.wall_time,**actual)

class RobustModel(OptimizedModel):
    def __init__(self,*args,padding=.10,reserve=3,late_penalty=2000,peak_penalty=2500,swap_limit=3,**kwargs):
        super().__init__(*args,reserve=reserve,**kwargs)
        self.padding=padding;self.late_penalty=late_penalty;self.peak_penalty=peak_penalty
        self.swap_limit=swap_limit;self.swaps=0
        self.bypasses=defaultdict(int) # lifetime per case, including replanning

    def planner(self):
        for day in range(self.horizon//1440):
            when=day*1440+480
            yield self.env.timeout(when-self.env.now)
            yield self.env.timeout(0)
            self.planning_day=day;self.bookings.clear()
            for zone in self.pacu:
                pools=defaultdict(int)
                for room in self.rooms:
                    if room.zone!=zone or room.dedicated or room.current is None:continue
                    if room.current!=(when,when+SHIFT*STEP):raise ValueError('Common 08-17 mixed windows required')
                    pools[room.kind]+=1
                if not pools:continue
                candidates=[]
                for kind in ('standard','robot','hybride'):
                    n=sum(pools[k] for k in compatible(kind,pools,self.flex and zone=='adulte'))
                    if n:candidates.extend(islice(self.queues[(zone,kind,0)],self.candidate_per_room*n))
                jobs=pad_jobs(jobs_from(self.data,candidates,when,pools,self.flex and zone=='adulte'),self.padding)
                beds=max(1,self.pacu[zone].capacity-(2 if zone=='adulte' else 1))
                plan,info=solve_robust(jobs,pools,beds,self.reserve,self.late_penalty,self.peak_penalty,self.solver_seconds)
                self.solve_rows.append(dict(day=day+1,zone=zone,candidates=len(jobs),selected=len(plan),**info))
                byid={c['intervention_id']:c for c in candidates}; jj={j['id']:j for j in jobs}
                for cid,k,s in plan:
                    c=byid[cid];j=jj[cid]
                    rec=dict(jour=day+1,zone=zone,equipement=k,intervention_id=cid,
                        debut_prevu=when+s*STEP,duree_prevue_min=j['base_d']*STEP,
                        duree_protegee_min=j['d']*STEP,demarre=False)
                    self.plan_rows.append(rec)
                    self.bookings[zone,k].append((when+s*STEP,c,rec))
                    if s:self.env.process(self.wake_at(when+s*STEP))
                for k in pools:self.bookings[zone,k].sort(key=lambda row:(row[0],row[1]['arrival'],row[1]['intervention_id']))
            self.dispatch()

    def pick(self,records,room,now,a,b):
        # Only already released/reached bookings. At most first 12; each skipped
        # dossier can be bypassed 3 times (lifetime). No anticipation of actual durations.
        skipped=[]
        for ix,(release,c,rec) in enumerate(islice(records,12)):
            if release>now: break
            cid=c['intervention_id'];protected=rec['duree_protegee_min']
            fits=protected<=b-now or (room.first and now==a and planned(c)>b-a)
            if fits:
                records.pop(ix)
                for k in skipped:self.bypasses[k]+=1
                if ix:self.swaps+=1
                return c,rec
            if self.bypasses[cid]>=self.swap_limit:break
            skipped.append(cid)
        return None,None

    def dispatch_after_batch(self):
        yield self.env.timeout(0)
        self.dispatch_pending=False
        now=self.env.now
        for room in self.rooms:
            if room.busy or room.current is None:continue
            a,b=room.current
            if not a<=now<b:continue
            kinds=[room.kind]
            if self.flex and not room.dedicated and room.zone=='adulte' and room.kind in ('robot','hybride'):kinds.append('standard')
            c=None
            for kind in kinds:
                q=self.queues[(room.zone,kind,1)]
                if q:c=q.popleft();break
            if c is None and not room.dedicated and self.planning_day==now//1440:
                c,rec=self.pick(self.bookings[room.zone,room.kind],room,now,a,b)
                if c is not None:
                    self.queues[(c['zone'],c['type_salle_requis'],0)].remove(c)
                    self.started_planned+=1;rec['demarre']=True;rec['debut_reel']=now
            if c is None:continue
            if c['type_salle_requis']!=room.kind:self.cross+=1
            room.busy=True;room.first=False
            self.env.process(self.operate(c,room))

    def results(self):
        result=super().results()
        stats=result[0]
        stats.update(reordonnancements_plan=self.swaps,max_depassements_file=max(self.bypasses.values(),default=0))
        assert stats['max_depassements_file']<=self.swap_limit
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True,type=Path)
    p.add_argument('--days',type=int,default=30)
    p.add_argument('--replications',type=int,default=10)
    p.add_argument('--seed',type=int,default=20270101)
    p.add_argument('--solver-seconds',type=float,default=.5)
    p.add_argument('--scenarios',nargs='+',choices=list(CONFIGS),default=list(CONFIGS))
    p.add_argument('--out',type=Path,default=Path('results/robuste'))
    a=p.parse_args()
    if not 1<=a.days<=365 or a.replications<1 or a.solver_seconds<=0 or 'S3' not in a.scenarios or len(set(a.scenarios))!=len(a.scenarios):
        p.error('days 1..365, replications >=1, include S3 and no duplicate scenarios')
    data=InputData(a.data);a.out.mkdir(parents=True,exist_ok=True)
    metadata=dict(jours=a.days,n_replications=a.replications,seed=a.seed,solver_seconds=a.solver_seconds,
        scenarios={s:CONFIGS[s] for s in a.scenarios},statut='en_cours',
        empreintes_donnees={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in
           [a.data/f'{n}.csv' for n in ('interventions','salles','vacations','capacites_sspi','parametres_specialites')]})
    (a.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
    rows=[]
    for i in range(a.replications):
        for name in a.scenarios:
            if name in ('S3','S3_SSPI_plus2'):
                m=PolicyModel(data,days=a.days,seed=a.seed+i,**SCENARIOS['S3_combine'],
                              pacu_add=2 if name=='S3_SSPI_plus2' else 0)
            elif name=='OPT_V1':
                m=OptimizedModel(data,days=a.days,seed=a.seed+i,solver_seconds=a.solver_seconds)
            else:
                m=RobustModel(data,days=a.days,seed=a.seed+i,solver_seconds=a.solver_seconds,**CONFIGS[name])
            stats,cases,rooms,pacu,_=m.run()
            row=dict(scenario=name,replication=i+1,seed=a.seed+i,**{k:v for k,v in stats.items() if not isinstance(v,dict)})
            print(json.dumps(row,ensure_ascii=False),flush=True)
            rows.append(row);pd.DataFrame(rows).to_csv(a.out/'replications.csv',index=False)
            if i==0:
                for n,df in [('interventions',cases),('salles',rooms),('sspi',pacu)]:
                    df.to_csv(a.out/f'{name}_{n}.csv',index=False)
                if isinstance(m,OptimizedModel):
                    pd.DataFrame(m.plan_rows).to_csv(a.out/f'{name}_plan.csv',index=False)
                    pd.DataFrame(m.solve_rows).to_csv(a.out/f'{name}_solveurs.csv',index=False)
    df=pd.DataFrame(rows);summary=[];deltas=[]
    for name in a.scenarios:
        for k in METRICS:
            summary.append(dict(scenario=name,indicateur=k,**ci(df[df.scenario==name][k])))
            for ref in ('S3','OPT_V1'):
                if ref in a.scenarios and name!=ref:
                    diff=df[df.scenario==name].set_index('seed')[k]-df[df.scenario==ref].set_index('seed')[k]
                    deltas.append(dict(reference=ref,scenario=name,indicateur=k,**ci(diff)))
    pd.DataFrame(summary).to_csv(a.out/'synthese_ic95.csv',index=False)
    pd.DataFrame(deltas).to_csv(a.out/'differences_appariees_ic95.csv',index=False)
    # Descriptive Pareto screen on point means, not statistical dominance.
    objectives=['non_commencees','urgences_non_commencees','attente_urgences_p90_min',
                'heures_hors_vacation','minutes_blocage_sspi']
    means=df.groupby('scenario')[objectives].mean()
    flags=[]
    for name,row in means.iterrows():
        dominates=[]
        for other,value in means.iterrows():
            if name!=other and (value<=row).all() and (value<row).any():
                dominates.append(other)
        flags.append(dict(scenario=name,non_domine_point_estime=not dominates,
                          domine_par=';'.join(dominates),**row.to_dict()))
    pd.DataFrame(flags).to_csv(a.out/'pareto_descriptif.csv',index=False)
    metadata['statut']='termine';(a.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
if __name__=='__main__':main()
