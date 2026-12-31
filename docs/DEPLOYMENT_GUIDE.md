# 🚀 ShopSense Deployment Guide

This guide covers local production-style setup, Docker containerization, and verification commands for the **ShopSense – Marketplace Analytics Platform**.

---

## 1. Prerequisites
- Python **3.11+** (local environment verified with Python 3.13 / Docker image built on `python:3.11-slim`)
- Optional: Docker Desktop / Docker Engine for containerized deployment
- Optional: PostgreSQL (`DATABASE_URL` configured in `backend/.env` or environment)

---

## 2. Local Setup & Run Commands

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Generate the 100,000-Row Dataset
```bash
python scripts/generate_100k_transactions.py
```
Outputs `data/transactions_100k.csv` with `100,000` records.

### Start the FastAPI Backend
```bash
uvicorn api.main:app --reload --port 8000
```
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **Executive KPIs:** `http://127.0.0.1:8000/executive`
- **System Status:** `http://127.0.0.1:8000/system-status`

### Start the Streamlit Executive BI & Admin Dashboard
```bash
streamlit run dashboard/executive_dashboard.py
```
*(To launch the 9-view analytical BI prototype instead, run `streamlit run dashboard/app.py`.)*

---

## 3. Docker Deployment (`python:3.11-slim`)

### Build & Run via Docker Compose
```bash
docker compose up --build -d
```
- Exposes FastAPI service on port **8000** (`0.0.0.0:8000`).
- Uses `restart: unless-stopped` policy.
- Persists `data/`, `logs/`, `reports/`, and `models/` via bind mounts.

### Build & Run via Docker CLI
```bash
docker build -t shopsense-api:1.0.0 .
docker run -d -p 8000:8000 --restart unless-stopped --name shopsense_api shopsense-api:1.0.0
```

---

## 4. Testing & Load Verification

### Run Automated Pytest Suite
```bash
pytest -v
```

### Run 500-User Locust Load Test (Manual Execution)
Start the FastAPI API first (without `--reload` for accurate benchmarking):
```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Then run Locust headless against `/executive` and `/system-status`:
```bash
locust -f tests/load_test/locustfile_m4.py --headless -u 500 -r 25 -t 60s --host http://127.0.0.1:8000 --csv reports/locust
```
Results are saved to `reports/locust_stats.csv` and automatically displayed in the Admin Portal (`dashboard/executive_dashboard.py`).

