import logging
from typing import Annotated

import duckdb

from fastapi import APIRouter, HTTPException, Query

from app.schemas.analytics import AnalyticsResponse
from app.services.analytics import engine


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Analytics"]
)


@router.get("/queries")
def list_available_queries():

    return {
        "available_queries": list(engine.ALLOWED_QUERIES),
        "max_rows": engine.MAX_ROWS
    }


@router.get(
    "/{query_name}",
    response_model=AnalyticsResponse
)
def execute_analytics(
    query_name: str,
    run_id: Annotated[
        str,
        Query(pattern=r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}$")
    ]
):

    if query_name not in engine.ALLOWED_QUERIES:
        raise HTTPException(
            status_code=422,
            detail="Unsupported analytics query"
        )

    if not (engine.GOLD_ROOT / run_id).is_dir():
        raise HTTPException(
            status_code=404,
            detail="Gold run not found"
        )

    try:

        return engine.run_analytics(
            query_name=query_name,
            run_id=run_id
        )

    except (ValueError, KeyError):

        logger.exception("Invalid Gold data")

        raise HTTPException(
            status_code=409,
            detail="Gold data validation failed"
        )

    except FileNotFoundError:

        logger.exception("Required analytics file missing")

        raise HTTPException(
            status_code=503,
            detail="Required analytics data unavailable"
        )

    except duckdb.Error:

        logger.exception("Analytics query execution failed")

        raise HTTPException(
            status_code=500,
            detail="Analytics query failed"
        )