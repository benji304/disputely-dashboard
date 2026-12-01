import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Disputely Growth Dashboard", layout="wide", page_icon="📊")
st.title("Disputely Initiatives Dashboard")
st.caption("X Account Management · X Affiliates · YouTube Creators")

# ---------- Sample data (replace later with Google Sheets / API) ----------
dates = pd.date_range(start="2026-10-01", end="2026-11-30", freq="W")
df_views = pd.DataFrame({
    "week": dates,
    "views": [1200, 2500, 1800, 4200, 3100, 5800, 4500, 7200, 6100]
})
df_views["wow"] = df_views["views"].pct_change() * 100

top_tweets = pd.DataFrame({
    "date": ["2026-11-25", "2026-11-27", "2026-11-13", "2026-10-01"],
    "content": [
        "bro just gave every ecom brand the blueprint...",
        "black friday volume is great until the january chargeback wave hits",
        "High Refund Rates Are Quietly Hurting Your Store...",
        "Q4 free chargeback fighting"
    ],
    "views": [9510, 709, 133000, 85000],
    "likes": [121, 9, 66, 311],
    "type": ["Personal", "Personal", "Personal", "Personal"]
})

affiliates = pd.DataFrame({
    "name": ["Creator A", "Creator B", "Creator C", "YouTuber X", "Affiliate Y"],
    "platform": ["X", "X", "X", "YouTube", "X"],
    "status": ["Outreached", "Replied", "Agreed", "Negotiating", "Posted"],
    "type": ["Paid Affiliate", "Paid Affiliate", "Organic", "Paid Affiliate", "Personal Engagement"],
    "views_contributed": [5000, 1200, 800, 15000, 300],
    "last_updated": ["2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "2026-11-24"]
})

STATUSES = ["Not contacted", "Outreached", "Replied", "Negotiating", "Agreed", "Pending", "Posted", "Not interested", "On hold"]

# ---------- Filters ----------
st.sidebar.header("Filters")
type_filter = st.sidebar.multiselect(
    "Type",
    ["Organic", "Paid Affiliate", "Personal Engagement"],
    default=["Organic", "Paid Affiliate", "Personal Engagement"]
)
platform_filter = st.sidebar.multiselect("Platform", ["X", "YouTube"], default=["X", "YouTube"])

filtered = affiliates[
    affiliates["type"].isin(type_filter) & affiliates["platform"].isin(platform_filter)
]

# ---------- Tabs ----------
tab1, tab2, tab3, tab4 = st.tabs(["Overview & Trends", "X Account", "X Affiliates", "YouTube Creators"])

with tab1:
    st.subheader("Views Trends")
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(px.line(df_views, x="week", y="views", title="Weekly Views", markers=True), use_container_width=True)
    with c2:
        st.plotly_chart(px.bar(df_views.dropna(), x="week", y="wow", title="WoW % Change", color="wow", color_continuous_scale="RdYlGn"), use_container_width=True)

    st.subheader("Status Breakdown")
    if not filtered.empty:
        st.plotly_chart(px.pie(filtered, names="status", title="Affiliate Statuses"), use_container_width=True)

with tab2:
    st.subheader("Top Performing Tweets")
    st.dataframe(top_tweets.sort_values("views", ascending=False), use_container_width=True, hide_index=True)
    st.plotly_chart(px.bar(top_tweets, x="content", y="views", color="likes", title="Views by Tweet"), use_container_width=True)

with tab3:
    st.subheader("X Affiliates – Outreach & Status")
    st.info("Anyone you message initially → add as **Outreached**. Update status when they reply.")
    st.data_editor(
        filtered[filtered["platform"] == "X"] if not filtered.empty else affiliates[affiliates["platform"]=="X"],
        column_config={
            "status": st.column_config.SelectboxColumn("Status", options=STATUSES),
            "type": st.column_config.SelectboxColumn("Type", options=["Organic", "Paid Affiliate", "Personal Engagement"])
        },
        num_rows="dynamic",
        use_container_width=True,
        key="x_aff"
    )

with tab4:
    st.subheader("YouTube Creators")
    yt = filtered[filtered["platform"] == "YouTube"]
    if not yt.empty:
        st.data_editor(yt, column_config={"status": st.column_config.SelectboxColumn("Status", options=STATUSES)}, use_container_width=True)
    else:
        st.write("No YouTube creators in current filter. Add rows above or adjust filters.")

st.sidebar.markdown("---")
st.sidebar.success("Public dashboard — share this link with the team")
