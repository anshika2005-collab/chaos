"""Kirana10 Part A answers and margin bridge, from the raw CSV files.

Usage: python part_a_answers.py [folder_with_raw_csvs]   (default: data/raw)
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

RAW = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw")
OUT = Path("outputs")
OUT.mkdir(exist_ok=True)
PAID = ["google_ads", "meta_ads", "referral", "influencer"]
MONEY = ["gmv", "discount", "delivery_fee"]


def load(name):
    return pd.read_csv(RAW / f"{name}.csv").drop_duplicates()


def ist(series):
    return pd.to_datetime(series, utc=True, format="mixed").dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)


def between(series, start, end):
    """start <= value < end"""
    return (series >= pd.Timestamp(start)) & (series < pd.Timestamp(end))


# ---------- load and clean ----------
orders, customers, refunds = load("orders"), load("customers"), load("refunds")
marketing, sessions = load("marketing_spend"), load("app_sessions_daily")

orders = orders[~orders.customer_id.astype(str).str.startswith("QA") & (orders.store_id != "S000")].copy()
customers = customers[~customers.customer_id.astype(str).str.startswith("QA")].copy()
orders["ts"] = ist(orders.order_ts_utc)
orders = orders[between(orders.ts, "2026-04-01", "2026-12-01")].copy()
print("Repeated order_id rows left after exact de-duplication:", orders.order_id.duplicated().sum())

# Some stores' new billing system records paise. Test each order, so a mid-day switch is not missed.
per_item = orders.gmv / orders["items"].clip(lower=1)
paise = per_item > 20 * per_item.median()
orders[MONEY] = orders[MONEY].astype(float)
orders.loc[paise, MONEY] /= 100
if paise.any():
    print("\nConverted from paise to rupees (check this):")
    print(orders[paise].groupby("store_id").ts.agg(["min", "max", "count"]))

d = orders[orders.status == "delivered"].copy()
d["net_revenue"] = d.gmv - d.discount + d.delivery_fee
d["late"] = d.delivered_minutes > d.promised_minutes + 5
d["month"] = d.ts.dt.month
d["refund"] = d.order_id.map(refunds.groupby("order_id").amount_inr.sum()).fillna(0)

# Cost model: every column is signed so that they add up to contribution margin
parts = pd.DataFrame({
    "Basket margin (GMV less 76% cost of goods)": 0.24 * d.gmv,
    "Discount": -d.discount,
    "Delivery fee": d.delivery_fee,
    "Rider payout": -(32 + 1.5 * d.delivered_minutes),
    "Packaging": -6.0,
    "Payment gateway": -np.where(d.payment_method.str.upper().isin(["UPI", "CARD"]), 0.018 * d.net_revenue, 0),
    "Refunds": -d.refund,
})
d["cm"] = parts.sum(axis=1)

answers = []


def answer(q, what, value, report):
    answers.append({"q": q, "item": what, "computed": value, "report": report})


# ---------- A1 to A3 ----------
answer("A1", "Clean delivered orders", len(d), "473660")
answer("A2", "October net revenue", round(d[d.month == 10].net_revenue.sum()), "24441777")
cm = d.groupby("month").cm.mean()
answer("A3", "CM per order, September", round(cm.get(9, np.nan), 2), "14.47")
answer("A3", "CM per order, November", round(cm.get(11, np.nan), 2), "-69.92")

# ---------- A4 and A5: retention ----------
signup = ist(customers.signup_ts_utc)
new_ids = set(customers[signup >= "2026-04-01"].customer_id)
h = d[d.customer_id.isin(new_ids)].sort_values(["customer_id", "ts"])
h = h.assign(n=h.groupby("customer_id").cumcount(), next_ts=h.groupby("customer_id").ts.shift(-1))
first = h[h.n == 0].copy()
first["repeat"] = (first.next_ts - first.ts) <= pd.Timedelta(hours=720)
july = first[first.month == 7]
answer("A4", "July cohort size", len(july), "7297")
answer("A4", "July 30-day repeat %", round(july.repeat.mean() * 100, 2), "71.50")
early = first[first.month.between(4, 8)]
answer("A5", "Repeat %, late first order", round(early[early.late].repeat.mean() * 100, 2), "58.52")
answer("A5", "Repeat %, on-time first order", round(early[~early.late].repeat.mean() * 100, 2), "71.75")

# ---------- A6: broken store ----------
worst = d[d.month == 11].groupby("store_id").late.mean().idxmax()
s = d[d.store_id == worst]
weekly = s.groupby(s.ts.dt.to_period("W-SUN")).late.mean()
above = weekly[weekly > 0.25]
answer("A6", "Store with highest November late share", worst, "B03")
answer("A6", "First week above 25% (Monday)", str(above.index[0].start_time.date()) if len(above) else "none", "2026-09-07")

# ---------- A7: refund abuse (screening rule, review the printed tables) ----------
d["refunded"] = d.refund > 0
riders = d.groupby("rider_id").agg(orders=("order_id", "size"), rate=("refunded", "mean"), rupees=("refund", "sum"))
riders = riders[riders.orders >= 30]
flagged = riders[riders.rate > max(3 * riders.rate.median(), 0.10)].index
via = d[d.rider_id.isin(flagged) & d.refunded].groupby("customer_id").size()
all_orders = d.groupby("customer_id").refunded.agg(["size", "sum"])
ring = [c for c, n in via.items() if n >= 2 and all_orders.loc[c, "sum"] / all_orders.loc[c, "size"] >= 0.3]
print("\nHighest rider refund rates:\n", riders.sort_values("rate", ascending=False).head(10))
# Sensitivity of the account count to the threshold, and the weakest members
s_all = d.groupby("customer_id").agg(orders=("order_id", "size"), refunded=("refunded", "sum"), rupees=("refund", "sum"))
s_all["via_flagged"] = via.reindex(s_all.index).fillna(0).astype(int)
s_all["share"] = s_all.refunded / s_all.orders
print("\nA7 check: minimum refunds via flagged riders -> accounts, rupees")
for k in range(1, 6):
    g = s_all[(s_all.via_flagged >= k) & (s_all.share >= 0.3)]
    print(k, len(g), round(g.rupees.sum()))
print(s_all.loc[ring].sort_values(["via_flagged", "share"]).head(8))
answer("A7", "Rider IDs", ", ".join(sorted(flagged)), "RD1598, RD6214, RD8567, RD9255")
answer("A7", "Customer accounts", len(ring), "123")
answer("A7", "Refunded to those accounts", round(d[d.customer_id.isin(ring)].refund.sum()), "2030496")

# ---------- A8: app versions ----------
a = sessions.copy()
a["date"] = pd.to_datetime(a.date_ist, format="mixed")
a["v"] = a.app_version.astype(float)
a = a[between(a.date, "2026-09-01", "2026-12-01")]
tot = a.groupby("v")[["orders_placed", "sessions"]].sum()
city = a.groupby(["city", "v"])[["orders_placed", "sessions"]].sum()
rate = (city.orders_placed / city.sessions).unstack().dropna()
weight = city.sessions.unstack().loc[rate.index, 5.0]
diff = ((rate[5.0] - rate[4.9]) * weight).sum() / weight.sum() * 100
for v, rep in [(4.9, "10.227"), (5.0, "7.731")]:
    answer("A8", f"Conversion % v{v}", round(tot.orders_placed[v] / tot.sessions[v] * 100, 3), rep)
answer("A8", "Within-city difference (pp)", round(diff, 3), "0.736")
answer("A8", "Verdict", "better" if diff > 0 else "worse", "better")

# ---------- A9: FEST50 ----------
old = set(d[d.ts < "2026-10-01"].customer_id)
fest = d[d.coupon_code == "FEST50"]
e = d[d.customer_id.isin(old)]
answer("A9", "FEST50 orders by existing customers %", round(fest.customer_id.isin(old).mean() * 100, 2), "67.31")
answer("A9", "Avg GMV Aug-Sep", round(e[e.month.isin([8, 9])].gmv.mean(), 2), "419.95")
answer("A9", "Avg GMV Oct-Nov", round(e[e.month.isin([10, 11])].gmv.mean(), 2), "386.36")

# ---------- A10: CAC ----------
m = marketing[between(pd.to_datetime(marketing.date_ist, format="mixed"), "2026-10-01", "2026-11-01")]
spend = m.groupby("channel").spend_inr.sum()
oct_new = customers[between(signup, "2026-10-01", "2026-11-01")].groupby("acquisition_channel").customer_id.nunique()
cac = (spend.reindex(PAID) / oct_new.reindex(PAID))
for ch, rep in zip(PAID, ["224.82", "181.06", "115.74", "3711.42"]):
    answer("A10", f"CAC {ch}", round(cac[ch], 2), rep)
answer("A10", "Cheapest", cac.idxmin(), "referral")
answer("A10", "Most expensive", cac.idxmax(), "influencer")

# ---------- outputs ----------
table = pd.DataFrame(answers)
table.to_csv(OUT / "part_a_answers.csv", index=False)
bridge = parts.groupby(d.month).mean().reindex([9, 11]).T
bridge.columns = ["September", "November"]
bridge["Change"] = bridge.November - bridge.September
bridge.loc["Contribution margin"] = bridge.sum()
bridge.round(2).to_csv(OUT / "margin_bridge.csv")
monthly = d.groupby("month").agg(orders=("order_id", "size"), gmv=("gmv", "sum"))
monthly.to_csv(OUT / "monthly_clean.csv")
print("\n", table.to_string(index=False))
print("\nMargin bridge (Rs per order):\n", bridge.round(2))
print("\nClean monthly orders and GMV:\n", monthly.round(0))

# ---------- dashboard gap: from every raw row to clean delivered GMV ----------
raw = pd.read_csv(RAW / "orders.csv")
raw["month"] = ist(raw.order_ts_utc).dt.month
raw["gmv"] = np.where(raw.gmv / raw["items"].clip(lower=1) > 20 * per_item.median(), raw.gmv / 100, raw.gmv)
dup = raw.drop(columns=["month", "gmv"]).duplicated()
test = ~dup & (raw.customer_id.astype(str).str.startswith("QA") | (raw.store_id == "S000"))
cancel = ~dup & ~test & (raw.status != "delivered")
gap = pd.DataFrame({
    "all rows": raw.groupby("month").gmv.sum(),
    "duplicates": raw[dup].groupby("month").gmv.sum(),
    "test": raw[test].groupby("month").gmv.sum(),
    "cancelled": raw[cancel].groupby("month").gmv.sum(),
    "clean": raw[~dup & ~test & ~cancel].groupby("month").gmv.sum(),
}).reindex(range(4, 12)).fillna(0).round().astype(int)
gap.to_csv(OUT / "gmv_gap.csv")
print("\nGMV gap (Rs):\n", gap.to_string())

# ---------- does the refund ring overlap with Hyderabad? ----------
city_of = load("stores").set_index("store_id").city
d["city"] = d.store_id.map(city_of)
hyd = d[d.city == "Hyderabad"]
print("\nHyderabad refunds:", round(hyd.refund.sum()),
      "| of which ring accounts:", round(hyd[hyd.customer_id.isin(ring)].refund.sum()))
