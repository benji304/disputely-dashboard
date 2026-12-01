import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timedelta

st.set_page_config(page_title="Disputely Dashboard", layout="wide", page_icon="📊")

st.title("Disputely Dashboard")

try:
    BEARER = st.secrets["X_BEARER_TOKEN"]
except Exception:
    st.error("Add X_BEARER_TOKEN in Streamlit Secrets")
    st.stop()

HEADERS = {"Authorization": f"Bearer {BEARER}"}

@st.cache_data(ttl=1800)
def fetch_tweets(max_results=100):
    user_resp = requests.get("https://api.x.com/2/users/by/username/getdisputely", headers=HEADERS)
    if user_resp.status_code != 200:
        return None, user_resp.text
    user_id = user_resp.json()["data"]["id"]
    resp = requests.get(
        f"https://api.x.com/2/users/{user_id}/tweets",
        headers=HEADERS,
        params={"max_results": max_results, "tweet.fields": "created_at,public_metrics,text", "exclude": "retweets,replies"}
    )
    if resp.status_code != 200:
        return None, resp.text
    rows = []
    for t in resp.json().get("data", []):
        m = t.get("public_metrics", {})
        rows.append({
            "date": pd.to_datetime(t["created_at"]).tz_localize(None),
            "content": t["text"][:140] + ("..." if len(t["text"]) > 140 else ""),
            "views": m.get("impression_count", 0),
            "likes": m.get("like_count", 0),
            "reposts": m.get("retweet_count", 0),
            "bookmarks": m.get("bookmark_count", 0),
        })
    return pd.DataFrame(rows), None

# Affiliate tracker columns (matching your sheet)
AFFILIATE_COLS = [
    "handle", "platform", "profile_link", "status", "owner", "followers",
    "recent_post_views", "audience_notes", "first_outreach", "last_contact",
    "follow_up_date", "agreed_fee", "amount_paid", "date_paid",
    "post_link", "date_posted", "post_views", "likes", "replies", "reposts",
    "affiliate_link", "notes"
]

if "affiliates" not in st.session_state:
    st.session_state.affiliates = pd.DataFrame(columns=AFFILIATE_COLS)

STATUSES = ["Not contacted", "Outreached", "Replied", "Negotiating", "Agreed", "Pending", "Posted", "Not interested", "On hold"]

# Date filter
st.subheader("Time Filter")
filter_type = st.radio("View by", ["Today", "This Week", "This Month", "Last 7 Days", "Last 30 Days", "Custom"], horizontal=True)
today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

if filter_type == "Today":
    start_date, end_date = today, today + timedelta(days=1)
elif filter_type == "This Week":
    start_date = today - timedelta(days=today.weekday())
    end_date = start_date + timedelta(days=7)
elif filter_type == "This Month":
    start_date = today.replace(day=1)
    end_date = (start_date + timedelta(days=32)).replace(day=1)
elif filter_type == "Last 7 Days":
    start_date, end_date = today - timedelta(days=7), today + timedelta(days=1)
elif filter_type == "Last 30 Days":
    start_date, end_date = today - timedelta(days=30), today + timedelta(days=1)
else:
    c1, c2 = st.columns(2)
    with c1: start_date = st.date_input("Start", today - timedelta(days=30))
    with c2: end_date = st.date_input("End", today)
    start_date = datetime.combine(start_date, datetime.min.time())
    end_date = datetime.combine(end_date, datetime.min.time()) + timedelta(days=1)

# Sidebar quick add
with st.sidebar:
    st.header("Quick Add Affiliate")
    with st.form("quick_add", clear_on_submit=True):
        h = st.text_input("Handle")
        plat = st.selectbox("Platform", ["X", "YouTube"])
        if st.form_submit_button("Add as Outreached"):
            if h:
                new = {col: "" for col in AFFILIATE_COLS}
                new.update({
                    "handle": h.strip().lstrip("@"),
                    "platform": plat,
                    "status": "Outreached",
                    "first_outreach": datetime.now().strftime("%Y-%m-%d"),
                    "owner": "Benjamin"
                })
                st.session_state.affiliates = pd.concat([st.session_state.affiliates, pd.DataFrame([new])], ignore_index=True)
                st.success(f"Added @{h}")

tab1, tab2, tab3 = st.tabs(["X Overview", "Top Posts", "Affiliate Tracker"])

with tab1:
    df, err = fetch_tweets()
    if err:
        st.error(err)
    elif df is not None and not df.empty:
        filtered = df[(df["date"] >= start_date) & (df["date"] < end_date)]
        if not filtered.empty:
            cols = st.columns(4)
            for col, (label, val) in zip(cols, [
                ("Views", int(filtered["views"].sum())),
                ("Likes", int(filtered["likes"].sum())),
                ("Reposts", int(filtered["reposts"].sum())),
                ("Bookmarks", int(filtered["bookmarks"].sum())),
            ]):
                with col:
                    st.metric(label, f"{val:,}")
            display = filtered.copy()
            display["date"] = display["date"].dt.strftime("%Y-%m-%d")
            st.dataframe(display[["date", "content", "views", "likes", "reposts", "bookmarks"]], use_container_width=True, hide_index=True)
        else:
            st.info("No posts in this period.")

with tab2:
    df, err = fetch_tweets()
    if df is not None and not df.empty:
        filtered = df[(df["date"] >= start_date) & (df["date"] < end_date)]
        if not filtered.empty:
            display = filtered.copy()
            display["date"] = display["date"].dt.strftime("%Y-%m-%d")
            st.dataframe(display.sort_values("views", ascending=False), use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Affiliate Tracker")
    st.caption("Edit any cell. Add rows with the + button. Statuses match your sheet.")
    edited = st.data_editor(
        st.session_state.affiliates,
        column_config={
            "status": st.column_config.SelectboxColumn("Status", options=STATUSES),
            "platform": st.column_config.SelectboxColumn("Platform", options=["X", "YouTube"]),
            "profile_link": st.column_config.LinkColumn("Profile"),
            "post_link": st.column_config.LinkColumn("Post"),
            "affiliate_link": st.column_config.LinkColumn("Affiliate Link"),
            "first_outreach": st.column_config.DateColumn("First Outreach"),
            "last_contact": st.column_config.DateColumn("Last Contact"),
            "follow_up_date": st.column_config.DateColumn("Follow-up"),
            "date_posted": st.column_config.DateColumn("Date Posted"),
            "date_paid": st.column_config.DateColumn("Date Paid"),
            "agreed_fee": st.column_config.NumberColumn("Agreed Fee", format="$%.2f"),
            "amount_paid": st.column_config.NumberColumn("Amount Paid", format="$%.2f"),
            "followers": st.column_config.NumberColumn("Followers"),
            "post_views": st.column_config.NumberColumn("Post Views"),
            "likes": st.column_config.NumberColumn("Likes"),
            "replies": st.column_config.NumberColumn("Replies"),
            "reposts": st.column_config.NumberColumn("Reposts"),
        },
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key="affiliate_editor"
    )
    st.session_state.affiliates = edited

    # Quick stats
    if not edited.empty:
        st.markdown("### Summary")
        status_counts = edited["status"].value_counts()
        st.write(status_counts)
