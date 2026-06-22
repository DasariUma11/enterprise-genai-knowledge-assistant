"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.api_routes import router
from app.core.app_settings import settings
from app.utils.app_logging import get_logger

logger = get_logger(__name__)

app = FastAPI(
    title=settings.app_name,
    description="Enterprise GenAI Knowledge Assistant with Agentic RAG",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
async def startup_event():
    logger.info("Starting %s", settings.app_name)


def create_app() -> FastAPI:
    return app
