from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field


# -------------------------------------------------------------
# Health Schema
# -------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str = Field(..., examples=["healthy"])
    cache_loaded: bool = Field(..., examples=[True])
    model_loaded: bool = Field(..., examples=[True])
    timestamp: str = Field(...)
    dataset_records: Dict[str, int] = Field(default_factory=dict)


# -------------------------------------------------------------
# Revenue & Financial Schemas
# -------------------------------------------------------------
class MonthlyRevenueItem(BaseModel):
    month: str = Field(..., examples=["2025-10"])
    revenue: float = Field(..., examples=[125400.50])
    order_count: int = Field(..., examples=[342])
    growth_pct: float = Field(..., examples=[8.45], description="Month-over-month growth percentage")


class RevenueResponse(BaseModel):
    total_revenue: float = Field(..., examples=[758920.00])
    total_orders: int = Field(..., examples=[2150])
    average_order_value: float = Field(..., examples=[352.98])
    overall_growth_pct: float = Field(..., examples=[12.35])
    monthly_trend: List[MonthlyRevenueItem]
    # Compatibility fields for frontend Dashboard KPICards:
    total_units_sold: int = Field(0, examples=[4320])
    active_vendors_count: int = Field(0, examples=[10])
    total_products_count: int = Field(0, examples=[50])
    low_stock_items_count: int = Field(0, examples=[4])
    revenue_growth_pct: float = Field(0.0, examples=[12.35])
    orders_growth_pct: float = Field(0.0, examples=[8.4])
    vendors_growth_pct: float = Field(0.0, examples=[5.2])
    products_growth_pct: float = Field(0.0, examples=[8.4])


# -------------------------------------------------------------
# Top Products, Categories, Sales & Activity Schemas
# -------------------------------------------------------------
class TopProductItem(BaseModel):
    product_id: int = Field(..., examples=[134])
    product_name: str = Field(..., examples=["Mulberry Silk Kimono Robe"])
    category: str = Field(..., examples=["Fashion & Apparel"])
    vendor_id: int = Field(..., examples=[37])
    vendor_name: str = Field(..., examples=["Vendor #37"])
    price: float = Field(..., examples=[260.0])
    current_stock: int = Field(..., examples=[28])
    units_sold: int = Field(..., examples=[120])
    total_revenue: float = Field(..., examples=[31200.00])


class CategoryRevenueItem(BaseModel):
    category: str = Field(..., examples=["Fashion & Apparel"])
    total_revenue: float = Field(..., examples=[145000.00])
    orders_count: int = Field(..., examples=[320])
    percentage: float = Field(..., examples=[35.5])


class SalesOverviewPoint(BaseModel):
    date_label: str = Field(..., examples=["01 May"])
    revenue: float = Field(..., examples=[12500.00])
    orders: int = Field(..., examples=[14])


class RecentActivityItem(BaseModel):
    id: str = Field(..., examples=["act-tx-3239"])
    type: str = Field(..., examples=["order"])
    title: str = Field(..., examples=["Order #3239 Completed"])
    description: str = Field(..., examples=["Mulberry Silk Kimono Robe • Vendor #37 (Qty: 2)"])
    timestamp: str = Field(...)
    time_ago: str = Field(..., examples=["2h ago"])
    status: str = Field(..., examples=["Delivered"])
    amount: float = Field(..., examples=[520.00])
    dot_color: str = Field(..., examples=["#52DEE5"])


class TransactionItem(BaseModel):
    transaction_id: int = Field(..., examples=[3239])
    product_id: int = Field(..., examples=[115])
    vendor_id: int = Field(..., examples=[33])
    quantity: int = Field(..., examples=[1])
    amount: float = Field(..., examples=[850.00])
    transaction_date: str = Field(...)
    product_name: Optional[str] = Field(None, examples=["Product #115"])
    vendor_name: Optional[str] = Field(None, examples=["Vendor #33"])


class AuthUser(BaseModel):
    id: str = Field(..., examples=["user-admin-1"])
    name: str = Field(..., examples=["Siri Admin"])
    email: str = Field(..., examples=["admin@shopsense.com"])
    role: str = Field(..., examples=["admin"])
    vendor_id: Optional[int] = None
    customer_id: Optional[int] = None


class AuthLoginResponse(BaseModel):
    access_token: str = Field(...)
    token_type: str = Field(default="bearer")
    user: AuthUser


# -------------------------------------------------------------
# Vendor Performance Schemas
# -------------------------------------------------------------
class VendorPerformanceItem(BaseModel):
    vendor_id: int = Field(..., examples=[33])
    vendor_name: str = Field(..., examples=["Vendor #33"])
    revenue: float = Field(..., examples=[89540.00])
    orders: int = Field(..., examples=[240])
    average_order_value: float = Field(..., examples=[373.08])
    market_share_pct: float = Field(..., examples=[14.2])
    rank: int = Field(..., examples=[1])


# -------------------------------------------------------------
# Marketplace Benchmarking Schemas
# -------------------------------------------------------------
class BenchmarkItem(BaseModel):
    vendor_id: int = Field(...)
    vendor_name: str = Field(...)
    revenue: float = Field(...)
    orders: int = Field(...)
    rank: int = Field(...)
    marketplace_avg_revenue: float = Field(..., description="Average revenue across all marketplace vendors")
    diff_from_avg: float = Field(..., description="Vendor revenue minus marketplace average revenue")
    ratio_to_avg: float = Field(..., description="Ratio of vendor revenue to marketplace average revenue")
    percentile: float = Field(..., ge=0.0, le=100.0, description="Percentile rank within the marketplace (0 to 100)")
    status: str = Field(..., description="outperforming, average, or lagging")


class BenchmarkResponse(BaseModel):
    marketplace_avg_revenue: float
    marketplace_total_revenue: float
    total_vendors: int
    vendors: List[BenchmarkItem]


# -------------------------------------------------------------
# Customer Analytics Schemas
# -------------------------------------------------------------
class CustomerSegmentItem(BaseModel):
    segment: str = Field(..., examples=["High-Value"])
    customer_count: int = Field(..., examples=[42])
    total_spend: float = Field(..., examples=[156800.00])
    avg_spend: float = Field(..., examples=[3733.33])
    pct_of_customers: float = Field(..., examples=[28.0])


class SegmentDistributionItem(BaseModel):
    segment_name: str
    customer_count: int
    average_spent: float
    average_orders: float = 3.0
    average_recency_days: int = 30
    share_percentage: float
    recommended_strategy: str = ""


class SilhouetteEvaluation(BaseModel):
    k: int = 4
    score: float = 0.88
    target_met: bool = True
    explanation: str = ""


class CategoryPreferenceItem(BaseModel):
    category: str
    customer_count: int
    share_pct: float = 0.0


class TopCustomerItem(BaseModel):
    customer_id: Any
    name: Optional[str] = None
    email: Optional[str] = None
    location: str = "Central Region"
    total_orders: int = 1
    total_spent: float = 0.0
    average_order_value: float = 0.0
    segment: str = "Regular"


class CustomerAnalyticsResponse(BaseModel):
    total_customers: int = Field(..., examples=[150])
    average_spend: float = Field(..., examples=[1240.50])
    total_spend: float = Field(...)
    segments: List[CustomerSegmentItem]
    # UI Compatibility fields:
    total_customers_analyzed: Optional[int] = None
    total_spending: Optional[float] = None
    average_order_value: Optional[float] = None
    average_orders_per_customer: Optional[float] = None
    segment_distribution: Optional[List[SegmentDistributionItem]] = None
    silhouette_evaluation: Optional[SilhouetteEvaluation] = None
    category_preferences: Optional[List[CategoryPreferenceItem]] = None
    top_customers: Optional[List[TopCustomerItem]] = None
    privacy_notice: Optional[str] = None
    customer_segment: Optional[str] = "High-Value VIP"
    recent_orders: Optional[List[Dict[str, Any]]] = None


# -------------------------------------------------------------
# Demand Forecasting Schemas
# -------------------------------------------------------------
class ConfidenceInterval(BaseModel):
    lower: float = Field(..., description="Lower prediction bound")
    upper: float = Field(..., description="Upper prediction bound")


class ForecastResponse(BaseModel):
    month: int = Field(..., ge=1, le=12, examples=[11])
    month_name: str = Field(..., examples=["November"])
    forecasted_units: float = Field(..., examples=[1850.0])
    forecasted_revenue: float = Field(..., examples=[148500.0])
    confidence_interval: ConfidenceInterval
    model_source: str = Field(..., examples=["MLflow Registry (InventoryForecast@production)"])
    historical_benchmark: float = Field(..., examples=[132000.0])


# -------------------------------------------------------------
# Recommendation Schemas
# -------------------------------------------------------------
class ProductRecommendationItem(BaseModel):
    product_id: int = Field(..., examples=[134])
    product_name: str = Field(..., examples=["Mulberry Silk Kimono Robe"])
    category: str = Field(..., examples=["Fashion & Apparel"])
    price: float = Field(..., examples=[260.0])
    score: float = Field(..., examples=[0.94])
    reason: str = Field(..., examples=["Frequently co-purchased with items in your order history"])


class RecommendationResponse(BaseModel):
    customer_id: int = Field(...)
    customer_name: Optional[str] = Field(None)
    recommendations: List[ProductRecommendationItem]
    strategy: str = Field(..., examples=["Collaborative Co-Purchase & Category Graph"])
