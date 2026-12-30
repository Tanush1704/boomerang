"""Explainable development candidates. No delivery, treatment estimates or optimisation."""
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import incentive_dependency as recovery
import replenishment as rp

ROOT = Path("data/phase10")
DATES = tuple(rp.CUTS[1:])
KEY = rp.HOME
POLICIES = ("None", "Recency", "Risk", "Uniform", "Reminders", "Integrated")
PASSIVE = ("No action", "Monitor", "Recovery monitoring", "Abstain")


def catalogue(costs=None):
    """Unknown costs stay missing. Units and funding belong to the caller."""
    evidence = {
        "No action": "Observation", "Monitor": "Shopping history",
        "Recovery monitoring": "Recent reactivation", "Abstain": "Evidence gap",
        "Reminder": "Repeat timing", "Product": "Exact product repeats",
        "Category": "Category repeats", "Reengage": "Conditional category risk",
        "Percentage": "Hypothetical", "Fixed value": "Hypothetical",
        "Free delivery": "Hypothetical", "Cashback": "Hypothetical",
        "Membership": "Hypothetical", "Taper": "Hypothetical"}
    if set(costs or {}) - evidence.keys():
        raise ValueError("Unknown candidate")
    a = pd.Series(evidence, name="basis").rename_axis("action").reset_index()
    a["contact"] = ~a.action.isin(PASSIVE)
    a["cost"] = a.action.map(costs or {})
    a["effect"] = "Unknown"
    return a


@dataclass(frozen=True)
class Config:
    top: int = 10
    floor: float = .5
    reliance: float = .6
    cv: float = 1
    support: int = 5
    value: float = 100
    quiet: int = 28
    review: int = 14
    offer: str = "Percentage"

    def __post_init__(self):
        if (type(self.top) is not int or not 0 < self.top <= 100 or
                not 0 <= self.reliance <= 1 or not .2 <= self.floor <= 1 or
                min(self.cv, self.support, self.review, self.quiet) <= 0 or self.value < 0 or
                self.offer not in ("Percentage", "Fixed value", "Free delivery", "Cashback", "Membership")):
            raise ValueError("Invalid policy")


@dataclass(frozen=True)
class Schedule:
    initial: float = .20
    reduced: float = .10
    review: int = 14
    duration: int = 42
    cooldown: int = 56
    stable_days: int = 2

    def __post_init__(self):
        if not (0 < self.reduced < self.initial <= 1 and self.duration >= self.review > 0
                and self.cooldown > 0 and self.stable_days > 0):
            raise ValueError("Invalid taper")


@dataclass(frozen=True)
class Stage:
    name: str = "Monitoring"
    entered: int = 0
    start: int | None = None
    spent: bool = False
    rate: float = 0


def advance(s, day, disengaged, visits, *, authorised=False, ended=False, plan=Schedule()):
    """Hypothetical episode. visits counts dates since last review. ended requires verified expiry."""
    if day < s.entered or visits < 0:
        raise ValueError("Invalid review")
    stable = visits >= plan.stable_days
    if s.name in ("Initial", "Continued", "Reduced"):
        if day-s.start >= plan.duration or not authorised or ended:
            return Stage("Withdrawal", day, spent=True)
    if day-s.entered < plan.review:
        return s
    if s.name == "Monitoring" and disengaged and not stable:
        return Stage("Reassessment" if s.spent else "Reminder", day, spent=s.spent)
    if s.name == "Reminder":
        if authorised and disengaged and visits == 0 and not s.spent:
            return Stage("Initial", day, day, True, plan.initial)
        return Stage("Monitoring", day, spent=True)
    if s.name in ("Initial", "Continued"):
        if stable:
            return Stage("Reduced", day, s.start, True, plan.reduced)
        if s.name == "Initial" and disengaged:
            return Stage("Continued", day, s.start, True, plan.initial)
        return Stage("Withdrawal", day, spent=True)
    if s.name == "Reduced":
        return Stage("Withdrawal", day, spent=True)
    if s.name == "Withdrawal" and ended:
        return Stage("Post-withdrawal", day, spent=True)
    if s.name == "Post-withdrawal" and day-s.entered >= plan.cooldown:
        return Stage("Reassessment" if disengaged else "Monitoring", day, spent=True)
    return s


def routes():
    ROOT.mkdir(exist_ok=True, parents=True)
    path = ROOT/"routes.csv"
    if not path.exists():
        with rp.connect() as db:
            z = rp.hierarchy(*(rp.predict(rp.build(db, level)) for level in rp.GRAINS))
        z[rp.KEY+["prob","level","cv","elapsed","median_gap","gaps"]].to_csv(path,index=False)
    z = pd.read_csv(path)
    ref = recovery.previous()
    joined = z.merge(ref, on=KEY+["level","dept","cat"],validate="1:1")
    if (len(joined)!=len(z) or len(z)!=len(ref) or
            not np.allclose(joined.prob_x, joined.prob_y, equal_nan=True) or
            not z.item.notna().equals(z.level.eq("Product"))):
        raise ValueError("Phase 8 mismatch")
    return z.rename(columns={"gaps":"repeat_gaps"})


def align_recovery(keys, events, *, final=False):
    """Use the latest visible episode, even when it lacks a forecast."""
    dates = (560,616) if final else DATES
    folds = ((561,655),) if final else recovery.FOLDS
    if (not keys.cut.isin(dates).all() or keys.duplicated(KEY).any()
            or events.duplicated(["h","t"]).any() or not events.t.between(113,655 if final else 560).all()):
        raise ValueError("Invalid development keys or episodes")
    scored = events.recovery.notna()
    covered = pd.Series(False, index=events.index)
    for start, stop in folds:
        covered |= events.t.between(start, stop)
    if (scored & (~covered | ~events.recovery.between(0,1))).any():
        raise ValueError("Invalid out-of-time recovery forecast")
    last = pd.merge_asof(keys[KEY].sort_values("cut"),
                         events[["h","t","recovery"]].sort_values("t"),
                         left_on="cut", right_on="t", by="h", direction="backward", tolerance=27)
    last["recovery_applicable"] = last.recovery.notna()
    last["recovery_prediction_day"] = last.t.where(last.recovery_applicable).astype("Int64")
    last["recovery_age_days"] = last.cut - last.recovery_prediction_day
    last["recovery_status"] = np.select(
        [last.t.isna(), last.t.lt(folds[0][0]), last.recovery.isna()],
        ["no_recent_return", "before_coverage", "missing_prediction"], "applicable")
    return last


def intelligence():
    z = rp.integration(routes().assign(wait_days=np.nan)).drop(columns=["hit","wait_days","state"])
    with recovery.connect() as db:
        a = recovery.history(db,z[KEY].assign(t=z.cut+1))
        a["recency"] -= 1
        events = recovery.history(db,recovery.episodes(db))
        labels = recovery.outcomes(db,events,56)
        _, p = recovery.experiment(labels)
        # Phase 9 returns indices into labels. Bind to episode keys before joining.
        forecasts = labels.loc[p.index, ["h","t"]].assign(recovery=p.History)
        events = events.merge(forecasts, on=["h","t"], how="left", validate="1:1")
    last = align_recovery(z, events)
    return (z.merge(a.drop(columns="t"),on=KEY,validate="1:1")
            .merge(last,on=KEY,validate="1:1").sort_values(KEY).reset_index(drop=True))


def decide(x, policy="Integrated", cfg=Config(), *, final=False):
    """One mutually exclusive candidate per household date, independent of follow-up."""
    if policy not in POLICIES or not x.cut.isin((560,616) if final else DATES).all() or x.duplicated(KEY).any():
        raise ValueError("Invalid development decisions")
    d = x.copy()
    d["policy"] = policy
    risk = d.high_Forest if cfg.top == 10 else d.groupby("cut").Forest.transform(
        lambda p: rp.selected(p,cfg.top))
    partial = d.high_Logistic.eq(True)
    supported = d.level.isin(["Product","Category"]) & d.repeat_gaps.ge(5) & d.cv.le(cfg.cv)
    due = supported & d.prob.ge(cfg.floor) & (d.median_gap-d.elapsed).le(14)
    momentum = (d.recent >= d.prior) & d.recency.le(d.typical)
    high = d.share.ge(cfg.reliance)
    recent = d.t.notna()
    conflict = due & (risk | partial)
    thin = d.freq.lt(cfg.support)
    declining = d.recent.lt(d.prior)
    d["quality"] = np.select([thin,conflict,~supported],["Sparse","Conflict","Timing weak"],"Supported")
    d["missing"] = (np.where(d.Logistic.isna(),"category score / ","").astype(object)
                    + np.where(d.recovery.isna(),"recovery unavailable / ","").astype(object)
                    + np.where(~supported,"reliable timing / ","").astype(object)
                    + "treatment effect unknown")
    d["risk_flag"],d["conflict"],d["high_share"] = risk,conflict,high
    d["momentum"],d["due"] = momentum,due
    rules = []
    if policy == "Recency":
        rules = [(d.recency.ge(cfg.quiet),"Reminder","Inactivity threshold")]
    if policy == "Risk":
        rules = [(risk,"Reminder","Overall review band")]
    if policy == "Uniform":
        rules = [(d.cut.notna(),cfg.offer,"Universal offer assumption")]
    if policy == "Reminders":
        rules = [(due,"Reminder","Supported repeat due"),(~supported,"Abstain","Weak timing")]
    if policy == "Integrated":
        rules = [
            (recent & d.recovery.isna(),"Recovery monitoring","Return observed outside forecast coverage"),
            (recent & d.recovery.lt(.5),"Recovery monitoring","Return with uncertain persistence"),
            (recent,"Recovery monitoring","Allow recovery window to mature"),
            (thin,"Abstain","Sparse household history"),
            (conflict,"Monitor","Repeat and absence signals coexist"),
            (momentum & ~risk & ~partial,"No action","Current shopping momentum"),
            (risk & high,"Monitor","Frequent adjustments leave offer need uncertain"),
            (risk & declining & d.value112.ge(cfg.value) & d.recency.ge(cfg.quiet) & ~momentum,
             cfg.offer,"Review hypothetical offer after decline and prolonged silence"),
            (risk & ~momentum,"Reminder","Overall risk without offer justification"),
            (risk,"Monitor","Current activity tempers overall warning"),
            (partial & supported,"Reengage","Established category at conditional risk"),
            (due & d.elapsed.gt(d.median_gap),"Reminder","Past typical repeat interval"),
            (due & d.level.eq("Product"),"Product","Upcoming exact repeat"),
            (due,"Category","Upcoming category fallback"),
            (~supported,"Abstain","Insufficient reliable repeat evidence"),
            (declining,"Monitor","Activity slowing without a strong target")]
    d["action"],d["reason"] = "No action","Observation baseline" if policy=="None" else "No trigger"
    for mask,action,why in reversed(rules):
        d.loc[mask,["action","reason"]] = [action,why]
    target = d.action.isin(["Product","Category","Reengage"]) | (d.action.eq("Reminder") & due & (policy in ("Integrated","Reminders")))
    d["target_cat"] = d.cat.where(target)
    d["target_dept"] = d.dept.where(target)
    d["target_item"] = d.item.where(target & ~d.action.eq("Reengage"))
    d["contact"] = ~d.action.isin(PASSIVE)
    d["hypothetical_benefit"] = d.action.eq(cfg.offer)
    d["evidence_source"] = "observed_history_and_out_of_time_forecasts"
    d["action_status"] = np.where(d.contact, "hypothetical_contact", "passive_proposal")
    d["observed_cost"] = np.nan
    d["cost_status"] = "unknown"
    d["causal_effect_status"] = "unknown"
    d["alternative"] = np.select([d.hypothetical_benefit,d.contact,d.action.eq("Monitor")],
                                  ["Reminder","Monitor","No action"],"Monitor")
    d["review_day"] = d.cut + cfg.review
    d["review_if"] = np.select([recent,thin,conflict],
        ["Check both recovery halves","Wait for more visits","Recheck next purchase"],
        "Recheck cadence and contact history")
    d["assumption"] = "Illustrative rules only. Response and consent unknown."
    return d


def observe(x):
    """Separate outcome plane for auditing completed development windows."""
    keys = x[rp.KEY]
    if not keys.cut.isin(DATES).all():
        raise ValueError("Locked")
    with recovery.connect() as db:
        return db.execute("""SELECT k.cut,k.h,min(l.d-k.cut) AS wait,
          min(l.d-k.cut) FILTER(WHERE l.dept=k.dept AND l.cat=k.cat) AS cat_wait,
          min(l.d-k.cut) FILTER(WHERE l.product_id=k.item) AS item_wait
          FROM keys k LEFT JOIN l ON k.h=l.h AND l.d>k.cut AND l.d<=k.cut+56
          GROUP BY k.cut,k.h""").df()


def audit(d, outcomes):
    a = d.merge(outcomes,on=KEY,validate="1:1")
    if len(a)!=len(d):
        raise ValueError("Incomplete audit")
    a["quick"] = a.wait.le(14).where(a.contact).astype(float)
    a["exact"] = a.item_wait.le(14).where(a.target_item.notna()).astype(float)
    a["category"] = a.cat_wait.le(14).where(
        a.target_cat.notna() & a.target_item.isna() & a.action.ne("Reengage")).astype(float)
    a["partial"] = (a.wait.notna() & a.cat_wait.isna()).where(a.action.eq("Reengage")).astype(float)
    a["abstain"] = a.action.eq("Abstain")
    a["support"] = pd.cut(a.freq,[0,5,11,np.inf],labels=["4–5","6–11","12+"])
    return a


def summary(a, by):
    return a.groupby(by,observed=True).agg(n=("h","size"),contacts=("contact","sum"),
        coverage=("contact","mean"),abstain=("abstain","mean"),offers=("hypothetical_benefit","sum"),
        quick=("quick","mean"),products=("exact","count"),exact14=("exact","mean"),
        categories=("category","count"),cat14=("category","mean"),partial56=("partial","mean"))


def compare(x):
    decisions = {k:decide(x,k) for k in POLICIES}
    outcomes = observe(x)
    frames = pd.concat([audit(d,outcomes) for d in decisions.values()],ignore_index=True)
    a = frames[frames.policy=="Integrated"].copy()
    calls = pd.DataFrame({k:v.contact for k,v in decisions.items()})
    agree = pd.DataFrame({k:calls.eq(v,axis=0).mean() for k,v in calls.items()})
    variants = {"Default":{}, "Lower repeat":{"floor":.35}, "Higher repeat":{"floor":.65},
                "Strict support":{"support":8}, "Narrow risk":{"top":5}, "Wide risk":{"top":20},
                "Lower share":{"reliance":.4}, "Higher share":{"reliance":.8},
                "Higher value":{"value":200}, "Regular only":{"cv":.75}}
    changes = []
    for name,params in variants.items():
        b = decide(x,cfg=replace(Config(),**params))
        changes.append([name,b.contact.sum(),b.hypothetical_benefit.sum(),b.action.eq("Abstain").sum(),
                        b.action.ne(decisions["Integrated"].action).sum()])
    examples = []
    for label,mask in [
        ("Overall",a.hypothetical_benefit),("Partial",a.partial.eq(1)),
        ("Repeat miss",a.exact.eq(0)),("Active",a.action.eq("No action") & a.momentum & ~a.risk_flag),
        ("Adjustments",a.high_share & a.action.eq("Monitor") & a.risk_flag),
        ("Recovery",a.recovery.notna()),("Conflict",a.conflict & a.action.eq("Monitor")),
        ("Sparse",a.action.eq("Abstain") & a.freq.eq(4))]:
        b = a[mask].sort_values(["prob","cut","h"])
        examples.append(b.iloc[len(b)//2].rename(label))
    cases = pd.DataFrame(examples)
    tables = {"policies":summary(frames,"policy"),"dates":summary(frames,["policy","cut"]),
              "segments":summary(frames,["policy","support"]),
              "distribution":pd.crosstab(frames.policy,frames.action),
              "agreement":agree,"sensitivity":pd.DataFrame(changes,columns=[
                  "variant","contacts","offers","abstentions","changed"]).set_index("variant"),
              "evidence":a.groupby("quality").agg(n=("h","size"),conditional=("Logistic","count"),
                   recent=("t","count"),scored=("recovery","count"),contacts=("contact","sum")),
              "cases":cases[["cut","Forest","Logistic","prob","recovery","freq","recency","share",
                              "value112","cat","action","reason","alternative","wait","cat_wait","item_wait"]]}
    decisions["Integrated"].to_csv(ROOT/"decisions.csv",index=False)
    for name,b in tables.items():
        b.to_csv(ROOT/(name+".csv"))
    return tables


def plot(tables):
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(1,2,figsize=(13,5),layout="constrained")
    t = tables["distribution"].loc[list(POLICIES)]
    t.div(t.sum(axis=1),axis=0).plot.barh(stacked=True,ax=axes[0],colormap="tab20")
    axes[0].legend(ncol=3,fontsize=8,loc="upper center",bbox_to_anchor=(.5,-.12))
    axes[0].set(xlabel="Fraction of decisions",ylabel="",title="Candidate mix")
    tables["dates"].coverage.unstack(0).plot(marker="o",ax=axes[1])
    axes[1].set(xlabel="Development day",ylabel="Contact fraction",title="Proposed outreach")
    axes[1].legend(fontsize=8,ncol=2)
    fig.savefig(ROOT/"distribution.png",dpi=150)
    return fig
