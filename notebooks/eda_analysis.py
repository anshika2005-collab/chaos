from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DATA = ROOT 
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)

orders = pd.read_csv(DATA / "orders_cleaned.csv")
customers = pd.read_csv(DATA / "customers_cleaned.csv")
refunds = pd.read_csv(DATA / "refunds_cleaned.csv")
stores = pd.read_csv(DATA / "stores_cleaned.csv")
sessions = pd.read_csv(DATA / "app_sessions_daily_cleaned.csv")
marketing = pd.read_csv(DATA / "marketing_spend_cleaned.csv")

# order_ts_ist already contains +05:30. Do not convert it again.
orders["order_ts_ist"] = pd.to_datetime(orders["order_ts_ist"], errors="coerce")
customers["signup_ts_utc"] = pd.to_datetime(customers["signup_ts_utc"], utc=True, errors="coerce")
customers["signup_ts_ist"] = customers["signup_ts_utc"].dt.tz_convert("Asia/Kolkata")
refunds["refund_ts_utc"] = pd.to_datetime(refunds["refund_ts_utc"], utc=True, errors="coerce")
sessions["date_ist"] = pd.to_datetime(sessions["date_ist"], errors="coerce")
marketing["date_ist"] = pd.to_datetime(marketing["date_ist"], errors="coerce")
stores["open_date"] = pd.to_datetime(stores["open_date"], errors="coerce")

# 1. Monthly order status
orders["month"] = orders["order_ts_ist"].dt.to_period("M").astype(str)
monthly_status = orders.pivot_table(index="month", columns="status", values="order_id",
                                    aggfunc="count", fill_value=0)
ax = monthly_status.plot(kind="bar", figsize=(11, 5))
ax.set(title="Monthly Orders by Status", xlabel="Month (IST)", ylabel="Order count")
plt.xticks(rotation=45, ha="right"); plt.tight_layout()
plt.savefig(OUT / "01_monthly_orders_by_status.png", dpi=160); plt.close()

# 2. Monthly net revenue and delivered orders
delivered = orders[orders["status"].eq("delivered")].copy()
delivered["net_revenue"] = delivered["gmv"] - delivered["discount"] + delivered["delivery_fee"]
monthly = delivered.groupby(delivered["order_ts_ist"].dt.to_period("M")).agg(
    delivered_orders=("order_id", "count"), net_revenue=("net_revenue", "sum"))
fig, ax1 = plt.subplots(figsize=(11, 5))
ax1.plot(monthly.index.astype(str), monthly["net_revenue"], marker="o")
ax1.set(xlabel="Month (IST)", ylabel="Net revenue (₹)", title="Monthly Net Revenue and Delivered Orders")
ax1.tick_params(axis="x", rotation=45)
ax2 = ax1.twinx()
ax2.plot(monthly.index.astype(str), monthly["delivered_orders"], marker="s", linestyle="--")
ax2.set_ylabel("Delivered orders")
fig.tight_layout(); fig.savefig(OUT / "02_monthly_net_revenue_orders.png", dpi=160); plt.close(fig)

# 3. Delivery duration distribution
delivery = delivered.dropna(subset=["delivered_minutes", "promised_minutes"]).copy()
ax = delivery["delivered_minutes"].clip(upper=120).plot(kind="hist", bins=35, figsize=(10, 5))
ax.set(title="Delivered Order Time Distribution (capped at 120 min for display)",
       xlabel="Delivered minutes", ylabel="Order count")
plt.tight_layout(); plt.savefig(OUT / "03_delivery_time_distribution.png", dpi=160); plt.close()

# 4. Customer signups by acquisition channel
customers["signup_month"] = customers["signup_ts_ist"].dt.to_period("M").astype(str)
signup = customers.groupby(["signup_month", "acquisition_channel"]).size().unstack(fill_value=0)
ax = signup.plot(kind="bar", stacked=True, figsize=(11, 5))
ax.set(title="Monthly Customer Signups by Acquisition Channel",
       xlabel="Month (IST)", ylabel="New customers")
plt.xticks(rotation=45, ha="right"); plt.tight_layout()
plt.savefig(OUT / "04_signups_by_channel.png", dpi=160); plt.close()

# 5. Refund amount by reason
reason = refunds.groupby("reason")["amount_inr"].sum().sort_values(ascending=False)
ax = reason.plot(kind="bar", figsize=(9, 5))
ax.set(title="Total Refund Amount by Reason", xlabel="Refund reason", ylabel="Refund amount (₹)")
plt.xticks(rotation=30, ha="right"); plt.tight_layout()
plt.savefig(OUT / "05_refunds_by_reason.png", dpi=160); plt.close()

# 6. App conversion by version (weighted by sessions)
version_conv = sessions.groupby("app_version").apply(
    lambda g: g["orders_placed"].sum() / g["sessions"].sum() * 100)
ax = version_conv.plot(kind="bar", figsize=(7, 5))
ax.set(title="Overall App Conversion by Version", xlabel="App version", ylabel="Conversion rate (%)")
plt.xticks(rotation=0); plt.tight_layout()
plt.savefig(OUT / "06_app_conversion_by_version.png", dpi=160); plt.close()

# 7. Marketing spend by channel
spend = marketing.groupby("channel")["spend_inr"].sum().sort_values(ascending=False)
ax = spend.plot(kind="bar", figsize=(9, 5))
ax.set(title="Total Marketing Spend by Channel", xlabel="Channel", ylabel="Spend (₹)")
plt.xticks(rotation=30, ha="right"); plt.tight_layout()
plt.savefig(OUT / "07_marketing_spend_by_channel.png", dpi=160); plt.close()

# 8. Store count by city
store_city = stores.groupby("city")["store_id"].nunique().sort_values(ascending=False)
ax = store_city.plot(kind="bar", figsize=(9, 5))
ax.set(title="Number of Stores by City", xlabel="City", ylabel="Store count")
plt.xticks(rotation=30, ha="right"); plt.tight_layout()
plt.savefig(OUT / "08_stores_by_city.png", dpi=160); plt.close()

print("EDA complete. Charts saved in:", OUT)


print(orders.columns.tolist())
print(stores.columns.tolist())
print(refunds.columns.tolist())
print(marketing.columns.tolist())
print(sessions.columns.tolist())
