"""Stage A checks. No download, fitting or holdout execution."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import submission_setup as setup


class Launcher(unittest.TestCase):
    def test_default_without_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = "FINAL_RESULTS.json"
            (root/name).write_bytes((setup.BASE/name).read_bytes())
            with patch.object(setup, "BASE", root), patch("sys.argv", ["launcher"]), \
                    patch.object(setup, "isolated") as launch, contextlib.redirect_stdout(io.StringIO()) as log:
                setup.main()
                launch.assert_not_called()
                self.assertIn("Previously verified", log.getvalue())
                self.assertIn("Household,560,Forest", log.getvalue())
                self.assertEqual(list(root.iterdir()), [root/name])

    def test_check_has_no_archive(self):
        with patch("sys.argv", ["launcher", "--check"]), patch.object(setup, "isolated") as launch:
            setup.main()
            launch.assert_called_once_with(None)

    def test_explicit_archive(self):
        with patch("sys.argv", ["launcher", "--reproduce", "x.zip"]), patch.object(setup, "isolated") as launch:
            setup.main()
            launch.assert_called_once_with(Path("x.zip"))

    def test_staging_excludes_all_caches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            setup.stage(root)
            self.assertFalse((root/"data").exists())
            self.assertFalse(any(p.is_symlink() for p in root.iterdir()))
            self.assertTrue((root/"final_training.py").exists())
            lock = (root/"requirements-submission.lock").read_text().splitlines()
            self.assertEqual(len(lock), 28)
            self.assertTrue(set(line for line in (root/"requirements-colab.txt").read_text().splitlines()
                                if "==" in line).issubset(lock))

    def test_bad_zip_before_download(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(setup, "bootstrap") as boot:
            root = Path(tmp)
            archive = root/"bad.zip"
            archive.write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                setup.stage(root, archive)
            boot.assert_not_called()

    def test_tampered_reference(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(setup, "BASE", Path(tmp)):
            (Path(tmp)/"FINAL_RESULTS.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                setup.review()


class DevelopmentDenominators(unittest.TestCase):
    def test_integrated_waits(self):
        import pandas as pd
        import retention_recommendation as policy

        x = pd.read_pickle("data/phase10/x.pkl")
        self.assertFalse(x.duplicated(policy.KEY).any())
        self.assertEqual(set(x.cut), {280,336,392,448,504})
        self.assertLessEqual(x.cut.max()+56, 560)
        d = policy.decide(x)
        saved = pd.read_csv("data/phase10/decisions.csv")
        fields = policy.KEY + ["action"]
        pd.testing.assert_frame_equal(d[fields].reset_index(drop=True), saved[fields])
        a = policy.audit(d, policy.observe(x))
        self.assertEqual(len(a), 9581)
        fallback = a.target_cat.notna() & a.target_item.isna() & a.action.ne("Reengage")
        for metric, eligible, counts in [
            ("quick", a.contact, (1703,1936,2011)),
            ("exact", a.target_item.notna(), (1014,1365,1491)),
            ("category", fallback, (58,107,117)),
            ("partial", a.action.eq("Reengage"), (31,104,104)),
        ]:
            self.assertEqual((a[metric].sum(), a[metric].count(), eligible.sum()), counts)
