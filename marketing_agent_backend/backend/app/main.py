from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.logging_config import configure_logging
from app.db.session import Base, engine

configure_logging()

app = FastAPI(
    title="Marketing Agent Chatbot — Backend",
    description="FastAPI layer: Front End payload -> Master Agent -> Tools -> MS SQL / VectorDB / LLM",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.on_event("startup")
def on_startup():
    # Creates tables from app/db/models.py if they don't already exist.
    # In production, prefer Alembic migrations over create_all.
    Base.metadata.create_all(bind=engine)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}
