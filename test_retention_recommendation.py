"""Candidate integrity, lifecycle boundaries and development integration."""
import unittest
import pandas as pd
import retention_recommendation as m


class Lifecycle(unittest.TestCase):
    def test_cap(self):
        s = m.advance(m.Stage(),14,True,0)
        for day,name in [(28,"Initial"),(42,"Continued"),(56,"Withdrawal")]:
            s = m.advance(s,day,True,0,authorised=True)
            self.assertEqual(s.name,name)
        self.assertEqual(m.advance(s,100,False,3),s)
        p = m.advance(s,100,False,3,ended=True)
        self.assertEqual(m.advance(p,156,True,0).name,"Reassessment")

    def test_taper(self):
        s = m.advance(m.Stage("Reminder"),14,True,0,authorised=True)
        self.assertEqual(s.rate,.2)
        reduced = m.advance(s,28,False,2,authorised=True)
        self.assertEqual(reduced.rate,.1)
        self.assertEqual(m.advance(reduced,42,True,0,authorised=True).rate,0)
        self.assertEqual(m.advance(s,56,True,0,authorised=True).rate,0)
        self.assertEqual(m.advance(s,15,True,0).rate,0)

    def test_configuration(self):
        with self.assertRaises(ValueError):
            m.Schedule(reduced=.4)
        with self.assertRaises(ValueError):
            m.Config(top=0)
        self.assertEqual(m.catalogue({"Cashback":3}).cost.sum(),3)
        self.assertEqual(m.catalogue().cost.count(),0)


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x = m.intelligence()
        cls.d = m.decide(cls.x)

    def test_keys(self):
        self.assertEqual(len(self.d),9581)
        self.assertFalse(self.d.duplicated(m.KEY).any())
        self.assertFalse({"wait_days","hit","y","sustained"} & set(self.x))
        with self.assertRaises(ValueError):
            m.decide(self.x.head(1).assign(cut=561))
        with self.assertRaises(ValueError):
            m.observe(self.x.head(1).assign(cut=505))

    def test_recovery(self):
        d = self.d
        self.assertEqual(d.recovery.count(),878)
        self.assertTrue(d.loc[d.recovery.notna(),"t"].notna().all())
        self.assertTrue((d.cut-d.t).dropna().between(0,27).all())
        self.assertTrue(d.action.eq("Recovery monitoring").equals(d.t.notna()))

    def test_targets(self):
        d = self.d
        self.assertTrue(d.loc[d.target_item.notna(),"level"].eq("Product").all())
        self.assertTrue(d.loc[d.action.eq("Category"),"level"].eq("Category").all())
        self.assertTrue(d.loc[d.target_cat.notna(),"repeat_gaps"].ge(5).all())
        self.assertFalse(d.loc[d.conflict,"contact"].any())
        self.assertTrue(d.loc[d.action.eq("Reengage"),"high_Logistic"].eq(True).all())

    def test_no_automatic_discount(self):
        d = self.d
        self.assertTrue(d.loc[d.hypothetical_benefit,"risk_flag"].all())
        self.assertFalse(d.loc[d.high_share,"hypothetical_benefit"].any())
        self.assertLess(d.hypothetical_benefit.sum(),d.risk_flag.sum())
        self.assertTrue(m.decide(self.x,cfg=m.Config(offer="Cashback")).action.eq("Cashback")
                        .equals(d.hypothetical_benefit))

    def test_replay(self):
        d = self.d
        pd.testing.assert_series_equal(m.decide(self.x.assign(y=1)).action,d.action)
        pd.testing.assert_series_equal(m.decide(self.x[self.x.cut==280]).action,d[d.cut==280].action)
        self.assertFalse(m.decide(self.x,"None").contact.any())
        self.assertTrue(m.decide(self.x,"Uniform").contact.all())
        self.assertTrue(d.action.isin(m.catalogue().action).all())
        self.assertFalse(d[["reason","alternative","quality","review_if"]].isna().any().any())
