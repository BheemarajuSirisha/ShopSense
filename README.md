# ShopSense – Multi-Vendor E-Commerce & Marketplace Analytics Platform

ShopSense is a full-stack multi-vendor e-commerce platform and real-time business intelligence suite. It combines a role-based **React 19** storefront and management portal, a high-performance **FastAPI** analytics engine processing **100,000+ transactions**, a **PostgreSQL 18 + SQLAlchemy 2.0** relational backend, **MLflow-tracked demand forecasting**, **collaborative product recommendations**, and interactive **Streamlit BI dashboards**.

---

## System Architecture

```mermaid
flowchart LR
    U["Web Browser (React 19 / Vite)"] -->|"/api/* Proxy"| API["FastAPI Analytics & REST API (:8000)"]
    BI["Streamlit BI Dashboards (:8501)"] -->|"REST API + Cache"| API
    API -->|"Vectorized Cache"| DATA["100K+ Dataset & CSV Store"]
    API -->|"ORM / Persistence"| DB[("PostgreSQL 18")]
    API -->|"Model Inference"| ML["MLflow & Scikit-Learn Forecasting"]
    SCH["APScheduler Workflows"] -->|"Retrain & Refresh"| API
```

---

## Key Features & Role Portals

### 1. Strict Role-Based Access & Portal Isolation
Each portal tab validates both credentials and account role (`Admin`, `Vendor`, `Customer`), blocking cross-portal login attempts (`403 Forbidden`) and invalid credentials (`401 Unauthorized`):
- **Administrator Portal**:
  - Real-time KPI overview (Gross Merchandise Value, total orders, units sold, active vendors, low-stock alerts).
  - Vendor partner onboarding, approval, suspension, and revenue benchmarking.
  - Full SKU catalog management, multi-warehouse inventory tracking, and one-click restocking.
  - Paginated transaction ledger with vendor/date filtering and CSV export.
  - Customer RFM segmentation (`High-Value`, `Regular`, `Occasional`, `At-Risk`), cohort analytics, and executive PDF/JSON reports.
  - Header **Switch Persona** menu for testing Admin, Vendor, and Customer views.
- **Vendor Merchant Portal**:
  - Dedicated merchant dashboard (`My Dashboard`, `My Products`, `My Inventory`, `My Sales`, `My Analytics`, `My Profile`).
  - Self-registration workflow with pending administrator approval state.
- **Customer Shopping Portal**:
  - **Recommended For You**: Personalized item-based collaborative filtering & co-purchase recommendations with match scores and explanations.
  - **Marketplace Catalog**: Live search, 8-category filters, quick-view modal, and live inventory counts.
  - **Shopping Cart & Checkout**: Slide-over cart drawer, stock availability guards, checkout order placement (`POST /transactions`), automatic inventory decrement, and **My Orders** ledger tracking.

### 2. Machine Learning, BI & Automation
- **Demand Forecasting**: Time-series demand forecasting (`models/inventory_forecast.pkl` + MLflow `InventoryForecast` registry tracking in `mlflow.db`).
- **Recommendation Engine**: Co-purchase affinity graph + category preference scoring with cold-start bestseller fallback and interaction click tracking.
- **Interactive Streamlit BI**:
  - `dashboard/app.py`: Revenue analytics, vendor performance, marketplace benchmarking, customer intelligence, demand forecasting, inventory alerts, recommendation evaluation, workflow monitoring, and data consistency audit.
  - `dashboard/executive_dashboard.py`: Executive KPIs, 100K+ vectorized trends, model health monitoring, and infrastructure status.
- **Automated Workflows (`workflows/scheduler.py`)**: Scheduled cache refresh, KPI recomputation, daily model retraining, and automated executive report generation (`reports/`).
- **Load & Consistency Validation**: Data consistency checker verifying $\sum \text{vendor\_revenue} = \text{total\_revenue} = \sum \text{product\_revenue}$, workflow reliability validation, and Locust load testing.

---

## Visual Design System

- **Canvas & Surfaces**: Pure white (`#FFFFFF`) workspace and card backgrounds with crisp `1px` ice-cyan borders (`#BCEEF1`).
- **Navigation & Hero**: Deep teal slate gradient (`#0F2C33` → `#14363E` → `#183C45`) with cyan active indicators.
- **Brand Accents**: Vibrant cyan (`#52DEE5`) and deep teal-cyan (`#2BB8BF`) CTAs, KPI highlights, and interactive charts.
- **Typography**: `Poppins` headings & body paired with dark teal/plum contrast text (`#0F2C33`, `#3B0A33`, `#6B4A62`).

---

## Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React 19, Vite 8, React Router v7, Tailwind CSS v3, Recharts, Framer Motion, Axios, Lucide Icons, React Hot Toast |
| **API & Analytics** | FastAPI, Uvicorn, Pydantic v2, Pandas, NumPy, Scikit-Learn, MLflow, APScheduler, ReportLab (`pdf_reports.py`) |
| **BI Dashboards** | Streamlit, Plotly |
| **Database Layer** | PostgreSQL 18, SQLAlchemy 2.0, `psycopg2-binary`, `bcrypt` / `python-jose` |
| **Testing & QA** | Pytest, Starlette TestClient, Locust, Oxlint |

---

## Quick Start Guide (VS Code / Windows)

### 1. Prerequisites
- **Python 3.11+** (configured virtual environment in `backend/venv`)
- **Node.js 18+** & **npm**
- **PostgreSQL 18** *(optional for relational DB sync; analytics API also runs seamlessly on the CSV/100K dataset cache)*

### 2. Install Dependencies
```powershell
# Backend & Analytics dependencies
backend\venv\Scripts\python.exe -m pip install -r requirements.txt

# Frontend dependencies
npm --prefix frontend install
```

### 3. Run the Platform (3 Separate Terminals)

**Terminal 1 – FastAPI Backend (`8000`):**
```powershell
backend\venv\Scripts\uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 – React Frontend (`5173`):**
```powershell
npm --prefix frontend run dev -- --port 5173
```

**Terminal 3 – Streamlit BI Dashboard (`8501`):**
```powershell
backend\venv\Scripts\streamlit.exe run dashboard\app.py --server.port 8501 --server.headless true
```

### 4. Access URLs
- **ShopSense Web App:** [http://localhost:5173](http://localhost:5173)
- **Login Portal:** [http://localhost:5173/login](http://localhost:5173/login)
- **Streamlit BI Dashboard:** [http://localhost:8501](http://localhost:8501)
- **FastAPI Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## Authentication & Environment Setup

Portal credentials are never hardcoded in the repository. Copy `backend/.env.example` to `backend/.env` (gitignored) and configure your local environment variables:

- `DATABASE_URL` & `SECRET_KEY`
- `ADMIN_EMAIL` / `ADMIN_PASSWORD`
- `VENDOR_EMAIL` / `VENDOR_PASSWORD`
- `CUSTOMER_EMAIL` / `CUSTOMER_PASSWORD`

Each login tab (**Admin**, **Vendor**, **Customer**) enforces strict role matching, and new Vendor/Customer accounts can also register directly from the `/login` screen.

---

## Database Setup (PostgreSQL)

Configure `backend/.env` (copy from `backend/.env.example`) with your `DATABASE_URL`, then run:

```powershell
# Create schema tables
backend\venv\Scripts\python.exe backend\create_tables.py

# Seed idempotent sample vendors, products, inventory & transactions
backend\venv\Scripts\python.exe backend\seed_data.py
```

---

## ML, Scheduler & Testing Commands

```powershell
# Train & register demand forecasting model in MLflow
backend\venv\Scripts\python.exe track_inventory.py

# Generate 100,000-row benchmark transaction dataset
backend\venv\Scripts\python.exe scripts\generate_100k_transactions.py

# Run scheduled jobs once (refresh, retrain, reporting)
backend\venv\Scripts\python.exe workflows\scheduler.py --run-once

# Launch Executive BI dashboard
backend\venv\Scripts\streamlit.exe run dashboard\executive_dashboard.py

# Run API & analytics automated tests
backend\venv\Scripts\pytest.exe -v

# Run frontend lint and production build
frontend\node_modules\.bin\oxlint.cmd frontend\src
npm --prefix frontend run build
```

---

## Project Structure

```text
ShopSense/
├── api/                         # High-speed FastAPI analytics, auth, shop & KPI routes
│   ├── main.py                  # App entrypoint, lifespan cache loader & /api aliases
│   ├── auth_routes.py           # Role-isolated login & vendor/customer registration
│   ├── cache.py                 # In-memory analytics, co-purchase & catalog cache
│   ├── analytics_kpis.py        # Vectorized 100K+ executive KPI computation
│   ├── forecast_routes.py       # MLflow demand forecasting & drift evaluation endpoints
│   ├── recommendation_routes.py # Personalized recommendations & interaction tracking
│   ├── transaction_routes.py    # Orders, cart checkout, filtering & stock sync
│   ├── vendor_routes.py         # Vendor directory & status management
│   ├── product_routes.py        # Product catalog CRUD
│   ├── inventory_routes.py      # Multi-warehouse stock, alerts & replenishment
│   └── ...
├── backend/                     # PostgreSQL ORM layer (SQLAlchemy 2.0) & DB scripts
│   ├── app/                     # Models, Pydantic schemas, routes, services & JWT utils
│   ├── create_tables.py         # PostgreSQL schema initializer
│   ├── seed_data.py             # Idempotent PostgreSQL data seeder
│   └── config.py                # Centralized paths & environment thresholds
├── dashboard/                   # Streamlit BI dashboards
│   ├── app.py                   # Interactive Marketplace Analytics & BI prototype (:8501)
│   └── executive_dashboard.py   # Executive BI & system operations portal
├── frontend/                    # React 19 + Vite + Tailwind UI
│   ├── src/pages/               # Dashboard, CustomerShop, Vendors, Products, Inventory, Login, etc.
│   ├── src/components/          # Sidebar, Header, KPICard, Modal, Badge, Logo, ProtectedRoute
│   ├── src/context/             # AuthContext & role persona state
│   └── src/api/                 # Axios client & REST service wrappers
├── workflows/                   # APScheduler jobs (scheduler.py)
├── validation/                  # Consistency checker, metric & workflow evaluators
├── scripts/                     # 100K dataset generator
├── docs/                        # Architecture, API, Deployment, Operations & UAT docs
├── tests/                       # Integration, regression & Locust load test suites
├── track_inventory.py           # MLflow model training & registration script
├── pdf_reports.py               # Executive PDF report builder
└── README.md
```

---

## Database Entity-Relationship Schema

```mermaid
erDiagram
    VENDORS ||--o{ PRODUCTS : supplies
    VENDORS ||--o{ TRANSACTIONS : receives
    PRODUCTS ||--|| INVENTORY : tracks
    PRODUCTS ||--o{ TRANSACTIONS : generates

    VENDORS {
        int vendor_id PK
        string business_name
        string owner_name
        string email UK
        string phone
        string category
        string status
        datetime created_at
    }

    PRODUCTS {
        int product_id PK
        string product_name
        string category
        float price
        int stock
        int vendor_id FK
    }

    INVENTORY {
        int inventory_id PK
        int product_id FK
        int current_stock
        string warehouse
        int reorder_level
    }

    TRANSACTIONS {
        int transaction_id PK
        int product_id FK
        int vendor_id FK
        int customer_id FK
        int quantity
        float amount
        string status
        datetime transaction_date
    }
```

---

## Core REST Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `POST` | `/auth/login` | Role-isolated authentication for Admin, Vendor, and Customer portals |
| `POST` | `/auth/register/vendor` | Submit vendor onboarding application (`pending` status) |
| `POST` | `/auth/register/customer` | Register customer account and return session token |
| `GET` | `/vendors`, `/products` | Browse and manage multi-vendor stores and product SKUs |
| `GET` / `PUT` | `/inventory`, `/inventory/{id}` | Monitor warehouse stock levels, alerts, and restock thresholds |
| `GET` / `POST` | `/transactions` | Filter order ledger, place customer orders, and synchronize stock |
| `GET` / `POST` | `/recommendations`, `/recommendations/interactions` | Fetch personalized recommendations and log click/purchase events |
| `GET` | `/analytics/*`, `/executive`, `/sales/*` | Revenue KPIs, category shares, customer segments, and vendor rankings |
| `GET` | `/forecast/*` | Demand forecasting trajectories and model health metrics |

---

## Additional Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)
- [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md)
- [docs/OPERATIONS_MANUAL.md](docs/OPERATIONS_MANUAL.md)
- [docs/ANALYTICS_MODEL_DOCUMENTATION.md](docs/ANALYTICS_MODEL_DOCUMENTATION.md)
- [docs/validation_report.md](docs/validation_report.md)
- [docs/UAT_REPORT.md](docs/UAT_REPORT.md)
