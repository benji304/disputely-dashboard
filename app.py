import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime

st.set_page_config(
    page_title="Disputely Dashboard",
    layout="wide",
    page_icon="📊",
    initial_sidebar_state="expanded"
)

# Clean custom styling
st.markdown("""
<style>
    .metric-card {
        background: #f8f9fa;
        border-radius: 12px;
        padding: 20px;
        border: 1px solid #e9ecef;
        text-align: center;
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1a1a1a;
    }
    .metric-label {
        color: #6c757d;
        font-size: 0.9rem;
        margin-top: 4px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
</style>
""", unsafe_allow_html=True)

st.title("Disputely Dashboard")
st.caption("Live performance · Outreach tracking")

try:
    BEARER = st.secrets["X_BEARER_TOKEN"]
except Exception:
    st.error("Add your X_BEARER_TOKEN in Streamlit Secrets")
    st.stop()

HEADERS = {"Authorization": f"Bearer {BEARER}"}

@st.cache_data(ttl=1800)
def fetch_tweets(max_results=30):
    user_resp = requests.get("https://api.x.com/2/users/by/username/getdisputely", headers=HEADERS)
    if user_resp.status_code != 200:
        return None, user_resp.text
    user_id = user_resp.json()["data"]["id"]

    resp = requests.get(
        f"https://api.x.com/2/users/{user_id}/tweets",
        headers=HEADERS,
        params={
            "max_results": max_results,
            "tweet.fields": "created_at,public_metrics,text",
            "exclude": "retweets,replies"
        }
    )
    if resp.status_code != 200:
        return None, resp.text

    rows = []
    for t in resp.json().get("data", []):
        m = t.get("public_metrics", {})
        rows.append({
            "date": t["created_at"][:10],
            "content": t["text"][:120] + "..." if len(t["text"]) > 120 else t["text"],
            "views": m.get("impression_count", 0),
            "likes": m.get("like_count", 0),
            "reposts": m.get("retweet_count", 0),
            "bookmarks": m.get("bookmark_count", 0),
            "replies": m.get("reply_count", 0),
        })
    return pd.DataFrame(rows), None

if "outreach" not in st.session_state:
    st.session_state.outreach = pd.DataFrame(columns=["handle", "status", "type", "notes", "date_added"])

STATUSES = ["Not contacted", "Outreached", "Replied", "Negotiating", "Agreed", "Pending", "Posted", "Not interested", "On hold"]

# Sidebar – clean outreach logger
with st.sidebar:
    st.header("Log Outreach")
    with st.form("log_form", clear_on_submit=True):
        handle = st.text_input("Handle", placeholder="username")
        notes = st.text_area("Notes", height=80)
        if st.form_submit_button("Add as Outreached", use_container_width=True):
            if handle:
                new = pd.DataFrame([{
                    "handle": handle.strip().lstrip("@"),
                    "status": "Outreached",
                    "type": "Paid Affiliate",
                    "notes": notes,
                    "date_added": datetime.now().strftime("%Y-%m-%d")
                }])
                st.session_state.outreach = pd.concat([st.session_state.outreach, new], ignore_index=True)
                st.success(f"Added @{handle}")

tab_overview, tab_tweets, tab_outreach = st.tabs(["Overview", "Top Posts", "Outreach"])

with tab_overview:
    df, err = fetch_tweets()
    if err:
        st.error(err)
    elif df is not None and not df.empty:
        total_views = int(df["views"].sum())
        total_likes = int(df["likes"].sum())
        total_reposts = int(df["reposts"].sum())
        total_bookmarks = int(df["bookmarks"].sum())

        cols = st.columns(4)
        metrics = [
            ("Views", total_views),
            ("Likes", total_likes),
            ("Reposts", total_reposts),
            ("Bookmarks", total_bookmarks),
        ]
        for col, (label, value) in zip(cols, metrics):
            with col:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{value:,}</div>
                    <div class="metric-label">{label}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("### Recent Performance")
        st.dataframe(
            df[["date", "content", "views", "likes", "reposts", "bookmarks"]].head(8),
            use_container_width=True,
            hide_index=True
        )

with tab_tweets:
    df, err = fetch_tweets()
    if df is not None and not df.empty:
        st.dataframe(
            df.sort_values("views", ascending=False),
            use_container_width=True,
            hide_index=True
        )

with tab_outreach:
    st.subheader("Outreach Tracker")
    st.caption("Update statuses directly in the table")
    edited = st.data_editor(
        st.session_state.outreach,
        column_config={
            "status": st.column_config.SelectboxColumn("Status", options=STATUSES),
            "type": st.column_config.SelectboxColumn("Type", options=["Organic", "Paid Affiliate", "Personal Engagement"])
        },
        use_container_width=True,
        num_rows="dynamic",
        hide_index=True
    )
    st.session_state.outreach = edited
