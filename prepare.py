"""Phase 2. Read-only CSV input, run-scoped scratch, aggregate diagnostics."""
from pathlib import Path
import json
import tempfile

import audit

MONEY = ("sales_value", "retail_disc", "coupon_disc", "coupon_match_disc")
GRAINS = {
    "products": "product_id", "demographics": "household_key",
    "coupon_products": "campaign,coupon_upc,product_id",
    "campaigns": "campaign", "assignments": "campaign,household_key",
    "redemptions": "household_key,day,campaign,coupon_upc",
    "promotions": "week_no,store_id,product_id",
    "lines": "basket_id,product_id", "baskets": "basket_id",
    "shopping_days": "household_key,day", "coverage": "household_key",
    "category_days": "household_key,day,department,commodity_desc",
    "product_days": "household_key,day,product_id",
}
TYPES = """CASE
 WHEN department = 'KIOSK-GAS' THEN 'fuel'
 WHEN department IN ('MISC SALES TRAN','MISC. TRANS.','COUP/STR & MFG') THEN 'misc'
 WHEN department IN ('GROCERY','PRODUCE','MEAT-PCKGD','MEAT','DELI','PASTRY',
 'SEAFOOD-PCKGD','SALAD BAR','SEAFOOD','FROZEN GROCERY','DAIRY DELI',
 'MEAT-WHSE','PORK','GRO BAKERY') THEN 'grocery'
 ELSE 'ambiguous' END"""
CLASSES = ("grocery", "fuel", "misc", "ambiguous")
FLAGS = ("zero_units", "zero_sales", "possible_free", "review_quantity",
         "positive_retail", "has_coupon", "has_match", "has_retail")
TOTALS = ", ".join(f"sum({c}) AS {c}" for c in ("quantity", *MONEY))
ROLLUP = ", ".join(
    ["count(*) AS line_count", TOTALS,
     "countif(quantity>0) AS positive_unit_lines",
     "countif(quantity>0 AND sales_value>0) AS paid_unit_lines"]
    + [f"countif({flag}) AS {flag}_lines" for flag in FLAGS]
    + [f"countif(activity='{c}') AS {c}_lines, "
       f"sum(CASE WHEN activity='{c}' THEN sales_value ELSE 0 END) AS {c}_sales"
       for c in CLASSES]
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(db, table, keys):
    duplicate = db.execute(f"SELECT 1 FROM {table} GROUP BY {keys} HAVING count(*)>1 LIMIT 1").fetchone()
    require(not duplicate, f"Duplicate {table} key {keys}")


def signature(db, table, rolled=False):
    n = "sum(line_count)" if rolled else "count(*)"
    return db.execute(f"SELECT {n}, {TOTALS} FROM {table}").fetchone()


def normalize(db, source, target, log):
    fields = []
    for name, dtype, *_ in db.execute(f"DESCRIBE {source}").fetchall():
        if dtype == "VARCHAR":
            blank = f"regexp_full_match({name}, '[[:space:]]*')"
            log[f"{source}.{name}"] = db.execute(
                f"SELECT countif({blank}) FROM {source}").fetchone()[0]
            fields.append(f"CASE WHEN {blank} THEN NULL ELSE {name} END AS {name}")
        else:
            fields.append(name)
    db.execute(f"CREATE TABLE {target} AS SELECT {','.join(fields)} FROM {source}")


def promotions(db, scratch, log):
    # Validate the code alphabet before packing pairs. Process one week at a time.
    require(db.execute("""SELECT count(*) FROM promo WHERE
        NOT regexp_full_match(display,'[0-9A-Za-z]+') OR
        NOT regexp_full_match(mailer,'[0-9A-Za-z]+') OR
        display IS NULL OR mailer IS NULL""").fetchone()[0] == 0, "Unexpected promotion codes")
    directory = scratch / "weeks"
    db.execute("COPY promo TO ? (FORMAT PARQUET, PARTITION_BY (week_no))", [str(directory)])
    db.execute("""CREATE TABLE promotions(week_no BIGINT, store_id BIGINT, product_id BIGINT,
               records INTEGER, pairs VARCHAR, displays INTEGER, mailers INTEGER)""")
    for folder in sorted(directory.iterdir()):
        db.execute("""INSERT INTO promotions SELECT week_no, store_id, product_id, count(*),
            string_agg(display||':'||mailer, ',' ORDER BY display,mailer),
            count(distinct display), count(distinct mailer)
            FROM read_parquet(?, hive_partitioning=true) GROUP BY week_no,store_id,product_id""",
                   [str(folder / "*.parquet")])
    log["promotion_patterns"] = db.execute("""SELECT records, displays, mailers, count(*) AS keys
        FROM promotions GROUP BY ALL ORDER BY ALL""").fetchall()
    require(db.execute("SELECT sum(records) FROM promotions").fetchone()[0] ==
            db.execute("SELECT count(*) FROM promo").fetchone()[0], "Lost promo records")


def prepare_lines(db, log):
    for col in MONEY:
        require(db.execute(f"SELECT count(*) FROM tx WHERE {col} IS NULL OR "
                           f"abs({col}::DECIMAL(18,2)::DOUBLE - {col}) > 1e-10").fetchone()[0] == 0,
                f"Unsafe conversion {col}")
    log["subcent"] = {c: db.execute(f"SELECT countif({c}::DECIMAL(18,2)::DOUBLE <> {c}) FROM tx").fetchone()[0] for c in MONEY}
    db.execute("CREATE VIEW original AS SELECT *, " +
               ",".join(f"{c} AS raw_{c}" for c in MONEY) + " FROM tx")
    db.execute("CREATE VIEW controlled AS SELECT * REPLACE (" +
               ",".join(f"{c}::DECIMAL(18,2) AS {c}" for c in MONEY) + ") FROM original")
    db.execute(f"""CREATE TABLE classified AS SELECT t.*, department, commodity_desc,
               {TYPES} AS activity FROM controlled t LEFT JOIN products_clean USING(product_id)""")
    db.execute("""CREATE TABLE limits AS SELECT department,
        quantile_disc(quantity,0.999) FILTER (WHERE quantity>0) AS review_limit
        FROM classified GROUP BY department""")
    db.execute("""CREATE TABLE lines AS SELECT c.*, review_limit,
        quantity=0 AS zero_units, sales_value=0 AS zero_sales,
        quantity>0 AND sales_value=0 AND
          (retail_disc<0 OR coupon_disc<0 OR coupon_match_disc<0) AS possible_free,
        coalesce(quantity>review_limit,false) AS review_quantity,
        retail_disc>0 AS positive_retail, coupon_disc<>0 AS has_coupon,
        coupon_match_disc<>0 AS has_match, retail_disc<>0 AS has_retail
        FROM classified c LEFT JOIN limits l ON c.department IS NOT DISTINCT FROM l.department""")
    log["departments"] = db.execute("""SELECT activity, department, count(*), review_limit,
        countif(review_quantity), countif(zero_units), countif(zero_sales)
        FROM lines GROUP BY ALL ORDER BY 1,2""").fetchall()
    log["flags"] = dict(zip(FLAGS, db.execute("SELECT "+",".join(
        f"countif({flag})" for flag in FLAGS)+" FROM lines").fetchone()))
    log["zero_cases"] = db.execute("""SELECT zero_units,zero_sales,possible_free,count(*)
        FROM lines GROUP BY ALL ORDER BY ALL""").fetchall()
    for table in ("baskets", "shopping_days", "category_days", "product_days"):
        keys = GRAINS[table]
        extra = {"baskets": ", household_key,day,store_id,week_no",
                 "shopping_days": ", count(distinct basket_id) AS basket_count"}.get(table, "")
        db.execute(f"CREATE TABLE {table} AS SELECT {keys}{extra}, {ROLLUP} FROM lines GROUP BY ALL")
    db.execute("""CREATE TABLE coverage AS SELECT household_key, min(day) first_observed,
        max(day) last_observed, count(*) shopping_dates, min(min(day)) OVER () panel_start,
        max(max(day)) OVER () panel_end, min(day) FILTER (WHERE grocery_lines>0) first_grocery,
        max(day) FILTER (WHERE grocery_lines>0) last_grocery
        FROM shopping_days GROUP BY household_key""")
    log["zero_baskets"] = db.execute("""SELECT countif(positive_unit_lines=0),
        countif(positive_unit_lines>0),countif(possible_free_lines>0)
        FROM baskets WHERE sales_value=0""").fetchone()
    log["mixed"] = db.execute("""SELECT countif(grocery_lines>0 AND fuel_lines>0),
        countif(fuel_lines=line_count),countif(grocery_lines=0) FROM baskets""").fetchone()


def marketing(db, log):
    db.execute("""CREATE TABLE coupon_products AS SELECT campaign,coupon_upc,product_id,
        count(*) AS source_rows FROM offers GROUP BY ALL""")
    db.execute("""CREATE TABLE redemptions AS
        WITH candidates AS (
          SELECT r.household_key,r.day,r.campaign,r.coupon_upc,
            count(t.product_id) AS eligible_lines,
            countif(t.has_coupon) AS coupon_lines
          FROM redeemed r JOIN lines t USING(household_key,day)
          JOIN coupon_products p USING(campaign,coupon_upc,product_id)
          GROUP BY ALL),
        trips AS (SELECT household_key,day,bool_or(has_coupon) any_coupon FROM lines GROUP BY ALL),
        history AS (SELECT DISTINCT household_key,product_id FROM lines),
        ever AS (SELECT DISTINCT household_key,campaign,coupon_upc FROM
          (SELECT DISTINCT household_key,campaign,coupon_upc FROM redeemed)
          JOIN coupon_products USING(campaign,coupon_upc)
          JOIN history USING(household_key,product_id))
        SELECT r.*, coalesce(eligible_lines,0) eligible_count, coalesce(coupon_lines,0) discounted_count,
          trips.day IS NOT NULL AS has_trip, any_coupon, e.household_key IS NOT NULL AS ever_eligible
        FROM redeemed r LEFT JOIN candidates USING(household_key,day,campaign,coupon_upc)
        LEFT JOIN trips USING(household_key,day)
        LEFT JOIN ever e USING(household_key,campaign,coupon_upc)""")
    log["unmatched"] = db.execute("""SELECT has_trip,any_coupon,ever_eligible,count(*)
        FROM redemptions WHERE eligible_count=0 GROUP BY ALL ORDER BY ALL""").fetchall()
    log["redemption_counts"] = db.execute("""SELECT countif(eligible_count=0),
        countif(eligible_count=1), countif(eligible_count>1), countif(discounted_count>0)
        FROM redemptions""").fetchone()


def validate(db, log):
    for table, keys in GRAINS.items():
        unique(db, table, keys)
    base = signature(db, "controlled")
    log["controls"] = [str(x) for x in base]
    for table in ("lines", "baskets", "shopping_days", "category_days", "product_days"):
        require(signature(db, table, table != "lines") == base, f"Totals changed in {table}")
    baskets = db.execute("SELECT count(distinct basket_id) FROM original").fetchone()[0]
    require(baskets == db.execute("SELECT count(*) FROM baskets").fetchone()[0] ==
            db.execute("SELECT sum(basket_count) FROM shopping_days").fetchone()[0], "Basket drift")
    require(db.execute("""SELECT count(*) FROM controlled o FULL JOIN lines l USING(basket_id,product_id)
        WHERE (o.household_key,o.day,o.quantity,o.sales_value,o.retail_disc,o.coupon_disc,
        o.coupon_match_disc,o.store_id,o.week_no,o.trans_time,o.raw_sales_value,o.raw_retail_disc,o.raw_coupon_disc,o.raw_coupon_match_disc) IS DISTINCT FROM
        (l.household_key,l.day,l.quantity,l.sales_value,l.retail_disc,l.coupon_disc,
        l.coupon_match_disc,l.store_id,l.week_no,l.trans_time,l.raw_sales_value,l.raw_retail_disc,l.raw_coupon_disc,l.raw_coupon_match_disc)""").fetchone()[0] == 0, "Changed lines")
    db.execute("""CREATE VIEW checked AS SELECT l.*, p.records FROM lines l
        LEFT JOIN promotions p USING(week_no,store_id,product_id)
        LEFT JOIN demographics USING(household_key)""")
    require(signature(db, "checked") == base, "Join inflation")
    count, missing, excess = db.execute("""SELECT count(distinct basket_id),
        countif(records IS NULL),sum(coalesce(records,1)-1) FROM checked""").fetchone()
    require(count == baskets, "Join changed baskets")
    log["promotion_join"] = [missing, excess]
    for source, result in [("offers","SELECT sum(source_rows) FROM coupon_products"),
                           ("redeemed","SELECT count(*) FROM redemptions"),
                           ("products_raw","SELECT count(*) FROM products"),
                           ("demo","SELECT count(*) FROM demographics")]:
        require(db.execute("SELECT count(*) FROM "+source).fetchone()==db.execute(result).fetchone(),
                f"Changed {source} count")
    require(db.execute("SELECT count(distinct household_key) FROM tx").fetchone() ==
            db.execute("SELECT count(*) FROM coverage").fetchone(), "Household loss")
    require(db.execute("""SELECT count(*) FROM redemptions ANTI JOIN assignments
        USING(household_key,campaign)""").fetchone()[0] == 0, "Missing assignment")
    require(db.execute("""SELECT count(*) FROM assignments ANTI JOIN campaigns USING(campaign)""")
            .fetchone()[0] == 0, "Missing campaign")


def build(source, output="data/processed"):
    source, output = Path(source), Path(output)
    require(source.is_file(), "Supply the original ZIP")
    log = {"sha256": audit.digest(source), "blanks": {}, "tables": {}}
    with tempfile.TemporaryDirectory() as tmp, audit.connect(Path(tmp)) as db:
        paths = audit.locate(source, audit.inventory(source).member, Path(tmp))
        audit.load(db, paths)
        db.execute("ALTER TABLE products RENAME TO products_raw")
        normalize(db, "products_raw", "products", log["blanks"])
        normalize(db, "demo", "demographics", log["blanks"])
        db.execute("CREATE VIEW products_clean AS FROM products")
        unique(db, "products", "product_id")
        print("Preparing lines and activity", flush=True)
        prepare_lines(db, log)
        marketing(db, log)
        print("Grouping promotion codes by week", flush=True)
        promotions(db, Path(tmp), log)
        print("Checking joins and totals", flush=True)
        validate(db, log)
        require(log["sha256"] == audit.digest(source), "Source changed")
        output.mkdir(parents=True, exist_ok=True)
        for table, keys in GRAINS.items():
            path = output / (table + ".parquet")
            db.execute(f"COPY {table} TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(path)])
            n = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            require(db.execute("SELECT count(*) FROM read_parquet(?)", [str(path)]).fetchone()[0]
                    == n, f"Write failed for {table}")
            log["tables"][table] = {"rows": n, "grain": keys, "schema":
                {r[0]: r[1] for r in db.execute(f"DESCRIBE {table}").fetchall()}}
        (output / "manifest.json").write_text(json.dumps(log, indent=2))
    return log
