import unittest
from types import SimpleNamespace
from simulate import Model

def case(i,arrival=0,urgent=0,kind='standard',pacu=True):
    return dict(intervention_id=str(i),zone='adulte',specialite='test',urgence=urgent,
        arrival=arrival,type_salle_requis=kind,destination_postop='SSPI' if pacu else 'soins_intensifs',
        mode_sejour='hospitalisation',duree_chirurgie_prevue_min=10,
        duree_preparation_prevue_min=5,duree_reveil_prevue_min=5,duree_rotation_prevue_min=5)

def fixture(cases,rooms=1,windows=None,capacity=1,dedicated=False,pacu_time=100):
    rs=[dict(salle_id=f'R{i}',zone='adulte',type_salle='standard',
             usage='urgence_dediee' if dedicated else 'mixte') for i in range(rooms)]
    return SimpleNamespace(cases=cases,rooms=rs,windows={r['salle_id']:windows or [(0,1440)] for r in rs},
        capacity={'adulte':capacity},durations=lambda c,*args:(5,10,5,5,pacu_time if c['destination_postop']=='SSPI' else 0))

class TestModel(unittest.TestCase):
    def test_priority_simultaneous(self):
        s,c,*_=Model(fixture([case(1,pacu=False),case(2,urgent=1,pacu=False)]),1).run()
        starts=c.set_index('intervention_id').debut_salle
        self.assertEqual(starts['2'],0)
        self.assertEqual(starts['1'],25)

    def test_pacu_blocks_room(self):
        s,c,r,p,e=Model(fixture([case(1),case(2)],rooms=2),1).run()
        self.assertEqual(s['cas_sspi_bloques'],1)
        self.assertEqual(s['minutes_blocage_sspi'],100)
        self.assertEqual(sorted(c.fin_rotation),[25,125])
        self.assertEqual(p.pic.iloc[0],1)

    def test_dedicated_refuses_elective(self):
        s,*_=Model(fixture([case(1),case(2,urgent=1)],dedicated=True),1).run()
        self.assertEqual(s['commencees'],1)
        self.assertEqual(s['electifs_non_commences'],1)

    def test_horizon_censoring_and_overtime(self):
        s,c,r,*_=Model(fixture([case(1,arrival=99,urgent=1,pacu=False),case(2,arrival=100)],
                               windows=[(0,100)]),1).run()
        self.assertEqual(s['commencees'],1)
        self.assertEqual(s['non_commencees'],1)
        self.assertEqual(r.minutes_occupees_hors_vacation.iloc[0],24)
        self.assertEqual(c.loc[c.intervention_id=='2','attente_salle_borne_min'].iloc[0],1340)

    def test_end_of_horizon_running(self):
        s,c,r,*_=Model(fixture([case(1,arrival=1430,urgent=1)],windows=[(0,1440)]),1).run()
        self.assertEqual(s['commencees'],1)
        self.assertEqual(s['terminees'],0)
        self.assertEqual(r.minutes_occupees_en_vacation.iloc[0],10)

if __name__=='__main__': unittest.main()
