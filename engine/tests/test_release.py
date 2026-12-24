import unittest
from study import residual,OnCallModel,ReleaseOptimizer,diagnostic
from simulate import Room
from test_simulate import case,fixture
from optimize import solve_day,check_plan

class TestRelease(unittest.TestCase):
    def test_residual_busy_room(self):
        m=ReleaseOptimizer(fixture([],rooms=2,capacity=4),days=1)
        for r in m.rooms:r.current=(480,1020)
        m.rooms[0].busy=True
        m.pacu['adulte'].request()
        pools,beds,busy,occupied=residual(m,'adulte',480)
        self.assertEqual(pools,{'standard':1});self.assertEqual((beds,busy,occupied),(1,1,1))
    def test_zero_residual_sspi(self):
        j=dict(id='a',kinds=['standard'],d=10,offset=8,pacu=5,weight=100,age=0)
        plan,_=solve_day([j],{'standard':1},0,0,1)
        self.assertEqual(plan,[])
    def test_censored_urgencies(self):
        m=OnCallModel(fixture([case(1,urgent=1,kind='robot')]),days=1)
        _,c,*_=m.run()
        # fixture has no compatible room on purpose
        r=diagnostic(c)[0];self.assertEqual(r['non_commencees'],1);self.assertEqual(r['max_borne_min'],1440)
    def test_oncall_urgent_only(self):
        f=fixture([case(1,arrival=0,urgent=1,kind='robot',pacu=False),case(2,arrival=0,urgent=0,kind='robot',pacu=False)],rooms=2,windows=[(480,1020)])
        f.rooms[0]['type_salle']='robot';f.rooms[1]['type_salle']='hybride'
        _,c,*_=OnCallModel(f,days=1,oncall=True).run()
        starts=c.set_index('intervention_id').debut_salle
        self.assertEqual(starts['1'],0);self.assertEqual(starts['2'],480)
    def test_outside_plan_urgent_priority(self):
        f=fixture([case(1,arrival=480,urgent=1,pacu=False),case(2,arrival=480,pacu=False)],windows=[(480,1020)],capacity=4)
        # no PACU cases so expected_pacu does not need source data
        _,c,*_=ReleaseOptimizer(f,days=1,policy='GREEDY_final').run()
        self.assertEqual(c.loc[c.intervention_id.eq('1'),'debut_salle'].iloc[0],480)
