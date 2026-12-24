import unittest
from optimize import solve_day,check_plan,compatible,starts
class TestOptimizer(unittest.TestCase):
    def test_capacity_and_pacu(self):
        jobs=[dict(id=str(i),kinds=['standard'],d=10,offset=8,pacu=12,weight=100,age=0) for i in range(8)]
        plan,info=solve_day(jobs,{'standard':2},1,reserve=2,solver_seconds=1)
        self.assertTrue(plan)
        check_plan(jobs,plan,{'standard':2},1,2)
        self.assertGreaterEqual(info['objective'],info['greedy_objective'])
    def test_one_way_and_long(self):
        self.assertEqual(compatible('standard',{'standard':1,'robot':1,'hybride':1},True),['standard','robot','hybride'])
        self.assertEqual(compatible('robot',{'standard':1},True),[])
        job=dict(id='long',kinds=['standard'],d=37,offset=36,pacu=0,weight=100,age=0)
        self.assertEqual(starts(job,2),[0])
        plan,info=solve_day([job],{'standard':1},1)
        self.assertEqual(plan,[('long','standard',0)])
    def test_age_weight(self):
        jobs=[dict(id=i,kinds=['standard'],d=36,offset=35,pacu=0,weight=w,age=0) for i,w in [('old',200),('new',100)]]
        plan,info=solve_day(jobs,{'standard':1},1,2,1)
        self.assertEqual(plan,[('old','standard',0)])
    def test_empty(self):
        self.assertEqual(solve_day([],{'standard':1},1)[0],[])
if __name__=='__main__':unittest.main()
