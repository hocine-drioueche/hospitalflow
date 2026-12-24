"""Release experiments: explicit alternative assumptions and conservative residual-capacity planning.
Historical WSL campaigns are retained separately; new campaigns have full provenance.
"""
from __future__ import annotations
import argparse, copy, hashlib, json, math, sys, platform, random, time
from pathlib import Path
from collections import defaultdict
from itertools import islice
from importlib.metadata import version
import pandas as pd
from simulate import InputData, planned
from compare import PolicyModel, SCENARIOS
from optimize import OptimizedModel, jobs_from, compatible, starts, solve_day, greedy, check_plan, SHIFT, STEP
from robust import RobustModel, pad_jobs, solve_robust

ROOT=Path(__file__).resolve().parents[1]
def select_short(c,fraction):
    return c['specialite']=='ophtalmologie' and c['mode_sejour']=='ambulatoire' and random.Random('mix:'+c['intervention_id']).random()<fraction

class VariantData:
    def __init__(self, base, mix=0., demand=1., scale=1.):
        self.base=base; self.rooms=base.rooms; self.windows=base.windows; self.capacity=base.capacity; self.params=base.params
        self.mix=mix;self.scale=scale
        self.cases=[]
        for original in base.cases:
            c=dict(original)
            if demand<1 and random.Random('demand:'+c['intervention_id']).random()>=demand:continue
            if select_short(c,mix): c['duree_chirurgie_prevue_min']=10
            if c['source_durees_operatoires']=='hypothese_v1': c['duree_chirurgie_prevue_min']=max(1,round(c['duree_chirurgie_prevue_min']*scale))
            self.cases.append(c)
            if demand>1 and random.Random('demand:'+c['intervention_id']).random()<demand-1:
                self.cases.append(dict(c,intervention_id=c['intervention_id']+'-EXTRA',original_id=original['intervention_id']))
        self.cases.sort(key=lambda c:(c['arrival'],c['intervention_id']))
    def durations(self,c,seed,replay=False,short_opht=False):
        short=select_short(dict(c,intervention_id=c.get('original_id',c['intervention_id'])),self.mix)
        # input planned V1 already scaled: base conditional duration uses that scale
        return self.base.durations(c,seed,replay,short or short_opht)

class OnCallModel(PolicyModel):
    """One existing adult robot and one hybrid extend windows for urgent only.
    No extra physical room, staffing/availability hypothetical.
    """
    def __init__(self,*args,oncall=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.oncall_rooms=set()
        if oncall:
            for kind in ('robot','hybride'):
                r=next(r for r in self.rooms if r.zone=='adulte' and r.kind==kind)
                self.oncall_rooms.add(r.id)
                # Retain exact ordinary windows, add complementary time as urgent-only.
                r.windows=list(r.windows)
                extra=[]; prev=0
                for a,b in r.windows:
                    if a>=self.horizon:break
                    if prev<a:extra.append((prev,a))
                    prev=b
                if prev<self.horizon:extra.append((prev,self.horizon))
                self.regular={r.id:set(r.windows)} if not hasattr(self,'regular') else {**self.regular,r.id:set(r.windows)}
                r.windows=sorted(r.windows+extra)
    def calendar(self,room):
        if room.id not in self.oncall_rooms:
            yield from super().calendar(room);return
        for a,b in room.windows:
            if a>=self.horizon:break
            yield self.env.timeout(a-self.env.now)
            room.current=(a,b);room.first=True
            room.dedicated=(a,b) not in self.regular[room.id]
            self.dispatch()
            yield self.env.timeout(b-self.env.now)
            room.current=None

def residual(model,zone,when):
    # Conservative: remove busy rooms for whole daily plan, reserve occupants for whole
    # planning horizon (no access to future realized durations).
    pools=defaultdict(int); busy=0
    for r in model.rooms:
        if r.zone!=zone or r.dedicated or r.current is None:continue
        if r.current!=(when,when+SHIFT*STEP):raise ValueError('mixed window not supported')
        if r.busy:busy+=1;continue
        pools[r.kind]+=1
    capacity=model.pacu[zone].capacity
    occupied=model.pacu[zone].count
    reserve=2 if zone=='adulte' else 1
    return dict(pools),max(0,capacity-occupied-reserve),busy,occupied

class ReleaseOptimizer(RobustModel):
    def __init__(self,*args,policy='OPT_final',**kwargs):
        settings={'OPT_final':dict(padding=0,reserve=2,late_penalty=0,peak_penalty=0,swap_limit=0),
                  'R1_final':dict(padding=.10,reserve=3,late_penalty=2000,peak_penalty=2500,swap_limit=3),
                  'R2_final':dict(padding=.15,reserve=4,late_penalty=5000,peak_penalty=5000,swap_limit=3),
                  'GREEDY_final':dict(padding=0,reserve=2,late_penalty=0,peak_penalty=0,swap_limit=0)}
        super().__init__(*args,**settings[policy],**kwargs)
        self.policy=policy; self.ineligible=set();self.booked_ids=set()
    def planner(self):
        for day in range(self.horizon//1440):
            when=day*1440+480
            yield self.env.timeout(when-self.env.now);yield self.env.timeout(0)
            self.planning_day=day;self.bookings.clear()
            for zone in self.pacu:
                pools,beds,busy,occupied=residual(self,zone,when)
                if not pools:continue
                candidates=[]
                for kind in ('standard','robot','hybride'):
                    n=sum(pools[k] for k in compatible(kind,pools,self.flex and zone=='adulte'))
                    if n:candidates.extend(islice(self.queues[(zone,kind,0)],self.candidate_per_room*n))
                raw=jobs_from(self.data,candidates,when,pools,self.flex and zone=='adulte')
                self.ineligible.update(j['id'] for j in raw if not starts(j,self.reserve))
                jobs=pad_jobs([j for j in raw if starts(j,self.reserve)],self.padding)
                if self.policy=='GREEDY_final':
                    plan=greedy(jobs,pools,beds,self.reserve);check_plan(jobs,plan,pools,beds,self.reserve)
                    lookup={j['id']:j for j in jobs};score=sum(1000*lookup[i]['weight']-s for i,k,s in plan)
                    info=dict(status='GREEDY',objective=score,bound=None,greedy_objective=score,wall_seconds=0.)
                elif self.policy=='OPT_final':
                    plan,info=solve_day(jobs,pools,beds,self.reserve,self.solver_seconds)
                else:
                    plan,info=solve_robust(jobs,pools,beds,self.reserve,self.late_penalty,self.peak_penalty,self.solver_seconds)
                info['gap_relatif']=None if info.get('bound') is None or not info.get('objective') else max(0,(info['bound']-info['objective'])/abs(info['objective']))
                self.solve_rows.append(dict(day=day+1,zone=zone,candidates=len(jobs),selected=len(plan),salles_occupees_ouverture=busy,sspi_occupee_ouverture=occupied,sspi_residuelle_plan=beds,**info))
                byid={c['intervention_id']:c for c in candidates}; jj={j['id']:j for j in jobs}
                for cid,k,s in plan:
                    c=byid[cid];j=jj[cid];self.booked_ids.add(cid)
                    rec=dict(jour=day+1,zone=zone,equipement=k,intervention_id=cid,debut_prevu=when+s*STEP,duree_prevue_min=j['base_d']*STEP,duree_protegee_min=j['d']*STEP,demarre=False)
                    self.plan_rows.append(rec);self.bookings[zone,k].append((when+s*STEP,c,rec))
                    if s:self.env.process(self.wake_at(when+s*STEP))
                for k in pools:self.bookings[zone,k].sort(key=lambda row:(row[0],row[1]['arrival'],row[1]['intervention_id']))
            self.dispatch()
    def results(self):
        r=super().results()
        r[0]['candidats_ineligibles_duree']=len(self.ineligible)
        r[0]['dossiers_programmes_distincts']=len(self.booked_ids)
        r[0]['cp_glouton']=sum(x['status']=='GREEDY' for x in self.solve_rows)
        return r

def diagnostic(cases):
    u=cases[cases.urgence.eq(1)]
    rows=[]
    for (zone,kind),g in u.groupby(['zone','type_salle_requis']):
        wait=g.attente_salle_min.dropna();lower=g.attente_salle_borne_min
        rows.append(dict(zone=zone,equipement=kind,demandes=len(g),commencees=len(wait),non_commencees=int(g.debut_salle.isna().sum()),
             p90_min=wait.quantile(.9),p90_borne_min=lower.quantile(.9),max_borne_min=lower.max(),borne_plus_24h=int((lower>1440).sum()),borne_plus_48h=int((lower>2880).sum())))
    return rows

GROUPS={
'urgences':['S0','S0_astreinte'],
'sensibilites':['S3','M25','M50','M75','M100','D90','D110','SSPI_plus6','DureeV1_plus20'],
'optimisation':['S3','GREEDY_final','OPT_final','R1_final','R2_final','SSPI_plus6']}
def model_for(base,s,days,seed,seconds):
    data=base; kw=dict(days=days,seed=seed)
    if s.startswith('M') and s[1:].isdigit():data=VariantData(base,mix=int(s[1:])/100)
    if s in ('D90','D110'):data=VariantData(base,demand=int(s[1:])/100)
    if s=='DureeV1_plus20':data=VariantData(base,scale=1.2)
    if s in ('OPT_final','R1_final','R2_final','GREEDY_final'):return ReleaseOptimizer(data,policy=s,solver_seconds=seconds,**kw)
    return OnCallModel(data,oncall=s=='S0_astreinte',pacu_add=2 if s=='SSPI_plus6' else 0,**({} if s in ('S0','S0_astreinte') else SCENARIOS['S3_combine']),**kw)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--group',choices=GROUPS,required=True);p.add_argument('--data',type=Path,default=ROOT/'data_pipeline/data')
    p.add_argument('--days',type=int,default=30);p.add_argument('--replications',type=int,default=10);p.add_argument('--seed',type=int,default=20270101)
    p.add_argument('--solver-seconds',type=float,default=.05);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    if not 1<=a.days<=365 or a.replications<1 or a.solver_seconds<=0:p.error('invalid days, replications or solver limit')
    a.out.mkdir(parents=True,exist_ok=True)
    h=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
    files=[a.data/f'{n}.csv' for n in ('interventions','salles','vacations','capacites_sspi','parametres_specialites')]
    files.append(a.data.parent/'benchmark/raw/Surgical process data collection_Germany_2019.xlsx')
    meta=dict(jours=a.days,n_replications=a.replications,seeds=list(range(a.seed,a.seed+a.replications)),scenarios=GROUPS[a.group],
        group=a.group,solver_seconds=a.solver_seconds,statut='en_cours',python=platform.python_version(),versions={n:version(n) for n in ['pandas','simpy','ortools','scipy','openpyxl']},
        commande=sys.argv,empreintes_donnees={f.name:h(f) for f in files},empreintes_code={str(f.relative_to(ROOT)):h(f) for f in (ROOT/'engine').glob('*.py')})
    mp=a.out/'metadata.json';mp.write_text(json.dumps(meta,indent=2))
    base=InputData(a.data);rows=[];urg=[]
    for seed in meta['seeds']:
        for s in GROUPS[a.group]:
            m=model_for(base,s,a.days,seed,a.solver_seconds);st,c,r,p,_=m.run()
            row=dict(scenario=s,seed=seed,replication=seed-a.seed+1,jours=a.days,**{k:v for k,v in st.items() if not isinstance(v,dict)})
            rows.append(row);urg.extend(dict(scenario=s,seed=seed,**d) for d in diagnostic(c))
            pd.DataFrame(rows).to_csv(a.out/'replications.csv',index=False)
            pd.DataFrame(urg).to_csv(a.out/'urgences.csv',index=False)
            print(s,seed,st['terminees'],flush=True)
            if seed==a.seed:
                for n,d in [('interventions',c),('salles',r),('sspi',p)]:d.to_csv(a.out/f'{s}_{n}.csv',index=False)
                if isinstance(m,ReleaseOptimizer):
                    pd.DataFrame(m.plan_rows).to_csv(a.out/f'{s}_plan.csv',index=False)
                    pd.DataFrame(m.solve_rows).to_csv(a.out/f'{s}_solveurs.csv',index=False)
    meta['statut']='termine';mp.write_text(json.dumps(meta,indent=2))
if __name__=='__main__':main()
