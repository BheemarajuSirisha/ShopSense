"""
Sales Analytics router providing vectorized KPI summaries, vendor performance,
monthly trends, and top products over the cached 100K+ transaction dataset.
"""

from typing import List, Dict, Any
from fastapi import APIRouter, Query
from api.analytics_kpis import kpi_cache
from api.logger import get_system_logger

router = APIRouter(prefix="/sales", tags=["Sales Analytics"])
logger = get_system_logger("shopsense.sales_routes")


@router.get("/summary")
def get_sales_summary() -> Dict[str, Any]:
    """Returns vectorized KPI summary over the cached transactions dataset."""
    kpi_cache.ensure_loaded()
    logger.info("Served /sales/summary from in-memory vectorized cache")
    return {
        **kpi_cache.kpis,
        "dataset_path": kpi_cache.dataset_path,
        "load_time_ms": kpi_cache.load_time_ms,
        "compute_time_ms": kpi_cache.compute_time_ms,
    }


@router.get("/vendors")
def get_sales_by_vendor() -> List[Dict[str, Any]]:
    """Returns vectorized revenue and order metrics grouped by vendor."""
    kpi_cache.ensure_loaded()
    return kpi_cache.vendor_performance


@router.get("/trends")
def get_sales_trends() -> List[Dict[str, Any]]:
    """Returns vectorized monthly sales revenue trajectory."""
    kpi_cache.ensure_loaded()
    return kpi_cache.sales_trend


@router.get("/top-products")
def get_sales_top_products(limit: int = Query(10, ge=1, le=50)) -> List[Dict[str, Any]]:
    """Returns top products ranked by total revenue."""
    kpi_cache.ensure_loaded()
    return kpi_cache.top_products[:limit]

