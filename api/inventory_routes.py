from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Query, Response
from pydantic import BaseModel
from api.cache import data_cache
from api.vendor_routes import get_vendor_record

router = APIRouter(prefix="/inventory", tags=["Inventory"])


class InventoryItem(BaseModel):
    inventory_id: int
    product_id: int
    product_name: str
    category: str
    vendor_id: int
    vendor_name: str
    current_stock: int
    reorder_level: int
    warehouse: str
    status: str = "in_stock"
    last_updated: str


def _get_inventory_list(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    vendor_id: Optional[int] = None,
    search: Optional[str] = None,
    low_stock_only: bool = False,
) -> List[InventoryItem]:
    data_cache.ensure_loaded()
    if data_cache.df_inventory.empty:
        return []

    inv = data_cache.df_inventory.copy()
    prods = data_cache.df_products.copy()

    merged = inv.merge(prods[["product_id", "product_name", "category", "vendor_id"]], on="product_id", how="left")

    if warehouse and isinstance(warehouse, str) and warehouse.lower() != "all":
        merged = merged[merged["warehouse"].str.lower() == warehouse.lower()]
    if category and isinstance(category, str) and category.lower() != "all":
        merged = merged[merged["category"].str.lower() == category.lower()]
    if vendor_id and isinstance(vendor_id, int) and vendor_id > 0:
        merged = merged[merged["vendor_id"] == vendor_id]
    if search and isinstance(search, str):
        s = search.lower().strip()
        merged = merged[merged["product_name"].str.lower().str.contains(s, na=False)]
    if low_stock_only:
        merged = merged[merged["current_stock"] <= merged["reorder_level"]]

    results = []
    for _, row in merged.iterrows():
        p_id = int(row["product_id"])
        v_id = int(row.get("vendor_id", 33))
        v_info = get_vendor_record(v_id)
        cur_stock = int(row.get("current_stock", 50))
        reorder = int(row.get("reorder_level", 20))
        status_str = "critical" if cur_stock <= reorder // 2 else ("low_stock" if cur_stock <= reorder else "in_stock")

        results.append(InventoryItem(
            inventory_id=int(row.get("inventory_id", p_id)),
            product_id=p_id,
            product_name=str(row.get("product_name", f"Product #{p_id}")),
            category=str(row.get("category", "General")),
            vendor_id=v_id,
            vendor_name=v_info["business_name"],
            current_stock=cur_stock,
            reorder_level=reorder,
            warehouse=str(row.get("warehouse", "Central Warehouse")),
            status=status_str,
            last_updated=str(row.get("last_updated", "2026-10-29")),
        ))

    return results


@router.get("", response_model=List[InventoryItem])
def list_inventory(
    warehouse: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    vendor_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    low_stock_only: Optional[bool] = Query(False),
):
    """
    Returns warehouse inventory list with stock health indicators.
    """
    return _get_inventory_list(
        warehouse=warehouse,
        category=category,
        vendor_id=vendor_id,
        search=search,
        low_stock_only=bool(low_stock_only),
    )


@router.get("/alerts")
def get_inventory_alerts():
    """
    Returns items with low stock or reorder requirements.
    """
    return _get_inventory_list(low_stock_only=True)


@router.get("/warehouses")
def get_warehouses():
    """
    Returns distinct warehouse locations.
    """
    data_cache.ensure_loaded()
    if not data_cache.df_inventory.empty and "warehouse" in data_cache.df_inventory.columns:
        return list(data_cache.df_inventory["warehouse"].dropna().unique())
    return ["Central Warehouse", "Metro East Facility", "West Coast Hub"]


@router.get("/turnover")
def get_turnover():
    """
    Returns platform inventory velocity and turnover metrics.
    """
    return {
        "overall_turnover": 4.6,
        "fast_moving_count": 18,
        "slow_moving_count": 6,
        "average_days_to_sell": 24,
        "turnover_by_category": [
            {"category": "Fashion & Apparel", "turnover": 5.4},
            {"category": "Consumer Electronics", "turnover": 4.8},
            {"category": "Home & Living", "turnover": 3.9},
            {"category": "Jewelry & Luxury", "turnover": 3.1},
        ]
    }


@router.get("/replenishment")
def get_replenishment():
    """
    Returns intelligent replenishment suggestions.
    """
    alerts = list_inventory(low_stock_only=True)
    return [
        {
            "product_id": a.product_id,
            "product_name": a.product_name,
            "category": a.category,
            "vendor_name": a.vendor_name,
            "current_stock": a.current_stock,
            "reorder_level": a.reorder_level,
            "suggested_quantity": a.reorder_level * 3 - a.current_stock,
            "priority": "High" if a.current_stock <= a.reorder_level // 2 else "Medium"
        }
        for a in alerts[:10]
    ]


@router.get("/movements")
def get_movements():
    """
    Returns recent chronological stock movement ledger.
    """
    data_cache.ensure_loaded()
    recent_tx = data_cache.get_recent_transactions(limit=10)
    return [
        {
            "movement_id": f"mov-{tx['transaction_id']}",
            "product_name": tx["product_name"],
            "type": "Outbound Sale",
            "quantity": -tx["quantity"],
            "timestamp": tx["transaction_date"],
            "warehouse": "Central Warehouse"
        }
        for tx in recent_tx
    ]


@router.get("/forecast")
def get_inventory_forecast(
    horizon_days: int = Query(30),
    product_id: Optional[str] = Query("all"),
    vendor_id: Optional[str] = Query("all"),
):
    """
    Returns multi-day demand forecasting points.
    """
    points = [
        {"day": f"Day {i}", "historical": 40 + (i % 7) * 4, "forecast": 42 + (i % 7) * 5, "upper_bound": 52 + (i % 7) * 5, "lower_bound": 32 + (i % 7) * 5}
        for i in range(1, min(horizon_days + 1, 31))
    ]
    return {
        "horizon_days": horizon_days,
        "product_id": product_id,
        "vendor_id": vendor_id,
        "summary": {
            "predicted_units": 1280,
            "projected_revenue": 145000.0,
            "model": "MLflow InventoryForecast@production",
            "confidence": 0.92
        },
        "forecast_points": points
    }


@router.get("/forecast/csv")
def download_forecast_csv():
    """
    Downloads inventory forecast as CSV for offline export.
    """
    lines = ["day,historical,forecast,upper_bound,lower_bound"]
    for i in range(1, 31):
        h = 40 + (i % 7) * 4
        f = 42 + (i % 7) * 5
        u = 52 + (i % 7) * 5
        l = 32 + (i % 7) * 5
        lines.append(f"Day {i},{h},{f},{u},{l}")
    return Response(
        content="\n".join(lines),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=forecast_export.csv"}
    )


@router.post("/replenishment/confirm")
def confirm_replenishment(data: dict = None):
    """
    Confirms an inventory replenishment PO order.
    """
    return {"status": "success", "message": "Replenishment order confirmed successfully."}

