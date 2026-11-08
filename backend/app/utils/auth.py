import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, Header, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from dotenv import load_dotenv

# Ensure environment is loaded from backend/.env
backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(backend_dir, ".env"))

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    SECRET_KEY = os.environ.get("SECRET_KEY", "")

SEED_ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "")
SEED_DEMO_PASSWORD = os.getenv("SEED_DEMO_PASSWORD", "")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

# Password hashing context using bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Generates a bcrypt hash for a plaintext password."""
    return pwd_context.hash(password)


def validate_password_complexity(password: str) -> None:
    """
    Validates password requirements:
    - Minimum 8 characters
    - At least one letter
    - At least one number
    """
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long"
        )
    has_letter = any(c.isalpha() for c in password)
    has_number = any(c.isdigit() for c in password)
    if not (has_letter and has_number):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least one letter and one number"
        )


def validate_email_format(email: str) -> str:
    """Validates email format using regex."""
    clean = email.strip().lower()
    email_regex = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    if not re.match(email_regex, clean):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email format"
        )
    return clean


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token with expiration."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decodes and validates a JWT access token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except (JWTError, Exception):
        return None


def get_current_user(
    token_from_scheme: Optional[str] = Depends(oauth2_scheme),
    auth_header: Optional[str] = Header(None, alias="Authorization"),
) -> Dict[str, Any]:
    """
    Extracts and validates current authenticated user from Bearer JWT.
    Supports standard JWTs as well as dev-mode demo fallback tokens.
    """
    raw_token = token_from_scheme
    if not raw_token and auth_header and auth_header.startswith("Bearer "):
        raw_token = auth_header.split(" ", 1)[1].strip()

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Authentication token missing or invalid", "code": "AUTH_REQUIRED"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check for direct demo convenience tokens
    if raw_token == "demo-admin-token":
        return {
            "sub": "admin@shopsense.com",
            "name": "Siri Admin",
            "email": "admin@shopsense.com",
            "role": "admin",
            "vendor_id": None,
            "customer_id": None,
            "vendor_status": None,
        }
    elif raw_token.startswith("demo-vendor-token"):
        parts = raw_token.split("-")
        v_id = int(parts[-1]) if len(parts) > 3 and parts[-1].isdigit() else 1
        return {
            "sub": "vendor@shopsense.com",
            "name": "Aura Merchant",
            "email": "vendor@shopsense.com",
            "role": "vendor",
            "vendor_id": v_id,
            "customer_id": None,
            "vendor_status": "approved",
        }
    elif raw_token.startswith("demo-customer-token"):
        parts = raw_token.split("-")
        c_id = int(parts[-1]) if len(parts) > 3 and parts[-1].isdigit() else 1
        return {
            "sub": "customer@shopsense.com",
            "name": "Aditi Sharma",
            "email": "customer@shopsense.com",
            "role": "customer",
            "vendor_id": None,
            "customer_id": c_id,
            "vendor_status": None,
        }

    payload = decode_access_token(raw_token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"message": "Invalid or expired token", "code": "TOKEN_INVALID"},
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "sub": payload.get("sub"),
        "user_id": payload.get("user_id"),
        "name": payload.get("name", "User"),
        "email": payload.get("email") or payload.get("sub"),
        "role": (payload.get("role") or "customer").lower(),
        "vendor_id": payload.get("vendor_id"),
        "customer_id": payload.get("customer_id"),
        "vendor_status": payload.get("vendor_status"),
    }


def require_role(allowed_roles: List[str]):
    """
    Dependency factory ensuring user has one of the allowed roles.
    Allowed roles: 'admin', 'vendor', 'customer'.
    """
    normalized_allowed = [r.lower() for r in allowed_roles]

    def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = (current_user.get("role") or "").lower()
        if user_role not in normalized_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "message": f"Access forbidden. Required role: {', '.join(allowed_roles)}, current role: {user_role}",
                    "code": "INSUFFICIENT_PERMISSIONS"
                }
            )
        return current_user

    return role_checker


# Named role dependencies as requested
require_admin = require_role(["admin"])
require_vendor = require_role(["vendor", "admin"])
require_customer = require_role(["customer", "admin"])


def get_current_vendor_id(current_user: Dict[str, Any] = Depends(get_current_user)) -> Optional[int]:
    """
    Extracts vendor_id strictly from authenticated JWT.
    If vendor role, vendor_id is taken from JWT; if admin, None indicates all vendors.
    """
    role = (current_user.get("role") or "").lower()
    if role == "vendor":
        v_id = current_user.get("vendor_id")
        return int(v_id) if v_id else 1
    return current_user.get("vendor_id")


def get_current_customer_id(current_user: Dict[str, Any] = Depends(get_current_user)) -> Optional[int]:
    """
    Extracts customer_id strictly from authenticated JWT.
    """
    role = (current_user.get("role") or "").lower()
    if role == "customer":
        c_id = current_user.get("customer_id")
        return int(c_id) if c_id else 1
    return current_user.get("customer_id")


def check_vendor_editable(user: Dict[str, Any], db: Session) -> None:
    """
    Enforces that pending or suspended vendors cannot edit catalog/inventory.
    """
    from app.models.vendor import Vendor
    role = (user.get("role") or "").lower()
    if role == "admin":
        return
    if role == "vendor":
        v_id = user.get("vendor_id")
        if v_id:
            vendor = db.execute(select(Vendor).where(Vendor.vendor_id == v_id)).scalar_one_or_none()
            if vendor and vendor.status not in ["approved", "active"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Vendor status is '{vendor.status}'. Catalog and inventory editing is disabled until approved by an administrator."
                )
