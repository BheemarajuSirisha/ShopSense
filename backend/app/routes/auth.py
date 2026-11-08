from typing import Optional
from pydantic import BaseModel, EmailStr, Field
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.utils.auth import get_current_user
from app.services.auth_service import (
    authenticate_user,
    register_vendor,
    register_customer,
    seed_default_users
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str = Field(..., description="User account email")
    password: str = Field(..., description="User password")


class VendorRegisterRequest(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=150)
    owner_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., description="Unique vendor email")
    phone: str = Field(..., min_length=7, max_length=30)
    category: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=8, description="Minimum 8 characters with letter and number")


class CustomerRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., description="Unique customer email")
    phone: Optional[str] = Field(None, max_length=30)
    address: Optional[str] = Field(None, max_length=255)
    city: Optional[str] = Field(None, max_length=100)
    password: str = Field(..., min_length=8, description="Minimum 8 characters with letter and number")


@router.post("/login")
@router.post("/token")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticates user with email and password against the users database table.
    Enforces active account validation and returns a signed JWT access token.
    """
    return authenticate_user(db, email=req.email, password=req.password)


@router.get("/me")
def get_me(current_user: dict = Depends(get_current_user)):
    """
    Returns current authenticated user profile decoded from the JWT.
    """
    return current_user


@router.post("/register/vendor", status_code=status.HTTP_201_CREATED)
def register_vendor_endpoint(req: VendorRegisterRequest, db: Session = Depends(get_db)):
    """
    Registers a new vendor account with status 'pending' awaiting admin approval.
    Enforces password complexity (min 8 chars, letter + number).
    Duplicate email returns 409 Conflict.
    """
    return register_vendor(
        db,
        business_name=req.business_name,
        owner_name=req.owner_name,
        email=req.email,
        phone=req.phone,
        category=req.category,
        password=req.password
    )


@router.post("/register/customer", status_code=status.HTTP_201_CREATED)
def register_customer_endpoint(req: CustomerRegisterRequest, db: Session = Depends(get_db)):
    """
    Registers a new customer account and creates linked user credentials.
    Enforces password complexity (min 8 chars, letter + number).
    Duplicate email returns 409 Conflict.
    Returns access token for immediate seamless login.
    """
    return register_customer(
        db,
        full_name=req.full_name,
        email=req.email,
        phone=req.phone,
        address=req.address,
        city=req.city,
        password=req.password
    )


@router.get("/demo-tokens")
def get_demo_tokens(db: Session = Depends(get_db)):
    """
    Ensures default accounts are seeded and returns demonstration JWT tokens.
    """
    seed_default_users(db)
    from app.services.auth_service import authenticate_user
    from app.utils.auth import SEED_ADMIN_PASSWORD, SEED_DEMO_PASSWORD

    admin_res = authenticate_user(db, "admin@shopsense.com", SEED_ADMIN_PASSWORD)
    vendor_res = authenticate_user(db, "vendor@shopsense.com", SEED_DEMO_PASSWORD)
    customer_res = authenticate_user(db, "customer@shopsense.com", SEED_DEMO_PASSWORD)

    return {
        "admin": admin_res,
        "vendor": vendor_res,
        "customer": customer_res
    }
