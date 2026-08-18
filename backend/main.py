from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import project_routes

app = FastAPI(title="BlueprintIQ API")

import os
from database import engine, Base
from models import db_models

# Create tables on startup
Base.metadata.create_all(bind=engine)

# Configure CORS for local development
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

app.include_router(project_routes.router, prefix="/api/projects", tags=["projects"])

@app.get("/api/health")
def health_check():
    return {"status": "ok"}
