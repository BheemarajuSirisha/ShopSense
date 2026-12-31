from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import pandas as pd
from fastapi import APIRouter, Body, HTTPException, Query, Response, status
from api.cache import data_cache
from api.schemas import TransactionItem
from api.vendor_routes import get_vendor_record

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def _row_to_item(row: Any) -> TransactionItem:
    p_id = int(row["product_id"])
    v_id = int(row["vendor_id"])
    t_date = row.get("transaction_date")
    if isinstance(t_date, pd.Timestamp):
        date_str = t_date.isoformat() if pd.notnull(t_date) else datetime.now(timezone.utc).isoformat()
    else:
        date_str = str(t_date or datetime.now(timezone.utc).isoformat())
    prod_name = data_cache.product_catalog.get(p_id, {}).get("product_name", f"Product #{p_id}")
    vendor_name = get_vendor_record(v_id)["business_name"]
    return TransactionItem(
        transaction_id=int(row["transaction_id"]),
        product_id=p_id,
        vendor_id=v_id,
        quantity=int(row["quantity"]),
        amount=round(float(row["amount"]), 2),
        transaction_date=date_str,
        product_name=prod_name,
        vendor_name=vendor_name,
    )


@router.get("/recent", response_model=List[TransactionItem])
def get_recent_transactions(limit: int = Query(8, ge=1, le=50)):
    """
    Returns recent completed transactions newest first.
    """
    data_cache.ensure_loaded()
    items = data_cache.get_recent_transactions(limit=limit)
    for it in items:
        it["vendor_name"] = get_vendor_record(int(it["vendor_id"]))["business_name"]
    return [TransactionItem(**it) for it in items]


@router.get("", response_model=List[TransactionItem])
def list_transactions(
    response: Response,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=500),
    skip: Optional[int] = Query(None, ge=0),
    vendor_id: Optional[int] = Query(None),
    q: Optional[str] = Query(None),
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
):
    """
    Returns filtered transactions with pagination headers.
    """
    data_cache.ensure_loaded()
    if data_cache.df_transactions.empty:
        response.headers["x-total-count"] = "0"
        response.headers["x-total-pages"] = "1"
        return []

    tx = data_cache.df_transactions.copy()
    tx["_dt"] = pd.to_datetime(tx["transaction_date"], errors="coerce", utc=True)

    if vendor_id is not None and vendor_id > 0:
        tx = tx[tx["vendor_id"] == vendor_id]
    if from_date:
        start_dt = pd.to_datetime(from_date, errors="coerce", utc=True)
        if pd.notnull(start_dt):
            tx = tx[tx["_dt"] >= start_dt]
    if to_date:
        end_dt = pd.to_datetime(to_date, errors="coerce", utc=True)
        if pd.notnull(end_dt):
            tx = tx[tx["_dt"] <= end_dt + pd.Timedelta(days=1)]

    tx = tx.sort_values("_dt", ascending=False)
    items = [_row_to_item(row) for _, row in tx.iterrows()]

    if q and q.strip():
        needle = q.strip().lower()
        items = [
            it
            for it in items
            if needle in str(it.transaction_id)
            or needle in (it.product_name or "").lower()
            or needle in (it.vendor_name or "").lower()
        ]

    offset = skip if skip is not None else (page - 1) * limit
    total = len(items)
    pages = max(1, (total + limit - 1) // limit)
    response.headers["x-total-count"] = str(total)
    response.headers["x-total-pages"] = str(pages)
    return items[offset : offset + limit]


@router.get("/{transaction_id}", response_model=TransactionItem)
def get_transaction(transaction_id: int):
    """
    Returns a single transaction by ID.
    """
    data_cache.ensure_loaded()
    match = data_cache.df_transactions[data_cache.df_transactions["transaction_id"] == transaction_id]
    if match.empty:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Transaction {transaction_id} not found")
    return _row_to_item(match.iloc[0])


@router.post("", response_model=TransactionItem, status_code=status.HTTP_201_CREATED)
def create_transaction(payload: Dict[str, Any] = Body(...)):
    """
    Records a new sale/order transaction and updates stock in cache.
    """
    data_cache.ensure_loaded()
    p_id = int(payload.get("product_id", 134))
    prod_meta = data_cache.product_catalog.get(p_id, {})
    v_id = int(payload.get("vendor_id") or prod_meta.get("vendor_id", 33))
    qty = max(1, int(payload.get("quantity", 1)))
    unit_price = float(prod_meta.get("price", 100.0))
    amount = round(float(payload.get("amount") or (unit_price * qty)), 2)
    customer_id = int(payload.get("customer_id", 44))
    now_ts = pd.Timestamp.now(tz="Asia/Kolkata")
    if not data_cache.df_transactions.empty and hasattr(data_cache.df_transactions["transaction_date"], "dt"):
        existing_tz = getattr(data_cache.df_transactions["transaction_date"].dt, "tz", None)
        now_ts = pd.Timestamp.now(tz=existing_tz) if existing_tz is not None else pd.Timestamp.now()

    next_id = int(data_cache.df_transactions["transaction_id"].max()) + 1 if not data_cache.df_transactions.empty else 5001
    new_row = {
        "transaction_id": next_id,
        "product_id": p_id,
        "vendor_id": v_id,
        "customer_id": customer_id,
        "quantity": qty,
        "amount": amount,
        "status": "completed",
        "transaction_date": now_ts,
        "is_synthetic": False,
    }
    data_cache.df_transactions = pd.concat(
        [pd.DataFrame([new_row]), data_cache.df_transactions], ignore_index=True
    )
    data_cache.df_transactions["transaction_date"] = pd.to_datetime(
        data_cache.df_transactions["transaction_date"], errors="coerce", utc=True
    )

    if not data_cache.df_inventory.empty:
        inv_idx = data_cache.df_inventory.index[data_cache.df_inventory["product_id"] == p_id].tolist()
        if inv_idx:
            cur = int(data_cache.df_inventory.at[inv_idx[0], "current_stock"])
            new_stock = max(0, cur - qty)
            data_cache.df_inventory.at[inv_idx[0], "current_stock"] = new_stock
            if p_id in data_cache.product_catalog:
                data_cache.product_catalog[p_id]["current_stock"] = new_stock
    if not data_cache.df_products.empty:
        p_idx = data_cache.df_products.index[data_cache.df_products["product_id"] == p_id].tolist()
        if p_idx:
            cur = int(data_cache.df_products.at[p_idx[0], "stock"])
            new_stock = max(0, cur - qty)
            data_cache.df_products.at[p_idx[0], "stock"] = new_stock
            if p_id in data_cache.product_catalog:
                data_cache.product_catalog[p_id]["current_stock"] = new_stock

    data_cache._precompute_revenue()
    return _row_to_item(new_row)


@router.post("/{transaction_id}/cancel")
def cancel_transaction(transaction_id: int):
    """
    Marks a transaction as cancelled in the in-memory ledger.
    """
    data_cache.ensure_loaded()
    idx = data_cache.df_transactions.index[data_cache.df_transactions["transaction_id"] == transaction_id].tolist()
    if not idx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Transaction {transaction_id} not found")
    data_cache.df_transactions.at[idx[0], "status"] = "cancelled"
    data_cache._precompute_revenue()
    return {"status": "cancelled", "transaction_id": transaction_id}

