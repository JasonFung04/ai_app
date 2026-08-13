"""
DSV APAC AI Financial Intelligence — v2.1
PowerBI precision + Apple clarity design system
"""
import sys, os
_APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _APP_DIR)


# ── Auto-relaunch under Streamlit ─────────────────────────────────────────────
# If this file is started as a plain script (python app.py, or the VSCode ▶ Run
# button), Streamlit has no runtime and nothing renders. Detect that and
# re-launch ourselves correctly via `streamlit run`.
def _under_streamlit():
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return get_script_run_ctx() is not None
    except Exception:
        return False


if __name__ == "__main__" and not _under_streamlit():
    import subprocess
    print("This is a Streamlit app — relaunching correctly…")
    print("Opening http://localhost:8501  (press Ctrl+C here to stop)")
    subprocess.run([sys.executable, "-m", "streamlit", "run",
                    os.path.abspath(__file__), "--server.port", "8501"])
    sys.exit(0)


import importlib.util as _ilu
for _mod_name in ("engine","portfolio","pages_extra","xfusion_pages"):
    _path = os.path.join(_APP_DIR, f"{_mod_name}.py")
    if _mod_name not in sys.modules and os.path.exists(_path):
        _spec = _ilu.spec_from_file_location(_mod_name, _path)
        _mod  = _ilu.module_from_spec(_spec)
        sys.modules[_mod_name] = _mod
        _spec.loader.exec_module(_mod)


import warnings; warnings.filterwarnings("ignore")
import re
import streamlit as st
import pandas as pd
from portfolio import get_portfolio_df, DISPLAY_CURRENCIES, fmt, navigate
from pages_extra import page_portfolio, page_country, page_warehouse
from xfusion_pages import (load_xfusion, xfusion_pl, xfusion_billing,
                            xfusion_anomaly, xfusion_ratecard, xfusion_alerts)
from engine import get_copilot_response


st.set_page_config(
    page_title="DSV | AI Financial Intelligence",
    page_icon="📊", layout="wide",
    initial_sidebar_state="expanded",
)


# ── Logo ──────────────────────────────────────────────────────────────────────
try:
    from _logo_b64 import LOGO_WHITE, LOGO_BLUE
except Exception:
    LOGO_WHITE = LOGO_BLUE = None


_LOGO_W = (f'<img src="{LOGO_WHITE}" style="height:28px;vertical-align:middle;">'
           if LOGO_WHITE else
           '<span style="font-size:20px;font-weight:900;color:#fff;letter-spacing:1px;">DSV</span>')
_LOGO_B = (f'<img src="{LOGO_BLUE}" style="height:22px;vertical-align:middle;">'
           if LOGO_BLUE else
           '<span style="font-size:17px;font-weight:900;color:#002B5C;letter-spacing:1px;">DSV</span>')


# ══════════════════════════════════════════════════════════════════════════════
# DESIGN SYSTEM — PowerBI precision + Apple clarity
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
:root{
  --navy:#002B5C; --blue:#0069B4; --lblue:#00A1DE; --red:#E4003A;
  --bg:#f4f7fb; --card:#ffffff; --ink:#0f2540; --muted:#6b7a90;
}
/* Hide menu/toolbar/footer chrome, but KEEP the header transparent so the
   sidebar expand/collapse arrow (which lives inside it) stays clickable.
   NOTE: don't hide the whole [data-testid="stToolbar"] container — in the
   installed Streamlit build, the sidebar's reopen arrow is rendered as
   [data-testid="stExpandSidebarButton"] *inside* that same toolbar, so
   hiding the toolbar wholesale hid the only way to reopen a collapsed
   sidebar. Hide just the specific chrome we don't want instead. */
header[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer {visibility:hidden;}
[data-testid="stToolbarActions"],
[data-testid="stAppDeployButton"],
[data-testid="stMainMenu"],
[data-testid="stDecoration"]{display:none;}
/* Sidebar width: only force min-width while EXPANDED. When collapsed, let it
   shrink to 0 and disable pointer-events so it can't block the reopen arrow. */
section[data-testid="stSidebar"][aria-expanded="true"]{min-width:255px !important;}
section[data-testid="stSidebar"][aria-expanded="false"]{
  min-width:0 !important; width:0 !important; pointer-events:none;
}
/* Collapse arrow (inside the sidebar) and reopen arrow (inside the header
   toolbar, shown only once collapsed) both stay visible and clickable. */
[data-testid="stSidebarCollapseButton"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"]{
  display:flex !important; visibility:visible !important; opacity:1 !important;
  pointer-events:auto !important;
  z-index:1000000 !important;
}
.stApp{background:var(--bg);}
.main .block-container{padding-top:1.0rem; padding-bottom:5rem; max-width:1520px;}
h1{font-family:'Segoe UI','SF Pro Display',sans-serif; font-weight:800;
   color:var(--navy); font-size:26px; letter-spacing:-.4px; margin-bottom:0;}
h2,h3{color:var(--navy); font-weight:700;}
.dsv-sub{color:var(--muted); font-size:13px; margin-top:-2px; font-weight:500;}
/* metric cards */
[data-testid="stMetric"]{
  background:var(--card); border:1px solid #e6edf6; border-radius:12px;
  padding:12px 15px; box-shadow:0 1px 3px rgba(16,37,64,.05);
}
[data-testid="stMetricLabel"] p{color:var(--muted); font-weight:600; font-size:11px;
  text-transform:uppercase; letter-spacing:.4px;}
[data-testid="stMetricValue"]{color:var(--navy); font-weight:800; font-size:21px;}
/* buttons */
.stButton>button{
  border-radius:9px; border:1px solid #d7e2f0; background:#fff; color:var(--navy);
  font-weight:600; font-size:12px; transition:all .12s ease;
}
.stButton>button:hover{border-color:var(--blue); color:var(--blue);
  box-shadow:0 2px 8px rgba(0,105,180,.12);}
/* sidebar navy gradient */
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#002B5C 0%,#013f80 100%);
}
[data-testid="stSidebar"] *{color:#eaf2fb;}
[data-testid="stSidebar"] .stButton>button{
  background:rgba(255,255,255,.06); border:1px solid rgba(255,255,255,.15);
  color:#eaf2fb; text-align:left;
}
[data-testid="stSidebar"] .stButton>button:hover{
  background:rgba(255,255,255,.16); border-color:var(--lblue); color:#fff;
}
/* top bar */
.dsv-topbar{display:flex; align-items:center; justify-content:flex-end;
  gap:10px; margin:-6px 0 6px 0;}
.dsv-user{display:flex; align-items:center; gap:9px; background:#fff;
  border:1px solid #e6edf6; border-radius:30px; padding:4px 6px 4px 14px;
  box-shadow:0 1px 3px rgba(16,37,64,.05);}
.dsv-user .nm{font-size:12px; font-weight:700; color:var(--navy); line-height:1;}
.dsv-user .rl{font-size:10px; color:var(--muted); line-height:1.3;}
.dsv-user .av{width:30px; height:30px; border-radius:50%;
  background:linear-gradient(135deg,var(--blue),var(--navy)); color:#fff;
  display:flex; align-items:center; justify-content:center;
  font-size:12px; font-weight:800; letter-spacing:.5px;}
/* breadcrumb */
.dsv-crumb{font-size:12px; color:var(--muted); margin:2px 0 10px;}
.dsv-crumb b{color:var(--blue);}
/* currency popover in top bar — compact pill */
.st-key-dsvccy [data-testid="stPopover"] button{
  border-radius:30px; border:1px solid #e6edf6; background:#fff;
  color:var(--navy); font-weight:700; font-size:12px; padding:6px 14px;
  box-shadow:0 1px 3px rgba(16,37,64,.05);
}
.st-key-dsvccy [data-testid="stPopover"] button:hover{
  border-color:var(--blue); color:var(--blue);
}
/* floating chat FAB — scoped to keyed container so nothing else is affected */
.st-key-dsvfab{position:fixed; right:26px; bottom:22px; z-index:1000; width:auto !important;}
.st-key-dsvfab [data-testid="stPopover"] button{
  border-radius:50%; width:60px; height:60px; font-size:26px; padding:0;
  background:linear-gradient(135deg,var(--blue),var(--navy)); color:#fff;
  border:none; box-shadow:0 6px 20px rgba(0,43,92,.35);
}
.st-key-dsvfab [data-testid="stPopover"] button:hover{
  box-shadow:0 8px 28px rgba(0,43,92,.5); transform:translateY(-2px);
}
.dsv-chat-h{font-size:15px;font-weight:800;color:var(--navy);margin:0 0 2px;}
.dsv-chat-s{font-size:11px;color:var(--muted);margin:0 0 8px;}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# SESSION STATE
# ══════════════════════════════════════════════════════════════════════════════
_defaults = dict(
    selected_country=None, selected_warehouse=None, selected_contract=None,
    display_currency="DKK", chat_history=[],
)
for _k, _v in _defaults.items():
    st.session_state.setdefault(_k, _v)


# Reconcile navigation state from the URL whenever it disagrees with
# session_state. A click handler updates both together (see
# portfolio.navigate), so this is a no-op right after a click. It's what
# actually makes browser Back/Forward work: those change the URL without
# going through any of our click handlers, and this is what notices and
# applies it on the next rerun instead of leaving stale, deeper state
# rendered under a shallower URL.
_qp_country   = st.query_params.get("country")
_qp_warehouse = st.query_params.get("warehouse")
_qp_contract  = st.query_params.get("contract")
if (_qp_country, _qp_warehouse, _qp_contract) != (
    st.session_state.selected_country,
    st.session_state.selected_warehouse,
    st.session_state.selected_contract,
):
    st.session_state.selected_country   = _qp_country
    st.session_state.selected_warehouse = _qp_warehouse
    st.session_state.selected_contract  = _qp_contract


# A pure browser Back/Forward changes the address bar without Streamlit's
# frontend re-running the script on its own — the URL updates but the
# rendered page doesn't. A full reload always re-reads st.query_params
# correctly (verified), so force one on every popstate; this is what
# actually makes Back/Forward land on the right screen instead of a
# stale one. window.top is the real browser tab, not this iframe.
st.components.v1.html(
    "<script>(function(){try{if(!window.top.__dsvPopstateHooked){"
    "window.top.__dsvPopstateHooked=true;"
    "window.top.addEventListener('popstate',function(){window.top.location.reload();});"
    "}}catch(e){}})();</script>",
    height=0,
)


df  = get_portfolio_df()
cur = st.session_state.display_currency


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(
        f"<div style='padding:6px 2px 14px;'>{_LOGO_W}"
        f"<div style='font-size:10px;color:#9fc0e6;letter-spacing:1.5px;"
        f"margin-top:6px;font-weight:600;'>AI FINANCIAL INTELLIGENCE</div></div>",
        unsafe_allow_html=True)


    if st.button("🏠  Portfolio Home", use_container_width=True):
        navigate(selected_country=None, selected_warehouse=None,
                 selected_contract=None)


    st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
    st.markdown("<div style='font-size:10px;color:#9fc0e6;letter-spacing:1px;"
                "font-weight:600;margin:4px 0;'>COUNTRIES / REGIONS</div>",
                unsafe_allow_html=True)
    for _c in sorted(df["country"].unique()):
        if st.button(_c, key=f"nav_{_c}", use_container_width=True):
            navigate(selected_country=_c, selected_warehouse=None,
                     selected_contract=None)


    st.markdown("<div style='position:fixed;bottom:14px;font-size:10px;"
                "color:#7fa8d4;'>© 2026 DSV A/S · Demo build</div>",
                unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TOP BAR — currency icon (right) + Top Management user chip
# ══════════════════════════════════════════════════════════════════════════════
_sp, _ccy, _usr = st.columns([7, 1.15, 2.1])
with _ccy:
    with st.container(key="dsvccy"):
        with st.popover(f"💱 {cur}", use_container_width=True):
            st.markdown("<b style='color:#002B5C;font-size:12px;'>DISPLAY CURRENCY</b>",
                        unsafe_allow_html=True)
            _pick = st.radio("Currency", DISPLAY_CURRENCIES,
                             index=DISPLAY_CURRENCIES.index(cur),
                             label_visibility="collapsed", key="ccy_radio")
            if _pick != cur:
                st.session_state.display_currency = _pick
                st.rerun()
with _usr:
    st.markdown(
        "<div class='dsv-topbar'><div class='dsv-user'>"
        "<div><div class='nm'>Top Management</div>"
        "<div class='rl'>APAC Region · CFO View</div></div>"
        "<div class='av'>TM</div></div></div>",
        unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# BREADCRUMB
# ══════════════════════════════════════════════════════════════════════════════
_crumb = "<span class='dsv-crumb'>📊 <b>Portfolio</b>"
if st.session_state.selected_country:
    _crumb += f" &nbsp;›&nbsp; {st.session_state.selected_country}"
if st.session_state.selected_warehouse:
    _crumb += f" &nbsp;›&nbsp; {st.session_state.selected_warehouse}"
if st.session_state.selected_contract:
    _crumb += f" &nbsp;›&nbsp; {st.session_state.selected_contract}"
_crumb += "</span>"
st.markdown(_crumb, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════════════════════
_sc = st.session_state.selected_country
_sw = st.session_state.selected_warehouse
_st = st.session_state.selected_contract


def _back(**kw):
    navigate(**kw)


if _sc is None:
    # Level 1 — Portfolio (APAC map + profitability bubble)
    page_portfolio(df, cur)


elif _st is not None:
    # Level 4 — Contract detail
    b1, b2 = st.columns([1, 9])
    with b1:
        if st.button("← Back", key="back_ctr", use_container_width=True):
            _back(selected_contract=None)


    if str(_st).strip().upper() == "XFUSION":
        try:
            (invoice, anomaly_df, labor_df, returns_df,
             lines, anomalies, gaps, summary) = load_xfusion()
            t1, t2, t3, t4, t5 = st.tabs(
                ["💰 P&L Summary", "🧾 Billing Detail", "⚠️ Anomalies",
                 "📇 Rate Card", "🔔 Alerts"])
            with t1: xfusion_pl(invoice, anomalies, summary, gaps, cur)
            with t2: xfusion_billing(invoice, anomaly_df, labor_df, returns_df, lines, cur)
            with t3: xfusion_anomaly(anomalies, cur)
            with t4: xfusion_ratecard(lines, gaps, cur)
            with t5: xfusion_alerts(anomalies, summary, cur)
        except Exception as e:
            st.error(f"Could not load XFusion billing data: {e}")
            st.caption("Ensure the XFusion Excel workbook is present in the app folder.")
    else:
        # Non-XFusion contract — summary card from portfolio data
        row = df[(df["country"] == _sc) & (df["contract"] == _st)]
        if not row.empty:
            r = row.iloc[0]
            st.markdown(f"<h1>{_st}</h1><p class='dsv-sub'>"
                        f"{r['country']} · {r['warehouse']} · {r['currency']}</p>",
                        unsafe_allow_html=True)
            m = st.columns(4)
            m[0].metric(f"Revenue ({cur})", fmt(r["rev_cny"], cur))
            m[1].metric("Gross Margin", fmt(r["gm_cny"], cur), f"{r['gm_pct']:.1f}%")
            m[2].metric("vs Budget", f"{r['rev_gap_pct']:+.1f}%")
            m[3].metric("Status", r["status"])
            st.info("Detailed billing analytics are available for the XFusion "
                    "contract in this demo. Other contracts show portfolio-level "
                    "figures only.")
        else:
            st.warning("Contract not found.")


elif _sw is not None:
    # Level 3 — Warehouse
    b1, b2 = st.columns([1, 9])
    with b1:
        if st.button("← Back", key="back_wh", use_container_width=True):
            _back(selected_warehouse=None, selected_contract=None)
    page_warehouse(df, _sc, _sw, cur)


else:
    # Level 2 — Country
    b1, b2 = st.columns([1, 9])
    with b1:
        if st.button("← Back", key="back_ctry", use_container_width=True):
            _back(selected_country=None, selected_warehouse=None,
                  selected_contract=None)
    page_country(df, _sc, cur)


# ══════════════════════════════════════════════════════════════════════════════
# FLOATING CHAT FAB — AI Financial Copilot (bottom-right circle)
# ══════════════════════════════════════════════════════════════════════════════
_SUGGEST = [
    "What are the top anomalies this month?",
    "Which contracts need management attention?",
    "What is the root cause of the revenue gap?",
    "What actions should management take?",
]


def _ask(question: str):
    ans = get_copilot_response(question)
    st.session_state.chat_history.append(("user", question))
    st.session_state.chat_history.append(("ai", ans))


_MD_SPECIAL = re.compile(r'([\\`*_{}\[\]()#+\-.!|>~])')

def _md_escape(text: str) -> str:
    """Escape Markdown control characters so free-text chat input renders as
    literal text instead of live formatting (e.g. a stray leading '#' turning
    into an oversized heading inside the compact chat popover)."""
    return _MD_SPECIAL.sub(r'\\\1', text)


with st.container(key="dsvfab"):
    with st.popover("💬", use_container_width=False):
        st.markdown("<p class='dsv-chat-h'>AI Financial Copilot</p>"
                    "<p class='dsv-chat-s'>Ask about anomalies, root causes, "
                    "risks and recommended actions.</p>", unsafe_allow_html=True)


        _hist = st.container(height=300)
        with _hist:
            if not st.session_state.chat_history:
                st.markdown("<div style='color:#6b7a90;font-size:12px;'>"
                            "👋 Hi, I'm your DSV Financial Copilot. Pick a question "
                            "below or type your own.</div>", unsafe_allow_html=True)
            for _role, _msg in st.session_state.chat_history:
                with st.chat_message("user" if _role == "user" else "assistant"):
                    st.markdown(_md_escape(_msg) if _role == "user" else _msg)


        st.markdown("<div style='font-size:10px;font-weight:700;color:#6b7a90;"
                    "letter-spacing:.5px;margin:4px 0 2px;'>SUGGESTED</div>",
                    unsafe_allow_html=True)
        for _i, _q in enumerate(_SUGGEST):
            if st.button(_q, key=f"sg_{_i}", use_container_width=True):
                _ask(_q); st.rerun()


        with st.form("chat_form", clear_on_submit=True):
            _q = st.text_input("Your question", label_visibility="collapsed",
                               placeholder="Type your question…")
            _c1, _c2 = st.columns([3, 1])
            with _c1:
                _send = st.form_submit_button("Send", use_container_width=True)
            with _c2:
                _clr = st.form_submit_button("Clear", use_container_width=True)
        if _send and _q.strip():
            _ask(_q.strip()); st.rerun()
        if _clr:
            st.session_state.chat_history = []; st.rerun()
