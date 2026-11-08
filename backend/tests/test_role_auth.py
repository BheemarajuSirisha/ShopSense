import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.utils.auth import SEED_ADMIN_PASSWORD, SEED_DEMO_PASSWORD

client = TestClient(app)


def test_login_admin():
    """Tests admin login with valid credentials."""
    res = client.post("/auth/login", json={
        "email": "admin@shopsense.com",
        "password": SEED_ADMIN_PASSWORD
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == "admin"
    assert data["user"]["email"] == "admin@shopsense.com"


def test_login_vendor():
    """Tests vendor login with valid credentials."""
    res = client.post("/auth/login", json={
        "email": "vendor@shopsense.com",
        "password": SEED_DEMO_PASSWORD
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["role"] == "vendor"
    assert data["user"]["vendor_id"] is not None


def test_login_customer():
    """Tests customer login with valid credentials."""
    res = client.post("/auth/login", json={
        "email": "customer@shopsense.com",
        "password": SEED_DEMO_PASSWORD
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["role"] == "customer"
    assert data["user"]["customer_id"] is not None


def test_login_invalid_password():
    """Tests login rejection with invalid password."""
    res = client.post("/auth/login", json={
        "email": "admin@shopsense.com",
        "password": "WrongPassword999"
    })
    assert res.status_code == 401
    assert "Invalid email or password" in res.text


def test_register_vendor_and_duplicate_email():
    """Tests vendor registration, pending status, and 409 conflict on duplicate email."""
    test_email = "new_artisan_test@example.com"
    payload = {
        "business_name": "Artisan Test Workshop",
        "owner_name": "Test Artisan",
        "email": test_email,
        "phone": "+91 9988776655",
        "category": "Jewelry & Luxury",
        "password": "SecurePassword123"
    }

    # First registration should succeed with status 'pending'
    res = client.post("/auth/register/vendor", json=payload)
    if res.status_code == 409:
        # Already created in prior run, verify duplicate rejection
        pass
    else:
        assert res.status_code == 201
        data = res.json()
        assert data["status"] == "pending"
        assert "Waiting for admin approval" in data["message"]

    # Duplicate registration must return 409 Conflict
    res_dup = client.post("/auth/register/vendor", json=payload)
    assert res_dup.status_code == 409


def test_register_vendor_weak_password():
    """Tests that weak passwords are rejected during registration."""
    res = client.post("/auth/register/vendor", json={
        "business_name": "Weak Pass Workshop",
        "owner_name": "Weak Pass Owner",
        "email": "weak_pass@example.com",
        "phone": "+91 9988776655",
        "category": "Fashion",
        "password": "short"  # Less than 8 chars
    })
    assert res.status_code in [400, 422]


def test_register_customer_and_duplicate():
    """Tests customer registration and duplicate email check."""
    cust_email = "new_customer_pytest@example.com"
    payload = {
        "full_name": "Pytest Shopper",
        "email": cust_email,
        "phone": "+91 9123456789",
        "address": "123 Test Street",
        "city": "Bengaluru",
        "password": "CustomerPassword123"
    }

    res = client.post("/auth/register/customer", json=payload)
    if res.status_code == 409:
        pass
    else:
        assert res.status_code == 201
        data = res.json()
        assert "access_token" in data
        assert data["user"]["role"] == "customer"

    # Duplicate must return 409
    res_dup = client.post("/auth/register/customer", json=payload)
    assert res_dup.status_code == 409


def test_get_me_endpoint():
    """Tests GET /auth/me returns the decoded authenticated profile."""
    login_res = client.post("/auth/login", json={
        "email": "admin@shopsense.com",
        "password": SEED_ADMIN_PASSWORD
    })
    token = login_res.json()["access_token"]

    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["role"] == "admin"
    assert res.json()["email"] == "admin@shopsense.com"


def test_role_restrictions_customer_blocked_from_inventory():
    """Tests that customers are strictly forbidden from accessing inventory controls."""
    login_res = client.post("/auth/login", json={
        "email": "customer@shopsense.com",
        "password": SEED_DEMO_PASSWORD
    })
    cust_token = login_res.json()["access_token"]

    res_inv = client.get("/inventory", headers={"Authorization": f"Bearer {cust_token}"})
    assert res_inv.status_code == 403

    res_alerts = client.get("/inventory/alerts", headers={"Authorization": f"Bearer {cust_token}"})
    assert res_alerts.status_code == 403

    res_prod = client.post("/products", json={
        "product_name": "Hacked Product",
        "category": "Jewelry",
        "price": 100.0,
        "stock": 10,
        "vendor_id": 1
    }, headers={"Authorization": f"Bearer {cust_token}"})
    assert res_prod.status_code == 403


def test_vendor_data_isolation():
    """Tests that vendors can only access and view inventory for their own vendor_id."""
    v_res = client.post("/auth/login", json={
        "email": "vendor@shopsense.com",
        "password": SEED_DEMO_PASSWORD
    })
    v_data = v_res.json()
    token = v_data["access_token"]
    my_vendor_id = v_data["user"]["vendor_id"]

    inv_res = client.get("/inventory", headers={"Authorization": f"Bearer {token}"})
    assert inv_res.status_code == 200
    items = inv_res.json()
    # All returned items must belong only to this vendor
    for item in items:
        assert item["vendor_id"] == my_vendor_id


def test_customer_order_isolation():
    """Tests that customers only see their own transactions."""
    c_res = client.post("/auth/login", json={
        "email": "customer@shopsense.com",
        "password": SEED_DEMO_PASSWORD
    })
    c_data = c_res.json()
    cust_token = c_data["access_token"]
    my_customer_id = c_data["user"]["customer_id"]

    tx_res = client.get("/transactions", headers={"Authorization": f"Bearer {cust_token}"})
    assert tx_res.status_code == 200
    txns = tx_res.json()
    # If customer has placed orders, all must belong to this customer
    for txn in txns:
        if txn.get("customer_id") is not None:
            assert txn["customer_id"] == my_customer_id
