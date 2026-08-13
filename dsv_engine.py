"""
DSV AI Financial Intelligence — Data Engine (English edition)
Sheet/column names that must match the Excel workbook are kept in Chinese.
All user-visible strings (findings, actions, copilot, email) are in English.
"""
import warnings; warnings.filterwarnings("ignore")
import sys, os as _os
sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import openpyxl, pandas as pd, numpy as np
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
from typing import List, Dict
from portfolio import cny_to, fmt

# ── Paths ──────────────────────────────────────────────────────────────────────
_HERE       = Path(__file__).parent
_XLSX_NAME  = "XFusion AI Calculation (Rev A) June.xlsx"
# Look in the app folder first, then the parent folder, so the workbook is found
# regardless of which directory it sits in.
def _find_billing_file() -> Path:
    for _cand in (_HERE / _XLSX_NAME, _HERE.parent / _XLSX_NAME):
        if _cand.exists():
            return _cand
    # Fall back to app-folder path (error message will show the expected location)
    return _HERE / _XLSX_NAME
BILLING_FILE  = _find_billing_file()
BILLING_MONTH = "2026-06"

BUDGET_ANNUAL_REV   = 21_921_604.18
BUDGET_ANNUAL_EBIT  = 1_946_232.35
BUDGET_MONTHLY_REV  = BUDGET_ANNUAL_REV  / 12
BUDGET_MONTHLY_EBIT = BUDGET_ANNUAL_EBIT / 12
TAX_RATE = 0.06

# Excel charge-item names (must match workbook values) → English display labels
_ITEM_EN: Dict[str, str] = {
    "仓租(成品)":                 "Storage Rent (Finished Goods)",
    "仓租(原材料)":            "Storage Rent (Raw Materials)",
    "入库操作费（原材料仓）": "Inbound Handling (Raw Materials)",
    "入库操作费（转仓）":             "Inbound Handling (Transfer)",
    "出库操作费（原材料仓）": "Outbound Handling (Raw Materials)",
    "出库操作费（成品仓）":       "Outbound Handling (Finished Goods)",
    "原材料出库（报废）":             "RM Outbound - Scrap",
    "原材料出库（逆向）":             "RM Outbound - Returns",
    "内存筛选":                    "Memory Screening (VAS)",
    "栈板利旧":                    "Pallet Recycling (VAS)",
    "临时用工":                    "Temporary Labour",
}
def _en(zh: str) -> str:
    return _ITEM_EN.get(str(zh).strip(), str(zh))

# ── Rate card (English keys) ───────────────────────────────────────────────────
RATE_CARD: Dict[str, dict] = {
    "Storage Rent (Finished Goods)":       {"rate": 40.0,  "unit": "CNY/sqm", "type": "fixed",    "fixed_qty": 4096},
    "Storage Rent (Raw Materials)":        {"rate": 40.0,  "unit": "CNY/sqm", "type": "fixed",    "fixed_qty": 3990},
    "Inbound Handling (Raw Materials)":    {"rate": 9.0,   "unit": "CNY/LPN", "type": "variable"},
    "Inbound Handling (Transfer)":         {"rate": 9.0,   "unit": "CNY/LPN", "type": "variable"},
    "Outbound Handling (Raw Materials)":   {"rate": 15.2,  "unit": "CNY/LPN", "type": "variable"},
    "Outbound Handling (Finished Goods)":  {"rate": 24.2,  "unit": "CNY/CBM", "type": "variable"},
    "RM Outbound - Scrap":                 {"rate": 60.0,  "unit": "CNY/CBM", "type": "variable"},
    "RM Outbound - Returns":               {"rate": 60.0,  "unit": "CNY/CBM", "type": "variable"},
    "Memory Screening (VAS)":              {"rate": 0.68,  "unit": "CNY/pcs", "type": "variable"},
    "Pallet Recycling (VAS)":              {"rate": 3.5,   "unit": "CNY/pcs", "type": "variable"},
    "Temporary Labour":                    {"rate": 32.0,  "unit": "CNY/hr",  "type": "variable"},
}

BUDGET_MONTHLY_QTY: Dict[str, float] = {
    "Inbound Handling (Raw Materials)":   2204.67,
    "Inbound Handling (Transfer)":        2204.67,
    "Outbound Handling (Raw Materials)":  2604.81,
    "Outbound Handling (Finished Goods)": 7921.13,
    "RM Outbound - Scrap":                  40.13,
    "RM Outbound - Returns":               192.35,
    "Memory Screening (VAS)":            30000.0,
    "Pallet Recycling (VAS)":             1000.0,
    "Temporary Labour":                    323.0,
}

# ── Data classes ──────────────────────────────────────────────────────────────
@dataclass
class AnomalyFlag:
    item: str
    severity: str    # CRITICAL / WARNING / INFO
    category: str    # BILLING_ERROR / QTY_SHORTFALL / MISSING_DATA / COST_OVERRUN
    finding: str
    root_cause: str
    impact_cny: float
    action: List[str]

@dataclass
class BillingLine:
    item: str
    actual_qty: float
    unit: str
    rate: float
    actual_amount: float
    expected_qty: float
    expected_amount: float
    delta_pct: float
    anomaly_note: str


# ── Loaders ───────────────────────────────────────────────────────────────────
@lru_cache(maxsize=1)
def _wb(path: Path):
    return openpyxl.load_workbook(path, data_only=True)


def load_billing_invoice() -> pd.DataFrame:
    """Read monthly invoice sheet; translate charge items to English."""
    ws   = _wb(BILLING_FILE)["月度账单"]
    rows = list(ws.iter_rows(values_only=True))
    # Chinese skip tokens for summary rows
    SKIP = ("合计", "税额（6%）", "价税合计")
    data = []
    for row in rows[3:]:
        if row[0] and row[0] not in SKIP:
            data.append({
                "charge_item": _en(row[1]) if row[1] else "",
                "qty":         row[2],
                "uom":         row[3],
                "unit_price":  row[4],
                "amount":      row[5],
                "prev_amount": row[6],
                "mom_delta":   row[7],
                "alert_hint":  row[8],
                "remark":      row[9],
            })
    df = pd.DataFrame(data).dropna(subset=["charge_item"])
    df = df[df["charge_item"] != "报价条目"].reset_index(drop=True)
    for c in ["qty", "unit_price", "amount", "prev_amount", "mom_delta"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    return df


def load_billing_anomalies() -> pd.DataFrame:
    """Read the billing-exception sheet."""
    ws   = _wb(BILLING_FILE)["计费异常"]
    rows = list(ws.iter_rows(values_only=True))
    data = []
    for row in rows[4:]:
        s = str(row[0] or "")
        if any(s.startswith(p) for p in ("1_","2_","3_","4_","5_","6_","7_")):
            data.append({
                "source_sheet":     row[0], "row_no":    row[1],
                "doc_no":           row[2], "date":      row[3],
                "direction":        row[4], "uom":       row[5],
                "lpn_cbm":          row[6], "exception": row[7],
            })
    return pd.DataFrame(data)


def load_temp_labor() -> pd.DataFrame:
    """Read the temporary labour timesheet."""
    ws   = _wb(BILLING_FILE)["7_临时工时明细"]
    rows = list(ws.iter_rows(values_only=True))
    data = [{"id": r[0], "name": r[1], "hours": r[4], "reason": r[5], "date": r[6]}
            for r in rows[1:] if r[0] is not None]
    df = pd.DataFrame(data)
    df["hours"] = pd.to_numeric(df["hours"], errors="coerce").fillna(0)
    df["date"]  = pd.to_datetime(df["date"],  errors="coerce")
    return df


def load_return_orders() -> pd.DataFrame:
    """Read the finished-goods return-order log."""
    ws   = _wb(BILLING_FILE)["8_成品仓回退订单"]
    rows = list(ws.iter_rows(values_only=True))
    data = [{"seq": r[0], "date": r[1], "order_no": r[2],
             "boxes": r[3], "cbm": r[4], "reason": r[5]}
            for r in rows[1:] if r[0] is not None]
    df = pd.DataFrame(data)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["cbm"]  = pd.to_numeric(df["cbm"],   errors="coerce").fillna(0)
    return df


# ── Billing Reconciliation Engine ─────────────────────────────────────────────
def reconcile_billing(invoice: pd.DataFrame) -> List[BillingLine]:
    """Compare actual invoice vs budget QTY and rate card; flag discrepancies."""
    lines = []
    for _, row in invoice.iterrows():
        item        = str(row["charge_item"])
        actual_qty  = float(row["qty"]   or 0)
        actual_rate = float(row["unit_price"] or 0)
        actual_amt  = float(row["amount"] or 0)

        rc           = RATE_CARD.get(item, {})
        expected_rate = rc.get("rate", actual_rate)

        if rc.get("type") == "fixed":
            expected_qty = rc.get("fixed_qty", actual_qty)
            expected_amt = expected_qty * expected_rate
        elif item in BUDGET_MONTHLY_QTY:
            expected_qty = BUDGET_MONTHLY_QTY[item]
            expected_amt = expected_qty * expected_rate
        else:
            expected_qty = actual_qty
            expected_amt = actual_amt

        delta_pct = ((actual_amt - expected_amt) / abs(expected_amt)
                     if expected_amt != 0 else 0.0)

        notes = []
        hint  = str(row.get("alert_hint", "") or "")
        if "免租" in hint:
            notes.append("⚠️ Rent waived this month — revenue not collected")
        elif "计费异常" in hint:
            notes.append("🔴 Billing exception: unchargeable records detected")
        elif "环比异常" in hint:
            notes.append("🟡 MoM variance exceeds threshold")
        elif actual_qty == 0 and item not in ("Memory Screening (VAS)",
                                               "Pallet Recycling (VAS)",
                                               "RM Outbound - Scrap"):
            notes.append("⚠️ Zero volume — data not provided, potential revenue leakage")

        if expected_qty and expected_qty > 0 and actual_qty < expected_qty * 0.7:
            pct = (1 - actual_qty / expected_qty) * 100
            notes.append(f"📉 Volume {pct:.0f}% below budget")

        if actual_rate > 0 and actual_rate < expected_rate * 0.95:
            notes.append(f"💰 Executed rate ¥{actual_rate} < contract rate ¥{expected_rate}")

        lines.append(BillingLine(
            item=item, actual_qty=actual_qty, unit=str(row.get("uom", "")),
            rate=actual_rate, actual_amount=actual_amt,
            expected_qty=expected_qty, expected_amount=expected_amt,
            delta_pct=delta_pct,
            anomaly_note=" | ".join(notes) if notes else "✅ Normal",
        ))
    return lines


# ── Anomaly Detection Engine ──────────────────────────────────────────────────
def detect_anomalies(invoice: pd.DataFrame, lines: List[BillingLine],
                     anomaly_df: pd.DataFrame) -> List[AnomalyFlag]:
    flags: List[AnomalyFlag] = []
    actual_total = float(invoice["amount"].sum())
    rent_waived  = 163_840 + 159_600
    revenue_gap  = actual_total - BUDGET_MONTHLY_REV
    gap_pct      = revenue_gap / BUDGET_MONTHLY_REV if BUDGET_MONTHLY_REV else 0

    # 1 — Revenue vs budget
    flags.append(AnomalyFlag(
        item="Monthly Revenue vs Budget",
        severity="CRITICAL" if gap_pct < -0.3 else "WARNING",
        category="QTY_SHORTFALL",
        finding=(f"Actual revenue CNY {actual_total:,.0f} vs budget "
                 f"CNY {BUDGET_MONTHLY_REV:,.0f} — gap CNY {abs(revenue_gap):,.0f} "
                 f"({gap_pct*100:.1f}%)"),
        root_cause=(
            "Driver 1: Storage rent fully waived in June per contract (CNY 323,440 not collected).\n"
            "Driver 2: Memory Screening / Pallet Recycling data not submitted by client — zero-charged.\n"
            "Driver 3: Transfer inbound 4,281 LPN manually entered without WMS verification."
        ),
        impact_cny=abs(revenue_gap),
        action=[
            "[Immediate] Confirm rent-waiver clause — is June the only waived month?",
            "[This week] Request Memory Screening & Pallet Recycling operation records from XFusion",
            "[This week] Cross-check 4,281 transfer LPNs against WMS transfer documents",
            "[30 days] Revise Cost Model budget to reflect actual contract rent schedule",
        ],
    ))

    # 2 — Rent waiver
    flags.append(AnomalyFlag(
        item="Storage Rent Revenue — June Waiver",
        severity="WARNING",
        category="BILLING_ERROR",
        finding=(f"FG + RM storage rent CNY {rent_waived:,.0f} not collected this month "
                 f"({rent_waived/BUDGET_MONTHLY_REV*100:.1f}% of monthly budget)"),
        root_cause=(
            "Contract stipulates June 2026 rent-free period. Fixed costs (labour, facility) "
            "continue to accrue with no revenue to offset them this month."
        ),
        impact_cny=rent_waived,
        action=[
            "[Immediate] Flag as contract waiver in PLCM report — not a revenue loss",
            "[This month] Confirm July rent resumes at CNY 40/sqm",
            "[Contract] Exclude waived months from budget baseline in future Cost Models",
        ],
    ))

    # 3 — Transfer LPN manual entry
    flags.append(AnomalyFlag(
        item="Inbound Handling (Transfer) — Manual Entry Risk",
        severity="WARNING",
        category="BILLING_ERROR",
        finding="4,281 transfer LPNs (CNY 38,529) were manually entered — not auto-extracted from WMS",
        root_cause=(
            "Transfer operations currently have no dedicated WMS module. "
            "The transfer volume is 7.2× the normal inbound volume (598 LPN), "
            "which is statistically anomalous and warrants verification."
        ),
        impact_cny=38_529,
        action=[
            "[Immediate] Pull WMS transfer documents to verify 4,281 LPN count",
            "[This week] Check for double-counting with normal inbound entries",
            "[30 days] Request IT to build auto-extraction for transfer billing",
        ],
    ))

    # 4 — Temp labour high share
    temp_amt = float(invoice.loc[invoice["charge_item"] == "Temporary Labour", "amount"].sum())
    temp_pct = temp_amt / actual_total if actual_total else 0
    if temp_pct > 0.25:
        flags.append(AnomalyFlag(
            item="Temporary Labour — High Cost Share",
            severity="WARNING",
            category="COST_OVERRUN",
            finding=(f"Temp labour CNY {temp_amt:,.0f} = {temp_pct*100:.1f}% of total revenue "
                     f"(1,543.5 hrs vs budget {BUDGET_MONTHLY_QTY['Temporary Labour']:.0f} hrs)"),
            root_cause=(
                "Primary driver: Anji warehouse relocation (June 11) and transfer operations "
                "(June 15–16) — both non-recurring. These are potentially out-of-scope activities "
                "that should be billed back to the client."
            ),
            impact_cny=temp_amt - BUDGET_MONTHLY_QTY["Temporary Labour"] * 32,
            action=[
                "[Immediate] Confirm whether Anji warehouse move is within contract scope",
                "[This week] If out-of-scope, raise additional charge to XFusion",
                "[Contract renewal] Add monthly temp labour cap with client approval required above threshold",
            ],
        ))

    # 5 — WMS billing exceptions
    if len(anomaly_df):
        flags.append(AnomalyFlag(
            item=f"WMS Billing Exception — {len(anomaly_df)} Null LPN Record(s)",
            severity="WARNING",
            category="BILLING_ERROR",
            finding=(f"{len(anomaly_df)} inbound record(s) with empty LPN field, "
                     f"document {anomaly_df['doc_no'].iloc[0]} — excluded from billing"),
            root_cause=(
                "LPN not generated or failed to upload during WMS scanning. "
                "Records are system-flagged but excluded from the invoice, creating potential leakage."
            ),
            impact_cny=len(anomaly_df) * 9.0,
            action=[
                "[Immediate] Warehouse manager to verify IN260617000004WH71 — confirm actual LPN",
                "[This week] Resubmit corrected records for billing",
                "[System] Add mandatory LPN field validation at WMS inbound scan",
            ],
        ))

    # 6 — Zero-charged VAS items
    zero = invoice[(invoice["amount"] == 0) &
                   (invoice["charge_item"].isin(["Memory Screening (VAS)", "Pallet Recycling (VAS)"]))]
    if len(zero):
        flags.append(AnomalyFlag(
            item="VAS Items Not Charged — Data Not Provided",
            severity="INFO",
            category="MISSING_DATA",
            finding="Memory Screening and Pallet Recycling both zero — client has not submitted operation records",
            root_cause=(
                "XFusion has not provided the monthly VAS operation details to DSV. "
                "Per Cost Model, these two items contribute ~CNY 20,400/month. "
                "Sustained non-billing will erode contract profitability."
            ),
            impact_cny=30000 * 0.68 / 12 + 1000 * 3.5 / 12,
            action=[
                "[This week] Contact XFusion operations to request Memory Screening PCS count",
                "[Contract] Set a monthly data submission deadline in SLA",
                "[Long-term] Integrate with XFusion ERP for automatic VAS quantity feed",
            ],
        ))

    return flags


# ── Min Charge Gap Calculator ─────────────────────────────────────────────────
def calculate_min_charge_gaps(lines: List[BillingLine]) -> List[Dict]:
    gaps = []
    for bl in lines:
        if bl.expected_qty <= 0:
            continue
        shortfall = (bl.expected_qty - bl.actual_qty) / bl.expected_qty
        if shortfall <= 0.2:
            continue
        rc = RATE_CARD.get(bl.item, {})
        if rc.get("type") == "fixed":
            continue
        recommended_min   = bl.expected_qty * 0.7 * bl.rate
        revenue_protected = max(0, recommended_min - bl.actual_amount)
        gaps.append({
            "item":               bl.item,
            "budget_qty":         bl.expected_qty,
            "actual_qty":         bl.actual_qty,
            "shortfall_pct":      shortfall * 100,
            "current_revenue":    bl.actual_amount,
            "recommended_min":    recommended_min,
            "revenue_protected":  revenue_protected,
            "unit":               bl.unit,
        })
    return gaps


# ── Summary ───────────────────────────────────────────────────────────────────
def build_summary(invoice: pd.DataFrame, lines: List[BillingLine],
                  anomalies: List[AnomalyFlag]) -> Dict:
    actual_rev  = float(invoice["amount"].sum())
    rent_waived = 163_840 + 159_600
    ebit_est    = actual_rev * (BUDGET_ANNUAL_EBIT / BUDGET_ANNUAL_REV)
    return {
        "month":             BILLING_MONTH,
        "actual_revenue":    actual_rev,
        "tax":               actual_rev * TAX_RATE,
        "total_incl_tax":    actual_rev * (1 + TAX_RATE),
        "budget_monthly":    BUDGET_MONTHLY_REV,
        "budget_gap":        actual_rev - BUDGET_MONTHLY_REV,
        "budget_gap_pct":    (actual_rev - BUDGET_MONTHLY_REV) / BUDGET_MONTHLY_REV,
        "rent_waived":       rent_waived,
        "adj_revenue":       actual_rev + rent_waived,
        "ebit_estimate":     ebit_est,
        "critical_count":    sum(1 for a in anomalies if a.severity == "CRITICAL"),
        "warning_count":     sum(1 for a in anomalies if a.severity == "WARNING"),
        "total_risk_impact": sum(a.impact_cny for a in anomalies),
        "anomaly_count":     len(anomalies),
    }


# ── AI Copilot (mock — built-in answers from real data) ──────────────────────
_COPILOT_QA = {
    "top abnormalities": (
        "**Top 3 Anomalies This Month (by impact)**\n\n"
        "1. 🔴 **Storage Rent Waived** — CNY 323,440 not collected (53% of budget). "
        "Contract-stipulated June waiver — not a permanent loss, but must be flagged in PLCM.\n\n"
        "2. 🟡 **Transfer LPN Manual Entry** — 4,281 LPNs (CNY 38,529) entered manually "
        "without WMS verification. Volume is 7× normal inbound — requires cross-check.\n\n"
        "3. 🟡 **Temporary Labour Overrun** — 1,543.5 hrs (CNY 49,392) = 33.7% of actual "
        "revenue. Anji warehouse relocation may be out-of-scope — evaluate charge-back to client."
    ),
    "which customers": (
        "**Contract Requiring Attention: XFusion (Dongguan)**\n\n"
        "- Actual June revenue: CNY 146,487 vs budget CNY 608,933 → gap **-75.9%**\n"
        "- Main driver: June rent waiver (contract-agreed) + VAS data not submitted\n"
        "- July onwards: rent should resume at CNY 40/sqm — confirm with client\n\n"
        "If the gap persists in July without the rent waiver, escalate to contract health review."
    ),
    "missing info": (
        "**Data Inferred or Missing — AI Estimates**\n\n"
        "| Item | Status | AI Estimate | Confidence |\n"
        "|------|--------|-------------|------------|\n"
        "| Memory Screening PCS | ❌ Not provided | ~30,000 pcs/mo → CNY 20,400 | Medium |\n"
        "| Pallet Recycling PCS | ❌ Not provided | ~1,000 pcs/mo → CNY 3,500 | Medium |\n"
        "| Scrap outbound CBM   | ⚠️ Config gap  | ~40 CBM/mo → CNY 2,400 | Low |\n"
        "| LPN null values (×2) | ⚠️ Anomaly     | 1 LPN each @ CNY 9 = CNY 18 | High |\n\n"
        "*All estimates are based on Cost Model budget figures — confirm before invoicing.*"
    ),
    "root cause": (
        "**Root Cause Breakdown — June Revenue Gap CNY 462K**\n\n"
        "```\n"
        "Total gap vs budget:  CNY 462,446\n"
        "├─ Rent waiver         CNY 323,440  (70%)  → Contract clause, not a loss\n"
        "├─ VAS not charged     CNY  23,900  ( 5%)  → Missing data, recoverable\n"
        "├─ Temp labour overrun CNY  39,292  ( 8%)  → Cost overrun, evaluate charge-back\n"
        "└─ Volume below budget CNY  75,814  (16%)  → Business volume shortfall\n"
        "```\n\n"
        "**Cost Model issue:** Budget assumed 7,921 CBM/mo outbound (FG). "
        "Actual was 1,878 CBM — a 76% shortfall. Original volume forecast was overly optimistic."
    ),
    "business impact": (
        "**Potential Business Impact Assessment**\n\n"
        "| Scenario | Monthly | Annualised |\n"
        "|----------|---------|------------|\n"
        "| VAS items continue uncharged | -CNY 23,900 | -CNY 286,800 |\n"
        "| Transfer LPN error ±10%      | ±CNY 3,853  | ±CNY 46,236  |\n"
        "| Temp labour stays elevated   | -CNY 39,292 | -CNY 471,504 |\n"
        "| WMS null LPN not recovered   | -CNY 18     | -CNY 216     |\n\n"
        "**Worst-case annualised risk: CNY 804,756 (~DKK 85K)**\n"
        "This would erode 41% of the Cost Model EBIT of CNY 1,946,232."
    ),
    "actions": (
        "**Management Action Plan**\n\n"
        "**🔴 This Week**\n"
        "1. Verify 2× null-LPN records (IN260617000004WH71) and resubmit for billing\n"
        "2. Request Memory Screening & Pallet Recycling counts from XFusion operations\n"
        "3. Cross-check 4,281 transfer LPNs against WMS transfer documents\n\n"
        "**🟡 This Month**\n"
        "4. Confirm July storage rent resumes at CNY 40/sqm — update budget\n"
        "5. Assess whether Anji warehouse relocation is billable to XFusion\n"
        "6. Add rent-waiver note to PLCM report to avoid management misreading\n\n"
        "**📋 Contract Renewal**\n"
        "7. Add VAS data submission SLA (client provides counts by X of each month)\n"
        "8. Insert minimum charge clauses based on break-even volume thresholds\n"
        "9. Cap monthly temp labour; require client sign-off for overage"
    ),
}

def get_copilot_response(question: str) -> str:
    q = question.lower()
    if any(k in q for k in ["abnormal", "anomal", "top", "issue", "problem"]):
        return _COPILOT_QA["top abnormalities"]
    if any(k in q for k in ["customer", "contract", "client", "attention", "concern"]):
        return _COPILOT_QA["which customers"]
    if any(k in q for k in ["missing", "infer", "estimate", "unknown", "gap"]):
        return _COPILOT_QA["missing info"]
    if any(k in q for k in ["root cause", "why", "reason", "driver", "cause"]):
        return _COPILOT_QA["root cause"]
    if any(k in q for k in ["impact", "risk", "loss", "exposure"]):
        return _COPILOT_QA["business impact"]
    if any(k in q for k in ["action", "recommend", "next", "step", "do"]):
        return _COPILOT_QA["actions"]
    return (
        "I can answer the following questions:\n\n"
        "- **What are the top anomalies this month?**\n"
        "- **Which contracts need management attention?**\n"
        "- **What data did AI infer or estimate?**\n"
        "- **What is the root cause of the revenue gap?**\n"
        "- **What is the potential business impact?**\n"
        "- **What actions should management take?**\n\n"
        "Ask in English or Chinese — I will answer from the PLCM and Billing data."
    )


# ── Email Alert Simulator ─────────────────────────────────────────────────────
def send_alert_email(anomalies: List[AnomalyFlag], summary: Dict, disp_ccy: str = "CNY") -> str:
    critical = [a for a in anomalies if a.severity == "CRITICAL"]
    warning  = [a for a in anomalies if a.severity == "WARNING"]
    # NOTE: every segment below is joined with an explicit `+`. Without it,
    # Python silently concatenates adjacent string literals at parse time
    # *before* `*` is applied — e.g. "=" * 72 + "\n" "next literal" would
    # merge "\n" with "next literal" first, then multiply that whole merged
    # string by 72 instead of just the "=". (This is exactly what happened
    # here originally: the email preview repeated whole lines ~72 times.)
    body = (
        "=" * 72 + "\n" +
        "  DSV APAC Financial Intelligence — EARLY WARNING ALERT\n" +
        "=" * 72 + "\n" +
        f"  Project  : XFusion (Dongguan Dalingshan)\n" +
        f"  Period   : {summary['month']}\n" +
        f"  Generated: 2026-08-04  |  AI Financial Intelligence Platform\n" +
        "=" * 72 + "\n\n" +
        "SUMMARY\n" +
        f"  Actual Revenue   : {fmt(summary['actual_revenue'], disp_ccy):>16}\n" +
        f"  Budget Revenue   : {fmt(summary['budget_monthly'], disp_ccy):>16}\n" +
        f"  Gap              : {fmt(summary['budget_gap'], disp_ccy):>16}  ({summary['budget_gap_pct']*100:.1f}%)\n" +
        f"  Critical Alerts  : {summary['critical_count']}\n" +
        f"  Warning Alerts   : {summary['warning_count']}\n" +
        f"  Total Risk       : {fmt(summary['total_risk_impact'], disp_ccy):>16}\n\n"
    )
    if critical:
        body += "CRITICAL FINDINGS\n"
        for i, a in enumerate(critical, 1):
            body += (f"  [{i}] {a.item}\n"
                     f"      {a.finding}\n"
                     f"      Root cause: {a.root_cause.splitlines()[0]}\n"
                     f"      Impact: {fmt(a.impact_cny, disp_ccy)}\n"
                     f"      Action: {a.action[0]}\n\n")
    if warning:
        body += "WARNINGS\n"
        for i, a in enumerate(warning, 1):
            body += (f"  [{i}] {a.item}\n"
                     f"      {a.finding}\n"
                     f"      Impact: {fmt(a.impact_cny, disp_ccy)}\n"
                     f"      Action: {a.action[0]}\n\n")
    body += (
        "-" * 72 + "\n" +
        "  Dashboard: http://localhost:8501\n" +
        "  Recipients: Country Manager | Regional CFO | Operations Director\n" +
        "=" * 72 + "\n"
    )
    print(body)
    return body
