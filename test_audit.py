"""Infrastructure tests only. No customer records or simulated audit results."""
import tempfile
import unittest
import zipfile
from pathlib import Path

import audit


class AuditTest(unittest.TestCase):
    def test_local_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "archive.zip"
            with zipfile.ZipFile(path, "w") as archive:
                for stem in audit.FILES.values():
                    archive.writestr(f"nested/{stem}.csv", "header,other\n")
            before = audit.digest(path)
            members = audit.inventory(audit.acquire(path)).member
            files = audit.locate(path, members, root)
            with audit.connect(root) as db:
                self.assertEqual(len(audit.load(db, files)), 8)
                self.assertEqual(db.execute("SELECT count(*) FROM promo").fetchone()[0], 0)
            self.assertEqual(before, audit.digest(path))
            with self.assertRaises(ValueError):
                audit.locate(path, [], root)

    def test_sql_against_empty_schema(self):
        fields = {
            "tx": "household_key day store_id week_no quantity sales_value trans_time retail_disc coupon_disc coupon_match_disc",
            "products": "commodity_desc department sub_commodity_desc curr_size_of_product", "campaigns": "start_day end_day",
            "promo": "display mailer",
        }
        with tempfile.TemporaryDirectory() as tmp, audit.connect(Path(tmp)) as db:
            for table, key in audit.KEYS.items():
                cols = key.split(", ") + fields.get(table, "").split()
                ddl = ", ".join(f"{col} BIGINT" for col in cols).replace("trans_time BIGINT", "trans_time VARCHAR")
                if table == "products":
                    ddl = ddl.replace("BIGINT", "VARCHAR").replace("product_id VARCHAR", "product_id BIGINT")
                db.execute(f"CREATE TABLE {table} ({ddl})")
            self.assertEqual(len(audit.profile(db)[1]), 8)
            self.assertTrue(audit.relationships(db).unmatched_rows.eq(0).all())
            self.assertEqual(len(audit.benchmarks(db)), 9)
            for section in (audit.TRANSACTIONS, audit.HISTORY, audit.MARKETING, audit.SUPPORT, audit.DETAIL):
                for label, sql in section.items():
                    with self.subTest(label=label):
                        db.execute(sql).df()
