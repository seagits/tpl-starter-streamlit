"""Sales dashboard starter: Streamlit, with optional Postgres (DATABASE_URL)."""

import hmac
import logging
import os

import altair as alt
import pandas as pd
import psycopg
import streamlit as st

from data import SOURCE, load_orders

APP_TITLE = os.getenv("APP_TITLE", "Sales dashboard")
APP_PASSWORD = os.getenv("APP_PASSWORD", "")
RANGES = {"Last 4 weeks": 28, "Last 13 weeks": 91, "Last 52 weeks": 364}

# Colors ordered so that neighbors stay distinct for color-blind readers, one set for each theme.
# Enough for eight regions; group the smallest ones into "Other" if you have more.
THEMES = {
    "light": {
        "series": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
        "text": "#4d5561",
        "grid": "#e4e7eb",
    },
    "dark": {
        "series": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
        "text": "#b4bcc8",
        "grid": "#303743",
    },
}

st.set_page_config(page_title=APP_TITLE, page_icon=":material/bar_chart:", layout="wide")


def require_password() -> None:
    """Ask for APP_PASSWORD when it is set. Without it, anyone with the link can see the page."""
    if not APP_PASSWORD or st.session_state.get("signed_in"):
        return
    st.title(APP_TITLE)
    with st.form("sign_in", width=380):
        entered = st.text_input("Password", type="password")
        if st.form_submit_button("Open dashboard", type="primary"):
            if hmac.compare_digest(entered.encode(), APP_PASSWORD.encode()):
                st.session_state.signed_in = True
                st.rerun()
            st.error("That password is not right.")
    st.stop()


@st.cache_data(ttl=60, show_spinner="Loading orders")
def get_orders() -> pd.DataFrame:
    return load_orders()


def change(now: float, before: float) -> str | None:
    return f"{(now - before) / before:+.1%}" if before else None


def style(chart, colors: dict):
    return (
        chart.configure_view(stroke=None)
        .configure_axis(
            labelColor=colors["text"], titleColor=colors["text"], gridColor=colors["grid"],
            domainColor=colors["grid"], ticks=False, labelPadding=8, labelFontSize=12,
        )
        .configure_legend(labelColor=colors["text"], labelFontSize=12, orient="top", title=None, symbolType="stroke")
    )


def revenue_over_time(orders: pd.DataFrame, end: pd.Timestamp, days: int, regions: list[str], colors: dict):
    """One line per region: daily for short ranges, otherwise whole weeks ending on the last day."""
    step = 1 if days <= 28 else 7
    buckets = pd.date_range(end=end, periods=days // step, freq=f"{step}D")
    bucket = end - pd.to_timedelta((end - orders["order_date"]).dt.days // step * step, unit="D")
    totals = (
        orders.assign(period=bucket).groupby(["period", "region"])["revenue"].sum()
        .reindex(pd.MultiIndex.from_product([buckets, orders["region"].unique()], names=["period", "region"]), fill_value=0)
        .reset_index()
    )
    # Label real data points, counting back from the newest one.
    every = -(-len(buckets) // 7)
    ticks = [alt.DateTime(year=d.year, month=d.month, date=d.day) for d in buckets[::-1][::every]]
    hover = alt.selection_point(on="pointerover", nearest=True, fields=["period"], empty=False)
    base = alt.Chart(totals).encode(x=alt.X("period:T", title=None, axis=alt.Axis(grid=False, format="%b %d", values=ticks, labelOverlap=True)))
    # The color scale lists every region, so filtering never changes a region's color.
    lines = base.mark_line(strokeWidth=2, strokeCap="round", strokeJoin="round").encode(
        y=alt.Y("revenue:Q", title=None, axis=alt.Axis(format="$~s", tickCount=5)),
        color=alt.Color("region:N", scale=alt.Scale(domain=regions, range=colors["series"][: len(regions)])),
    )
    points = lines.mark_point(size=70, filled=True).encode(
        opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[
            alt.Tooltip("region:N", title="Region"),
            alt.Tooltip("period:T", title="Day" if step == 1 else "Week ending", format="%b %d, %Y"),
            alt.Tooltip("revenue:Q", title="Revenue", format="$,.0f"),
        ],
    ).add_params(hover)
    rule = base.mark_rule(color=colors["text"], strokeWidth=1).encode(
        opacity=alt.condition(hover, alt.value(0.5), alt.value(0))
    )
    return style((rule + lines + points).properties(height=300), colors), step


def revenue_by_product(orders: pd.DataFrame, colors: dict):
    totals = orders.groupby("product", as_index=False)["revenue"].sum()
    top = float(totals["revenue"].max())
    base = alt.Chart(totals).encode(
        x=alt.X("revenue:Q", title=None, axis=None, scale=alt.Scale(domain=[0, top * 1.2])),
        y=alt.Y("product:N", title=None, sort="-x", axis=alt.Axis(domain=False)),
        tooltip=[alt.Tooltip("product:N", title="Product"), alt.Tooltip("revenue:Q", title="Revenue", format="$,.0f")],
    )
    bars = base.mark_bar(size=22, cornerRadiusEnd=4, color=colors["series"][0])
    labels = base.mark_text(align="left", dx=6, fontSize=12, color=colors["text"]).encode(
        text=alt.Text("revenue:Q", format="$.3~s")
    )
    return style((bars + labels).properties(height=300), colors)


require_password()

try:
    all_orders = get_orders()
except psycopg.Error as err:
    logging.getLogger(__name__).error("could not load orders: %s", type(err).__name__)
    st.title(APP_TITLE)
    st.error("The database is not reachable. Check DATABASE_URL, then reload the page.")
    st.stop()

if all_orders.empty:
    st.title(APP_TITLE)
    st.info("There are no orders yet. Add rows to the demo_orders table.")
    st.stop()

colors = THEMES["dark" if st.context.theme.type == "dark" else "light"]
all_regions = sorted(all_orders["region"].unique())
all_products = sorted(all_orders["product"].unique())

with st.sidebar:
    st.header("Filters")
    days = RANGES[st.selectbox("Period", list(RANGES), index=1)]
    regions = st.multiselect("Region", all_regions, placeholder="All regions") or all_regions
    products = st.multiselect("Product", all_products, placeholder="All products") or all_products

st.title(APP_TITLE)

matching = all_orders[all_orders["region"].isin(regions) & all_orders["product"].isin(products)]
end = all_orders["order_date"].max()
start = end - pd.Timedelta(days=days)
orders = matching[matching["order_date"] > start]
previous = matching[(matching["order_date"] <= start) & (matching["order_date"] > start - pd.Timedelta(days=days))]
st.caption(f"{start + pd.Timedelta(days=1):%b %d, %Y} to {end:%b %d, %Y}, compared with the {days // 7} weeks before. Source: {SOURCE}.")

if orders.empty:
    st.info("No orders match these filters. Try a longer period or fewer filters.")
    st.stop()

revenue, before = orders["revenue"].sum(), previous["revenue"].sum()
average, average_before = orders["revenue"].mean(), previous["revenue"].mean() if len(previous) else 0
for column, (label, value, delta) in zip(
    st.columns(3),
    [
        ("Revenue", f"${revenue:,.0f}", change(revenue, before)),
        ("Orders", f"{len(orders):,}", change(len(orders), len(previous))),
        ("Average order", f"${average:,.0f}", change(average, average_before)),
    ],
):
    column.metric(label, value, delta, border=True)

left, right = st.columns([3, 2])
with left.container(border=True):
    chart, step = revenue_over_time(orders, end, days, all_regions, colors)
    st.subheader(f"Revenue by region, {'daily' if step == 1 else 'weekly'}")
    st.altair_chart(chart, theme=None, width="stretch")
with right.container(border=True):
    st.subheader("Revenue by product")
    st.altair_chart(revenue_by_product(orders, colors), theme=None, width="stretch")

st.subheader("Orders")
search_box, download = st.columns([4, 1], vertical_alignment="bottom")
search = search_box.text_input("Search orders", placeholder="Customer, product, region or order number").strip()
table = orders
if search:
    text = table[["order_id", "customer", "product", "region"]].astype(str)
    table = table[text.apply(lambda c: c.str.contains(search, case=False, regex=False)).any(axis=1)]
download.download_button(
    "Download CSV", table.to_csv(index=False, date_format="%Y-%m-%d"), "orders.csv", "text/csv",
    icon=":material/download:", width="stretch",
)
st.dataframe(
    table, hide_index=True, width="stretch", height=360,
    column_config={
        "order_id": st.column_config.NumberColumn("Order", format="%d"),
        "order_date": st.column_config.DateColumn("Date", format="MMM DD, YYYY"),
        "customer": "Customer",
        "region": "Region",
        "product": "Product",
        "revenue": st.column_config.NumberColumn("Revenue", format="dollar"),
    },
)
st.caption(f"{len(table):,} of {len(orders):,} orders")
