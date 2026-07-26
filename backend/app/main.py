from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from app.models.database import init_db
from app.routers import auth, problems, submissions, dna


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
    redoc_url="/redoc"
)

# CORS - allow Railway frontend + local dev
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url, "http://localhost:5173", "https://leetstat.vercel.app"],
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
