"""Generate reproducible fictitious OR demand and resources, not patient records."""
import csv, json, math, random, sqlite3
from pathlib import Path
from datetime import date, datetime, timedelta, time
from collections import Counter
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'data'
OUT.mkdir(exist_ok=True)
R=random.Random(20251224)
N=31291
YEAR=2025
# percentages from HUG 2024 except subdivision of "other" (assumed).
# Median procedure minutes, variability sigma, urgency weight, ambulatory weight,
# SSPI median minutes and probability of direct ICU (all illustrative assumptions).
PARAMS=[
 ('orthopedie',24,'adulte',90,.58,.13,.50,75,.015),
 ('viscerale',14,'adulte',105,.62,.27,.25,90,.06),
 ('ophtalmologie',11,'adulte',30,.46,.05,.95,35,.001),
 ('gynecologie',9,'maternite',60,.55,.09,.55,65,.01),
 ('orl',8,'adulte',65,.55,.10,.55,65,.01),
 ('urologie',6,'adulte',70,.55,.12,.48,70,.015),
 ('neurochirurgie',4,'adulte',165,.65,.25,.04,110,.25),
 ('obstetrique',4,'maternite',55,.42,.55,0,85,.025),
 ('pediatrie',5,'pediatrie',65,.55,.22,.55,65,.025),
 ('cardiothoracique',4,'adulte',190,.60,.25,.03,120,.50),
 ('maxillofaciale',3,'adulte',75,.60,.12,.45,75,.03),
 ('plastique',3,'adulte',85,.58,.08,.56,70,.015),
 ('vasculaire',3,'adulte',125,.60,.28,.12,100,.12),
 ('autres',2,'adulte',75,.60,.17,.42,75,.025),
]
def save(name, rows):
    df=pd.DataFrame(rows)
    df.to_csv(OUT/f'{name}.csv', index=False)
    return df
def counts(n, weights):
    v=[n*w/sum(weights) for w in weights]
    c=[math.floor(x) for x in v]
    for i in sorted(range(len(v)),key=lambda i:v[i]-c[i],reverse=True)[:n-sum(c)]: c[i]+=1
    return c
def duration(m,s,lo,hi): return max(lo,min(hi,round(R.lognormvariate(math.log(m),s))))
days=[date(YEAR,1,1)+timedelta(days=i) for i in range(365)]
weekdays=[d for d in days if d.weekday()<5]
specialties=[]; cases=[]
for p,n in zip(PARAMS,counts(N,[p[1] for p in PARAMS])):
    spec,share,zone,median,sigma,urgent,amb,sspi,icu=p
    specialties.append(dict(specialite=spec,part_reference_pct=share,zone=zone,mediane_chirurgie_min=median,sigma_log_chirurgie=sigma,prob_urgence=urgent,poids_ambulatoire=amb,mediane_sspi_min=sspi,prob_soins_intensifs=icu,volume_cible=n,source_part='HUG 2024' if spec in [x[0] for x in PARAMS[:8]] else 'hypothese: subdivision autres 20%'))
    for i in range(n):
        urg=R.random()<urgent
        d=R.choice(days if urg else weekdays)
        req=datetime.combine(d,time())+timedelta(minutes=R.randrange(1440) if urg else 8*60)
        typ='standard'
        if zone=='adulte' and spec in ('urologie','viscerale','cardiothoracique','neurochirurgie','vasculaire'):
            u=R.random()
            if spec in ('urologie','viscerale') and u<.12: typ='robot'
            elif spec in ('cardiothoracique','neurochirurgie','vasculaire') and u<.12: typ='hybride'
        expected=duration(median,sigma,15,480)
        realized=duration(expected,.25,10,600)
        direct_icu=R.random()<icu
        cases.append(dict(specialite=spec,zone=zone,urgence=int(urg),date_cible=d.isoformat(),demande_disponible=req.isoformat(sep=' '),type_salle_requis=typ,duree_chirurgie_prevue_min=expected,duree_chirurgie_tiree_min=realized,duree_preparation_anesthesie_min=duration(22,.36,5,75),duree_reveil_salle_min=duration(12,.4,3,45),duree_rotation_min=duration(20,.4,5,70),destination_postop='soins_intensifs' if direct_icu else 'SSPI',duree_sspi_tiree_min=0 if direct_icu else duration(sspi,.48,10,360),_amb=amb))
# Select exactly the rounded HUG 2025 ambulatory marginal, among eligible elective synthetic cases.
eligible=[i for i,c in enumerate(cases) if not c['urgence'] and c['_amb']>0 and c['destination_postop']=='SSPI']
target=round(N*.33)
selected=set(sorted(eligible,key=lambda i:R.random()**(1/cases[i]['_amb']), reverse=True)[:target])
assert len(selected)==target
for i,c in enumerate(cases):
    c['mode_sejour']='ambulatoire' if i in selected else 'hospitalisation'
    del c['_amb']
cases.sort(key=lambda c:(c['date_cible'],c['demande_disponible'],c['specialite']))
for i,c in enumerate(cases,1):
    c['intervention_id']=f'SYN-{i:06}'
    c['origine']='SYNTHETIQUE'
    c['destination_apres_sspi']='domicile' if c['mode_sejour']=='ambulatoire' else ('soins_intensifs' if c['destination_postop']=='soins_intensifs' else 'hospitalisation')
rooms=[]
for zone,num in [('adulte',29),('pediatrie',6),('maternite',6)]:
    for i in range(1,num+1):
        typ='standard'
        if zone=='adulte':
            if 25<=i<=27: typ='robot'
            if 28<=i<=29: typ='hybride'
        emergency=i<= (2 if zone=='adulte' else 1)
        rooms.append(dict(salle_id=f'{zone[:3].upper()}-{i:02}',zone=zone,type_salle=typ,usage='urgence_dediee' if emergency else 'mixte',origine='SYNTHETIQUE'))
vac=[]
for d in days:
    for r in rooms:
        if r['usage']=='urgence_dediee':
            start=datetime.combine(d,time()); end=start+timedelta(days=1)
        elif d.weekday()<5:
            start=datetime.combine(d,time(8)); end=datetime.combine(d,time(17))
        else: continue
        vac.append(dict(vacation_id=f"VAC-{len(vac)+1:06}",salle_id=r['salle_id'],date=d.isoformat(),ouverture=start.isoformat(sep=' '),fermeture=end.isoformat(sep=' '),usage=r['usage'],minutes_disponibles=int((end-start).total_seconds()/60),origine='SYNTHETIQUE'))
sspi=[dict(zone=z,places_sspi=b,ouverture='24h/24 (hypothese)',origine='SYNTHETIQUE') for z,b in [('adulte',24),('pediatrie',6),('maternite',6)]]
# Dedicated emergency rooms can handle standard cases. Specialized urgent cases may need
# specialized room availability outside normal hours: a decision constraint, not assumed feasible.
tables={
'interventions':save('interventions',cases),
'salles':save('salles',rooms),
'vacations':save('vacations',vac),
'capacites_sspi':save('capacites_sspi',sspi),
'parametres_specialites':save('parametres_specialites',specialties)}
df=tables['interventions']; v=tables['vacations']; r=tables['salles']
assert len(df)==N and df.intervention_id.is_unique and r.salle_id.is_unique and v.vacation_id.is_unique
assert (df.mode_sejour=='ambulatoire').sum()==target
assert (df.loc[df.mode_sejour=='ambulatoire','urgence']==0).all()
assert set(v.salle_id)<=set(r.salle_id)
assert (df.duree_chirurgie_tiree_min>0).all() and (v.minutes_disponibles>0).all()
assert ((df.destination_postop=='SSPI')==(df.duree_sspi_tiree_min>0)).all()
assert ((df.destination_postop!='soins_intensifs')|(df.mode_sejour=='hospitalisation')).all()
assert set(zip(df.zone,df.type_salle_requis))<=set(zip(r.zone,r.type_salle))
assert not v.duplicated(['salle_id','date']).any()
with sqlite3.connect(OUT/'hospitalflow.sqlite') as con:
    for name,table in tables.items(): table.to_sql(name,con,if_exists='replace',index=False)
    con.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_case_id ON interventions(intervention_id)')
    con.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_room_id ON salles(salle_id)')
    con.execute('CREATE INDEX IF NOT EXISTS idx_vac_room ON vacations(salle_id,date)')
    assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
summary={'seed':20251224,'reference_volumes':{'annee':2025,'interventions':N,'ambulatoire_cible_pct':33},'synthetic_only':True,'interventions':len(df),'ambulatoire':int((df.mode_sejour=='ambulatoire').sum()),'urgences':int(df.urgence.sum()),'salles':len(r),'vacations':len(v),'cas_sspi':int((df.destination_postop=='SSPI').sum()),'volumes_specialites':dict(Counter(df.specialite)),'validation':'OK; cohérence structurelle seulement, pas validation clinique ou opérationnelle'}
(OUT/'controle.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
