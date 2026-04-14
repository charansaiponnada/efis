from dotenv import load_dotenv
load_dotenv() # Load environment variables from .env

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os

from models.database import init_db
from routers import transactions, investigate, reports


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="EFIS — Explainable Fraud Intelligence System",
    description="AI-powered fraud detection with real-time explainability, counterfactual reasoning, and compliance reporting.",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(investigate.router)
app.include_router(transactions.router)
app.include_router(reports.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": "EFIS Backend",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok"}
