
"""
ui/streamlit_app.py
===================
Professional AI CRM Agent — clean minimal UI

No emojis. Clean typography. Permanent two-column layout.

How to run:
    streamlit run ui/streamlit_app.py
"""

import sys
import os
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Read Streamlit Cloud secrets if available
try:
    for key, val in st.secrets.items():
        os.environ.setdefault(key, str(val))
except Exception:
    pass

st.set_page_config(
    page_title="CRM Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Session state ──────────────────────────────────────────
if "messages"      not in st.session_state: st.session_state["messages"]      = []
if "pending_query" not in st.session_state: st.session_state["pending_query"] = None
if "session_id"    not in st.session_state: st.session_state["session_id"]    = datetime.now().strftime("%Y%m%d_%H%M%S")

# ── Helpers ────────────────────────────────────────────────
HISTORY_FILE = Path("data/chat_history.json")

def load_all_sessions() -> dict:
    if HISTORY_FILE.exists():
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return {}

def save_session(session_id: str, messages: list, title: str):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    sessions = load_all_sessions()
    sessions[session_id] = {
        "title"    : title,
        "messages" : messages,
        "saved_at" : datetime.now().isoformat(),
    }
    with open(HISTORY_FILE, "w") as f:
        json.dump(sessions, f, indent=2)

def delete_session(session_id: str):
    sessions = load_all_sessions()
    if session_id in sessions:
        del sessions[session_id]
        with open(HISTORY_FILE, "w") as f:
            json.dump(sessions, f, indent=2)

def make_title(messages: list) -> str:
    for m in messages:
        if m["role"] == "user":
            t = m["content"][:40]
            return t + ("..." if len(m["content"]) > 40 else "")
    return "New conversation"

api_key   = os.getenv("GOOGLE_API_KEY", "")
api_ready = bool(api_key and not api_key.startswith("your-"))


# ── CSS ────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}
#MainMenu, footer, header { visibility: hidden; }
section[data-testid="stSidebar"] { display: none !important; }

.block-container {
    padding: 0 !important;
    max-width: 100% !important;
}
.stApp { background: #f4f6f9; }

/* ═══════════════════════════════
   LEFT PANEL
═══════════════════════════════ */
.left-panel {
    background: #111827;
    min-height: 100vh;
    padding: 24px 16px;
    border-right: 1px solid #1f2937;
}

/* Brand */
.brand {
    padding-bottom: 20px;
    border-bottom: 1px solid #1f2937;
    margin-bottom: 8px;
}
.brand-name {
    font-size: 15px;
    font-weight: 600;
    color: #f9fafb;
    letter-spacing: -0.2px;
}
.brand-sub {
    font-size: 11px;
    color: #4b5563;
    margin-top: 2px;
    font-weight: 400;
}

/* Status dot */
.status-row {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 6px 0 16px 0;
}
.dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    flex-shrink: 0;
}
.dot-green { background: #22c55e; }
.dot-red   { background: #ef4444; }
.status-text {
    font-size: 11.5px;
    font-weight: 500;
    color: #6b7280;
}

/* Section headers */
.nav-section {
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #374151;
    margin: 20px 0 8px 0;
    display: block;
}

/* Nav buttons */
div[data-testid="stVerticalBlock"] .stButton > button {
    background: transparent !important;
    border: none !important;
    color: #9ca3af !important;
    border-radius: 6px !important;
    font-size: 13px !important;
    font-weight: 400 !important;
    text-align: left !important;
    padding: 7px 10px !important;
    margin-bottom: 1px !important;
    width: 100% !important;
    transition: all 0.12s ease !important;
    letter-spacing: -0.1px !important;
}
div[data-testid="stVerticalBlock"] .stButton > button:hover {
    background: #1f2937 !important;
    color: #f3f4f6 !important;
}

/* Inputs in left panel */
div[data-testid="stVerticalBlock"] .stTextInput input {
    background: #1f2937 !important;
    border: 1px solid #374151 !important;
    color: #e5e7eb !important;
    border-radius: 6px !important;
    font-size: 12.5px !important;
    padding: 7px 10px !important;
    font-family: 'Inter', sans-serif !important;
}
div[data-testid="stVerticalBlock"] .stTextInput input:focus {
    border-color: #4f6ef7 !important;
    box-shadow: 0 0 0 2px rgba(79,110,247,0.15) !important;
}
div[data-testid="stVerticalBlock"] .stTextInput input::placeholder {
    color: #4b5563 !important;
}

/* Selectbox in left panel */
div[data-testid="stVerticalBlock"] .stSelectbox > div > div {
    background: #1f2937 !important;
    border: 1px solid #374151 !important;
    color: #e5e7eb !important;
    border-radius: 6px !important;
    font-size: 12px !important;
    min-height: 34px !important;
}

/* Search button - accent */
div[data-testid="stVerticalBlock"] .stButton > button[kind="secondary"] {
    background: #1d4ed8 !important;
    color: #eff6ff !important;
    font-weight: 500 !important;
    border-radius: 6px !important;
}
div[data-testid="stVerticalBlock"] .stButton > button[kind="secondary"]:hover {
    background: #1e40af !important;
}

/* Divider */
.panel-divider {
    border: none;
    border-top: 1px solid #1f2937;
    margin: 16px 0;
}

/* History item */
.hist-title {
    font-size: 12px;
    color: #6b7280;
    padding: 5px 8px;
    border-radius: 5px;
    cursor: pointer;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    transition: all 0.1s;
}
.hist-title:hover { background: #1f2937; color: #d1d5db; }

/* Caption text */
.caption-text {
    font-size: 11.5px;
    color: #4b5563;
    padding: 4px 0;
}

/* ═══════════════════════════════
   RIGHT PANEL
═══════════════════════════════ */
.right-panel { padding: 28px 32px; }

.page-title {
    font-size: 20px;
    font-weight: 600;
    color: #111827;
    letter-spacing: -0.4px;
    margin-bottom: 2px;
}
.page-sub {
    font-size: 13px;
    color: #6b7280;
    font-weight: 400;
    margin-bottom: 20px;
}

/* Tabs */
button[data-baseweb="tab"] {
    font-size: 13.5px !important;
    font-weight: 500 !important;
    color: #6b7280 !important;
}
button[data-baseweb="tab"][aria-selected="true"] {
    color: #111827 !important;
}
div[data-baseweb="tab-highlight"] { background: #111827 !important; }
div[data-baseweb="tab-border"]    { background: #e5e7eb !important; }

/* Metric cards */
div[data-testid="metric-container"] {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    padding: 16px 20px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.04);
}
div[data-testid="metric-container"] label {
    font-size: 11px !important;
    font-weight: 600 !important;
    color: #6b7280 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
    font-size: 24px !important;
    font-weight: 600 !important;
    color: #111827 !important;
}

/* Chat messages */
div[data-testid="stChatMessage"] {
    background: white;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
    margin-bottom: 8px;
    box-shadow: 0 1px 2px rgba(0,0,0,0.03);
}

/* Chat input */
div[data-testid="stChatInput"] textarea {
    font-size: 13.5px !important;
    font-family: 'Inter', sans-serif !important;
}

/* Welcome card */
.welcome-card {
    background: #111827;
    border-radius: 12px;
    padding: 24px 28px;
    margin-bottom: 20px;
    border: 1px solid #1f2937;
}
.welcome-card h3 {
    font-size: 17px;
    font-weight: 600;
    color: #f9fafb;
    margin-bottom: 6px;
    letter-spacing: -0.3px;
}
.welcome-card p {
    font-size: 13px;
    color: #6b7280;
    margin: 0;
    line-height: 1.6;
}
.chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 14px;
}
.chip {
    background: #1f2937;
    border: 1px solid #374151;
    color: #9ca3af;
    font-size: 11.5px;
    padding: 4px 11px;
    border-radius: 5px;
    font-family: 'Inter', sans-serif;
}

/* Dataframe */
div[data-testid="stDataFrame"] {
    border-radius: 10px;
    overflow: hidden;
    border: 1px solid #e5e7eb !important;
}

/* Multiselect tags */
div[data-baseweb="tag"] {
    background: #eff6ff !important;
    border-color: #bfdbfe !important;
}

/* ── Chat input pinned to bottom ── */
div[data-testid="stChatInput"] {
    position: fixed !important;
    bottom: 0 !important;
    right: 0 !important;
    width: calc(78% - 10px) !important;
    background: #f8fafc !important;
    border-top: 1px solid #e5e7eb !important;
    padding: 12px 32px 16px 32px !important;
    z-index: 999 !important;
}
div[data-testid="stChatInput"] textarea {
    font-size: 13.5px !important;
    font-family: 'Inter', sans-serif !important;
    border-radius: 10px !important;
    border: 1px solid #e5e7eb !important;
    background: white !important;
}
div[data-testid="stChatInput"] textarea:focus {
    border-color: #111827 !important;
    box-shadow: 0 0 0 2px rgba(17,24,39,0.08) !important;
}
</style>
""", unsafe_allow_html=True)


# ── Two-column layout ──────────────────────────────────────
left_col, right_col = st.columns([1, 3.5], gap="small")


# ════════════════════════════════════════════════════════════
# LEFT PANEL
# ════════════════════════════════════════════════════════════
with left_col:

    # Brand
    st.markdown(f"""
    <div class="brand">
        <div class="brand-name">CRM Agent</div>
        <div class="brand-sub">Powered by Gemini + LangGraph</div>
    </div>
    <div class="status-row">
        <div class="dot {'dot-green' if api_ready else 'dot-red'}"></div>
        <span class="status-text">{'API connected' if api_ready else 'API key missing'}</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Actions ────────────────────────────────────────────
    st.markdown('<span class="nav-section">Actions</span>', unsafe_allow_html=True)

    actions = [
        ("Customer overview",      "Give me a complete overview of all customers"),
        ("Churn risk report",       "Who are my churn risk customers and what should I do?"),
        ("Inactive customers",      "Show all inactive customers with re-engagement suggestions"),
        ("High-value accounts",     "Find all high-value customers and flag any at risk"),
        ("View action log",         "Show me the full action log"),
    ]
    for label, query in actions:
        if st.button(label, use_container_width=True, key=f"act_{label}"):
            st.session_state["pending_query"] = query

    st.markdown('<hr class="panel-divider">', unsafe_allow_html=True)

    # ── Search ─────────────────────────────────────────────
    st.markdown('<span class="nav-section">Search</span>', unsafe_allow_html=True)

    search_val = st.text_input(
        "", placeholder="Name, email, or industry",
        key="search_val", label_visibility="collapsed"
    )
    sc1, sc2 = st.columns(2)
    with sc1:
        status_opt = st.selectbox(
            "", ["All statuses", "active", "inactive", "churn_risk"],
            key="s_status", label_visibility="collapsed"
        )
    with sc2:
        plan_opt = st.selectbox(
            "", ["All plans", "basic", "pro", "enterprise"],
            key="s_plan", label_visibility="collapsed"
        )

    if st.button("Search customers", use_container_width=True, key="btn_search"):
        parts = []
        if search_val:                        parts.append(f"name, email or industry containing '{search_val}'")
        if status_opt != "All statuses":      parts.append(f"status is {status_opt}")
        if plan_opt   != "All plans":         parts.append(f"plan is {plan_opt}")
        q = "Find customers where " + " AND ".join(parts) if parts else "Show all customers"
        st.session_state["pending_query"] = q

    st.markdown('<hr class="panel-divider">', unsafe_allow_html=True)

    # ── Lookup ─────────────────────────────────────────────
    st.markdown('<span class="nav-section">Customer Lookup</span>', unsafe_allow_html=True)

    lookup_val = st.text_input(
        "", placeholder="Enter name or ID",
        key="lookup", label_visibility="collapsed"
    )
    if st.button("Look up", use_container_width=True, key="btn_lookup"):
        if lookup_val.strip():
            st.session_state["pending_query"] = (
                f"Give me the full profile and best next action for: {lookup_val}"
            )

    st.markdown('<hr class="panel-divider">', unsafe_allow_html=True)

    # ── Email ──────────────────────────────────────────────
    st.markdown('<span class="nav-section">Generate Email</span>', unsafe_allow_html=True)

    email_val = st.text_input(
        "", placeholder="Enter name or ID",
        key="email_id", label_visibility="collapsed"
    )
    if st.button("Generate email", use_container_width=True, key="btn_email"):
        if email_val.strip():
            st.session_state["pending_query"] = (
                f"Generate a personalised follow-up email for: {email_val}. "
                "If this is a name, find their customer ID first."
            )

    st.markdown('<hr class="panel-divider">', unsafe_allow_html=True)

    # ── Chat history ───────────────────────────────────────
    st.markdown('<span class="nav-section">Recent Chats</span>', unsafe_allow_html=True)

    sessions = load_all_sessions()
    if not sessions:
        st.markdown('<div class="caption-text">No conversations yet.</div>', unsafe_allow_html=True)
    else:
        sorted_s = sorted(
            sessions.items(),
            key=lambda x: x[1].get("saved_at", ""),
            reverse=True
        )
        for sid, sdata in sorted_s[:8]:
            hc, dc = st.columns([5, 1])
            with hc:
                if st.button(sdata["title"][:26], key=f"hist_{sid}", use_container_width=True):
                    st.session_state["messages"]   = sdata["messages"]
                    st.session_state["session_id"] = sid
                    st.rerun()
            with dc:
                if st.button("x", key=f"del_{sid}"):
                    delete_session(sid)
                    st.rerun()

    st.markdown('<hr class="panel-divider">', unsafe_allow_html=True)

    nc, cc = st.columns(2)
    with nc:
        if st.button("New chat", use_container_width=True, key="btn_new"):
            if st.session_state["messages"]:
                save_session(
                    st.session_state["session_id"],
                    st.session_state["messages"],
                    make_title(st.session_state["messages"]),
                )
            st.session_state["messages"]   = []
            st.session_state["session_id"] = datetime.now().strftime("%Y%m%d_%H%M%S")
            st.rerun()
    with cc:
        if st.button("Clear chat", use_container_width=True, key="btn_clr"):
            st.session_state["messages"]      = []
            st.session_state["pending_query"] = None
            st.rerun()


# ════════════════════════════════════════════════════════════
# RIGHT PANEL
# ════════════════════════════════════════════════════════════
with right_col:

    st.markdown('<div class="page-title">AI CRM Agent</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="page-sub">Ask anything about your customers in plain English</div>',
        unsafe_allow_html=True
    )

    tab_chat, tab_data, tab_log = st.tabs(["Chat", "Customer Data", "Action Log"])

    # ── CHAT ───────────────────────────────────────────────
    with tab_chat:

        if not st.session_state["messages"]:
            st.markdown("""
            <div class="welcome-card">
                <h3>Welcome back</h3>
                <p>Ask anything about your customers. Try one of the examples below or type your own question.</p>
                <div class="chips">
                    <span class="chip">Tell me about Alice Johnson</span>
                    <span class="chip">Churn risk pro customers</span>
                    <span class="chip">Healthcare industry</span>
                    <span class="chip">Spending over $50,000</span>
                    <span class="chip">Active in last 14 days</span>
                    <span class="chip">Enterprise accounts at risk</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        chat_container = st.container()
with chat_container:
    st.markdown('<div style="padding-bottom:90px;">', unsafe_allow_html=True)
    for msg in st.session_state["messages"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    st.markdown('</div>', unsafe_allow_html=True)

    user_input = st.chat_input("Ask about your customers...")

    if st.session_state.get("pending_query"):
            user_input = st.session_state["pending_query"]
            st.session_state["pending_query"] = None

    if user_input:
            with st.chat_message("user"):
                st.markdown(user_input)
            st.session_state["messages"].append({"role": "user", "content": user_input})

            response = ""
            if not api_ready:
                response = "Please set your GOOGLE_API_KEY in the .env file first."
            else:
                with st.spinner("Thinking..."):
                    try:
                        from agent.graph import chat
                        from langchain_core.messages import HumanMessage, AIMessage

                        history = []
                        for m in st.session_state["messages"][:-1]:
                            if m["role"] == "user":
                                history.append(HumanMessage(content=m["content"]))
                            else:
                                history.append(AIMessage(content=m["content"]))

                        response = chat(user_input, history)

                        if not response or not response.strip():
                            response = (
                                "I processed your request but received an empty response. "
                                "Please try again."
                            )

                    except Exception as e:
                        response = f"**Error:** {str(e)}"

            with st.chat_message("assistant"):
                st.markdown(response)

            st.session_state["messages"].append({"role": "assistant", "content": response})

            save_session(
                st.session_state["session_id"],
                st.session_state["messages"],
                make_title(st.session_state["messages"]),
            )
            st.rerun()

    # ── CUSTOMER DATA ──────────────────────────────────────
    with tab_data:
        try:
            import pandas as pd
            from agent.tools import load_customers

            df = load_customers()

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total customers", len(df))
            m2.metric("Active",          len(df[df["status"] == "active"]))
            m3.metric("Churn risk",      len(df[df["status"] == "churn_risk"]))
            m4.metric("Total revenue",   f"${df['total_spend'].sum():,.0f}")

            st.markdown("---")

            f1, f2, f3, f4 = st.columns(4)
            with f1:
                sf  = st.multiselect("Status",   df["status"].unique().tolist(),   default=df["status"].unique().tolist())
            with f2:
                pf  = st.multiselect("Plan",     df["plan"].unique().tolist(),     default=df["plan"].unique().tolist())
            with f3:
                inf = st.multiselect("Industry", df["industry"].unique().tolist(), default=df["industry"].unique().tolist())
            with f4:
                srch = st.text_input("Search", placeholder="Name or email")

            filtered = df[
                df["status"].isin(sf) &
                df["plan"].isin(pf) &
                df["industry"].isin(inf)
            ]
            if srch:
                filtered = filtered[
                    filtered["name"].str.contains(srch, case=False) |
                    filtered["email"].str.contains(srch, case=False)
                ]

            st.caption(f"Showing {len(filtered)} of {len(df)} customers")

            def color_row(row):
                colors = {
                    "active":     "#f0fdf4",
                    "inactive":   "#fffbeb",
                    "churn_risk": "#fef2f2",
                }
                return [f"background-color: {colors.get(row['status'], '')}"] * len(row)

            st.dataframe(
                filtered.style.apply(color_row, axis=1),
                use_container_width=True,
                hide_index=True,
            )

        except Exception as e:
            st.error(f"Could not load customer data: {e}")

    # ── ACTION LOG ─────────────────────────────────────────
    with tab_log:
        lc1, lc2 = st.columns([1, 3])
        with lc1:
            if st.button("Refresh", key="refresh_log"):
                st.rerun()
        with lc2:
            fid = st.text_input(
                "", placeholder="Filter by customer ID",
                label_visibility="collapsed", key="log_filter"
            )
        try:
            from agent.tools import get_action_log
            log_text = get_action_log(fid if fid else None)
            if "No actions" in log_text:
                st.info("No actions logged yet. Ask the agent to log actions after completing tasks.")
            else:
                st.code(log_text, language=None)
        except Exception as e:
            st.error(f"Could not load log: {e}")