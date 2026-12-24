"""Pure data/analytics layer, independent of Streamlit."""
from pathlib import Path
import math
import numpy as np
import json
import pandas as pd
from scipy.stats import t
ROOT=Path(__file__).resolve().parent
RESULTS=ROOT/'results'
DATA=ROOT/'data_pipeline'/'data'
SCENARIO_LABELS={
 'S0':'S0 · Référence', 'S1_ajustement_file':'S1 · Ajustement file',
 'S2_polyvalence':'S2 · Polyvalence', 'S3_combine':'S3 · Combiné',
 'S3':'S3 · Combiné','OPT':'OPT · CP-SAT V1','OPT_V1':'OPT · CP-SAT V1',
 'H1_opht_court':'H1 · Ophtalmologie courte','H2_sspi_plus2':'H2 · SSPI +6',
 'R1_equilibre':'R1 · Équilibre','R2_prudence':'R2 · Prudence',
 'S3_SSPI_plus2':'S3 · SSPI +6'}
SCENARIO_COLORS={
 'S0':'#7D94A4','S1_ajustement_file':'#6BAAC8','S2_polyvalence':'#336EA8',
 'S3_combine':'#098C9B','S3':'#098C9B','OPT':'#2463A0','OPT_V1':'#2463A0',
 'H1_opht_court':'#A98D4D','H2_sspi_plus2':'#659E67',
 'R1_equilibre':'#69A65B','R2_prudence':'#D49A57','S3_SSPI_plus2':'#8F76BA'}
SCENARIO_LABELS.update({'S0_astreinte':'S0 · Astreinte spécialisée','GREEDY_final':'Glouton · Capacité résiduelle','OPT_final':'OPT · CP-SAT final','R1_final':'R1 · Marges 10 %','R2_final':'R2 · Marges 15 %','SSPI_plus6':'S3 · SSPI +6','M25':'Mix court 25 %','M50':'Mix court 50 %','M75':'Mix court 75 %','M100':'Mix court 100 %','D90':'Demande −10 %','D110':'Demande +10 %','DureeV1_plus20':'Durées hypothétiques +20 %'})
SCENARIO_COLORS.update({'S0_astreinte':'#087E91','OPT_final':'#2463A0','GREEDY_final':'#8297A0','R1_final':'#69A65B','R2_final':'#D49A57','SSPI_plus6':'#8F76BA'})
# column -> (label, factor, unit, decimals, direction of preferred change)
METRICS={
 'terminees':('Parcours terminés',1,'',1,1),
 'non_commencees':('Demandes non commencées',1,'',1,-1),
 'attente_urgences_p90_min':('P90 attente urgente',1,'min',1,-1),
 'attente_electif_p90_min':('P90 attente élective',1/1440,'j',2,-1),
 'attente_salle_borne_electif_p90_min':('P90 borne attente élective (censure)',1/1440,'j',2,-1),
 'occupation_vacations_pct':('Occupation des vacations',1,'%',1,0),
 'heures_hors_vacation':('Occupation hors vacations',1,'h',1,-1),
 'minutes_blocage_sspi':('Blocage en salle · attente SSPI',1/60,'h',1,-1),
 'cas_sspi_bloques':('Admissions SSPI avec blocage',1,'',1,-1),
 'urgences_non_commencees':('Urgences non commencées',1,'',1,-1),
 'reports_electifs_au_jour_suivant':('Électifs commencés après jour cible',1,'',1,-1),
 'taux_parcours_termines_pct':('Part des demandes terminées',1,'%',1,1),
 'taux_non_commencees_pct':('Part des demandes non commencées',1,'%',1,-1)}
def name(s):return SCENARIO_LABELS.get(s,s)
def fr(value,d=1):
    if pd.isna(value):return '—'
    return f'{value:,.{d}f}'.replace(',',' ').replace('.',',')
def mean_ci(x):
    x=pd.Series(x,dtype=float).dropna()
    n=len(x)
    if n==0:return dict(n=0,mean=float('nan'),sd=float('nan'),half=float('nan'),lo=float('nan'),hi=float('nan'))
    m=float(x.mean());sd=float(x.std(ddof=1)) if n>1 else float('nan')
    half=float(t.ppf(.975,n-1)*sd/math.sqrt(n)) if n>1 else float('nan')
    return dict(n=n,mean=m,sd=sd,half=half,lo=m-half,hi=m+half)
def load_experiment(key):
    manifest=json.loads((RESULTS/'experiments'/'manifest.json').read_text())
    meta=next(m for m in manifest if m['id']==key)
    df=pd.read_csv(RESULTS/'experiments'/meta['file'])
    return validate(df,meta),meta
def validate(df,meta=None):
    """Strict campaign contract; metrics absent historically stay absent."""
    df=df.copy()
    required={'scenario','seed','replication','terminees','non_commencees','heures_hors_vacation','minutes_blocage_sspi','attente_urgences_p90_min'}
    if not required<=set(df):raise ValueError(f'Colonnes manquantes : {sorted(required-set(df))}')
    if df.empty or df.scenario.isna().any():raise ValueError('Campagne vide ou scénario manquant')
    for k in ['seed','replication']:
        df[k]=pd.to_numeric(df[k],errors='raise')
        if not np.isfinite(df[k]).all() or not (df[k]%1==0).all() or (df[k]<1).any():raise ValueError(f'{k} invalide')
    if df.duplicated(['scenario','seed']).any() or df.duplicated(['scenario','replication']).any():raise ValueError('Clés scénario–graine/réplication dupliquées')
    seedsets=[set(g.seed) for _,g in df.groupby('scenario')]
    if any(x!=seedsets[0] for x in seedsets):raise ValueError('Appariement incomplet : ensembles de graines différents')
    mapping=df[['seed','replication']].drop_duplicates()
    if mapping.seed.duplicated().any() or mapping.replication.duplicated().any():raise ValueError('Correspondance graine/réplication incohérente')
    if meta:
        if len(seedsets[0])!=meta['n_replications']:raise ValueError('Nombre de réplications inattendu')
        if 'seeds' in meta and seedsets[0]!=set(meta['seeds']):raise ValueError('Graines différentes du manifeste')
        if 'scenarios' in meta and set(df.scenario)!=set(meta['scenarios']):raise ValueError('Scénarios différents du manifeste')
        if 'jours' in df and not df.jours.eq(meta['jours']).all():raise ValueError('Horizons mélangés')
    for k in (set(METRICS)|{'demandes','commencees','electifs_non_commences','cas_sspi_encore_bloques'}) & set(df):
        df[k]=pd.to_numeric(df[k],errors='raise')
        if np.isinf(df[k]).any() or df[k].dropna().lt(0).any():raise ValueError(f'Valeur hors domaine : {k}')
        if k in required and df[k].isna().any():raise ValueError(f'KPI obligatoire incomplet : {k}')
        if any(g[k].isna().any() and g[k].notna().any() for _,g in df.groupby('scenario')):raise ValueError(f'KPI partiellement absent : {k}')
        if k=='occupation_vacations_pct' and df[k].gt(100).any():raise ValueError('Occupation >100 %')
    if {'demandes','commencees','non_commencees','terminees'}<=set(df):
        if not (df.demandes==df.commencees+df.non_commencees).all() or df.terminees.gt(df.commencees).any():raise ValueError('Conservation demandes/statuts')
    if {'urgences_non_commencees','electifs_non_commences','non_commencees'}<=set(df):
        if not (df.urgences_non_commencees+df.electifs_non_commences==df.non_commencees).all():raise ValueError('Ventilation file incohérente')
    if 'demandes' in df and df.demandes.gt(0).all():
        df['taux_parcours_termines_pct']=100*df.terminees/df.demandes
        df['taux_non_commencees_pct']=100*df.non_commencees/df.demandes
    return df
def summary(df,scenarios,metric):
    factor=METRICS[metric][1]
    return pd.DataFrame([dict(scenario=s,label=name(s),**mean_ci(df.loc[df.scenario.eq(s),metric]*factor))
                         for s in scenarios])
def paired(df,scenarios,reference,metric):
    factor=METRICS[metric][1]
    b=df[df.scenario.eq(reference)].set_index('seed')[metric]
    if any(set(df[df.scenario.eq(s)].seed)!=set(b.index) for s in scenarios):raise ValueError('Comparaison non appariée')
    return pd.DataFrame([dict(scenario=s,label=name(s),**mean_ci((df[df.scenario.eq(s)].set_index('seed')[metric]-b)*factor))
                         for s in scenarios if s!=reference])
def pareto(df):
    # Descriptive means only; excludes costs and additional capacity.
    k=['non_commencees','urgences_non_commencees','attente_urgences_p90_min','heures_hors_vacation','minutes_blocage_sspi']
    if not set(k)<=set(df):return pd.DataFrame()
    m=df.groupby('scenario')[k].mean().dropna()
    rows=[]
    for s,r in m.iterrows():
        dominates=[o for o,v in m.iterrows() if o!=s and (v<=r).all() and (v<r).any()]
        rows.append(dict(scenario=s,non_domine=not dominates,domine_par='; '.join(name(o) for o in dominates)))
    return pd.DataFrame(rows)
