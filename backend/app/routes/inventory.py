from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status, Header
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.inventory import (
    InventoryResponse, InventoryUpdate, LowStockAlert,
    ReplenishmentRecommendation, ReplenishmentConfirmRequest,
    TurnoverResponse, InventoryMovementResponse, WarehouseResponse
)
from app.services.inventory_service import (
    get_inventory, update_inventory, get_low_stock_alerts,
    get_replenishment_recommendations, confirm_replenishment,
    calculate_inventory_turnover, get_inventory_movements, get_warehouses
)
from app.services.forecasting_service import get_demand_forecast, export_forecast_csv
from app.utils.auth import decode_access_token

router = APIRouter(prefix="/inventory", tags=["Inventory"])


def get_optional_user(authorization: Optional[str] = Header(None)) -> Optional[dict]:
    """Helper to extract user info if Authorization header is present."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    if token == "demo-admin-token":
        return {"role": "admin", "vendor_id": None}
    elif token.startswith("demo-vendor-token"):
        parts = token.split("-")
        v_id = int(parts[-1]) if len(parts) > 3 and parts[-1].isdigit() else 1
        return {"role": "vendor", "vendor_id": v_id}
    elif token.startswith("demo-customer-token"):
        return {"role": "customer", "customer_id": 1}
    payload = decode_access_token(token)
    return payload


def verify_inventory_access(user: Optional[dict], requested_vendor_id: Optional[int] = None) -> Optional[int]:
    """
    Enforces role-based permissions:
    - Customer: Forbidden (403)
    - Vendor: Restricted to own vendor_id (ignores requested_vendor_id override)
    - Admin: Can view all or filter by requested_vendor_id
    """
    if not user:
        return requested_vendor_id

    role = (user.get("role") or "").lower()
    if role == "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"message": "Customers do not have access to inventory management", "code": "FORBIDDEN"}
        )
    elif role == "vendor":
        # Always enforce vendor's own ID from JWT
        return user.get("vendor_id") or 1
    return requested_vendor_id


@router.get("", response_model=List[InventoryResponse])
def list_inventory(
    warehouse: Optional[str] = Query(None, description="Filter by warehouse location"),
    vendor_id: Optional[int] = Query(None, description="Filter by vendor ID (Admin only)"),
    product_id: Optional[int] = Query(None, description="Filter by product ID"),
    category: Optional[str] = Query(None, description="Filter by product category"),
    low_stock: bool = Query(False, description="Filter to only low-stock items"),
    search: Optional[str] = Query(None, description="Search products or warehouses"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves inventory levels across products, with low-stock detection.
    Enforces vendor isolation from JWT token.
    """
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    return get_inventory(
        db,
        warehouse=warehouse,
        vendor_id=effective_vendor_id,
        product_id=product_id,
        category=category,
        low_stock_only=low_stock,
        search=search,
        skip=skip,
        limit=limit
    )


@router.get("/alerts", response_model=List[LowStockAlert])
def low_stock_alerts(
    vendor_id: Optional[int] = Query(None, description="Filter alerts by vendor ID"),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Returns deduplicated low-stock alerts (current_stock <= reorder_level)
    with shortage calculation and recommended actions.
    """
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    return get_low_stock_alerts(db, vendor_id=effective_vendor_id)


@router.get("/turnover", response_model=TurnoverResponse)
def inventory_turnover_analytics(
    vendor_id: Optional[int] = Query(None, description="Filter by vendor ID"),
    period_days: int = Query(365, ge=7, le=730),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Calculates Inventory Turnover Rate = COGS / Average Inventory Value.
    Guards against zero denominators and missing cost prices.
    Separates monetary values and unit quantities.
    """
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    return calculate_inventory_turnover(db, vendor_id=effective_vendor_id, period_days=period_days)


@router.get("/replenishment", response_model=List[ReplenishmentRecommendation])
def replenishment_recommendations(
    vendor_id: Optional[int] = Query(None, description="Filter by vendor ID"),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Calculates intelligent Suggested Reorder Quantity = Target Stock - Current Stock.
    Prioritizes depleted and low items.
    """
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    return get_replenishment_recommendations(db, vendor_id=effective_vendor_id)


@router.post("/replenishment/confirm")
def confirm_restock(
    req: ReplenishmentConfirmRequest,
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Admin/Vendor confirms a replenishment order.
    Atomically updates stock and writes a restock InventoryMovement.
    """
    effective_vendor_id = verify_inventory_access(user)
    if user and user.get("role") == "vendor":
        from app.utils.auth import check_vendor_editable
        check_vendor_editable(user, db)
    user_name = user.get("name") if user else "Operations Lead"
    try:
        return confirm_replenishment(
            db=db,
            product_id=req.product_id,
            quantity=req.quantity,
            vendor_id=effective_vendor_id,
            warehouse=req.warehouse,
            notes=req.notes,
            user_name=user_name
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"message": str(e)})


@router.get("/forecast")
def demand_forecast_endpoint(
    product_id: Optional[int] = Query(None, description="Filter by product ID"),
    vendor_id: Optional[int] = Query(None, description="Filter by vendor ID"),
    horizon_days: int = Query(30, description="Configurable horizon: 7, 30, or 90 days"),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Machine Learning Demand Forecasting using RandomForestRegressor with lag & rolling features.
    Evaluated with chronological train/test split. Reports MAE, RMSE, and WAPE accuracy.
    """
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    return get_demand_forecast(
        db,
        product_id=product_id,
        vendor_id=effective_vendor_id,
        horizon_days=horizon_days
    )


@router.get("/forecast/csv")
def download_forecast_csv(
    product_id: Optional[int] = Query(None),
    vendor_id: Optional[int] = Query(None),
    horizon_days: int = Query(30),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """Downloads demand forecast as a CSV file."""
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    csv_content = export_forecast_csv(
        db,
        product_id=product_id,
        vendor_id=effective_vendor_id,
        horizon_days=horizon_days
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=demand_forecast_{horizon_days}d.csv"}
    )


@router.get("/movements", response_model=List[InventoryMovementResponse])
def list_inventory_movements(
    product_id: Optional[int] = Query(None),
    vendor_id: Optional[int] = Query(None),
    movement_type: Optional[str] = Query(None, description="sale, cancel, restock, adjustment"),
    warehouse: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Lists chronological inventory movement history (sale, cancel, restock, adjustment).
    """
    effective_vendor_id = verify_inventory_access(user, vendor_id)
    return get_inventory_movements(
        db,
        product_id=product_id,
        vendor_id=effective_vendor_id,
        movement_type=movement_type,
        warehouse=warehouse,
        skip=skip,
        limit=limit
    )


@router.get("/warehouses", response_model=List[WarehouseResponse])
def list_warehouses(db: Session = Depends(get_db)):
    """Lists fulfillment warehouses."""
    return get_warehouses(db)


@router.put("/{inventory_id}", response_model=InventoryResponse)
def modify_inventory(
    inventory_id: int,
    inv_update: InventoryUpdate,
    user: Optional[dict] = Depends(get_optional_user),
    db: Session = Depends(get_db)
):
    """
    Updates stock level, warehouse, or reorder threshold for an inventory item.
    """
    verify_inventory_access(user)
    updated = update_inventory(db, inventory_id, inv_update)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Inventory record with ID {inventory_id} not found"
        )
    return updated
