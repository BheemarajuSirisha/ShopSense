from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from api.cache import data_cache
from api.schemas import (
    RevenueResponse,
    VendorPerformanceItem,
    BenchmarkResponse,
    MonthlyRevenueItem,
    TopProductItem,
    CategoryRevenueItem,
    SalesOverviewPoint,
    RecentActivityItem,
)

router = APIRouter(prefix="/analytics", tags=["Revenue & Vendor Analytics"])


@router.get("/revenue", response_model=RevenueResponse)
def get_revenue_analytics():
    """
    Returns platform-wide revenue analytics:
    - Total Gross Merchandise Value (GMV)
    - Total completed orders
    - Average Order Value (AOV)
    - Monthly revenue trend with month-over-month growth %
    - Overall platform growth rate
    """
    data_cache.ensure_loaded()
    summary = data_cache.revenue_summary
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Analytics cache is not initialized."
        )

    return RevenueResponse(
        total_revenue=summary["total_revenue"],
        total_orders=summary["total_orders"],
        average_order_value=summary["average_order_value"],
        overall_growth_pct=summary["overall_growth_pct"],
        monthly_trend=[
            MonthlyRevenueItem(**item) for item in summary["monthly_trend"]
        ],
        total_units_sold=summary.get("total_units_sold", 0),
        active_vendors_count=summary.get("active_vendors_count", 0),
        total_products_count=summary.get("total_products_count", 0),
        low_stock_items_count=summary.get("low_stock_items_count", 0),
        revenue_growth_pct=summary.get("revenue_growth_pct", 0.0),
        orders_growth_pct=summary.get("orders_growth_pct", 0.0),
        vendors_growth_pct=summary.get("vendors_growth_pct", 0.0),
        products_growth_pct=summary.get("products_growth_pct", 0.0),
    )


@router.get("/vendor-performance", response_model=List[VendorPerformanceItem])
def get_vendor_performance():
    """
    Returns vendor performance metrics:
    - Vendor ID and name
    - Total revenue generated
    - Order counts and AOV
    - Market share percentage
    - Ranked in descending order of revenue
    """
    data_cache.ensure_loaded()
    items = data_cache.vendor_performance
    if items is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vendor performance data is not available."
        )

    return [VendorPerformanceItem(**v) for v in items]


@router.get("/benchmark", response_model=BenchmarkResponse)
def get_marketplace_benchmarks():
    """
    Returns marketplace benchmarking data:
    - Marketplace average revenue
    - Marketplace total revenue
    - Comparison for each vendor vs marketplace average
    - Revenue ratio and difference from average
    - Percentile rank (0 to 100) across all vendors
    - Performance status (outperforming, average, lagging)
    """
    data_cache.ensure_loaded()
    b_data = data_cache.benchmarks
    if not b_data:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Benchmark cache is not initialized."
        )

    return BenchmarkResponse(**b_data)


@router.get("/top-product", response_model=List[TopProductItem])
def get_top_products(limit: int = Query(5, ge=1, le=50)):
    """
    Returns top-performing products ranked by total revenue.
    """
    data_cache.ensure_loaded()
    return [TopProductItem(**p) for p in data_cache.top_products[:limit]]


@router.get("/product-revenue", response_model=List[TopProductItem])
def get_product_revenue():
    """
    Returns full product revenue performance matrix for all products:
    - Product ID, Name, Category
    - Vendor Partner Name
    - Unit Price, Units Sold, Gross Revenue
    """
    data_cache.ensure_loaded()
    return [TopProductItem(**p) for p in data_cache.top_products]


@router.get("/category-revenue", response_model=List[CategoryRevenueItem])
def get_category_revenue():
    """
    Returns revenue aggregated by category with share percentage.
    """
    data_cache.ensure_loaded()
    return [CategoryRevenueItem(**c) for c in data_cache.category_revenue]


@router.get("/sales-overview", response_model=List[SalesOverviewPoint])
def get_sales_overview(period: str = Query("30d", description="Period: 7d, 30d, or 6m")):
    """
    Returns timeline sales overview data points for the dashboard area chart.
    """
    data_cache.ensure_loaded()
    points = data_cache.get_sales_overview(period=period)
    return [SalesOverviewPoint(**pt) for pt in points]


@router.get("/recent-activity", response_model=List[RecentActivityItem])
def get_recent_activity(limit: int = Query(6, ge=1, le=50)):
    """
    Returns recent marketplace activities timeline.
    """
    data_cache.ensure_loaded()
    acts = data_cache.get_recent_activity(limit=limit)
    return [RecentActivityItem(**a) for a in acts]


@router.get("/vendor-revenue")
def get_vendor_revenue_breakdown():
    """
    Returns revenue generated by each vendor with percentage share.
    """
    data_cache.ensure_loaded()
    return [
        {
            "vendor_id": v["vendor_id"],
            "business_name": v["vendor_name"],
            "category": "Marketplace Vendor",
            "status": "active",
            "total_revenue": v["revenue"],
            "orders_count": v["orders"],
            "share_percentage": v["market_share_pct"]
        }
        for v in data_cache.vendor_performance
    ]


@router.get("/monthly-trend")
def get_monthly_trend_breakdown():
    """
    Returns aggregated monthly sales trend.
    """
    data_cache.ensure_loaded()
    trend = data_cache.revenue_summary.get("monthly_trend", [])
    return [
        {
            "month_key": m["month"],
            "month_label": m["month"],
            "revenue": m["revenue"],
            "orders": m["order_count"],
            "units": m.get("units", m["order_count"] * 2),
        }
        for m in trend
    ]

