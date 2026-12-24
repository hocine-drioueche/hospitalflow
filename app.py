"""HospitalFlow — tableau de bord indépendant, données synthétiques."""
from __future__ import annotations
import base64, json, sqlite3
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from analytics import ROOT,DATA,RESULTS,METRICS,SCENARIO_COLORS,name,fr,load_experiment,summary,paired,pareto,validate

st.set_page_config(page_title="HospitalFlow | Pilotage des blocs",page_icon="🏥",layout="wide",initial_sidebar_state="expanded")
PALETTE=['#087E91','#2463A0','#6BA65E','#D39D59','#8F76BA','#6BAAC8']
ORIGIN=pd.Timestamp('2025-01-01')
st.markdown("""<style>
.block-container{max-width:1520px;padding-top:1.55rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#e8f3f5;border-right:1px solid #d5e4e9}
[data-testid="stSidebar"] .stMarkdown h2{color:#133c50;letter-spacing:-.04em}
[data-testid="stMetric"]{min-width:0}
[data-testid="stMetricValue"]{font-weight:750;color:#163d50;font-size:clamp(1.3rem,2vw,2.1rem)}
[data-testid="stMetricLabel"]{font-weight:600;color:#426274}
[data-testid="stSidebar"] [role=radiogroup] label{padding:7px 8px;border-radius:8px;font-weight:550}
[data-testid="stSidebar"] [role=radiogroup] label:hover{background:#d7e9ec}
[data-testid="stSidebar"] [role=radiogroup] label:has(input:checked){background:#d0e7e9;color:#095969}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px;background:#fff;border:1px solid #dce8ec;box-shadow:0 3px 14px #153d5010}
h1,h2,h3{letter-spacing:-.035em;color:#173c50}
div[data-testid="stTabs"] button{font-weight:600}
.hero{position:relative;overflow:hidden;border-radius:20px;min-height:188px;padding:32px 38px;display:flex;align-items:center;color:#fff;background-color:#103d51;background-position:right center;background-size:cover;box-shadow:0 8px 26px #18394a25;margin-bottom:10px}
.hero h1{color:white;font-size:2.55rem;margin:0 0 7px;font-weight:780;line-height:1.12;letter-spacing:-.045em}
.hero p{font-size:1.05rem;color:#d9f3f2;max-width:560px;margin:6px 0}
.hero small{display:inline-block;color:#fff;font-size:.78rem;background:#1f788b88;border:1px solid #b0e1dc55;padding:5px 12px;border-radius:20px;margin-top:12px}
.brand{font-size:1.75rem;font-weight:800;letter-spacing:-.06em;color:#193e51}.brand span{color:#078c99}
.kpi-strip{font-size:.8rem;color:#557480;font-weight:600}
@media(max-width:700px){.hero{padding:22px;min-height:150px}.hero h1{font-size:1.85rem}.hero p{font-size:.9rem}}
</style>""",unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def _read_csv(path,stamp):return pd.read_csv(path)
def read_csv(path):return _read_csv(path,Path(path).stat().st_mtime_ns)
@st.cache_data(show_spinner=False)
def cached_experiment(key,stamp):return load_experiment(key)
@st.cache_data(show_spinner=False)
def hero_css(asset="operating_room"):
    p=ROOT/"assets"/f"{asset}.png"
    if not p.exists(): p=ROOT/"assets"/"operating_room.png"
    if not p.exists():return "background-image:linear-gradient(115deg,#103647,#0b596b 66%,#248b91)"
    mime='image/png' if p.suffix=='.png' else 'image/jpeg'
    b64=base64.b64encode(p.read_bytes()).decode()
    return f"background-image:linear-gradient(90deg,rgba(13,49,66,.98) 0%,rgba(13,49,66,.90) 33%,rgba(13,49,66,.17) 100%),url(data:{mime};base64,{b64})"

def hero(title,subtitle,asset="operating_room"):
    st.markdown(f'<div class="hero" style="{hero_css(asset)}"><div><h1>{title}</h1><p>{subtitle}</p><small>Étude indépendante · données synthétiques · non validée cliniquement</small></div></div>',unsafe_allow_html=True)

def chart(fig,height=360):
    fig.update_layout(height=height,template='plotly_white',paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(color='#24475A',family='Arial',size=12),margin=dict(l=12,r=18,t=25,b=15),
                      legend=dict(orientation='h',y=-.12),hoverlabel=dict(bgcolor='#123D50',font_color='white'))
    fig.update_xaxes(showgrid=False,automargin=True)
    fig.update_yaxes(gridcolor='#E5EEF1',automargin=True,zerolinecolor='#c7dce2')
    st.plotly_chart(fig,width='stretch',config={'displaylogo':False,'responsive':True})

def card(col,label,value,delta=None,invert=False,help=None):
    with col:
        with st.container(border=True):
            st.metric(label,value,delta=delta,delta_color='inverse' if invert else 'normal',help=help)
def colored(s):return SCENARIO_COLORS.get(s,'#597D91')
def format_metric(v,k):
    _,_,unit,d,_=METRICS[k];return fr(v,d)+(f' {unit}' if unit else '')
def get_manifest():return json.loads((RESULTS/'experiments'/'manifest.json').read_text())
def select_experiment():
    manifest=get_manifest(); ids=[m['id'] for m in manifest]
    key=st.sidebar.selectbox('Campagne de simulation',ids,index=ids.index('final_optimisation') if 'final_optimisation' in ids else ids.index('mensuel_robuste'),format_func=lambda x:next(m['label'] for m in manifest if m['id']==x))
    entry=next(m for m in manifest if m['id']==key)
    try:d,meta=cached_experiment(key,((RESULTS/'experiments'/'manifest.json').stat().st_mtime_ns,(RESULTS/'experiments'/entry['file']).stat().st_mtime_ns))
    except (ValueError,FileNotFoundError) as e:st.error(f'Campagne invalide : {e}');st.stop()
    st.sidebar.caption(f"{meta['jours']} jours · {meta['n_replications']} réplications par scénario")
    names=d.scenario.drop_duplicates().tolist()
    scenarios=st.sidebar.multiselect('Scénarios affichés',names,default=names,format_func=name,key=f'scs_{key}')
    if not scenarios:st.info('Sélectionnez au moins un scénario.');st.stop()
    base=st.sidebar.selectbox('Référence',scenarios,index=next((scenarios.index(s) for s in ('S0','S3','S3_combine') if s in scenarios),0),format_func=name,key=f'ref_{key}')
    target=st.sidebar.selectbox('Scénario analysé',scenarios,index=next((i for i,s in enumerate(scenarios) if s in ('OPT_final','OPT_V1','OPT','S0_astreinte','S3_combine') and s!=base),next((i for i,s in enumerate(scenarios) if s!=base),0)),format_func=name,key=f'target_{key}')
    return d[d.scenario.isin(scenarios)],meta,scenarios,base,target

def metric_chart(d,scenarios,k):
    s=summary(d,scenarios,k)
    fig=go.Figure()
    for r in s.itertuples():
        fig.add_trace(go.Bar(x=[r.label],y=[r.mean],name=r.label,marker_color=colored(r.scenario),
                 error_y=dict(type='data',array=[r.half],visible=pd.notna(r.half)),
                 text=[format_metric(r.mean,k)],textposition='outside',
                 customdata=[[r.n,r.lo,r.hi]],hovertemplate='%{x}<br>%{y:.2f}<br>IC 95 % : %{customdata[1]:.2f} – %{customdata[2]:.2f}<br>n=%{customdata[0]}<extra></extra>'))
    fig.update_layout(showlegend=False,yaxis_title=METRICS[k][2] or None)
    if METRICS[k][2]=='%':fig.update_yaxes(range=[0,105])
    else:fig.update_yaxes(rangemode='tozero')
    chart(fig,340)

def comparison_page(d,meta,scenarios,ref,target):
    hero("Pilotage des blocs opératoires","Simulation, programmation et analyse de la performance hospitalière")
    st.caption(f"{meta['label']} · {meta['provenance']} · {meta['jours']} jours · {len(d)} observations scénario–graine")
    cards=st.columns(4)
    for col,k,icon in zip(cards,['terminees','non_commencees','heures_hors_vacation','minutes_blocage_sspi'],['check_circle','pending_actions','schedule','monitor_heart']):
        a=summary(d,[target],k).iloc[0]['mean'];b=summary(d,[ref],k).iloc[0]['mean']
        delta=None if ref==target else ('+' if a-b>=0 else '−')+format_metric(abs(a-b),k)
        card(col,f':material/{icon}: {METRICS[k][0]}',format_metric(a,k),delta,METRICS[k][4]<0,
             help=f'Moyenne de {name(target)} ; écart par rapport à {name(ref)} (différence de moyennes).')
    st.caption(f"Scénario analysé : **{name(target)}** — référence : **{name(ref)}**.")
    left,right=st.columns([1.13,1])
    with left:
        with st.container(border=True):
            st.subheader('Activité traitée et attente')
            a=d.groupby('scenario',as_index=False)[['terminees','non_commencees']].mean()
            a['label']=a.scenario.map(name)
            fig=go.Figure([go.Bar(name='Parcours terminés',x=a.label,y=a.terminees,marker_color='#087E91',text=a.terminees.round(0),textposition='inside'),
                           go.Bar(name='Non commencées',x=a.label,y=a.non_commencees,marker_color='#D39D59',text=a.non_commencees.round(0),textposition='inside')])
            fig.update_layout(barmode='group',yaxis_title='Demandes (moyenne)')
            chart(fig,355)
            st.caption('Les parcours en cours à l’horizon ne figurent pas dans ces deux catégories.')
    with right:
        with st.container(border=True):
            st.subheader('Compromis activité / dépassements')
            a=d.groupby('scenario',as_index=False)[['terminees','heures_hors_vacation','minutes_blocage_sspi']].mean()
            a['label']=a.scenario.map(name);a['blocage_h']=a.minutes_blocage_sspi/60
            fig=px.scatter(a,x='heures_hors_vacation',y='terminees',color='scenario',color_discrete_map=SCENARIO_COLORS,
                           size='blocage_h',size_max=35,hover_name='label',hover_data={'blocage_h':':.1f','scenario':False},
                           labels={'heures_hors_vacation':'Hors vacations (h)','terminees':'Parcours terminés'})
            fig.update_layout(showlegend=False)
            fig.update_traces(marker=dict(line=dict(width=1,color='white')))
            for r in a.itertuples(): fig.add_annotation(x=r.heures_hors_vacation,y=r.terminees,text=r.label.split(' · ')[0],showarrow=False,yshift=19,font=dict(size=10))
            chart(fig,355)
            st.caption('Taille des points : blocage en salle dans l’attente de la SSPI (h).')
    st.subheader('Comparaison statistique')
    c1,c2=st.columns(2)
    with c1:
        with st.container(border=True):
            k1=st.selectbox('Indicateur',list(k for k in METRICS if k in d),format_func=lambda k:METRICS[k][0],index=2,key='metric_a')
            metric_chart(d,scenarios,k1)
    with c2:
        with st.container(border=True):
            k2=st.selectbox('Indicateur ',list(k for k in METRICS if k in d),format_func=lambda k:METRICS[k][0],index=list(k for k in METRICS if k in d).index('minutes_blocage_sspi'),key='metric_b')
            metric_chart(d,scenarios,k2)
    st.caption('Barres d’erreur : IC 95 % de Student sur les moyennes des réplications, conditionnellement au modèle et à la demande fixe.')

def statistics_page(d,meta,scenarios,ref,target):
    hero('Laboratoire de scénarios','Comparaisons appariées, réplications et compromis multicritères')
    keys=[k for k in METRICS if k in d]
    k=st.selectbox('Indicateur statistique',keys,format_func=lambda x:METRICS[x][0])
    factor=METRICS[k][1]
    col1,col2=st.columns(2)
    with col1:
        with st.container(border=True):
            st.subheader('Différences appariées')
            s=paired(d,scenarios,ref,k)
            if s.empty:st.info('Sélectionnez plusieurs scénarios.')
            else:
                fig=go.Figure(go.Scatter(x=s['mean'],y=s.label,mode='markers',
                      error_x=dict(type='data',array=s.half,visible=True),
                      marker=dict(size=12,color=[colored(x) for x in s.scenario]),
                      customdata=s[['n','lo','hi']],hovertemplate='%{y}<br>Δ %{x:.2f}<br>IC %{customdata[1]:.2f} – %{customdata[2]:.2f}<br>n=%{customdata[0]}<extra></extra>'))
                fig.add_vline(x=0,line_dash='dash',line_color='#647D8A')
                fig.update_layout(xaxis_title=f'Écart vs {name(ref)} ({METRICS[k][2] or "nombre"})')
                chart(fig,350)
    with col2:
        with st.container(border=True):
            st.subheader('Variabilité des réplications')
            x=d.copy();x['valeur']=x[k]*factor;x['label']=x.scenario.map(name)
            fig=px.box(x,x='label',y='valeur',color='scenario',color_discrete_map=SCENARIO_COLORS,points='all',
                       labels={'valeur':METRICS[k][0],'label':''},hover_data=['seed'])
            fig.update_layout(showlegend=False)
            chart(fig,350)
    st.caption('Appariement par graine commune ; ce ne sont ni des IC cliniques ni des preuves de non-infériorité. Pour les variations de demande, privilégier les taux de parcours terminés et de non commencés.')
    if k=='terminees' and len(scenarios)>1:
        goal=st.number_input('Demi-largeur cible de l’IC (parcours, exploratoire)',1,200,20)
        z=paired(d,scenarios,ref,k)
        z['n_pilote_estime']=((1.96*z.sd/goal)**2).apply(lambda x:max(2,int(__import__('math').ceil(x))) if pd.notna(x) else None)
        with st.expander('Dimensionner une nouvelle campagne'):
            st.dataframe(z[['label','n','sd','n_pilote_estime']],hide_index=True)
            st.caption('Estimation normale à partir de la dispersion pilote ; recalculer la précision avec Student. Pour les événements rares, protocole spécifique.')
    st.subheader('Résultats détaillés')
    rows=[]
    for metric in keys:
        for r in paired(d,scenarios,ref,metric).itertuples():
            rows.append({'Scénario':r.label,'Indicateur':METRICS[metric][0],'Unité':METRICS[metric][2],'n':r.n,
                         'Écart moyen':r.mean,'IC 95 % bas':r.lo,'IC 95 % haut':r.hi})
    sd=pd.DataFrame(rows)
    st.dataframe(sd.round(2),width='stretch',hide_index=True)
    st.download_button('Exporter les différences appariées',sd.to_csv(index=False).encode(),file_name='differences_appariees.csv',mime='text/csv')
    st.subheader('Front de Pareto descriptif')
    p=pareto(d)
    if not p.empty:
        p['Scénario']=p.scenario.map(name);p['Statut']=p.non_domine.map({True:'Non dominé sur les critères affichés',False:'Dominé'})
        st.dataframe(p[['Scénario','Statut','domine_par']].rename(columns={'domine_par':'Dominé par'}),hide_index=True,width='stretch')
    else:st.info('Pareto indisponible : une ou plusieurs métriques requises sont absentes de cette campagne. Aucun zéro imputé.')
    st.caption('Sur les scénarios sélectionnés. Critères minimisés : demandes et urgences non commencées, P90 urgence, heures hors vacations, blocage SSPI. Les coûts, personnel et IC ne sont pas inclus ; la capacité supplémentaire n’est pas gratuite.')
    st.download_button('Exporter les réplications filtrées',d.to_csv(index=False).encode(),file_name='replications.csv',mime='text/csv')

def data_page():
    hero('Activité chirurgicale synthétique','Périmètre, volumes et calibration scientifique des durées')
    if not (DATA/'interventions.csv').exists():
        st.error('Générer les données : python data_pipeline/generate.py');return
    d=read_csv(DATA/'interventions.csv')
    zones=st.multiselect('Plateaux',sorted(d.zone.unique()),default=sorted(d.zone.unique()))
    a=d[d.zone.isin(zones)].copy()
    if a.empty:st.info('Sélectionnez un plateau');return
    st.caption('Demande annuelle V3 — année fictive 2025, configuration stylisée de 41 salles ; pas un historique HUG.')
    cards=st.columns(4)
    card(cards[0],':material/assignment: Demandes',fr(len(a),0))
    card(cards[1],':material/emergency: Urgences',fr(a.urgence.sum(),0))
    card(cards[2],':material/home_health: Ambulatoires',fr(100*a.mode_sejour.eq('ambulatoire').mean(),1)+' %')
    card(cards[3],':material/science: Durées avec référence',fr(100*a.source_durees_operatoires.ne('hypothese_v1').mean(),1)+' %')
    c1,c2=st.columns(2)
    with c1:
        with st.container(border=True):
            st.subheader('Demandes par spécialité')
            b=a.groupby('specialite').size().sort_values().reset_index(name='demandes')
            fig=px.bar(b,x='demandes',y='specialite',orientation='h',text_auto=True,color_discrete_sequence=['#087E91'])
            chart(fig,470)
    with c2:
        with st.container(border=True):
            st.subheader('Évolution mensuelle de la demande')
            a['mois']=pd.to_datetime(a.date_cible).dt.to_period('M').astype(str)
            a['type']=a.urgence.map({0:'Programmée',1:'Urgente'})
            g=a.groupby(['mois','type']).size().reset_index(name='demandes')
            fig=px.bar(g,x='mois',y='demandes',color='type',barmode='stack',color_discrete_sequence=['#087E91','#D39D59'])
            chart(fig,280)
            st.subheader('Provenance des durées chirurgicales')
            g=a.groupby('source_durees_operatoires').size().reset_index(name='n')
            fig=px.pie(g,names='source_durees_operatoires',values='n',hole=.64,color_discrete_sequence=PALETTE)
            fig.update_traces(textinfo='percent')
            chart(fig,260)
    st.subheader('Calibration : contrôle des quantiles publiés')
    prof=read_csv(DATA/'benchmark_profils_agreges.csv').dropna(subset=['p80_source_min'])
    prof=prof[prof.specialite.isin(a.specialite.unique())]
    if not prof.empty:
        q=prof.melt(id_vars=['libelle_source'],value_vars=['p80_source_min','p80_modele_min'],var_name='origine',value_name='minutes')
        chart(px.bar(q,x='libelle_source',y='minutes',color='origine',barmode='group',color_discrete_sequence=['#8AA9BB','#087E91']),350)
        st.caption('Les moments sont reproduits mais les P80 théoriques sont systématiquement inférieurs aux P80 publiés pour ces sept profils agrégés. Voir la sensibilité.')
    st.subheader('Comparaison des durées chirurgicales tirées')
    comp=read_csv(DATA/'comparaison_durees_v3.csv')
    comp=comp[comp.specialite.isin(a.specialite.unique())]
    long=comp.melt(id_vars=['specialite'],value_vars=['moyenne_v1_min','moyenne_v2_min','moyenne_v3_min'],var_name='version',value_name='minutes')
    long['version']=long.version.map({'moyenne_v1_min':'V1','moyenne_v2_min':'V2','moyenne_v3_min':'V3'})
    fig=px.bar(long,x='specialite',y='minutes',color='version',barmode='group',color_discrete_sequence=['#A4B5BE','#69A65B','#087E91'])
    chart(fig,400)
    st.caption('Moyennes annuelles des spécialités présentes dans la sélection ; pas de recalcul sur le sous-périmètre. Couverture de référence ≠ adéquation clinique.')

def detail_page():
    hero('Flux et ressources','Exploration détaillée d’une réplication locale du modèle','recovery_unit')
    p=RESULTS/'release'/'optimisation'
    if not (p/'metadata.json').exists():p=RESULTS/'demo30'
    meta=json.loads((p/'metadata.json').read_text())
    st.info('Détail de la première graine (20270101) de la campagne locale finale ; ne pas confondre avec les archives WSL ni la moyenne des réplications. Le solveur peut varier selon le matériel.')
    ids=read_csv(p/'replications.csv').scenario.tolist()
    sc=st.selectbox('Scénario de détail',ids,format_func=name)
    d=read_csv(p/f'{sc}_interventions.csv')
    rooms=read_csv(p/f'{sc}_salles.csv');sspi=read_csv(p/f'{sc}_sspi.csv')
    zone=st.selectbox('Plateau',['Tous']+sorted(rooms.zone.unique()))
    a=d if zone=='Tous' else d[d.zone.eq(zone)]
    r=rooms if zone=='Tous' else rooms[rooms.zone.eq(zone)]
    ss=sspi if zone=='Tous' else sspi[sspi.zone.eq(zone)]
    cards=st.columns(4)
    card(cards[0],':material/check_circle: Parcours terminés',fr(a.statut.eq('termine').sum(),0))
    card(cards[1],':material/pending_actions: Non commencées',fr(a.debut_salle.isna().sum(),0))
    card(cards[2],':material/door_open: Occupation des salles',fr(100*r.minutes_occupees_en_vacation.sum()/r.minutes_ouvertes.sum(),1)+' %')
    card(cards[3],':material/schedule: Hors vacations',fr(r.minutes_occupees_hors_vacation.sum()/60,1)+' h')
    c1,c2=st.columns([1.2,1])
    with c1:
        with st.container(border=True):
            st.subheader('Occupation par salle')
            fig=px.bar(r.sort_values('taux_occupation_pct',ascending=False),x='salle_id',y='taux_occupation_pct',color='type_salle',color_discrete_sequence=PALETTE)
            chart(fig,340)
    with c2:
        with st.container(border=True):
            st.subheader('SSPI · pic et capacité')
            g=ss.melt(id_vars='zone',value_vars=['capacite','pic'],var_name='mesure',value_name='places')
            fig=px.bar(g,x='zone',y='places',color='mesure',barmode='group',text_auto=True,color_discrete_sequence=['#8AA9BB','#087E91'])
            chart(fig,340)
    with st.container(border=True):
        st.subheader("Évolution de la file d’attente")
        horizon=meta['jours'];rows=[]
        for day in range(1,horizon+1):
            t=day*1440
            x=a[a.arrivee<t]
            rows.append({'jour':day,'Demandes cumulées':len(x),'Parcours terminés':int(x.fin_parcours.lt(t).sum()),'Non commencées':int((x.debut_salle.isna()|x.debut_salle.ge(t)).sum())})
        fig=px.line(pd.DataFrame(rows).melt(id_vars='jour',var_name='mesure',value_name='demandes'),x='jour',y='demandes',color='mesure',color_discrete_sequence=PALETTE)
        chart(fig,310)
    st.subheader('Chronogramme réel simulé des salles')
    day=st.slider('Jour du mois simulé',1,meta['jours'],1)
    options=r.salle_id.tolist()
    chosen=st.multiselect('Salles affichées',options,default=options[:min(10,len(options))])
    h0=(day-1)*1440;h1=day*1440
    q=a[a.salle_id.isin(chosen)&a.debut_salle.notna()&(a.debut_salle<h1)&(a.fin_rotation.fillna(meta['jours']*1440)>h0)]
    rows=[]
    for rec in q.itertuples():
        for label,start,end in [('Préparation',rec.debut_salle,rec.incision),('Chirurgie',rec.incision,rec.fermeture),
                ('Réveil',rec.fermeture,rec.pret_sortie_salle),('Attente SSPI',rec.pret_sortie_salle,rec.sortie_salle),('Rotation',rec.sortie_salle,rec.fin_rotation)]:
            if pd.isna(start):continue
            end=meta['jours']*1440 if pd.isna(end) else end
            lo=max(start,h0);hi=min(end,h1)
            if hi>lo:rows.append({'salle':rec.salle_id,'debut':ORIGIN+pd.Timedelta(minutes=lo),'fin':ORIGIN+pd.Timedelta(minutes=hi),'phase':label,'spécialité':rec.specialite,'cas':rec.intervention_id})
    if rows:
        fig=px.timeline(pd.DataFrame(rows),x_start='debut',x_end='fin',y='salle',color='phase',hover_data=['spécialité','cas'],
                        color_discrete_map={'Préparation':'#8BBCC9','Chirurgie':'#087E91','Réveil':'#70A85E','Attente SSPI':'#D39D59','Rotation':'#B3BAC3'})
        fig.update_yaxes(autorange='reversed');fig.update_xaxes(tickformat='%H:%M',range=[ORIGIN+pd.Timedelta(minutes=h0),ORIGIN+pd.Timedelta(minutes=h1)])
        chart(fig,max(350,27*len(chosen)+130))
    else:st.info('Aucune occupation dans cette sélection.')
    plan_path=p/f'{sc}_plan.csv'
    if plan_path.exists():
        st.subheader('Programme CP-SAT par groupe de salles')
        plan=read_csv(plan_path)
        plan=plan[plan.jour.eq(day)&(plan.zone.eq(zone) if zone!='Tous' else True)].copy()
        if not plan.empty:
            plan['Heure prévue']=(ORIGIN+pd.to_timedelta(plan.debut_prevu,unit='m')).dt.strftime('%H:%M')
            plan['Heure réelle']=(ORIGIN+pd.to_timedelta(plan.debut_reel,unit='m')).dt.strftime('%H:%M')
            cols=['zone','equipement','intervention_id','Heure prévue','Heure réelle','duree_prevue_min']+(['duree_protegee_min'] if 'duree_protegee_min' in plan else [])+['demarre']
            st.dataframe(plan[cols],hide_index=True,width='stretch')
            st.caption('Le planificateur attribue un groupe compatible, et non une salle nominative. Les cas non démarrés peuvent être proposés le lendemain.')
        else:st.info('Aucune affectation élective à ce jour.')
        solver=read_csv(p/f'{sc}_solveurs.csv')
        solver=solver[solver.day.eq(day)&(solver.zone.eq(zone) if zone!='Tous' else True)]
        st.caption('Statuts solveur filtrés sur le jour et le plateau ; FEASIBLE ≠ OPTIMAL.')
        g=solver.status.value_counts().rename_axis('statut').reset_index(name='problèmes')
        st.dataframe(g,hide_index=True)
    st.download_button('Exporter le détail du plateau sur 30 jours',a.to_csv(index=False).encode(),file_name=f'{sc}_detail.csv')
    st.download_button('Exporter les occupations du jour et des salles sélectionnées',q.to_csv(index=False).encode(),file_name=f'{sc}_jour{day}.csv')

def sql_page():
    hero('Exploration SQL','Requêtes de pilotage sur la base de demande synthétique V3')
    files=['interventions','salles','vacations','capacites_sspi']
    if not (DATA/'interventions.csv').exists():st.error('Générer V3 avant les requêtes.');return
    queries={
      'Activité par spécialité':"""SELECT specialite, COUNT(*) AS demandes, SUM(urgence) AS urgences,
ROUND(AVG(duree_chirurgie_prevue_min),1) AS duree_prevue_moy_min
FROM interventions GROUP BY specialite ORDER BY demandes DESC;""",
      'Capacité par plateau et équipement':"""SELECT s.zone, s.type_salle, s.usage, COUNT(DISTINCT s.salle_id) AS salles,
ROUND(SUM(v.minutes_disponibles)/60.0,1) AS heures_vacation
FROM salles s JOIN vacations v ON s.salle_id=v.salle_id
GROUP BY s.zone,s.type_salle,s.usage ORDER BY s.zone,s.type_salle,s.usage;""",
      'Couverture du benchmark':"""SELECT source_durees_operatoires, COUNT(*) AS demandes
FROM interventions GROUP BY source_durees_operatoires ORDER BY demandes DESC;"""}
    k=st.selectbox('Requête prédéfinie',list(queries))
    st.code(queries[k],language='sql')
    with sqlite3.connect(':memory:') as con:
        for n in files:read_csv(DATA/f'{n}.csv').to_sql(n,con,index=False)
        result=pd.read_sql_query(queries[k],con)
    st.dataframe(result,width='stretch',hide_index=True)
    st.download_button('Exporter les résultats SQL',result.to_csv(index=False).encode(),file_name='requete_hospitalflow.csv')
    st.caption('SQLite en mémoire, requêtes de lecture prédéfinies. Aucune base clinique connectée.')

def urgences_page():
    hero('Urgences et contraintes spécialisées','Diagnostic par plateau et équipement · scénario alternatif d’astreinte')
    p=RESULTS/'release'/'urgences'
    d=read_csv(p/'urgences.csv')
    st.warning('Scénario fictif : une salle robotique et une hybride existantes restent accessibles aux urgences hors vacations ordinaires. Aucun personnel ni coût n’est modélisé. Les seuils 24/48 h sont des repères descriptifs, jamais des délais acceptables.')
    zone=st.selectbox('Plateau urgent',['Tous']+sorted(d.zone.unique()),key='urgent_zone')
    equip=st.multiselect('Équipements requis',sorted(d.equipement.unique()),default=sorted(d.equipement.unique()),key='urgent_equip')
    q=d[d.equipement.isin(equip)&(d.zone.eq(zone) if zone!='Tous' else True)]
    if q.empty:st.info('Aucune donnée dans cette sélection.');return
    agg=q.groupby(['scenario','zone','equipement'],as_index=False).agg(p90_moy_min=('p90_min','mean'),p90_borne_moy_min=('p90_borne_min','mean'))
    agg['p90_h']=agg.p90_moy_min/60;agg['scenario']=agg.scenario.map(name);agg['groupe']=agg.zone+' · '+agg.equipement
    st.subheader('Moyenne des P90 par équipement — cas commencés')
    chart(px.bar(agg,x='groupe',y='p90_h',color='scenario',barmode='group',labels={'p90_h':'Heures'},text_auto='.1f',color_discrete_sequence=['#8AA9BB','#087E91']),350)
    st.caption('Moyenne des P90 par graine, plateau et équipement ; le P90 des seuls commencés est potentiellement sélectionné.')
    u=q.groupby(['scenario','seed'],as_index=False)[['demandes','non_commencees','borne_plus_24h','borne_plus_48h']].sum()
    m=u.groupby('scenario')[['demandes','non_commencees','borne_plus_24h','borne_plus_48h']].mean().reset_index()
    m['scenario']=m.scenario.map(name)
    st.subheader('Attentes extrêmes et censure — moyenne par réplication')
    st.dataframe(m.round(1),hide_index=True,width='stretch')
    st.caption('Les attentes non terminées sont censurées : les seuils utilisent la borne inférieure. Une astreinte change la capacité horaire, donc n’est pas à coût constant.')
    st.download_button('Exporter le diagnostic urgences',q.to_csv(index=False).encode(),file_name='diagnostic_urgences.csv')

def method_page():
    hero('Méthodologie et traçabilité','Un démonstrateur indépendant de recherche opérationnelle hospitalière')
    guide=(ROOT/'docs'/'demarche_scientifique.md').read_text(encoding='utf-8')
    sections=guide.split('\n## ')
    st.markdown(sections[0])
    c1,c2,c3=st.columns(3)
    c1.metric('Références institutionnelles',4)
    c2.metric('Durées avec référence externe','90,0 %')
    c3.metric('Version du projet','1.0')
    if (ROOT/'docs'/'validation_finale.md').exists():
        with st.expander('Validation finale et corrections'):st.markdown((ROOT/'docs'/'validation_finale.md').read_text())
    st.download_button('Télécharger le dossier scientifique complet', guide.encode('utf-8'),
                       file_name='demarche_scientifique.md',mime='text/markdown',icon=':material/download:')
    for section in sections[1:]:
        title,body=section.split('\n',1)
        with st.expander(title,expanded=title.startswith('2.') or title.startswith('4.')):
            st.markdown(body)
    st.caption('Dictionnaires, scripts, sources et protocole détaillés également disponibles dans le dossier du projet.')

with st.sidebar:
    st.markdown('<div class="brand">Hospital<span>Flow</span></div>',unsafe_allow_html=True)
    st.caption('Ingénierie des flux hospitaliers')
    st.divider()
    page=st.radio('Navigation',['Vue d’ensemble','Analyse des scénarios','Activité et benchmark','Flux et ressources','Urgences et contraintes','Exploration SQL','Méthodologie'],
                  format_func=lambda x:{'Vue d’ensemble':'▦  Vue d’ensemble','Analyse des scénarios':'◈  Analyse des scénarios','Activité et benchmark':'▥  Activité et benchmark','Flux et ressources':'⇄  Flux et ressources','Urgences et contraintes':'✚  Urgences et contraintes','Exploration SQL':'⌘  Exploration SQL','Méthodologie':'ⓘ  Méthodologie'}[x],label_visibility='collapsed')
    st.divider()
if page in ('Vue d’ensemble','Analyse des scénarios'):
    d,meta,scenarios,ref,target=select_experiment()
    if page=='Vue d’ensemble':comparison_page(d,meta,scenarios,ref,target)
    else:statistics_page(d,meta,scenarios,ref,target)
elif page=='Activité et benchmark':data_page()
elif page=='Flux et ressources':detail_page()
elif page=='Urgences et contraintes':urgences_page()
elif page=='Exploration SQL':sql_page()
else:method_page()
st.sidebar.divider()
st.sidebar.caption('Hocine DRIOUECHE · projet de démonstration indépendant · aucune donnée patient réelle')
