"""Phase 3 boundary tests and release reconciliation."""
import unittest
import pandas as pd
import eda


class ReturnRules(unittest.TestCase):
    def setUp(self):
        # Boundary cases, never included in study results.
        self.frame = pd.DataFrame(dict(h=[1,1,2,3,4], d=[113,141,414,200,113],
            next_gap=[28,29,84,85,None], n=[5]*5, typical=[7]*5, p90=[15]*5))

    def test_threshold_and_followup(self):
        result = eda.returns(self.frame, intervals=False).set_index('rule').loc['28']
        self.assertEqual(result.spells,4)
        self.assertEqual(result['back28 %'],25)
        self.assertEqual(result['back56 %'],50)

    def test_censoring(self):
        self.frame.loc[0,'d'] = 415
        with self.assertRaisesRegex(ValueError,'Incomplete follow-up'):
            eda.returns(self.frame)

    def test_equal_home_weight(self):
        self.frame.loc[0,'next_gap'] = 29
        self.frame.loc[2,'n'] = 4
        result = eda.returns(self.frame, intervals=False).set_index('rule').loc['28']
        self.assertEqual(result.spells,4)
        self.assertEqual(result['home56 %'],33.33)


class DevelopmentRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = eda.connect()
        cls.addClassCleanup(cls.db.close)

    def test_no_holdout_activity(self):
        eda.campaign_view(self.db)
        self.assertEqual(self.db.execute("SELECT max(d) FROM dev").fetchone()[0],560)
        self.assertLessEqual(self.db.execute("SELECT max(end_day) FROM exposures").fetchone()[0],560)
        self.assertEqual(self.db.execute("SELECT count(*),count(distinct (h,d)) FROM visits").fetchone(),
                         (154339,154339))

    def test_history_excludes_outcome(self):
        a = eda.anchors(self.db)
        self.assertEqual(a.d.max(),414)
        self.assertEqual(len(a[a.n>=5]),87933)
        row = a[a.n>=5].iloc[0]
        history = self.db.execute("SELECT count(*),median(gap) FROM gaps WHERE h=? AND d<=? AND gap IS NOT NULL",
                                  [int(row.h),int(row.d)]).fetchone()
        self.assertEqual(history,(row.n,row.typical))
