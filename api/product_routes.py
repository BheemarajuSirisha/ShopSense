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


class ProductCreateRequest(BaseModel):
    product_name: str
    category: str
    price: float
    stock: int = 50
    vendor_id: int = 33
    warehouse: Optional[str] = "Central Warehouse"
    reorder_level: Optional[int] = 15


class ProductUpdateRequest(BaseModel):
    product_name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    status: Optional[str] = None


@router.post("", response_model=ProductItem, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreateRequest):
    """
    Creates a new product SKU in the catalog and initializes inventory.
    """
    import pandas as pd
    data_cache.ensure_loaded()
    
    new_id = int(data_cache.df_products["product_id"].max() + 1) if not data_cache.df_products.empty else 1
    v_info = get_vendor_record(payload.vendor_id)
    
    new_row = {
        "product_id": new_id,
        "product_name": payload.product_name,
        "category": payload.category,
        "price": payload.price,
        "stock": payload.stock,
        "vendor_id": payload.vendor_id,
        "status": "active"
    }
    
    data_cache.df_products = pd.concat([data_cache.df_products, pd.DataFrame([new_row])], ignore_index=True)
    
    # Also update inventory cache if present
    if not data_cache.df_inventory.empty:
        new_inv_row = {
            "inventory_id": new_id,
            "product_id": new_id,
            "current_stock": payload.stock,
            "reorder_level": payload.reorder_level or 15,
            "warehouse": payload.warehouse or "Central Warehouse",
            "last_updated": "2026-11-13"
        }
        data_cache.df_inventory = pd.concat([data_cache.df_inventory, pd.DataFrame([new_inv_row])], ignore_index=True)

    return ProductItem(
        product_id=new_id,
        product_name=payload.product_name,
        category=payload.category,
        price=payload.price,
        stock=payload.stock,
        vendor_id=payload.vendor_id,
        vendor_name=v_info["business_name"],
        warehouse=payload.warehouse or "Central Warehouse",
        status="active"
    )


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


@router.put("/{product_id}", response_model=ProductItem)
def update_product(product_id: int, payload: ProductUpdateRequest):
    """
    Updates an existing product in the catalog.
    """
    data_cache.ensure_loaded()
    idx = data_cache.df_products.index[data_cache.df_products["product_id"] == product_id].tolist()
    if not idx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Product #{product_id} not found.")

    i = idx[0]
    if payload.product_name is not None:
        data_cache.df_products.at[i, "product_name"] = payload.product_name
    if payload.category is not None:
        data_cache.df_products.at[i, "category"] = payload.category
    if payload.price is not None:
        data_cache.df_products.at[i, "price"] = payload.price
    if payload.stock is not None:
        data_cache.df_products.at[i, "stock"] = payload.stock
        if not data_cache.df_inventory.empty:
            inv_idx = data_cache.df_inventory.index[data_cache.df_inventory["product_id"] == product_id].tolist()
            if inv_idx:
                data_cache.df_inventory.at[inv_idx[0], "current_stock"] = payload.stock

    row = data_cache.df_products.iloc[i]
    v_id = int(row.get("vendor_id", 33))
    v_info = get_vendor_record(v_id)

    return ProductItem(
        product_id=product_id,
        product_name=str(row["product_name"]),
        category=str(row["category"]),
        price=float(row["price"]),
        stock=int(row.get("stock", 50)),
        vendor_id=v_id,
        vendor_name=v_info["business_name"],
        warehouse="Central Warehouse",
        status=str(row.get("status", "active"))
    )


@router.delete("/{product_id}")
def delete_product(product_id: int):
    """
    Removes a product from the catalog.
    """
    data_cache.ensure_loaded()
    before_len = len(data_cache.df_products)
    data_cache.df_products = data_cache.df_products[data_cache.df_products["product_id"] != product_id]
    if len(data_cache.df_products) == before_len:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Product #{product_id} not found.")

    return {"status": "success", "message": f"Product #{product_id} deleted successfully."}


