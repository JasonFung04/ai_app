"""
DSV APAC AI Financial Intelligence — pages_extra.py
Portfolio / Country / Warehouse drill-down pages.
Design: PowerBI precision + Apple clarity. All text dark on light background.
"""
import sys, os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from portfolio import status_icon, fmt, COUNTRY_COORDS, navigate

# DSV brand
_RED  = "#E4003A"
_BLUE = "#0069B4"
_NAVY = "#002B5C"
_WARN = "#d97706"
_OK   = "#16a34a"
_BG   = "#f8fafd"

def _color(s): return {"CRITICAL":_RED,"WARNING":_WARN,"OK":_OK}.get(s,"#8896ae")
def _bg(s):    return {"CRITICAL":"#fff0f3","WARNING":"#fffbf0","OK":"#f0fdf4"}.get(s,"#eff6ff")
def _tc(s):    return {"CRITICAL":"#7a001e","WARNING":"#6b4000","OK":"#064e1e"}.get(s,"#1e3a5f")


# ═══════════════════════════════════════════════════════════════════════════════
# PORTFOLIO — Level 1
# ═══════════════════════════════════════════════════════════════════════════════
def page_portfolio(portfolio, disp_ccy="DKK"):
    df = portfolio

    # ── KPI strip ────────────────────────────────────────────────────────────
    total_rev  = df["rev_cny"].sum()
    total_cost = df["cost_cny"].sum()
    total_gm   = total_rev - total_cost
    gm_pct     = total_gm / total_rev * 100 if total_rev else 0
    crit       = (df["status"] == "CRITICAL").sum()
    warn       = (df["status"] == "WARNING").sum()

    st.markdown(
        f"<h1 style='margin-bottom:2px;'>APAC Contract Logistics</h1>"
        f"<p class='dsv-sub'>Financial Portfolio · June 2026 · {disp_ccy}</p>",
        unsafe_allow_html=True)

    k = st.columns(6)
    k[0].metric("Total Revenue",    fmt(total_rev, disp_ccy))
    k[1].metric("Gross Margin",     fmt(total_gm,  disp_ccy), f"{gm_pct:.1f}%")
    k[2].metric("Countries",        str(df["country"].nunique()))
    k[3].metric("Active Contracts", str(df["contract"].nunique()))
    k[4].metric("🔴 Critical",      str(crit), delta_color="off")
    k[5].metric("🟡 Warning",       str(warn),  delta_color="off")

    st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

    # ── Row 2: APAC Map (left) + Profitability Bubble (right) ─────────────────
    col_map, col_bubble = st.columns([55, 45])

    # ── APAC Interactive Map ──────────────────────────────────────────────────
    with col_map:
        st.markdown(
            "<p style='font-size:11px;font-weight:600;text-transform:uppercase;"
            "letter-spacing:.6px;color:#8896ae;margin-bottom:6px;'>"
            "APAC OPERATIONS MAP &nbsp;·&nbsp; "
            "<span style='font-weight:400;text-transform:none;letter-spacing:0;'>"
            "Click a pin to drill down</span></p>"
            "<p style='font-size:10.5px;color:#a7b2c4;margin:-4px 0 8px;'>"
            "Map imagery needs internet access to load — if it doesn't appear, "
            "use the country list in the sidebar or the cards below instead.</p>",
            unsafe_allow_html=True)

        # Build per-country summary
        map_rows = []
        for country, (lat, lon) in COUNTRY_COORDS.items():
            cdf = df[df["country"] == country]
            if cdf.empty: continue
            rev   = cdf["rev_cny"].sum()
            gm    = rev - cdf["cost_cny"].sum()
            gmpct = gm / rev * 100 if rev else 0
            worst = cdf["status"].map({"CRITICAL":0,"WARNING":1,"OK":2}).min()
            n     = len(cdf)
            ncrit = (cdf["status"]=="CRITICAL").sum()
            map_rows.append({
                "country": country, "lat": lat, "lon": lon,
                "rev": rev, "gm_pct": gmpct,
                "n": n, "n_crit": ncrit, "worst": worst,
                "color": [_RED, _WARN, _OK][worst],
            })
        mdf = pd.DataFrame(map_rows)
        max_rev = mdf["rev"].max()
        mdf["sz"] = (mdf["rev"] / max_rev * 36 + 14).clip(14, 50)

        fig_map = go.Figure()
        for worst, colour, label in [(0,_RED,"Critical"),(1,_WARN,"Warning"),(2,_OK,"Healthy")]:
            sub = mdf[mdf["worst"] == worst]
            if sub.empty: continue
            fig_map.add_trace(go.Scattergeo(
                lat=sub["lat"], lon=sub["lon"],
                mode="markers+text",
                name=label,
                text=sub["country"],
                textposition="top center",
                textfont=dict(size=9, color=_NAVY),
                customdata=sub["country"],
                marker=dict(
                    size=sub["sz"], color=colour, opacity=0.88,
                    line=dict(width=1.5, color="#fff"),
                ),
                hovertemplate=(
                    "<b>%{customdata}</b><br>"
                    "Revenue: %{customdata}<extra></extra>"
                ),
            ))

        fig_map.update_geos(
            projection_type="natural earth",
            lataxis_range=[-48, 55], lonaxis_range=[60, 185],
            showland=True,       landcolor="#eef3fa",
            showocean=True,      oceancolor="#dce8f4",
            showcountries=True,  countrycolor="#c0d4e8",
            showcoastlines=True, coastlinecolor="#a8c0d8",
            showframe=False,     bgcolor="#f0f6ff",
            showlakes=True,      lakecolor="#dce8f4",
        )
        fig_map.update_layout(
            height=360,
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor="#f0f6ff",
            legend=dict(
                orientation="h", x=0.01, y=-0.02,
                bgcolor="rgba(255,255,255,.9)",
                bordercolor="#dce8f5", borderwidth=1,
                font=dict(size=10, color=_NAVY),
            ),
            dragmode=False,
        )

        event = st.plotly_chart(
            fig_map,
            width="stretch",
            key="apac_map",
            on_select="rerun",
            selection_mode="points",
        )
        # Click-to-navigate
        if event and event.selection and event.selection.get("points"):
            clicked = event.selection["points"][0].get("customdata")
            if clicked and clicked in COUNTRY_COORDS:
                navigate(
                    selected_country=clicked,
                    selected_warehouse=None,
                    selected_contract=None,
                )

    # ── Contract Profitability Bubble Chart ───────────────────────────────────
    with col_bubble:
        st.markdown(
            "<p style='font-size:11px;font-weight:600;text-transform:uppercase;"
            "letter-spacing:.6px;color:#8896ae;margin-bottom:6px;'>"
            "CONTRACT PROFITABILITY</p>",
            unsafe_allow_html=True)

        cmap = {"CRITICAL":_RED,"WARNING":_WARN,"OK":_OK}
        fig_bub = px.scatter(
            df,
            x="rev_cny", y="gm_pct",
            size=df["rev_cny"].clip(lower=1),
            color="status",
            color_discrete_map=cmap,
            hover_name="contract",
            hover_data={
                "country": True, "warehouse": True,
                "rev_cny": ":,.0f", "gm_pct": ":.1f",
                "status": False, "actual_rev": False,
            },
            labels={
                "rev_cny": f"Revenue ({disp_ccy} equiv.)",
                "gm_pct": "Gross Margin %",
            },
            size_max=46,
        )
        fig_bub.add_hline(
            y=0, line_dash="dash", line_color=_RED, line_width=1.5,
            annotation_text="Break-even",
            annotation_font=dict(size=10, color=_RED),
            annotation_position="bottom right",
        )
        fig_bub.update_layout(
            height=360,
            paper_bgcolor="#fff",
            plot_bgcolor="#f8fafd",
            font=dict(color=_NAVY, size=11, family="Segoe UI, SF Pro, sans-serif"),
            margin=dict(l=10, r=10, t=10, b=40),
            legend=dict(
                orientation="h", x=0, y=-0.12,
                font=dict(size=10), title_text="",
            ),
            xaxis=dict(
                title=dict(font=dict(size=10)),
                gridcolor="#edf2f7", zerolinecolor="#edf2f7",
            ),
            yaxis=dict(
                title=dict(font=dict(size=10)),
                gridcolor="#edf2f7", zerolinecolor="#edf2f7",
            ),
        )
        st.plotly_chart(fig_bub, width="stretch", key="bubble_chart")

    # ── Row 3: Country quick-cards ────────────────────────────────────────────
    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)
    st.markdown(
        "<p style='font-size:11px;font-weight:600;text-transform:uppercase;"
        "letter-spacing:.6px;color:#8896ae;margin:8px 0 6px;'>"
        "SELECT COUNTRY / REGION</p>",
        unsafe_allow_html=True)

    ncols = min(len(mdf), 6)
    cards = st.columns(ncols)
    for i, (_, row) in enumerate(mdf.iterrows()):
        country = row["country"]
        col_c   = _color(["CRITICAL","WARNING","OK"][int(row["worst"])])
        bg_c    = _bg(["CRITICAL","WARNING","OK"][int(row["worst"])])
        tc_c    = _tc(["CRITICAL","WARNING","OK"][int(row["worst"])])
        icon_c  = ["🔴","🟡","🟢"][int(row["worst"])]
        with cards[i % ncols]:
            st.markdown(
                f'<div style="background:{bg_c};border-top:3px solid {col_c};'
                f'border-radius:8px;padding:8px 10px;margin-bottom:2px;">'
                f'<div style="font-size:12px;font-weight:700;color:{tc_c};">'
                f'{icon_c} {country}</div>'
                f'<div style="font-size:10px;color:{tc_c};opacity:.75;margin-top:2px;">'
                f'{fmt(row["rev"],disp_ccy)}<br>GM {row["gm_pct"]:.1f}%'
                f'</div></div>',
                unsafe_allow_html=True)
            if st.button("Open →", key=f"cc_{country}", use_container_width=True):
                navigate(
                    selected_country=country,
                    selected_warehouse=None,
                    selected_contract=None,
                )

    # ── All contracts table (collapsed) ───────────────────────────────────────
    with st.expander("📋  All Contracts Table", expanded=False):
        tbl = portfolio[["country","warehouse","contract","currency",
                         "actual_rev","actual_cost","gm","gm_pct",
                         "rev_gap_pct","status"]].copy()
        tbl["status"] = tbl["status"].apply(lambda s: status_icon(s) + " " + s)
        tbl.columns   = ["Country","Warehouse","Contract","CCY",
                         "Revenue","Cost","GM","GM%","vs Bdgt%","Status"]
        def _hl(row):
            if "CRITICAL" in str(row["Status"]): return ["background-color:#fff0f3"]*len(row)
            if "WARNING"  in str(row["Status"]): return ["background-color:#fffbf0"]*len(row)
            return [""]*len(row)
        st.dataframe(
            tbl.style.apply(_hl, axis=1).format({
                "Revenue":"{:,.0f}","Cost":"{:,.0f}","GM":"{:,.0f}",
                "GM%":"{:.1f}%","vs Bdgt%":"{:+.1f}%",
            }),
            width="stretch", height=260)


# ═══════════════════════════════════════════════════════════════════════════════
# COUNTRY — Level 2
# ═══════════════════════════════════════════════════════════════════════════════
def page_country(portfolio, country, disp_ccy="DKK"):
    cdf  = portfolio[portfolio["country"] == country]
    rev  = cdf["rev_cny"].sum()
    cost = cdf["cost_cny"].sum()
    gm   = rev - cost

    st.markdown(
        f"<h1>{country}</h1>"
        f"<p class='dsv-sub'>Warehouses · June 2026 · {disp_ccy}</p>",
        unsafe_allow_html=True)

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Revenue ({disp_ccy})", fmt(rev,  disp_ccy))
    k2.metric("Gross Margin",          fmt(gm,   disp_ccy), f"{gm/rev*100:.1f}%" if rev else "N/A")
    k3.metric("Active Contracts",      str(len(cdf)))

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
    col_l, col_r = st.columns([5, 5])

    with col_l:
        st.markdown(
            "<p style='font-size:11px;font-weight:600;text-transform:uppercase;"
            "letter-spacing:.6px;color:#8896ae;margin-bottom:6px;'>"
            "SELECT WAREHOUSE</p>",
            unsafe_allow_html=True)
        for wh in cdf["warehouse"].unique():
            wdf   = cdf[cdf["warehouse"] == wh]
            wrev  = wdf["rev_cny"].sum()
            wgm   = wrev - wdf["cost_cny"].sum()
            worst = wdf["status"].map({"CRITICAL":0,"WARNING":1,"OK":2}).min()
            status_key = ["CRITICAL","WARNING","OK"][worst]
            icon  = ["🔴","🟡","🟢"][worst]
            ca, cb = st.columns([5, 1])
            with ca:
                st.markdown(
                    f'<div style="background:{_bg(status_key)};'
                    f'border-left:3px solid {_color(status_key)};'
                    f'border-radius:8px;padding:9px 12px;margin:3px 0;">'
                    f'<b style="font-size:13px;color:{_tc(status_key)};">{icon} {wh}</b><br>'
                    f'<span style="font-size:11px;color:{_tc(status_key)};opacity:.75;">'
                    f'{len(wdf)} contract(s) &nbsp;·&nbsp; {fmt(wrev,disp_ccy)}'
                    f' &nbsp;·&nbsp; GM {wgm/wrev*100:.1f}%</span>'
                    f'</div>',
                    unsafe_allow_html=True)
            with cb:
                if st.button("▶", key=f"wh_{wh}", help=f"Open {wh}"):
                    navigate(selected_warehouse=wh, selected_contract=None)

    with col_r:
        st.markdown(
            "<p style='font-size:11px;font-weight:600;text-transform:uppercase;"
            "letter-spacing:.6px;color:#8896ae;margin-bottom:6px;'>"
            "REVENUE VS COST BY WAREHOUSE</p>",
            unsafe_allow_html=True)
        wsum = cdf.groupby("warehouse")[["rev_cny","cost_cny"]].sum().reset_index()
        wsum["gm_cny"] = wsum["rev_cny"] - wsum["cost_cny"]
        fig = go.Figure()
        fig.add_bar(name="Revenue", x=wsum["warehouse"], y=wsum["rev_cny"],
                    marker_color=_BLUE, marker_line_width=0)
        fig.add_bar(name="Cost",    x=wsum["warehouse"], y=wsum["cost_cny"],
                    marker_color="#e0e8f5", marker_line_width=0)
        fig.add_bar(name="GM",      x=wsum["warehouse"], y=wsum["gm_cny"],
                    marker_color=_OK, marker_line_width=0)
        fig.update_layout(
            barmode="group", height=280,
            paper_bgcolor="#fff", plot_bgcolor="#f8fafd",
            font=dict(color=_NAVY, size=10),
            margin=dict(l=10,r=10,t=10,b=60),
            xaxis_tickangle=-20,
            legend=dict(orientation="h",y=1.12,font_size=10),
            xaxis=dict(gridcolor="#edf2f7"),
            yaxis=dict(gridcolor="#edf2f7"),
        )
        st.plotly_chart(fig, width="stretch")


# ═══════════════════════════════════════════════════════════════════════════════
# WAREHOUSE — Level 3
# ═══════════════════════════════════════════════════════════════════════════════
def page_warehouse(portfolio, country, warehouse, disp_ccy="DKK"):
    wdf  = portfolio[(portfolio["country"]==country)&(portfolio["warehouse"]==warehouse)]
    rev  = wdf["rev_cny"].sum()
    cost = wdf["cost_cny"].sum()

    st.markdown(
        f"<h1>{warehouse}</h1>"
        f"<p class='dsv-sub'>{country} · Projects · {disp_ccy}</p>",
        unsafe_allow_html=True)

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Revenue ({disp_ccy})", fmt(rev, disp_ccy))
    k2.metric("Gross Margin",          fmt(rev - cost, disp_ccy),
              f"{(rev-cost)/rev*100:.1f}%" if rev else "N/A")
    k3.metric("Contracts",             str(len(wdf)))

    st.markdown(
        "<p style='font-size:11px;font-weight:600;text-transform:uppercase;"
        "letter-spacing:.6px;color:#8896ae;margin:12px 0 6px;'>"
        "SELECT CONTRACT / PROJECT</p>",
        unsafe_allow_html=True)

    for _, row in wdf.iterrows():
        skey = row["status"]
        icon = status_icon(skey)
        ca, cb = st.columns([7, 1])
        with ca:
            st.markdown(
                f'<div style="background:{_bg(skey)};'
                f'border-left:3px solid {_color(skey)};'
                f'border-radius:8px;padding:10px 14px;margin:3px 0;">'
                f'<b style="font-size:14px;color:{_tc(skey)};">{icon} {row["contract"]}</b>'
                f'<span style="font-size:12px;color:{_tc(skey)};opacity:.7;margin-left:14px;">'
                f'{row["currency"]} {row["actual_rev"]:,.0f} &nbsp;·&nbsp; '
                f'GM {row["gm_pct"]:.1f}% &nbsp;·&nbsp; '
                f'vs Budget <b style="color:{_color(skey)};">{row["rev_gap_pct"]:+.1f}%</b>'
                f'</span></div>',
                unsafe_allow_html=True)
        with cb:
            if st.button("Open", key=f"ctr_{row['contract']}",
                         use_container_width=True):
                navigate(selected_contract=row["contract"])
