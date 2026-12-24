import unittest,pandas as pd
from analytics import validate,paired
class ContractTest(unittest.TestCase):
    def setUp(self):
        self.d=pd.DataFrame([dict(scenario=s,seed=i,replication=i,terminees=9,non_commencees=1,heures_hors_vacation=1,minutes_blocage_sspi=0,attente_urgences_p90_min=10,demandes=10,commencees=9,occupation_vacations_pct=70) for s in ['A','B'] for i in [1,2]])
    def test_valid(self):self.assertEqual(len(validate(self.d,{'n_replications':2})),4)
    def test_missing_seed(self):
        with self.assertRaises(ValueError):validate(self.d.iloc[:-1])
    def test_n_wrong(self):
        with self.assertRaises(ValueError):validate(self.d,{'n_replications':3})
    def test_duplicate(self):
        with self.assertRaises(ValueError):validate(pd.concat([self.d,self.d.iloc[:1]]))
    def test_nan(self):
        self.d['terminees'] = self.d['terminees'].astype(float)
        self.d.loc[0,'terminees']=float('nan')
        with self.assertRaises(ValueError):validate(self.d)
    def test_inf(self):
        self.d['heures_hors_vacation'] = self.d['heures_hors_vacation'].astype(float)
        self.d.loc[0,'heures_hors_vacation']=float('inf')
        with self.assertRaises(ValueError):validate(self.d)
    def test_invalid_rate(self):
        self.d.loc[0,'occupation_vacations_pct']=101
        with self.assertRaises(ValueError):validate(self.d)
    def test_conservation(self):
        self.d.loc[0,'commencees']=8
        with self.assertRaises(ValueError):validate(self.d)
    def test_no_silent_pair_drop(self):
        with self.assertRaises(ValueError):paired(self.d.iloc[:-1],['A','B'],'A','terminees')
    def test_horizon(self):
        self.d['jours']=[30,30,31,30]
        with self.assertRaises(ValueError):validate(self.d,{'n_replications':2,'jours':30})
