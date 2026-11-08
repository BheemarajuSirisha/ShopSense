from typing import Dict, Any, Optional
from fastapi import APIRouter, Body
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["Authentication"])

DEMO_ACCOUNTS = {
    "admin": {
        "access_token": "demo-admin-jwt-token-m3",
        "token_type": "bearer",
        "user": {
            "id": "user-admin-1",
            "name": "Siri Admin",
            "email": "admin@shopsense.com",
            "role": "admin",
            "vendor_id": None,
            "customer_id": None,
        }
    },
    "vendor": {
        "access_token": "demo-vendor-jwt-token-m3",
        "token_type": "bearer",
        "user": {
            "id": "user-merchant-1",
            "name": "Aura Merchant",
            "email": "merchant@shopsense.com",
            "role": "vendor",
            "vendor_id": 33,
            "customer_id": None,
        }
    },
    "customer": {
        "access_token": "demo-customer-jwt-token-m3",
        "token_type": "bearer",
        "user": {
            "id": "user-customer-1",
            "name": "Aditi Sharma",
            "email": "customer@shopsense.com",
            "role": "customer",
            "vendor_id": None,
            "customer_id": 44,
        }
    }
}


class LoginRequest(BaseModel):
    email: str
    password: Optional[str] = None


@router.get("/demo-tokens")
def get_demo_tokens() -> Dict[str, Any]:
    """
    Returns pre-configured demo JWT credentials for instant UI testing.
    """
    return DEMO_ACCOUNTS


@router.post("/login")
def login(payload: LoginRequest = Body(...)) -> Dict[str, Any]:
    """
    Simulated M3 login endpoint: accepts credentials and returns JWT token & user profile.
    """
    email = payload.email.lower().strip()
    if "merchant" in email or "vendor" in email:
        return DEMO_ACCOUNTS["vendor"]
    elif "customer" in email or "user" in email:
        return DEMO_ACCOUNTS["customer"]
    else:
        return DEMO_ACCOUNTS["admin"]


@router.get("/me")
def get_me() -> Dict[str, Any]:
    """
    Returns current authenticated user profile.
    """
    return DEMO_ACCOUNTS["admin"]["user"]

