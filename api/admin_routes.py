"""
Admin & System Monitoring router performing real runtime health checks
across API cache, ML model artifacts, MLflow registry/server, dashboards, docs,
logging, Docker configs, and real forecast MAE validation.
"""

import os
import socket
from datetime import datetime, timezone
from typing import Any, Dict

import pandas as pd
from fastapi import APIRouter, Request

from backend.config import (
    DATABASE_URL,
    DOCKERFILE_PATH,
    DOCKER_COMPOSE_PATH,
    DOCS_DIR,
    EXECUTIVE_DASHBOARD_PATH,
    FORECAST_MODEL_NAME,
    FORECAST_MODEL_PATH,
    LOCUST_STATS_PATH,
    MAIN_DASHBOARD_PATH,
    MLFLOW_DB_PATH,
    MLFLOW_TRACKING_URI,
    PROJECT_NAME,
    PROJECT_VERSION,
    SYSTEM_LOG_PATH,
    TRANSACTIONS_100K_PATH,
)
from api.cache import data_cache
from api.analytics_kpis import kpi_cache
import api.forecast_routes as forecast_routes
from api.forecast_monitor import evaluate_forecast_model_health
from api.logger import get_system_logger

router = APIRouter(tags=["Admin & System Monitoring"])
logger = get_system_logger("shopsense.admin_routes")

REQUIRED_DOCS = [
    "API_DOCUMENTATION.md",
    "ARCHITECTURE.md",
    "DEPLOYMENT_GUIDE.md",
    "OPERATIONS_MANUAL.md",
    "ANALYTICS_MODEL_DOCUMENTATION.md",
    "UAT_REPORT.md",
]


def _check_port(host: str, port: int, timeout: float = 0.25) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _check_mlflow_status() -> Dict[str, Any]:
    db_exists = MLFLOW_DB_PATH.exists()
    ui_reachable = _check_port("127.0.0.1", 5000)
    registry_reachable = False
    latest_version = None

    if db_exists:
        try:
            from mlflow.tracking import MlflowClient
            client = MlflowClient(tracking_uri=MLFLOW_TRACKING_URI)
            mv = client.get_model_version_by_alias(FORECAST_MODEL_NAME, "production")
            if mv is not None:
                registry_reachable = True
                latest_version = str(mv.version)
        except Exception as exc:
            logger.warning(f"MLflow registry query check encountered issue: {exc}")

    return {
        "healthy": db_exists and registry_reachable,
        "status": "Reachable" if (db_exists and registry_reachable) else ("DB Only" if db_exists else "Unavailable"),
        "tracking_db_present": db_exists,
        "model_registry_resolved": registry_reachable,
        "registered_model": f"{FORECAST_MODEL_NAME}@production v{latest_version}" if latest_version else None,
        "mlflow_ui_port_5000": "Listening" if ui_reachable else "Offline",
    }


def _check_docs_status() -> Dict[str, Any]:
    present = [doc for doc in REQUIRED_DOCS if (DOCS_DIR / doc).exists()]
    missing = [doc for doc in REQUIRED_DOCS if doc not in present]
    return {
        "healthy": len(missing) == 0,
        "status": "Complete" if not missing else f"Partial ({len(present)}/{len(REQUIRED_DOCS)})",
        "present_count": len(present),
        "total_required": len(REQUIRED_DOCS),
        "present_files": present,
        "missing_files": missing,
    }


def _read_real_locust_stats() -> Dict[str, Any]:
    """Reads reports/locust_stats.csv if present without ever fabricating results."""
    if not LOCUST_STATS_PATH.exists():
        return {
            "available": False,
            "status": "Not Run Yet",
            "message": "reports/locust_stats.csv not found. Run Locust manually to measure.",
        }
    try:
        df = pd.read_csv(LOCUST_STATS_PATH)
        agg = df[df["Name"].astype(str).str.strip() == "Aggregated"]
        row = agg.iloc[0] if not agg.empty else df.iloc[-1]
        p95_cols = [c for c in df.columns if "95%" in str(c)]
        p95_val = float(row[p95_cols[0]]) if p95_cols else None
        req_count = int(row.get("Request Count", 0))
        fail_count = int(row.get("Failure Count", 0))
        rps = round(float(row.get("Requests/s", 0.0)), 2)
        return {
            "available": True,
            "status": "Measured",
            "source": str(LOCUST_STATS_PATH),
            "request_count": req_count,
            "failure_count": fail_count,
            "p95_ms": p95_val,
            "requests_per_sec": rps,
        }
    except Exception as exc:
        logger.warning(f"Failed reading locust stats: {exc}")
        return {"available": False, "status": "Error Reading Report", "error": str(exc)}


@router.get("/system-status")
def get_system_status(request: Request) -> Dict[str, Any]:
    """
    Performs live runtime checks across all platform subsystems.
    Never returns hardcoded status strings; every flag reflects actual file/memory/service probes.
    """
    data_cache.ensure_loaded()
    kpi_cache.ensure_loaded()

    api_healthy = bool(data_cache.is_loaded and kpi_cache.is_loaded)
    model_artifact_exists = FORECAST_MODEL_PATH.exists()
    model_loaded_in_memory = (
        forecast_routes._FORECAST_MODEL is not None
        and len(forecast_routes._FORECAST_CACHE) > 0
    )
    models_healthy = bool(model_artifact_exists and model_loaded_in_memory)

    mlflow_check = _check_mlflow_status()
    docs_check = _check_docs_status()

    exec_dash_exists = EXECUTIVE_DASHBOARD_PATH.exists()
    main_dash_exists = MAIN_DASHBOARD_PATH.exists()
    dashboard_healthy = exec_dash_exists and main_dash_exists

    log_exists = SYSTEM_LOG_PATH.exists()
    dataset_100k_exists = TRANSACTIONS_100K_PATH.exists()
    tx_count = int(kpi_cache.kpis.get("transaction_count", 0))

    swagger_routes = [getattr(r, "path", "") for r in request.app.routes]
    swagger_enabled = "/docs" in swagger_routes

    docker_configured = DOCKERFILE_PATH.exists() and DOCKER_COMPOSE_PATH.exists()

    core_checks = [api_healthy, models_healthy, mlflow_check["healthy"], dashboard_healthy, docs_check["healthy"]]
    overall_status = "healthy" if all(core_checks) else "degraded"

    logger.info(f"System status check completed: overall={overall_status}, tx_count={tx_count}")

    return {
        "project": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "overall_status": overall_status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": {
            "api": {
                "healthy": api_healthy,
                "status": "Operational" if api_healthy else "Degraded",
                "m3_cache_loaded": data_cache.is_loaded,
                "kpi_100k_cache_loaded": kpi_cache.is_loaded,
            },
            "models": {
                "healthy": models_healthy,
                "status": "Loaded" if models_healthy else "Unavailable",
                "artifact_present": model_artifact_exists,
                "loaded_in_memory": model_loaded_in_memory,
                "precomputed_months": len(forecast_routes._FORECAST_CACHE),
            },
            "mlflow": mlflow_check,
            "dashboard": {
                "healthy": dashboard_healthy,
                "status": "Available" if dashboard_healthy else "Missing Files",
                "executive_dashboard_present": exec_dash_exists,
                "main_dashboard_present": main_dash_exists,
            },
            "docs": docs_check,
            "logging": {
                "healthy": log_exists,
                "status": "Active" if log_exists else "Uninitialized",
                "log_path": str(SYSTEM_LOG_PATH),
            },
            "dataset_100k": {
                "healthy": dataset_100k_exists and tx_count >= 100000,
                "status": "Loaded (100K+)" if tx_count >= 100000 else f"Loaded ({tx_count:,} rows)",
                "file_present": dataset_100k_exists,
                "transaction_count": tx_count,
            },
            "database_config": {
                "configured": bool(DATABASE_URL),
                "status": "Configured via Env" if DATABASE_URL else "Not Configured",
            },
            "swagger": {
                "enabled": swagger_enabled,
                "docs_url": "/docs",
            },
            "docker": {
                "configured": docker_configured,
                "dockerfile_present": DOCKERFILE_PATH.exists(),
                "compose_present": DOCKER_COMPOSE_PATH.exists(),
            },
        },
    }


@router.get("/admin/model-health")
def get_admin_model_health() -> Dict[str, Any]:
    """Returns real computed forecast MAE and health classification."""
    return evaluate_forecast_model_health()


@router.get("/admin/overview")
def get_admin_overview(request: Request) -> Dict[str, Any]:
    """
    Aggregates real runtime telemetry for the Admin Portal screen:
    system status, forecast MAE/model health, actual transaction count,
    measured Locust report if present, and Docker/Swagger status.
    """
    sys_status = get_system_status(request)
    model_health = evaluate_forecast_model_health()
    locust_stats = _read_real_locust_stats()

    return {
        "system_status": sys_status,
        "model_health": model_health,
        "transaction_count": sys_status["checks"]["dataset_100k"]["transaction_count"],
        "load_test": locust_stats,
        "docker": sys_status["checks"]["docker"],
        "swagger": sys_status["checks"]["swagger"],
    }
