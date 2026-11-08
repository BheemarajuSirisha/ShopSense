import os
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.user import User
from app.models.vendor import Vendor
from app.models.customer import Customer
from app.utils.auth import (
    verify_password,
    get_password_hash,
    validate_password_complexity,
    validate_email_format,
    create_access_token,
    SEED_ADMIN_PASSWORD,
    SEED_DEMO_PASSWORD,
)


def seed_default_users(db: Session) -> None:
    """
    Idempotently seeds admin, vendor, and customer demo accounts
    without dropping or modifying existing data.
    """
    admin_email = "admin@shopsense.com"
    existing_admin = db.execute(
        select(User).where(func.lower(User.email) == admin_email)
    ).scalar_one_or_none()

    if not existing_admin:
        admin_user = User(
            email=admin_email,
            password_hash=get_password_hash(SEED_ADMIN_PASSWORD),
            role="admin",
            is_active=True
        )
        db.add(admin_user)

    # Demo Vendor
    first_vendor = db.execute(
        select(Vendor).order_by(Vendor.vendor_id.asc())
    ).scalars().first()

    vendor_emails = ["vendor@shopsense.com"]
    if first_vendor and first_vendor.email:
        vendor_emails.append(first_vendor.email.lower())

    for v_email in vendor_emails:
        existing_v_user = db.execute(
            select(User).where(func.lower(User.email) == v_email.lower())
        ).scalar_one_or_none()

        if not existing_v_user:
            v_id = first_vendor.vendor_id if first_vendor else None
            v_user = User(
                email=v_email.lower(),
                password_hash=get_password_hash(SEED_DEMO_PASSWORD),
                role="vendor",
                vendor_id=v_id,
                is_active=True
            )
            db.add(v_user)

    # Demo Customer
    cust_email = "customer@shopsense.com"
    existing_cust_user = db.execute(
        select(User).where(func.lower(User.email) == cust_email)
    ).scalar_one_or_none()

    if not existing_cust_user:
        # Check or create linked Customer record
        cust_record = db.execute(
            select(Customer).where(func.lower(Customer.email) == cust_email)
        ).scalar_one_or_none()

        if not cust_record:
            cust_record = Customer(
                name="Aditi Sharma",
                full_name="Aditi Sharma",
                email=cust_email,
                phone="+91 98765 43210",
                address="Bandra West",
                city="Mumbai",
                customer_segment="High-Value"
            )
            db.add(cust_record)
            db.flush()

        cust_user = User(
            email=cust_email,
            password_hash=get_password_hash(SEED_DEMO_PASSWORD),
            role="customer",
            customer_id=cust_record.customer_id,
            is_active=True
        )
        db.add(cust_user)

    db.commit()


def authenticate_user(db: Session, email: str, password: str) -> Dict[str, Any]:
    """
    Authenticates user credentials against the users table.
    Enforces active user verification and returns token + user payload.
    """
    clean_email = validate_email_format(email)

    user = db.execute(
        select(User).where(func.lower(User.email) == clean_email)
    ).scalar_one_or_none()

    # If default users haven't been seeded yet, seed and retry
    if not user:
        seed_default_users(db)
        user = db.execute(
            select(User).where(func.lower(User.email) == clean_email)
        ).scalar_one_or_none()

    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive or deactivated"
        )

    # Extract user display name and vendor status
    name = "User"
    vendor_status = None

    if user.role == "admin":
        name = "Siri Admin"
    elif user.role == "vendor":
        vendor = db.execute(
            select(Vendor).where(Vendor.vendor_id == user.vendor_id)
        ).scalar_one_or_none() if user.vendor_id else None

        if vendor:
            name = vendor.business_name
            vendor_status = vendor.status
        else:
            name = "Vendor"
            vendor_status = "approved"
    elif user.role == "customer":
        customer = db.execute(
            select(Customer).where(Customer.customer_id == user.customer_id)
        ).scalar_one_or_none() if user.customer_id else None

        if customer:
            name = customer.full_name or customer.name
        else:
            name = "Customer"

    payload = {
        "sub": user.email,
        "user_id": user.user_id,
        "name": name,
        "email": user.email,
        "role": user.role,
        "vendor_id": user.vendor_id,
        "customer_id": user.customer_id,
        "vendor_status": vendor_status
    }

    token = create_access_token(payload)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": payload
    }


def register_vendor(
    db: Session,
    business_name: str,
    owner_name: str,
    email: str,
    phone: str,
    category: str,
    password: str
) -> Dict[str, Any]:
    """
    Registers a new vendor with 'pending' status and creates linked User credentials.
    Duplicate email returns 409 Conflict.
    """
    clean_email = validate_email_format(email)
    validate_password_complexity(password)

    if not business_name or not business_name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Business name is required")
    if not owner_name or not owner_name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Owner name is required")

    # Check duplicate email in users and vendors
    existing_user = db.execute(
        select(User).where(func.lower(User.email) == clean_email)
    ).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{clean_email}' is already registered"
        )

    existing_vendor = db.execute(
        select(Vendor).where(func.lower(Vendor.email) == clean_email)
    ).scalar_one_or_none()
    if existing_vendor:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{clean_email}' is already registered with another vendor"
        )

    # Create Vendor with 'pending' status
    vendor = Vendor(
        business_name=business_name.strip(),
        owner_name=owner_name.strip(),
        email=clean_email,
        phone=phone.strip() if phone else "N/A",
        category=category.strip() if category else "General",
        status="pending"
    )
    db.add(vendor)
    db.flush()

    # Create linked User
    user = User(
        email=clean_email,
        password_hash=get_password_hash(password),
        role="vendor",
        vendor_id=vendor.vendor_id,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(vendor)
    db.refresh(user)

    return {
        "message": "Registered. Waiting for admin approval",
        "vendor_id": vendor.vendor_id,
        "email": vendor.email,
        "business_name": vendor.business_name,
        "status": "pending"
    }


def register_customer(
    db: Session,
    full_name: str,
    email: str,
    phone: Optional[str],
    address: Optional[str],
    city: Optional[str],
    password: str
) -> Dict[str, Any]:
    """
    Registers a new customer and creates linked User credentials.
    Duplicate email returns 409 Conflict.
    """
    clean_email = validate_email_format(email)
    validate_password_complexity(password)

    if not full_name or not full_name.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Full name is required")

    # Check duplicate email in users and customers
    existing_user = db.execute(
        select(User).where(func.lower(User.email) == clean_email)
    ).scalar_one_or_none()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{clean_email}' is already registered"
        )

    existing_customer = db.execute(
        select(Customer).where(func.lower(Customer.email) == clean_email)
    ).scalar_one_or_none()
    if existing_customer:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{clean_email}' is already registered"
        )

    # Create Customer record
    customer = Customer(
        name=full_name.strip(),
        full_name=full_name.strip(),
        email=clean_email,
        phone=phone.strip() if phone else None,
        address=address.strip() if address else None,
        city=city.strip() if city else None,
        customer_segment="Regular"
    )
    db.add(customer)
    db.flush()

    # Create linked User
    user = User(
        email=clean_email,
        password_hash=get_password_hash(password),
        role="customer",
        customer_id=customer.customer_id,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(customer)
    db.refresh(user)

    # Generate token immediately
    payload = {
        "sub": user.email,
        "user_id": user.user_id,
        "name": customer.full_name,
        "email": user.email,
        "role": "customer",
        "vendor_id": None,
        "customer_id": customer.customer_id,
        "vendor_status": None
    }
    token = create_access_token(payload)

    return {
        "message": "Customer registered successfully",
        "access_token": token,
        "token_type": "bearer",
        "user": payload
    }
