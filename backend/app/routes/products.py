from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, Header
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database import get_db
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse
from app.services.product_service import (
    create_product, get_products, get_product_by_id,
    update_product, delete_product
)
from app.routes.inventory import get_optional_user
from app.utils.auth import check_vendor_editable

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def add_product(
    product_in: ProductCreate,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Creates a new product and creates a linked inventory record.
    Enforces role permissions:
    - Customer: Forbidden (403)
    - Vendor: Must be approved (not pending/suspended), takes vendor_id from JWT
    - Admin: Full access
    """
    user = get_optional_user(authorization)
    if user:
        role = (user.get("role") or "").lower()
        if role == "customer":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers do not have permission to create products"
            )
        elif role == "vendor":
            check_vendor_editable(user, db)
            # Strictly enforce vendor_id from JWT
            v_id = user.get("vendor_id")
            if v_id:
                product_in.vendor_id = v_id

    try:
        return create_product(db, product_in)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": str(e)}
        )


@router.get("", response_model=List[ProductResponse])
def list_products(
    vendor_id: Optional[int] = Query(None, description="Filter by vendor ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search by name or category"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Retrieves all products with vendor details and current inventory levels.
    If authenticated vendor, strictly scopes to own catalog.
    """
    user = get_optional_user(authorization)
    effective_vendor_id = vendor_id
    if user and user.get("role") == "vendor":
        effective_vendor_id = user.get("vendor_id") or vendor_id

    return get_products(db, vendor_id=effective_vendor_id, category=category, search=search, skip=skip, limit=limit)


@router.get("/{product_id}", response_model=ProductResponse)
def retrieve_product(product_id: int, db: Session = Depends(get_db)):
    """
    Retrieves a single product by ID.
    """
    product = get_product_by_id(db, product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found"
        )
    return product


@router.put("/{product_id}", response_model=ProductResponse)
def modify_product(
    product_id: int,
    product_update: ProductUpdate,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Updates product details. Enforces vendor ownership and active approval status.
    """
    user = get_optional_user(authorization)
    if user:
        role = (user.get("role") or "").lower()
        if role == "customer":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers do not have permission to modify products"
            )
        elif role == "vendor":
            check_vendor_editable(user, db)
            prod = db.execute(select(Product).where(Product.product_id == product_id)).scalar_one_or_none()
            if prod and user.get("vendor_id") and prod.vendor_id != user["vendor_id"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Vendors can only modify their own products"
                )

    try:
        updated = update_product(db, product_id, product_update)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with ID {product_id} not found"
            )
        return updated
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": str(e)}
        )


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
def remove_product(
    product_id: int,
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Deletes product and its corresponding inventory.
    Enforces vendor ownership and active approval status.
    """
    user = get_optional_user(authorization)
    if user:
        role = (user.get("role") or "").lower()
        if role == "customer":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Customers do not have permission to delete products"
            )
        elif role == "vendor":
            check_vendor_editable(user, db)
            prod = db.execute(select(Product).where(Product.product_id == product_id)).scalar_one_or_none()
            if prod and user.get("vendor_id") and prod.vendor_id != user["vendor_id"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Vendors can only delete their own products"
                )

    success = delete_product(db, product_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found"
        )
    return {"message": f"Product {product_id} deleted successfully", "product_id": product_id}
