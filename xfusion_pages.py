"""
XFusion project detail pages (Level 4 drill-down).
"""
import sys, os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from dsv_engine import (
    load_billing_invoice, load_billing_anomalies, load_temp_labor,
    load_return_orders, reconcile_billing, detect_anomalies,
    calculate_min_charge_gaps, build_summary,
    get_copilot_response, send_alert_email,
    BUDGET_MONTHLY_REV, BILLING_MONTH, BUDGET_MONTHLY_QTY, RATE_CARD,
)
from portfolio import cny_to, fmt, DISPLAY_SYMBOLS


@st.cache_data(show_spinner="Loading XFusion billing data…")
def load_xfusion():
    invoice    = load_billing_invoice()
    anomaly_df = load_billing_anomalies()
    labor_df   = load_temp_labor()
    returns_df = load_return_orders()
    lines      = reconcile_billing(invoice)
    anomalies  = detect_anomalies(invoice, lines, anomaly_df)
    gaps       = calculate_min_charge_gaps(lines)
    summary    = build_summary(invoice, lines, anomalies)
    return invoice, anomaly_df, labor_df, returns_df, lines, anomalies, gaps, summary


def _severity_cls(s):
    return {"CRITICAL": "dsv-critical", "WARNING": "dsv-warning",
            "INFO": "dsv-info"}.get(s, "dsv-info")


# ── P&L Summary ───────────────────────────────────────────────────────────────
def xfusion_pl(invoice, anomalies, summary, gaps, disp_ccy="CNY"):
    st.title("XFusion (Dongguan) — P&L Summary · June 2026")
    st.caption("Source: XFusion Monthly Billing + DSV APAC Cost Model v3.2")

    c1, c2, c3, c4 = st.columns(4)
    gap_pct = summary["budget_gap_pct"] * 100
    c1.metric(f"Actual Revenue ({disp_ccy})", fmt(summary['actual_revenue'], disp_ccy),
              f"{gap_pct:+.1f}% vs budget")
    c2.metric(f"Budget Revenue ({disp_ccy})", fmt(summary['budget_monthly'], disp_ccy),
              "Cost Model baseline")
    c3.metric("Revenue Gap",          fmt(abs(summary['budget_gap']), disp_ccy),
              "Rent waiver is main driver", delta_color="off")
    c4.metric("Alerts",
              f"{summary['critical_count']} critical / {summary['warning_count']} warnings",
              delta_color="off")

    st.divider()
    col_l, col_r = st.columns([3, 2])

    with col_l:
        st.subheader("Actual Revenue vs Budget — Waterfall")
        items   = invoice["charge_item"].tolist()
        amounts = [cny_to(v, disp_ccy) for v in invoice["amount"].astype(float).tolist()]
        fig = go.Figure(go.Waterfall(
            orientation="v",
            measure=["relative"] * len(items) + ["total"],
            x=items + ["Total"],
            y=amounts + [sum(amounts)],
            connector={"line": {"color": "rgb(63,63,63)"}},
            decreasing={"marker": {"color": "#e74c3c"}},
            increasing={"marker": {"color": "#27ae60"}},
            totals={"marker": {"color": "#4c72b0"}},
        ))
        fig.add_hline(y=cny_to(BUDGET_MONTHLY_REV, disp_ccy), line_dash="dash", line_color="#f39c12",
                      annotation_text=f"Budget {fmt(BUDGET_MONTHLY_REV, disp_ccy)}")
        fig.update_layout(height=380, paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font_color="#ccc",
                          margin=dict(l=10, r=10, t=30, b=90),
                          xaxis_tickangle=-35)
        st.plotly_chart(fig, width="stretch")

    with col_r:
        st.subheader("Revenue Mix")
        pie_df = invoice[invoice["amount"].astype(float) > 0].copy()
        pie_df["amount"] = pie_df["amount"].astype(float).apply(lambda v: cny_to(v, disp_ccy))
        fig2 = px.pie(pie_df, values="amount", names="charge_item", hole=0.4,
                      color_discrete_sequence=px.colors.qualitative.Set2)
        fig2.update_layout(height=380, paper_bgcolor="#fff",
                           font_color="#002B5C")
        fig2.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig2, width="stretch")

    # Top alerts
    st.subheader("Top Alerts This Month")
    for a in sorted(anomalies, key=lambda x: x.impact_cny, reverse=True)[:4]:
        icon = {"CRITICAL": "🔴", "WARNING": "🟡", "INFO": "🔵"}.get(a.severity, "⚪")
        cls  = _severity_cls(a.severity)
        st.markdown(
            f'<div class="{cls}"><b>{icon} {a.item}</b><br>'
            f'{a.finding}<br>'
            f'<small>Impact: {fmt(a.impact_cny, disp_ccy)}  |  '
            f'Action: {a.action[0]}</small></div>',
            unsafe_allow_html=True)


# ── Billing Reconciliation ────────────────────────────────────────────────────
def xfusion_billing(invoice, anomaly_df, labor_df, returns_df, lines, disp_ccy="CNY"):
    st.title("Billing Reconciliation — AI vs WMS Raw Data")
    st.caption("AI re-calculates each charge from WMS source data and flags discrepancies")

    sym = DISPLAY_SYMBOLS.get(disp_ccy, "")
    actual_col, budget_col, delta_col = (
        f"Actual Amt ({disp_ccy})", f"Budget Amt ({disp_ccy})", f"Delta ({disp_ccy})")
    rows = []
    for bl in lines:
        delta = bl.actual_amount - bl.expected_amount
        rows.append({
            "Charge Item":  bl.item,
            "Actual Qty":   f"{bl.actual_qty:,.1f} {bl.unit}",
            "Budget Qty":   f"{bl.expected_qty:,.1f} {bl.unit}",
            "Rate":         f"{sym}{cny_to(bl.rate, disp_ccy):.2f}",
            actual_col:     cny_to(bl.actual_amount, disp_ccy),
            budget_col:     cny_to(bl.expected_amount, disp_ccy),
            delta_col:      cny_to(delta, disp_ccy),
            "Delta %":      f"{bl.delta_pct*100:+.1f}%",
            "AI Finding":   bl.anomaly_note,
        })
    recon_df = pd.DataFrame(rows)

    def hl(row):
        note = str(row["AI Finding"])
        if "🔴" in note: return ["background-color:#fff0f3"] * len(row)
        if any(c in note for c in ["⚠️", "🟡", "📉", "💰"]): return ["background-color:#fffbf0"] * len(row)
        return [""] * len(row)

    st.dataframe(
        recon_df.style.apply(hl, axis=1).format({
            actual_col: f"{sym}{{:,.0f}}",
            budget_col: f"{sym}{{:,.0f}}",
            delta_col:  f"{sym}{{:+,.0f}}",
        }),
        width="stretch", height=400)

    st.subheader("WMS Billing Exceptions (System-Flagged)")
    if len(anomaly_df):
        st.dataframe(anomaly_df, width="stretch")
        st.warning(f"{len(anomaly_df)} record(s) with empty LPN excluded from billing. "
                   "Warehouse manager must verify and resubmit.")
    else:
        st.success("No billing exceptions this month.")

    st.subheader("Temp Labour Detail (HR Data)")
    c1, c2 = st.columns(2)
    total_hrs = labor_df["hours"].sum()
    with c1:
        st.metric("Total Temp Hours", f"{total_hrs:,.1f} hrs")
        st.metric(f"Amount ({sym}{cny_to(32, disp_ccy):.2f}/hr)", fmt(total_hrs*32, disp_ccy))
    with c2:
        rsn = labor_df.groupby("reason")["hours"].sum().reset_index()
        rsn.columns = ["Reason", "Hours"]
        fig = px.bar(rsn, x="Hours", y="Reason", orientation="h",
                     color="Hours", color_continuous_scale="YlOrRd")
        fig.update_layout(height=260, paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font_color="#ccc",
                          coloraxis_showscale=False,
                          margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig, width="stretch")

    st.subheader("Return Orders (Finished Goods)")
    if len(returns_df):
        total_cbm = returns_df["cbm"].sum()
        st.metric("Return Orders", len(returns_df),
                  f"{total_cbm:.2f} CBM = {fmt(total_cbm*24.2, disp_ccy)}")

        def cat_reason(r):
            r = str(r)
            if "空运" in r or "air" in r.lower(): return "Air freight SOP unclear"
            if "地址" in r or "城市" in r or "address" in r.lower(): return "Wrong delivery address"
            if "渠道" in r or "交易主体" in r or "change" in r.lower(): return "Customer-side change"
            if "拆分" in r or "split" in r.lower(): return "Order split request"
            return "Other"

        returns_df = returns_df.copy()
        returns_df["Category"] = returns_df["reason"].apply(cat_reason)
        cat_s = returns_df.groupby("Category")["cbm"].sum().reset_index()
        fig = px.pie(cat_s, values="cbm", names="Category",
                     title="Return Reason by CBM",
                     color_discrete_sequence=px.colors.qualitative.Pastel)
        fig.update_layout(height=280, paper_bgcolor="#fff", font_color="#002B5C")
        st.plotly_chart(fig, width="stretch")


# ── Anomaly Analysis ──────────────────────────────────────────────────────────
def xfusion_anomaly(anomalies, disp_ccy="CNY"):
    st.title("Anomaly Analysis — Root Cause & Recommended Actions")

    for i, a in enumerate(sorted(anomalies,
            key=lambda x: (0 if x.severity=="CRITICAL" else 1 if x.severity=="WARNING" else 2,
                           -x.impact_cny))):
        sev_label = {"CRITICAL": "CRITICAL", "WARNING": "WARNING", "INFO": "INFO"}[a.severity]
        icon      = {"CRITICAL": "🔴", "WARNING": "🟡", "INFO": "🔵"}[a.severity]
        with st.expander(
                f"{icon} [{sev_label}]  {a.item}  —  Impact {fmt(a.impact_cny, disp_ccy)}",
                expanded=(i < 2)):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Finding**")
                st.info(a.finding)
                st.markdown("**Root Cause Analysis**")
                st.markdown(a.root_cause)
            with col2:
                st.markdown("**Recommended Actions**")
                labels = ["🔴 Immediate", "🟡 This week", "📋 30 days", "📋 Long-term"]
                for j, act in enumerate(a.action):
                    st.markdown(f"{labels[min(j, 3)]}: {act}")
                st.markdown(f"\n**Category:** `{a.category}`  |  **Severity:** `{a.severity}`")

    # Root cause chart
    st.subheader(f"Root Cause Breakdown by Impact ({disp_ccy})")
    cat_map = {"BILLING_ERROR": "Billing Error", "QTY_SHORTFALL": "Volume Shortfall",
               "COST_OVERRUN": "Cost Overrun", "MISSING_DATA": "Missing Data",
               "FX_RISK": "FX Risk"}
    cat_data: dict = {}
    for a in anomalies:
        cat_data[cat_map.get(a.category, a.category)] = \
            cat_data.get(cat_map.get(a.category, a.category), 0) + a.impact_cny
    cat_vals = [cny_to(v, disp_ccy) for v in cat_data.values()]

    fig = px.bar(x=list(cat_data.keys()), y=cat_vals,
                 color=cat_vals, color_continuous_scale="RdBu_r",
                 labels={"x": "Root Cause Category", "y": f"Impact ({disp_ccy})"},
                 title="Anomaly Root Cause Classification")
    fig.update_layout(height=300, paper_bgcolor="#fff",
                      plot_bgcolor="#f8fafd", font_color="#002B5C",
                      coloraxis_showscale=False)
    st.plotly_chart(fig, width="stretch")


# ── Rate Card & Min Charge ────────────────────────────────────────────────────
def xfusion_ratecard(lines, gaps, disp_ccy="CNY"):
    st.title("Rate Card & Min Charge Recommendations")
    st.caption("AI calculates break-even volumes from Cost Model and recommends minimum charge clauses")

    sym = DISPLAY_SYMBOLS.get(disp_ccy, "")
    if gaps:
        gap_df = pd.DataFrame(gaps)
        rev_col, minchg_col, protected_col = (
            f"Actual Revenue ({disp_ccy})", f"Recommended Min Charge ({disp_ccy})",
            f"Revenue Protected ({disp_ccy})")
        gap_df.columns = ["Charge Item", "Budget Qty/Mo", "Actual Qty",
                          "Shortfall %", rev_col, minchg_col,
                          protected_col, "Unit"]
        for col in (rev_col, minchg_col, protected_col):
            gap_df[col] = gap_df[col].apply(lambda v: cny_to(v, disp_ccy))

        def hl_gap(row):
            if row["Shortfall %"] > 50: return ["background-color:#fff0f3"] * len(row)
            if row["Shortfall %"] > 20: return ["background-color:#fffbf0"] * len(row)
            return [""] * len(row)

        st.dataframe(
            gap_df.style.apply(hl_gap, axis=1).format({
                "Shortfall %": "{:.1f}%",
                rev_col:       f"{sym}{{:,.0f}}",
                minchg_col:    f"{sym}{{:,.0f}}",
                protected_col: f"{sym}{{:,.0f}}",
            }),
            width="stretch")

        total_protected = sum(g["revenue_protected"] for g in gaps)
        st.success(
            f"Adding Min Charge clauses for the above items would protect "
            f"approx. **{fmt(total_protected, disp_ccy)}/month** in revenue "
            f"({fmt(total_protected*12, disp_ccy)} annualised).")
    else:
        st.success("All variable items are meeting budget volumes — no Min Charge needed.")

    st.divider()
    st.subheader("Budget vs Actual Volume Comparison")
    items, bvals, avals = [], [], []
    for bl in lines:
        if bl.expected_qty > 0 and bl.item not in ("Storage Rent (Finished Goods)", "Storage Rent (Raw Materials)"):
            items.append(bl.item)
            bvals.append(bl.expected_qty)
            avals.append(bl.actual_qty)

    if items:
        fig = go.Figure()
        fig.add_bar(name="Budget", x=items, y=bvals, marker_color="#0069B4")
        fig.add_bar(name="Actual", x=items, y=avals, marker_color="#E4003A")
        fig.update_layout(barmode="group", height=360,
                          paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)", font_color="#ccc",
                          xaxis_tickangle=-25,
                          margin=dict(l=10, r=10, t=30, b=80))
        st.plotly_chart(fig, width="stretch")

    st.subheader("Current Rate Card")
    rc_rows = []
    for item, info in RATE_CARD.items():
        bq = BUDGET_MONTHLY_QTY.get(item, 0)
        rc_rows.append({
            "Charge Item": item,
            "Unit Price":  f"{sym}{cny_to(info['rate'], disp_ccy):.2f}",
            "UOM":         info["unit"],
            "Type":        info["type"],
            "Recommended Min Charge": (
                f"{sym}{cny_to(bq*0.7*info['rate'], disp_ccy):,.0f}/mo"
                if info["type"] == "variable" and bq > 0 else "Fixed area — N/A"
            ),
        })
    st.dataframe(pd.DataFrame(rc_rows), width="stretch")


# ── Early Warning ─────────────────────────────────────────────────────────────
def xfusion_alerts(anomalies, summary, disp_ccy="CNY"):
    st.title("Early Warning System — Automated Alerts")
    st.caption("System triggers email alerts when EBIT deviates from budget or billing errors are detected")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Alert Configuration")
        threshold = st.slider("EBIT deviation trigger (%)", -80, -5, -20)
        recipients = st.multiselect("Recipients", [
            "Country Manager", "Regional CFO",
            "Operations Director", "Account Manager"],
            default=["Country Manager", "Regional CFO"])
        alert_billing = st.checkbox("Alert on billing errors", value=True)
        alert_missing = st.checkbox("Alert on missing data",   value=True)

    with col2:
        st.subheader("Current Trigger Status")
        gap_pct = summary["budget_gap_pct"] * 100
        ebit    = summary["ebit_estimate"]

        if gap_pct < threshold:
            st.error(f"**EBIT ALERT TRIGGERED**\n\n"
                     f"Revenue deviation {gap_pct:.1f}% < threshold {threshold}%\n\n"
                     f"Est. EBIT: {fmt(ebit, disp_ccy)}")
        else:
            st.warning(f"Revenue below budget ({gap_pct:.1f}%) but within threshold ({threshold}%)")

        billing_errs = [a for a in anomalies if a.category == "BILLING_ERROR"]
        if billing_errs and alert_billing:
            st.error(f"**BILLING ERROR ALERT** — {len(billing_errs)} item(s) flagged")
        missing = [a for a in anomalies if a.category == "MISSING_DATA"]
        if missing and alert_missing:
            st.warning(f"**MISSING DATA ALERT** — {len(missing)} item(s) uncharged")

    st.divider()
    st.subheader("Preview & Send Alert Email")
    if st.button("Generate & Simulate Alert Email", type="primary"):
        body = send_alert_email(anomalies, summary, disp_ccy)
        st.code(body, language="text")
        st.success(f"Alert email simulated → {', '.join(recipients)} "
                   "(configure SMTP to send for real)")

    st.subheader("Alert History (Simulated)")
    hist = pd.DataFrame([
        {"Time": "2026-06-05 09:15", "Level": "WARNING",  "Trigger": "Memory screening data missing", "Status": "Open"},
        {"Time": "2026-06-16 11:30", "Level": "WARNING",  "Trigger": "Temp labour 50% over budget",   "Status": "Resolved"},
        {"Time": "2026-07-01 08:00", "Level": "CRITICAL", "Trigger": "Monthly revenue -75.9% vs budget","Status": "Resolved"},
        {"Time": "2026-07-03 10:20", "Level": "WARNING",  "Trigger": "2 LPN null-value billing errors","Status": "Open"},
    ])
    st.dataframe(hist, width="stretch")


# ── AI Copilot ────────────────────────────────────────────────────────────────
def xfusion_copilot():
    st.title("AI Financial Copilot")
    st.caption("Ask in English or Chinese — AI answers from PLCM and Billing data")

    st.subheader("Quick Questions")
    quick = [
        ("Top anomalies this month?",          "top abnormalities"),
        ("Which contracts need attention?",     "which customers"),
        ("What data did AI infer?",             "missing info"),
        ("What is the root cause?",             "root cause"),
        ("What is the business impact?",        "business impact"),
        ("What actions should management take?","actions"),
    ]
    cols = st.columns(3)
    for i, (label, _) in enumerate(quick):
        with cols[i % 3]:
            if st.button(label, key=f"qk_{i}"):
                st.session_state["_pending_q"] = label

    st.divider()

    if "_pending_q" in st.session_state and st.session_state._pending_q:
        q = st.session_state._pending_q
        ans = get_copilot_response(q)
        st.session_state.chat_history.append(("user", q))
        st.session_state.chat_history.append(("assistant", ans))
        st.session_state._pending_q = ""

    for role, msg in st.session_state.chat_history[-12:]:
        st.chat_message(role).markdown(msg)

    user_input = st.chat_input("Ask a question, e.g. Why is June revenue so low?")
    if user_input:
        ans = get_copilot_response(user_input)
        st.session_state.chat_history.append(("user", user_input))
        st.session_state.chat_history.append(("assistant", ans))
        st.chat_message("user").markdown(user_input)
        st.chat_message("assistant").markdown(ans)
