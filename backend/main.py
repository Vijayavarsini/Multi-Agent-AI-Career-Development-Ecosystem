"""
Personalized Career Agentic Ecosystem - FastAPI Backend
Main application entry point
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.auth import router as auth_router
from api.agents import router as agents_router
from api.resume import router as resume_router
from api.chat import router as chat_router
from api.dashboard import router as dashboard_router
from api.export import router as export_router
from api.debug import router as debug_router
from db.database import init_db
from memory.vector_store import init_vector_store
from core.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("career_ecosystem.log"),
    ],
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown events"""
    logger.info("Starting Career Ecosystem Backend...")
    await init_db()
    logger.info("Database initialized")
    init_vector_store()
    logger.info("Vector store initialized")
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    logger.info("Application startup complete")
    yield
    logger.info("Shutting down Career Ecosystem Backend...")


app = FastAPI(
    title="Personalized Career Agentic Ecosystem",
    description="Multi-agent AI system for career management",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
app.include_router(agents_router, prefix="/api/agents", tags=["Agents"])
app.include_router(resume_router, prefix="/api/resume", tags=["Resume"])
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])
app.include_router(dashboard_router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(export_router, prefix="/api/export", tags=["Export"])
app.include_router(debug_router, prefix="/api/debug", tags=["Debug"])


@app.get("/")
async def root():
    return {"message": "Career Ecosystem API is running", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
