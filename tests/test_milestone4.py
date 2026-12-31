"""
Milestone 4 Integration, Regression, and Performance Test Suite.
Covers /system-status, /executive, /sales/*, /admin/model-health,
forecast regression (output length 30), recommendation regression (non-empty),
100K vectorized KPI computation, config, and logging.
"""

import os
import sys
from pathlib import Path
import pandas as pd
import pytest
from starlette.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import (
    MAX_RECORDS,
    PROJECT_VERSION,
    SYSTEM_LOG_PATH,
    TRANSACTIONS_100K_PATH,
)
from api.main import app
from api.cache import data_cache
from api.analytics_kpis import kpi_cache, compute_vectorized_kpis
from api.forecast_routes import load_forecast_model


@pytest.fixture(scope="module")
def client():
    """Initializes FastAPI TestClient with all caches and ML models loaded."""
    data_cache.ensure_loaded()
    load_forecast_model()
    kpi_cache.ensure_loaded()
    return TestClient(app)


# -------------------------------------------------------------
# 1. Config, 100K Dataset & Logging Tests
# -------------------------------------------------------------
def test_production_config():
    assert PROJECT_VERSION == "1.0.0"
    assert MAX_RECORDS == 100000
    assert TRANSACTIONS_100K_PATH.exists(), "data/transactions_100k.csv must exist"


def test_100k_dataset_schema_and_volume():
    df = pd.read_csv(TRANSACTIONS_100K_PATH)
    assert len(df) == 100000
    for col in ("transaction_id", "product_id", "sales", "vendor"):
        assert col in df.columns


def test_vectorized_kpi_computation():
    kpi_cache.ensure_loaded()
    res = compute_vectorized_kpis(kpi_cache.df_transactions_100k)
    assert res["transaction_count"] == 100000
    assert res["revenue"] > 0
    assert res["average_sales"] > 0
    assert res["top_vendor"] != "N/A"


# -------------------------------------------------------------
# 2. Integration Tests: /system-status, /executive, /sales, /admin
# -------------------------------------------------------------
def test_system_status_endpoint(client: TestClient):
    resp = client.get("/system-status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["version"] == "1.0.0"
    assert "checks" in data

    checks = data["checks"]
    assert checks["api"]["healthy"] is True
    assert checks["models"]["healthy"] is True
    assert checks["mlflow"]["tracking_db_present"] is True
    assert checks["dashboard"]["healthy"] is True
    assert checks["docs"]["healthy"] is True
    assert checks["docs"]["present_count"] == 6
    assert checks["dataset_100k"]["transaction_count"] == 100000
    assert checks["swagger"]["enabled"] is True


def test_executive_endpoint(client: TestClient):
    resp = client.get("/executive")
    assert resp.status_code == 200
    data = resp.json()
    assert data["revenue"] > 0
    assert data["average_sales"] > 0
    assert isinstance(data["top_vendor"], str) and len(data["top_vendor"]) > 0
    assert data["transaction_count"] == 100000


def test_sales_endpoints(client: TestClient):
    summary = client.get("/sales/summary")
    assert summary.status_code == 200
    assert summary.json()["transaction_count"] == 100000

    vendors = client.get("/sales/vendors")
    assert vendors.status_code == 200
    assert len(vendors.json()) > 0

    trends = client.get("/sales/trends")
    assert trends.status_code == 200
    assert len(trends.json()) > 0

    top_prods = client.get("/sales/top-products?limit=5")
    assert top_prods.status_code == 200
    assert len(top_prods.json()) == 5


def test_admin_model_health_endpoint(client: TestClient):
    resp = client.get("/admin/model-health")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data["mae"], float)
    assert data["mae"] >= 0.0
    assert data["threshold"] == 300.0
    expected_status = "Retraining Required" if data["mae"] > 300.0 else "Model Healthy"
    assert data["model_status"] == expected_status
    assert SYSTEM_LOG_PATH.exists() and SYSTEM_LOG_PATH.stat().st_size > 0


# -------------------------------------------------------------
# 3. Regression Tests: Forecast (length 30) & Recommendation (non-empty)
# -------------------------------------------------------------
def test_forecast_regression_length_30(client: TestClient):
    resp = client.get("/api/inventory/forecast?horizon_days=30")
    assert resp.status_code == 200
    data = resp.json()
    assert "forecast" in data
    assert len(data["forecast"]) == 30


def test_monthly_forecast_regression(client: TestClient):
    resp = client.get("/forecast/6")
    assert resp.status_code == 200
    data = resp.json()
    assert data["month"] == 6
    assert data["forecasted_units"] > 0
    assert data["forecasted_revenue"] > 0


def test_recommendation_regression_non_empty(client: TestClient):
    resp = client.get("/recommend/1?limit=5")
    assert resp.status_code == 200
    data = resp.json()
    assert "recommendations" in data
    assert len(data["recommendations"]) > 0

