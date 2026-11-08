import os
import sys
import pytest
from starlette.testclient import TestClient

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from api.main import app
from api.cache import data_cache
from api.forecast_routes import load_forecast_model


@pytest.fixture(scope="session")
def client():
    """Initializes TestClient and ensures data cache and model are loaded."""
    data_cache.ensure_loaded()
    load_forecast_model()
    return TestClient(app)


# -------------------------------------------------------------
# 1. Health Endpoint Tests
# -------------------------------------------------------------
def test_health_endpoint(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["cache_loaded"] is True
    assert data["model_loaded"] is True
    assert "timestamp" in data
    assert data["dataset_records"]["transactions"] > 0


# -------------------------------------------------------------
# 2. Revenue Analytics Endpoint Tests
# -------------------------------------------------------------
def test_revenue_analytics_endpoint(client: TestClient):
    resp = client.get("/analytics/revenue")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_revenue" in data
    assert data["total_revenue"] > 0
    assert data["total_orders"] > 0
    assert data["average_order_value"] > 0
    assert isinstance(data["monthly_trend"], list)
    assert len(data["monthly_trend"]) > 0

    first_month = data["monthly_trend"][0]
    assert "month" in first_month
    assert "revenue" in first_month
    assert "order_count" in first_month
    assert "growth_pct" in first_month


# -------------------------------------------------------------
# 3. Vendor Performance Endpoint Tests
# -------------------------------------------------------------
def test_vendor_performance_endpoint(client: TestClient):
    resp = client.get("/analytics/vendor-performance")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0

    # Verify descending rank ordering
    first_vendor = data[0]
    assert first_vendor["rank"] == 1
    assert "revenue" in first_vendor
    assert "orders" in first_vendor
    assert "market_share_pct" in first_vendor

    for i in range(len(data) - 1):
        assert data[i]["revenue"] >= data[i + 1]["revenue"], "Vendors should be ranked by revenue descending"


# -------------------------------------------------------------
# 4. Marketplace Benchmarking Endpoint Tests
# -------------------------------------------------------------
def test_marketplace_benchmarking_endpoint(client: TestClient):
    resp = client.get("/analytics/benchmark")
    assert resp.status_code == 200
    data = resp.json()
    assert data["marketplace_avg_revenue"] > 0
    assert data["total_vendors"] > 0
    assert isinstance(data["vendors"], list)

    for v in data["vendors"]:
        assert 0.0 <= v["percentile"] <= 100.0
        assert "diff_from_avg" in v
        assert "ratio_to_avg" in v
        assert v["status"] in ["outperforming", "lagging", "average"]


# -------------------------------------------------------------
# 5. Customer Intelligence Endpoint Tests
# -------------------------------------------------------------
def test_customer_intelligence_endpoint(client: TestClient):
    resp = client.get("/analytics/customers")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_customers"] > 0
    assert data["average_spend"] > 0
    assert data["total_spend"] > 0
    assert isinstance(data["segments"], list)
    assert len(data["segments"]) > 0

    seg_names = [s["segment"] for s in data["segments"]]
    assert any("High-Value" in s or "Regular" in s or "Occasional" in s for s in seg_names)


# -------------------------------------------------------------
# 6. Forecasting Endpoint Tests & Input Validation
# -------------------------------------------------------------
@pytest.mark.parametrize("valid_month", [1, 6, 11, 12])
def test_forecast_valid_months(client: TestClient, valid_month: int):
    resp = client.get(f"/forecast/{valid_month}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["month"] == valid_month
    assert data["forecasted_units"] > 0
    assert data["forecasted_revenue"] > 0
    assert data["confidence_interval"]["lower"] <= data["confidence_interval"]["upper"]
    assert "model_source" in data


@pytest.mark.parametrize("invalid_month", [0, 13, -5, 99])
def test_forecast_invalid_months_validation(client: TestClient, invalid_month: int):
    resp = client.get(f"/forecast/{invalid_month}")
    assert resp.status_code == 422, "Invalid month should return 422 Unprocessable Entity"


# -------------------------------------------------------------
# 7. Recommendation Endpoint Tests & Logic
# -------------------------------------------------------------
def test_recommendation_existing_customer(client: TestClient):
    resp = client.get("/recommend/1")
    assert resp.status_code == 200
    data = resp.json()
    assert data["customer_id"] == 1
    assert len(data["recommendations"]) == 5
    rec = data["recommendations"][0]
    assert "product_id" in rec
    assert "product_name" in rec
    assert "category" in rec
    assert "score" in rec
    assert "reason" in rec


def test_recommendation_cold_start_fallback(client: TestClient):
    # Customer 9999 has no historical transactions
    resp = client.get("/recommend/9999")
    assert resp.status_code == 200
    data = resp.json()
    assert data["customer_id"] == 9999
    assert len(data["recommendations"]) == 5
    assert "Cold Start" in data["strategy"] or "Fallback" in data["strategy"]


def test_recommendation_invalid_id_validation(client: TestClient):
    resp = client.get("/recommend/-1")
    assert resp.status_code in [400, 422]


# -------------------------------------------------------------
# 8. Cache Refresh Endpoint Test
# -------------------------------------------------------------
def test_cache_refresh_endpoint(client: TestClient):
    resp = client.post("/refresh")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"


# -------------------------------------------------------------
# 9. Acceptance Criteria: Data Consistency Parity Test (>= 99%)
# -------------------------------------------------------------
def test_data_consistency_against_raw_storage(client: TestClient):
    # 1. API values
    rev_api = client.get("/analytics/revenue").json()["total_revenue"]
    orders_api = client.get("/analytics/revenue").json()["total_orders"]
    cust_api = client.get("/analytics/customers").json()["total_customers"]

    # 2. Raw CSV ground truth
    df_tx = data_cache.df_transactions
    df_valid = df_tx[(df_tx["status"].str.lower() != "cancelled") & (df_tx["amount"] > 0)]
    csv_rev = round(float(df_valid["amount"].sum()), 2)
    csv_orders = int(len(df_valid))
    csv_cust = int(len(data_cache.df_customers))

    # Assert 100% numerical match
    assert abs(rev_api - csv_rev) < 0.01, f"Revenue mismatch: API={rev_api}, CSV={csv_rev}"
    assert orders_api == csv_orders, f"Orders mismatch: API={orders_api}, CSV={csv_orders}"
    assert cust_api == csv_cust, f"Customer mismatch: API={cust_api}, CSV={csv_cust}"


# -------------------------------------------------------------
# 10. Automated Workflow Scheduled Jobs Execution Test
# -------------------------------------------------------------
def test_workflow_scheduler_jobs():
    from workflows.scheduler import data_refresh_job, metric_recomputation_job, report_generation_job
    
    r_refresh = data_refresh_job()
    assert r_refresh["transactions_loaded"] > 0

    r_metrics = metric_recomputation_job()
    assert r_metrics["total_revenue"] > 0
    assert r_metrics["vendors_benchmarked"] > 0

    r_report = report_generation_job()
    assert os.path.exists(r_report["json_report"])
    assert os.path.exists(r_report["md_report"])

