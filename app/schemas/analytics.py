from typing import Any, Literal

from pydantic import BaseModel, Field


class AnalyticsResponse(BaseModel):

    status: Literal["PASS"]
    dataset_id: str
    gold_run_id: str
    query_name: str
    row_count: int = Field(ge=0)
    truncated: bool

    results: list[dict[str, Any]]