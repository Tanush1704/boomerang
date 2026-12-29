"""Read-only source inspection for Boomerang. No cleaned tables are exported."""
import hashlib
import shutil
import zipfile
from pathlib import Path

import duckdb
import pandas as pd

HANDLE = "frtgnn/dunnhumby-the-complete-journey"
FILES = {
    "tx": "transaction_data", "products": "product", "demo": "hh_demographic",
    "assignments": "campaign_table", "campaigns": "campaign_desc",
    "offers": "coupon", "redeemed": "coupon_redempt", "promo": "causal_data",
}
KEYS = {
    "tx": "basket_id, product_id", "products": "product_id", "demo": "household_key",
    "assignments": "household_key, campaign", "campaigns": "campaign",
    "offers": "campaign, coupon_upc, product_id",
    "redeemed": "household_key, campaign, coupon_upc, day",
    "promo": "store_id, product_id, week_no",
}


def acquire(local="data/raw/archive.zip", version=None):
    """Prefer explicit local input. Never replace or modify the source."""
    path = Path(local)
    if path.is_file():
        return path
    import kagglehub
    try:
        return Path(kagglehub.dataset_download(
            HANDLE if version is None else f"{HANDLE}/versions/{int(version)}"
        ))
    except Exception as error:
        raise RuntimeError(
            f"KaggleHub failed. Download {HANDLE} and place its original ZIP at {path}."
        ) from error


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(source):
    if source.is_file():
        print("ZIP bytes and SHA-256", source.stat().st_size, digest(source))
        with zipfile.ZipFile(source) as archive:
            if archive.testzip() is not None:
                raise zipfile.BadZipFile("Member failed CRC verification")
            print("All ZIP members passed CRC verification")
            rows = [(i.filename, i.file_size, i.compress_size) for i in archive.infolist()]
    else:
        rows = [(str(p.relative_to(source)), p.stat().st_size, None)
                for p in sorted(source.rglob("*")) if p.is_file()]
    return pd.DataFrame(rows, columns=["member", "bytes", "compressed_bytes"])


def locate(source, members, scratch):
    paths = {}
    for table, stem in FILES.items():
        matches = [name for name in members if Path(name).name.lower() == stem + ".csv"]
        if len(matches) != 1:
            raise ValueError(f"Expected one {stem}.csv, found {matches}. Check inventory.")
        name = matches[0]
        if source.is_file():
            # Only write fixed filenames to private scratch space.
            path = scratch / (stem + ".csv")
            with zipfile.ZipFile(source) as archive, archive.open(name) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        else:
            path = source / name
        paths[table] = path
    return paths


def connect(scratch):
    db = duckdb.connect(str(scratch / "audit.duckdb"))
    db.execute("SET memory_limit='1GB'")
    db.execute("SET threads=2")
    db.execute("SET preserve_insertion_order=false")
    return db


def load(db, paths):
    """Keep inferred columns unchanged. Fail on parsing errors instead of skipping rows."""
    manifest = []
    for name, path in paths.items():
        db.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv(?, header=true, sample_size=-1)",
                   [str(path)])
        manifest.append((name, digest(path)))
    return pd.DataFrame(manifest, columns=["table_name", "sha256"])


def profile(db):
    columns, counts = [], []
    for table, key in KEYS.items():
        schema = db.execute(f"DESCRIBE {table}").fetchall()
        fields = [row[0] for row in schema]
        measures = ", ".join('count(*) - count("' + f.replace('"', '""') + '")' for f in fields)
        nulls = db.execute(f"SELECT {measures} FROM {table}").fetchone()
        columns.extend((table, row[0], row[1], n) for row, n in zip(schema, nulls))
        size = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        def excess(group):
            return db.execute(f"""SELECT coalesce(sum(n-1),0)::BIGINT FROM
                (SELECT {group}, count(*) n FROM {table} GROUP BY ALL HAVING count(*)>1)""").fetchone()[0]
        missing = " OR ".join(f"{col} IS NULL" for col in key.split(", "))
        incomplete = db.execute(f"SELECT count(*) FROM {table} WHERE {missing}").fetchone()[0]
        counts.append((table, size, excess("*"), key, incomplete, excess(key)))
    return (pd.DataFrame(columns, columns=["table", "field", "inferred_type", "nulls"]),
            pd.DataFrame(counts, columns=["table", "rows", "duplicate_excess", "candidate_key",
                                          "incomplete_keys", "key_excess"]))


def relationships(db):
    links = [
        ("tx", "products", "product_id"), ("demo", "tx", "household_key"),
        ("tx", "demo", "household_key"), ("assignments", "tx", "household_key"),
        ("assignments", "campaigns", "campaign"), ("offers", "campaigns", "campaign"),
        ("offers", "products", "product_id"), ("redeemed", "offers", "campaign,coupon_upc"),
        ("redeemed", "assignments", "campaign,household_key"),
        ("promo", "products", "product_id"), ("promo", "tx", "store_id"),
        ("tx", "promo", "store_id,product_id,week_no"),
    ]
    rows = []
    for child, parent, keys in links:
        n = db.execute(f"""SELECT count(*) FROM {child} ANTI JOIN
            (SELECT DISTINCT {keys} FROM {parent}) p USING ({keys})""").fetchone()[0]
        rows.append((child, parent, keys, n))
    return pd.DataFrame(rows, columns=["source", "reference", "fields", "unmatched_rows"])


def benchmarks(db):
    # These are prior claims supplied in the brief, never substitutes for observations.
    checks = [
        ("households", 2500, "count(distinct household_key) FROM tx"),
        ("lines", 2595732, "count(*) FROM tx"),
        ("baskets", 276484, "count(distinct basket_id) FROM tx"),
        ("distinct days", 711, "count(distinct day) FROM tx"),
        ("inclusive span", 711, "max(day)-min(day)+1 FROM tx"),
        ("product rows", 92353, "count(*) FROM products"),
        ("campaign IDs", 30, "count(distinct campaign) FROM campaigns"),
        ("assignment rows", 7208, "count(*) FROM assignments"),
        ("redemption rows", 2318, "count(*) FROM redeemed"),
    ]
    rows = [(label, prior, db.execute("SELECT " + sql).fetchone()[0])
            for label, prior, sql in checks]
    result = pd.DataFrame(rows, columns=["measure", "reported", "observed"])
    result["difference"] = result.observed - result.reported
    return result


TRANSACTIONS = {
    "Coverage and line anomalies": """
        SELECT min(day) first_day, max(day) last_day, min(week_no) first_week,
          max(week_no) last_week, count(distinct store_id) stores,
          countif(quantity<=0) nonpositive_units, countif(sales_value<0) negative_sales,
          countif(sales_value=0) zero_sales, max(quantity) max_units,
          quantile_cont(sales_value, 0.999) p999_sales, max(sales_value) max_sales,
          countif(try_cast(trans_time AS INTEGER) IS NULL OR try_cast(trans_time AS INTEGER)%100>=60 OR try_cast(trans_time AS INTEGER) NOT BETWEEN 0 AND 2359) suspect_hhmm
        FROM tx""",
    "Basket IDs spanning households, stores or days": """
        SELECT count(*) conflicting_ids FROM (
          SELECT basket_id FROM tx GROUP BY basket_id HAVING count(distinct household_key)>1
          OR count(distinct day)>1 OR count(distinct store_id)>1)""",
    "Signed discount amounts": """
        SELECT kind, countif(amount<0) negatives, countif(amount=0) zeros,
          countif(amount>0) positives, min(amount) minimum, max(amount) maximum,
          round(sum(amount),2) signed_total
        FROM (UNPIVOT tx ON retail_disc, coupon_disc, coupon_match_disc
          INTO NAME kind VALUE amount) GROUP BY kind ORDER BY kind""",
    "Accounting diagnostics under a signed markdown convention": """
        SELECT countif(coupon_match_disc<>0 AND coupon_disc=0) match_without_coupon,
          countif(retail_disc<>0 AND coupon_disc<>0) simultaneous,
          countif(sales_value-retail_disc-coupon_disc-coupon_match_disc<0) negative_implied_base,
          round(sum(sales_value),2) recorded_sales,
          round(sum(sales_value-retail_disc-coupon_disc-coupon_match_disc),2) implied_base
        FROM tx""",
}

HISTORY = {
    "Household history including single-day shoppers": """
        WITH h AS (SELECT household_key, min(day) first_day, max(day) last_day,
          count(distinct day) shopping_days, count(distinct basket_id) baskets
          FROM tx GROUP BY household_key)
        SELECT count(*) households, countif(shopping_days=1) single_day,
          quantile_cont(first_day,[0.1,0.5,0.9]) entry_days,
          quantile_cont(last_day-first_day+1,[0.1,0.5,0.9]) spans,
          quantile_cont(baskets,[0.1,0.5,0.9]) basket_counts,
          quantile_cont(shopping_days,[0.1,0.5,0.9]) visit_days,
          quantile_cont((SELECT max(day) FROM tx)-last_day,[0.1,0.5,0.9]) final_gaps
        FROM h""",
    "Completed intervals between distinct shopping days": """
        WITH visits AS (SELECT DISTINCT household_key, day FROM tx WHERE day IS NOT NULL),
        gaps AS (SELECT day-lag(day) OVER (PARTITION BY household_key ORDER BY day) gap FROM visits)
        SELECT count(gap) intervals, quantile_cont(gap,[0.1,0.5,0.9,0.99]) gap_days FROM gaps""",
    "Coverage by consecutive 28-day block": """
        SELECT floor((day-min_day)/28)::INT+1 AS block_no, min(day) start_day, max(day) end_day,
          count(distinct day) observed_days, count(distinct household_key) households,
          count(distinct basket_id) baskets FROM tx CROSS JOIN (SELECT min(day) min_day FROM tx)
        GROUP BY block_no ORDER BY block_no""",
    "Repeat history available at two resolutions": """
        WITH visits AS (SELECT household_key, t.product_id, commodity_desc, day
          FROM tx t JOIN products USING(product_id) WHERE day IS NOT NULL AND quantity>0)
        SELECT 'product' AS grain, count(*) pairs, countif(n>=3) two_or_more_intervals
        FROM (SELECT household_key, product_id, count(distinct day) n FROM visits GROUP BY ALL)
        UNION ALL SELECT 'commodity', count(*), countif(n>=3) FROM
          (SELECT household_key, commodity_desc, count(distinct day) n FROM visits
           WHERE commodity_desc IS NOT NULL GROUP BY ALL)""",
}

MARKETING = {
    "Campaign exposure and recorded redemption by campaign": """
        WITH a AS (SELECT campaign, count(distinct household_key) assigned FROM assignments GROUP BY campaign),
        r AS (SELECT campaign, count(*) events, count(distinct household_key) redeemers FROM redeemed GROUP BY campaign),
        o AS (SELECT campaign, count(distinct coupon_upc) coupons FROM offers GROUP BY campaign)
        SELECT c.*, coalesce(assigned,0) assigned_households, coalesce(coupons,0) coupon_codes,
          coalesce(events,0) redemption_records, coalesce(redeemers,0) redeeming_households
        FROM campaigns c LEFT JOIN a USING(campaign) LEFT JOIN r USING(campaign)
        LEFT JOIN o USING(campaign) ORDER BY campaign""",
    "Campaign date consistency": """
        SELECT countif(start_day>end_day) reversed_windows FROM campaigns""",
    "Redemptions outside known campaign dates": """
        SELECT countif(day<start_day) early, countif(day>end_day) late
        FROM redeemed JOIN campaigns USING(campaign)""",
    "Store promotion coverage": """
        SELECT min(week_no) first_week, max(week_no) last_week, count(distinct week_no) observed_weeks,
          count(distinct store_id) stores, count(distinct product_id) products FROM promo""",
    "Recorded merchandising codes": """
        SELECT display, mailer, count(*) records FROM promo GROUP BY ALL ORDER BY records DESC, display, mailer""",
}


SUPPORT = {
    "History sufficiency by household": """
        WITH h AS (SELECT household_key, count(distinct day) visits
                   FROM tx GROUP BY household_key)
        SELECT minimum_days, countif(visits>=minimum_days) households,
          round(100.0*countif(visits>=minimum_days)/nullif(count(*),0),2) pct
        FROM h CROSS JOIN (VALUES (1),(2),(3),(5),(10),(20),(50),(100)) v(minimum_days)
        GROUP BY minimum_days ORDER BY minimum_days""",
    "Repeat support and continued shopping after last category visit": """
        WITH visits AS (
          SELECT household_key, t.product_id, commodity_desc, day,
            max(day) OVER (PARTITION BY household_key) last_store_day
          FROM tx t LEFT JOIN products USING(product_id)
          WHERE quantity>0 AND day IS NOT NULL),
        pairs AS (
          SELECT CASE WHEN grouping(product_id)=0 THEN 'product' ELSE 'commodity' END grain,
            household_key, count(distinct day) n, max(last_store_day)-max(day) trailing_days
          FROM visits GROUP BY GROUPING SETS
            ((household_key, product_id), (household_key, commodity_desc))
          HAVING (grouping(product_id)=0 AND product_id IS NOT NULL)
              OR (grouping(commodity_desc)=0 AND commodity_desc IS NOT NULL))
        SELECT grain, count(*) pairs, countif(n>=3) repeated_pairs,
          count(distinct household_key) FILTER (WHERE n>=3) repeat_households,
          countif(n>=3 AND trailing_days>=28) continued_28d,
          countif(n>=3 AND trailing_days>=56) continued_56d
        FROM pairs GROUP BY grain ORDER BY grain""",
    "Campaign and redemption depth": """
        WITH a AS (SELECT household_key, count(distinct campaign) assigned
          FROM assignments GROUP BY household_key),
        r AS (SELECT household_key, count(distinct campaign) used_campaigns,
          max(day) last_use FROM redeemed GROUP BY household_key),
        h AS (SELECT household_key, max(day) last_visit FROM tx GROUP BY household_key)
        SELECT count(*) shoppers, count(assigned) assigned_any, countif(assigned>=2) assigned_multiple,
          count(used_campaigns) redeemed_any, countif(used_campaigns>=2) redeemed_multiple,
          countif(used_campaigns>=2 AND last_visit>=last_use+28) repeat_with_later_visit
        FROM h LEFT JOIN a USING(household_key) LEFT JOIN r USING(household_key)""",
    "Discount overlap on transaction lines": """
        SELECT retail_disc<>0 retail_adjustment, coupon_disc<>0 coupon_adjustment,
          coupon_match_disc<>0 match_adjustment, count(*) line_count,
          count(distinct household_key) households, round(sum(sales_value),2) recorded_sales
        FROM tx GROUP BY ALL ORDER BY line_count DESC""",
}


def figures(db):
    """Summarise coverage and history without moving individual records to pandas."""
    import matplotlib.pyplot as plt

    blocks = db.execute(HISTORY["Coverage by consecutive 28-day block"]).df()
    depth = db.execute(SUPPORT["History sufficiency by household"]).df()
    if blocks.empty or depth.empty:
        raise ValueError("Cannot plot coverage without transaction history")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), layout="constrained")
    colors = ["#167569" if n == 28 else "#cb651c" for n in blocks.observed_days]
    axes[0].bar(blocks.block_no, blocks.households, color=colors)
    axes[0].set(title="Active households over time", xlabel="28-day block · orange indicates <28 observed days",
                ylabel="Distinct households")
    axes[1].barh(depth.minimum_days.astype(str), depth.pct, color="#30568a")
    axes[1].invert_yaxis()
    axes[1].set(title="Available shopping history", xlabel="Share of households (%)",
                ylabel="Minimum distinct shopping days", xlim=(0, 100))
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
    return fig


def compare_formats(db, source, scratch):
    """Compare sizes of corresponding relations, without combining their rows."""
    if not source.is_file():
        return
    results = []
    with zipfile.ZipFile(source) as archive:
        for table, stem in FILES.items():
            member = f"parquet/{stem}.parquet"
            if member not in archive.namelist():
                continue
            target = scratch / (stem + ".parquet")
            with archive.open(member) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            count = db.execute("SELECT count(*) FROM read_parquet(?)", [str(target)]).fetchone()[0]
            csv_count = db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            results.append((table, csv_count, count, csv_count-count))
    return pd.DataFrame(results, columns=["relation", "csv_rows", "parquet_rows", "difference"])


DETAIL = {
    "Units above 100 by department": """
        SELECT department, count(*) lines, max(quantity) peak
        FROM tx JOIN products USING(product_id) WHERE quantity>100 GROUP BY ALL ORDER BY lines DESC""",
    "Zero and negative amounts": """
        SELECT countif(quantity=0) zero_qty, countif(quantity<0) negative_qty,
          countif(quantity=0 AND sales_value>0) zero_qty_positive_sales,
          countif(sales_value=0 AND coupon_disc<>0) zero_with_coupon,
          countif(sales_value=0 AND retail_disc<>0) zero_with_retail,
          (SELECT count(*) FROM (SELECT basket_id FROM tx GROUP BY basket_id
            HAVING sum(sales_value)<=0)) nonpositive_baskets FROM tx""",
    "Redemption linkage at household and day": """
        SELECT count(*) unmatched_events FROM redeemed ANTI JOIN
        (SELECT DISTINCT household_key, day FROM tx) USING(household_key,day)""",
    "Redemption linkage including eligible product": """
        SELECT count(*) unmatched_events FROM redeemed r WHERE NOT EXISTS (
          SELECT 1 FROM offers o JOIN tx t USING(product_id)
          WHERE o.campaign=r.campaign AND o.coupon_upc=r.coupon_upc
          AND t.household_key=r.household_key AND t.day=r.day)""",
}
DETAIL.update({
    "Blank product attributes after trimming spaces": """
        SELECT countif(trim(department)='') blank_department,
          countif(trim(commodity_desc)='') blank_commodity,
          countif(trim(sub_commodity_desc)='') blank_subcommodity,
          countif(trim(curr_size_of_product)='') blank_size FROM products""",
    "Campaign calendar versus available purchases": """
        SELECT min(start_day) first_start, max(end_day) final_end,
          countif(end_day>(SELECT max(day) FROM tx)) beyond_panel FROM campaigns""",
})
