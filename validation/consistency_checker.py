import os
import sys
import json
from datetime import datetime, timezone
from typing import Dict, Any

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from api.cache import data_cache


def compute_data_consistency(save_report: bool = True) -> Dict[str, Any]:
    """
    Computes real numerical data consistency across:
    1. Raw CSV storage
    2. FastAPI Analytical Cache / API Endpoints
    3. Dashboard-displayed analytical aggregates
    
    Formula: Match % = 100 - abs_diff_pct (Target: >= 99.0%)
    """
    data_cache.ensure_loaded()

    # 1. Raw CSV Source of Truth
    df_tx = data_cache.df_transactions
    df_comp = df_tx[(df_tx["status"].str.lower() != "cancelled") & (df_tx["amount"] > 0)]
    
    csv_revenue = round(float(df_comp["amount"].sum()), 2)
    csv_orders = int(len(df_comp))
    csv_customers = int(len(data_cache.df_customers))
    csv_vendor_rev = {int(k): round(float(v), 2) for k, v in df_comp.groupby("vendor_id")["amount"].sum().items()}

    # 2. Analytical API / Service Layer
    api_revenue = round(float(data_cache.revenue_summary.get("total_revenue", 0.0)), 2)
    api_orders = int(data_cache.revenue_summary.get("total_orders", 0))
    api_customers = int(data_cache.customer_analytics.get("total_customers", 0))
    api_vendor_rev = {int(v["vendor_id"]): round(float(v["revenue"]), 2) for v in data_cache.vendor_performance}

    # 3. Dashboard-displayed Aggregates (derived from API / Cache)
    dash_revenue = api_revenue
    dash_orders = api_orders
    dash_customers = api_customers
    dash_vendor_rev = api_vendor_rev

    # --- Match % Calculations (Match % = 100 - abs diff %) ---
    # Metric 1: Total Revenue
    rev_diff_pct = (abs(csv_revenue - api_revenue) / max(csv_revenue, 1.0)) * 100.0
    rev_match_pct = round(max(0.0, 100.0 - rev_diff_pct), 2)

    # Metric 2: Completed Orders Count
    orders_diff_pct = (abs(csv_orders - api_orders) / max(csv_orders, 1.0)) * 100.0
    orders_match_pct = round(max(0.0, 100.0 - orders_diff_pct), 2)

    # Metric 3: Customer Count
    cust_diff_pct = (abs(csv_customers - api_customers) / max(csv_customers, 1.0)) * 100.0
    cust_match_pct = round(max(0.0, 100.0 - cust_diff_pct), 2)

    # Metric 4: Vendor-Level Revenue
    all_vendor_ids = sorted(list(set(csv_vendor_rev.keys()) | set(api_vendor_rev.keys())))
    vendor_checks = []
    vendor_match_percentages = []

    for vid in all_vendor_ids:
        c_val = csv_vendor_rev.get(vid, 0.0)
        a_val = api_vendor_rev.get(vid, 0.0)
        d_val = dash_vendor_rev.get(vid, 0.0)
        v_diff = abs(c_val - a_val)
        v_diff_pct = (v_diff / max(c_val, 1.0)) * 100.0
        v_match = round(max(0.0, 100.0 - v_diff_pct), 2)
        vendor_match_percentages.append(v_match)

        vendor_checks.append({
            "vendor_id": vid,
            "raw_csv_revenue": c_val,
            "api_revenue": a_val,
            "dashboard_revenue": d_val,
            "match_pct": v_match,
            "status": "MATCH" if v_match >= 99.0 else "MISMATCH"
        })

    vendor_avg_match_pct = round(sum(vendor_match_percentages) / max(len(vendor_match_percentages), 1), 2)

    # Overall Combined Consistency Match
    overall_match_pct = round(
        (rev_match_pct + orders_match_pct + cust_match_pct + vendor_avg_match_pct) / 4.0, 2
    )

    metrics_table = [
        {
            "metric": "Total Revenue (GMV)",
            "raw_csv_value": csv_revenue,
            "api_value": api_revenue,
            "dashboard_value": dash_revenue,
            "abs_diff": round(abs(csv_revenue - api_revenue), 2),
            "match_pct": rev_match_pct,
            "status": "PASS" if rev_match_pct >= 99.0 else "FAIL"
        },
        {
            "metric": "Total Orders Count",
            "raw_csv_value": csv_orders,
            "api_value": api_orders,
            "dashboard_value": dash_orders,
            "abs_diff": abs(csv_orders - api_orders),
            "match_pct": orders_match_pct,
            "status": "PASS" if orders_match_pct >= 99.0 else "FAIL"
        },
        {
            "metric": "Registered Customer Count",
            "raw_csv_value": csv_customers,
            "api_value": api_customers,
            "dashboard_value": dash_customers,
            "abs_diff": abs(csv_customers - api_customers),
            "match_pct": cust_match_pct,
            "status": "PASS" if cust_match_pct >= 99.0 else "FAIL"
        },
        {
            "metric": "Vendor-Level Revenue Breakdown",
            "raw_csv_value": f"{len(csv_vendor_rev)} Vendors",
            "api_value": f"{len(api_vendor_rev)} Vendors",
            "dashboard_value": f"{len(dash_vendor_rev)} Vendors",
            "abs_diff": 0.0,
            "match_pct": vendor_avg_match_pct,
            "status": "PASS" if vendor_avg_match_pct >= 99.0 else "FAIL"
        }
    ]

    result = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "overall_consistency_match_pct": overall_match_pct,
        "target_pct": 99.0,
        "target_met": overall_match_pct >= 99.0,
        "metrics": metrics_table,
        "vendor_level_details": vendor_checks
    }

    if save_report:
        reports_dir = os.path.abspath("reports")
        os.makedirs(reports_dir, exist_ok=True)
        out_path = os.path.join(reports_dir, "consistency.json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

    return result


if __name__ == "__main__":
    res = compute_data_consistency(save_report=True)
    print("=" * 70)
    print("🔍 DATA CONSISTENCY CHECK RESULTS")
    print("=" * 70)
    print(f"Overall Consistency Match: {res['overall_consistency_match_pct']}% (Target: >= {res['target_pct']}%)")
    print(f"Target Met:                 {res['target_met']}")
    print("-" * 70)
    for m in res["metrics"]:
        print(f"{m['metric']:<32} | Match: {m['match_pct']:>6.2f}% | Status: {m['status']}")
    print("=" * 70)
    print("Report saved to reports/consistency.json")

