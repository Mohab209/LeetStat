from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.config import get_settings
from app.models.database import init_db
from app.routers import auth, problems, submissions, dna

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="LeetStat API",
    description="Global Statistics Practice Platform - AI-Powered",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    root_path=""  # Railway serves the app directly, no path prefix
)

# CORS - allow the configured frontend (Vercel) + local dev.
# allow_origins can't match wildcards like "https://*.vercel.app", so any
# preview-deployment domain is matched with allow_origin_regex instead.
_static_origins = {
    "http://localhost:5173",
    "http://localhost:3000",
    settings.FRONTEND_URL,
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(_static_origins),
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(problems.router)
app.include_router(submissions.router)
app.include_router(dna.router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "LeetStat API"}


@app.get("/")
async def root():
    return {
        "name": "LeetStat API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }
