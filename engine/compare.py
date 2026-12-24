"""Paired policy experiments for synthetic HospitalFlow V3. S0 unchanged."""
import argparse, json, math, hashlib
from collections import defaultdict
from pathlib import Path
from itertools import islice
import pandas as pd
from scipy.stats import t
from simulate import InputData, Model, planned

SCENARIOS={
    'S0': {},
    'S1_ajustement_file': {'lookahead':12,'max_bypass':3},
    'S2_polyvalence': {'flex':True},
    'S3_combine': {'lookahead':12,'max_bypass':3,'flex':True},
    'H1_opht_court': {'short_opht':True},
    'H2_sspi_plus2': {'pacu_add':2},
}
METRICS=['terminees','non_commencees','urgences_non_commencees',
         'attente_urgences_p90_min','attente_electif_p90_min',
         'attente_salle_borne_electif_p90_min','occupation_vacations_pct',
         'heures_hors_vacation','minutes_blocage_sspi','cas_sspi_bloques',
         'cas_sspi_encore_bloques','reports_electifs_au_jour_suivant',
         'cas_standard_en_salle_specialisee','cas_reordonnes','max_depassements_file']

class PolicyModel(Model):
    def __init__(self,*args,lookahead=1,max_bypass=0,flex=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.lookahead=lookahead
        self.max_bypass=max_bypass
        self.flex=flex
        self.bypasses=defaultdict(int)
        self.reordered=0
        self.cross_assignments=0

    def trace(self,c,event,room=None):
        # Trace not exported by the comparison runner; case-level data retained.
        pass

    def select_elective(self,q,room,a,b,now):
        if not q: return None
        def fits(c):
            est=planned(c,self.short)
            return est<=b-now or (room.first and now==a and est>b-a)
        if fits(q[0]): return q.popleft()
        if self.lookahead<=1: return None
        # A skipped case can be bypassed at most max_bypass times over its lifetime.
        skipped=[]
        for i,c in enumerate(islice(q,self.lookahead)):
            if i and fits(c):
                q.rotate(-i)
                picked=q.popleft()
                q.rotate(i)
                for cid in skipped: self.bypasses[cid]+=1
                self.reordered+=1
                return picked
            cid=c['intervention_id']
            if self.bypasses[cid]>=self.max_bypass: break
            skipped.append(cid)
        return None

    def dispatch_after_batch(self):
        yield self.env.timeout(0)
        self.dispatch_pending=False
        now=self.env.now
        for room in self.rooms:
            if room.busy or room.current is None: continue
            a,b=room.current
            if not a<=now<b: continue
            # One-way hypothetical flexibility: standard -> adult robot/hybrid,
            # never the reverse or across zones. Dedicated rooms stay dedicated.
            kinds=[room.kind]
            if self.flex and not room.dedicated and room.zone=='adulte' and room.kind in ('robot','hybride'):
                kinds.append('standard')
            c=None
            for kind in kinds:
                q=self.queues[(room.zone,kind,1)]
                if q:
                    c=q.popleft()
                    break
            if c is None and not room.dedicated:
                for kind in kinds:
                    q=self.queues[(room.zone,kind,0)]
                    c=self.select_elective(q,room,a,b,now)
                    if c is not None: break
            if c is None: continue
            if c['type_salle_requis']!=room.kind:
                assert self.flex and c['type_salle_requis']=='standard'
                self.cross_assignments+=1
            room.busy=True
            room.first=False
            self.env.process(self.operate(c,room))

    def results(self):
        result=super().results()
        stats,cases,rooms,pacu,events=result
        stats.update(cas_standard_en_salle_specialisee=self.cross_assignments,
            cas_reordonnes=self.reordered,max_depassements_file=max(self.bypasses.values(),default=0),
            attente_salle_borne_electif_p90_min=float(cases.loc[cases.urgence.eq(0),'attente_salle_borne_min'].quantile(.9)) if cases.urgence.eq(0).any() else None)
        assert stats['max_depassements_file']<=self.max_bypass
        return result

def ci(s):
    s=pd.Series(s,dtype=float).dropna()
    n=len(s)
    if n==0: return dict(n=0,moyenne=None,ecart_type=None,ic95_bas=None,ic95_haut=None)
    m=float(s.mean())
    sd=float(s.std(ddof=1)) if n>1 else None
    h=float(t.ppf(.975,n-1)*sd/math.sqrt(n)) if n>1 else None
    return dict(n=n,moyenne=m,ecart_type=sd,ic95_bas=m-h if h is not None else None,ic95_haut=m+h if h is not None else None)

def summarise(df, output):
    rows=[];differences=[]
    for name,g in df.groupby('scenario',sort=False):
        for k in METRICS:
            rows.append(dict(scenario=name,indicateur=k,**ci(g[k])))
            if name!='S0':
                base=df[df.scenario=='S0'].set_index('seed')[k]
                diff=g.set_index('seed')[k]-base
                differences.append(dict(scenario=name,indicateur=k,**ci(diff)))
    pd.DataFrame(rows).to_csv(output/'synthese_ic95.csv',index=False)
    pd.DataFrame(differences).to_csv(output/'differences_appariees_ic95.csv',index=False)

def diagnostic(data,output):
    rows=[]
    for (zone,kind),grp in pd.DataFrame(data.cases).groupby(['zone','type_salle_requis']):
        relevant=[r for r in data.rooms if r['zone']==zone and r['type_salle']==kind]
        capacity=lambda rs:sum(b-a for r in rs for a,b in data.windows[r['salle_id']])/60
        mixed=capacity([r for r in relevant if r['usage']!='urgence_dediee'])
        ded=capacity([r for r in relevant if r['usage']=='urgence_dediee'])
        urgent=sum(planned(c) for c in grp.loc[grp.urgence.eq(1)].to_dict('records'))/60
        elective=sum(planned(c) for c in grp.loc[grp.urgence.eq(0)].to_dict('records'))/60
        rows.append(dict(zone=zone,equipement=kind,demandes=len(grp),charge_urgente_h=urgent,
            charge_elective_h=elective,capacite_mixte_h=mixed,capacite_dediee_h=ded,
            ratio_charge_totale_pct=100*(urgent+elective)/(mixed+ded),
            ratio_electif_capacite_mixte_pct=100*elective/mixed if mixed else None))
    pd.DataFrame(rows).to_csv(output/'diagnostic_charge_capacite_annuel.csv',index=False)

def export_detail(name,cases,rooms,pacu,horizon,output):
    rows=[]
    for cutoff in list(range(30*1440,horizon,30*1440))+[horizon]:
        for (z,k),g in cases[cases.arrivee<cutoff].groupby(['zone','type_salle_requis']):
            rows.append(dict(scenario=name,jour=cutoff/1440,zone=z,equipement=k,
                demandes=len(g),attente_salle=int((g.debut_salle.isna()|g.debut_salle.ge(cutoff)).sum()),
                terminees=int(g.fin_parcours.lt(cutoff).sum())))
    pd.DataFrame(rows).to_csv(output/f'{name}_file_par_mois.csv',index=False)
    rooms.to_csv(output/f'{name}_salles.csv',index=False)
    pacu.to_csv(output/f'{name}_sspi.csv',index=False)
    g=cases.groupby(['zone','type_salle_requis','specialite','urgence'],dropna=False)
    result=g.agg(demandes=('intervention_id','count'),non_commencees=('debut_salle',lambda s:s.isna().sum()),
        p90_attente_borne_min=('attente_salle_borne_min',lambda s:s.quantile(.9))).reset_index()
    result.to_csv(output/f'{name}_diagnostic_specialites.csv',index=False)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',required=True,type=Path)
    p.add_argument('--days',type=int,default=365)
    p.add_argument('--replications',type=int,default=10)
    p.add_argument('--seed',type=int,default=20270101)
    p.add_argument('--scenarios',nargs='+',choices=list(SCENARIOS),default=list(SCENARIOS))
    p.add_argument('--out',type=Path,default=Path('results/comparaison'))
    a=p.parse_args()
    if not 1<=a.days<=365 or a.replications<1 or 'S0' not in a.scenarios or len(set(a.scenarios))!=len(a.scenarios):
        p.error('days 1..365, replications >=1, include S0 exactly once; no duplicate scenarios')
    data=InputData(a.data)
    a.out.mkdir(parents=True,exist_ok=True)
    diagnostic(data,a.out)
    metadata=dict(jours=a.days,n_replications=a.replications,seed_initiale=a.seed,
        scenarios={s:SCENARIOS[s] for s in a.scenarios},
        empreintes_donnees={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in
           [a.data/f'{n}.csv' for n in ('interventions','salles','vacations','capacites_sspi','parametres_specialites')]},
        statut='en_cours',type='simulation_synthetique')
    (a.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
    rows=[]
    for i in range(a.replications):
        for name in a.scenarios:
            model=PolicyModel(data,days=a.days,seed=a.seed+i,**SCENARIOS[name])
            stats,cases,rooms,pacu,_=model.run()
            row=dict(scenario=name,replication=i+1,seed=a.seed+i,**{k:v for k,v in stats.items() if not isinstance(v,dict)})
            print(json.dumps({k:row[k] for k in ['scenario','replication','seed','terminees','non_commencees','attente_urgences_p90_min','heures_hors_vacation','minutes_blocage_sspi','cas_standard_en_salle_specialisee','cas_reordonnes']},ensure_ascii=False),flush=True)
            rows.append(row)
            pd.DataFrame(rows).to_csv(a.out/'replications.csv',index=False)
            if i==0: export_detail(name,cases,rooms,pacu,model.horizon,a.out)
    df=pd.DataFrame(rows)
    summarise(df,a.out)
    metadata['statut']='termine'
    (a.out/'metadata.json').write_text(json.dumps(metadata,indent=2))
if __name__=='__main__':main()
