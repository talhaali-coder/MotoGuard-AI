from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app import models

from app.routes import health, analysis, evidence

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="MotoGuard AI",
    description=(
        "Intelligent Vehicle Safety, Violation Detection "
        "and Number Plate Recognition System"
    ),
    version="1.0.0"
)

BASE_DIR = Path(__file__).resolve().parents[1]
RESULT_DIR = BASE_DIR / "results"

app.mount(
    "/results",
    StaticFiles(directory=RESULT_DIR),
    name="results"
)

# Frontend connection
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    health.router,
    prefix="/api/health",
    tags=["Health"]
)

app.include_router(
    evidence.router,
    prefix="/api/evidence",
    tags=["Evidence Management"]
)

app.include_router(
    analysis.router,
    prefix="/api/analysis",
    tags=["Analysis"]
)


@app.get("/")
def root():
    return {
        "project": "MotoGuard AI",
        "version": "1.0.0",
        "docs": "/docs"
    }
