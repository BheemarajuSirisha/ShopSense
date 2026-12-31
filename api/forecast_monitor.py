"""
Real-time Analytics Validation & Model Health Monitor.
Computes MAE directly on held-out actual vs predicted forecast values (never hardcoded)
and enforces the threshold rule: MAE > 300 -> 'Retraining Required', else 'Model Healthy'.
"""

import pickle
from datetime import datetime, timezone
from typing import Any, Dict

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error

from backend.config import (
    FORECAST_MODEL_PATH,
    MAE_RETRAIN_THRESHOLD,
    SALES_HISTORY_PATH,
    TRANSACTIONS_PATH,
)
from track_inventory import prepare_training_data
from api.logger import get_system_logger

logger = get_system_logger("shopsense.forecast_monitor")


def evaluate_forecast_model_health() -> Dict[str, Any]:
    """
    Computes real forecast MAE comparing actual revenue/units against model predictions
    on a held-out chronological split. Returns health status without any hardcoded metrics.
    """
    data_path = SALES_HISTORY_PATH if SALES_HISTORY_PATH.exists() else TRANSACTIONS_PATH
    if not data_path.exists():
        logger.error("No sales history dataset available for forecast MAE validation.")
        return {
            "status": "Unavailable",
            "model_status": "Retraining Required",
            "mae": None,
            "rmse": None,
            "threshold": MAE_RETRAIN_THRESHOLD,
            "error": "Dataset missing",
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }

    X, y_units, y_rev, feature_cols, clean_df = prepare_training_data(str(data_path))
    if len(X) < 5:
        return {
            "status": "Insufficient Data",
            "model_status": "Retraining Required",
            "mae": None,
            "rmse": None,
            "threshold": MAE_RETRAIN_THRESHOLD,
            "sample_size": len(X),
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }

    split_idx = int(len(X) * 0.8)
    X_test = X.iloc[split_idx:]
    y_test_units = y_units.iloc[split_idx:]
    y_test_rev = y_rev.iloc[split_idx:]

    model = None
    model_source = "Missing"
    if FORECAST_MODEL_PATH.exists():
        with open(FORECAST_MODEL_PATH, "rb") as f:
            artifact = pickle.load(f)
            model = artifact.get("model")
            model_source = f"Artifact ({FORECAST_MODEL_PATH.name})"

    if model is None:
        logger.warning("Forecast model artifact missing; flagging Retraining Required.")
        return {
            "status": "Model Missing",
            "model_status": "Retraining Required",
            "mae": None,
            "rmse": None,
            "threshold": MAE_RETRAIN_THRESHOLD,
            "sample_size": int(len(X_test)),
            "model_source": model_source,
            "evaluated_at": datetime.now(timezone.utc).isoformat(),
        }

    y_pred_units = np.asarray(model.predict(X_test), dtype=float)
    unit_mae = float(mean_absolute_error(y_test_units, y_pred_units))
    unit_rmse = float(np.sqrt(mean_squared_error(y_test_units, y_pred_units)))

    # Also compute revenue-scale MAE using historical average unit price
    avg_unit_price = float(y_rev.sum() / max(float(y_units.sum()), 1.0))
    y_pred_rev = y_pred_units * avg_unit_price
    revenue_mae = float(mean_absolute_error(y_test_rev, y_pred_rev))

    # Apply Milestone 4 monitoring rule using real computed MAE
    model_status = "Retraining Required" if unit_mae > MAE_RETRAIN_THRESHOLD else "Model Healthy"

    logger.info(
        f"Forecast validation completed: unit_MAE={unit_mae:.4f}, "
        f"revenue_MAE={revenue_mae:.2f}, threshold={MAE_RETRAIN_THRESHOLD}, status={model_status}"
    )

    return {
        "status": "Evaluated",
        "model_status": model_status,
        "mae": round(unit_mae, 4),
        "revenue_mae": round(revenue_mae, 2),
        "rmse": round(unit_rmse, 4),
        "threshold": MAE_RETRAIN_THRESHOLD,
        "sample_size": int(len(X_test)),
        "model_source": model_source,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }

