import io
import csv
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error


def build_time_series_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Constructs calendar, lag, and rolling statistics features for time-series forecasting.
    Expects df with a DatetimeIndex and a 'demand' column.
    """
    df = df.copy()
    # Calendar features
    df["day_of_week"] = getattr(df.index, "day_of_week", df.index.dayofweek)
    df["day_of_month"] = df.index.day
    df["month"] = df.index.month
    df["quarter"] = df.index.quarter
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

    # Lag features
    df["lag_1"] = df["demand"].shift(1)
    df["lag_2"] = df["demand"].shift(2)
    df["lag_7"] = df["demand"].shift(7)
    df["lag_14"] = df["demand"].shift(14)

    # Rolling window statistics (closed on left to avoid lookahead leakage)
    df["rolling_mean_7"] = df["demand"].shift(1).rolling(window=7, min_periods=1).mean()
    df["rolling_std_7"] = df["demand"].shift(1).rolling(window=7, min_periods=1).std().fillna(0)
    df["rolling_mean_14"] = df["demand"].shift(1).rolling(window=14, min_periods=1).mean()

    # Drop early rows with NaN from lag_14
    df = df.dropna()
    return df


def train_and_forecast_demand(
    sales_records: List[Dict[str, Any]],
    horizon_days: int = 30,
    test_split_ratio: float = 0.20,
) -> Dict[str, Any]:
    """
    End-to-end demand forecasting using historical daily sales:
    1. Validates and resamples daily demand
    2. Builds non-leaking chronological features
    3. Performs chronological train/test split (no future leakage)
    4. Trains RandomForestRegressor
    5. Measures MAE, RMSE, and WAPE accuracy on held-out test data
    6. Generates forward predictions for horizon_days (7, 30, or 90)
    """
    if not sales_records or len(sales_records) < 14:
        return {
            "status": "insufficient_data",
            "message": "Insufficient historical sales records to train reliable demand forecast (minimum 14 daily observations required).",
            "metrics": {
                "mae": 0.0,
                "rmse": 0.0,
                "wape": 0.0,
                "accuracy_pct": 0.0,
                "target_met": False,
                "explanation": "Not enough chronological observations.",
            },
            "historical": [],
            "forecast": [],
            "summary": {
                "horizon_days": horizon_days,
                "total_forecasted_units": 0,
                "daily_average_forecast": 0.0,
            }
        }

    # Convert raw records to DataFrame
    raw_df = pd.DataFrame(sales_records)
    raw_df["date"] = pd.to_datetime(raw_df["date"])
    # Aggregate daily units
    daily_series = raw_df.groupby("date")["quantity"].sum().asfreq("D", fill_value=0.0)
    daily_df = pd.DataFrame({"demand": daily_series.values}, index=daily_series.index)

    if len(daily_df) < 20:
        return {
            "status": "insufficient_days",
            "message": f"Historical time span only covers {len(daily_df)} calendar days. More daily data is needed for statistical forecasting.",
            "metrics": {
                "mae": 0.0,
                "rmse": 0.0,
                "wape": 0.0,
                "accuracy_pct": 0.0,
                "target_met": False,
                "explanation": "Insufficient span of daily intervals.",
            },
            "historical": [],
            "forecast": [],
            "summary": {
                "horizon_days": horizon_days,
                "total_forecasted_units": 0,
                "daily_average_forecast": 0.0,
            }
        }

    # Engineer time-series features
    feature_df = build_time_series_features(daily_df)
    if len(feature_df) < 10:
        return {
            "status": "insufficient_features",
            "message": "After constructing lag and rolling features, remaining observations are insufficient.",
            "metrics": {"mae": 0.0, "rmse": 0.0, "wape": 0.0, "accuracy_pct": 0.0, "target_met": False, "explanation": ""},
            "historical": [],
            "forecast": [],
            "summary": {"horizon_days": horizon_days, "total_forecasted_units": 0, "daily_average_forecast": 0.0}
        }

    feature_cols = [
        "day_of_week", "day_of_month", "month", "quarter", "is_weekend",
        "lag_1", "lag_2", "lag_7", "lag_14",
        "rolling_mean_7", "rolling_std_7", "rolling_mean_14"
    ]

    # Chronological Train / Test Split (Strictly temporal: earlier -> train, recent -> test)
    n_samples = len(feature_df)
    split_idx = int(n_samples * (1.0 - test_split_ratio))
    split_idx = max(split_idx, n_samples - 60)  # at most 60 days held-out test
    split_idx = min(split_idx, n_samples - 7)   # at least 7 days test

    train_df = feature_df.iloc[:split_idx]
    test_df = feature_df.iloc[split_idx:]

    X_train = train_df[feature_cols]
    y_train = train_df["demand"]
    X_test = test_df[feature_cols]
    y_test = test_df["demand"]

    # Fit Random Forest Regressor
    model = RandomForestRegressor(
        n_estimators=120,
        max_depth=8,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1
    )
    model.fit(X_train, y_train)

    # Evaluate on held-out test set
    y_pred_test = model.predict(X_test)
    y_pred_test = np.clip(y_pred_test, 0, None)  # demand cannot be negative

    mae = float(mean_absolute_error(y_test, y_pred_test))
    rmse = float(np.sqrt(mean_squared_error(y_test, y_pred_test)))

    total_actual = float(np.sum(y_test))
    sum_abs_err = float(np.sum(np.abs(y_test.values - y_pred_test)))
    wape = (sum_abs_err / total_actual) if total_actual > 0 else 0.0
    accuracy_pct = round(max(0.0, (1.0 - wape) * 100.0), 2)

    target_met = accuracy_pct >= 80.0
    explanation = (
        f"Model achieved {accuracy_pct}% accuracy (WAPE: {round(wape * 100, 2)}%, MAE: {round(mae, 2)}, RMSE: {round(rmse, 2)}) "
        f"on held-out test data ({len(y_test)} days). "
        f"Validation target (≥80%) was {'MET ✅' if target_met else 'NOT MET ⚠️'}. "
        f"Evaluated using chronological non-leaking test split. Demand volatility is influenced by consumer seasonality."
    )

    # Assemble historical actual vs predicted series for chart
    historical_points = []
    # In-sample recent predictions + test predictions
    y_train_pred = model.predict(X_train[-30:]) if len(X_train) >= 30 else model.predict(X_train)
    recent_train_dates = train_df.index[-len(y_train_pred):]

    for d, act, pred in zip(recent_train_dates, train_df["demand"].iloc[-len(y_train_pred):], y_train_pred):
        historical_points.append({
            "date": d.strftime("%Y-%m-%d"),
            "actual": round(float(act), 1),
            "predicted": round(float(max(0, pred)), 1),
            "is_test": False,
        })

    for d, act, pred in zip(test_df.index, y_test, y_pred_test):
        historical_points.append({
            "date": d.strftime("%Y-%m-%d"),
            "actual": round(float(act), 1),
            "predicted": round(float(max(0, pred)), 1),
            "is_test": True,
        })

    # Multi-step Iterative Future Forecasting for Horizon
    future_forecast = []
    # Working buffer of last 30 daily demands
    recent_demands = list(daily_df["demand"].iloc[-30:].values)
    last_date = daily_df.index[-1]

    # Re-train on all available data for future deployment
    full_model = RandomForestRegressor(
        n_estimators=120,
        max_depth=8,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1
    )
    full_model.fit(feature_df[feature_cols], feature_df["demand"])

    for step in range(1, horizon_days + 1):
        future_date = last_date + timedelta(days=step)

        # Dynamic lag and rolling computation
        lag_1 = recent_demands[-1]
        lag_2 = recent_demands[-2] if len(recent_demands) >= 2 else lag_1
        lag_7 = recent_demands[-7] if len(recent_demands) >= 7 else lag_1
        lag_14 = recent_demands[-14] if len(recent_demands) >= 14 else lag_7

        roll_7 = float(np.mean(recent_demands[-7:]))
        roll_std_7 = float(np.std(recent_demands[-7:]))
        roll_14 = float(np.mean(recent_demands[-14:]))

        x_future = pd.DataFrame([{
            "day_of_week": getattr(future_date, "day_of_week", getattr(future_date, "dayofweek", 0)),
            "day_of_month": future_date.day,
            "month": future_date.month,
            "quarter": future_date.quarter,
            "is_weekend": int(getattr(future_date, "day_of_week", getattr(future_date, "dayofweek", 0)) in (5, 6)),
            "lag_1": lag_1,
            "lag_2": lag_2,
            "lag_7": lag_7,
            "lag_14": lag_14,
            "rolling_mean_7": roll_7,
            "rolling_std_7": roll_std_7,
            "rolling_mean_14": roll_14,
        }])[feature_cols]

        pred_val = float(full_model.predict(x_future)[0])
        pred_val = max(0.0, round(pred_val, 1))

        # Confidence bounds using RMSE
        lower_bound = max(0.0, round(pred_val - 1.28 * rmse, 1))
        upper_bound = round(pred_val + 1.28 * rmse, 1)

        future_forecast.append({
            "date": future_date.strftime("%Y-%m-%d"),
            "predicted_demand": pred_val,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
        })
        recent_demands.append(pred_val)

    total_forecasted = sum(p["predicted_demand"] for p in future_forecast)
    daily_avg_forecast = round(total_forecasted / max(1, horizon_days), 2)

    return {
        "status": "success",
        "algorithm": "RandomForestRegressor with Multi-Step Rolling Lag Feature Engineering",
        "horizon_days": horizon_days,
        "metrics": {
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "wape": round(wape, 4),
            "accuracy_pct": accuracy_pct,
            "target_met": target_met,
            "target_threshold_pct": 80.0,
            "held_out_days": len(y_test),
            "explanation": explanation,
        },
        "summary": {
            "horizon_days": horizon_days,
            "total_forecasted_units": round(total_forecasted, 1),
            "daily_average_forecast": daily_avg_forecast,
        },
        "historical": historical_points,
        "forecast": future_forecast,
    }


def generate_forecast_csv(forecast_data: Dict[str, Any]) -> str:
    """Exports forecast timeline to CSV string format for download."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Predicted Demand (Units)", "Lower Bound (80% CI)", "Upper Bound (80% CI)"])

    for item in forecast_data.get("forecast", []):
        writer.writerow([
            item["date"],
            item["predicted_demand"],
            item["lower_bound"],
            item["upper_bound"]
        ])

    return output.getvalue()
