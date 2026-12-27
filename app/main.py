import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.api.orders import router as orders_router
from app.api.customers import router as customers_router
from app.api.analytics import router as analytics_router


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
app.include_router(orders_router)
app.include_router(customers_router)
app.include_router(analytics_router)


@app.get("/")
def root():
    return {
        "application": settings.app_name,
        "version": settings.app_version,
    }