from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Query, HTTPException, status
from pydantic import BaseModel
from api.cache import data_cache
from api.vendor_routes import get_vendor_record

router = APIRouter(prefix="/products", tags=["Products"])


class ProductItem(BaseModel):
    product_id: int
    product_name: str
    category: str
    price: float
    stock: int
    vendor_id: int
    vendor_name: str
    warehouse: str = "Central Warehouse"
    status: str = "active"


@router.get("", response_model=List[ProductItem])
def list_products(
    vendor_id: Optional[int] = Query(None),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
):
    """
    Returns list of products from product catalog.
    """
    data_cache.ensure_loaded()
    if data_cache.df_products.empty:
        return []

    df = data_cache.df_products.copy()

    if vendor_id:
        df = df[df["vendor_id"] == vendor_id]
    if category and category.lower() != "all":
        df = df[df["category"].str.lower() == category.lower()]
    if search:
        s = search.lower().strip()
        df = df[df["product_name"].str.lower().str.contains(s, na=False)]

    # Attach inventory stock if available
    inv_map = {}
    wh_map = {}
    if not data_cache.df_inventory.empty:
        if "current_stock" in data_cache.df_inventory.columns:
            inv_map = dict(zip(data_cache.df_inventory["product_id"], data_cache.df_inventory["current_stock"]))
        if "warehouse" in data_cache.df_inventory.columns:
            wh_map = dict(zip(data_cache.df_inventory["product_id"], data_cache.df_inventory["warehouse"]))

    results = []
    for _, row in df.head(limit).iterrows():
        p_id = int(row["product_id"])
        v_id = int(row.get("vendor_id", 33))
        v_info = get_vendor_record(v_id)
        current_stock = int(inv_map.get(p_id, row.get("stock", 50)))
        warehouse = str(wh_map.get(p_id, "Central Warehouse"))

        results.append(ProductItem(
            product_id=p_id,
            product_name=str(row.get("product_name", f"Product #{p_id}")),
            category=str(row.get("category", "General")),
            price=float(row.get("price", 0.0)),
            stock=current_stock,
            vendor_id=v_id,
            vendor_name=v_info["business_name"],
            warehouse=warehouse,
            status=str(row.get("status", "active")),
        ))

    return results


@router.get("/{product_id}", response_model=ProductItem)
def get_product(product_id: int):
    """
    Returns single product by ID.
    """
    data_cache.ensure_loaded()
    match = data_cache.df_products[data_cache.df_products["product_id"] == product_id]
    if match.empty:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Product #{product_id} not found.")

    row = match.iloc[0]
    v_id = int(row.get("vendor_id", 33))
    v_info = get_vendor_record(v_id)

    return ProductItem(
        product_id=product_id,
        product_name=str(row.get("product_name", f"Product #{product_id}")),
        category=str(row.get("category", "General")),
        price=float(row.get("price", 0.0)),
        stock=int(row.get("stock", 50)),
        vendor_id=v_id,
        vendor_name=v_info["business_name"],
        warehouse="Central Warehouse",
        status=str(row.get("status", "active")),
    )

