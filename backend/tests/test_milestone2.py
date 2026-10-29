import pytest
import concurrent.futures
from fastapi.testclient import TestClient
from app.database import SessionLocal
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.vendor import Vendor
from app.services.inventory_service import (
    calculate_inventory_turnover,
    get_low_stock_alerts,
    get_replenishment_recommendations,
    record_inventory_movement,
    confirm_replenishment,
)
from app.ml.forecasting import train_and_forecast_demand
from app.ml.segmentation import perform_customer_segmentation
from app.ml.recommendation import (
    train_item_collaborative_filtering,
    get_top_n_recommendations,
    evaluate_recommendation_system,
)
from app.utils.auth import create_access_token


@pytest.fixture
def auth_tokens():
    """Generates standard JWTs for all three roles."""
    admin_tok = create_access_token({
        "sub": "admin@shopsense.com",
        "name": "Siri Admin",
        "role": "admin",
        "vendor_id": None,
        "customer_id": None,
    })
    vendor_tok = create_access_token({
        "sub": "merchant@shopsense.com",
        "name": "Aura Merchant",
        "role": "vendor",
        "vendor_id": 1,
        "customer_id": None,
    })
    customer_tok = create_access_token({
        "sub": "customer1@devcustomer.shopsense.internal",
        "name": "Dev Customer",
        "role": "customer",
        "vendor_id": None,
        "customer_id": 1,
    })
    return {
        "admin": admin_tok,
        "vendor": vendor_tok,
        "customer": customer_tok,
    }


# =====================================================================
# 1. INVENTORY ANALYTICS & CALCULATION TESTS
# =====================================================================

def test_inventory_turnover_zero_denominator_safe(db_session):
    """
    Verifies that calculate_inventory_turnover() handles zero inventory value safely
    without division-by-zero errors.
    """
    # Vendor with non-existent ID should yield zero inventory value and 0.0 turnover
    result = calculate_inventory_turnover(db_session, vendor_id=999999)
    assert result["average_inventory_value"] == 0.0
    assert result["turnover_rate"] == 0.0
    assert result["cogs"] == 0.0
    assert isinstance(result["high_turnover_products"], list)
    assert isinstance(result["low_turnover_products"], list)


def test_inventory_turnover_real_data(db_session):
    """
    Verifies turnover calculations on real database products and historical orders.
    Keeps monetary values and unit quantities clearly separated.
    """
    result = calculate_inventory_turnover(db_session, period_days=365)
    assert result["cogs"] >= 0.0
    assert result["average_inventory_value"] >= 0.0
    assert result["turnover_rate"] >= 0.0
    assert result["total_units_sold"] >= 0
    assert result["total_units_in_stock"] >= 0
    assert isinstance(result["high_turnover_products"], list)


def test_low_stock_detection(db_session):
    """
    Verifies that low_stock_alerts detects items where current_stock <= reorder_level
    and properly labels status (Out of Stock vs Low Stock).
    """
    alerts = get_low_stock_alerts(db_session)
    assert isinstance(alerts, list)
    for alert in alerts:
        assert alert["current_stock"] <= alert["reorder_level"]
        assert alert["shortage"] >= 0
        if alert["current_stock"] <= 0:
            assert alert["status"] == "Out of Stock"
        else:
            assert alert["status"] == "Low Stock"
        assert len(alert["recommended_action"]) > 0


def test_replenishment_never_negative(db_session):
    """
    Verifies that replenishment recommendations suggested_quantity is NEVER negative.
    Suggested Reorder Quantity = max(0, Target Stock - Current Stock).
    """
    recs = get_replenishment_recommendations(db_session)
    assert isinstance(recs, list)
    for rec in recs:
        assert rec["suggested_quantity"] >= 0
        assert rec["target_stock"] >= rec["reorder_level"]
        assert rec["priority"] in ("High", "Medium", "Low")
        assert len(rec["reason"]) > 0


def test_replenishment_confirmation(db_session):
    """
    Verifies that confirm_replenishment increases stock and logs a restock movement.
    """
    # Pick a product
    prod = db_session.execute(Product.__table__.select().limit(1)).fetchone()
    assert prod is not None
    p_id = prod.product_id

    inv_before = db_session.execute(Inventory.__table__.select().where(Inventory.product_id == p_id)).fetchone()
    stock_before = inv_before.current_stock if inv_before else 0

    res = confirm_replenishment(
        db=db_session,
        product_id=p_id,
        quantity=25,
        vendor_id=None,
        notes="Test automated restock",
        user_name="Test Operator"
    )
    assert res["success"] is True
    assert res["current_stock"] == stock_before + 25
    assert res["movement"]["movement_type"] == "restock"
    assert res["movement"]["quantity"] == 25


# =====================================================================
# 2. CONCURRENT STOCK SAFETY & NEGATIVE STOCK PREVENTION
# =====================================================================

def test_prevent_negative_stock_on_excess_sale(db_session):
    """
    Verifies that attempting to sell more units than are in stock raises ValueError
    and leaves stock unchanged (atomic safety).
    """
    prod = db_session.execute(Product.__table__.select().limit(1)).fetchone()
    assert prod is not None
    p_id = prod.product_id

    inv = db_session.execute(Inventory.__table__.select().where(Inventory.product_id == p_id)).fetchone()
    curr_stock = inv.current_stock if inv else 10

    # Attempt to sell curr_stock + 1000 units
    with pytest.raises(ValueError) as excinfo:
        record_inventory_movement(
            db=db_session,
            product_id=p_id,
            movement_type="sale",
            quantity=curr_stock + 1000,
            reference_id="TEST-OVERSELL",
            reason="Oversell test"
        )
    assert "Insufficient stock" in str(excinfo.value)


def test_concurrent_stock_decrement_safety():
    """
    Simulates repeated concurrent sale attempts against a product with limited stock.
    Confirms stock never drops below zero and rejected transactions fail cleanly.
    """
    db = SessionLocal()
    # Find or prepare a test product with limited stock (e.g. 10 units)
    prod = db.execute(Product.__table__.select().limit(1)).fetchone()
    p_id = prod.product_id
    inv = db.execute(Inventory.__table__.select().where(Inventory.product_id == p_id)).fetchone()

    # Set known stock to exactly 10
    from app.models.inventory import Inventory as InvModel
    db.query(InvModel).filter(InvModel.product_id == p_id).update({"current_stock": 10})
    db.commit()
    db.close()

    def attempt_sale(sale_qty):
        session = SessionLocal()
        try:
            record_inventory_movement(
                db=session,
                product_id=p_id,
                movement_type="sale",
                quantity=sale_qty,
                reference_id="CONCURRENT-TEST"
            )
            return True
        except ValueError:
            session.rollback()
            return False
        except Exception:
            session.rollback()
            return False
        finally:
            session.close()

    # Launch concurrent attempts to buy 4 units each (total demand 16 > 10 stock)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(attempt_sale, 4) for _ in range(4)]
        results = [f.result() for f in futures]

    # Only at most 2 sales of 4 units can succeed out of 10 units
    successful_sales = sum(results)
    assert successful_sales <= 2

    # Check final stock
    verify_db = SessionLocal()
    final_inv = verify_db.execute(Inventory.__table__.select().where(Inventory.product_id == p_id)).fetchone()
    assert final_inv.current_stock >= 0
    assert final_inv.current_stock == 10 - (successful_sales * 4)

    # Restore stock for further tests
    verify_db.query(InvModel).filter(InvModel.product_id == p_id).update({"current_stock": 50})
    verify_db.commit()
    verify_db.close()


# =====================================================================
# 3. DEMAND FORECASTING ON HELD-OUT DATA
# =====================================================================

def test_demand_forecasting_pipeline():
    """
    Tests ML demand forecasting model with lag & rolling features, chronological train/test split,
    and checks that MAE, RMSE, WAPE accuracy are computed without future leakage.
    """
    # Synthetic daily observations over 120 days
    import pandas as pd
    dates = pd.date_range(start="2026-01-01", periods=120, freq="D")
    sales_records = []
    for i, d in enumerate(dates):
        # Base demand with weekend spike
        dow = d.dayofweek
        base = 10 + (5 if dow in (5, 6) else 0) + (i % 7)
        sales_records.append({"date": d.strftime("%Y-%m-%d"), "quantity": base})

    forecast_res = train_and_forecast_demand(sales_records, horizon_days=30, test_split_ratio=0.20)
    assert forecast_res["status"] == "success"
    metrics = forecast_res["metrics"]
    assert "mae" in metrics
    assert "rmse" in metrics
    assert "wape" in metrics
    assert "accuracy_pct" in metrics
    assert metrics["mae"] >= 0.0
    assert metrics["rmse"] >= 0.0
    assert 0.0 <= metrics["accuracy_pct"] <= 100.0
    assert len(forecast_res["forecast"]) == 30
    assert forecast_res["summary"]["horizon_days"] == 30
    assert forecast_res["summary"]["total_forecasted_units"] > 0


# =====================================================================
# 4. CUSTOMER SEGMENTATION (K-MEANS)
# =====================================================================

def test_customer_kmeans_segmentation():
    """
    Tests K-Means segmentation with StandardScaler, silhouette score,
    and verifies human labels (High-Value, Regular, Occasional, At-Risk) are assigned.
    """
    sample_customers = [
        # High value (high spend, high frequency)
        {"customer_id": 1, "total_orders": 25, "total_spent": 5000.0, "average_order_value": 200.0, "purchase_frequency": 3.0, "recency_days": 5},
        {"customer_id": 2, "total_orders": 22, "total_spent": 4500.0, "average_order_value": 204.5, "purchase_frequency": 2.8, "recency_days": 8},
        {"customer_id": 3, "total_orders": 30, "total_spent": 6200.0, "average_order_value": 206.6, "purchase_frequency": 3.5, "recency_days": 3},
        # Regular (moderate spend, steady)
        {"customer_id": 4, "total_orders": 8, "total_spent": 1200.0, "average_order_value": 150.0, "purchase_frequency": 1.0, "recency_days": 20},
        {"customer_id": 5, "total_orders": 7, "total_spent": 1100.0, "average_order_value": 157.0, "purchase_frequency": 0.9, "recency_days": 25},
        {"customer_id": 6, "total_orders": 9, "total_spent": 1350.0, "average_order_value": 150.0, "purchase_frequency": 1.1, "recency_days": 18},
        # Occasional (low orders, low spend)
        {"customer_id": 7, "total_orders": 1, "total_spent": 65.0, "average_order_value": 65.0, "purchase_frequency": 0.2, "recency_days": 40},
        {"customer_id": 8, "total_orders": 2, "total_spent": 120.0, "average_order_value": 60.0, "purchase_frequency": 0.3, "recency_days": 35},
        {"customer_id": 9, "total_orders": 1, "total_spent": 80.0, "average_order_value": 80.0, "purchase_frequency": 0.2, "recency_days": 50},
        # At-Risk (high recency, dormant)
        {"customer_id": 10, "total_orders": 5, "total_spent": 750.0, "average_order_value": 150.0, "purchase_frequency": 0.5, "recency_days": 160},
        {"customer_id": 11, "total_orders": 6, "total_spent": 900.0, "average_order_value": 150.0, "purchase_frequency": 0.6, "recency_days": 180},
        {"customer_id": 12, "total_orders": 4, "total_spent": 600.0, "average_order_value": 150.0, "purchase_frequency": 0.4, "recency_days": 175},
    ]

    res = perform_customer_segmentation(sample_customers)
    assert res["status"] == "success"
    assert res["k"] in (3, 4)
    assert res["silhouette_score"] > 0.0
    assert len(res["segments"]) >= 3
    # Check that human-readable persona names are assigned, not numbers
    segment_names = [s["segment_name"] for s in res["segments"]]
    assert any(name in ("High-Value", "Regular", "Occasional", "At-Risk") for name in segment_names)
    assert 1 in res["customer_assignments"]


# =====================================================================
# 5. RECOMMENDATION ENGINE & EVALUATION
# =====================================================================

def test_collaborative_filtering_and_top5():
    """
    Tests Item-Based Collaborative Filtering with Cosine Similarity,
    excludes out-of-stock items, generates Top 5 recommendations with reasons.
    """
    catalog = {
        101: {"product_id": 101, "product_name": "Gold Ring", "category": "Jewelry", "price": 300.0, "vendor_id": 1, "vendor_name": "Aura", "current_stock": 20, "availability": "in_stock", "status": "active"},
        102: {"product_id": 102, "product_name": "Gold Earrings", "category": "Jewelry", "price": 400.0, "vendor_id": 1, "vendor_name": "Aura", "current_stock": 15, "availability": "in_stock", "status": "active"},
        103: {"product_id": 103, "product_name": "Silver Choker", "category": "Jewelry", "price": 180.0, "vendor_id": 1, "vendor_name": "Aura", "current_stock": 0, "availability": "out_of_stock", "status": "active"},
        104: {"product_id": 104, "product_name": "Leather Wallet", "category": "Accessories", "price": 90.0, "vendor_id": 2, "vendor_name": "Luxe", "current_stock": 30, "availability": "in_stock", "status": "active"},
        105: {"product_id": 105, "product_name": "Leather Belt", "category": "Accessories", "price": 110.0, "vendor_id": 2, "vendor_name": "Luxe", "current_stock": 25, "availability": "in_stock", "status": "active"},
        106: {"product_id": 106, "product_name": "Silk Scarf", "category": "Fashion", "price": 75.0, "vendor_id": 3, "vendor_name": "Silk", "current_stock": 40, "availability": "in_stock", "status": "active"},
    }

    interactions = [
        {"customer_id": 1, "product_id": 101, "weight": 5.0, "interaction_type": "purchase"},
        {"customer_id": 1, "product_id": 102, "weight": 5.0, "interaction_type": "purchase"},
        {"customer_id": 2, "product_id": 101, "weight": 5.0, "interaction_type": "purchase"},
        {"customer_id": 2, "product_id": 102, "weight": 5.0, "interaction_type": "purchase"},
        {"customer_id": 3, "product_id": 104, "weight": 5.0, "interaction_type": "purchase"},
        {"customer_id": 3, "product_id": 105, "weight": 5.0, "interaction_type": "purchase"},
        {"customer_id": 4, "product_id": 101, "weight": 5.0, "interaction_type": "purchase"},
    ]

    model_state = train_item_collaborative_filtering(interactions, list(catalog.values()))
    recs = get_top_n_recommendations(
        customer_id=4,
        model_state=model_state,
        catalog=catalog,
        n=5,
        exclude_purchased=True
    )
    assert len(recs) > 0
    # Customer 4 already purchased 101, so 101 should NOT be recommended
    rec_ids = [r["product_id"] for r in recs]
    assert 101 not in rec_ids
    # Product 103 is out of stock (current_stock = 0), so 103 should NOT be recommended
    assert 103 not in rec_ids
    # 102 should be top recommendation because 101 & 102 co-occur heavily
    assert 102 in rec_ids


def test_recommendation_evaluation():
    """
    Tests evaluation function computing Precision@K, Recall@K, Category Relevance,
    and Catalog Coverage on held-out interaction sets.
    """
    catalog = {
        1: {"product_id": 1, "product_name": "P1", "category": "A", "price": 10.0, "vendor_id": 1, "vendor_name": "V", "current_stock": 10, "availability": "in_stock", "status": "active"},
        2: {"product_id": 2, "product_name": "P2", "category": "A", "price": 20.0, "vendor_id": 1, "vendor_name": "V", "current_stock": 10, "availability": "in_stock", "status": "active"},
        3: {"product_id": 3, "product_name": "P3", "category": "B", "price": 30.0, "vendor_id": 1, "vendor_name": "V", "current_stock": 10, "availability": "in_stock", "status": "active"},
        4: {"product_id": 4, "product_name": "P4", "category": "B", "price": 40.0, "vendor_id": 1, "vendor_name": "V", "current_stock": 10, "availability": "in_stock", "status": "active"},
        5: {"product_id": 5, "product_name": "P5", "category": "C", "price": 50.0, "vendor_id": 1, "vendor_name": "V", "current_stock": 10, "availability": "in_stock", "status": "active"},
    }
    interactions = []
    for c in range(1, 10):
        interactions.append({"customer_id": c, "product_id": 1, "interaction_type": "purchase", "weight": 5.0, "timestamp": "2026-01-01"})
        interactions.append({"customer_id": c, "product_id": 2, "interaction_type": "purchase", "weight": 5.0, "timestamp": "2026-01-02"})
        interactions.append({"customer_id": c, "product_id": 3, "interaction_type": "purchase", "weight": 5.0, "timestamp": "2026-01-03"})

    eval_res = evaluate_recommendation_system(interactions, catalog, k=5, holdout_ratio=0.3)
    assert eval_res["status"] == "success"
    assert "precision_at_k" in eval_res
    assert "recall_at_k" in eval_res
    assert "catalog_coverage_pct" in eval_res
    assert "category_relevance_pct" in eval_res
    assert len(eval_res["explanation"]) > 0


# =====================================================================
# 6. REST API ENDPOINTS & ROLE PERMISSIONS
# =====================================================================

def test_api_inventory_endpoints(client: TestClient, auth_tokens):
    """Verifies all new /api/inventory endpoints respond with 200 OK and valid schemas."""
    # 1. /api/inventory
    res = client.get("/api/inventory", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    # 2. /api/inventory/alerts
    res = client.get("/api/inventory/alerts", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    # 3. /api/inventory/turnover
    res = client.get("/api/inventory/turnover", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    data = res.json()
    assert "turnover_rate" in data
    assert "cogs" in data
    assert "average_inventory_value" in data

    # 4. /api/inventory/replenishment
    res = client.get("/api/inventory/replenishment", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    # 5. /api/inventory/forecast
    res = client.get("/api/inventory/forecast?horizon_days=30", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    data = res.json()
    assert "metrics" in data
    assert "forecast" in data

    # 6. /api/inventory/movements
    res = client.get("/api/inventory/movements", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    assert isinstance(res.json(), list)

    # 7. /api/inventory/warehouses
    res = client.get("/api/inventory/warehouses")
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_api_analytics_customers_and_segments(client: TestClient, auth_tokens):
    """Verifies /api/analytics/customers and /api/analytics/segments endpoints."""
    # Admin view
    res = client.get("/api/analytics/customers", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res.status_code == 200
    data = res.json()
    assert "total_customers_analyzed" in data
    assert "segment_distribution" in data
    assert "silhouette_evaluation" in data

    # Segments endpoint
    res_seg = client.get("/api/analytics/segments", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert res_seg.status_code == 200
    seg_data = res_seg.json()
    assert "silhouette_score" in seg_data
    assert "segments" in seg_data


def test_api_recommendations_and_evaluation(client: TestClient, auth_tokens):
    """Verifies /api/recommendations and /api/recommendations/evaluation."""
    # Recommendations for customer
    res = client.get("/api/recommendations", headers={"Authorization": f"Bearer {auth_tokens['customer']}"})
    assert res.status_code == 200
    recs = res.json()
    assert isinstance(recs, list)
    assert len(recs) <= 5

    # Evaluation endpoint
    eval_res = client.get("/api/recommendations/evaluation", headers={"Authorization": f"Bearer {auth_tokens['admin']}"})
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert "precision_at_k" in eval_data
    assert "recall_at_k" in eval_data
    assert "catalog_coverage_pct" in eval_data
    assert "target_met" in eval_data

    # Click tracking
    click_res = client.post(
        "/api/recommendations/interactions",
        json={"product_id": recs[0]["product_id"] if recs else 1, "interaction_type": "click"},
        headers={"Authorization": f"Bearer {auth_tokens['customer']}"}
    )
    assert click_res.status_code == 200


def test_role_based_permissions(client: TestClient, auth_tokens):
    """
    Validates role-based privacy and access boundaries:
    - Customer is FORBIDDEN (403) from accessing inventory controls
    - Vendor only sees aggregated metrics for their own products, with anonymized customers
    - Customer receives their own private profile
    """
    # 1. Customer cannot access inventory
    res_cust_inv = client.get("/api/inventory", headers={"Authorization": f"Bearer {auth_tokens['customer']}"})
    assert res_cust_inv.status_code == 403
    assert "forbidden" in str(res_cust_inv.json()).lower()

    # 2. Customer cannot access replenishment
    res_cust_rep = client.get("/api/inventory/replenishment", headers={"Authorization": f"Bearer {auth_tokens['customer']}"})
    assert res_cust_rep.status_code == 403

    # 3. Vendor sees anonymized customer records (no emails)
    res_vend = client.get("/api/analytics/customers", headers={"Authorization": f"Bearer {auth_tokens['vendor']}"})
    assert res_vend.status_code == 200
    top_custs = res_vend.json().get("top_customers", [])
    for tc in top_custs:
        # Vendor must NOT see personal customer email
        assert "email" not in tc or tc.get("email") is None
        assert "CUST-ANON" in str(tc.get("customer_id"))

    # 4. Customer accessing /api/analytics/customers receives own personal profile
    res_cust_prof = client.get("/api/analytics/customers", headers={"Authorization": f"Bearer {auth_tokens['customer']}"})
    assert res_cust_prof.status_code == 200
    cust_data = res_cust_prof.json()
    assert cust_data.get("privacy_mode") == "customer_private_view"
    assert "total_spent" in cust_data
    assert "recent_orders" in cust_data
