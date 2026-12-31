import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.cache import data_cache
from api.forecast_routes import load_forecast_model, router as forecast_router
from api.revenue_routes import router as revenue_router
from api.customer_routes import router as customer_router
from api.recommendation_routes import router as recommendation_router, recommendations_router
from api.transaction_routes import router as transaction_router
from api.auth_routes import router as auth_router
from api.vendor_routes import router as vendor_router
from api.product_routes import router as product_router
from api.inventory_routes import router as inventory_router
from api.schemas import HealthResponse
from backend.config import PROJECT_NAME, PROJECT_VERSION, PROJECT_DESCRIPTION
from api.logger import get_system_logger
from api.analytics_kpis import kpi_cache
from api.sales_routes import router as sales_router
from api.executive_routes import router as executive_router
from api.admin_routes import router as admin_router

logger = get_system_logger("shopsense.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event handler:
    1. Loads all CSV datasets once into memory at server startup.
    2. Precomputes analytical and recommendation indexes.
    3. Loads the demand forecasting model once from MLflow registry (with pkl fallback).
    4. Loads 100K+ vectorized executive KPI cache once into memory.
    """
    print("🚀 [Startup] Initializing in-memory analytics data cache...")
    data_cache.load_data()
    print("🤖 [Startup] Pre-loading forecasting model...")
    load_forecast_model()
    print("⚡ [Startup] Initializing vectorized 100K KPI cache...")
    kpi_cache.load()
    logger.info("ShopSense Analytical API startup complete (M3 cache + 100K KPI cache loaded).")
    print("✨ [Startup] ShopSense Analytical API is ready to serve requests.")
    yield
    logger.info("ShopSense Analytical API shutting down.")
    print("🛑 [Shutdown] Cleaning up API resources.")


app = FastAPI(
    title=PROJECT_NAME,
    description=PROJECT_DESCRIPTION,
    version=PROJECT_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# -------------------------------------------------------------
# CORS Middleware
# -------------------------------------------------------------
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8501",  # Streamlit default port
    "http://127.0.0.1:8501",
    "*",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------------
# Register Routers
# -------------------------------------------------------------
# Standard root routes
app.include_router(revenue_router)
app.include_router(customer_router)
app.include_router(forecast_router)
app.include_router(recommendation_router)
app.include_router(recommendations_router)
app.include_router(transaction_router)
app.include_router(auth_router)
app.include_router(vendor_router)
app.include_router(product_router)
app.include_router(inventory_router)
app.include_router(sales_router)
app.include_router(executive_router)
app.include_router(admin_router)

# Also include /api prefixed aliases for compatibility
app.include_router(revenue_router, prefix="/api")
app.include_router(customer_router, prefix="/api")
app.include_router(forecast_router, prefix="/api")
app.include_router(recommendation_router, prefix="/api")
app.include_router(recommendations_router, prefix="/api")
app.include_router(transaction_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(vendor_router, prefix="/api")
app.include_router(product_router, prefix="/api")
app.include_router(inventory_router, prefix="/api")
app.include_router(sales_router, prefix="/api")
app.include_router(executive_router, prefix="/api")
app.include_router(admin_router, prefix="/api")


# -------------------------------------------------------------
# Health and Management Endpoints
# -------------------------------------------------------------
@app.get("/", tags=["Health"])
def root():
    """
    Root status endpoint providing platform metadata and navigation links.
    """
    return {
        "platform": "ShopSense – Marketplace Analytics Platform",
        "service": "Advanced Analytics, APIs, MLflow & Reporting",
        "status": "online",
        "version": "3.0.0",
        "documentation": "/docs",
        "health": "/health",
        "frontend": "http://localhost:5173",
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
def health_check():
    """
    Health check endpoint returning system status, cache state, and dataset stats.
    """
    dataset_records = {
        "transactions": len(data_cache.df_transactions),
        "products": len(data_cache.df_products),
        "customers": len(data_cache.df_customers),
        "sales_history": len(data_cache.df_sales_history),
        "inventory": len(data_cache.df_inventory),
    }
    return HealthResponse(
        status="healthy",
        cache_loaded=data_cache.is_loaded,
        model_loaded=True,
        timestamp=datetime.now(timezone.utc).isoformat(),
        dataset_records=dataset_records
    )


@app.post("/refresh", tags=["Health"])
def refresh_cache_endpoint():
    """
    Triggers an in-memory dataset reload and recalculation.
    Called by scheduled workflow pipelines (APScheduler).
    """
    data_cache.refresh()
    load_forecast_model()
    kpi_cache.load(force=True)
    logger.info("Data cache, 100K KPI cache, and forecasting model refreshed via /refresh")
    return {
        "status": "success",
        "message": "Data cache and forecasting model refreshed successfully.",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

