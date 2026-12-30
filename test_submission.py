"""Audit registered outputs without opening another holdout evaluation."""
from pathlib import Path
from dataclasses import asdict
import json
import unittest
import numpy as np
import pandas as pd
import submission as sub
import final_scoring as score
import final_evaluation as ev
import retention_recommendation as policy
import features
import modeling
from final_training import fit_home


class FinalChecks(unittest.TestCase):
    def test_protocol(self):
        sub.verify_protocol()
        cfg = json.loads(Path("FINAL_CONFIG.json").read_text())
        self.assertEqual(cfg["features"],features.SCHEMA)
        self.assertEqual(cfg["policy"],asdict(policy.Config()))
        self.assertEqual(cfg["origins"],[560,616])
        self.assertTrue(all(t+56<=711 for t in cfg["origins"]))
        for name,s in score.SCENARIOS.items():
            self.assertEqual(cfg["scenarios"][name],json.loads(json.dumps(asdict(s))))

    def test_training_transform(self):
        x,y = modeling.load()
        self.assertLessEqual(x.index.get_level_values("cut").max()+56,560)
        a,b = features.fold(x[modeling.RFM],504)
        bundle = fit_home(x.loc[a.index],y.loc[a.index],"RFM")
        expected = modeling.estimator("RFM").fit(a,y.loc[a.index]).predict_proba(b)[:,1]
        np.testing.assert_allclose(modeling.predict(bundle,x.loc[b.index]),expected)

    def test_incomplete_and_future(self):
        with self.assertRaises(ValueError):
            score.intelligence({},672)
        keys = pd.DataFrame({"cut":[560,616,616,616],"h":[1,1,2,3]})
        returns = pd.DataFrame({"t":[560,589,588,617],"h":[1,1,2,3],
                                "recovery":[np.nan,.4,.5,.6]})
        z = policy.align_recovery(keys,returns,final=True)
        self.assertEqual(z.recovery_applicable.tolist(),[False,True,False,False])
        self.assertEqual(z.recovery_age_days.dropna().tolist(),[27])
        with self.assertRaises(ValueError):
            policy.align_recovery(keys,returns.fillna(.7),final=True)

    def test_primary_endpoint(self):
        t = sub.reference()
        p = t["performance"].query("task=='Household'").groupby("method").sum(numeric_only=True)
        self.assertTrue(p.slots.eq(391).all())
        self.assertEqual(p.loc["Forest","events"],164)
        self.assertEqual(p.loc["Forest","hits"],82)
        self.assertEqual(p.loc["RFM","hits"],74)
        a = sub.intervals(t).set_index("metric")
        self.assertTrue(a.index.is_unique)
        self.assertAlmostEqual(a.loc["Household","delta"],8/164)
        self.assertLess(a.loc["Household","dlo"],0)
        self.assertGreater(a.loc["Household","dhi"],0)

    def test_accounting(self):
        t = sub.reference()
        a = t["actions"].set_index("cut")
        p = t["policies"].query("policy=='Integrated'").set_index("cut")
        self.assertTrue(a.sum(axis=1).eq(p.n).all())
        self.assertTrue(a.drop(columns=list(policy.PASSIVE)).sum(axis=1).eq(p.contacts).all())
        for r in t["economics"].itertuples():
            cfg = score.SCENARIOS[r.scenario]
            self.assertLessEqual(r.offers,p.loc[r.cut,"offers"])
            self.assertLessEqual(r.decisions,p.loc[r.cut,"contacts"])
            self.assertLessEqual(r.slots,cfg.capacity)
            self.assertLessEqual(r.reserved,r.budget)
            self.assertLessEqual(r.cost,r.reserved+1e-8)
            if cfg.conservative:
                self.assertLessEqual(r.cost,r.budget*cfg.loss_fraction)

    def test_blocks_and_pairing(self):
        a = ev.interval("paired",[1,1,2],[1,0,1],[1,1,2],[1,0,1])
        np.testing.assert_allclose(a[1:],[.5,.5,.5,0,0,0])

    def test_reference_and_cache(self):
        t = sub.verify_results()
        self.assertEqual(t["performance"].shape,(36,16))
        self.assertEqual(len(t["economics"]),10)
        self.assertEqual(t["support"].households.iloc[0],2071)
        self.assertNotIn("h",t["example"])
