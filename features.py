"""Phase 5. Historical summaries and separately keyed future outcomes."""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

import churn

KEY = ["cut", "h"]
WINDOWS = (28, 56, 112)
FINAL = (560, 616)
SOURCES = ("lines", "redemptions", "campaigns", "assignments")
WINDOW_FIELDS = ("days", "sales", "baskets", "lines_per_basket", "sales_per_basket",
                 "recency", "adjusted_share")
SCHEMA = [f"{field}_{w}" for w in WINDOWS for field in WINDOW_FIELDS] + """
history_days gap_count median_gap gap_sd gap_cv relative_recency sparse_gaps
day_sales_cv_112 day_change_28 sales_change_28 day_change_56 sales_change_56
coupon_share_112 match_share_112 retail_share_112 unadjusted_lines_112
category_count concentration declining_categories quiet_categories quiet_while_active
category_supported category_overdue category_due7
product_count product_supported product_overdue product_due7
fallback_products unsupported_products needs_fallback no_timing
redemptions_112 redemption_recency campaigns_112 campaigns_ever
""".split()


def connect():
    db = duckdb.connect(config={"threads": 2, "memory_limit": "1GB"})
    for name in SOURCES:
        db.execute(f"CREATE VIEW {name} AS FROM 'data/processed/{name}.parquet'")
    return db


def window_sql(w):
    pred = f"age<{w}"
    baskets = f"count(distinct basket_id) FILTER (WHERE {pred})"
    total = f"sum(sales_value) FILTER (WHERE {pred})"
    values = [f"count(distinct d) FILTER (WHERE {pred})", f"coalesce({total},0)", baskets,
              f"countif({pred})/nullif({baskets},0)", f"({total})/nullif({baskets},0)",
              f"min(age) FILTER (WHERE {pred})", f"avg(adjusted::INT) FILTER (WHERE {pred})"]
    return ", ".join(f"{expr} AS {name}_{w}" for name,expr in zip(WINDOW_FIELDS,values))


def cycles(db, grain, keys):
    # Compute gaps on distinct dates before restricting the active assortment.
    db.execute(f"""CREATE OR REPLACE TEMP TABLE {grain} AS
        WITH dates AS (
            SELECT h,{keys},d,age,sum(sales_value) sales FROM hist GROUP BY ALL),
        gaps AS (SELECT *,d-lag(d) OVER(PARTITION BY h,{keys} ORDER BY d) gap FROM dates),
        pairs AS (SELECT h,{keys},min(age) elapsed,count(gap) n,median(gap) typical,
            stddev_samp(gap)/nullif(avg(gap),0) cv,
            countif(age<56) recent,countif(age BETWEEN 56 AND 111) prior_days,
            coalesce(sum(sales) FILTER(WHERE age<56),0) recent_sales,
            coalesce(sum(sales) FILTER(WHERE age BETWEEN 56 AND 111),0) prior_sales
            FROM gaps GROUP BY ALL HAVING min(age)<112)
        SELECT *,coalesce(n>=5 AND cv<=1,false) supported,
            typical-elapsed remaining FROM pairs""")


def asof(db, cut, *, final=False):
    """Build X only. Explicit final mode permits locked evaluation origins."""
    if type(cut) is not int or cut not in (FINAL if final else churn.CUTS):
        raise ValueError("Invalid snapshot date or evaluation mode")
    db.execute(f"""CREATE OR REPLACE TEMP TABLE hist AS
        SELECT household_key h, day d, {cut}-day age,basket_id,product_id,
            department,commodity_desc,sales_value,has_retail,has_coupon,has_match,
            has_retail OR has_coupon OR has_match adjusted
        FROM lines WHERE day BETWEEN 1 AND {cut} AND activity='grocery' AND quantity>0""")
    cycles(db, "cats", "department,commodity_desc")
    cycles(db, "items", "department,commodity_desc,product_id")
    frame = db.execute(f"""
    WITH raw AS (
        SELECT h,{', '.join(map(window_sql,WINDOWS))},
        avg(has_coupon::INT) FILTER(WHERE age<112) coupon_share_112,
        avg(has_match::INT) FILTER(WHERE age<112) match_share_112,
        avg(has_retail::INT) FILTER(WHERE age<112) retail_share_112,
        countif(age<112 AND NOT adjusted) unadjusted_lines_112
        FROM hist WHERE age<112 GROUP BY h HAVING count(distinct d)>=4),
    dates AS (SELECT h,d,age,sum(sales_value) s FROM hist GROUP BY ALL),
    gaps AS (SELECT *,d-lag(d) OVER(PARTITION BY h ORDER BY d) gap FROM dates),
    tempo AS (SELECT h,max(age)+1 history_days,count(gap) gap_count,
        median(gap) median_gap,stddev_samp(gap) gap_sd,gap_sd/avg(gap) gap_cv,
        min(age)/median_gap relative_recency,(gap_count<5)::INT sparse_gaps,
        stddev_samp(s) FILTER(WHERE age<112)/nullif(avg(s) FILTER(WHERE age<112),0) day_sales_cv_112
        FROM gaps GROUP BY h HAVING max(age)>=111),
    categories AS (SELECT h,count(*) category_count,
        sum(power(prior_sales+recent_sales,2))/nullif(power(sum(prior_sales+recent_sales),2),0) concentration,
        countif(prior_days>=2 AND recent<prior_days AND recent_sales<prior_sales) declining_categories,
        countif(prior_days>=2 AND recent=0 AND supported AND remaining<0) quiet_categories,
        countif(supported) category_supported,countif(supported AND remaining<0) category_overdue,
        countif(supported AND remaining BETWEEN 0 AND 7) category_due7 FROM cats GROUP BY h),
    products AS (SELECT h,count(*) product_count,countif(i.supported) product_supported,
        countif(i.supported AND i.remaining<0) product_overdue,
        countif(i.supported AND i.remaining BETWEEN 0 AND 7) product_due7,
        countif(NOT i.supported AND c.supported) fallback_products,
        countif(NOT i.supported AND NOT c.supported) unsupported_products
        FROM items i JOIN cats c USING(h,department,commodity_desc) GROUP BY h),
    coupons AS (SELECT household_key h,countif(day>{cut}-112) redeems,
        {cut}-max(day) redemption_recency FROM redemptions WHERE day BETWEEN 1 AND {cut}
        GROUP BY household_key),
    completed AS (SELECT household_key h,countif(end_day>{cut}-112) campaigns_recent,
        count(*) campaigns FROM assignments JOIN campaigns USING(campaign)
        WHERE start_day<=end_day AND end_day BETWEEN 1 AND {cut} GROUP BY household_key)
    SELECT {cut} AS cut,h,raw.* EXCLUDE(h),tempo.* EXCLUDE(h),
        2*days_28-days_56 day_change_28,2*sales_28-sales_56 sales_change_28,
        2*days_56-days_112 day_change_56,2*sales_56-sales_112 sales_change_56,
        categories.* EXCLUDE(h),if(days_56>=4,quiet_categories,0) quiet_while_active,
        products.* EXCLUDE(h),
        (fallback_products>0)::INT needs_fallback,
        (product_supported+category_supported=0)::INT no_timing,
        coalesce(redeems,0) redemptions_112,redemption_recency,
        coalesce(campaigns_recent,0) campaigns_112,coalesce(campaigns,0) campaigns_ever
    FROM raw JOIN tempo USING(h) JOIN categories USING(h) JOIN products USING(h)
    LEFT JOIN coupons USING(h) LEFT JOIN completed USING(h) ORDER BY h""").df()
    x = frame.set_index(KEY,verify_integrity=True).astype(float).round(8)
    if set(x.columns) != set(SCHEMA) or np.isinf(x.to_numpy()).any():
        raise ValueError("Feature schema or numeric validation failed")
    return x[SCHEMA]


def outcomes(db, index, *, final=False):
    """Outcome-only operation. Never called by asof or by development for final dates."""
    parts = []
    for cut in sorted(index.get_level_values("cut").unique()):
        if cut not in (FINAL if final else churn.CUTS):
            raise ValueError("Outcome outside permitted period")
        returned = db.execute("""SELECT DISTINCT household_key FROM lines
            WHERE activity='grocery' AND quantity>0 AND day>? AND day<=?""",
            [int(cut),int(cut)+56]).df().iloc[:,0]
        ids = index[index.get_level_values("cut")==cut]
        parts.append(pd.Series(~ids.get_level_values("h").isin(returned),index=ids))
    return pd.concat(parts).reindex(index).astype("int8").rename("nonreturn56")


def development(db):
    x = pd.concat([asof(db,t) for t in churn.CUTS],verify_integrity=True)
    return x, outcomes(db,x.index)


def fold(x, origin, *, final=False):
    """Fit missing-value handling only on snapshots with matured outcomes."""
    if origin not in (FINAL if final else churn.CUTS[1:]):
        raise ValueError("Expected a development validation origin")
    dates = x.index.get_level_values("cut")
    train = x.loc[(dates+56<=origin) & dates.isin(churn.CUTS)]
    valid = x.loc[dates==origin]
    if train.empty or valid.empty:
        raise ValueError("Empty split")
    fill = train.median().dropna()
    # Avoid duplicate indicators for fields undefined in exactly the same windows.
    missing = train[fill.index].isna()
    indicators = missing.any() & ~missing.T.duplicated()
    def transform(rows):
        values = rows[fill.index]
        flags = values.loc[:,indicators].isna().astype(float).add_suffix("_missing")
        return pd.concat([values.fillna(fill),flags],axis=1)
    a,b = transform(train),transform(valid)
    keep = a.nunique()>1
    return a.loc[:,keep],b.loc[:,keep]


def save(db,x,y,root=Path("data/features")):
    root.mkdir(exist_ok=True,parents=True)
    for name,frame in [("X",x),("y",y.to_frame())]:
        db.register("output_rows",frame.reset_index())
        db.execute("COPY output_rows TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",
                   [str(root/f"{name}.parquet")])
        db.unregister("output_rows")
