"""Read-only integrity check of all bundled final campaigns and input data."""
from pathlib import Path
import hashlib,json
import pandas as pd
from analytics import ROOT,DATA,RESULTS,load_experiment
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def failunless(cond,msg):
    if not cond:raise ValueError(msg)
def verify():
    d=pd.read_csv(DATA/'interventions.csv');s=pd.read_csv(DATA/'salles.csv');v=pd.read_csv(DATA/'vacations.csv');cap=pd.read_csv(DATA/'capacites_sspi.csv')
    failunless(len(d)==31291 and d.intervention_id.is_unique and d.origine.eq('SYNTHETIQUE').all(),'Demandes non conformes')
    failunless(s.salle_id.is_unique and v.vacation_id.is_unique and v.salle_id.isin(s.salle_id).all(),'Clés ressources')
    failunless(cap.zone.is_unique and cap.places_sspi.gt(0).all() and cap.places_sspi.mod(1).eq(0).all(),'Capacité SSPI')
    failunless(d.urgence.isin([0,1]).all() and set(zip(d.zone,d.type_salle_requis))<=set(zip(s.zone,s.type_salle)),'Compatibilité')
    failunless(d.duree_chirurgie_prevue_min.gt(0).all(),'Durées prévues')
    starts=pd.to_datetime(v.ouverture);ends=pd.to_datetime(v.fermeture)
    failunless((ends>starts).all() and ((ends-starts).dt.total_seconds()/60).eq(v.minutes_disponibles).all(),'Vacations incohérentes')
    for _,g in v.assign(start=starts,end=ends).groupby('salle_id'):
        g=g.sort_values('start');failunless((g.end.shift().iloc[1:]<=g.start.iloc[1:]).all(),'Vacations superposées')
    counts={}
    for m in json.loads((RESULTS/'experiments/manifest.json').read_text()):
        x,_=load_experiment(m['id']);counts[m['id']]=len(x)
    for p in (RESULTS/'release').glob('*/metadata.json'):
        m=json.loads(p.read_text());failunless(m['statut']=='termine','Campagne non terminée')
        for f,sha in m['empreintes_donnees'].items():
            candidate=DATA/f
            if not candidate.exists():candidate=DATA.parent/'benchmark/raw'/f
            failunless(h(candidate)==sha,f'Empreinte fichier : {f}')
        for f,sha in m['empreintes_code'].items():failunless(h(ROOT/f)==sha,f'Empreinte moteur : {f}')
    return dict(validation='OK',interventions=len(d),salles=len(s),vacations=len(v),campagnes=counts,lignes=sum(counts.values()))
if __name__=='__main__':print(json.dumps(verify(),indent=2,ensure_ascii=False))
