"""Phase 7 boundary, release and temporal checks."""
import unittest

import duckdb
import pandas as pd

import partial_churn as pc


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("""CREATE TABLE visits AS SELECT h, 'D' dept, 'A' cat,
            d, 2.0::DOUBLE sales FROM range(1,4) h(h) CROSS JOIN
            (VALUES (100),(120),(140),(160),(180),(200),(224)) days(d)""")

    def test_separation(self):
        x = pc.history(self.db,224)
        self.assertTrue(x.recency.eq(0).all())
        self.db.execute("""INSERT INTO visits VALUES (1,'D','A',280,5),
            (2,'D','B',225,3),(2,'D','A',281,10)""")
        pd.testing.assert_frame_equal(x,pc.history(self.db,224))
        y = pc.outcomes(self.db,x.index,224)
        self.assertEqual(list(y.iloc[:2]),[0,1])
        self.assertTrue(pd.isna(y.iloc[2]))
        self.assertTrue(pc.cohorts(x)["established"].all())

    def test_reserved_gate(self):
        for t in (505,560,616,672):
            with self.assertRaises(ValueError):
                pc.history(self.db,t)
            with self.assertRaises(ValueError):
                pc.outcomes(self.db,None,t)

    def test_spending_only(self):
        x = pc.history(self.db,224)
        x["sales_change"] = -1
        x["share_change"] = -.5
        x["day_change"] = 0
        self.assertTrue(pc.rules(x).Combined.eq(0).all())


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with pc.connect() as db:
            cls.x,cls.y = pc.development(db)
        keep = pc.cohorts(cls.x)["established"]
        cls.a,cls.b = cls.x[keep], cls.y[keep]

    def test_confirmations(self):
        self.assertEqual((len(self.a),self.b.isna().sum()),(151340,1459))
        self.assertTrue(self.a.index.is_unique)
        self.assertTrue(self.a.index.equals(self.b.index))
        household = duckdb.read_parquet("data/features/y.parquet").df().set_index(["cut","h"])
        whole = household.nonreturn56.reindex(self.a.index.droplevel(["dept","cat"]))
        self.assertTrue((whole.to_numpy()==self.b.isna().to_numpy()).all())
        self.assertFalse(set(pc.FIELDS)&set(pc.KEY+["partial","nonreturn56"]))

    def test_fold_maturity(self):
        for t in pc.ORIGINS:
            train,target,valid = pc.split(self.a,self.b,t)
            self.assertTrue(target.notna().all())
            self.assertLessEqual(train.index.get_level_values("cut").max()+56,t)
            self.assertTrue((valid.index.get_level_values("cut")==t).all())

    def test_validation_mutation_and_equal_capacity(self):
        dates = self.a.index.get_level_values("cut")
        altered = self.b.copy()
        altered.loc[dates>=280] = float("nan")
        changed = self.a.copy()
        changed.loc[dates>280] = -999
        p = pc.fit_fold(self.a,self.b,280)
        q = pc.fit_fold(changed,altered,280)
        pd.testing.assert_frame_equal(p,q,check_exact=True)
        result = pc.evaluate(p,self.b)
        for k in (5,10,20):
            self.assertTrue(result[f"slots{k}"].eq(len(p)*k//100).all())
        self.assertTrue(result.candidates.gt(result.active).all())

    def test_abstention_and_state_priority(self):
        scores = pc.rules(self.a.loc[self.a.index.get_level_values("cut")>224])
        risk = pc.grocery()
        state = pc.states(self.a,scores,risk,"Recency")
        self.assertEqual(len(state),9581)
        self.assertEqual(state.state.eq("Overall risk").sum(),956)
        self.assertTrue(state.loc[state.state=="Insufficient","ok"].eq(0).all())
        self.assertTrue(state.loc[state.state=="Multiple","flag"].ge(2).all())
