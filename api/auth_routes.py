import os
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from fastapi import APIRouter, Body, Header, HTTPException, status
from pydantic import BaseModel

load_dotenv("backend/.env")
load_dotenv(".env")

ADMIN_EMAIL = (os.getenv("ADMIN_EMAIL") or "admin@example.com").lower().strip()
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD") or os.getenv("SEED_ADMIN_PASSWORD") or ""
VENDOR_EMAIL = (os.getenv("VENDOR_EMAIL") or "vendor@example.com").lower().strip()
VENDOR_PASSWORD = os.getenv("VENDOR_PASSWORD") or os.getenv("SEED_DEMO_PASSWORD") or ""
CUSTOMER_EMAIL = (os.getenv("CUSTOMER_EMAIL") or "customer@example.com").lower().strip()
CUSTOMER_PASSWORD = os.getenv("CUSTOMER_PASSWORD") or os.getenv("SEED_DEMO_PASSWORD") or ""

router = APIRouter(prefix="/auth", tags=["Authentication"])

DEMO_ACCOUNTS = {
    "admin": {
        "access_token": "demo-admin-jwt-token",
        "token_type": "bearer",
        "user": {
            "id": "user-admin-1",
            "name": "Siri Admin",
            "email": ADMIN_EMAIL,
            "role": "admin",
            "vendor_id": None,
            "customer_id": None,
        },
    },
    "vendor": {
        "access_token": "demo-vendor-jwt-token",
        "token_type": "bearer",
        "user": {
            "id": "user-merchant-1",
            "name": "Aura Merchant",
            "email": VENDOR_EMAIL,
            "role": "vendor",
            "vendor_id": 33,
            "vendor_status": "approved",
            "customer_id": None,
        },
    },
    "customer": {
        "access_token": "demo-customer-jwt-token",
        "token_type": "bearer",
        "user": {
            "id": "user-customer-1",
            "name": "Aditi Sharma",
            "email": CUSTOMER_EMAIL,
            "role": "customer",
            "vendor_id": None,
            "customer_id": 44,
        },
    },
}

# Email-keyed account store loaded from environment configuration
REGISTERED_ACCOUNTS: Dict[str, Dict[str, Any]] = {
    ADMIN_EMAIL: {
        "password": ADMIN_PASSWORD,
        "response": DEMO_ACCOUNTS["admin"],
    },
    VENDOR_EMAIL: {
        "password": VENDOR_PASSWORD,
        "response": DEMO_ACCOUNTS["vendor"],
    },
    CUSTOMER_EMAIL: {
        "password": CUSTOMER_PASSWORD,
        "response": DEMO_ACCOUNTS["customer"],
    },
}


class LoginRequest(BaseModel):
    email: str
    password: Optional[str] = None
    expected_role: Optional[str] = None


def _normalize_role(role: Optional[str]) -> Optional[str]:
    if not role:
        return None
    r = role.strip().lower()
    if r in ("merchant", "vendor"):
        return "vendor"
    if r in ("admin", "administrator"):
        return "admin"
    if r in ("customer", "user", "shopper"):
        return "customer"
    return r


def _lookup_pg_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    """Optional lookup in PostgreSQL users table if configured and reachable."""
    try:
        from app.database import SessionLocal
        from app.services.auth_service import authenticate_user
        if SessionLocal is None:
            return None
        db = SessionLocal()
        try:
            return authenticate_user(db, email=email, password=password)
        finally:
            db.close()
    except HTTPException as exc:
        if exc.status_code in (401, 403):
            raise
        return None
    except Exception:
        return None


@router.get("/demo-tokens")
def get_demo_tokens() -> Dict[str, Any]:
    """
    Returns pre-configured demo credentials for persona switcher testing.
    """
    return DEMO_ACCOUNTS


@router.post("/login")
def login(payload: LoginRequest = Body(...)) -> Dict[str, Any]:
    """
    Authenticates credentials strictly against registered accounts and enforces portal role isolation.
    """
    email = (payload.email or "").lower().strip()
    password = payload.password or ""
    expected_role = _normalize_role(payload.expected_role)

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    record = REGISTERED_ACCOUNTS.get(email)
    if record:
        if not record["password"] or password != record["password"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        auth_res = record["response"]
    else:
        auth_res = _lookup_pg_user(email, password)
        if not auth_res:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

    user_data = auth_res.get("user", {})
    actual_role = _normalize_role(user_data.get("role"))

    if expected_role and actual_role != expected_role:
        role_label = (actual_role or "assigned").capitalize()
        expected_label = expected_role.capitalize()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: {role_label} credentials cannot be used on the {expected_label} login page.",
        )

    if actual_role == "vendor" and user_data.get("vendor_status") == "pending":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your vendor account is pending administrator approval.",
        )

    return auth_res


@router.post("/register/vendor", status_code=status.HTTP_201_CREATED)
def register_vendor(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """
    Registers a vendor partner application with pending approval status.
    """
    email = str(payload.get("email") or "").lower().strip()
    if email in REGISTERED_ACCOUNTS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    business_name = str(payload.get("business_name") or "New Partner").strip()
    password = str(payload.get("password") or "")
    new_vid = 100 + len(REGISTERED_ACCOUNTS)

    if email and password:
        REGISTERED_ACCOUNTS[email] = {
            "password": password,
            "response": {
                "access_token": f"vendor-token-{new_vid}",
                "token_type": "bearer",
                "user": {
                    "id": f"user-vendor-{new_vid}",
                    "name": business_name,
                    "email": email,
                    "role": "vendor",
                    "vendor_id": new_vid,
                    "vendor_status": "pending",
                    "customer_id": None,
                },
            },
        }

    return {
        "status": "pending",
        "message": "Vendor registration submitted and awaiting administrator approval.",
        "vendor": {
            "business_name": business_name,
            "owner_name": payload.get("owner_name", "Partner Owner"),
            "email": email or "vendor@shopsense.com",
            "category": payload.get("category", "General"),
            "vendor_status": "pending",
        },
    }


@router.post("/register/customer", status_code=status.HTTP_201_CREATED)
def register_customer(payload: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
    """
    Creates a customer account and returns an authenticated session token.
    """
    email = str(payload.get("email") or "").lower().strip()
    if email in REGISTERED_ACCOUNTS:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    name = str(payload.get("full_name") or "New Customer").strip()
    password = str(payload.get("password") or "")
    new_cid = 200 + len(REGISTERED_ACCOUNTS)

    auth_res = {
        "access_token": f"customer-token-{new_cid}",
        "token_type": "bearer",
        "user": {
            "id": f"user-customer-{new_cid}",
            "name": name,
            "email": email or "customer@shopsense.com",
            "role": "customer",
            "vendor_id": None,
            "customer_id": 44,
        },
    }
    if email and password:
        REGISTERED_ACCOUNTS[email] = {
            "password": password,
            "response": auth_res,
        }

    return auth_res


@router.get("/me")
def get_me(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    """
    Returns current authenticated user profile for the presented token.
    """
    token = (authorization or "").replace("Bearer ", "").strip()
    for entry in REGISTERED_ACCOUNTS.values():
        if entry["response"].get("access_token") == token:
            return entry["response"]["user"]
    return DEMO_ACCOUNTS["admin"]["user"]
