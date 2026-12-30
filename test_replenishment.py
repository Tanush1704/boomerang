"""Phase 8 boundary fixtures plus real development integration tests."""
import unittest

import duckdb
import numpy as np
import pandas as pd

import replenishment as rp


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("""CREATE TABLE product AS
            SELECT h,'D' dept,'C' cat,11 item,d,1.0::DOUBLE units
            FROM range(1,6) h(h) CROSS JOIN
            (VALUES (80),(140),(154),(168),(182),(196),(210),(224)) days(d)""")

    def test_future_mutation_and_censoring(self):
        a = rp.history(self.db,224,"product")
        self.assertTrue(a.elapsed.eq(0).all())
        self.assertTrue(a.gaps.eq(7).all())
        self.assertTrue(a.median_gap.eq(14).all())
        self.assertTrue(rp.follow_up(self.db,a,224,"product").isna().all())
        self.db.execute("""INSERT INTO product VALUES
            (1,'D','C',11,231,99),(2,'D','C',11,238,1),
            (3,'D','C',11,252,1),(4,'D','C',11,253,1),
            (5,'D','C',12,225,1)""")
        pd.testing.assert_frame_equal(a,rp.history(self.db,224,"product"),check_exact=True)
        wait = rp.follow_up(self.db,a,224,"product")
        self.assertEqual([wait.le(w).sum() for w in rp.WINDOWS],[1,2,3])
        self.assertEqual(wait.isna().sum(),2)

    def test_locked_dates(self):
        for t in (0, 505, 533, 560, 616):
            with self.assertRaises(ValueError):
                rp.history(self.db,t,"product")
            with self.assertRaises(ValueError):
                rp.follow_up(self.db,None,t,"category")

    def test_routing_and_abstention(self):
        a = rp.history(self.db,224,"product")
        p = a.assign(logistic14=[.4,.9,.1,.1,.1],gaps=[5,1,1,1,1])
        c = a.assign(item=0,logistic14=[.7,.4,.2,.1,.1],gaps=[6,6,1,1,1],
                     popularity=[200,200,200,50,200],pooled14=[.3,.3,.3,.3,.01])
        z = rp.hierarchy(p,c)
        self.assertEqual(list(z.level),["Product","Category","Broad","Abstain","Abstain"])
        self.assertTrue(z.item.iloc[1:].isna().all())
        self.assertTrue(z.prob.iloc[3:].isna().all())

    def test_slots_stable(self):
        a = rp.history(self.db,224,"product")
        b = pd.concat([a.assign(item=i) for i in range(5)],ignore_index=True)
        rank = rp.ranks(b,b.elapsed)
        np.testing.assert_array_equal(rank,rp.ranks(b,b.elapsed))
        self.assertEqual((rank<=3).sum(),15)
        self.assertTrue(b.loc[rank==1,"h"].is_unique)


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with rp.connect() as db:
            pieces = []
            for t in (224,280,336):
                x = rp.history(db,t,"category")
                x["wait_days"] = rp.follow_up(db,x,t,"category")
                pieces.append(x)
            cls.data = pd.concat(pieces,ignore_index=True)
            cls.products = rp.history(db,280,"product")

    def test_prior_cohort(self):
        approved = duckdb.read_parquet("data/features/X.parquet").df()
        for t,a in self.data.groupby("cut"):
            self.assertEqual(set(a.h),set(approved.loc[approved.cut==t,"h"]))
            self.assertFalse(a.duplicated(rp.KEY).any())
        self.assertEqual(set(self.products.h),set(approved.loc[approved.cut==280,"h"]))
        self.assertEqual(len(self.products),261026)

    def test_prediction_isolation(self):
        a = self.data[self.data.h<=250].copy()
        a["age_band"] = np.digitize(a.elapsed,[7,14,28,56,84])
        a["freq_band"] = np.digitize(a.freq,[2,3,5,8,12])
        b = a.copy()
        b.loc[b.cut>=280,"wait_days"] = 1
        b.loc[b.cut>280,"freq"] = 999
        for w in rp.WINDOWS:
            first = rp.forecast(a,280,w)
            second = rp.forecast(b,280,w)
            pd.testing.assert_frame_equal(first,second,check_exact=True)
            self.assertTrue(first.ge(0).all().all() and first.le(1).all().all())
        with self.assertRaises(ValueError):
            rp.forecast(a,560,14)

    def test_parent_event_includes_sku(self):
        a = self.products
        with rp.connect() as db:
            wait = rp.follow_up(db,a,280,"product")
        b = a.assign(sku_wait=wait).merge(self.data[rp.GROUP+["wait_days"]],
                                           on=rp.GROUP,validate="m:1")
        self.assertEqual(len(b),len(a))
        back = b.dropna(subset=["sku_wait"])
        self.assertTrue(back.wait_days.le(back.sku_wait).all())
