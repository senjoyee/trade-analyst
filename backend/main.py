"""
FastAPI application entry point.
Serves the backend API and the frontend static files.
"""

import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from backend.config import APP_HOST, APP_PORT, LOG_LEVEL, FRONTEND_DIR, DATA_DIR, LOGS_DIR
from backend.routers.analysis import router as analysis_router
from backend.routers.ws import router as ws_router

# ─── Logging ──────────────────────────────────────────────
LOGS_DIR.mkdir(parents=True, exist_ok=True)
log_file = LOGS_DIR / "app.log"

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s │ %(name)-30s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        RotatingFileHandler(log_file, maxBytes=10485760, backupCount=5, encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)

# ─── App ──────────────────────────────────────────────────
app = FastAPI(
    title="Agentic Stock Portfolio Analyst",
    description="Multi-agent AI system for portfolio analysis powered by GPT-5.4",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ──────────────────────────────────────────────
app.include_router(analysis_router)
app.include_router(ws_router)

# ─── Ensure data directory exists ─────────────────────────
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ─── Static files (frontend) ─────────────────────────────
if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")


@app.get("/")
async def serve_frontend():
    """Serve the main dashboard."""
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"message": "Agentic Stock Portfolio Analyst API", "docs": "/docs"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "stock-analyst"}


# ─── Run ──────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=APP_HOST,
        port=APP_PORT,
        reload=True,
        reload_excludes=["logs/*", "data/*", "*.db", "*.log"],
        log_level=LOG_LEVEL.lower(),
    )
