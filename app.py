import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime
import time

st.set_page_config(page_title="Disputely Growth Dashboard", layout="wide", page_icon="📊")
st.title("Disputely Initiatives Dashboard")
st.caption("Live X metrics for @getdisputely + Affiliate / Outreach tracking")

# ---------- Secrets ----------
try:
    BEARER = st.secrets["X_BEARER_TOKEN"]
except Exception:
    st.error("Add X_BEARER_TOKEN to Streamlit Secrets (Settings → Secrets)")
    st.stop()

HEADERS = {"Authorization": f"Bearer {BEARER}"}

# ---------- Fetch live tweets ----------
@st.cache_data(ttl=1800)  # refresh every 30 minutes
def fetch_disputely_tweets(max_results=50):
    # Get user ID
    user_url = "https://api.x.com/2/users/by/username/getdisputely"
    user_resp = requests.get(user_url, headers=HEADERS)
    if user_resp.status_code != 200:
        return None, f"User lookup failed: {user_resp.text}"
    user_id = user_resp.json()["data"]["id"]

    # Get recent tweets with metrics
    tweets_url = f"https://api.x.com/2/users/{user_id}/tweets"
    params = {
        "max_results": max_results,
        "tweet.fields": "created_at,public_metrics,text",
        "exclude": "retweets,replies"
    }
    resp = requests.get(tweets_url, headers=HEADERS, params=params)
    if resp.status_code != 200:
        return None, f"Tweets fetch failed: {resp.text}"
    
    data = resp.json().get("data", [])
    rows = []
    for t in data:
        m = t.get("public_metrics", {})
        rows.append({
            "id": t["id"],
            "date": t["created_at"][:10],
            "content": t["text"][:140] + "..." if len(t["text"]) > 140 else t["text"],
            "full_text": t["text"],
            "views": m.get("impression_count", 0),
            "likes": m.get("like_count", 0),
            "reposts": m.get("retweet_count", 0),
            "replies": m.get("reply_count", 0),
            "bookmarks": m.get("bookmark_count", 0),
            "quotes": m.get("quote_count", 0),
        })
    return pd.DataFrame(rows), None

# ---------- Outreach storage (session for now; upgrade to Google Sheet later) ----------
if "outreach" not in st.session_state:
    st.session_state.outreach = pd.DataFrame(columns=[
        "handle", "platform", "status", "type", "notes", "date_added", "views_contributed"
    ])

STATUSES = ["Not contacted", "Outreached", "Replied", "Negotiating", "Agreed", "Pending", "Posted", "Not interested", "On hold"]

# ---------- Sidebar ----------
st.sidebar.header("Log New Outreach")
with st.sidebar.form("outreach_form"):
    handle = st.text_input("X Handle (without @)", placeholder="exampleuser")
    notes = st.text_area("Notes (optional)")
    submitted = st.form_submit_button("Add as Outreached")
    if submitted and handle:
        new_row = pd.DataFrame([{
            "handle": handle.strip().lstrip("@"),
            "platform": "X",
            "status": "Outreached",
            "type": "Paid Affiliate",
            "notes": notes,
            "date_added": datetime.now().strftime("%Y-%m-%d"),
            "views_contributed": 0
        }])
        st.session_state.outreach = pd.concat([st.session_state.outreach, new_row], ignore_index=True)
        st.success(f"Added @{handle} as Outreached")

# ---------- Main tabs ----------
tab1, tab2, tab3 = st.tabs(["X Account (Live)", "Top Tweets", "Outreach & Affiliates"])

with tab1:
    st.subheader("Live @getdisputely Metrics")
    df, error = fetch_disputely_tweets()
    if error:
        st.error(error)
    elif df is not None and not df.empty:
        total_views = df["views"].sum()
        total_likes = df["likes"].sum()
        total_reposts = df["reposts"].sum()
        total_bookmarks = df["bookmarks"].sum()
        
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Views (recent)", f"{total_views:,}")
        c2.metric("Total Likes", f"{total_likes:,}")
        c3.metric("Total Reposts", f"{total_reposts:,}")
        c4.metric("Total Bookmarks", f"{total_bookmarks:,}")

        df["date"] = pd.to_datetime(df["date"])
        weekly = df.groupby(df["date"].dt.to_period("W"))["views"].sum().reset_index()
        weekly["date"] = weekly["date"].astype(str)
        st.plotly_chart(px.line(weekly, x="date", y="views", title="Weekly Views", markers=True), use_container_width=True)
    else:
        st.info("No tweets returned yet.")

with tab2:
    st.subheader("Top Performing Tweets")
    df, error = fetch_disputely_tweets()
    if df is not None and not df.empty:
        st.dataframe(
            df.sort_values("views", ascending=False)[["date", "content", "views", "likes", "reposts", "bookmarks"]],
            use_container_width=True,
            hide_index=True
        )
        st.plotly_chart(px.bar(df.head(10), x="content", y="views", color="likes", title="Top 10 by Views"), use_container_width=True)

with tab3:
    st.subheader("Outreach & Affiliates")
    st.info("Anyone you message on X → add them in the sidebar form (status starts as Outreached). Update status below.")
    edited = st.data_editor(
        st.session_state.outreach,
        column_config={
            "status": st.column_config.SelectboxColumn("Status", options=STATUSES),
            "type": st.column_config.SelectboxColumn("Type", options=["Organic", "Paid Affiliate", "Personal Engagement"])
        },
        num_rows="dynamic",
        use_container_width=True,
        key="outreach_editor"
    )
    st.session_state.outreach = edited

st.sidebar.markdown("---")
st.sidebar.caption("Data refreshes every 30 min. After setup, regenerate your Bearer Token in the X portal.")
        st.write("No YouTube creators in current filter. Add rows above or adjust filters.")

st.sidebar.markdown("---")
st.sidebar.success("Public dashboard — share this link with the team")
