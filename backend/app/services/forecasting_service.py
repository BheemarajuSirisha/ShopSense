from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.models.transaction import Transaction
from app.models.product import Product
from app.ml.forecasting import train_and_forecast_demand, generate_forecast_csv


def get_demand_forecast(
    db: Session,
    product_id: Optional[int] = None,
    vendor_id: Optional[int] = None,
    horizon_days: int = 30,
) -> Dict[str, Any]:
    """
    Fetches completed historical sales from PostgreSQL, trains ML demand model,
    and returns forecast curve and evaluation metrics.
    """
    query = (
        select(
            func.date(Transaction.transaction_date).label("date"),
            func.sum(Transaction.quantity).label("quantity")
        )
        .where(Transaction.status == "completed")
    )

    if product_id:
        query = query.where(Transaction.product_id == product_id)

    if vendor_id:
        query = query.where(Transaction.vendor_id == vendor_id)

    query = query.group_by(func.date(Transaction.transaction_date)).order_by(func.date(Transaction.transaction_date).asc())
    rows = db.execute(query).all()

    sales_records = [{"date": str(r[0]), "quantity": int(r[1])} for r in rows]

    forecast_result = train_and_forecast_demand(
        sales_records=sales_records,
        horizon_days=horizon_days,
        test_split_ratio=0.20
    )

    # Attach product / vendor metadata
    meta = {"product_id": product_id, "vendor_id": vendor_id}
    if product_id:
        prod = db.execute(select(Product).where(Product.product_id == product_id)).scalar_one_or_none()
        if prod:
            meta["product_name"] = prod.product_name
            meta["category"] = prod.category
            meta["current_stock"] = prod.stock

    forecast_result["metadata"] = meta
    return forecast_result


def export_forecast_csv(
    db: Session,
    product_id: Optional[int] = None,
    vendor_id: Optional[int] = None,
    horizon_days: int = 30,
) -> str:
    """Exports demand forecast as CSV text."""
    forecast = get_demand_forecast(db, product_id=product_id, vendor_id=vendor_id, horizon_days=horizon_days)
    return generate_forecast_csv(forecast)
