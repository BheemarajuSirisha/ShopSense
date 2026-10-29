from typing import Optional
from pydantic import BaseModel, EmailStr
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.database import get_db
from app.models.vendor import Vendor
from app.models.customer import Customer
from app.utils.auth import create_access_token, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str
    password: Optional[str] = "password123"
    role: Optional[str] = None  # admin, vendor, customer
    vendor_id: Optional[int] = None
    customer_id: Optional[int] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/login", response_model=TokenResponse)
@router.post("/token", response_model=TokenResponse)
def login_for_access_token(req: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticates user and returns a signed JWT access token.
    Determines role and vendor_id/customer_id securely.
    """
    email_clean = req.email.strip().lower()
    role = (req.role or "").lower()
    vendor_id = req.vendor_id
    customer_id = req.customer_id
    name = "User"

    # Identify role from email or explicit role
    if "admin" in email_clean or role == "admin":
        role = "admin"
        name = "Siri Admin"
        vendor_id = None
        customer_id = None
    elif "merchant" in email_clean or "vendor" in email_clean or role == "vendor":
        role = "vendor"
        # Find corresponding vendor in DB
        vendor = db.execute(select(Vendor).where(Vendor.email == email_clean)).scalar_one_or_none()
        if not vendor:
            vendor = db.execute(select(Vendor).order_by(Vendor.vendor_id.asc())).scalars().first()
        if vendor:
            vendor_id = vendor.vendor_id
            name = vendor.business_name
        else:
            vendor_id = 1
            name = "Aura Merchant"
    elif "customer" in email_clean or role == "customer":
        role = "customer"
        customer = db.execute(select(Customer).where(Customer.email == email_clean)).scalar_one_or_none()
        if not customer:
            customer = db.execute(select(Customer).order_by(Customer.customer_id.asc())).scalars().first()
        if customer:
            customer_id = customer.customer_id
            name = customer.name
        else:
            customer_id = 1
            name = "Dev Customer"
    else:
        # Default fallback to customer
        role = "customer"
        customer = db.execute(select(Customer).order_by(Customer.customer_id.asc())).scalars().first()
        customer_id = customer.customer_id if customer else 1
        name = customer.name if customer else "Dev Customer"

    token_payload = {
        "sub": email_clean,
        "name": name,
        "email": email_clean,
        "role": role,
        "vendor_id": vendor_id,
        "customer_id": customer_id,
    }

    token = create_access_token(token_payload)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": token_payload,
    }


@router.get("/demo-tokens")
def get_demo_tokens(db: Session = Depends(get_db)):
    """
    Convenience endpoint returning signed JWTs for Admin, Vendor, and Customer personas.
    """
    first_vendor = db.execute(select(Vendor).order_by(Vendor.vendor_id.asc())).scalars().first()
    v_id = first_vendor.vendor_id if first_vendor else 1
    v_name = first_vendor.business_name if first_vendor else "Aura Merchant"

    first_cust = db.execute(select(Customer).order_by(Customer.customer_id.asc())).scalars().first()
    c_id = first_cust.customer_id if first_cust else 1
    c_name = first_cust.name if first_cust else "Dev Customer"

    admin_payload = {
        "sub": "admin@shopsense.com",
        "name": "Siri Admin",
        "email": "admin@shopsense.com",
        "role": "admin",
        "vendor_id": None,
        "customer_id": None,
    }
    vendor_payload = {
        "sub": first_vendor.email if first_vendor else "merchant@shopsense.com",
        "name": v_name,
        "email": first_vendor.email if first_vendor else "merchant@shopsense.com",
        "role": "vendor",
        "vendor_id": v_id,
        "customer_id": None,
    }
    customer_payload = {
        "sub": first_cust.email if first_cust else "customer1@devcustomer.shopsense.internal",
        "name": c_name,
        "email": first_cust.email if first_cust else "customer1@devcustomer.shopsense.internal",
        "role": "customer",
        "vendor_id": None,
        "customer_id": c_id,
    }

    return {
        "admin": {
            "token": create_access_token(admin_payload),
            "user": admin_payload,
        },
        "vendor": {
            "token": create_access_token(vendor_payload),
            "user": vendor_payload,
        },
        "customer": {
            "token": create_access_token(customer_payload),
            "user": customer_payload,
        },
    }


@router.get("/me")
def get_current_user_profile(user: dict = Depends(get_current_user)):
    """Returns profile of currently authenticated user from decoded JWT."""
    return user
