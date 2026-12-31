"""
Executive KPI router serving high-speed aggregated marketplace metrics
computed via vectorized pandas operations on cached 100K+ transactions.
"""

import time
from typing import Dict, Any
from fastapi import APIRouter
from api.analytics_kpis import kpi_cache
from api.logger import get_system_logger

router = APIRouter(tags=["Executive"])
logger = get_system_logger("shopsense.executive_routes")


@router.get("/executive")
def get_executive_summary() -> Dict[str, Any]:
    """
    Returns top-level executive KPIs from cached 100K+ transactions:
    - revenue: Total sales revenue
    - average_sales: Mean sale value per transaction
    - top_vendor: Highest-grossing vendor
    - transaction_count: Total cached records processed
    """
    t0 = time.perf_counter()
    kpi_cache.ensure_loaded()
    kpis = kpi_cache.kpis or {}
    response_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    logger.info(
        f"Served /executive in {response_ms}ms (rows={kpis.get('transaction_count', 0):,})"
    )

    return {
        "revenue": kpis.get("revenue", 0.0),
        "average_sales": kpis.get("average_sales", 0.0),
        "top_vendor": kpis.get("top_vendor", "N/A"),
        "top_vendor_revenue": kpis.get("top_vendor_revenue", 0.0),
        "transaction_count": kpis.get("transaction_count", 0),
        "response_time_ms": response_ms,
        "dataset": kpi_cache.dataset_path,
    }


@router.get("/executive/bi")
def get_executive_bi_bundle() -> Dict[str, Any]:
    """Returns combined executive KPIs and Advanced BI chart datasets."""
    kpi_cache.ensure_loaded()
    return {
        "kpis": kpi_cache.kpis,
        "vendor_performance": kpi_cache.vendor_performance,
        "sales_trend": kpi_cache.sales_trend,
        "top_products": kpi_cache.top_products,
    }

