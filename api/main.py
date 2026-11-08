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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event handler:
    1. Loads all CSV datasets once into memory at server startup.
    2. Precomputes analytical and recommendation indexes.
    3. Loads the demand forecasting model once from MLflow registry (with pkl fallback).
    """
    print("🚀 [Startup] Initializing in-memory analytics data cache...")
    data_cache.load_data()
    print("🤖 [Startup] Pre-loading forecasting model...")
    load_forecast_model()
    print("✨ [Startup] ShopSense Milestone 3 Analytical API is ready to serve requests.")
    yield
    print("🛑 [Shutdown] Cleaning up API resources.")


app = FastAPI(
    title="ShopSense – Marketplace Analytics Platform API",
    description="Milestone 3: Advanced Analytics, Marketplace Benchmarking, Demand Forecasting & Recommendations.",
    version="3.0.0",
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
        "milestone": "Milestone 3: Advanced Analytics, APIs, MLflow & Reporting",
        "status": "online",
        "version": "3.0.0",
        "documentation": "/docs",
        "health": "/health",
        "frontend": "http://localhost:5173",
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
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
    return {
        "status": "success",
        "message": "Data cache and forecasting model refreshed successfully.",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

