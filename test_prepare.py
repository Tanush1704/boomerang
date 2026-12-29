"""Run after notebook 02. Exercise the generated Parquet and the untouched CSV."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import shutil

import duckdb

import prepare as p


class ValidationGuards(unittest.TestCase):
    def test_duplicate_detection(self):
        with duckdb.connect() as db:
            db.execute("CREATE VIEW repeated AS SELECT 1 id UNION ALL SELECT 1")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                p.unique(db, "repeated", "id")


@unittest.skipUnless(Path("data/processed/manifest.json").exists(), "Run notebook 02 first")
class PreparedRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.db = p.audit.connect(Path(cls.tmp.name))
        cls.addClassCleanup(cls.db.close)
        cls.log = json.loads(Path("data/processed/manifest.json").read_text())
        for t in p.GRAINS:
            cls.db.execute(f"CREATE VIEW {t} AS FROM 'data/processed/{t}.parquet'")

    def test_source(self):
        path = Path("data/raw/archive.zip")
        if not path.exists():
            path = Path("thecompletejourney.zip")
        self.assertEqual(p.audit.digest(path), self.log["sha256"])
        with zipfile.ZipFile(path) as z, z.open("transaction_data.csv") as src:
            csv = Path(self.tmp.name) / "transaction_data.csv"
            with csv.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        self.db.execute("CREATE TABLE src AS FROM read_csv(?,sample_size=-1)", [str(csv)])
        mismatches = " OR ".join(f"s.{c} IS DISTINCT FROM l.raw_{c}" for c in p.MONEY)
        self.assertEqual(self.db.execute(f"""SELECT count(*) FROM src s FULL JOIN lines l
            USING(basket_id,product_id) WHERE {mismatches} OR s.quantity IS DISTINCT FROM l.quantity
            OR s.household_key IS DISTINCT FROM l.household_key""").fetchone()[0], 0)

    def test_transformations(self):
        self.assertEqual(self.db.execute("""SELECT count(*) FROM lines WHERE
            (activity='fuel') IS DISTINCT FROM coalesce(department='KIOSK-GAS',false)
            OR possible_free IS DISTINCT FROM (quantity>0 AND sales_value=0 AND
              least(retail_disc,coupon_disc,coupon_match_disc)<0)
            OR abs(raw_sales_value-sales_value)>1e-10""").fetchone()[0], 0)
        self.assertEqual(self.db.execute("""SELECT count(*),countif(curr_size_of_product IS NULL)
            FROM products""").fetchone(), (92353, 30607))
        self.assertEqual(self.db.execute("SELECT count(*) FROM coverage").fetchone()[0], 2500)

    def test_aggregates(self):
        base = p.signature(self.db, "lines")
        self.assertEqual(base[0], 2595732)
        self.assertEqual(str(base[2]), "8057463.08")
        for t in ("shopping_days", "baskets", "category_days", "product_days"):
            self.assertEqual(p.signature(self.db, t, True), base, t)
        self.assertEqual(self.db.execute("SELECT sum(basket_count) FROM shopping_days").fetchone()[0], 276484)

    def test_joins(self):
        for t in ("assignments", "coupon_products", "products", "redemptions", "lines"):
            p.unique(self.db, t, p.GRAINS[t])
        self.assertEqual(self.db.execute("SELECT sum(source_rows) FROM coupon_products").fetchone()[0],124548)
        self.assertEqual(self.db.execute("SELECT count(*),sum(records) FROM promotions").fetchone(),
                         (36771279,36786524))
        self.assertEqual(self.db.execute("""SELECT count(*),countif(eligible_count=0)
            FROM redemptions JOIN assignments USING(campaign,household_key)""").fetchone(), (2318,315))
        self.assertEqual(self.db.execute("""SELECT count(*),count(distinct basket_id),sum(quantity),
            sum(sales_value) FROM lines LEFT JOIN promotions USING(store_id,product_id,week_no)
            LEFT JOIN demographics USING(household_key)""").fetchone(),
            (2595732,276484,*p.signature(self.db,"lines")[1:3]))
