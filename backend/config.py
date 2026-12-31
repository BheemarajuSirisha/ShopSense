"""
Production configuration module for ShopSense Marketplace Analytics Platform.
Centralizes environment variables, dataset paths, model artifacts, and operational thresholds.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Base project directories
BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"
REPORTS_DIR = BASE_DIR / "reports"
DOCS_DIR = BASE_DIR / "docs"
DASHBOARD_DIR = BASE_DIR / "dashboard"

# Load environment variables from backend/.env and root .env if present
load_dotenv(BACKEND_DIR / ".env")
load_dotenv(BASE_DIR / ".env")

# Application Metadata
PROJECT_NAME = "ShopSense – Marketplace Analytics Platform"
PROJECT_VERSION = "1.0.0"
PROJECT_DESCRIPTION = (
    "Production-ready retail marketplace analytics platform featuring vectorized 100K+ "
    "transaction processing, ML demand forecasting, recommendations, real-time system health "
    "monitoring, and executive business intelligence."
)

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "")

# Dataset & Processing Limits
MAX_RECORDS = int(os.getenv("MAX_RECORDS", "100000"))
TRANSACTIONS_100K_PATH = DATA_DIR / "transactions_100k.csv"
TRANSACTIONS_PATH = DATA_DIR / "transactions.csv"
PRODUCTS_PATH = DATA_DIR / "products.csv"
CUSTOMERS_PATH = DATA_DIR / "customers.csv"
SALES_HISTORY_PATH = DATA_DIR / "sales_history.csv"
INVENTORY_PATH = DATA_DIR / "inventory.csv"

# Model & MLflow Paths
FORECAST_MODEL_PATH = MODELS_DIR / "inventory_forecast.pkl"
MLFLOW_DB_PATH = BASE_DIR / "mlflow.db"
MLFLOW_TRACKING_URI = os.getenv(
    "MLFLOW_TRACKING_URI",
    f"sqlite:///{str(MLFLOW_DB_PATH).replace(chr(92), '/')}",
)
FORECAST_MODEL_NAME = "InventoryForecast"
MAE_RETRAIN_THRESHOLD = float(os.getenv("MAE_RETRAIN_THRESHOLD", "300.0"))

# Logging & Monitoring Paths
SYSTEM_LOG_PATH = LOGS_DIR / "system.log"
LOCUST_STATS_PATH = REPORTS_DIR / "locust_stats.csv"

# Dashboard & Docker File Paths
EXECUTIVE_DASHBOARD_PATH = DASHBOARD_DIR / "executive_dashboard.py"
MAIN_DASHBOARD_PATH = DASHBOARD_DIR / "app.py"
DOCKERFILE_PATH = BASE_DIR / "Dockerfile"
DOCKER_COMPOSE_PATH = BASE_DIR / "docker-compose.yml"

