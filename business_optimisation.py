"""Phase 11. Scenario accounting over frozen development decisions only."""
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix, vstack

import incentive_dependency as history
import retention_recommendation as policy

ROOT = Path("data/phase11")
DISCOUNTS = ("Ten", "Twenty", "Capped", "Taper", "Reminder first")
EXTRAS = ("Fixed value", "Free delivery", "Cashback", "Membership")
BASELINES = ("Equal", "Risk", "Value", "Cheap", "Integrated", "Optimised")


@dataclass(frozen=True)
class Scenario:
    # Currency units per wave, or per thousand eligible decisions.
    budget: float = 100
    normalised: bool = False
    capacity: int = 250
    contact: float = .15
    overhead: float = .05
    margin: float = .25
    lifetime: float = 1
    redemption: float = .25
    funding: float = 0
    eligible_limit: float = 80
    cap: float = 4
    fixed: float = 5
    delivery: float = 6
    cashback: float = .05
    membership: float = 8
    review: int = 14
    windows: int = 1
    continuation: float = .5
    initial: float = .20
    reduced: float = .10
    reminder_delta: float = .004
    suggestion_delta: float = .006
    category_delta: float = .010
    offer_delta: float = .04
    twenty_bonus: float = 0
    extra_delta: float | None = None
    response: float = 1
    baseline: float = .80
    retention_value: float = 50
    weight: float = 0
    conservative: bool = False
    loss_fraction: float = .25  # Expected spending share only. Full liability has its own ceiling.
    supported_only: bool = False
    menu: tuple = ("Ten", "Twenty")

    def __post_init__(self):
        for k,v in vars(self).items():
            if k != "menu" and v is not None and (not np.isfinite(v) or (k!="response" and v<0)):
                raise ValueError(k)
        if (max(self.margin,self.redemption,self.funding,self.continuation,self.cashback,
                self.weight,self.baseline,self.loss_fraction)>1 or
                not 0 < self.reduced < self.initial <= 1 or
                any(type(i) is not int for i in (self.capacity,self.review,self.windows)) or
                min(self.review,self.windows)<1 or self.review*max(2,self.windows)>56 or
                len(set(self.menu))!=len(self.menu) or set(self.menu)-set(DISCOUNTS+EXTRAS)):
            raise ValueError("Invalid assumptions")

    def cents(self, n):
        return int(np.floor(self.budget*100*(n/1000 if self.normalised else 1)+1e-8))


def load():
    d = pd.read_csv("data/phase10/decisions.csv")
    if (len(d)!=9581 or d.duplicated(policy.KEY).any() or set(d.cut)!=set(policy.DATES)
            or not d.policy.eq("Integrated").all() or not d.cost_status.eq("unknown").all()
            or not d.causal_effect_status.eq("unknown").all() or d.observed_cost.notna().any()
            or not d.recovery_applicable.equals(d.recovery.notna())
            or not (d.cut-d.recovery_prediction_day).equals(d.recovery_age_days)
            or not d.recovery_age_days.dropna().between(0,27).all()):
        raise ValueError("Expected corrected development decisions")
    return d.sort_values(policy.KEY).reset_index(drop=True)


def audit():
    with history.connect() as db:
        return db.execute("""WITH b AS (SELECT basket_id,sum(sales) amount FROM l GROUP BY 1)
          SELECT count(*) AS lines, sum(sales) AS recorded, sum(retail_disc) AS retail,
          sum(coupon_disc) AS coupon, sum(coupon_match_disc) AS matched,
          (SELECT count(*) FROM b) AS baskets, (SELECT median(amount) FROM b) AS median_basket,
          (SELECT count(*) FROM visits) AS visit_days, count(distinct h) AS homes,
          (SELECT count(*) FROM assigned) AS assignments,
          (SELECT sum(uses>0) FROM assigned) AS redeemed_assignments,
          (SELECT count(*) FROM red) AS redemption_events FROM l""").df()


def terms(name, basket, s):
    """Return full and expected benefit liabilities, contact slots and incremental probability."""
    if name in policy.PASSIVE or name=="Withdrawal":
        return 0,0,0,0
    delta = {"Reminder":s.reminder_delta,"Product":s.suggestion_delta,
             "Category":s.suggestion_delta,"Reengage":s.category_delta}
    if name in delta:
        return 0,0,1,delta[name]
    if name in EXTRAS and s.extra_delta is None:
        raise ValueError("Missing instrument response")
    face = {"Ten":.10*basket,"Twenty":.20*basket,"Capped":np.minimum(.20*basket,s.cap),
            "Fixed value":np.minimum(s.fixed,basket),"Free delivery":s.delivery,
            "Membership":s.membership,"Cashback":s.cashback*basket}
    if name=="Taper":
        maximum = (s.initial+s.reduced)*basket
        exposed = (s.initial+s.continuation*s.reduced)*basket
        slots = 2
    elif name=="Reminder first":
        maximum = s.reduced*basket
        exposed = s.continuation*maximum
        slots = 2
    else:
        maximum = face[name]*s.windows
        exposed = face[name]*sum(s.continuation**j for j in range(s.windows))
        slots = s.windows
    effect = s.extra_delta if name in EXTRAS else s.offer_delta
    if name=="Twenty":
        effect += s.twenty_bonus
    return maximum*(1-s.funding), exposed*s.redemption*(1-s.funding), slots, effect


def price(d, name, s):
    a = d.copy()
    basket = (a.value112/a.freq).clip(0,s.eligible_limit)
    full, expected, slots, delta = terms(name,basket,s)
    a["instrument"] = name
    a["economics_source"] = "hypothetical_scenario"
    a["duration_days"] = slots*s.review
    a["baseline_assumed"] = s.baseline
    a["slots"] = slots
    a["eligible_amount"] = basket
    a["benefit_cost"] = expected
    a["operations"] = slots*(s.contact+s.overhead)
    a["cost"] = a.operations+expected
    a["reserve"] = np.ceil((a.operations+full)*100-1e-9).astype(int)
    a["delta"] = delta*s.response
    if not 0 <= s.baseline+delta*s.response <= 1:
        raise ValueError("Infeasible scenario probability")
    a["unit_value"] = a.value112.clip(lower=0)*.5*s.margin*s.lifetime
    a["gross_increment"] = a.unit_value*a.delta
    a["net"] = a.gross_increment-a.cost
    a["break_even"] = a.cost/a.unit_value.where(a.unit_value>0)
    return a


def candidates(d,s, *, final=False):
    if (not d.cut.isin((560,616) if final else policy.DATES).all() or d.duplicated(policy.KEY).any()
            or not d.policy.eq("Integrated").all() or not d.freq.ge(4).all()
            or not np.isfinite(d.value112).all() or not d.action.isin(policy.PASSIVE+(
                "Product","Category","Reengage","Reminder","Percentage")).all()
            or not d.contact.equals(~d.action.isin(policy.PASSIVE))):
        raise ValueError("Invalid decision universe")
    eligible = d[d.contact & (~d.quality.isin(["Sparse","Conflict"]))]
    if s.supported_only:
        eligible = eligible[eligible.quality.eq("Supported")]
    offers = eligible[eligible.action.eq("Percentage")]
    options = [price(eligible,"Reminder",s)]
    for name in ("Product","Category","Reengage"):
        options.append(price(eligible[eligible.action.eq(name)],name,s))
    for name in s.menu:
        if name not in EXTRAS or s.extra_delta is not None:
            options.append(price(offers,name,s))
    a = pd.concat(options,ignore_index=True)
    a["primary"] = a.instrument.eq(a.action) | (a.action.eq("Percentage") &
        a.instrument.eq(next((k for k in s.menu if k not in EXTRAS or s.extra_delta is not None),"Reminder")))
    return a.sort_values(["cut","h","instrument"]).reset_index(drop=True)


def optimise(a,limit,s):
    """Binary multiple-choice knapsack. Empty portfolio feasible."""
    # Exchange rate is an explicit preference, independent of the contribution proxy.
    score = (1-s.weight)*a.net+s.weight*s.retention_value*a.delta
    if s.conservative:
        score = .25*a.gross_increment-a.cost
    good = score.gt(0) & a.reserve.le(limit) & a.slots.le(s.capacity)
    z = a.loc[good].copy()
    if z.empty:
        return z
    ids, homes = pd.factorize(z.h)
    group = csc_matrix((np.ones(len(z)),(ids,np.arange(len(z)))),shape=(len(homes),len(z)))
    rows = [group,csc_matrix(z[["reserve","slots"]].to_numpy().T)]
    caps = [*np.ones(len(homes)),limit,s.capacity]
    if s.conservative:
        rows.append(csc_matrix([z.cost.to_numpy()]))
        caps.append(s.loss_fraction*limit/100)
    # Stable household/instrument order. Tiny deterministic preference for lower reserve.
    objective = score.loc[good].to_numpy()-1e-9*z.reserve.to_numpy()/max(limit,1)
    result = milp(-objective,integrality=1,bounds=Bounds(0,1),
                  constraints=LinearConstraint(vstack(rows),-np.inf,caps),
                  options={"mip_rel_gap":0})
    if not result.success:
        raise RuntimeError(result.message)
    return z.iloc[np.flatnonzero(result.x>.5)]


def choose(a,n,s,method="Optimised"):
    if a.cut.nunique()>1 or method not in BASELINES:
        raise ValueError("One wave and known method required")
    limit = s.cents(n)
    if method=="Optimised":
        z = optimise(a,limit,s)
    else:
        if s.conservative:
            raise ValueError("Use downside constraint with optimisation")
        if method=="Equal":
            # Equal reminder expenditure, seeded rationing when universal coverage is infeasible.
            b = a[a.instrument=="Reminder"].sample(frac=1,random_state=110)
        elif method=="Cheap":
            b = a.sort_values(["cost","reserve","h","primary"],ascending=[True,True,True,False])
        else:
            b = a[a.primary].copy()
            if method=="Integrated":
                b["priority"] = b.action.map({"Percentage":0,"Reengage":1,"Reminder":2,
                                               "Product":3,"Category":4})
                b = b.sort_values(["priority","Forest","h"],ascending=[True,False,True])
            else:
                b = b.sort_values(["Forest" if method=="Risk" else "value112","h"],
                                  ascending=[False,True])
        used = slots = 0
        keep = {}
        for i,h,c,k in b[["h","reserve","slots"]].itertuples():
            if h not in keep and used+c<=limit and slots+k<=s.capacity:
                used += c
                slots += k
                keep[h] = i
        z = b.loc[list(keep.values())]
    if (z.h.duplicated().any() or z.reserve.sum()>limit or z.slots.sum()>s.capacity or
            (z.cost*100>z.reserve+1e-7).any() or
            (s.conservative and z.cost.sum()>s.loss_fraction*limit/100+1e-6)):
        raise ArithmeticError("Infeasible portfolio")
    return z


def allocate(d,s,method="Optimised", *, final=False):
    a = candidates(d,s,final=final)
    waves = [choose(a[a.cut==day],len(g),s,method) for day,g in d.groupby("cut")]
    return pd.concat(waves,ignore_index=True)


def metrics(d,z,s):
    budget = sum(s.cents(n) for n in d.groupby("cut").size())/100
    reserved = z.reserve.sum()/100
    retained = z.delta.sum()
    cost = z.cost.sum()
    return dict(budget=budget, reserved=reserved, use=reserved/budget if budget else 0,
                decisions=len(z), homes=z.h.nunique(), slots=z.slots.sum(),
                offers=z.instrument.isin(DISCOUNTS+EXTRAS).sum(),
                cost=cost, retained=retained, net=z.net.sum(),
                per_retained=cost/retained if retained>0 else np.nan,
                frequent=z.freq.ge(12).mean(), high_value=z.value112.ge(500).mean(),
                share_top=z.groupby("h").cost.sum().nlargest(10).sum()/cost if cost else np.nan)


def experiments(d):
    ROOT.mkdir(parents=True,exist_ok=True)
    out = {"audit":audit()}
    s = Scenario()
    register = {}
    book = {}
    portfolios = {}

    def run(label, settings, frame=d, method="Optimised"):
        if label in register:
            raise ValueError("Duplicate scenario label")
        register[label] = dict(method=method, **vars(settings))
        z = allocate(frame,settings,method)
        book[label] = metrics(frame,z,settings)
        portfolios[label] = z
        return z

    def finish(key):
        out[key] = pd.DataFrame(book).T.rename_axis("scenario")
        book.clear()

    for label,settings in [
        ("Guarded",replace(s,budget=30,capacity=100,margin=.18,conservative=True)),
        ("Growth",s),
        ("Mixed",replace(s,budget=200,capacity=400,margin=.30,lifetime=1.5,weight=.5)),
        ("Per thousand",replace(s,budget=50,normalised=True))]:
        run(label,settings)
    finish("settings")
    base = portfolios["Growth"]
    base.to_csv(ROOT/"selected.csv",index=False)
    waves = []
    for cut,g in d.groupby("cut"):
        waves.append(dict(cut=cut,eligible=len(g),**metrics(g,base[base.cut==cut],s)))
    out["waves"] = pd.DataFrame(waves).set_index("cut")
    for budget in (25,100,200,300):
        for method in BASELINES:
            run(f"{budget} {method}",replace(s,budget=budget,capacity=500 if budget==300 else 250),method=method)
    finish("baselines")
    mix = {}
    for w in (0,.25,.5,.75,1,"Guard"):
        cfg = replace(s,conservative=True) if w=="Guard" else replace(s,weight=w)
        z = run(str(w),cfg)
        mix[str(w)] = z.instrument.value_counts()
    finish("objectives")
    out["mix"] = pd.DataFrame(mix).T.fillna(0).astype(int).rename_axis("objective")
    variants = {
        "Reference":{}, "Margin 10%":{"margin":.10}, "Margin 40%":{"margin":.40},
        "Redeem 5%":{"redemption":.05}, "Redeem 60%":{"redemption":.60},
        "Half value":{"lifetime":.5}, "Double value":{"lifetime":2},
        "Contact 0.45":{"contact":.45}, "Two windows":{"windows":2},
        "Four windows":{"windows":4}, "Half funding":{"funding":.5}, "Capacity 100":{"capacity":100},
        "Capacity 450":{"capacity":450}, "Supported only":{"supported_only":True},
        "Taper only":{"menu":("Taper",)}, "No offers":{"menu":()}, "Missing response":{"menu":EXTRAS},
        "20 gains 4pp":{"twenty_bonus":.04}, "No margin":{"margin":0}}
    keys = set(zip(base.cut,base.h,base.instrument))
    for name,params in variants.items():
        z = run(name,replace(s,**params))
        book[name]["new_choices"] = len(set(zip(z.cut,z.h,z.instrument))-keys)
    for floor in (.35,.65):
        other = policy.decide(d,cfg=policy.Config(floor=floor))
        z = run(f"Floor {floor}",s,other)
        book[f"Floor {floor}"]["new_choices"] = len(set(zip(z.cut,z.h,z.instrument))-keys)
    finish("sensitivity")
    response = []
    for mult in (-.5,0,.25,1,2):
        cfg = replace(s,response=mult)
        z = run(f"response {mult}",cfg)
        response.append(dict(multiplier=mult,frozen_net=base.gross_increment.sum()*mult-base.cost.sum(),
                             frozen_retained=base.delta.sum()*mult,adapted_net=z.net.sum(),
                             adapted_decisions=len(z)))
    out["response"] = pd.DataFrame(response).set_index("multiplier")
    book.clear()
    offers = d[d.action.eq("Percentage")]
    rows = []
    for instrument in ("Monitor","Reminder",*DISCOUNTS,*EXTRAS,"Withdrawal"):
        priced = price(offers,instrument,replace(s,extra_delta=.04))
        rows.append(dict(instrument=instrument,n=len(priced),slots=priced.slots.iloc[0],
            reserve=priced.reserve.sum()/100,cost=priced.cost.sum(),benefits=priced.benefit_cost.sum(),
            required=priced.cost.sum()/priced.unit_value.sum(),delta=priced.delta.mean(),
            net=priced.net.sum(),positive=priced.net.gt(0).sum()))
    out["offers"] = pd.DataFrame(rows).set_index("instrument")
    out["cases"] = cases(d,portfolios,s)
    out["assumptions"] = pd.DataFrame(register).T.rename_axis("scenario")
    # Single-window sensitivity. Assume redemption requires a return, no induced losses,
    # and all users redeem against the full capped amount. Hold expected cost fixed.
    bounds = []
    for k in ("Ten","Twenty","Capped"):
        a = price(offers,k,s)
        basis = a.eligible_amount*(.1 if k=="Ten" else .2)
        if k=="Capped":
            basis = basis.clip(upper=s.cap)
        bounds.append(dict(offer=k, lower=(basis*(s.redemption-a.delta).clip(lower=0)).sum(),
                           upper=(basis*min(s.baseline,s.redemption)).sum()))
    out["natural"] = pd.DataFrame(bounds).set_index("offer")
    for name,table in out.items():
        table.to_csv(ROOT/(name+".csv"))
    return out


def cases(d,portfolios,s):
    """Illustrations selected by portfolio differences, never future outcomes."""
    frame = d.set_index(policy.KEY).copy()
    for label,source in [("choice","Growth"),("tight","25 Optimised"),("bonus","20 gains 4pp"),
                         ("retention","1"),("ample","200 Optimised")]:
        frame[label] = portfolios[source].set_index(policy.KEY).instrument.reindex(frame.index).fillna("Pass")
    for k in ("Ten","Twenty","Taper"):
        a = price(frame[frame.action.eq("Percentage")],k,s)
        frame[k] = a.net
    rows = []
    for label,mask in [
        ("Risk",frame.choice.eq("Ten") & frame.tight.eq("Pass")),
        ("Monitor",frame.action.eq("Monitor") & frame.ample.eq("Pass")),
        ("Repeat",frame.choice.eq("Reminder") & frame.due & frame.prob.ge(.7)),
        ("Cost",frame.Ten.lt(0) & frame.choice.eq("Pass")),
        ("Rate",frame.choice.eq("Ten") & frame.bonus.eq("Twenty")),
        ("Review",frame.Ten.gt(0) & frame.Taper.lt(0)),
        ("Trade",frame.choice.eq("Pass") & frame.retention.ne("Pass"))]:
        b = frame[mask].sort_values("value112").reset_index()
        if b.empty:
            raise ValueError(label)
        rows.append(b.iloc[len(b)//2].rename(label))
    return pd.DataFrame(rows)[["cut","Forest","prob","freq","value112","action","choice",
                               "tight","bonus","retention","Ten","Twenty","Taper"]]


def budget_comparison(t):
    """Pair five-wave net totals with the actual per-wave operating limits."""
    config = t["assumptions"][["budget", "capacity", "method", "normalised"]]
    rows = t["baselines"][["net"]].join(config, validate="1:1")
    if rows.isna().any().any() or rows.normalised.any():
        raise ValueError("Absolute per-wave settings required")
    return rows.pivot(index=["budget", "capacity"], columns="method", values="net")


def visual(t):
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(2,2,figsize=(12,8),layout="constrained")
    ax,b,c,e = axes.flat
    q = t["objectives"]
    for name,row in q.iterrows():
        ax.scatter(row.retained,row.net)
        ax.annotate(name,(row.retained,row.net),xytext=(4,3),textcoords="offset points")
    ax.margins(x=.15,y=.14)
    ax.set(xlabel="Assumed incremental household periods",ylabel="Net CU",title="Objective weights")
    t["response"][["frozen_net","adapted_net"]].plot(ax=b,marker="o")
    b.axhline(0,color="grey",lw=.7)
    b.set(title="Downside under response misspecification",ylabel="Net CU")
    u = t["offers"].loc[["Ten","Twenty","Capped","Taper","Reminder first"]]
    (100*u.required).plot.barh(ax=c,color="#007677")
    c.axvline(4,color="#b54331",label="Assumed 4 pp")
    c.legend()
    c.set(xlabel="Incremental percentage points",title="Break-even on 133 potential offers",ylabel="")
    v = budget_comparison(t)
    v.plot.bar(ax=e, width=.82, rot=0)
    e.set_xticklabels([f"{budget:g} CU\n{slots:g} slots" for budget, slots in v.index])
    e.set(title="Highest budget also doubles contact capacity",
          xlabel="Budget and contact capacity per wave", ylabel="Five-wave net CU")
    e.axhline(0, color="grey", lw=.7)
    e.legend(fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(.5, 1))
    e.set_ylim(top=v.max().max()*1.27)
    fig.savefig(ROOT/"business.png",dpi=150)
    return fig
