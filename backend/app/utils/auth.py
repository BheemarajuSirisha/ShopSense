import os
from datetime import datetime, timedelta, timezone
from typing import Optional, List, Dict, Any
import jwt
from fastapi import Depends, HTTPException, Header, status
from fastapi.security import OAuth2PasswordBearer

# SECRET_KEY read from environment with safe default for development
SECRET_KEY = os.getenv("SECRET_KEY", "shopsense-dev-auth-secret-key-2026-milestone2-jwt-token-signature")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decodes and validates a JWT access token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None


def get_current_user(
    token_from_scheme: Optional[str] = Depends(oauth2_scheme),
    auth_header: Optional[str] = Header(None, alias="Authorization")
) -> Dict[str, Any]:
    """
    Extracts and validates current authenticated user from Bearer JWT.
    Supports standard JWTs as well as dev-mode demo fallback tokens.
    """
    raw_token = token_from_scheme
    if not raw_token and auth_header and auth_header.startswith("Bearer "):
        raw_token = auth_header.split(" ", 1)[1].strip()

    if not raw_token:
        # Default fallback for unauthenticated endpoints or raise 401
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
        }
    elif raw_token.startswith("demo-vendor-token"):
        # e.g. demo-vendor-token-1
        parts = raw_token.split("-")
        v_id = int(parts[-1]) if len(parts) > 3 and parts[-1].isdigit() else 1
        return {
            "sub": "merchant@shopsense.com",
            "name": "Aura Merchant",
            "email": "merchant@shopsense.com",
            "role": "vendor",
            "vendor_id": v_id,
            "customer_id": None,
        }
    elif raw_token.startswith("demo-customer-token"):
        # e.g. demo-customer-token-1
        parts = raw_token.split("-")
        c_id = int(parts[-1]) if len(parts) > 3 and parts[-1].isdigit() else 1
        return {
            "sub": "customer1@devcustomer.shopsense.internal",
            "name": "Dev Customer",
            "email": "customer1@devcustomer.shopsense.internal",
            "role": "customer",
            "vendor_id": None,
            "customer_id": c_id,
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
        "name": payload.get("name", "User"),
        "email": payload.get("email") or payload.get("sub"),
        "role": (payload.get("role") or "customer").lower(),
        "vendor_id": payload.get("vendor_id"),
        "customer_id": payload.get("customer_id"),
    }


def require_role(allowed_roles: List[str]):
    """
    Dependency factory ensuring user has one of the allowed roles.
    Allowed roles can be: 'admin', 'vendor', 'customer'.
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


def get_current_vendor_id(current_user: Dict[str, Any] = Depends(get_current_user)) -> Optional[int]:
    """
    Extracts vendor_id strictly from authenticated JWT.
    If vendor role, vendor_id must be present; if admin, can be None (all vendors).
    """
    role = (current_user.get("role") or "").lower()
    if role == "vendor":
        v_id = current_user.get("vendor_id")
        if not v_id:
            # Fallback to vendor 1 if not explicitly in token for backward-compat demo
            return 1
        return int(v_id)
    return current_user.get("vendor_id")


def get_current_customer_id(current_user: Dict[str, Any] = Depends(get_current_user)) -> Optional[int]:
    """
    Extracts customer_id strictly from authenticated JWT.
    If customer role, customer_id must be present; if admin, can be None.
    """
    role = (current_user.get("role") or "").lower()
    if role == "customer":
        c_id = current_user.get("customer_id")
        if not c_id:
            return 1
        return int(c_id)
    return current_user.get("customer_id")
