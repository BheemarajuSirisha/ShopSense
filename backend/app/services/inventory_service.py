from typing import List, Optional, Dict, Any
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_, text
from app.models.inventory import Inventory
from app.models.product import Product
from app.models.vendor import Vendor
from app.models.warehouse import Warehouse
from app.models.inventory_movement import InventoryMovement
from app.models.transaction import Transaction
from app.schemas.inventory import (
    InventoryUpdate, InventoryResponse, InventoryMovementResponse,
    TurnoverResponse, ProductTurnoverItem, LowStockAlert, ReplenishmentRecommendation
)
from app.utils.helpers import utc_now


def get_inventory(
    db: Session,
    warehouse: Optional[str] = None,
    vendor_id: Optional[int] = None,
    product_id: Optional[int] = None,
    category: Optional[str] = None,
    low_stock_only: bool = False,
    search: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """
    Fetches inventory records with product & vendor metadata, cost price, and status.
    Supports filtering by warehouse, vendor, product, category, and text search.
    """
    query = (
        select(
            Inventory,
            Product.product_name,
            Product.category,
            Product.subcategory,
            Product.price,
            Product.cost_price,
            Product.availability,
            Product.status,
            Product.vendor_id,
            Vendor.business_name.label("vendor_name"),
        )
        .join(Product, Inventory.product_id == Product.product_id)
        .join(Vendor, Product.vendor_id == Vendor.vendor_id)
    )

    if vendor_id:
        query = query.where(Product.vendor_id == vendor_id)

    if product_id:
        query = query.where(Inventory.product_id == product_id)

    if category and category != "all":
        query = query.where(func.lower(Product.category) == category.strip().lower())

    if warehouse and warehouse != "all":
        query = query.where(func.lower(Inventory.warehouse) == warehouse.strip().lower())

    if low_stock_only:
        query = query.where(Inventory.current_stock <= Inventory.reorder_level)

    if search:
        search_pattern = f"%{search.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Product.product_name).like(search_pattern),
                func.lower(Vendor.business_name).like(search_pattern),
                func.lower(Inventory.warehouse).like(search_pattern)
            )
        )

    query = query.order_by(Inventory.current_stock.asc(), Product.product_id.asc()).offset(skip).limit(limit)
    rows = db.execute(query).all()

    results = []
    for inv, prod_name, cat, subcat, price, cost_price, avail, prod_status, v_id, vendor_name in rows:
        is_low = inv.current_stock <= inv.reorder_level
        cp = float(cost_price) if (cost_price is not None and cost_price > 0) else round(float(price) * 0.60, 2)
        results.append({
            "inventory_id": inv.inventory_id,
            "product_id": inv.product_id,
            "product_name": prod_name,
            "category": cat,
            "subcategory": subcat or "Standard",
            "price": float(price),
            "cost_price": cp,
            "vendor_id": v_id,
            "vendor_name": vendor_name,
            "current_stock": inv.current_stock,
            "warehouse": inv.warehouse,
            "reorder_level": inv.reorder_level,
            "availability": avail or ("out_of_stock" if inv.current_stock <= 0 else ("low_stock" if is_low else "in_stock")),
            "status": prod_status or "active",
            "last_updated": inv.last_updated or utc_now(),
            "is_low_stock": is_low,
        })

    return results


def update_inventory(
    db: Session, inventory_id: int, inv_update: InventoryUpdate
) -> Optional[Dict[str, Any]]:
    """
    Updates inventory stock, warehouse, or reorder level,
    and synchronizes Product.stock and Product.availability.
    """
    stmt = select(Inventory).where(Inventory.inventory_id == inventory_id)
    inv = db.execute(stmt).scalars().first()
    if not inv:
        return None

    data = inv_update.model_dump(exclude_unset=True)
    prev_stock = inv.current_stock

    if "current_stock" in data and data["current_stock"] is not None:
        new_stock = max(0, int(data["current_stock"]))
        inv.current_stock = new_stock
        inv.last_updated = utc_now()

        # Sync product stock & availability
        prod = db.execute(select(Product).where(Product.product_id == inv.product_id)).scalars().first()
        if prod:
            prod.stock = new_stock
            if new_stock <= 0:
                prod.availability = "out_of_stock"
            elif new_stock <= inv.reorder_level:
                prod.availability = "low_stock"
            else:
                prod.availability = "in_stock"

        # Record adjustment movement
        diff = new_stock - prev_stock
        if diff != 0:
            m_type = "restock" if diff > 0 else "adjustment"
            movement = InventoryMovement(
                inventory_id=inv.inventory_id,
                product_id=inv.product_id,
                movement_type=m_type,
                quantity=abs(diff),
                previous_stock=prev_stock,
                new_stock=new_stock,
                warehouse=inv.warehouse,
                reason="Manual inventory adjustment",
                created_by="Operations Lead",
                timestamp=utc_now(),
                is_synthetic=False
            )
            db.add(movement)

    if "warehouse" in data and data["warehouse"]:
        inv.warehouse = data["warehouse"].strip()

    if "reorder_level" in data and data["reorder_level"] is not None:
        inv.reorder_level = int(data["reorder_level"])

    db.commit()
    db.refresh(inv)

    # Fetch updated details
    prod_stmt = (
        select(Product.product_name, Product.category, Product.subcategory, Product.price, Product.cost_price, Product.availability, Product.status, Product.vendor_id, Vendor.business_name)
        .join(Vendor, Product.vendor_id == Vendor.vendor_id)
        .where(Product.product_id == inv.product_id)
    )
    prod_row = db.execute(prod_stmt).first()
    prod_name, cat, subcat, price, cost_price, avail, prod_status, vendor_id, vendor_name = prod_row if prod_row else ("", "", "", 0.0, 0.0, "in_stock", "active", 0, "")

    return {
        "inventory_id": inv.inventory_id,
        "product_id": inv.product_id,
        "product_name": prod_name,
        "category": cat,
        "subcategory": subcat or "Standard",
        "price": float(price),
        "cost_price": float(cost_price or (price * 0.60)),
        "vendor_id": vendor_id,
        "vendor_name": vendor_name,
        "current_stock": inv.current_stock,
        "warehouse": inv.warehouse,
        "reorder_level": inv.reorder_level,
        "availability": avail,
        "status": prod_status,
        "last_updated": inv.last_updated or utc_now(),
        "is_low_stock": inv.current_stock <= inv.reorder_level,
    }


def record_inventory_movement(
    db: Session,
    product_id: int,
    movement_type: str,
    quantity: int,
    warehouse: Optional[str] = None,
    reference_id: Optional[str] = None,
    reason: Optional[str] = None,
    created_by: Optional[str] = "System",
) -> Dict[str, Any]:
    """
    Synchronizes stock with order placement, cancellation, restock, or adjustment.
    PREVENTS NEGATIVE STOCK under concurrent requests using atomic row condition.
    """
    if quantity <= 0:
        raise ValueError("Movement quantity must be greater than zero")

    # Fetch inventory with row lock (with_for_update)
    inv = db.execute(
        select(Inventory).where(Inventory.product_id == product_id).with_for_update()
    ).scalar_one_or_none()

    if not inv:
        # Create inventory if product exists
        prod = db.execute(select(Product).where(Product.product_id == product_id)).scalar_one_or_none()
        if not prod:
            raise ValueError(f"Product ID {product_id} not found")
        inv = Inventory(
            product_id=product_id,
            current_stock=prod.stock,
            warehouse=warehouse or "Central Hub Warehouse",
            reorder_level=15
        )
        db.add(inv)
        db.flush()

    previous_stock = inv.current_stock
    target_warehouse = warehouse or inv.warehouse

    try:
        if movement_type == "sale":
            if inv.current_stock < quantity:
                db.rollback()
                raise ValueError(
                    f"Insufficient stock for product ID {product_id}. "
                    f"Requested: {quantity}, Available: {inv.current_stock}"
                )
            new_stock = inv.current_stock - quantity
        elif movement_type == "cancel":
            new_stock = inv.current_stock + quantity
        elif movement_type in ("restock", "adjustment"):
            new_stock = inv.current_stock + quantity
        else:
            db.rollback()
            raise ValueError(f"Unknown movement type: {movement_type}")
    except Exception:
        db.rollback()
        raise

    inv.current_stock = new_stock
    inv.warehouse = target_warehouse
    inv.last_updated = utc_now()

    # Sync product stock & availability
    prod = db.execute(select(Product).where(Product.product_id == product_id)).scalar_one_or_none()
    if prod:
        prod.stock = new_stock
        if new_stock <= 0:
            prod.availability = "out_of_stock"
        elif new_stock <= inv.reorder_level:
            prod.availability = "low_stock"
        else:
            prod.availability = "in_stock"

    # Insert movement record
    movement = InventoryMovement(
        inventory_id=inv.inventory_id,
        product_id=product_id,
        movement_type=movement_type,
        quantity=quantity,
        previous_stock=previous_stock,
        new_stock=new_stock,
        warehouse=target_warehouse,
        reference_id=reference_id,
        reason=reason,
        created_by=created_by,
        timestamp=utc_now(),
        is_synthetic=False
    )
    db.add(movement)
    db.commit()
    db.refresh(movement)

    return {
        "movement_id": movement.movement_id,
        "inventory_id": inv.inventory_id,
        "product_id": product_id,
        "product_name": prod.product_name if prod else "",
        "movement_type": movement_type,
        "quantity": quantity,
        "previous_stock": previous_stock,
        "new_stock": new_stock,
        "warehouse": target_warehouse,
        "reference_id": reference_id,
        "reason": reason,
        "created_by": created_by,
        "timestamp": movement.timestamp,
    }


def get_inventory_movements(
    db: Session,
    product_id: Optional[int] = None,
    vendor_id: Optional[int] = None,
    movement_type: Optional[str] = None,
    warehouse: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """
    Retrieves chronological inventory movements joined with Product metadata.
    """
    query = (
        select(InventoryMovement, Product.product_name)
        .join(Product, InventoryMovement.product_id == Product.product_id)
    )

    if product_id:
        query = query.where(InventoryMovement.product_id == product_id)

    if vendor_id:
        query = query.where(Product.vendor_id == vendor_id)

    if movement_type and movement_type != "all":
        query = query.where(func.lower(InventoryMovement.movement_type) == movement_type.strip().lower())

    if warehouse and warehouse != "all":
        query = query.where(func.lower(InventoryMovement.warehouse) == warehouse.strip().lower())

    query = query.order_by(InventoryMovement.timestamp.desc(), InventoryMovement.movement_id.desc()).offset(skip).limit(limit)
    rows = db.execute(query).all()

    results = []
    for m, prod_name in rows:
        results.append({
            "movement_id": m.movement_id,
            "inventory_id": m.inventory_id,
            "product_id": m.product_id,
            "product_name": prod_name,
            "movement_type": m.movement_type,
            "quantity": m.quantity,
            "previous_stock": m.previous_stock,
            "new_stock": m.new_stock,
            "warehouse": m.warehouse,
            "reference_id": m.reference_id,
            "reason": m.reason,
            "created_by": m.created_by,
            "timestamp": m.timestamp,
        })
    return results


def calculate_inventory_turnover(db: Session, vendor_id: Optional[int] = None, period_days: int = 365) -> Dict[str, Any]:
    """
    Calculates Inventory Turnover Rate = COGS / Average Inventory Value.
    Guards against zero denominators and missing cost prices.
    Separates monetary values ($) and unit quantities clearly.
    """
    now = utc_now()
    since_date = now - timedelta(days=period_days)

    # 1. Fetch products & inventory
    prod_query = (
        select(Product, Inventory.current_stock, Inventory.warehouse)
        .join(Inventory, Product.product_id == Inventory.product_id)
    )
    if vendor_id:
        prod_query = prod_query.where(Product.vendor_id == vendor_id)

    prod_rows = db.execute(prod_query).all()

    total_inventory_value = 0.0
    total_units_in_stock = 0
    product_metrics = {}

    for prod, curr_stock, wh in prod_rows:
        cost = float(prod.cost_price) if (prod.cost_price is not None and prod.cost_price > 0) else round(float(prod.price) * 0.60, 2)
        stock_units = max(0, curr_stock or 0)
        inv_val = round(stock_units * cost, 2)

        total_inventory_value += inv_val
        total_units_in_stock += stock_units

        product_metrics[prod.product_id] = {
            "product_id": prod.product_id,
            "product_name": prod.product_name,
            "category": prod.category,
            "price": float(prod.price),
            "cost_price": cost,
            "current_stock": stock_units,
            "inventory_value": inv_val,
            "units_sold": 0,
            "cogs": 0.0,
            "turnover_rate": 0.0,
        }

    # 2. Fetch sales from Transactions over period
    txn_query = (
        select(
            Transaction.product_id,
            func.sum(Transaction.quantity).label("units_sold")
        )
        .where(
            Transaction.status == "completed",
            Transaction.transaction_date >= since_date
        )
        .group_by(Transaction.product_id)
    )
    if vendor_id:
        txn_query = txn_query.where(Transaction.vendor_id == vendor_id)

    txn_rows = db.execute(txn_query).all()

    total_cogs = 0.0
    total_units_sold = 0

    for p_id, units in txn_rows:
        if p_id in product_metrics:
            u_sold = int(units or 0)
            cost = product_metrics[p_id]["cost_price"]
            p_cogs = round(u_sold * cost, 2)

            product_metrics[p_id]["units_sold"] = u_sold
            product_metrics[p_id]["cogs"] = p_cogs

            total_cogs += p_cogs
            total_units_sold += u_sold

            # Individual product turnover
            avg_inv = product_metrics[p_id]["inventory_value"]
            if avg_inv > 0:
                product_metrics[p_id]["turnover_rate"] = round(p_cogs / avg_inv, 2)
            else:
                product_metrics[p_id]["turnover_rate"] = round(float(u_sold), 2)

    # Global turnover calculation with zero-denominator guard
    avg_inventory_value = round(total_inventory_value, 2)
    turnover_rate = round(total_cogs / avg_inventory_value, 2) if avg_inventory_value > 0 else 0.0

    # Sort high vs low turnover
    all_items = list(product_metrics.values())
    sorted_by_turnover = sorted(all_items, key=lambda x: (x["turnover_rate"], x["cogs"]), reverse=True)

    high_turnover = sorted_by_turnover[:5]
    low_turnover = sorted(all_items, key=lambda x: (x["turnover_rate"], x["cogs"]))[:5]

    return {
        "turnover_rate": turnover_rate,
        "cogs": round(total_cogs, 2),
        "average_inventory_value": avg_inventory_value,
        "total_units_sold": total_units_sold,
        "total_units_in_stock": total_units_in_stock,
        "period_days": period_days,
        "high_turnover_products": high_turnover,
        "low_turnover_products": low_turnover,
    }


def get_low_stock_alerts(db: Session, vendor_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Returns deduplicated low-stock and out-of-stock items (current_stock <= reorder_level).
    Includes shortage calculation, status tag, and recommended action.
    """
    query = (
        select(
            Inventory,
            Product.product_name,
            Product.category,
            Product.vendor_id,
            Vendor.business_name.label("vendor_name"),
        )
        .join(Product, Inventory.product_id == Product.product_id)
        .join(Vendor, Product.vendor_id == Vendor.vendor_id)
        .where(Inventory.current_stock <= Inventory.reorder_level)
    )

    if vendor_id:
        query = query.where(Product.vendor_id == vendor_id)

    query = query.order_by(Inventory.current_stock.asc())
    rows = db.execute(query).all()

    alerts = []
    seen_products = set()

    for inv, prod_name, cat, v_id, vendor_name in rows:
        if inv.product_id in seen_products:
            continue
        seen_products.add(inv.product_id)

        shortage = max(0, (inv.reorder_level * 2) - inv.current_stock)
        if inv.current_stock <= 0:
            status_label = "Out of Stock"
            action = "Emergency Purchase Order Required"
        else:
            status_label = "Low Stock"
            action = "Place Routine Replenishment Order"

        alerts.append({
            "product_id": inv.product_id,
            "product_name": prod_name,
            "category": cat,
            "vendor_id": v_id,
            "vendor_name": vendor_name,
            "current_stock": inv.current_stock,
            "reorder_level": inv.reorder_level,
            "shortage": shortage,
            "status": status_label,
            "recommended_action": action,
        })

    return alerts


def get_replenishment_recommendations(db: Session, vendor_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """
    Computes intelligent replenishment recommendations:
    Suggested Reorder Quantity = Target Stock - Current Stock (never negative).
    Target Stock is based on reorder level, lead time (7 days), and recent daily velocity.
    """
    now = utc_now()
    thirty_days_ago = now - timedelta(days=30)

    # 1. 30-day sales velocity per product
    velocity_query = (
        select(
            Transaction.product_id,
            func.sum(Transaction.quantity).label("units_sold")
        )
        .where(
            Transaction.status == "completed",
            Transaction.transaction_date >= thirty_days_ago
        )
        .group_by(Transaction.product_id)
    )
    velocity_map = {p_id: int(u or 0) for p_id, u in db.execute(velocity_query).all()}

    # 2. Inventory query
    inv_query = (
        select(
            Inventory,
            Product.product_name,
            Product.category,
            Product.vendor_id,
            Vendor.business_name.label("vendor_name")
        )
        .join(Product, Inventory.product_id == Product.product_id)
        .join(Vendor, Product.vendor_id == Vendor.vendor_id)
    )
    if vendor_id:
        inv_query = inv_query.where(Product.vendor_id == vendor_id)

    inv_rows = db.execute(inv_query).all()
    recommendations = []

    lead_time_days = 7

    for inv, prod_name, cat, v_id, vendor_name in inv_rows:
        monthly_sales = velocity_map.get(inv.product_id, 0)
        daily_demand = round(monthly_sales / 30.0, 2)

        # Target stock = safety buffer + expected demand over lead time
        lead_time_demand = int(daily_demand * lead_time_days)
        target_stock = max(inv.reorder_level * 2, inv.reorder_level + lead_time_demand)

        # Suggested Reorder Quantity = Target Stock - Current Stock (never negative)
        suggested_qty = max(0, target_stock - inv.current_stock)

        # Only recommend if current_stock <= reorder_level or stock critically low
        if inv.current_stock <= inv.reorder_level or suggested_qty > 0:
            if inv.current_stock <= 0:
                priority = "High"
                reason = f"Stock is depleted (0 units). Daily demand is {daily_demand} units/day. Restock urgently to prevent lost sales."
            elif inv.current_stock <= inv.reorder_level // 2:
                priority = "High"
                reason = f"Stock ({inv.current_stock} units) is critically below half of reorder threshold ({inv.reorder_level})."
            elif inv.current_stock <= inv.reorder_level:
                priority = "Medium"
                reason = f"Current stock ({inv.current_stock} units) breached safety reorder level ({inv.reorder_level})."
            else:
                priority = "Low"
                reason = f"Stock is nearing threshold. Buffer replenishment recommended."

            recommendations.append({
                "product_id": inv.product_id,
                "product_name": prod_name,
                "category": cat,
                "vendor_id": v_id,
                "vendor_name": vendor_name,
                "current_stock": inv.current_stock,
                "reorder_level": inv.reorder_level,
                "target_stock": target_stock,
                "forecast_daily_demand": daily_demand,
                "suggested_quantity": suggested_qty,
                "priority": priority,
                "reason": reason,
            })

    # Sort High priority first, then highest suggested quantity
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    recommendations.sort(key=lambda x: (priority_order.get(x["priority"], 3), -x["suggested_quantity"]))
    return recommendations


def confirm_replenishment(
    db: Session,
    product_id: int,
    quantity: int,
    vendor_id: Optional[int] = None,
    warehouse: Optional[str] = None,
    notes: Optional[str] = None,
    user_name: Optional[str] = "Operator",
) -> Dict[str, Any]:
    """
    Confirms a replenishment order, atomically updating stock and logging an InventoryMovement.
    Validates vendor ownership if vendor_id is specified.
    """
    if quantity <= 0:
        raise ValueError("Replenishment quantity must be greater than zero")

    prod = db.execute(select(Product).where(Product.product_id == product_id)).scalar_one_or_none()
    if not prod:
        raise ValueError(f"Product ID {product_id} not found")

    if vendor_id and prod.vendor_id != vendor_id:
        raise ValueError("You do not have permission to replenish products from another vendor")

    movement = record_inventory_movement(
        db=db,
        product_id=product_id,
        movement_type="restock",
        quantity=quantity,
        warehouse=warehouse,
        reference_id=f"REPLENISH-CONFIRM-{int(datetime.now(timezone.utc).timestamp())}",
        reason=notes or f"Replenishment confirmed by {user_name}",
        created_by=user_name,
    )

    inv = db.execute(select(Inventory).where(Inventory.product_id == product_id)).scalar_one_or_none()
    return {
        "success": True,
        "message": f"Successfully replenished {quantity} units for '{prod.product_name}'",
        "product_id": product_id,
        "product_name": prod.product_name,
        "current_stock": inv.current_stock if inv else prod.stock,
        "movement": movement,
    }


def get_warehouses(db: Session) -> List[Dict[str, Any]]:
    """Returns list of active fulfillment warehouses."""
    warehouses = db.execute(select(Warehouse).where(Warehouse.is_active == True)).scalars().all()
    return [
        {
            "warehouse_id": w.warehouse_id,
            "warehouse_name": w.warehouse_name,
            "location": w.location,
            "capacity": w.capacity,
            "is_active": w.is_active,
            "created_at": w.created_at,
        }
        for w in warehouses
    ]


def get_low_stock_count(db: Session, vendor_id: Optional[int] = None) -> int:
    """Returns count of low-stock items."""
    stmt = (
        select(func.count(Inventory.inventory_id))
        .join(Product, Inventory.product_id == Product.product_id)
        .where(Inventory.current_stock <= Inventory.reorder_level)
    )
    if vendor_id:
        stmt = stmt.where(Product.vendor_id == vendor_id)
    return db.execute(stmt).scalar() or 0
