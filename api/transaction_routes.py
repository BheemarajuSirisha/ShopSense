from typing import List, Optional
from fastapi import APIRouter, Query, Response
from api.cache import data_cache
from api.schemas import TransactionItem

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("/recent", response_model=List[TransactionItem])
def get_recent_transactions(limit: int = Query(8, ge=1, le=50)):
    """
    Returns recent completed transactions newest first.
    """
    data_cache.ensure_loaded()
    items = data_cache.get_recent_transactions(limit=limit)
    return [TransactionItem(**it) for it in items]


@router.get("", response_model=List[TransactionItem])
def list_transactions(
    response: Response,
    limit: int = Query(20, ge=1, le=500),
    skip: int = Query(0, ge=0),
):
    """
    Returns list of transactions with pagination headers.
    """
    data_cache.ensure_loaded()
    all_items = data_cache.get_recent_transactions(limit=limit + skip)
    page_items = all_items[skip:skip + limit]
    total = len(data_cache.df_transactions)
    pages = max(1, (total + limit - 1) // limit)
    
    response.headers["x-total-count"] = str(total)
    response.headers["x-total-pages"] = str(pages)
    return [TransactionItem(**it) for it in page_items]

