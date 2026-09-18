# BlueprintIQ

**Universal Pre-Development Data Engineering Architecture & Verification Platform**

BlueprintIQ is an enterprise data engineering pre-development governance platform. It automates business requirement clarification, dimensional data modeling validation, source-to-target mapping verification, and source system analysis (SSA) before data pipeline development begins.

---

## 1. System & Deployment Architecture

```
                               GitHub Repository
                                       │
                     ┌─────────────────┴─────────────────┐
                     │                                   │
                     ▼                                   ▼
              Vercel Frontend                      Render Backend
              React 19 / Vite                      FastAPI / Python
              (Single Page App)                    (REST API Service)
                     │                                   │
                     └─────────────────┬─────────────────┘
                                       │
                     ┌─────────────────┴─────────────────┐
                     │                                   │
                     ▼                                   ▼
       Supabase Platform Database           Supabase SSA Source Database
       (Application / Governance)           (Customer Source Systems)
       ──────────────────────────           ────────────────────────────
       • 33 Governance Tables               • Customer Business Data
       • Projects, Requirements             • Strict Read-Only Analysis
       • Findings, Decisions                • Dynamic Schema Discovery
       • Analysis Runs & Executions         • Column & Table Profiling
       • STTM Mappings & Data Models        • Candidate Grain Evaluation
       • Audit Trails & Artifacts           • Zero DDL/DML Permissions
```

---

## 2. Architecture & Database Separation

BlueprintIQ strictly separates platform governance from customer source systems:

1. **BlueprintIQ Platform (Application DB)**:
   - Managed PostgreSQL instance hosting all platform state, project workspaces, requirements versions, decision audits, and analysis metadata.
   - Configured via `DATABASE_URL`.
2. **Source System Analysis (Source DB)**:
   - Dedicated external PostgreSQL customer database containing raw business source tables.
   - Accessed exclusively in read-only mode (`default_transaction_read_only=on`).
   - Normal users never enter source database credentials; the backend introspects catalogs dynamically using server-side configuration.
   - Configured via `SSA_SOURCE_DB_*` environment variables.

---

## 3. Project Structure

```
BlueprintIQ/
├── frontend/                     # React / Vite Single Page Application
│   ├── src/                      # UI components, pages, and API client
│   ├── package.json              # Frontend dependencies and build scripts
│   ├── vite.config.js            # Vite build configuration
│   ├── vercel.json               # Vercel SPA route rewrite rules
│   └── .env.example              # Frontend environment variable template
│
├── backend/                      # FastAPI Python Application
│   ├── main.py                   # FastAPI entrypoint, CORS, & health checks
│   ├── database.py               # SQLAlchemy connection manager & migrations
│   ├── models/                   # Pydantic schemas and SQLAlchemy models
│   ├── routes/                   # API endpoint routers
│   ├── services/                 # Analysis engines, SSA adapters, validators
│   ├── analysis_results/         # Fixed reference analysis result datasets
│   ├── BlueprintIQ_Knowledge_Base/ # Authoritative domain assessment standards
│   ├── requirements.txt          # Python runtime dependencies
│   └── .env.example              # Backend environment variable template
│
├── BlueprintIQ_Knowledge_Base/   # Repository-level standard documentation
├── render.yaml                   # Infrastructure-as-code for Render deployment
├── .gitignore                    # Repository secret and artifact exclusion rules
└── README.md                     # Platform overview and deployment guide
```

---

## 4. Local Development Setup

### Prerequisites
- Node.js 18+ and npm
- Python 3.10+ / 3.12
- PostgreSQL database access (e.g. Supabase)

### Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Create `backend/.env` based on `backend/.env.example` and configure your credentials.
5. Start the development server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   Backend API will be accessible at: `http://localhost:8000` (Swagger docs: `http://localhost:8000/docs`).

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Create `frontend/.env` based on `frontend/.env.example`:
   ```bash
   VITE_API_BASE_URL=http://localhost:8000/api
   ```
4. Start the development server:
   ```bash
   npm run dev
   ```
   Frontend will be accessible at: `http://localhost:5173`.

---

## 5. Deployment Guide

### A. Vercel Deployment (Frontend)
1. Import the repository into Vercel.
2. Set **Root Directory** to `frontend`.
3. Build Settings:
   - **Framework Preset**: Vite
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Environment Variables:
   - `VITE_API_BASE_URL`: `https://<YOUR-RENDER-BACKEND-URL>/api`
5. Deploy. SPA client-side routing is handled automatically via `frontend/vercel.json`.

### B. Render Deployment (Backend)
1. Create a new **Web Service** on Render connected to this repository (or deploy using `render.yaml`).
2. Service Settings:
   - **Root Directory**: `backend`
   - **Environment**: `Python`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
3. Environment Variables (configure in Render Dashboard):
   | Variable | Description | Example |
   | :--- | :--- | :--- |
   | `ENVIRONMENT` | Runtime environment | `production` |
   | `PYTHON_VERSION` | Python version | `3.12.0` |
   | `FRONTEND_URL` | Allowed CORS frontend origins (comma-separated) | `https://your-app.vercel.app` |
   | `DATABASE_URL` | Supabase Application DB connection string | `postgresql://postgres.<REF>:<PASS>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require` |
   | `SSA_SOURCE_DB_HOST` | SSA Source DB host | `aws-0-<REGION>.pooler.supabase.com` |
   | `SSA_SOURCE_DB_PORT` | SSA Source DB port | `5432` |
   | `SSA_SOURCE_DB_NAME` | SSA Source DB name | `postgres` |
   | `SSA_SOURCE_DB_USER` | SSA Source DB username | `postgres.<SSA_REF>` |
   | `SSA_SOURCE_DB_PASSWORD` | SSA Source DB password | `<SOURCE_DB_PASSWORD>` |
   | `SSA_SOURCE_DB_SCHEMA` | SSA Source DB default schema | `public` |
   | `SSA_SOURCE_DB_SSL_MODE` | SSA Source DB SSL mode | `require` |
4. Deploy and verify health at `https://<YOUR-RENDER-BACKEND-URL>/health`.

---

## 6. Security Guarantees

- **Zero Client-Side Credentials**: Passwords and connection parameters for both databases are stored strictly in server-side environment variables and are never exposed in frontend bundles or API responses.
- **Strict Read-Only Source Introspection**: Source system queries are executed under transaction-level read-only locks with automatic DDL/DML blocking.
- **CORS Protection**: Access to backend APIs is restricted to configured frontend domains.
