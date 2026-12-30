"""Temporal and evidence checks for Phase 9."""
import unittest

import duckdb
import numpy as np
import pandas as pd

import incentive_dependency as m


class Boundary(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("""CREATE TABLE visits AS
            SELECT h,d,2 n,1 a,0 coupons,1 retailers,1 variety,3 sales,
                   d-lag(d) OVER(PARTITION BY h ORDER BY d) gap
            FROM (VALUES (1,100),(1,128),(1,157),(1,185),(1,213),
                         (2,140),(2,169),(3,500),(3,529),(3,530)) v(h,d)""")
        self.db.execute("CREATE TABLE red(h INT,d INT)")
        self.db.execute("CREATE TABLE assigned(h INT,e INT)")

    def test_gap_and_edges(self):
        a = m.episodes(self.db)
        self.assertEqual(set(a.t),{157,169,529})
        z = m.outcomes(self.db,a,56).set_index("h")
        self.assertEqual(z.loc[1,"days"],2)
        self.assertEqual(z.loc[1,"sustained"],1)
        self.assertEqual(z.loc[1,"relapse"],0)
        self.assertEqual(z.loc[2,"days"],0)
        self.assertEqual(z.loc[2,"relapse"],1)
        self.assertTrue(pd.isna(z.loc[3,"sustained"]))
        self.assertTrue(pd.isna(z.loc[3,"days"]))

    def test_future_mutation(self):
        a = m.episodes(self.db)
        prior = m.history(self.db,a)
        self.db.execute("INSERT INTO visits VALUES(2,174,2,1,0,1,1,3,5),(2,206,2,1,0,1,1,3,32)")
        self.db.execute("INSERT INTO red VALUES(2,175)")
        self.db.execute("INSERT INTO assigned VALUES(2,176)")
        pd.testing.assert_frame_equal(prior,m.history(self.db,a))
        self.assertEqual(m.outcomes(self.db,a,56).set_index("h").loc[2,"sustained"],1)

    def test_locked(self):
        a = m.episodes(self.db).assign(t=561)
        with self.assertRaises(ValueError):
            m.history(self.db,a)
        with self.assertRaises(ValueError):
            m.outcomes(self.db,a,56)
        with self.assertRaises(ValueError):
            m.score(a,505,560)


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = m.connect()
        cls.addClassCleanup(cls.db.close)
        cls.x,cls.c,cls.z = m.cohorts(cls.db)

    def test_day_and_assignment_grains(self):
        self.assertEqual(len(self.x),5682)
        self.assertFalse(self.x.duplicated(["h","t"]).any())
        self.assertEqual(len(self.c),4259)
        self.assertFalse(self.c.duplicated(["h","campaign"]).any())
        self.assertEqual(self.c.uses.gt(0).sum(),508)
        self.assertEqual(self.db.execute("""SELECT count(*) FROM red JOIN assigned
            USING(h,campaign) WHERE d NOT BETWEEN s AND e""").fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT max(d) FROM visits").fetchone()[0],560)

    def test_windows_and_trajectory_denominators(self):
        for w in m.WINDOWS:
            z = m.outcomes(self.db,self.c,w)
            self.assertTrue(z.sustained.isna().eq(z.t+w>560).all())
            self.assertEqual(len(z),len(self.c))
        for anchors in (self.x,self.c):
            a = m.trajectories(self.db,anchors)
            self.assertTrue(a.with_plain.le(a.active).all())
            self.assertTrue(a.with_adjustment.le(a.active).all())
            self.assertTrue(a.groupby("kind").events.nunique().eq(1).all())
        self.assertEqual(self.z.sustained.sum(),2658)

    def test_prediction_maturity(self):
        for start,stop in m.FOLDS:
            a = m.score(self.z,start,stop)
            altered = self.z.copy()
            altered.loc[altered.t+56>=start,"sustained"] = np.nan
            altered.loc[altered.t>stop,m.BASE] = 999
            pd.testing.assert_frame_equal(a,m.score(altered,start,stop),check_exact=True)
            self.assertTrue(self.z.loc[a.index].t.between(start,stop).all())

    def test_all_assignment_followup(self):
        d = m.audit(self.db)
        self.assertEqual(d["redemptions"].events.sum(),1313)
        self.assertEqual(d["redemptions"].query("not eligible").events.sum(),185)
        r = m.campaign_follow(self.db,self.c)
        self.assertEqual(r.n.sum(),2798)
        self.assertTrue(r.loc[r.group=="Redeemed","adjusted"].eq(1).all())

    def test_preceding_phase_alignment(self):
        recent = m.snapshot(self.db)
        a = m.overlays(recent,m.previous())
        self.assertEqual(len(a),1079)
        self.assertFalse(a.duplicated(["t","h"]).any())
        self.assertTrue(a.t.isin(m.CUTS[1:]).all())
        self.assertTrue(a.Forest.between(0,1).all())
        self.assertTrue(a.Logistic.isna().eq(a.high_Logistic.isna()).all())
        self.assertFalse(set(m.BASE+m.EXTRA)&{"future_share","sustained","relapse","days"})
