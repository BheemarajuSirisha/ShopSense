# 🏛️ Marketplace Analytics Platform – Architecture & System Flows

This document details the end-to-end architecture and transaction lifecycles of the **ShopSense Marketplace Analytics Platform**.

---

## 1. System Architecture

The ShopSense platform ingests customer transactions, cart events, and SKU catalogs into an in-memory high-throughput **Analysis Engine**. The engine performs data normalization, runs real-time machine learning inference for personalized recommendations and inventory demand forecasting, and exposes insights to user interfaces and integration channels.

```mermaid
flowchart TD
    subgraph DataIngestion["Data Ingestion"]
        CB["Customer Behavior & Cart Data"]
    end

    subgraph AnalysisEngine["Analysis Engine"]
        CAN["Catalog Aggregator & Normalizer"]
        AIP["AI Recommendations & Inventory Prediction"]
        POS["Personalized Offer Strategy & Stock Impact Analysis"]
        CAN --> AIP
        AIP --> POS
    end

    subgraph Interfaces["User Interfaces"]
        SMD["Store Manager Dashboard (Streamlit & React)"]
        CMA["Customer Mobile App (Future Scope)"]
    end

    subgraph Integration["Integration Layer"]
        REST["REST Analytics API (FastAPI)"]
        OMSA["Order Management & Shipping API (Future Scope)"]
        MACS["Marketing Automation / CRM Sync (Future Scope)"]
    end

    CB --> AnalysisEngine
    AnalysisEngine --> SMD
    AnalysisEngine --> REST
    REST -.-> SMD
```

> **Note on Future Scope:**
> Components marked with **(Future Scope)** (`Customer Mobile App`, `Order Management & Shipping API`, and `Marketing Automation / CRM Sync`) represent roadmap modules scheduled for downstream rollout.

---

## 2. Customer Purchase Flow

The following sequence outlines how end customers navigate the marketplace from catalog discovery to fulfillment, highlighting where machine learning recommendations, live inventory checks, and forecasting models plug directly into the transaction lifecycle.

```mermaid
flowchart LR
    Browse["1. Browse Catalog"] --> Disc["2. Product Discovery<br/>(Search / Category / Recs)"]
    Disc --> PV["3. Product View"]
    PV --> Cart["4. Add to Cart / Wishlist"]
    Cart --> Checkout["5. Checkout"]
    Checkout --> Pay["6. Payment"]
    Pay --> Conf["7. Order Confirmation"]
    Conf --> Fulfil["8. Fulfillment"]

    RecAPI["/recommend Endpoint"] -.->|"Personalized Recommendations"| Disc
    RecAPI -.->|"Frequently Bought Together"| PV
    InvStatus["Inventory Status Service"] -.->|"Stock Health & Low-Stock Alerts"| PV
    InvStatus -.->|"Cart Inventory Reservation"| Cart
    ForecastAPI["/forecast Endpoint"] -.->|"Demand Replenishment Forecast"| Fulfil
```

### Integration Touchpoints in Purchase Flow:
1. **`/recommend` Endpoint**: Plugs into **Product Discovery** and **Product View** to serve item-to-item and user-collaborative filtering recommendations (Hit-Rate@10: 80.67%).
2. **`Inventory Status`**: Evaluates active warehouse counts and reorder thresholds at **Product View** and **Add to Cart**, preventing backorders and surfacing low-stock indicators.
3. **`/forecast` Endpoint**: Plugs into **Fulfillment** and procurement workflows, computing 30-day replenishment forecasts (Accuracy: 86.63%) to avoid stock-outs across fast-moving SKUs.

---

## 3. Architecture Component & Endpoint Mapping

| Architecture Component | Flow / Stage | Component Type | Implementation File / Endpoint | Description |
| :--- | :--- | :--- | :--- | :--- |
| **Customer Behavior & Cart Data** | Ingestion | Raw Data / Event Source | `data/transactions.csv`, `api/transaction_routes.py` | Transaction records containing order volume, customer IDs, product IDs, and timestamps. |
| **Catalog Aggregator & Normalizer** | Analysis Engine | ETL & In-Memory Cache | `api/cache.py`, `data/products.csv`, `workflows/scheduler.py` | Aggregates multi-vendor catalogs, normalizes schemas, and caches analytics structures in memory. |
| **AI Recommendations & Inventory Prediction** | Analysis Engine | ML Inference Engine | `api/recommendation_routes.py`, `track_inventory.py`, `mlruns/` | Scikit-Learn collaborative filtering & regression models registered in MLflow for recommendations and demand forecasting. |
| **Personalized Offer Strategy & Stock Impact** | Analysis Engine | Business Logic | `api/inventory_routes.py`, `dashboard/app.py` | Analyzes inventory velocity, stock runout timelines, and segments customer tiers for targeted promotions. |
| **Store Manager Dashboard** | User Interfaces | Streamlit / Vite React | `dashboard/app.py`, `frontend/src/pages/Dashboard.jsx` | Operational interface displaying real-time financial KPIs, inventory alerts, segmentation, and export reports. |
| **Customer Mobile App** | User Interfaces | Client Interface | *(Future Scope)* | Mobile storefront client for end-user discovery, checkout, and tracking. |
| **REST Analytics Service** | Integration Layer | FastAPI Application | `api/main.py`, `api/schemas.py` | High-throughput async REST service serving sub-300ms p95 analytics across all endpoints. |
| **Order Management & Shipping API** | Integration Layer | Webhooks / Microservice | *(Future Scope)* | Automated third-party logistics (3PL) dispatch, courier tracking, and return processing. |
| **Marketing Automation / CRM Sync** | Integration Layer | Event Streamer | *(Future Scope)* | Customer segment sync to external CRM tools (email/SMS marketing based on RFM clusters). |
| **`/recommend` Endpoint** | Purchase Flow | REST API Endpoint | `GET /api/recommend/{customer_id}` (`api/recommendation_routes.py`) | Returns personalized top-$K$ product recommendations with fallback to popular items for cold-start users. |
| **Inventory Status Check** | Purchase Flow | REST API Endpoint | `GET /api/inventory/low-stock`, `GET /api/inventory/stock-status` | Computes real-time warehouse availability and flags items at or below reorder thresholds. |
| **`/forecast` Endpoint** | Purchase Flow | REST API Endpoint | `GET /api/forecast/{month}`, `GET /api/forecast` (`api/forecast_routes.py`) | Forecasts monthly and 30-day unit demand using trained ML models to automate restocking. |
| **Production Configuration** | Platform Core | Config Module | `backend/config.py` | Centralizes version `1.0.0`, `DATABASE_URL` env loading, `MAX_RECORDS=100000`, model/log/data paths. |
| **Vectorized 100K KPI Engine** | Analysis Engine | Cached Pandas Engine | `api/analytics_kpis.py`, `data/transactions_100k.csv` | Load-once singleton cache computing revenue, average sales, top vendor, trends on 100K+ rows. |
| **Executive & Sales APIs** | Integration Layer | FastAPI Routers | `api/executive_routes.py`, `api/sales_routes.py` | Serves `/executive`, `/executive/bi`, `/sales/summary`, `/sales/vendors`, `/sales/trends`, `/sales/top-products`. |
| **Admin & System Monitoring** | Integration Layer | Health & Model Monitor | `api/admin_routes.py`, `api/forecast_monitor.py` | Executes live subsystem checks (`/system-status`) and real held-out MAE validation (`MAE > 300` rule). |
| **Centralized Logging** | Platform Core | Rotating File Logger | `api/logger.py`, `logs/system.log` | Structured logging across API startup, endpoints, and validation pipelines. |
| **Executive BI & Admin Portal** | User Interfaces | Streamlit Dashboard | `dashboard/executive_dashboard.py` | Interactive Plotly (`st.plotly_chart`) Executive KPIs, Advanced BI, and Admin Operations Portal. |
| **Containerization** | Deployment | Docker & Compose | `Dockerfile`, `docker-compose.yml` | Python 3.11 container exposing port `8000` with `unless-stopped` restart policy. |


