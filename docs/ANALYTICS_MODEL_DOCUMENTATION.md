# 🧠 ShopSense Analytics & Machine Learning Model Documentation

---

## 1. Demand Forecasting Model (`InventoryForecast`)
- **Algorithm:** `sklearn.ensemble.RandomForestRegressor` (`n_estimators=120`, `max_depth=8`, `min_samples_split=4`, `min_samples_leaf=2`, `random_state=42`)
- **Training Pipeline:** `track_inventory.py` and `backend/app/ml/forecasting.py`
- **Features:**
  - Calendar features: `month`, `quarter`, `is_weekend`, cyclic `sin_month`, `cos_month`
  - Autoregressive lags: `lag_1`, `lag_7`
  - Rolling window statistics: `rolling_mean_7`
- **Validation Strategy:**
  - Chronological 80/20 train/test split to prevent future data leakage.
  - Real MAE and RMSE computed dynamically in `api/forecast_monitor.py` (`evaluate_forecast_model_health()`) comparing held-out actual daily demand vs. predicted values.
- **Health Rule:**
  - `MAE > 300.0` $\rightarrow$ `Retraining Required`
  - `MAE <= 300.0` $\rightarrow$ `Model Healthy`
- **Model Registry:** Logged and versioned in SQLite MLflow (`mlflow.db`) under `InventoryForecast` with `@production` and `@staging` aliases, plus pickle fallback at `models/inventory_forecast.pkl`.

---

## 2. Recommendation Engine
- **Implementation:** `api/cache.py` (`get_recommendations_for_customer`) and `api/recommendation_routes.py`
- **Algorithm:**
  - Builds a customer purchase history index and item-to-item **co-purchase affinity graph** from transactional data.
  - Boosts candidate items sharing the customer's dominant spending category.
  - Excludes already-purchased items to surface novel recommendations.
  - Cold-start resilience: falls back seamlessly to globally highest-selling marketplace SKUs when a customer has no prior order history.
- **Endpoints:** `GET /recommend/{customer_id}`, `GET /recommendations`

---

## 3. Vectorized KPI & Customer Segmentation Engine
- **100K+ KPI Engine (`api/analytics_kpis.py`):**
  - Uses vectorized pandas aggregations (`sum()`, `mean()`, `groupby().agg()`, `idxmax()`) on cached DataFrames of up to `100,000` records (`data/transactions_100k.csv`).
  - Zero row-by-row Python iteration in request paths.
- **Customer Segmentation (`validation/evaluate_metrics.py`, `api/cache.py`):**
  - KMeans clustering ($k=3$) grouping customers into *High Spenders*, *Frequent Buyers*, and *Dormant Users* based on RFM spend profiles.

