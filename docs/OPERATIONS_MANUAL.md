# 🛠️ ShopSense Operations Manual

This manual documents day-to-day operational procedures, monitoring thresholds, logging, and incident recovery for the ShopSense platform.

---

## 1. Centralized System Logging
- **Log Path:** `logs/system.log` (configured in `backend/config.py` and `api/logger.py`)
- **Rotation Policy:** `RotatingFileHandler` (5 MB max file size, 3 backup archives, UTF-8 encoding)
- **Scheduler Logs:** `logs/scheduler.log`, `logs/job_status.log`, and `logs/job_history.json`

To inspect live API operational logs on Windows PowerShell:
```powershell
Get-Content logs\system.log -Wait -Tail 50
```

---

## 2. Health & System Monitoring
- **Endpoint:** `GET /system-status`
- **Admin UI:** `streamlit run dashboard/executive_dashboard.py` $\rightarrow$ **Admin & Operations Portal**
- **Verified Runtime Probes:**
  1. `api`: Confirms both M3 `DataCache` and 100K `ExecutiveKpiCache` are loaded in memory.
  2. `models`: Checks presence of `models/inventory_forecast.pkl` and precomputed forecast cache.
  3. `mlflow`: Validates `mlflow.db` reachability and `@production` alias resolution (`InventoryForecast`).
  4. `dashboard`: Confirms `dashboard/executive_dashboard.py` and `dashboard/app.py` exist.
  5. `docs`: Verifies all 6 required operational/architecture markdown files in `docs/`.
  6. `dataset_100k`: Confirms `data/transactions_100k.csv` is loaded (`transaction_count`).

---

## 3. ML Model Monitoring & Retraining Policy
- **Evaluator Module:** `api/forecast_monitor.py` (`GET /admin/model-health`)
- **Threshold Rule:** `MAE_RETRAIN_THRESHOLD = 300.0` (unit demand MAE on held-out evaluation split)
  - `MAE <= 300.0` $\rightarrow$ **`Model Healthy`**
  - `MAE > 300.0` $\rightarrow$ **`Retraining Required`**

### Triggering Manual Model Retraining
If `Model Monitor` flags `Retraining Required` (or after ingesting new sales history):
```bash
python track_inventory.py
curl -X POST http://127.0.0.1:8000/refresh
```
Alternatively, run the full scheduled job pipeline once:
```bash
python workflows/scheduler.py --run-once
```

---

## 4. Cache Management & Data Refresh
Both CSV analytical caches (`api/cache.py` and `api/analytics_kpis.py`) load data **once at server startup** to maintain sub-millisecond read latency across 100,000+ rows.
- To reload updated CSV datasets without restarting Uvicorn, send:
  ```bash
  curl -X POST http://127.0.0.1:8000/refresh
  ```

