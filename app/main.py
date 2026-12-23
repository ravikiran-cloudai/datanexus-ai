import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router
from app.core.config import get_settings
from app.core.logging_config import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("datanexus")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("application_started")
    yield
    logger.info("application_stopped")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.include_router(router)

@app.get("/")
def root():
    return {
        "application": settings.app_name,
        "version": settings.app_version,
    }