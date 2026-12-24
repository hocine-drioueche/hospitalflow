import unittest
from analytics import ROOT, load_experiment, paired, summary, pareto
from streamlit.testing.v1 import AppTest
class DashboardTest(unittest.TestCase):
    def test_campaigns(self):
        for key in ('annuel_politiques','mensuel_opt_v1','mensuel_robuste'):
            df,meta=load_experiment(key)
            self.assertTrue(df.groupby('scenario').size().eq(10).all())
            self.assertFalse(df.duplicated(['scenario','seed']).any())
    def test_final_campaigns(self):
        for key,n in [('final_optimisation',10),('final_urgences',10),('final_sensibilites',20)]:
            df,meta=load_experiment(key)
            self.assertTrue(df.groupby('scenario').size().eq(n).all())
            self.assertTrue(df.taux_parcours_termines_pct.between(0,100).all())
    def test_annual_reference(self):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
        app.sidebar.selectbox[0].set_value('annuel_politiques').run()
        self.assertEqual(app.selectbox(key='ref_annuel_politiques').value,'S0')
        app.radio[0].set_value('Analyse des scénarios').run()
        self.assertFalse(app.exception)
    def test_paired_statistics(self):
        df,_=load_experiment('mensuel_robuste')
        d=paired(df,['S3','OPT_V1'],'S3','terminees').iloc[0]
        self.assertAlmostEqual(d['mean'],107.4,places=6)
        self.assertEqual(d['n'],10)
        self.assertAlmostEqual(summary(df,['OPT_V1'],'heures_hors_vacation').iloc[0]['mean'],133.76666666666665,places=1)
        self.assertFalse(pareto(df).empty)
    def test_all_pages(self):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric),4)
        for page in ['Analyse des scénarios','Activité et benchmark','Flux et ressources','Urgences et contraintes','Exploration SQL','Méthodologie']:
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception,page)
    def test_filters(self):
        app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
        app.sidebar.selectbox[0].set_value('mensuel_robuste').run()
        app.selectbox(key='ref_mensuel_robuste').set_value('S3').run()
        self.assertFalse(app.exception)
        app.multiselect(key='scs_mensuel_robuste').set_value(['S3','R1_equilibre']).run()
        self.assertFalse(app.exception)
        app.radio[0].set_value('Flux et ressources').run()
        app.selectbox[0].set_value('R1_final').run()
        app.slider[0].set_value(7).run()
        self.assertFalse(app.exception)
if __name__=='__main__':unittest.main()
