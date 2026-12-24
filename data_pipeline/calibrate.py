"""Calibrate synthetic process durations with the public German benchmark.
No real case records are in the generated interventions; OPS is a synthetic
profile identifier sampled from aggregated counts, not a CHOP mapping.
"""
from pathlib import Path
import hashlib, json, math, random, sqlite3, shutil
import pandas as pd

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'data'
SOURCE=ROOT/'benchmark/raw/Surgical process data collection_Germany_2019.xlsx'
MD5='b7ab367f3a40472bde0bd0103581c5d2'
SEED=20251225
LOC_ORDER=['University Clinics','Maximum excl. University Clinics','Specialized','Basic & Regular']
MAP={'orthopedie':'Trauma','viscerale':'General','orl':'Otolaryngology','gynecologie':'Gyn & Obstetrics','obstetrique':'Gyn & Obstetrics'}
PHASES=['AN induction','Surgical Lead-in','Incision-to-closure','Surgical Lead-out','AN emergence']
KEYS=['hospital LOC','surgical specialty','type of surgical patient','(main) OPS code']
GROUP=KEYS[:3]
DOI='10.5281/zenodo.7147921'
HUG='Swiss Med Wkly 2015;145:w14205; tableau 2a'
SSPI_MU=math.log(135)
SSPI_SIGMA=math.log(194/95)/(2*0.6744897501960817)

def moments(row):
    a,b=float(row['parameter1']),float(row['parameter2'])
    kind=row['distribution type']
    if kind=='lognormal':
        assert b>0
        mean=math.exp(a+b*b/2)
        return mean,mean*mean*math.expm1(b*b)
    assert a>0 and b>0
    if kind=='gamma': return a*b,a*b*b
    if kind=='weibull':
        g=math.gamma(1+1/a)
        return b*g,b*b*(math.gamma(1+2/a)-g*g)
    raise ValueError(f'Unsupported distribution {kind}')

def draw(row,rng):
    a,b=float(row['parameter1']),float(row['parameter2'])
    kind=row['distribution type']
    if kind=='lognormal': return rng.lognormvariate(a,b)
    if kind=='gamma': return rng.gammavariate(a,b)
    if kind=='weibull': return rng.weibullvariate(b,a) # Python scale, shape
    raise ValueError(kind)

def mins(x): return max(1,round(x))

def select_loc(available,spec,mode):
    for loc in LOC_ORDER:
        if (loc,spec,mode) in available: return loc
    return None

def main():
    if hashlib.md5(SOURCE.read_bytes()).hexdigest()!=MD5:
        raise ValueError('Benchmark workbook MD5 mismatch; verify public source.')
    book=pd.ExcelFile(SOURCE)
    case=pd.read_excel(book,sheet_name='Case Mix',dtype={KEYS[-1]:str})
    main_df=pd.read_excel(book,sheet_name='main_distributions',dtype={'(main) ops code':str}).rename(columns={'(main) ops code':KEYS[-1]})
    for frame in [case,main_df]: frame[KEYS[-1]]=frame[KEYS[-1]].str.strip().str.lower()
    cleaning=pd.read_excel(book,sheet_name='OR cleaning_distributions')
    closure=pd.read_excel(book,sheet_name='closure-incision_distributions')
    assert len(case)==1685 and int(case.iloc[:,-1].sum())==207635
    assert len(main_df)==8425 and len(cleaning)==17 and len(closure)==16
    assert not case.duplicated(KEYS).any() and not main_df.duplicated(KEYS+['process time']).any()
    assert not cleaning.duplicated(GROUP).any()
    assert set(main_df['process time'])==set(PHASES)
    assert set(map(tuple,case[KEYS].to_numpy()))==set(map(tuple,main_df[KEYS].drop_duplicates().to_numpy()))
    assert (main_df.groupby(KEYS).size()==5).all()
    assert (case.iloc[:,-1]>=30).all()
    max_mean_error=0.;max_var_error=0.
    for df in [main_df,cleaning,closure]:
        for row in df.to_dict('records'):
            mean,var=moments(row)
            error=abs(mean-row['expval'])/row['expval']
            ve=abs(var-row['var'])/row['var']
            max_mean_error=max(max_mean_error,error)
            max_var_error=max(max_var_error,ve)
            assert error<1e-8 and ve<1e-7,(row,mean,var)
    dist={tuple(r[k] for k in KEYS)+(r['process time'],):r for r in main_df.to_dict('records')}
    clean={tuple(r[k] for k in GROUP):r for r in cleaning.to_dict('records')}
    pools={key:(group[KEYS[-1]].tolist(),group.iloc[:,-1].astype(int).tolist()) for key,group in case.groupby(GROUP,sort=False)}
    rng=random.Random(SEED)
    input_df=pd.read_csv(OUT/'interventions.csv',dtype={'intervention_id':str})
    assert 'source_durees_operatoires' not in input_df.columns,'Run generate.py to rebuild V1 first.'
    assert len(input_df)==31291 and input_df.intervention_id.is_unique
    shutil.copyfile(OUT/'interventions.csv',OUT/'interventions_v1.csv')
    records=[]; profiles=[]
    for spec in MAP:
        for mode in ['inpatient','outpatient']:
            loc=select_loc(pools,MAP[spec],mode)
            if loc is None: continue
            key=(loc,MAP[spec],mode);codes,weights=pools[key]; n=sum(weights)
            for phase in PHASES:
                rs=[dist[key+(c,phase)] for c in codes]
                mean=sum(w*r['expval'] for w,r in zip(weights,rs))/n
                var=sum(w*(r['var']+(r['expval']-mean)**2) for w,r in zip(weights,rs))/n
                profiles.append(dict(specialite=spec,mode_patient=mode,benchmark_loc=loc,benchmark_specialite=MAP[spec],phase=phase,nb_classes=len(codes),effectif_reference=n,moyenne_min=mean,ecart_type_min=math.sqrt(var),source=DOI,correspondance='directe' if spec=='orl' else 'proxy'))
    for c in input_df.to_dict('records'):
        spec=c['specialite']; mode='outpatient' if c['mode_sejour']=='ambulatoire' else 'inpatient'
        c.update(benchmark_ops=None,benchmark_loc=None,benchmark_specialite=None,benchmark_effectif_classe=None,benchmark_distribution_chirurgie=None,
                 benchmark_parametre1_chirurgie=None,benchmark_parametre2_chirurgie=None,benchmark_source=None,
                 source_durees_operatoires='hypothese_v1',source_rotation='hypothese_v1',benchmark_loc_rotation=None,
                 benchmark_distribution_rotation=None,benchmark_parametre1_rotation=None,benchmark_parametre2_rotation=None,
                 duree_induction_min=None,duree_lead_in_min=None,duree_lead_out_min=None,duree_emergence_min=None,
                 duree_preparation_prevue_min=None,duree_reveil_prevue_min=None,duree_rotation_prevue_min=None,
                 source_sspi='hypothese_v1' if c['destination_postop']=='SSPI' else 'non_applicable')
        if spec in MAP:
            family=MAP[spec];loc=select_loc(pools,family,mode)
            if loc:
                group=(loc,family,mode)
                codes,weights=pools[group]
                code=rng.choices(codes,weights=weights,k=1)[0]
                rec={phase:dist[group+(code,phase)] for phase in PHASES}
                x={p:mins(draw(rec[p],rng)) for p in PHASES}
                surgery=rec['Incision-to-closure']
                c.update(benchmark_ops=code,benchmark_loc=loc,benchmark_specialite=family,benchmark_effectif_classe=weights[codes.index(code)],
                         benchmark_distribution_chirurgie=surgery['distribution type'],benchmark_parametre1_chirurgie=surgery['parameter1'],
                         benchmark_parametre2_chirurgie=surgery['parameter2'],benchmark_source=DOI,
                         source_durees_operatoires='benchmark_direct' if spec=='orl' else 'benchmark_proxy',
                         duree_chirurgie_prevue_min=mins(surgery['expval']),duree_chirurgie_tiree_min=x['Incision-to-closure'],
                         duree_induction_min=x['AN induction'],duree_lead_in_min=x['Surgical Lead-in'],
                         duree_lead_out_min=x['Surgical Lead-out'],duree_emergence_min=x['AN emergence'],
                         duree_preparation_anesthesie_min=x['AN induction']+x['Surgical Lead-in'],
                         duree_reveil_salle_min=x['Surgical Lead-out']+x['AN emergence'],
                         duree_preparation_prevue_min=mins(rec['AN induction']['expval']+rec['Surgical Lead-in']['expval']),
                         duree_reveil_prevue_min=mins(rec['Surgical Lead-out']['expval']+rec['AN emergence']['expval']))
                # cleaning group independent of OPS. Prefer same level of care, then tier fallback.
                clean_loc=loc if group in clean else select_loc(clean,family,mode)
                if clean_loc:
                    row=clean[(clean_loc,family,mode)]
                    c.update(duree_rotation_min=mins(draw(row,rng)),duree_rotation_prevue_min=mins(row['expval']),
                             source_rotation='benchmark_nettoyage_proxy',benchmark_loc_rotation=clean_loc,
                             benchmark_distribution_rotation=row['distribution type'],benchmark_parametre1_rotation=row['parameter1'],
                             benchmark_parametre2_rotation=row['parameter2'])
        # Historic adult inpatient PACU proxy only; distinguish from IMC, no extrapolation to outpatient or children.
        if c['destination_postop']=='SSPI' and c['zone']=='adulte' and c['mode_sejour']=='hospitalisation':
            while True:
                x=rng.lognormvariate(SSPI_MU,SSPI_SIGMA)
                if x<=360: break
            c['duree_sspi_tiree_min']=mins(x)
            c['source_sspi']='HUG_2015_proxy_sspi_adulte_hospitalise'
        records.append(c)
    out=pd.DataFrame(records)
    assert input_df.intervention_id.equals(out.intervention_id)
    for col in ['specialite','zone','urgence','mode_sejour','date_cible','demande_disponible','type_salle_requis','destination_postop']:
        assert input_df[col].equals(out[col]),col
    covered=out.source_durees_operatoires.ne('hypothese_v1')
    assert out.loc[covered,'benchmark_ops'].notna().all()
    assert (out.loc[covered,'duree_preparation_anesthesie_min']==out.loc[covered,'duree_induction_min']+out.loc[covered,'duree_lead_in_min']).all()
    assert (out.loc[covered,'duree_reveil_salle_min']==out.loc[covered,'duree_lead_out_min']+out.loc[covered,'duree_emergence_min']).all()
    assert ((out.destination_postop=='SSPI')==(out.duree_sspi_tiree_min>0)).all()
    assert (out.loc[out.source_sspi.str.startswith('HUG'),'duree_sspi_tiree_min']<=360).all()
    for col in ['duree_chirurgie_prevue_min','duree_chirurgie_tiree_min','duree_preparation_anesthesie_min','duree_reveil_salle_min','duree_rotation_min']:
        assert (out[col]>0).all(),col
    profile_df=pd.DataFrame(profiles)
    coverage=out.groupby(['specialite','mode_sejour','source_durees_operatoires','benchmark_loc'],dropna=False).agg(
        effectif=('intervention_id','count'),moyenne_chirurgie_prevue_min=('duree_chirurgie_prevue_min','mean'),
        moyenne_chirurgie_tiree_min=('duree_chirurgie_tiree_min','mean'),mediane_chirurgie_tiree_min=('duree_chirurgie_tiree_min','median'),
        p90_chirurgie_tiree_min=('duree_chirurgie_tiree_min',lambda s:s.quantile(.9))).reset_index()
    compare=out.groupby('specialite').agg(effectif=('intervention_id','count'),moyenne_v2_min=('duree_chirurgie_tiree_min','mean'),mediane_v2_min=('duree_chirurgie_tiree_min','median'),p90_v2_min=('duree_chirurgie_tiree_min',lambda s:s.quantile(.9))).join(input_df.groupby('specialite').duree_chirurgie_tiree_min.mean().rename('moyenne_v1_min')).reset_index()
    compare['calibrees']=compare.specialite.map(out[covered].groupby('specialite').size()).fillna(0).astype(int)
    tables={'interventions':out,'benchmark_profils':profile_df,'benchmark_couverture':coverage,'comparaison_durees':compare}
    for name,df in tables.items(): df.to_csv(OUT/f'{name}.csv',index=False)
    with sqlite3.connect(OUT/'hospitalflow.sqlite') as conn:
        for name,df in tables.items():df.to_sql(name,conn,if_exists='replace',index=False)
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_case_id ON interventions(intervention_id)')
        assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert conn.execute('SELECT COUNT(*) FROM interventions').fetchone()[0]==len(out)
    ref_sspi=out[out.source_sspi.str.startswith('HUG')].duree_sspi_tiree_min
    check={'seed_calibration':SEED,'benchmark_md5':MD5,'groupes_ops':len(case),'observations_source':int(case.iloc[:,-1].sum()),'distributions_principales':len(main_df),'distributions_nettoyage':len(cleaning),'distributions_fermeture_incision':len(closure),'max_erreur_relative_moyennes':max_mean_error,'max_erreur_relative_variances':max_var_error,'interventions':len(out),'calibrees_ops':int(covered.sum()),'calibrees_direct':int(out.source_durees_operatoires.eq('benchmark_direct').sum()),'calibrees_proxy':int(out.source_durees_operatoires.eq('benchmark_proxy').sum()),'non_calibrees_ops':int((~covered).sum()),'nettoyage_proxy':int(out.source_rotation.str.startswith('benchmark').sum()),'sspi_proxy':len(ref_sspi),'quartiles_sspi_proxy':{str(q):float(ref_sspi.quantile(q)) for q in [.25,.5,.75]},'loc_benchmark':out.loc[covered,'benchmark_loc'].value_counts().to_dict(),'validation':'OK, controles structurels et reproduction des moments; pas de validation des flux ni representation exacte HUG'}
    (OUT/'controle_v2.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(check,ensure_ascii=False,indent=2))
    print(compare.round(1).to_string(index=False))
if __name__=='__main__':main()
