"""Temporal invariants on boundary fixtures and the audited development panel."""
import unittest

import duckdb
import pandas as pd

import features as f


class AsOfTests(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.db.execute("""
        CREATE TABLE lines AS SELECT 1 household_key, unnest([112,113,168,169,196,197,224]) AS day,
          1 basket_id,1 product_id,'D' department,'C' commodity_desc,2.0 sales_value,
          false has_coupon, false has_match, false has_retail, 1 quantity, 'grocery' activity;
        UPDATE lines SET basket_id=day;
        CREATE TABLE assignments AS SELECT 1 household_key,1 campaign;
        CREATE TABLE campaigns AS SELECT 1 campaign,110 start_day,224 end_day;
        CREATE TABLE redemptions AS SELECT 1 household_key,224 AS day;
        """)

    def test_edges(self):
        x = f.asof(self.db,224).iloc[0]
        self.assertEqual((x.days_28,x.days_56,x.days_112),(2,4,6))
        self.assertEqual((x.sales_28,x.baskets_28,x.recency_112),(4,2,0))
        self.assertEqual((x.redemption_recency,x.campaigns_112),(0,1))

    def test_future_mutation(self):
        x = f.asof(self.db,224)
        self.assertTrue(f.outcomes(self.db,x.index).iloc[0])
        self.db.execute("""INSERT INTO lines SELECT * REPLACE (225 AS day,9 AS sales_value,
            2 AS product_id, true AS has_coupon) FROM lines WHERE day=224;
            INSERT INTO redemptions VALUES (1,225);
            INSERT INTO assignments VALUES (1,2);
            INSERT INTO campaigns VALUES (2,220,225)""")
        pd.testing.assert_frame_equal(x,f.asof(self.db,224),check_exact=True)
        self.assertFalse(f.outcomes(self.db,x.index).iloc[0])

    def test_fallback_and_quiet_category(self):
        # Six irregular gaps fail the variability gate. Even spacing passes it.
        self.assertEqual(f.asof(self.db,224).iloc[0].no_timing,1)
        self.db.execute("UPDATE lines SET day=seq*28+28 FROM (SELECT day AS old_day, row_number() OVER (ORDER BY day) seq FROM lines) WHERE day=old_day")
        self.db.execute("""INSERT INTO lines SELECT * REPLACE (2 AS product_id)
            FROM lines WHERE day=224""")
        row = f.asof(self.db,224).iloc[0]
        self.assertEqual((row.product_supported,row.fallback_products,row.category_supported),(1,1,1))
        self.assertEqual(row.category_count,1)
        self.assertEqual(row.concentration,1)
        self.assertEqual(row.quiet_categories,0)

    def test_reserved_gate(self):
        for origin in (560,616,672):
            with self.assertRaises(ValueError):
                f.asof(self.db,origin)
            with self.assertRaises(ValueError):
                f.outcomes(self.db,pd.MultiIndex.from_tuples([(origin,1)],names=f.KEY))
        with self.assertRaises(ValueError):
            f.asof(self.db,672,final=True)

    def test_fold_isolation(self):
        ix = pd.MultiIndex.from_tuples([(224,1),(224,2),(224,3),(280,1),(280,2),(336,1)],names=f.KEY)
        x = pd.DataFrame({"a":[1,3,None,None,999,777],"b":[None,None,None,1,2,3]},index=ix)
        train,valid = f.fold(x,280)
        self.assertEqual(valid.a.iloc[0],2)
        self.assertNotIn("b",train)
        self.assertEqual(list(train),list(valid))
        self.assertEqual(len(train),3)


class ActualRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = f.connect()
        cls.addClassCleanup(cls.db.close)
        cls.x,cls.y = f.development(cls.db)

    def test_approved_keys_and_labels(self):
        with f.churn.eda.connect() as db:
            a = f.churn.snapshots(db)
        eligible = a[f.churn.eligible(a,"4")].set_index(f.KEY,drop=False)
        pd.testing.assert_series_equal(self.y,f.churn.target(eligible,56).astype("int8"),
                                       check_names=False,check_index_type=False)
        self.assertEqual(self.x.shape,(11357,57))
        self.assertEqual(self.y.sum(),475)

    def test_repeat_and_schema(self):
        self.assertEqual(list(self.x),f.SCHEMA)
        self.assertFalse(set(self.x) & {"h","cut","wait_days","nonreturn56","ever_eligible","review_limit"})
        repeat = f.asof(self.db,224)
        pd.testing.assert_frame_equal(repeat,self.x.loc[[224]],check_exact=True)
        self.assertTrue((self.x.product_count==self.x.product_supported+self.x.fallback_products+
                         self.x.unsupported_products).all())

    def test_walk_forward(self):
        for origin in f.churn.CUTS[1:]:
            train,valid = f.fold(self.x,origin)
            self.assertFalse(train.isna().any().any() or valid.isna().any().any())
            self.assertLessEqual(train.index.get_level_values("cut").max()+56,origin)
            self.assertEqual(list(train),list(valid))
