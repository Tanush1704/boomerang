"""Phase 4 boundary tests and approved release controls."""
import unittest

import duckdb
import pandas as pd

import churn as c


class BoundaryTests(unittest.TestCase):
    def test_future_only_and_inclusive_end(self):
        a = pd.DataFrame({"cut":[224]*4, "wait_days":[1,56,57,None]})
        self.assertEqual(c.target(a,56).tolist(),[False,False,True,True])

    def test_purge_both_classes(self):
        a = pd.DataFrame({"cut":[336,337,391,392,504,505,532],
                          "wait_days":[1,1,None,None,56,None,1]})
        self.assertEqual(c.target(a,56).isna().tolist(),[False,True,True,False,False,True,True])
        self.assertFalse(c.target(a,28).isna().iloc[-1])

    def test_history_and_personal_threshold(self):
        with duckdb.connect() as db:
            db.execute("""CREATE TABLE dev AS SELECT 1 h,unnest([1,33,65,97,129,161,201]) d,
                'grocery' activity,1 quantity""")
            before = c.snapshots(db,cuts=(160,161,224))
            self.assertTrue(pd.isna(before.personal.iloc[0]))
            self.assertEqual(before.personal.iloc[1],90)
            self.assertEqual(before.frequency.iloc[-1],3)
            db.execute("INSERT INTO dev VALUES (1,225,'grocery',1),(1,561,'grocery',1)")
            after = c.snapshots(db,cuts=(160,161,224))
            pd.testing.assert_frame_equal(before.drop(columns="wait_days"),after.drop(columns="wait_days"))
            self.assertNotEqual(c.target(before,56).iloc[-1],c.target(after,56).iloc[-1])

    def test_window_edges_and_entry(self):
        with duckdb.connect() as db:
            db.execute("""CREATE TABLE dev AS SELECT 1 h,unnest([112,113,141,169,224,224]) d,
                'grocery' activity,1 quantity""")
            a = c.snapshots(db,cuts=(224,))
            self.assertTrue(c.eligible(a,"4 spread").iloc[0])
            self.assertEqual((a.frequency.iloc[0],a.blocks.iloc[0],a.recency.iloc[0]),(4,4,0))
            db.execute("DELETE FROM dev WHERE d<=113")
            db.execute("INSERT INTO dev VALUES (1,114,'grocery',1)")
            self.assertFalse(c.eligible(c.snapshots(db,cuts=(224,)),"4").iloc[0])
            with self.assertRaises(ValueError):
                c.snapshots(db,cuts=(561,))


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with c.eda.connect() as db:
            cls.frame = c.snapshots(db)

    def test_class_totals(self):
        a = self.frame
        self.assertFalse(a.duplicated(["h","cut"]).any())
        y = c.target(a[c.eligible(a,"4")],56)
        self.assertEqual((y.count(),y.sum(),(~y).sum()),(11357,475,10882))
        self.assertTrue((c.target(a,56)<=c.target(a,28)).all())

    def test_alert_constraints(self):
        a = self.frame
        self.assertTrue(a.personal.dropna().between(28,90).all())
        self.assertTrue((a.loc[c.eligible(a,"4 spread"),"recency"]<56).all())
        self.assertEqual(c.alerts(a).alerts.tolist(),[808,364,167,596])
        self.assertEqual(c.persistence(a).starts.tolist(),[7501]*3)
