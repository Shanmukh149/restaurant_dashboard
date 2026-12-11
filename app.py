from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Food Delivery Dashboard", layout="wide")
DATA = Path(__file__).parent


@st.cache_data
def load_data():
    orders = pd.read_csv(DATA / "orders.csv", parse_dates=["order_date"])
    restaurants = pd.read_csv(DATA / "restaurants.csv")
    df = orders.merge(restaurants, on="restaurant_id", how="left")
    # Same formula as the Power BI "Revenue" measure
    df["revenue"] = df["order_value"] - df["discount"] + df["delivery_fee"]
    df["month"] = df["order_date"].dt.strftime("%Y-%m")
    return df


df = load_data()

# ---------- Sidebar ----------
st.sidebar.title("Food Delivery")
page = st.sidebar.radio(
    "Page",
    ["Delivery Overview", "Restaurant & Cuisine", "Delivery & Location"],
)

st.sidebar.header("Filters (empty = all)")
f = df
for label, col in [
    ("Cuisine", "cuisine"),
    ("Restaurant", "restaurant_id"),
    ("Status", "status"),
    ("Zone", "zone"),
]:
    picked = st.sidebar.multiselect(label, sorted(df[col].unique()))
    if picked:
        f = f[f[col].isin(picked)]

st.title(page)
if f.empty:
    st.warning("No orders match these filters.")
    st.stop()


# ---------- Helpers ----------
def num(value, fmt):
    return "–" if pd.isna(value) else fmt.format(value)


def kpis(items):
    for column, (label, value) in zip(st.columns(len(items)), items):
        column.metric(label, value)


def show(fig, where=st):
    where.plotly_chart(fig, width="stretch")


total = f["order_id"].nunique()
revenue = f["revenue"].sum()
rating = num(f["delivery_rating"].mean(), "{:.2f}")
delivery = num(f["delivery_time_min"].mean(), "{:.1f} min")

# ---------- Page 1 ----------
if page == "Delivery Overview":
    kpis([
        ("Total Orders", f"{total:,}"),
        ("Avg Delivery Time", delivery),
        ("Revenue", f"₹{revenue:,.0f}"),
        ("Avg Rating", rating),
    ])

    monthly = f.groupby("month", as_index=False).agg(
        Orders=("order_id", "nunique"), Revenue=("revenue", "sum")
    )
    fig = px.bar(monthly, x="month", y="Orders", title="Monthly Orders and Revenue")
    fig.add_scatter(x=monthly["month"], y=monthly["Revenue"], name="Revenue", yaxis="y2")
    fig.update_layout(
        xaxis_type="category",
        yaxis2=dict(title="Revenue (₹)", overlaying="y", side="right", rangemode="tozero"),
        legend=dict(orientation="h"),
    )
    show(fig)

    left, right = st.columns(2)
    cuisine = f.groupby("cuisine", as_index=False)["order_id"].nunique()
    show(px.bar(cuisine.sort_values("order_id"), x="order_id", y="cuisine",
                title="Orders by Cuisine", labels={"order_id": "Orders"}), left)
    show(px.pie(f, names="status", hole=0.5, title="Order Status"), right)

# ---------- Page 2 ----------
elif page == "Restaurant & Cuisine":
    kpis([
        ("Total Orders", f"{total:,}"),
        ("Avg Order Value", f"₹{revenue / total:,.2f}"),
        ("Revenue", f"₹{revenue:,.0f}"),
        ("Avg Rating", rating),
    ])

    rest = f.groupby("restaurant_id", as_index=False).agg(
        Orders=("order_id", "nunique"), Revenue=("revenue", "sum")
    )
    left, right = st.columns(2)
    show(px.bar(rest.nlargest(10, "Orders").sort_values("Orders"),
                x="Orders", y="restaurant_id", title="Top 10 Restaurants by Orders"), left)
    show(px.pie(f, names="cuisine", hole=0.5, title="Orders by Cuisine"), right)
    show(px.bar(rest.nlargest(10, "Revenue"), x="restaurant_id", y="Revenue",
                title="Top 10 Restaurants by Revenue"))

# ---------- Page 3 ----------
else:
    cancel_rate = (f["status"] == "Cancelled").mean()
    kpis([
        ("Avg Delivery Time", delivery),
        ("Cancellation Rate", f"{cancel_rate:.2%}"),
        ("Avg Distance", f"{f['distance_km'].mean():.2f} km"),
        ("Avg Rating", rating),
    ])

    rest = f.groupby(["restaurant_id", "zone", "lat", "lon"], as_index=False).agg(
        orders=("order_id", "nunique"),
        delivery_time=("delivery_time_min", "mean"),
        rating=("delivery_rating", "mean"),
    )
    fig = px.scatter_map(
        rest, lat="lat", lon="lon", size="orders", color="zone",
        hover_name="restaurant_id", zoom=10, height=550,
        map_style="open-street-map", title="Restaurant Locations (size = orders)",
    )
    show(fig)

    left, right = st.columns(2)
    zone = f.groupby("zone", as_index=False)["delivery_time_min"].mean().dropna()
    show(px.bar(zone.sort_values("delivery_time_min"), x="delivery_time_min", y="zone",
                title="Avg Delivery Time by Zone",
                labels={"delivery_time_min": "Minutes"}), left)
    show(px.scatter(rest.dropna(), x="delivery_time", y="rating", color="zone",
                    hover_name="restaurant_id", title="Delivery Time vs Rating",
                    labels={"delivery_time": "Avg minutes", "rating": "Avg rating"}), right)
