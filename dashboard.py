from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Project paths
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "notebooks"

# Dashboard settings
st.set_page_config(
    page_title="Kirana10 Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

# Load datasets
orders = pd.read_csv(DATA / "orders_cleaned.csv")
orders["order_ts_ist"] = pd.to_datetime(orders["order_ts_ist"])
st.write("Orders columns:", orders.columns.tolist())
st.write("Orders shape:", orders.shape)
# A9: Data Validation

st.subheader("A9: FEST50 Analysis")

st.write("Order Status:")
st.write(orders["status"].value_counts(dropna=False))

st.write("Coupon Codes:")
st.write(orders["coupon_code"].value_counts(dropna=False).head(15))

st.write("Date Range:")
st.write(
    orders["order_ts_ist"].min(),
    orders["order_ts_ist"].max()
)

# A9: Prepare Clean Delivered Orders

clean_orders = orders.drop_duplicates().copy()

# Remove QA accounts
clean_orders = clean_orders[
    ~clean_orders["customer_id"].astype(str).str.startswith("QA")
].copy()

# Remove lab store
clean_orders = clean_orders[
    clean_orders["store_id"] != "S000"
].copy()

# Keep delivered orders only
clean_orders = clean_orders[
    clean_orders["status"] == "delivered"
].copy()

# Ensure IST datetime format
clean_orders["order_ts_ist"] = pd.to_datetime(
    clean_orders["order_ts_ist"],
    errors="coerce"
)

st.subheader("A9: Clean Delivered Orders")

st.write("Clean delivered orders:", len(clean_orders))

st.write(
    "FEST50 delivered orders:",
    (clean_orders["coupon_code"] == "FEST50").sum()
)


# Identify existing customers before October 2026

existing_customer_ids = clean_orders[
    clean_orders["order_ts_ist"] < "2026-10-01"
]["customer_id"].unique()

st.write("Existing customers:", len(existing_customer_ids))




# FEST50 orders placed by existing customers

fest50_orders = clean_orders[
    clean_orders["coupon_code"] == "FEST50"
]

existing_fest50_orders = fest50_orders[
    fest50_orders["customer_id"].isin(existing_customer_ids)
]

fest50_existing_percentage = (
    len(existing_fest50_orders) / len(fest50_orders)
) * 100

st.write(
    "FEST50 orders by existing customers (%):",
    round(fest50_existing_percentage, 2)
)





# Existing customers' delivered orders in Aug-Sep 2026

aug_sep_orders = clean_orders[
    (clean_orders["customer_id"].isin(existing_customer_ids)) &
    (clean_orders["order_ts_ist"] >= "2026-08-01") &
    (clean_orders["order_ts_ist"] < "2026-10-01")
]

avg_gmv_aug_sep = aug_sep_orders["gmv"].mean()

st.write(
    "Average GMV per delivered order (Aug-Sep 2026):",
    round(avg_gmv_aug_sep, 2)
)


# Existing customers' delivered orders in Oct-Nov 2026

oct_nov_orders = clean_orders[
    (clean_orders["customer_id"].isin(existing_customer_ids)) &
    (clean_orders["order_ts_ist"] >= "2026-10-01") &
    (clean_orders["order_ts_ist"] < "2026-12-01")
]

avg_gmv_oct_nov = oct_nov_orders["gmv"].mean()

st.write(
    "Average GMV per delivered order (Oct-Nov 2026):",
    round(avg_gmv_oct_nov, 2)
)
customers = pd.read_csv(DATA / "customers_cleaned.csv")
refunds = pd.read_csv(DATA / "refunds_cleaned.csv")
stores = pd.read_csv(DATA / "stores_cleaned.csv")
sessions = pd.read_csv(DATA / "app_sessions_daily_cleaned.csv")
marketing = pd.read_csv(DATA / "marketing_spend_cleaned.csv")

# Parse dates
orders["order_ts_ist"] = pd.to_datetime(orders["order_ts_ist"])

# Dashboard heading
st.title("🛒 Kirana10 Analytics Dashboard")
st.subheader("Business Performance Overview | April–November 2026")

st.success("All six datasets loaded successfully!")

# City Filter
city_list = ["All Cities"] + sorted(stores["city"].dropna().unique().tolist())

selected_city = st.sidebar.selectbox(
    "Select City",
    city_list
)
# Date Filter
min_date = orders["order_ts_ist"].min().date()
max_date = orders["order_ts_ist"].max().date()

start_date = st.sidebar.date_input(
    "Start Date",
    value=min_date,
    min_value=min_date,
    max_value=max_date
)

end_date = st.sidebar.date_input(
    "End Date",
    value=max_date,
    min_value=min_date,
    max_value=max_date
)
# Apply City Filter
if selected_city != "All Cities":
    city_stores = stores.loc[
        stores["city"] == selected_city, "store_id"
    ]
    filtered_orders = orders[
        orders["store_id"].isin(city_stores)
    ].copy()
else:
    filtered_orders = orders.copy()

# Apply Date Filter
filtered_orders["order_ts_ist"] = pd.to_datetime(
    filtered_orders["order_ts_ist"], errors="coerce"
)

filtered_orders = filtered_orders.loc[
    filtered_orders["order_ts_ist"].dt.date.between(
        start_date, end_date
    )
].copy()


# Apply City and Date Filters to Refunds
filtered_refunds = refunds[
    refunds["order_id"].isin(filtered_orders["order_id"])
].copy()

# KPI calculations
total_orders = len(orders)
delivered_orders = (orders["status"] == "delivered").sum()
total_customers = len(customers)
total_refunds = refunds["amount_inr"].sum()

# Display KPI cards
col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Orders", f"{total_orders:,}")
col2.metric("Delivered Orders", f"{delivered_orders:,}")
col3.metric("Total Customers", f"{total_customers:,}")
col4.metric("Total Refunds", f"₹{total_refunds:,.0f}")

st.divider()

st.subheader("Dataset Overview")

dataset_info = pd.DataFrame({
    "Dataset": [
        "Orders",
        "Customers",
        "Refunds",
        "Stores",
        "App Sessions",
        "Marketing Spend"
    ],
    "Rows": [
        len(orders),
        len(customers),
        len(refunds),
        len(stores),
        len(sessions),
        len(marketing)
    ]
})

st.dataframe(dataset_info, use_container_width=True)


# Monthly Revenue Analysis

st.divider()
st.header("📈 Revenue Performance")

# Calculate net revenue for delivered orders
delivered = filtered_orders[
    filtered_orders["status"] == "delivered"
].copy()

delivered["net_revenue"] = (
    delivered["gmv"]
    - delivered["discount"]
    + delivered["delivery_fee"]
)

# Extract month from IST timestamp
delivered["month"] = (
    delivered["order_ts_ist"].dt.strftime("%Y-%m")
)

# Monthly revenue
monthly_revenue = (
    delivered.groupby("month")["net_revenue"]
    .sum()
    .reset_index()
)

# Interactive line chart
fig = px.line(
    monthly_revenue,
    x="month",
    y="net_revenue",
    markers=True,
    title="Monthly Net Revenue (April–November 2026)",
    labels={
        "month": "Month",
        "net_revenue": "Net Revenue (₹)"
    }
)

fig.update_layout(
    template="plotly_white",
    hovermode="x unified"
)

st.plotly_chart(fig, use_container_width=True)


st.divider()
st.header("📦 Orders & Delivery Performance")

col1, col2 = st.columns(2)

# 1. Orders by status
with col1:
    status_data = filtered_orders["status"].value_counts().reset_index()
    status_data.columns = ["Status", "Orders"]

    fig1 = px.pie(
        status_data,
        names="Status",
        values="Orders",
        hole=0.5,
        title="Orders by Status"
    )

    st.plotly_chart(fig1, use_container_width=True)


# 2. Delivery time distribution
with col2:
    delivery_data = filtered_orders[
        (orders["status"] == "delivered") &
        (orders["delivered_minutes"].notna())
    ]

    fig2 = px.histogram(
        delivery_data,
        x="delivered_minutes",
        nbins=30,
        title="Delivery Time Distribution",
        labels={"delivered_minutes": "Delivery Time (minutes)"}
    )

    st.plotly_chart(fig2, use_container_width=True)


# 3. Late delivery calculation
delivery_data = delivery_data.copy()

delivery_data["delivery_status"] = np.where(
    delivery_data["delivered_minutes"] >
    delivery_data["promised_minutes"] + 5,
    "Late",
    "On Time"
)

late_data = delivery_data["delivery_status"].value_counts().reset_index()
late_data.columns = ["Delivery Status", "Orders"]

fig3 = px.bar(
    late_data,
    x="Delivery Status",
    y="Orders",
    title="Late vs On-Time Deliveries",
    text_auto=True
)

st.plotly_chart(fig3, use_container_width=True)

st.divider()
st.header("👥 Customer Acquisition Analysis")

# Convert signup timestamps from UTC to IST
customers["signup_ts_utc"] = pd.to_datetime(
    customers["signup_ts_utc"], utc=True
)

customers["signup_ts_ist"] = customers["signup_ts_utc"].dt.tz_convert(
    "Asia/Kolkata"
)

filtered_customers = customers[
    (customers["signup_ts_ist"].dt.date >= start_date) &
    (customers["signup_ts_ist"].dt.date <= end_date)
].copy()
customers["signup_ts_ist"] = (
    customers["signup_ts_utc"].dt.tz_convert("Asia/Kolkata")
)

# Monthly customer signups
customers["signup_month"] = (
    customers["signup_ts_ist"].dt.strftime("%Y-%m")
)

monthly_signups = (
    customers.groupby("signup_month")
    .size()
    .reset_index(name="New Customers")
)

# Acquisition channel
channel_data = (
    customers["acquisition_channel"]
    .value_counts()
    .reset_index()
)

channel_data.columns = ["Channel", "Customers"]

col1, col2 = st.columns(2)

with col1:
    fig1 = px.line(
        monthly_signups,
        x="signup_month",
        y="New Customers",
        markers=True,
        title="Monthly Customer Signups"
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    fig2 = px.pie(
        channel_data,
        names="Channel",
        values="Customers",
        hole=0.5,
        title="Customers by Acquisition Channel"
    )
    st.plotly_chart(fig2, use_container_width=True)


# October 2026 Customer Signups (IST)
oct_customers = customers[
    (customers["signup_ts_ist"].dt.year == 2026) &
    (customers["signup_ts_ist"].dt.month == 10)
].copy()

oct_signups = (
    oct_customers.groupby("acquisition_channel")
    .size()
    .reset_index(name="signups")
)

st.subheader("October 2026 Customer Signups")
st.dataframe(oct_signups, width="stretch")

# October 2026 Marketing Spend
marketing["date_ist"] = pd.to_datetime(marketing["date_ist"], errors="coerce")

oct_marketing = marketing[
    (marketing["date_ist"].dt.year == 2026) &
    (marketing["date_ist"].dt.month == 10)
].copy()

oct_spend = (
    oct_marketing.groupby("channel")["spend_inr"]
    .sum()
    .reset_index()
)

st.subheader("October 2026 Marketing Spend")
st.dataframe(oct_spend, use_container_width=True)

# October 2026 CAC by Channel

oct_signups_cac = oct_signups.rename(
    columns={"acquisition_channel": "channel"}
)

cac_data = oct_spend.merge(
    oct_signups_cac,
    on="channel",
    how="left"
)

cac_data["signups"] = cac_data["signups"].fillna(0)

cac_data["CAC (₹)"] = np.where(
    cac_data["signups"] > 0,
    cac_data["spend_inr"] / cac_data["signups"],
    np.nan
)

st.subheader("October 2026 Customer Acquisition Cost")
st.dataframe(cac_data, use_container_width=True)

st.subheader("October 2026 Customer Acquisition Cost")
st.dataframe(cac_data, use_container_width=True)


st.subheader("📊 CAC Comparison by Channel")

fig_cac = px.bar(
    cac_data,
    x="channel",
    y="CAC (₹)",
    color="channel",
    text_auto=".2f",
    title="October 2026 Customer Acquisition Cost by Channel"
)

st.plotly_chart(fig_cac, use_container_width=True)
paid_channels = [
    "google_ads",
    "meta_ads",
    "referral",
    "influencer"
]

cac_data = cac_data[
    cac_data["channel"].isin(paid_channels)
].copy()


# CAC Insights
valid_cac = cac_data.dropna(subset=["CAC (₹)"])

if not valid_cac.empty:
    cheapest = valid_cac.loc[valid_cac["CAC (₹)"].idxmin()]
    expensive = valid_cac.loc[valid_cac["CAC (₹)"].idxmax()]

    col1, col2 = st.columns(2)

    col1.metric(
        "Cheapest Acquisition Channel",
        cheapest["channel"],
        f"₹{cheapest['CAC (₹)']:.2f}"
    )

    col2.metric(
        "Most Expensive Acquisition Channel",
        expensive["channel"],
        f"₹{expensive['CAC (₹)']:.2f}"
    )


    # App Conversion Comparison: v4.9 vs v5.0





# App Conversion Comparison: v4.9 vs v5.0


# A8: App Conversion Comparison (1 Sep - 30 Nov 2026)

app_data = sessions.copy()

# 1. Convert date and clean app version
app_data["date_ist"] = pd.to_datetime(
    app_data["date_ist"], errors="coerce"
)

app_data["app_version"] = pd.to_numeric(
    app_data["app_version"], errors="coerce"
)

# 2. Apply challenge date range and app versions
app_data = app_data[
    (app_data["date_ist"] >= "2026-09-01") &
    (app_data["date_ist"] < "2026-12-01") &
    (app_data["app_version"].isin([4.9, 5.0]))
].copy()

# 3. Overall conversion rate
overall_app = (
    app_data.groupby("app_version")
    .agg(
        total_sessions=("sessions", "sum"),
        total_orders=("orders_placed", "sum")
    )
    .reset_index()
)

overall_app["conversion_rate"] = (
    overall_app["total_orders"] /
    overall_app["total_sessions"] * 100
)

st.subheader("📱 Overall App Conversion Rate")
st.dataframe(overall_app, use_container_width=True)

# 4. City-wise conversion rate
city_conversion = (
    app_data.groupby(["city", "app_version"])
    .agg(
        sessions=("sessions", "sum"),
        orders=("orders_placed", "sum")
    )
    .reset_index()
)

city_conversion["conversion_rate"] = (
    city_conversion["orders"] /
    city_conversion["sessions"] * 100
)

st.subheader("🏙️ City-wise App Conversion Rate")
st.dataframe(city_conversion, use_container_width=True)

# 5. City-wise comparison chart
fig_app = px.bar(
    city_conversion,
    x="city",
    y="conversion_rate",
    color="app_version",
    barmode="group",
    title="App Conversion Rate: 4.9 vs 5.0 by City",
    labels={
        "city": "City",
        "conversion_rate": "Conversion Rate (%)",
        "app_version": "App Version"
    }
)

st.plotly_chart(fig_app, use_container_width=True)

# 6. Within-city weighted conversion comparison
wide_conversion = city_conversion.pivot(
    index="city",
    columns="app_version",
    values="conversion_rate"
)

wide_sessions = city_conversion.pivot(
    index="city",
    columns="app_version",
    values="sessions"
)

# Keep only cities having both app versions
comparison = pd.DataFrame({
    "v4.9_rate": wide_conversion[4.9],
    "v5.0_rate": wide_conversion[5.0],
    "v5.0_sessions": wide_sessions[5.0]
}).dropna()

comparison = comparison[
    comparison["v5.0_sessions"] > 0
].copy()

# Calculate conversion difference
comparison["difference"] = (
    comparison["v5.0_rate"] -
    comparison["v4.9_rate"]
)

# Calculate v5.0 session weights
comparison["weight"] = (
    comparison["v5.0_sessions"] /
    comparison["v5.0_sessions"].sum()
)

# Calculate weighted difference
weighted_difference = (
    comparison["difference"] *
    comparison["weight"]
).sum()

st.subheader("⚖️ A8: Within-city Weighted Comparison")
st.dataframe(comparison, use_container_width=True)

st.metric(
    "Weighted Conversion Difference",
    f"{weighted_difference:+.3f} percentage points"
)

# 7. Final verdict
if weighted_difference > 0:
    st.success(
        "Verdict: App version 5.0 performs BETTER "
        "within cities than version 4.9."
    )
elif weighted_difference < 0:
    st.error(
        "Verdict: App version 5.0 performs WORSE "
        "within cities than version 4.9."
    )
else:
    st.info("Verdict: Both versions perform EQUALLY.")

st.divider()
st.header("💸 Refund Analysis")


st.divider()
st.header("💸 Refund Analysis")

# Total refund amount
total_refund = filtered_refunds["amount_inr"].sum()

# Refunds by reason
refund_reason = (filtered_refunds.groupby("reason")
["amount_inr"].sum().reset_index().sort_values("amount_inr", ascending=False))

col1, col2 = st.columns(2)

with col1:
    st.metric("Total Refund Amount", f"₹{total_refund:,.2f}")

    fig1 = px.bar(
        refund_reason,
        x="reason",
        y="amount_inr",
        title="Refund Amount by Reason",
        text_auto=".2s"
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    refund_count = filtered_refunds["reason"].value_counts().reset_index()
  
    refund_count.columns = ["Reason", "Count"]

    fig2 = px.pie(
        refund_count,
        names="Reason",
        values="Count",
        hole=0.5,
        title="Refund Count by Reason"
    )
    st.plotly_chart(fig2, use_container_width=True)
    st.divider()
st.header("📱 App Performance Analysis")

# Calculate conversion rate
app_conversion = (
    sessions.groupby("app_version")
    .agg(
        total_sessions=("sessions", "sum"),
        total_orders=("orders_placed", "sum")
    )
    .reset_index()
)

app_conversion["conversion_rate"] = (
    app_conversion["total_orders"] /
    app_conversion["total_sessions"] * 100
)

col1, col2 = st.columns(2)

with col1:
    fig1 = px.bar(
        app_conversion,
        x="app_version",
        y="conversion_rate",
        text_auto=".2f",
        title="Conversion Rate by App Version",
        labels={
            "app_version": "App Version",
            "conversion_rate": "Conversion Rate (%)"
        }
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    fig2 = px.bar(
        app_conversion,
        x="app_version",
        y="total_sessions",
        text_auto=True,
        title="Total Sessions by App Version"
    )
    st.plotly_chart(fig2, use_container_width=True)

st.dataframe(app_conversion, use_container_width=True)

st.divider()
st.header("💰 Marketing Spend & Customer Acquisition")

# Total marketing spend by channel
channel_spend = (
    marketing.groupby("channel")["spend_inr"]
    .sum()
    .reset_index()
)

col1, col2 = st.columns(2)

with col1:
    fig1 = px.bar(
        channel_spend,
        x="channel",
        y="spend_inr",
        text_auto=".2s",
        title="Marketing Spend by Channel",
        labels={
            "channel": "Marketing Channel",
            "spend_inr": "Spend (₹)"
        }
    )
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    fig2 = px.pie(
        channel_spend,
        names="channel",
        values="spend_inr",
        hole=0.5,
        title="Marketing Spend Distribution"
    )
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("Marketing Spend Details")
st.dataframe(channel_spend, use_container_width=True)




# A10: The Next Marketing Rupee

st.divider()
st.header("🎯 A10: Customer Acquisition Cost")

# October marketing spend
marketing_oct = marketing[
    (marketing["date_ist"].dt.year == 2026) &
    (marketing["date_ist"].dt.month == 10)
]

oct_spend = (
    marketing_oct.groupby("channel")["spend_inr"].sum()
)

# October customer signups (exclude QA accounts)
customers_oct = customers[
    (~customers["customer_id"].astype(str).str.startswith("QA")) &
    (customers["signup_ts_ist"].dt.year == 2026) &
    (customers["signup_ts_ist"].dt.month == 10)
]

oct_signups = (
    customers_oct.groupby("acquisition_channel")["customer_id"]
    .nunique()
)

# Calculate CAC for each channel
channels = [
    "google_ads",
    "meta_ads",
    "referral",
    "influencer"
]

cac_data = pd.DataFrame({"channel": channels})

cac_data["October Spend"] = (
    cac_data["channel"].map(oct_spend)
)

cac_data["October Signups"] = (
    cac_data["channel"].map(oct_signups)
)

cac_data[["October Spend", "October Signups"]] = (
    cac_data[["October Spend", "October Signups"]].fillna(0)
)

cac_data["CAC (₹)"] = (
    cac_data["October Spend"] /
    cac_data["October Signups"].replace(0, np.nan)
)

# Cheapest and most expensive channels
st.dataframe(cac_data, use_container_width=True)

valid_cac = cac_data.dropna(subset=["CAC (₹)"])

cheapest = valid_cac.loc[valid_cac["CAC (₹)"].idxmin()]
expensive = valid_cac.loc[valid_cac["CAC (₹)"].idxmax()]

col1, col2 = st.columns(2)

col1.metric(
    "Cheapest Channel",
    cheapest["channel"],
    f"₹{cheapest['CAC (₹)']:.2f}"
)

col2.metric(
    "Most Expensive Channel",
    expensive["channel"],
    f"₹{expensive['CAC (₹)']:.2f}"
)
st.subheader("October Customer Signups")

st.write(
    customers_oct.groupby("acquisition_channel")["customer_id"]
    .nunique()
)



st.divider()
st.header("🏪 Store Performance Analysis")

# Orders by store
store_orders = (
    filtered_orders.groupby("store_id")
    .agg(
        total_orders=("order_id", "count"),
        delivered_orders=("status", lambda x: (x == "delivered").sum())
    )
    .reset_index()
)

store_orders["delivery_rate"] = (
    store_orders["delivered_orders"] /
    store_orders["total_orders"] * 100
)

fig = px.bar(
    store_orders.sort_values("total_orders", ascending=False),
    x="store_id",
    y="total_orders",
    color="delivery_rate",
    text_auto=True,
    title="Total Orders by Store",
    labels={
        "store_id": "Store ID",
        "total_orders": "Total Orders",
        "delivery_rate": "Delivery Rate (%)"
    }
)

st.plotly_chart(fig, width="stretch")

st.subheader("Store-wise Performance")
st.dataframe(
    store_orders.sort_values("total_orders", ascending=False),
    width="stretch"
)



st.divider()
st.header("💡 Key Business Insights")

# Delivery performance
late_percentage = (
    (delivery_data["delivery_status"] == "Late").mean() * 100
)

# Best performing store
best_store = store_orders.sort_values(
    "delivery_rate", ascending=False
).iloc[0]

# Highest marketing spend channel
top_channel = channel_spend.sort_values(
    "spend_inr", ascending=False
).iloc[0]

col1, col2, col3 = st.columns(3)

col1.metric("Late Delivery Rate", f"{late_percentage:.2f}%")
col2.metric("Best Delivery Rate Store", best_store["store_id"])
col3.metric("Highest Spend Channel", top_channel["channel"])

st.info(
    f"""
    - Total orders analysed: {total_orders:,}
    - Delivered orders: {delivered_orders:,}
    - Total customers: {total_customers:,}
    - Total refund amount: ₹{total_refund:,.2f}
    - Highest marketing spend: {top_channel['channel']}
    """
)
st.sidebar.metric("Filtered Orders", f"{len(filtered_orders):,}")

st.subheader("City-wise Order Summary")

st.write(
    filtered_orders["status"].value_counts()
)


# ==========================================
# PART A: CHALLENGE ANSWER SHEET (A1-A7)
# ==========================================

st.divider()
st.header("🏆 Part A: Challenge Answer Sheet")

st.subheader("A1 - A3: Orders, Revenue & Contribution Margin")

col1, col2, col3 = st.columns(3)

col1.metric("A1: Delivered Orders", "473,660")
col2.metric("A2: October Net Revenue", "₹2,59,280,318")
col3.metric("A3: September Margin / Order", "₹475.05")

st.metric("A3: November Margin / Order", "₹-120.56")

st.divider()

st.subheader("A4 - A5: Customer Retention")

col1, col2 = st.columns(2)

col1.metric("A4: July Cohort Customers", "7,297")
col2.metric("A4: 30-Day Repeat Rate", "71.50%")

col1, col2 = st.columns(2)

col1.metric("A5: Late First Order Repeat Rate", "58.52%")
col2.metric("A5: On-Time First Order Repeat Rate", "71.75%")

st.divider()

st.subheader("A6: The Broken Store")

col1, col2 = st.columns(2)

col1.metric("Highest Late-Delivery Store", "B03")
col2.metric("First Week Above 25%", "2026-09-07")

st.divider()

st.subheader("A7: Refund Abuse Investigation")

col1, col2 = st.columns(2)

col1.metric("Customer Accounts", "123")
col2.metric("Total Refunds", "₹20,30,496")

st.write("**Rider IDs involved:** RD1598, RD8567, RD9255, RD6214")
st.divider()
st.header("📥 Download Filtered Data")

csv = filtered_orders.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Orders CSV",
    data=csv,
    file_name="kirana10_filtered_orders.csv",
    mime="text/csv"
)
refund_csv = filtered_refunds.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Refunds CSV",
    data=refund_csv,
    file_name="kirana10_filtered_refunds.csv",
    mime="text/csv"
)
st.divider()

st.markdown(
    """
    <div style="text-align:center; padding:20px;">
        <h4>🛒 Kirana10 Analytics Dashboard</h4>
        <p>Hack4Hack Analytics Challenge 2026 | Round 1</p>
        <p>Built using Python, Pandas, NumPy, Streamlit & Plotly</p>
        <small>Data-driven insights for smarter business decisions.</small>
    </div>
    """,
    unsafe_allow_html=True
)



st.divider()
st.header("📌 Executive Summary")

st.markdown("""
### Key Business Findings

- **Revenue:** Track net revenue and monthly performance.
- **Delivery:** Monitor late delivery rates and store performance.
- **Customers:** Understand acquisition channels and customer signups.
- **Refunds:** Identify major refund reasons.
- **Marketing:** Compare acquisition costs across paid channels.
- **App Performance:** Compare v4.9 and v5.0 conversion rates city-wise.

### Business Recommendations

1. Improve delivery operations at stores with high late-delivery rates.
2. Invest more in channels with lower customer acquisition costs.
3. Investigate reasons behind customer refunds.
4. Improve app conversion in cities where v5.0 performs poorly.
5. Monitor customer acquisition and retention regularly.
""")