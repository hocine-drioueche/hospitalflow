import unittest
from collections import deque
from types import SimpleNamespace
from compare import PolicyModel, ci
from simulate import Room
from test_simulate import case, fixture

class TestPolicies(unittest.TestCase):
    def test_fifo_baseline(self):
        f=fixture([case(1,pacu=False),case(2,urgent=1,pacu=False)])
        s,c,*_=PolicyModel(f,1).run()
        starts=c.set_index('intervention_id').debut_salle
        self.assertEqual(starts['2'],0)
        self.assertEqual(starts['1'],25)

    def test_bypass_bound(self):
        m=PolicyModel(fixture([]),1,lookahead=12,max_bypass=3)
        room=Room('r','adulte','standard',False,[])
        room.first=False
        long=case(1);long['duree_chirurgie_prevue_min']=100
        q=deque([long]+[case(i) for i in range(2,7)])
        for i in range(2,5):
            self.assertEqual(m.select_elective(q,room,0,50,5)['intervention_id'],str(i))
        self.assertIsNone(m.select_elective(q,room,0,50,5))
        self.assertEqual(m.bypasses['1'],3)
        self.assertEqual(m.select_elective(q,room,0,200,5)['intervention_id'],'1')

    def test_flex_one_way(self):
        f=fixture([case(1,pacu=False),case(2,kind='robot',pacu=False)],rooms=2)
        f.rooms[1]['type_salle']='hybride'
        # Standard uses its own room first, second standard uses free hybrid room.
        f.cases=[case(1,pacu=False),case(3,pacu=False),case(2,kind='robot',pacu=False)]
        s,c,*_=PolicyModel(f,1,flex=True).run()
        self.assertEqual(s['cas_standard_en_salle_specialisee'],1)
        self.assertEqual(s['non_commencees'],1)
        self.assertEqual(c.loc[c.intervention_id=='2','statut'].iloc[0],'attente_salle')

    def test_specialist_urgent_priority(self):
        f=fixture([case(1,urgent=1,pacu=False),case(2,urgent=1,kind='robot',pacu=False)],rooms=1)
        f.rooms[0]['type_salle']='robot'
        s,c,*_=PolicyModel(f,1,flex=True).run()
        self.assertEqual(c.set_index('intervention_id').debut_salle['2'],0)
        self.assertEqual(c.set_index('intervention_id').debut_salle['1'],25)
    def test_ic_single(self):
        self.assertIsNone(ci([1])['ic95_bas'])
        self.assertEqual(ci([3,3,3])['ic95_haut'],3)
if __name__=='__main__':unittest.main()
