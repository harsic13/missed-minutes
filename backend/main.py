from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.services.moss import MossService

# Shared Moss service — instantiated once, shared via dependency injection in routers
moss_service = MossService(settings)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize Moss index on startup. No cleanup needed (stateless HTTP clients)."""
    await moss_service.initialize_index()
    yield


app = FastAPI(
    title="Missed Minutes API",
    description=(
        "Employee Brain API for processing and querying meeting transcripts. "
        "Store transcripts in Hyperspell, index them in Moss for semantic search, "
        "and use an LLM to generate summaries, extract follow-ups, and answer questions."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import routers after moss_service is defined (routers import moss_service from here)
from backend.routers import transcripts, chat  # noqa: E402

app.include_router(transcripts.router, prefix="/transcripts", tags=["Transcripts"])
app.include_router(chat.router, prefix="/chat", tags=["Chat"])


@app.get("/health", tags=["Health"])
async def health_check():
    """Check API status and configured LLM provider."""
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "moss_index": settings.moss_index_name,
    }
