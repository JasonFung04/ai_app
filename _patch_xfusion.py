# Patch xfusion_pages.py: replace Chinese column names with English keys
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

code = open('xfusion_pages.py', encoding='utf-8').read()

replacements = [
    # ── invoice dataframe ──────────────────────────────────────────────────
    ('invoice["报价条目"]',   'invoice["charge_item"]'),
    ('invoice["本月金额"]',   'invoice["amount"]'),
    ('pie_df["本月金额"]',    'pie_df["amount"]'),
    ('values="本月金额"',     'values="amount"'),
    ('items   = invoice["报价条目"].tolist()',   'items   = invoice["charge_item"].tolist()'),
    ('amounts = invoice["本月金额"].astype(float).tolist()', 'amounts = invoice["amount"].astype(float).tolist()'),
    ('pie_df = invoice[invoice["本月金额"].astype(float) > 0].copy()',
     'pie_df = invoice[invoice["amount"].astype(float) > 0].copy()'),
    ('pie_df["本月金额"] = pie_df["本月金额"].astype(float)',
     'pie_df["amount"] = pie_df["amount"].astype(float)'),
    # ── temp labour ────────────────────────────────────────────────────────
    ('total_hrs = labor_df["工时数"].sum()',
     'total_hrs = labor_df["hours"].sum()'),
    ('rsn = labor_df.groupby("事由")["工时数"].sum().reset_index()',
     'rsn = labor_df.groupby("reason")["hours"].sum().reset_index()'),
    ('[\"编号\",\"姓名\",\"工时数\",\"事由\",\"日期\"]',
     '[\"id\",\"name\",\"hours\",\"reason\",\"date\"]'),
    ("['编号','姓名','工时数','事由','日期']",
     "['id','name','hours','reason','date']"),
    ('st.dataframe(labor_df[["编号","姓名","工时数","事由","日期"]].head(20)',
     'st.dataframe(labor_df[["id","name","hours","reason","date"]].head(20)'),
    # ── return orders ──────────────────────────────────────────────────────
    ('total_cbm = returns_df["回退体积"].sum()',
     'total_cbm = returns_df["cbm"].sum()'),
    ('returns_df["Category"] = returns_df["回退原因"].apply(cat_reason)',
     'returns_df["Category"] = returns_df["reason"].apply(cat_reason)'),
    ('"序号","日期","回退XO号","回退箱数","回退体积","原因类别"',
     '"seq","date","order_no","boxes","cbm","Category"'),
    # ── anomaly df rename → already English from engine, just drop rename call ──
    ('anomaly_df.rename(columns={\n            "来源工作表": "Source Sheet", "来源行": "Row",\n            "单据号": "Document No.", "业务日期": "Date",\n            "方向状态": "Direction", "计费单位": "UOM",\n            "LPN_CBM": "LPN/CBM", "异常原因": "Exception Reason",\n        })',
     'anomaly_df'),
    # ── budget qty key ─────────────────────────────────────────────────────
    ('BUDGET_MONTHLY_QTY["临时用工"]', 'BUDGET_MONTHLY_QTY["Temporary Labour"]'),
    # ── return reason Chinese keywords (keep detection, fix column ref) ────
    ('if "空运" in r: return "Air freight SOP unclear"',
     'if "空运" in r or "air" in r.lower(): return "Air freight SOP unclear"'),
    ('if "地址" in r or "城市" in r: return "Wrong delivery address"',
     'if "地址" in r or "城市" in r or "address" in r.lower(): return "Wrong delivery address"'),
    ('if "渠道" in r or "交易主体" in r: return "Customer-side change"',
     'if "渠道" in r or "交易主体" in r or "change" in r.lower(): return "Customer-side change"'),
    ('if "拆分" in r: return "Order split request"',
     'if "拆分" in r or "split" in r.lower(): return "Order split request"'),
    # ── CNY symbol display ─────────────────────────────────────────────────
    ('f"¥{total_hrs*32:,.0f}"',  'f"CNY {total_hrs*32:,.0f}"'),
    ('f"¥{total_cbm*24.2:,.0f}"','f"CNY {total_cbm*24.2:,.0f}"'),
    # ── rate card type field (engine now uses "variable" not "浮动") ────────
    ('if info["type"] == "浮动"', 'if info["type"] == "variable"'),
    ('rc.get("type") == "浮动"',  'rc.get("type") == "variable"'),
]

changed = 0
for old, new in replacements:
    if old in code:
        code = code.replace(old, new)
        changed += 1
    else:
        print(f"  MISS: {repr(old[:60])}")

open('xfusion_pages.py', 'w', encoding='utf-8').write(code)
print(f"Done — {changed}/{len(replacements)} replacements applied")
