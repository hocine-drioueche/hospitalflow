"""Complement V2 with public summary statistics, not individual patient records.
Brazilian procedural duration is used as an external proxy for incision-to-closure.
No change to the anesthesia/preparation/cleaning/SSPI models.
"""
import json, math, random, sqlite3, shutil
from pathlib import Path
from statistics import NormalDist
import pandas as pd

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
SEED=20251226
DOI='10.1590/S1679-45082017GS3902'
# Costa Jr (2017), tables 1 and 2, Brazil, observations 2011-2012.
# specialty, published specialty, cases, mean, SD, P80 (procedure duration; minutes)
ROWS=[
    ('ophtalmologie','Ophthalmology',669,111.38,86.19,162.0),
    ('urologie','Urology',959,94.00,77.30,144.0),
    ('neurochirurgie','Neurosurgery',447,135.06,92.12,189.0),
    ('plastique','Plastic Surgery',779,157.72,97.44,237.0),
    ('vasculaire','Vascular Surgery',314,144.78,102.34,222.0),
    ('cardiothoracique','Cardiovascular Surgery',114,189.34,123.76,291.0),
    ('cardiothoracique','Thoracic Surgery',231,104.95,82.58,168.0),
]
# Ophthalmology low-duration sensitivity: all ambulatory ophthalmology treated as
# short cataract proxy (not an estimate of actual HUG cataract share).
CATARACT_SOURCE='https://ris.utwente.nl/ws/files/56267864/Time_Motion_2_.pdf'
CATARACT_MEAN=10.3
CATARACT_SD=4.11

def params(mean,sd):
    sigma=math.sqrt(math.log1p((sd/mean)**2))
    mu=math.log(mean)-sigma*sigma/2
    return mu,sigma

def profile(spec,label,n,mean,sd,p80,source=DOI,scenario='reference_externe'):
    mu,sigma=params(mean,sd)
    model_p80=math.exp(mu+sigma*NormalDist().inv_cdf(.8))
    # check analytic moments before using rounded samples
    assert abs(math.exp(mu+sigma*sigma/2)-mean)<1e-8
    assert abs(mean*math.sqrt(math.expm1(sigma*sigma))-sd)<1e-8
    return dict(profil_id=f'{spec}:{label}:{scenario}',specialite=spec,libelle_source=label,
        effectif_source=n,moyenne_source_min=mean,ecart_type_source_min=sd,p80_source_min=p80,
        loi='lognormal',mu_log=mu,sigma_log=sigma,p80_modele_min=model_p80,
        ecart_p80_min=None if p80 is None else model_p80-p80,
        reference=source,scenario=scenario)

def main():
    v2=pd.read_csv(DATA/'interventions.csv',dtype={'benchmark_ops':str})
    assert len(v2)==31291 and v2.intervention_id.is_unique
    assert 'profil_agrege_id' not in v2.columns,'Relancer generate.py.'
    assert v2.source_durees_operatoires.ne('hypothese_v1').sum()==18462
    shutil.copyfile(DATA/'interventions.csv',DATA/'interventions_v2.csv')
    shutil.copyfile(DATA/'benchmark_couverture.csv',DATA/'benchmark_couverture_v2.csv')
    profiles=[profile(*r) for r in ROWS]
    cataract=profile('ophtalmologie','Cataract theatre lists UK',140,CATARACT_MEAN,CATARACT_SD,None,CATARACT_SOURCE,'sensibilite_ambulatoire_court')
    profiles.append(cataract)
    pools={s:[p for p in profiles if p['specialite']==s and p['scenario']=='reference_externe'] for s in {r[0] for r in ROWS}}
    rng=random.Random(SEED)
    sensitivity_rng=random.Random(SEED+1)
    out=v2.copy()
    for col in ['profil_agrege_id','source_agregee_doi','source_agregee_effectif','source_agregee_p80_min']:
        out[col]=None
    # A separate column only for testing an extreme cataract proxy, no change to default.
    out['duree_chirurgie_sensibilite_opht_ambulatoire_min']=pd.NA
    out['duree_chirurgie_prevue_sensibilite_opht_ambulatoire_min']=pd.NA
    for i,c in out.iterrows():
        if c['specialite'] not in pools: continue
        assert c['source_durees_operatoires']=='hypothese_v1'
        candidates=pools[c['specialite']]
        p=rng.choices(candidates,weights=[p['effectif_source'] for p in candidates],k=1)[0]
        realized=max(1,round(rng.lognormvariate(p['mu_log'],p['sigma_log'])))
        changes={'duree_chirurgie_prevue_min':round(p['moyenne_source_min']),
            'duree_chirurgie_tiree_min':realized,
            'source_durees_operatoires':'benchmark_agrege_proxy',
            'benchmark_source':DOI,
            'benchmark_distribution_chirurgie':'lognormal',
            'benchmark_parametre1_chirurgie':p['mu_log'],
            'benchmark_parametre2_chirurgie':p['sigma_log'],
            'profil_agrege_id':p['profil_id'],'source_agregee_doi':DOI,
            'source_agregee_effectif':p['effectif_source'],
            'source_agregee_p80_min':p['p80_source_min']}
        for k,v in changes.items(): out.at[i,k]=v
        if c['specialite']=='ophtalmologie' and c['mode_sejour']=='ambulatoire':
            out.at[i,'duree_chirurgie_sensibilite_opht_ambulatoire_min']=max(1,round(sensitivity_rng.lognormvariate(cataract['mu_log'],cataract['sigma_log'])))
            out.at[i,'duree_chirurgie_prevue_sensibilite_opht_ambulatoire_min']=round(cataract['moyenne_source_min'])
    for col in ['source_agregee_effectif','duree_chirurgie_sensibilite_opht_ambulatoire_min','duree_chirurgie_prevue_sensibilite_opht_ambulatoire_min']:
        out[col]=out[col].astype('Int64')
    out['source_agregee_p80_min']=pd.to_numeric(out['source_agregee_p80_min'])
    new=out.source_durees_operatoires.eq('benchmark_agrege_proxy')
    assert new.sum()==9700
    assert out.intervention_id.equals(v2.intervention_id)
    unchanged_cols=[c for c in v2.columns if c not in changes]
    pd.testing.assert_frame_equal(out[unchanged_cols],v2[unchanged_cols])
    assert out.loc[~new,'duree_chirurgie_tiree_min'].equals(v2.loc[~new,'duree_chirurgie_tiree_min'])
    assert out.loc[new,'profil_agrege_id'].notna().all()
    assert out.loc[new,'benchmark_ops'].isna().all()
    assert out.loc[new,'duree_chirurgie_tiree_min'].gt(0).all()
    v1=pd.read_csv(DATA/'interventions_v1.csv')
    summary=out.groupby('specialite').agg(effectif=('intervention_id','count'),
        moyenne_v3_min=('duree_chirurgie_tiree_min','mean'),mediane_v3_min=('duree_chirurgie_tiree_min','median'),
        p90_v3_min=('duree_chirurgie_tiree_min',lambda s:s.quantile(.9))).join(
            v2.groupby('specialite').duree_chirurgie_tiree_min.mean().rename('moyenne_v2_min')).join(
            v1.groupby('specialite').duree_chirurgie_tiree_min.mean().rename('moyenne_v1_min')).reset_index()
    summary['calibrees_agregees']=summary.specialite.map(out[new].groupby('specialite').size()).fillna(0).astype(int)
    coverage=out.groupby(['specialite','mode_sejour','source_durees_operatoires'],dropna=False).agg(
        effectif=('intervention_id','count'),moyenne_chirurgie_tiree_min=('duree_chirurgie_tiree_min','mean'),
        mediane_chirurgie_tiree_min=('duree_chirurgie_tiree_min','median')).reset_index()
    prof=pd.DataFrame(profiles)
    old_coverage=pd.read_csv(DATA/'benchmark_couverture_v2.csv')
    tables={'interventions':out,'benchmark_profils_agreges':prof,'benchmark_couverture':coverage,
        'benchmark_couverture_v2':old_coverage,'comparaison_durees_v3':summary}
    for n,df in tables.items():
        df.to_csv(DATA/f'{n}.csv',index=False)
    with sqlite3.connect(DATA/'hospitalflow.sqlite') as conn:
        for n,df in tables.items(): df.to_sql(n,conn,if_exists='replace',index=False)
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_case_id ON interventions(intervention_id)')
        assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert conn.execute('SELECT count(*) FROM interventions').fetchone()[0]==31291
    counts=out.source_durees_operatoires.value_counts().to_dict()
    check={'seed':SEED,'interventions':len(out),'repartition_sources':counts,
        'couvertes_par_reference_externe':int(out.source_durees_operatoires.ne('hypothese_v1').sum()),
        'non_couvertes':int(out.source_durees_operatoires.eq('hypothese_v1').sum()),
        'specialites_non_couvertes':sorted(out.loc[out.source_durees_operatoires.eq('hypothese_v1'),'specialite'].unique()),
        'cas_sensibilite_opht_ambulatoire':int(out.duree_chirurgie_sensibilite_opht_ambulatoire_min.notna().sum()),
        'validation':'OK; synthétique, moments des lois contrôlés, pas validation clinique/opérationnelle'}
    (DATA/'controle_v3.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(check,ensure_ascii=False,indent=2))
    print(summary.round(1).to_string(index=False))

if __name__=='__main__':main()
