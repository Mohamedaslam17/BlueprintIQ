import os
import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base, check_db_health
from models import db_models
from routes import project_routes

# Ensure database schema is initialized on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="BlueprintIQ API",
    description="Universal Pre-Development Data Engineering Architecture & Verification Platform",
    version="1.0.0"
)

# Configure CORS for local development and deployed environments
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
env_origin = os.getenv("FRONTEND_URL")
if env_origin:
    origins.append(env_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register project routing module
app.include_router(project_routes.router, prefix="/api/projects", tags=["projects"])

@app.get("/health")
@app.get("/api/health")
def health_check():
    """
    Sanitized system and database health check.
    Does not leak credentials or sensitive connection strings.
    """
    db_health = check_db_health()
    is_healthy = db_health["status"] == "connected"
    return {
        "status": "healthy" if is_healthy else "unhealthy",
        "database": db_health["status"],
        "database_type": db_health["database_type"],
        "environment": os.getenv("ENVIRONMENT", "development"),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
