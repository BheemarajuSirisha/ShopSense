"""
ShopSense Executive Dashboard, Advanced BI & Admin Operations Portal.
Run with: streamlit run dashboard/executive_dashboard.py
Uses st.plotly_chart() for all Plotly visualizations and fetches live API metrics.
"""

import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, Tuple

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import (
    DOCKERFILE_PATH,
    DOCKER_COMPOSE_PATH,
    DOCS_DIR,
    LOCUST_STATS_PATH,
    PROJECT_NAME,
    PROJECT_VERSION,
)
from api.analytics_kpis import kpi_cache
from api.forecast_monitor import evaluate_forecast_model_health

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="ShopSense – Executive BI & Admin Portal",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def fetch_endpoint(path: str) -> Tuple[Any, str]:
    """Fetches JSON payload from FastAPI backend with cache fallback."""
    url = f"{API_BASE_URL}{path}"
    try:
        resp = requests.get(url, timeout=2.0)
        if resp.status_code == 200:
            return resp.json(), f"FastAPI ({API_BASE_URL})"
    except Exception:
        pass

    # Local in-memory fallback when Streamlit runs standalone
    kpi_cache.ensure_loaded()
    if path == "/executive":
        kpis = kpi_cache.kpis or {}
        return {
            "revenue": kpis.get("revenue", 0.0),
            "average_sales": kpis.get("average_sales", 0.0),
            "top_vendor": kpis.get("top_vendor", "N/A"),
            "top_vendor_revenue": kpis.get("top_vendor_revenue", 0.0),
            "transaction_count": kpis.get("transaction_count", 0),
            "response_time_ms": kpi_cache.compute_time_ms,
        }, "In-Memory Cache Fallback"
    if path == "/sales/vendors":
        return kpi_cache.vendor_performance, "In-Memory Cache Fallback"
    if path == "/sales/trends":
        return kpi_cache.sales_trend, "In-Memory Cache Fallback"
    if path.startswith("/sales/top-products"):
        return kpi_cache.top_products, "In-Memory Cache Fallback"
    if path == "/admin/model-health":
        return evaluate_forecast_model_health(), "Direct Validator"
    return None, "Unavailable"


def read_locust_report() -> Dict[str, Any]:
    """Reads reports/locust_stats.csv directly if present; never fabricates pass status."""
    if not LOCUST_STATS_PATH.exists():
        return {"available": False, "status": "Not Run Yet"}
    try:
        df = pd.read_csv(LOCUST_STATS_PATH)
        agg = df[df["Name"].astype(str).str.strip() == "Aggregated"]
        row = agg.iloc[0] if not agg.empty else df.iloc[-1]
        p95_cols = [c for c in df.columns if "95%" in str(c)]
        p95_val = float(row[p95_cols[0]]) if p95_cols else None
        return {
            "available": True,
            "status": "Measured",
            "request_count": int(row.get("Request Count", 0)),
            "failure_count": int(row.get("Failure Count", 0)),
            "p95_ms": p95_val,
            "requests_per_sec": round(float(row.get("Requests/s", 0.0)), 2),
        }
    except Exception as exc:
        return {"available": False, "status": f"Error: {exc}"}


# -------------------------------------------------------------
# Sidebar Navigation
# -------------------------------------------------------------
st.sidebar.title("ShopSense Executive BI")
st.sidebar.caption(f"{PROJECT_NAME} v{PROJECT_VERSION}")

page = st.sidebar.radio(
    "Select Portal View",
    [
        "📊 Executive KPI Dashboard",
        "📈 Advanced BI Analytics",
        "🛡️ Admin & Operations Portal",
    ],
)

if st.sidebar.button("🔄 Refresh Telemetry"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.caption(f"Last synced: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


# =============================================================
# PAGE 1: EXECUTIVE KPI DASHBOARD
# =============================================================
if page == "📊 Executive KPI Dashboard":
    st.title("📊 Executive Marketplace KPI Dashboard")
    st.markdown("Real-time vectorized metrics served from the cached marketplace transaction dataset.")

    exec_data, src = fetch_endpoint("/executive")
    st.caption(f"Data Source: `{src}`")

    if not exec_data:
        st.error("Executive KPI endpoint unavailable.")
    else:
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Revenue", f"${exec_data.get('revenue', 0.0):,.2f}")
        col2.metric("Average Sales / Order", f"${exec_data.get('average_sales', 0.0):,.2f}")
        col3.metric("Top Vendor", str(exec_data.get("top_vendor", "N/A")))
        col4.metric("Transactions Processed", f"{int(exec_data.get('transaction_count', 0)):,}")

        st.markdown("---")
        vendors, _ = fetch_endpoint("/sales/vendors")
        if vendors:
            df_v = pd.DataFrame(vendors).head(10)
            fig_exec = px.bar(
                df_v,
                x="vendor",
                y="total_revenue",
                color="revenue_share_pct",
                title="Top 10 Vendors by Gross Revenue",
                labels={"vendor": "Vendor Partner", "total_revenue": "Revenue ($)", "revenue_share_pct": "Share (%)"},
                color_continuous_scale="Teal",
            )
            fig_exec.update_layout(xaxis_tickangle=-25, template="plotly_white")
            st.plotly_chart(fig_exec, use_container_width=True)


# =============================================================
# PAGE 2: ADVANCED BI ANALYTICS
# =============================================================
elif page == "📈 Advanced BI Analytics":
    st.title("📈 Advanced Business Intelligence Analytics")
    st.markdown("Interactive vendor performance, temporal sales trajectories, and top-performing SKUs.")

    vendors, v_src = fetch_endpoint("/sales/vendors")
    trends, _ = fetch_endpoint("/sales/trends")
    top_prods, _ = fetch_endpoint("/sales/top-products?limit=10")

    st.caption(f"Data Source: `{v_src}`")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Vendor Revenue Performance")
        if vendors:
            df_vendors = pd.DataFrame(vendors)
            fig_vendors = px.bar(
                df_vendors,
                x="vendor",
                y="total_revenue",
                text_auto=".2s",
                title="Revenue Distribution Across Marketplace Vendors",
                labels={"vendor": "Vendor", "total_revenue": "Total Revenue ($)"},
                color="total_revenue",
                color_continuous_scale="Blues",
            )
            fig_vendors.update_layout(xaxis_tickangle=-35, template="plotly_white")
            st.plotly_chart(fig_vendors, use_container_width=True)
        else:
            st.info("Vendor data unavailable.")

    with c2:
        st.subheader("Monthly Sales Trend")
        if trends:
            df_trends = pd.DataFrame(trends)
            fig_trend = px.area(
                df_trends,
                x="month",
                y="revenue",
                markers=True,
                title="Monthly Marketplace Revenue Trajectory",
                labels={"month": "Month", "revenue": "Revenue ($)"},
            )
            fig_trend.update_layout(template="plotly_white")
            st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.info("Sales trend data unavailable.")

    st.markdown("---")
    st.subheader("Top Performing Products")
    if top_prods:
        df_prods = pd.DataFrame(top_prods)
        fig_prods = px.bar(
            df_prods.sort_values("total_revenue", ascending=True),
            x="total_revenue",
            y="product_name",
            orientation="h",
            title="Top 10 Products by Revenue",
            labels={"total_revenue": "Total Revenue ($)", "product_name": "Product"},
            color="units_sold",
            color_continuous_scale="Viridis",
        )
        fig_prods.update_layout(template="plotly_white")
        st.plotly_chart(fig_prods, use_container_width=True)
        st.dataframe(df_prods, use_container_width=True, hide_index=True)
    else:
        st.info("Top product metrics unavailable.")


# =============================================================
# PAGE 3: ADMIN & OPERATIONS PORTAL
# =============================================================
elif page == "🛡️ Admin & Operations Portal":
    st.title("🛡️ Admin & System Monitoring Portal")
    st.markdown("Live health diagnostics, forecast MAE model monitor, dataset volume, and verification telemetry.")

    sys_status, src = fetch_endpoint("/system-status")
    model_health, _ = fetch_endpoint("/admin/model-health")
    locust_stats = read_locust_report()

    if sys_status is None:
        st.warning("FastAPI /system-status offline; displaying local file & validator telemetry.")
        kpi_cache.ensure_loaded()
        tx_count = int(kpi_cache.kpis.get("transaction_count", 0))
        overall = "offline_api"
        checks = {
            "api": {"healthy": False, "status": "API Offline (start uvicorn api.main:app)"},
            "docker": {"dockerfile_present": DOCKERFILE_PATH.exists(), "compose_present": DOCKER_COMPOSE_PATH.exists()},
            "swagger": {"enabled": False},
            "docs": {"present_count": len(list(DOCS_DIR.glob("*.md"))) if DOCS_DIR.exists() else 0},
        }
    else:
        overall = sys_status.get("overall_status", "unknown")
        checks = sys_status.get("checks", {})
        tx_count = int(checks.get("dataset_100k", {}).get("transaction_count", 0))

    # Top Operational Summary Cards
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("System Status", str(overall).upper())
    mae_val = model_health.get("mae") if model_health else None
    k2.metric(
        "Forecast MAE (Units)",
        f"{mae_val:.2f}" if mae_val is not None else "N/A",
        delta=model_health.get("model_status", "Unknown") if model_health else None,
    )
    k3.metric("Transaction Count", f"{tx_count:,}")
    if locust_stats.get("available"):
        k4.metric(
            "Load Test p95 Latency",
            f"{locust_stats.get('p95_ms')} ms",
            delta=f"{locust_stats.get('request_count'):,} reqs | {locust_stats.get('failure_count')} fails",
        )
    else:
        k4.metric("Load Test Status", locust_stats.get("status", "Not Run Yet"))

    st.markdown("---")
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("Subsystem Health Checks")
        rows = []
        for name, info in checks.items():
            if isinstance(info, dict):
                rows.append({
                    "Component": name,
                    "Healthy": info.get("healthy", info.get("enabled", info.get("configured", False))),
                    "Status Detail": info.get("status", str(info)),
                })
        if rows:
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with c_right:
        st.subheader("Forecast Model Monitor & Infrastructure")
        if model_health:
            m_status = model_health.get("model_status", "Unknown")
            if m_status == "Model Healthy":
                st.success(f"Model Monitor: **{m_status}** (MAE={model_health.get('mae')} <= {model_health.get('threshold')})")
            else:
                st.error(f"Model Monitor: **{m_status}** (MAE={model_health.get('mae')} > {model_health.get('threshold')})")
            st.json(model_health)

        st.markdown("**Deployment & Documentation Status**")
        docker_info = checks.get("docker", {})
        swagger_info = checks.get("swagger", {})
        st.write(f"- **Dockerfile Present:** `{docker_info.get('dockerfile_present', DOCKERFILE_PATH.exists())}`")
        st.write(f"- **docker-compose.yml Present:** `{docker_info.get('compose_present', DOCKER_COMPOSE_PATH.exists())}`")
        st.write(f"- **Swagger UI (`/docs`):** `{'Enabled' if swagger_info.get('enabled') else 'API Offline / Unknown'}`")

        st.markdown("**Load Test Telemetry (`reports/locust_stats.csv`)**")
        if locust_stats.get("available"):
            st.json(locust_stats)
        else:
            st.info(
                "No measured Locust run found yet or run manually with: "
                "`locust -f tests/load_test/locustfile_m4.py --headless -u 500 -r 25 -t 60s --host http://127.0.0.1:8000 --csv reports/locust`"
            )

