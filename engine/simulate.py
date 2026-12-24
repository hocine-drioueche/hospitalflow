"""HospitalFlow: synthetic discrete-event baseline model; minutes from 2025-01-01."""
from __future__ import annotations
import argparse, bisect, json, math, random, statistics, hashlib
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
import pandas as pd
import simpy

ORIGIN = pd.Timestamp('2025-01-01')
PHASES = ['AN induction','Surgical Lead-in','Surgical Lead-out','AN emergence']
KEYS = ['hospital LOC','surgical specialty','type of surgical patient','(main) OPS code']

def mins(x): return max(1, round(x))
def logdraw(rng, median, sigma, lo, hi):
    return max(lo,min(hi,round(rng.lognormvariate(math.log(median),sigma))))
def draw(rng, kind, a, b):
    if kind=='lognormal': return mins(rng.lognormvariate(a,b))
    if kind=='gamma': return mins(rng.gammavariate(a,b))
    if kind=='weibull': return mins(rng.weibullvariate(b,a))
    raise ValueError(f'Unsupported distribution {kind}')
def minute(value): return int((pd.Timestamp(value)-ORIGIN).total_seconds()//60)
def metric(v, q=.9): return float(pd.Series(v,dtype=float).quantile(q)) if len(v) else None

@dataclass
class Room:
    id: str
    zone: str
    kind: str
    dedicated: bool
    windows: list
    current: tuple | None = None
    busy: bool = False
    intervals: list = field(default_factory=list)
    first: bool = True

class InputData:
    def __init__(self, path):
        self.path=Path(path)
        tables={x:pd.read_csv(self.path/f'{x}.csv') for x in
                ['interventions','salles','vacations','capacites_sspi','parametres_specialites']}
        self.cases=tables['interventions'].to_dict('records')
        self.rooms=tables['salles'].to_dict('records')
        self.params=tables['parametres_specialites'].set_index('specialite').to_dict('index')
        self.capacity=tables['capacites_sspi'].set_index('zone').places_sspi.astype(int).to_dict()
        self.windows=defaultdict(list)
        for x in tables['vacations'].itertuples(index=False):
            a,b=minute(x.ouverture),minute(x.fermeture)
            assert b>a and b-a==x.minutes_disponibles
            self.windows[x.salle_id].append((a,b))
        assert len({c['intervention_id'] for c in self.cases})==len(self.cases)
        assert tables['interventions'].origine.eq('SYNTHETIQUE').all()
        assert 'profil_agrege_id' in tables['interventions'].columns, 'V3 required'
        assert set(self.windows)=={r['salle_id'] for r in self.rooms}
        assert set(self.capacity)=={r['zone'] for r in self.rooms}
        for wins in self.windows.values():
            wins.sort()
            assert all(x[1]<=y[0] for x,y in zip(wins,wins[1:]))
        self.cases.sort(key=lambda c:(c['demande_disponible'],c['intervention_id']))
        for c in self.cases:
            c['arrival']=minute(c['demande_disponible'])
            assert c['arrival']>=0
            assert c['zone'] in self.capacity
            assert any(r['zone']==c['zone'] and r['type_salle']==c['type_salle_requis'] for r in self.rooms)
        self.phase={}
        book=self.path.parent/'benchmark/raw/Surgical process data collection_Germany_2019.xlsx'
        if hashlib.md5(book.read_bytes()).hexdigest()!='b7ab367f3a40472bde0bd0103581c5d2':
            raise ValueError('Benchmark workbook mismatch')
        df=pd.read_excel(book,sheet_name='main_distributions',dtype={'(main) ops code':str}).rename(columns={'(main) ops code':KEYS[-1]})
        df[KEYS[-1]]=df[KEYS[-1]].str.strip().str.lower()
        for x in df.to_dict('records'):
            self.phase[tuple(x[k] for k in KEYS)+(x['process time'],)]=(x['distribution type'],float(x['parameter1']),float(x['parameter2']))

    def durations(self,c,seed,replay=False,short_opht=False):
        # Independent streams by case and phase, shared across paired scenarios.
        base=f"{seed}:{c['intervention_id']}:"
        r=lambda phase:random.Random(base+phase)
        short=short_opht and c['specialite']=='ophtalmologie' and c['mode_sejour']=='ambulatoire'
        if replay:
            return tuple(int(c[k]) for k in ['duree_preparation_anesthesie_min',
                'duree_chirurgie_sensibilite_opht_ambulatoire_min' if short else 'duree_chirurgie_tiree_min',
                'duree_reveil_salle_min','duree_rotation_min','duree_sspi_tiree_min'])
        p=self.params[c['specialite']]
        if short:
            sigma=math.sqrt(math.log1p((4.11/10.3)**2))
            surgery=draw(r('surgery'),'lognormal',math.log(10.3)-sigma*sigma/2,sigma)
        elif c['source_durees_operatoires']=='hypothese_v1':
            # Conditional on fixed V1 planned duration, as in V1 generator.
            surgery=logdraw(r('surgery'),c['duree_chirurgie_prevue_min'],.25,10,600)
        else:
            surgery=draw(r('surgery'),c['benchmark_distribution_chirurgie'],
                 c['benchmark_parametre1_chirurgie'],c['benchmark_parametre2_chirurgie'])
        if pd.notna(c['benchmark_ops']):
            mode='outpatient' if c['mode_sejour']=='ambulatoire' else 'inpatient'
            key=(c['benchmark_loc'],c['benchmark_specialite'],mode,str(c['benchmark_ops']).strip().lower())
            s=[draw(r(phase),*self.phase[key+(phase,)]) for phase in PHASES]
            prep,recovery=s[0]+s[1],s[2]+s[3]
        else:
            prep=logdraw(r('prep'),22,.36,5,75)
            recovery=logdraw(r('recovery'),12,.4,3,45)
        if c['source_rotation']=='benchmark_nettoyage_proxy':
            cleaning=draw(r('cleaning'),c['benchmark_distribution_rotation'],
                          c['benchmark_parametre1_rotation'],c['benchmark_parametre2_rotation'])
        else: cleaning=logdraw(r('cleaning'),20,.4,5,70)
        if c['destination_postop']!='SSPI': pacu=0
        elif c['source_sspi'].startswith('HUG'):
            rng=r('pacu')
            while True:
                x=rng.lognormvariate(math.log(135),math.log(194/95)/(2*.6744897501960817))
                if x<=360: break
            pacu=mins(x)
        else: pacu=logdraw(r('pacu'),p['mediane_sspi_min'],.48,10,360)
        return prep,surgery,recovery,cleaning,pacu

def planned(c,short=False):
    surgery=10 if short and c['specialite']=='ophtalmologie' and c['mode_sejour']=='ambulatoire' else c['duree_chirurgie_prevue_min']
    def val(col,default):
        return c[col] if pd.notna(c[col]) else default
    return surgery+val('duree_preparation_prevue_min',22)+val('duree_reveil_prevue_min',12)+val('duree_rotation_prevue_min',20)

class Model:
    def __init__(self,data,days=365,seed=20270101,replay=False,short_opht=False,pacu_add=0):
        self.data=data; self.env=simpy.Environment(); self.horizon=days*1440
        self.seed=seed; self.replay=replay; self.short=short_opht
        self.rooms=[Room(r['salle_id'],r['zone'],r['type_salle'],r['usage']=='urgence_dediee',
                    data.windows[r['salle_id']]) for r in data.rooms]
        self.rooms.sort(key=lambda r:(not r.dedicated,r.id))
        self.queues=defaultdict(deque)
        self.pacu={z:simpy.Resource(self.env,capacity=n+pacu_add) for z,n in data.capacity.items()}
        self.pacu_intervals=defaultdict(list)
        self.logs={}
        self.events=[]
        self.pacu_add=pacu_add
        self.dispatch_pending=False

    def trace(self,c,event,room=None):
        self.events.append(dict(intervention_id=c['intervention_id'],minute=self.env.now,
                                evenement=event,salle_id=room.id if room else None,zone=c['zone']))

    def arrival(self,c):
        yield self.env.timeout(c['arrival'])
        cid=c['intervention_id']
        self.logs[cid]=dict(intervention_id=cid,zone=c['zone'],specialite=c['specialite'],
            urgence=c['urgence'],type_salle_requis=c['type_salle_requis'],destination_postop=c['destination_postop'],
            arrivee=self.env.now,statut='attente_salle')
        self.trace(c,'demande')
        self.queues[(c['zone'],c['type_salle_requis'],int(c['urgence']))].append(c)
        self.dispatch()

    def calendar(self,room):
        for a,b in room.windows:
            if a>=self.horizon: break
            yield self.env.timeout(a-self.env.now)
            room.current=(a,b); room.first=True
            self.dispatch()
            yield self.env.timeout(b-self.env.now)
            room.current=None

    def dispatch(self):
        # Coalesce simultaneous calendar openings, arrivals and room releases.
        if not self.dispatch_pending:
            self.dispatch_pending=True
            self.env.process(self.dispatch_after_batch())

    def dispatch_after_batch(self):
        yield self.env.timeout(0)
        self.dispatch_pending=False
        now=self.env.now
        for room in self.rooms:
            if room.busy or room.current is None: continue
            a,b=room.current
            if not a<=now<b: continue
            key=(room.zone,room.kind)
            q=self.queues[key+(1,)]
            if not q:
                if room.dedicated: continue
                q=self.queues[key+(0,)]
                if not q: continue
                est=planned(q[0],self.short)
                # FIFO; no deliberate start if plan exceeds remainder. Permit a long
                # case exceeding a whole shift as first case at exact opening.
                if est>b-now and not (room.first and now==a and est>b-a): continue
            c=q.popleft()
            room.busy=True;room.first=False
            self.env.process(self.operate(c,room))

    def operate(self,c,room):
        l=self.logs[c['intervention_id']]
        prep,surg,wake,clean,pacu=self.data.durations(c,self.seed,self.replay,self.short)
        start=self.env.now
        l.update(salle_id=room.id,debut_salle=start,statut='en_salle',
                 duree_preparation=prep,duree_chirurgie=surg,duree_reveil=wake,duree_rotation=clean,duree_sspi=pacu,
                 vacation_fin=room.current[1] if room.current else None)
        interval=[start,None];room.intervals.append(interval)
        self.trace(c,'entree_salle',room)
        yield self.env.timeout(prep)
        l['incision']=self.env.now
        self.trace(c,'incision',room)
        yield self.env.timeout(surg)
        l['fermeture']=self.env.now
        self.trace(c,'fermeture',room)
        yield self.env.timeout(wake)
        l['pret_sortie_salle']=self.env.now
        if pacu:
            l['statut']='attente_sspi'
            self.trace(c,'demande_sspi',room)
            res=self.pacu[c['zone']]
            req=res.request()
            yield req
            l['entree_sspi']=self.env.now
            l['statut']='en_sspi'
            self.trace(c,'entree_sspi',room)
            self.env.process(self.recover(c,room,res,req,pacu))
        else:
            l['statut']='termine'
            l['fin_parcours']=self.env.now
            self.trace(c,'sortie_soins_intensifs',room)
        l['sortie_salle']=self.env.now
        self.trace(c,'sortie_salle',room)
        yield self.env.timeout(clean)
        l['fin_rotation']=self.env.now
        interval[1]=self.env.now
        room.busy=False
        self.trace(c,'fin_rotation',room)
        self.dispatch()

    def recover(self,c,room,res,req,pacu):
        l=self.logs[c['intervention_id']]
        interval=[self.env.now,None];self.pacu_intervals[c['zone']].append(interval)
        yield self.env.timeout(pacu)
        interval[1]=self.env.now
        l.update(fin_parcours=self.env.now,statut='termine')
        self.trace(c,'sortie_sspi',room)
        res.release(req)

    def run(self):
        for r in self.rooms: self.env.process(self.calendar(r))
        for c in self.data.cases:
            if c['arrival']<self.horizon: self.env.process(self.arrival(c))
        self.env.run(until=self.horizon)
        return self.results()

    def results(self):
        h=self.horizon
        cases=pd.DataFrame(self.logs.values())
        for col in ['debut_salle','pret_sortie_salle','sortie_salle','entree_sspi','fin_parcours','fin_rotation']:
            if col not in cases: cases[col]=float('nan')
        cases['attente_salle_min']=cases.debut_salle-cases.arrivee
        cases['attente_sspi_min']=cases.entree_sspi-cases.pret_sortie_salle
        cases['attente_salle_borne_min']=cases.debut_salle.fillna(h)-cases.arrivee
        room_rows=[]
        for r in self.rooms:
            ends=[b for a,b in r.windows]
            total=sum(max(0,min(h,b)-a) for a,b in r.windows if a<h)
            inside=outside=0;last=0
            for a,b in r.intervals:
                b=h if b is None else min(b,h)
                assert a>=last and b>=a
                last=b
                ov=0
                for x,y in r.windows[bisect.bisect_right(ends,a):]:
                    if x>=b: break
                    ov+=max(0,min(b,y,h)-max(a,x))
                inside+=ov;outside+=b-a-ov
            assert inside<=total
            room_rows.append(dict(salle_id=r.id,zone=r.zone,type_salle=r.kind,
                minutes_ouvertes=total,minutes_occupees_en_vacation=inside,
                minutes_occupees_hors_vacation=outside,taux_occupation_pct=100*inside/total if total else None))
        rr=pd.DataFrame(room_rows)
        pp=[]
        for z,res in self.pacu.items():
            points=[];occupied=0
            for a,b in self.pacu_intervals[z]:
                b=h if b is None else b
                occupied+=b-a
                points.extend([(a,1),(b,-1)])
            level=peak=0
            for t,d in sorted(points,key=lambda x:(x[0],x[1])):
                level+=d;peak=max(peak,level)
            assert peak<=res.capacity and level==0
            pp.append(dict(zone=z,capacite=res.capacity,pic=peak,minutes_place_occupees=occupied,
                           utilisation_pct=100*occupied/(res.capacity*h)))
        pp=pd.DataFrame(pp)
        started=cases.debut_salle.notna()
        completed=cases.statut.eq('termine')
        assert len(cases)==sum(c['arrival']<h for c in self.data.cases)
        assert int(started.sum())==sum(len(r.intervals) for r in self.rooms)
        assert cases.intervention_id.is_unique
        assert cases.loc[started,'attente_salle_min'].ge(0).all()
        counts=cases.statut.value_counts().to_dict()
        assert sum(counts.values())==len(cases)
        stats=dict(demandes=len(cases),commencees=int(started.sum()),terminees=int(completed.sum()),
            non_commencees=int((~started).sum()),statuts=counts,
            attente_urgences_p90_min=metric(cases.loc[started & cases.urgence.eq(1),'attente_salle_min']),
            attente_electif_p90_min=metric(cases.loc[started & cases.urgence.eq(0),'attente_salle_min']),
            urgences_non_commencees=int((~started & cases.urgence.eq(1)).sum()),
            electifs_non_commences=int((~started & cases.urgence.eq(0)).sum()),
            attente_sspi_p90_min=metric(cases.attente_sspi_min.dropna()),
            cas_sspi_bloques=int(cases.attente_sspi_min.gt(0).sum()),
            cas_sspi_encore_bloques=int(cases.statut.eq('attente_sspi').sum()),
            minutes_blocage_sspi=float(cases.attente_sspi_min.sum()+(
                h-cases.loc[cases.statut.eq('attente_sspi'),'pret_sortie_salle']).sum()),
            occupation_vacations_pct=100*float(rr.minutes_occupees_en_vacation.sum())/float(rr.minutes_ouvertes.sum()),
            heures_hors_vacation=float(rr.minutes_occupees_hors_vacation.sum())/60,
            reports_electifs_au_jour_suivant=int((started & cases.urgence.eq(0) &
                ((cases.debut_salle//1440)>(cases.arrivee//1440))).sum()))
        return stats,cases,rr,pp,pd.DataFrame(self.events)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',required=True,type=Path)
    parser.add_argument('--days',type=int,default=365)
    parser.add_argument('--replications',type=int,default=1)
    parser.add_argument('--seed',type=int,default=20270101)
    parser.add_argument('--replay',action='store_true',help='Use fixed V3 durations for debugging only')
    parser.add_argument('--short-opht',action='store_true',help='Extreme cataract sensitivity')
    parser.add_argument('--pacu-add',type=int,default=0,help='Additional beds in EACH zone; scenario only')
    parser.add_argument('--out',type=Path,default=Path('results/s0'))
    args=parser.parse_args()
    if not 1<=args.days<=365 or args.replications<1 or args.pacu_add<0 or (args.replay and args.replications>1):
        parser.error('Invalid days/replications/capacity; fixed replay only one replication')
    data=InputData(args.data);args.out.mkdir(parents=True,exist_ok=True)
    records=[]
    for i in range(args.replications):
        s=args.seed+i
        stats,cases,rooms,pacu,events=Model(data,args.days,s,args.replay,args.short_opht,args.pacu_add).run()
        rec={'replication':i+1,'seed':s,**stats};records.append(rec)
        print(json.dumps(rec,ensure_ascii=False),flush=True)
        if i==0:
            zone_rows=[]
            for (zone,kind),grp in cases.groupby(['zone','type_salle_requis']):
                unstarted=grp.debut_salle.isna()
                subset=rooms[(rooms.zone==zone)&(rooms.type_salle==kind)]
                zone_rows.append(dict(zone=zone,type_salle=kind,demandes=len(grp),
                    non_commencees=int(unstarted.sum()),urgences_non_commencees=int((unstarted & grp.urgence.eq(1)).sum()),
                    attente_p90_commencees_min=metric(grp.attente_salle_min.dropna()),
                    occupation_pct=100*subset.minutes_occupees_en_vacation.sum()/subset.minutes_ouvertes.sum()))
            pd.DataFrame(zone_rows).to_csv(args.out/'diagnostic_zone_equipement.csv',index=False)
            for n,df in [('interventions_simulees',cases),('salles_simulees',rooms),('sspi_simulee',pacu),('journal_evenements',events)]:
                df.to_csv(args.out/f'{n}.csv',index=False)
    (args.out/'resultats.json').write_text(json.dumps({'jours':args.days,'replay':args.replay,
        'opht_court':args.short_opht,'places_supplementaires_par_zone':args.pacu_add,
        'replications':records},ensure_ascii=False,indent=2))
    df=pd.DataFrame([{k:v for k,v in x.items() if not isinstance(v,dict)} for x in records])
    df.to_csv(args.out/'replications.csv',index=False)
    if len(df)>=2:
        # Descriptive Monte Carlo summaries; no falsely precise CI for small n.
        rows=[]
        for k in df.columns.difference(['replication','seed']):
            s=df[k].dropna()
            rows.append(dict(indicateur=k,n=len(s),moyenne=s.mean(),ecart_type=s.std(ddof=1),
                             q025=s.quantile(.025),q975=s.quantile(.975)))
        pd.DataFrame(rows).to_csv(args.out/'resume_replications.csv',index=False)

if __name__=='__main__':main()
