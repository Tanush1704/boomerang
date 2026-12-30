"""Boundary, accounting and real-development portfolio checks."""
import itertools
import unittest
from dataclasses import replace

import numpy as np
import pandas as pd
import business_optimisation as m


class Economics(unittest.TestCase):
    def test_schedule(self):
        s = m.Scenario()
        for name,face,expected,k in [("Ten",4,1,1),("Twenty",8,2,1),("Capped",4,1,1),
                                     ("Taper",12,2.5,2),("Reminder first",4,.5,2)]:
            full,cost,n,delta = m.terms(name,40,s)
            self.assertAlmostEqual(full,face)
            self.assertAlmostEqual(cost,expected)
            self.assertEqual(n,k)
            self.assertEqual(delta,.04)
        self.assertEqual(m.terms("Withdrawal",40,s),(0,0,0,0))
        self.assertEqual(m.terms("Ten",40,replace(s,windows=2))[:3],(8,1.5,2))
        self.assertEqual(m.terms("Ten",40,replace(s,funding=.5))[:2],(2,.5))

    def test_uncertain_instruments(self):
        s = m.Scenario()
        for name in m.EXTRAS:
            with self.assertRaises(ValueError):
                m.terms(name,40,s)
            self.assertEqual(m.terms(name,40,replace(s,extra_delta=0))[-1],0)

    def test_invalid(self):
        for kw in [dict(capacity=-1),dict(windows=5),dict(redemption=1.1),
                   dict(funding=-.1),dict(menu=("Missing",)),dict(margin=np.nan)]:
            with self.assertRaises(ValueError):
                m.Scenario(**kw)
        self.assertEqual(m.Scenario(normalised=True,budget=50).cents(1911),9555)


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = m.load()
        cls.s = m.Scenario()
        cls.a = m.candidates(cls.d,cls.s)

    def test_scope(self):
        self.assertEqual(len(self.d),9581)
        self.assertTrue(self.a.contact.all())
        self.assertTrue(self.a.loc[self.a.instrument.isin(m.DISCOUNTS),"action"].eq("Percentage").all())
        self.assertTrue(self.a.observed_cost.isna().all())
        self.assertTrue(self.a.causal_effect_status.eq("unknown").all())
        with self.assertRaises(ValueError):
            m.candidates(self.d.head(1).assign(cut=561),self.s)
        with self.assertRaises(ValueError):
            m.price(self.d.head(1),"Ten",replace(self.s,response=6))

    def test_no_double_counting(self):
        d = self.d.loc[self.d.action.eq("Percentage")]
        a = m.price(d,"Ten",self.s)
        b = m.price(d.assign(Forest=1,prob=1,recovery=1),"Ten",replace(self.s,baseline=.5))
        np.testing.assert_allclose(a.net,b.net)
        np.testing.assert_allclose(a.break_even*a.unit_value,a.cost)
        np.testing.assert_allclose(a.gross_increment,a.unit_value*.04)
        self.assertTrue((a.reserve>=100*a.cost-1e-8).all())

    def test_pass(self):
        for s in [replace(self.s,budget=0),replace(self.s,capacity=0),
                  replace(self.s,response=0),replace(self.s,response=-.5),
                  replace(self.s,margin=0)]:
            self.assertTrue(m.allocate(self.d,s).empty)

    def test_constraints(self):
        for method in m.BASELINES:
            z = m.allocate(self.d,self.s,method)
            self.assertFalse(z.duplicated(m.policy.KEY).any())
            self.assertTrue(z.groupby("cut").reserve.sum().le(10000).all())
            self.assertTrue(z.groupby("cut").slots.sum().le(250).all())
        guard = m.allocate(self.d,replace(self.s,conservative=True))
        self.assertTrue(guard.groupby("cut").cost.sum().le(25+1e-7).all())

    def test_exact_small_problem(self):
        # Enumerate choices for four actual high-risk decisions at one origin.
        a = self.a[(self.a.cut==280) & self.a.action.eq("Percentage")]
        a = a[a.h.isin(a.h.unique()[:4])]
        s = replace(self.s,capacity=3,budget=6)
        values = []
        groups = [[None,*g.index] for _,g in a.groupby("h")]
        for combo in itertools.product(*groups):
            z = a.loc[[i for i in combo if i is not None]]
            if z.reserve.sum()<=600 and z.slots.sum()<=3:
                values.append(z.net.sum())
        self.assertAlmostEqual(m.choose(a,4,s).net.sum(),max(values))

    def test_determinism_and_response_reversal(self):
        d = self.d[self.d.cut==280]
        a = m.allocate(d,self.s)
        b = m.allocate(d.iloc[::-1],self.s)
        pd.testing.assert_frame_equal(a,b)
        self.assertFalse(a.instrument.eq("Twenty").any())
        self.assertTrue(m.allocate(d,replace(self.s,twenty_bonus=.04)).instrument.eq("Twenty").any())

    def test_common_universe(self):
        s = replace(self.s,budget=300,capacity=500)
        z = m.allocate(self.d,s,"Equal")
        self.assertEqual(len(z),2011)
        self.assertEqual(z.reserve.sum(),40220)
        self.assertEqual(m.metrics(self.d,z,s)["homes"],z.h.nunique())

    def test_threshold_replay(self):
        replay = m.policy.decide(self.d)
        self.assertTrue(replay.action.equals(self.d.action))
        for floor,total in [(.35,110),(.65,141)]:
            d = m.policy.decide(self.d,cfg=m.policy.Config(floor=floor))
            self.assertEqual(d.hypothetical_benefit.sum(),total)

    def test_reject_ineligible_policy(self):
        with self.assertRaises(ValueError):
            m.candidates(self.d.assign(policy="Uniform"),self.s)
        with self.assertRaises(ValueError):
            m.candidates(self.d.assign(contact=True),self.s)

    def test_expected_spend_and_full_liability_are_separate(self):
        # One real candidate, with a low redemption assumption to separate the limits.
        s = replace(self.s, conservative=True, redemption=.05, loss_fraction=.25)
        row = self.d[self.d.action.eq("Percentage")].nlargest(1,"value112")
        a = m.price(row,"Ten",s)
        expected = a.cost.iloc[0]
        full = a.reserve.iloc[0]/100
        self.assertLess(expected,full*.25)
        self.assertEqual(len(m.choose(a,1,replace(s,budget=full))),1)
        # Expected spending still fits when the full reserve misses by one cent.
        self.assertLess(expected,(full-.01)*.25)
        self.assertTrue(m.choose(a,1,replace(s,budget=full-.01)).empty)
        # Full reserve fits but the expected-spending constraint binds.
        self.assertTrue(m.choose(a,1,replace(s,budget=full,loss_fraction=0)).empty)

    def test_budget_chart_uses_wave_settings(self):
        keys = ["a","b","c","d"]
        settings = pd.DataFrame(dict(budget=[25,100,200,300],capacity=[250,250,250,500],
                                     method="Risk",normalised=False),index=keys)
        results = pd.DataFrame(dict(budget=[125,500,1000,1500],net=[1,2,3,4]),index=keys)
        chart = m.budget_comparison({"assumptions":settings.iloc[::-1],"baselines":results})
        self.assertEqual(chart.index.tolist(),[(25,250),(100,250),(200,250),(300,500)])
        self.assertEqual(chart.Risk.tolist(),[1,2,3,4])
