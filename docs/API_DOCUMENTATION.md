# 📡 ShopSense API Documentation

**Base URL (Local):** `http://127.0.0.1:8000`  
**Swagger / OpenAPI Docs:** `http://127.0.0.1:8000/docs`  
**ReDoc:** `http://127.0.0.1:8000/redoc`  

All routers are mounted at root (e.g. `/executive`) and also aliased under `/api` (e.g. `/api/executive`).

---

## 1. Executive & Sales Analytics Endpoints (Vectorized 100K Engine)

### `GET /executive`
Returns executive KPIs computed via vectorized pandas operations on the cached `data/transactions_100k.csv` dataset.

**Example Response (`200 OK`):**
```json
{
  "revenue": 64321540.12,
  "average_sales": 643.22,
  "top_vendor": "Aura Fine Jewelry",
  "top_vendor_revenue": 5412300.50,
  "transaction_count": 100000,
  "response_time_ms": 0.142,
  "dataset": "data/transactions_100k.csv"
}
```

### `GET /executive/bi`
Returns combined executive KPIs plus vendor performance, monthly sales trends, and top products for the Advanced BI dashboard.

### `GET /sales/summary`
Returns vectorized summary KPIs along with cache load and computation timings (`load_time_ms`, `compute_time_ms`).

### `GET /sales/vendors`
Returns vectorized vendor breakdown (`vendor`, `total_revenue`, `orders`, `average_order_value`, `revenue_share_pct`).

### `GET /sales/trends`
Returns monthly revenue and transaction counts sorted chronologically.

### `GET /sales/top-products?limit=10`
Returns top products ranked by total sales revenue.

---

## 2. Admin & System Monitoring Endpoints

### `GET /system-status`
Performs live runtime diagnostics across API caches, forecast model files, MLflow registry/UI reachability, Streamlit dashboards, documentation files, logging (`logs/system.log`), 100K dataset status, Swagger route availability, and Docker files.

### `GET /admin/model-health`
Evaluates forecast MAE on real held-out actual vs. predicted values (`models/inventory_forecast.pkl` vs `data/sales_history.csv`) and applies the monitoring threshold:
- `MAE > 300.0` $\rightarrow$ `"Retraining Required"`
- `MAE <= 300.0` $\rightarrow$ `"Model Healthy"`

### `GET /admin/overview`
Aggregates `/system-status`, `/admin/model-health`, live transaction count, real Locust report telemetry from `reports/locust_stats.csv` (if executed), and Docker/Swagger status.

---

## 3. Forecasting, Recommendations & Core Endpoints

| Method & Path | Description |
| :--- | :--- |
| `GET /health` | Basic health probe and M3 dataset record counts |
| `POST /refresh` | Refreshes in-memory M3 DataCache, forecast model, and 100K KPI cache |
| `GET /forecast/{month}` | Monthly demand forecast (`month` 1–12) with revenue and confidence interval |
| `GET /api/inventory/forecast?horizon_days=30` | Multi-day time-series demand forecast (7, 30, or 90 days) |
| `GET /recommend/{customer_id}?limit=5` | Personalized co-purchase & category recommendations (with bestseller fallback) |
| `GET /analytics/revenue` | Marketplace GMV, orders, AOV, and monthly trend |
| `GET /analytics/vendor-performance` | Ranked vendor performance metrics |
| `GET /analytics/customers` | Customer segmentation summary and spend metrics |

