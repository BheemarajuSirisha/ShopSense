import os
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
import sys
import pickle
import warnings
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

warnings.filterwarnings("ignore")

import mlflow
import mlflow.sklearn
from mlflow.models import infer_signature
from mlflow.tracking import MlflowClient


def find_data_file() -> str:
    candidates = [
        os.path.join("data", "sales_history.csv"),
        os.path.join("backend", "data", "sales_history.csv"),
        os.path.join("data", "transactions.csv"),
        os.path.join("backend", "data", "transactions.csv"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise FileNotFoundError("Could not find sales_history.csv or transactions.csv")


def prepare_training_data(file_path: str):
    df = pd.read_csv(file_path)
    
    # Handle sales_history vs transactions format
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        unit_col = "units_sold" if "units_sold" in df.columns else "quantity"
        rev_col = "revenue" if "revenue" in df.columns else "amount"
    elif "transaction_date" in df.columns:
        df["date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
        unit_col = "quantity"
        rev_col = "amount"
    else:
        raise ValueError("Unknown date column in dataset")

    # Filter out cancelled / zero rows
    if "status" in df.columns:
        df = df[df["status"].str.lower() != "cancelled"]
    df = df[df[rev_col] > 0]

    # Daily aggregation
    daily = df.groupby(df["date"].dt.date).agg(
        units=(unit_col, "sum"),
        revenue=(rev_col, "sum")
    ).reset_index()
    daily["date"] = pd.to_datetime(daily["date"])
    daily = daily.sort_values("date").reset_index(drop=True)

    # Engineering features
    daily["month"] = daily["date"].dt.month
    daily["day_of_week"] = daily["date"].dt.dayofweek
    daily["quarter"] = daily["date"].dt.quarter
    daily["is_weekend"] = daily["day_of_week"].isin([5, 6]).astype(int)
    daily["sin_month"] = np.sin(2 * np.pi * daily["month"] / 12)
    daily["cos_month"] = np.cos(2 * np.pi * daily["month"] / 12)
    daily["lag_1"] = daily["units"].shift(1)
    daily["lag_7"] = daily["units"].shift(7)
    daily["rolling_mean_7"] = daily["units"].shift(1).rolling(7, min_periods=1).mean()
    
    clean_df = daily.dropna().copy()
    feature_cols = ["month", "quarter", "is_weekend", "sin_month", "cos_month", "lag_1", "lag_7", "rolling_mean_7"]
    
    X = clean_df[feature_cols]
    y = clean_df["units"]
    y_rev = clean_df["revenue"]
    
    return X, y, y_rev, feature_cols, clean_df


def train_and_register_inventory_model():
    print("🚀 Initializing Inventory Demand Forecasting Pipeline...")
    
    # 1. Setup MLflow Tracking & Experiment (using SQLite backend for full Model Registry support)
    db_path = os.path.abspath("mlflow.db")
    mlflow_uri = f"sqlite:///{db_path.replace('\\', '/')}"
    os.environ["MLFLOW_TRACKING_URI"] = mlflow_uri
    mlflow.set_tracking_uri(mlflow_uri)
    
    experiment_name = "Inventory_Forecasting"
    mlflow.set_experiment(experiment_name)
    
    # 2. Data Preparation
    data_path = find_data_file()
    print(f"📊 Loading dataset from: {data_path}")
    X, y, y_rev, feature_cols, clean_df = prepare_training_data(data_path)
    
    # Split train/test (chronological 80/20 split)
    split_idx = int(len(X) * 0.8)
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]
    y_rev_train, y_rev_test = y_rev.iloc[:split_idx], y_rev.iloc[split_idx:]
    
    # 3. Model Hyperparameters
    params = {
        "n_estimators": 120,
        "max_depth": 8,
        "min_samples_split": 4,
        "min_samples_leaf": 2,
        "random_state": 42
    }
    
    with mlflow.start_run(run_name="random_forest_demand_forecast") as run:
        run_id = run.info.run_id
        print(f"🏃 MLflow Active Run ID: {run_id}")
        
        # Log parameters
        mlflow.log_params(params)
        mlflow.log_param("features", ",".join(feature_cols))
        mlflow.log_param("train_samples", len(X_train))
        mlflow.log_param("test_samples", len(X_test))
        
        # Train RandomForest
        model = RandomForestRegressor(**params)
        model.fit(X_train, y_train)
        
        # Predictions & Evaluations
        y_pred = model.predict(X_test)
        
        rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
        mae = float(mean_absolute_error(y_test, y_pred))
        r2 = float(r2_score(y_test, y_pred))
        
        # WAPE (Weighted Absolute Percentage Error) & Accuracy
        wape = float(np.sum(np.abs(y_test - y_pred)) / np.sum(y_test)) if np.sum(y_test) > 0 else 0.0
        accuracy = round(max(0.0, 1.0 - wape) * 100.0, 2)
        
        print(f"📈 Evaluation Metrics:")
        print(f"   Accuracy: {accuracy}%")
        print(f"   RMSE:     {round(rmse, 3)}")
        print(f"   MAE:      {round(mae, 3)}")
        print(f"   R² Score: {round(r2, 3)}")
        
        # Log metrics to MLflow
        mlflow.log_metric("accuracy", accuracy)
        mlflow.log_metric("rmse", round(rmse, 4))
        mlflow.log_metric("mae", round(mae, 4))
        mlflow.log_metric("r2", round(r2, 4))
        
        # Model Signature & Input Example
        signature = infer_signature(X_train, y_pred)
        input_example = X_train.iloc[:5]
        
        # Register Model in MLflow Model Registry
        model_name = "InventoryForecast"
        print(f"📦 Logging and registering model as '{model_name}'...")
        
        model_info = mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="model",
            registered_model_name=model_name,
            signature=signature,
            input_example=input_example,
            serialization_format="cloudpickle"
        )
        
        # 4. Assign Model Version Aliases (staging & production)
        client = MlflowClient()
        try:
            # Find latest version registered
            latest_versions = client.search_model_versions(f"name='{model_name}'")
            if latest_versions:
                latest_v = max(int(v.version) for v in latest_versions)
                print(f"🏷️ Setting alias 'production' and 'staging' on version {latest_v}...")
                client.set_registered_model_alias(model_name, "production", str(latest_v))
                client.set_registered_model_alias(model_name, "staging", str(latest_v))
        except Exception as alias_err:
            print(f"⚠️ Warning setting model alias: {alias_err}")

        # 5. Export Local Fallback Pickle
        models_dir = os.path.abspath("models")
        os.makedirs(models_dir, exist_ok=True)
        fallback_path = os.path.join(models_dir, "inventory_forecast.pkl")
        
        # Compute monthly baselines for direct month-based forecasting
        clean_df["month"] = clean_df["date"].dt.month
        monthly_baselines = clean_df.groupby("month").agg(
            avg_units=("units", "mean"),
            sum_units=("units", "sum"),
            avg_revenue=("revenue", "mean"),
            sum_revenue=("revenue", "sum")
        ).to_dict(orient="index")

        payload = {
            "model": model,
            "feature_cols": feature_cols,
            "metrics": {
                "accuracy": accuracy,
                "rmse": round(rmse, 4),
                "mae": round(mae, 4),
                "r2": round(r2, 4),
            },
            "monthly_baselines": monthly_baselines,
            "updated_at": datetime.utcnow().isoformat(),
            "run_id": run_id,
            "model_name": model_name
        }
        
        with open(fallback_path, "wb") as f:
            pickle.dump(payload, f)
        print(f"💾 Saved fallback model artifact to: {fallback_path}")
        
    print("✅ Model training, logging, and registry registration completed successfully!")
    return payload


if __name__ == "__main__":
    train_and_register_inventory_model()
