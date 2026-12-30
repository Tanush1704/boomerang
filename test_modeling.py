"""Phase 6 contracts on the restored development release."""
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

import evaluation as ev
import modeling as m


class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x, cls.y = m.load()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name)
        with threadpool_limits(1):
            cls.p, _ = m.score(cls.x, cls.y, 280, [], cls.root)

    def test_release_and_dates(self):
        self.assertEqual(self.x.shape, (11357, 57))
        self.assertEqual(self.y.sum(), 475)
        self.assertEqual(self.x.index.get_level_values("h").nunique(), 2267)
        for t in m.ORIGINS:
            a, b = m.f.fold(self.x, t)
            self.assertLessEqual(a.index.get_level_values("cut").max()+56, t)
            self.assertEqual(set(b.index.get_level_values("cut")), {t})
            self.assertEqual(list(a), list(b))
        for t in (224, 560, 616, 672):
            with self.assertRaises(ValueError):
                m.score(self.x, self.y, t, [])

    def test_future_and_validation_label_invariance(self):
        cut = self.x.index.get_level_values("cut")
        x, y = self.x.copy(), self.y.copy()
        x.loc[cut > 280] = 1e6
        y.loc[cut >= 280] = 1-y.loc[cut >= 280]
        with threadpool_limits(1):
            repeat, _ = m.score(x, y, 280, [])
        pd.testing.assert_frame_equal(self.p, repeat, check_exact=True)

    def test_artifact_replay(self):
        saved = joblib.load(self.root / "fold-280.joblib")
        with threadpool_limits(1):
            for name, bundle in saved.items():
                np.testing.assert_allclose(m.predict(bundle, self.x.loc[self.p.index]), self.p[name])
                self.assertFalse(set(bundle["columns"]) & {"cut", "h", "wait_days", "nonreturn56"})

    def test_calibration_maturity(self):
        history = []
        for t in (280, 336):
            a, b = m.f.fold(self.x[m.RFM], t)
            p = m.estimator("RFM").fit(a, self.y.loc[a.index]).predict_proba(b)[:, 1]
            history.append(pd.DataFrame({"RFM": p, "y": self.y.loc[b.index]}))
        self.assertIsNone(m.calibrator(history[:1], "RFM", 336))
        with self.assertRaises(ValueError):
            m.calibrator(history, "RFM", 336)
        self.assertIsNotNone(m.calibrator(history, "RFM", 392))
        self.assertIsNone(m.calibrator([h.assign(y=0) for h in history], "RFM", 392))

    def test_equal_capacity_and_ties(self):
        for name, p in self.p.items():
            smaller = np.zeros(len(p), bool)
            for k in ev.BUDGETS:
                chosen = ev.selected(p, k)
                self.assertEqual(chosen.sum(), len(p)*k//100)
                self.assertTrue(chosen[smaller].all())
                self.assertGreaterEqual(p[chosen].min(), p[~chosen].max())
                np.testing.assert_array_equal(chosen, ev.selected(p, k))
                smaller = chosen

    def test_paired_bootstrap(self):
        p = self.p.assign(y=self.y.loc[self.p.index], duplicate=self.p.RFM)
        names = ["RFM", "duplicate"]
        ci = ev.bootstrap(p, names, 30)
        self.assertTrue((ci[["delta_AP_low", "delta_AP_high"]] == 0).all().all())
        pd.testing.assert_frame_equal(ci, ev.bootstrap(p, names, 30))

    def test_spread_reconciliation(self):
        with m.f.churn.eda.connect() as db:
            a = m.f.churn.snapshots(db)
        chosen = a[m.f.churn.eligible(a, "8 spread")]
        self.assertEqual((len(chosen), chosen.h.nunique(), m.f.churn.target(chosen, 56).sum()),
                         (8670, 1904, 144))
