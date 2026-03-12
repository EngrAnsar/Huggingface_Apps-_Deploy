import streamlit as st
import numpy as np
import pandas as pd
import time
import random
from datetime import datetime

st.set_page_config(
    page_title="P2P Energy Exchange",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Mono', monospace !important;
    background-color: #0c0f0a !important;
    color: #e8edf5 !important;
}

.stApp { background-color: #0a0c0f !important; }

section[data-testid="stSidebar"] {
    background-color: #0f1217 !important;
    border-right: 1px solid #1e2530 !important;
}

.metric-card {
    background: #0f1217;
    border: 1px solid #1e2530;
    border-radius: 4px;
    padding: 12px 16px;
    text-align: center;
}
.metric-label {
    font-size: 9px;
    letter-spacing: 2px;
    color: #6b7a8d;
    margin-bottom: 4px;
}
.metric-value {
    font-size: 22px;
    font-weight: 700;
}
.panel-header {
    font-size: 9px;
    letter-spacing: 2px;
    color: #6b7a8d;
    padding: 6px 0;
    border-bottom: 1px solid #1e2530;
    margin-bottom: 8px;
}
.tag-seller {
    background: #00d08422;
    color: #00d084;
    padding: 2px 8px;
    border-radius: 2px;
    font-size: 9px;
    letter-spacing: 1px;
}
.tag-buyer {
    background: #ff475722;
    color: #ff4757;
    padding: 2px 8px;
    border-radius: 2px;
    font-size: 9px;
    letter-spacing: 1px;
}
.ask-row { color: #ff4757; }
.bid-row { color: #00d084; }

div[data-testid="stMetric"] {
    background: #0f1217;
    border: 1px solid #1e2530;
    border-radius: 4px;
    padding: 10px 14px;
}
div[data-testid="stMetric"] label {
    font-size: 9px !important;
    letter-spacing: 2px !important;
    color: #6b7a8d !important;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    font-size: 20px !important;
    font-weight: 700 !important;
}

.stButton>button {
    background: #00d08418;
    border: 1px solid #00d084;
    color: #00d084;
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 700;
    letter-spacing: 1px;
    border-radius: 3px;
}
.stButton>button:hover {
    background: #00d08433;
    color: #00d084;
}

div[data-testid="stDataFrame"] {
    background: #0f1217 !important;
    border: 1px solid #1e2530 !important;
    border-radius: 4px;
}

.stSlider [data-baseweb="slider"] { accent-color: #00d084; }

hr { border-color: #1e2530 !important; }

.trade-fresh { background-color: #00d08410 !important; }

.stTabs [data-baseweb="tab-list"] {
    background: #0f1217;
    border-bottom: 1px solid #1e2530;
}
.stTabs [data-baseweb="tab"] {
    color: #6b7a8d;
    font-size: 10px;
    letter-spacing: 1px;
}
.stTabs [aria-selected="true"] {
    color: #00d084 !important;
    border-bottom: 2px solid #00d084 !important;
}
</style>
""", unsafe_allow_html=True)

# ── Participants ──────────────────────────────────────────────────────────────
PARTICIPANTS = [
    {"id": "IND_BUY", "name": "Industrial Buyer",     "role": "buyer",  "base": 800, "peak": 1.3, "gen_cap": 0},
    {"id": "RES_BUY", "name": "Residential Buyer",    "role": "buyer",  "base": 200, "peak": 2.0, "gen_cap": 0},
    {"id": "IND_PRO", "name": "Industrial Prosumer",  "role": "seller", "base": 300, "peak": 1.2, "gen_cap": 1000},
    {"id": "RES_PRO", "name": "Residential Prosumer", "role": "seller", "base": 80,  "peak": 1.2, "gen_cap": 300},
]

# ── Physics ───────────────────────────────────────────────────────────────────
def solar_gen(hour, cap):
    if hour < 6 or hour > 18: return 0.0
    angle = (hour - 6) / 12 * np.pi
    noise = 0.85 + random.random() * 0.15
    return cap * max(0, np.sin(angle)) * noise

def demand_load(hour, base, peak):
    angle = (hour - 12) / 24 * 2 * np.pi
    profile = max(0.3, 1 + (peak - 1) * np.sin(angle))
    noise = 0.95 + random.random() * 0.1
    return base * profile * noise

def compute_net_positions(hour):
    surplus, deficit = {}, {}
    for p in PARTICIPANTS:
        load = demand_load(hour, p["base"], p["peak"])
        gen  = solar_gen(hour, p["gen_cap"]) if p["role"] == "seller" else 0
        net  = gen - load
        if net > 0:  surplus[p["id"]] = net
        if net < 0:  deficit[p["id"]] = -net
    return surplus, deficit

def match_orders(surplus, deficit, bids, offers):
    sellers = sorted(
        [(uid, qty, float(offers[uid])) for uid, qty in surplus.items() if uid in offers],
        key=lambda x: x[2]
    )
    buyers = sorted(
        [(uid, qty, float(bids[uid])) for uid, qty in deficit.items() if uid in bids],
        key=lambda x: -x[2]
    )
    trades, i, j = [], 0, 0
    s = [[*x] for x in sellers]
    b = [[*x] for x in buyers]
    while i < len(s) and j < len(b):
        if b[j][2] >= s[i][2]:
            qty   = min(s[i][1], b[j][1])
            price = round((b[j][2] + s[i][2]) / 2, 4)
            trades.append({"seller": s[i][0], "buyer": b[j][0],
                           "qty": round(qty), "price": price})
            s[i][1] -= qty; b[j][1] -= qty
            if s[i][1] < 0.1: i += 1
            if b[j][1] < 0.1: j += 1
        else:
            break
    return trades

def fmt_qty(n):
    if n > 999: return f"{n/1000:.1f} MW"
    return f"{int(n)} kW"

def p_name(pid):
    return next((p["name"] for p in PARTICIPANTS if p["id"] == pid), pid)

# ── Session State ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "tick": 0, "hour": 6, "running": False,
        "surplus": {}, "deficit": {},
        "trade_log": [], "price_history": [],
        "kpis": {"traded": 0, "clear_price": 0, "grid_supply": 0, "shedding": 0, "p2p_ratio": 0},
        "settlement": pd.DataFrame(),
        "order_book_asks": pd.DataFrame(),
        "order_book_bids": pd.DataFrame(),
        "bids":   {"IND_BUY": 0.200, "RES_BUY": 0.190},
        "offers": {"IND_PRO": 0.110, "RES_PRO": 0.125},
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚡ P2P ENERGY EXCHANGE")
    st.markdown("---")

    st.markdown('<div class="panel-header">MARKET PARAMETERS</div>', unsafe_allow_html=True)
    grid_price    = st.slider("Grid Reference Price ($/kWh)", 0.05, 0.50, 0.18, 0.01)
    grid_capacity = st.slider("Grid Capacity (kW)", 0, 2000, 800, 50)
    tick_speed    = st.slider("Simulation Speed (s/tick)", 0.3, 3.0, 1.0, 0.1)

    st.markdown("---")
    st.markdown('<div class="panel-header">ORDER ENTRY</div>', unsafe_allow_html=True)

    for p in PARTICIPANTS:
        role_tag = f'<span class="tag-{"seller" if p["role"]=="seller" else "buyer"}">{p["role"].upper()}</span>'
        st.markdown(f"**{p['name']}** {role_tag}", unsafe_allow_html=True)
        if p["role"] == "buyer":
            st.session_state["bids"][p["id"]] = st.number_input(
                f"Bid $/kWh", value=st.session_state["bids"][p["id"]],
                min_value=0.01, max_value=0.99, step=0.001,
                format="%.3f", key=f"bid_{p['id']}"
            )
        else:
            st.session_state["offers"][p["id"]] = st.number_input(
                f"Offer $/kWh", value=st.session_state["offers"][p["id"]],
                min_value=0.01, max_value=0.99, step=0.001,
                format="%.3f", key=f"offer_{p['id']}"
            )
        st.markdown("")

    st.markdown("---")
    col_a, col_b = st.columns(2)
    with col_a:
        start_btn = st.button("▶ START" if not st.session_state["running"] else "⏸ PAUSE", use_container_width=True)
    with col_b:
        reset_btn = st.button("↺ RESET", use_container_width=True)

    if start_btn:
        st.session_state["running"] = not st.session_state["running"]
    if reset_btn:
        for k in ["tick","hour","surplus","deficit","trade_log","price_history","settlement",
                  "order_book_asks","order_book_bids"]:
            st.session_state[k] = [] if k in ["trade_log","price_history"] else (
                {} if k in ["surplus","deficit"] else
                (pd.DataFrame() if k in ["settlement","order_book_asks","order_book_bids"] else
                 (6 if k == "hour" else 0))
            )
        st.session_state["kpis"] = {"traded": 0, "clear_price": 0, "grid_supply": 0, "shedding": 0, "p2p_ratio": 0}
        st.session_state["running"] = False

# ── Header ────────────────────────────────────────────────────────────────────
status_dot = "🟢" if st.session_state["running"] else "🔴"
h = st.session_state["hour"]
st.markdown(
    f"### {status_dot} P2P ENERGY EXCHANGE &nbsp;&nbsp; "
    f"<span style='color:#ffd32a;font-size:14px'>⏱ {h:02d}:00 &nbsp; T+{st.session_state['tick']}</span> &nbsp;&nbsp;"
    f"<span style='color:#6b7a8d;font-size:12px'>GRID REF: ${grid_price:.3f}/kWh</span>",
    unsafe_allow_html=True
)
st.markdown("---")

# ── KPI Row ───────────────────────────────────────────────────────────────────
k = st.session_state["kpis"]
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("⚡ CLEARED VOLUME",  fmt_qty(k["traded"]))
c2.metric("💲 CLEARING PRICE",  f"${k['clear_price']:.4f}" if k["clear_price"] else "—")
c3.metric("🔌 GRID IMPORT",     fmt_qty(k["grid_supply"]))
c4.metric("⚠️ LOAD SHED",       fmt_qty(k["shedding"]),
           delta=f"-{k['shedding']:.0f} kW" if k["shedding"] > 0 else None,
           delta_color="inverse")
c5.metric("📊 P2P RATIO",       f"{k['p2p_ratio']:.1f}%")

st.markdown("---")

# ── Main Layout ───────────────────────────────────────────────────────────────
left_col, mid_col, right_col = st.columns([1.1, 1.8, 1.1])

# LEFT — Order Book
with left_col:
    st.markdown('<div class="panel-header">ORDER BOOK</div>', unsafe_allow_html=True)

    asks_df = st.session_state["order_book_asks"]
    bids_df = st.session_state["order_book_bids"]

    spread_str = "—"
    if not asks_df.empty and not bids_df.empty:
        spread = asks_df["Price"].iloc[0] - bids_df["Price"].iloc[0]
        spread_str = f"${spread:.4f}"

    price_hist = st.session_state["price_history"]
    last_price  = price_hist[-1]["price"] if price_hist else 0
    prev_price  = price_hist[-2]["price"] if len(price_hist) > 1 else 0
    dir_arrow   = "▲" if last_price > prev_price else ("▼" if last_price < prev_price else "—")
    dir_color   = "#00d084" if last_price > prev_price else ("#ff4757" if last_price < prev_price else "#6b7a8d")

    st.markdown(
        f"<div style='display:flex;justify-content:space-between;margin-bottom:6px'>"
        f"<span style='color:#6b7a8d;font-size:10px'>SPREAD: {spread_str}</span>"
        f"<span style='color:{dir_color};font-size:14px;font-weight:700'>"
        f"{dir_arrow} ${last_price:.4f}</span></div>",
        unsafe_allow_html=True
    )

    st.markdown("**ASKS (Offers)**")
    if not asks_df.empty:
        st.dataframe(asks_df.style.applymap(lambda _: "color:#ff4757", subset=["Price"]),
                     use_container_width=True, hide_index=True, height=160)
    else:
        st.caption("No active offers")

    st.markdown("**BIDS**")
    if not bids_df.empty:
        st.dataframe(bids_df.style.applymap(lambda _: "color:#00d084", subset=["Price"]),
                     use_container_width=True, hide_index=True, height=160)
    else:
        st.caption("No active bids")

# MIDDLE — Chart + Blotter
with mid_col:
    tab1, tab2 = st.tabs(["📈 PRICE CHART", "📋 TRADE BLOTTER"])

    with tab1:
        if len(price_hist) >= 2:
            chart_df = pd.DataFrame(price_hist).set_index("tick")[["price"]]
            chart_df.columns = ["Clearing Price ($/kWh)"]
            st.line_chart(chart_df, color="#00d084", height=200)
        else:
            st.info("Start the simulation to see price discovery...", icon="⏳")

        # Market Depth Bars
        st.markdown('<div class="panel-header" style="margin-top:12px">MARKET DEPTH</div>', unsafe_allow_html=True)
        surplus = st.session_state["surplus"]
        deficit = st.session_state["deficit"]
        total_s = sum(surplus.values())
        total_d = sum(deficit.values())

        for label, val, cap, color in [
            ("TOTAL SUPPLY", total_s, max(total_s, 1000), "#00d084"),
            ("TOTAL DEMAND", total_d, max(total_d, 1000), "#ff4757"),
            ("GRID IMPORT",  k["grid_supply"], max(grid_capacity, 1), "#1e90ff"),
        ]:
            pct = min(int((val / cap) * 100), 100)
            st.markdown(
                f"<div style='display:flex;justify-content:space-between;margin-bottom:2px'>"
                f"<span style='font-size:9px;color:#6b7a8d;letter-spacing:1px'>{label}</span>"
                f"<span style='font-size:9px;color:#9aa5b4'>{fmt_qty(val)}</span></div>"
                f"<div style='background:#1a2030;border-radius:2px;height:5px;margin-bottom:8px'>"
                f"<div style='width:{pct}%;height:100%;background:{color};border-radius:2px;"
                f"box-shadow:0 0 6px {color}55'></div></div>",
                unsafe_allow_html=True
            )

    with tab2:
        tlog = st.session_state["trade_log"]
        if tlog:
            df = pd.DataFrame(tlog[-50:][::-1])
            df["Seller"] = df["seller"].apply(p_name)
            df["Buyer"]  = df["buyer"].apply(p_name)
            df["Qty"]    = df["qty"].apply(fmt_qty)
            df["Price"]  = df["price"].apply(lambda x: f"${x:.4f}")
            df["Tick"]   = df["tick"].apply(lambda x: f"T+{x}")
            st.dataframe(
                df[["Tick","Seller","Buyer","Qty","Price"]],
                use_container_width=True, hide_index=True, height=380
            )
        else:
            st.info("No trades executed yet.", icon="📋")

# RIGHT — Settlement
with right_col:
    st.markdown('<div class="panel-header">SETTLEMENT</div>', unsafe_allow_html=True)
    settle_df = st.session_state["settlement"]
    if not settle_df.empty:
        st.dataframe(settle_df, use_container_width=True, hide_index=True, height=280)
    else:
        st.caption("Awaiting settlement data...")

    st.markdown("---")
    st.markdown('<div class="panel-header">SESSION STATISTICS</div>', unsafe_allow_html=True)
    tlog = st.session_state["trade_log"]
    total_vol  = sum(t["qty"] for t in tlog)
    avg_price  = (sum(t["price"] for t in tlog) / len(tlog)) if tlog else 0
    st.markdown(f"**Total Trades:** {len(tlog)}")
    st.markdown(f"**P2P Volume:** {fmt_qty(total_vol)}")
    st.markdown(f"**Avg Price:** {'$'+f'{avg_price:.4f}' if avg_price else '—'}")

    # Participant position summary
    st.markdown("---")
    st.markdown('<div class="panel-header">NET POSITIONS</div>', unsafe_allow_html=True)
    for p in PARTICIPANTS:
        pid  = p["id"]
        net  = surplus.get(pid, 0) - deficit.get(pid, 0)
        color = "#00d084" if net >= 0 else "#ff4757"
        tag  = "▲ SURPLUS" if net >= 0 else "▼ DEFICIT"
        st.markdown(
            f"<div style='display:flex;justify-content:space-between;margin-bottom:6px'>"
            f"<span style='font-size:10px'>{p['name'].split()[0]}</span>"
            f"<span style='font-size:10px;color:{color}'>{tag} {fmt_qty(abs(net))}</span></div>",
            unsafe_allow_html=True
        )

# ── Simulation Tick ───────────────────────────────────────────────────────────
if st.session_state["running"]:
    time.sleep(tick_speed)

    st.session_state["tick"] += 1
    st.session_state["hour"] = (st.session_state["hour"] + 1) % 24
    hour = st.session_state["hour"]

    bids_state   = st.session_state["bids"]
    offers_state = st.session_state["offers"]

    # Net positions
    surplus, deficit = compute_net_positions(hour)
    st.session_state["surplus"] = surplus
    st.session_state["deficit"] = deficit

    # Order book dataframes
    ask_rows = [{"Participant": p_name(uid), "Qty": fmt_qty(qty), "Price": float(offers_state[uid])}
                for uid, qty in surplus.items() if uid in offers_state]
    bid_rows = [{"Participant": p_name(uid), "Qty": fmt_qty(qty), "Price": float(bids_state[uid])}
                for uid, qty in deficit.items() if uid in bids_state]

    st.session_state["order_book_asks"] = (
        pd.DataFrame(sorted(ask_rows, key=lambda x: x["Price"])) if ask_rows else pd.DataFrame()
    )
    st.session_state["order_book_bids"] = (
        pd.DataFrame(sorted(bid_rows, key=lambda x: -x["Price"])) if bid_rows else pd.DataFrame()
    )

    # Match
    trades = match_orders(surplus, deficit, bids_state, offers_state)
    traded_qty  = sum(t["qty"] for t in trades)
    clear_price = (sum(t["price"] * t["qty"] for t in trades) / traded_qty) if traded_qty > 0 else 0

    total_deficit = sum(deficit.values())
    remaining     = max(total_deficit - traded_qty, 0)
    grid_supply   = min(remaining, grid_capacity)
    shedding      = max(remaining - grid_supply, 0)
    p2p_ratio     = (traded_qty / total_deficit * 100) if total_deficit > 0 else 0

    st.session_state["kpis"] = {
        "traded": traded_qty, "clear_price": clear_price,
        "grid_supply": grid_supply, "shedding": shedding, "p2p_ratio": p2p_ratio,
    }

    tick = st.session_state["tick"]
    for t in trades:
        st.session_state["trade_log"].append({**t, "tick": tick, "hour": hour})

    if clear_price > 0:
        st.session_state["price_history"].append({"tick": tick, "hour": hour, "price": clear_price})
        if len(st.session_state["price_history"]) > 120:
            st.session_state["price_history"] = st.session_state["price_history"][-120:]

    # Settlement
    settle_rows = []
    for p in PARTICIPANTS:
        pid    = p["id"]
        bought = sum(t["qty"] for t in trades if t["buyer"] == pid)
        sold   = sum(t["qty"] for t in trades if t["seller"] == pid)
        g_imp  = max(deficit.get(pid, 0) - bought, 0)
        cost   = sum(t["qty"] * t["price"] for t in trades if t["buyer"] == pid) + g_imp * grid_price
        saving = g_imp * max(grid_price - clear_price, 0) if clear_price else 0
        settle_rows.append({
            "Participant": p["name"],
            "Bought":      fmt_qty(bought),
            "Sold":        fmt_qty(sold),
            "Grid Import": fmt_qty(g_imp),
            "Cost ($)":    f"${cost:.2f}",
            "P2P Saving":  f"${saving:.3f}",
        })
    st.session_state["settlement"] = pd.DataFrame(settle_rows)

    st.rerun()