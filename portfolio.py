"""
APAC Portfolio mock data -- Country/Region / Warehouse / Project hierarchy
"""
import pandas as pd

CNY_TO_DKK = 0.106
CNY_TO_USD = 0.138

FX_TO_CNY = {
    "CNY": 1.0,
    "SGD": 5.35,
    "HKD": 0.93,
    "AUD": 4.72,
    "JPY": 0.049,
    "KRW": 0.00053,
    "PHP": 0.125,
    "VND": 0.00029,
    "THB": 0.198,
    "MYR": 1.54,
    "TWD": 0.227,
    "DKK": 1.0 / CNY_TO_DKK,
    "USD": 1.0 / CNY_TO_USD,
}

DISPLAY_CURRENCIES = ["DKK", "CNY", "USD"]
DISPLAY_SYMBOLS    = {"DKK": "DKK ", "CNY": "CNY ", "USD": "USD "}

def cny_to(cny_val: float, disp_ccy: str) -> float:
    if disp_ccy == "DKK": return cny_val * CNY_TO_DKK
    if disp_ccy == "USD": return cny_val * CNY_TO_USD
    return cny_val

def fmt(cny_val: float, disp_ccy: str) -> str:
    v   = cny_to(cny_val, disp_ccy)
    sym = DISPLAY_SYMBOLS.get(disp_ccy, "")
    if abs(v) >= 1_000_000: return f"{sym}{v/1_000_000:.1f}M"
    if abs(v) >= 1_000:     return f"{sym}{v/1_000:.0f}K"
    return f"{sym}{v:,.0f}"

# (country/region, entity, warehouse, contract, local_ccy,
#  actual_rev, actual_cost, budget_rev, budget_ebit, status)
PORTFOLIO = [
    ("China",       "I-CN01", "Dongguan - Dalingshan",    "XFusion",      "CNY",    146_487,     133_482,     608_933,    162_186, "CRITICAL"),
    ("Singapore",   "I501",   "SLC",                      "AWS",          "SGD",    890_000,     963_000,     950_000,    133_000, "WARNING"),
    ("Singapore",   "I501",   "SLC",                      "APPLE CL",     "SGD",    580_000,     859_000,     700_000,     98_000, "CRITICAL"),
    ("Singapore",   "I203",   "Warehouse A",              "HP DC",        "SGD",    415_000,     580_000,     550_000,     77_000, "CRITICAL"),
    ("Singapore",   "I203",   "Warehouse A",              "TRIMBLE",      "SGD",    890_000,     465_000,     820_000,    115_000, "OK"),
    ("Singapore",   "I762",   "East DC",                  "WINBOND",      "SGD",  1_120_000,     508_000,   1_050_000,    147_000, "OK"),
    ("Singapore",   "I701",   "MegaHub",                  "DSV Internal", "SGD",    320_000,     361_000,     350_000,     49_000, "WARNING"),
    ("Hong Kong",   "I-HK01", "Kwai Chung DC",            "Client A",     "HKD",    480_000,     396_000,     500_000,     70_000, "OK"),
    ("Hong Kong",   "I-HK01", "Kwai Chung DC",            "Client B",     "HKD",    210_000,     256_000,     280_000,     39_000, "WARNING"),
    ("Taiwan",      "I-TW01", "Taoyuan Logistics Park",   "Client O",     "TWD",  4_800_000,   3_984_000,   5_200_000,    728_000, "WARNING"),
    ("Taiwan",      "I-TW01", "Tainan DC",                "Client P",     "TWD",  2_600_000,   2_756_000,   2_800_000,    392_000, "CRITICAL"),
    ("Australia",   "I-AU01", "Sydney - West",            "Client C",     "AUD",    320_000,     274_000,     310_000,     43_400, "OK"),
    ("Australia",   "I-AU01", "Melbourne - North",        "Client D",     "AUD",    195_000,     188_000,     220_000,     30_800, "WARNING"),
    ("Japan",       "I-JP01", "Tokyo - Haneda",           "Client E",     "JPY",  8_200_000,   6_970_000,   8_500_000,  1_190_000, "OK"),
    ("Korea",       "I-KR01", "Incheon DC",               "Client F",     "KRW", 95_000_000,  85_500_000, 100_000_000, 14_000_000, "WARNING"),
    ("Philippines", "I-PH01", "Manila - Clark FTZ",       "Client G",     "PHP",  8_400_000,   7_140_000,   9_000_000,  1_260_000, "WARNING"),
    ("Philippines", "I-PH01", "Cebu DC",                  "Client H",     "PHP",  3_200_000,   2_880_000,   3_500_000,    490_000, "OK"),
    ("Vietnam",     "I-VN01", "Ho Chi Minh - Binh Duong", "Client I",     "VND",420_000_000, 386_400_000, 450_000_000, 63_000_000, "WARNING"),
    ("Vietnam",     "I-VN01", "Hanoi - Noi Bai",          "Client J",     "VND",185_000_000, 157_250_000, 200_000_000, 28_000_000, "OK"),
    ("Thailand",    "I-TH01", "Bangkok - Lat Krabang",    "Client K",     "THB",  4_800_000,   4_320_000,   5_200_000,    728_000, "WARNING"),
    ("Thailand",    "I-TH01", "Chonburi DC",              "Client L",     "THB",  2_100_000,   1_659_000,   2_200_000,    308_000, "OK"),
    ("Malaysia",    "I-MY01", "Shah Alam - Selangor",     "Client M",     "MYR",    980_000,     833_000,   1_050_000,    147_000, "OK"),
    ("Malaysia",    "I-MY01", "Penang DC",                "Client N",     "MYR",    540_000,     594_000,     580_000,     81_200, "CRITICAL"),
]

COLS = ["country","entity","warehouse","contract","currency",
        "actual_rev","actual_cost","budget_rev","budget_ebit","status"]

# Country centre coordinates for the APAC map
COUNTRY_COORDS = {
    "China":       (35.86,  104.19),
    "Singapore":   (1.35,   103.82),
    "Hong Kong":   (22.32,  114.17),
    "Taiwan":      (23.70,  121.00),
    "Australia":   (-25.27, 133.77),
    "Japan":       (36.20,  138.25),
    "Korea":       (35.91,  127.77),
    "Philippines": (12.88,  121.77),
    "Vietnam":     (14.06,  108.28),
    "Thailand":    (15.87,  100.99),
    "Malaysia":    (4.21,   101.97),
}

def get_portfolio_df() -> pd.DataFrame:
    df = pd.DataFrame(PORTFOLIO, columns=COLS)
    df["gm"]          = df["actual_rev"] - df["actual_cost"]
    df["gm_pct"]      = df["gm"] / df["actual_rev"].replace(0, float("nan")) * 100
    df["rev_gap"]     = df["actual_rev"] - df["budget_rev"]
    df["rev_gap_pct"] = df["rev_gap"] / df["budget_rev"].replace(0, float("nan")) * 100
    df["fx"]      = df["currency"].map(FX_TO_CNY)
    df["rev_cny"]  = df["actual_rev"]  * df["fx"]
    df["cost_cny"] = df["actual_cost"] * df["fx"]
    df["gm_cny"]   = df["gm"]          * df["fx"]
    return df

def status_icon(s: str) -> str:
    icons = {"CRITICAL": chr(0x1F534), "WARNING": chr(0x1F7E1), "OK": chr(0x1F7E2)}
    return icons.get(s, chr(0x26AA))

_NAV_QUERY_PARAMS = {
    "selected_country":   "country",
    "selected_warehouse": "warehouse",
    "selected_contract":  "contract",
}

def navigate(**kw) -> None:
    """Update drill-down navigation state and mirror it into the URL query
    string, so each navigation step gets its own browser-history entry —
    without this, the browser's Back/Forward buttons have nothing to step
    through and leave the app entirely instead of moving between screens.
    Only touches query-param keys whose value actually changed: writing an
    unchanged key still pushes a new history entry, which would otherwise
    turn one logical click into up to three history steps."""
    import streamlit as st
    st.session_state.update(**kw)
    for state_key, qp_key in _NAV_QUERY_PARAMS.items():
        val = st.session_state.get(state_key)
        cur = st.query_params.get(qp_key)
        if val and val != cur:
            st.query_params[qp_key] = val
        elif not val and qp_key in st.query_params:
            del st.query_params[qp_key]
    st.rerun()
