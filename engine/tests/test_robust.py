import unittest
from robust import pad_jobs,solve_robust,parts,RobustModel
from optimize import check_plan,SHIFT
from simulate import Room
from test_simulate import case,fixture

class TestRobust(unittest.TestCase):
    def test_padding_does_not_create_overtime(self):
        q=[dict(id='x',kinds=['standard'],d=35,offset=34,pacu=5,weight=100,age=0)]
        j=pad_jobs(q,.15)[0]
        self.assertEqual(j['d'],SHIFT)
        self.assertEqual(j['base_d'],35)
        self.assertLessEqual(j['offset'],j['d'])

    def test_multicriteria_and_feasibility(self):
        q=[dict(id=str(i),kinds=['standard'],d=10,offset=8,pacu=12,weight=100,age=0) for i in range(8)]
        jobs=pad_jobs(q,.1)
        plan,info=solve_robust(jobs,{'standard':2},2,3,2000,2500,1)
        self.assertTrue(plan)
        check_plan(jobs,plan,{'standard':2},2,3)
        self.assertGreaterEqual(info['objective'],info['greedy_objective'])
        self.assertEqual(info['objective'],parts(jobs,plan,3,2000,2500)['score'])

    def test_swap_respects_release_and_limit(self):
        m=RobustModel(fixture([]),1,swap_limit=1)
        r=Room('r','adulte','standard',False,[])
        r.first=False
        c1,c2,c3=case(1),case(2),case(3)
        p=[(0,c1,{'duree_protegee_min':100}),(60,c2,{'duree_protegee_min':20})]
        self.assertIsNone(m.pick(p,r,40,0,100)[0])
        self.assertEqual(m.pick(p,r,60,0,100)[0]['intervention_id'],'2')
        p.append((60,c3,{'duree_protegee_min':20}))
        self.assertIsNone(m.pick(p,r,60,0,100)[0])
        self.assertEqual(m.bypasses['1'],1)
if __name__=='__main__':unittest.main()
