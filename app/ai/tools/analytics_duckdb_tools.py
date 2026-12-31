from functools import partial

from app.services.analytics.engine import run_analytics

from app.ai.tools.registry import (
    RegisteredTool,
    ToolRegistry
)

from app.ai.tools.schemas import (
    DeliveryPerformanceArgs,
    DeliveryPerformanceResult,
    SellerPerformanceArgs,
    SellerPerformanceResult
)


def get_delivery_performance(
    customer_state: str,
    *,
    gold_run_id: str
) -> dict:

    result = run_analytics(
        query_name="delivery_performance",
        run_id=gold_run_id
    )

    if result["status"] != "PASS":
        raise ValueError("Analytics query failed")

    if result["truncated"]:
        raise ValueError("Incomplete delivery performance data")

    matching_rows = [
        row
        for row in result["results"]
        if row["customer_state"] == customer_state
    ]

    if not matching_rows:
        raise LookupError(
            f"No delivery data found for {customer_state}"
        )

    if len(matching_rows) != 1:
        raise ValueError("Duplicate state delivery records")

    return {
        **matching_rows[0],
        "gold_run_id": result["gold_run_id"]
    }


def get_seller_performance(
    limit: int,
    *,
    gold_run_id: str
) -> dict:

    result = run_analytics(
        query_name="seller_performance",
        run_id=gold_run_id
    )

    if result["status"] != "PASS":
        raise ValueError("Analytics query failed")

    # The SQL is already ordered by seller_rank
    sellers = result["results"][:limit]

    return {
        "row_count": len(sellers),
        "results": sellers,
        "gold_run_id": result["gold_run_id"]
    }


def register_analytics_tools(
    registry: ToolRegistry,
    gold_run_id: str
) -> None:

    registry.register(
        RegisteredTool(
            name="get_delivery_performance",
            description=(
                "Retrieve historical delivery performance "
                "and late delivery percentage for a Brazilian state."
            ),
            handler=partial(
                get_delivery_performance,
                gold_run_id=gold_run_id
            ),
            input_schema=DeliveryPerformanceArgs,
            output_schema=DeliveryPerformanceResult
        )
    )

    registry.register(
        RegisteredTool(
            name="get_seller_performance",
            description=(
                "Retrieve the top sellers ranked by number of "
                "delivered orders, with their delivery rate."
            ),
            handler=partial(
                get_seller_performance,
                gold_run_id=gold_run_id
            ),
            input_schema=SellerPerformanceArgs,
            output_schema=SellerPerformanceResult
        )
    )