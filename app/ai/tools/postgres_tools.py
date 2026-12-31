from contextlib import contextmanager

from app.db_pg.session import get_db

from app.db_pg.repositories.orders import (
    get_order_details as fetch_order_details
)

from app.db_pg.repositories.customers import (
    get_customer_orders as fetch_customer_orders
)

from app.ai.tools.registry import (
    RegisteredTool,
    ToolRegistry
)

from app.ai.tools.schemas import (
    OrderDetailsArgs,
    OrderLookupResult,
    CustomerOrdersArgs,
    CustomerOrdersLookupResult
)


db_session = contextmanager(get_db)


# ----------------------------------
# Order lookup tool
# ----------------------------------

def get_order_details(order_id: str) -> dict:

    with db_session() as db:

        result = fetch_order_details(db, order_id)

    return {
        "found": result is not None,
        "order_id": order_id,
        "data": result
    }


# ----------------------------------
# Customer orders tool
# ----------------------------------

def get_customer_orders(
    customer_unique_id: str,
    limit: int,
    offset: int
) -> dict:

    with db_session() as db:

        result = fetch_customer_orders(
            db,
            customer_unique_id,
            limit=limit,
            offset=offset
        )

    return {
        "found": result is not None,
        "customer_unique_id": customer_unique_id,
        "data": result
    }


# ----------------------------------
# Register PostgreSQL tools
# ----------------------------------

def register_postgres_tools(
    registry: ToolRegistry
) -> None:

    registry.register(
        RegisteredTool(
            name="get_order_details",
            description=(
                "Retrieve order details, purchased items, "
                "delivery dates and late delivery status "
                "using an Olist order ID."
            ),
            handler=get_order_details,
            input_schema=OrderDetailsArgs,
            output_schema=OrderLookupResult
        )
    )

    registry.register(
        RegisteredTool(
            name="get_customer_orders",
            description=(
                "Retrieve paginated order history using "
                "customer_unique_id, not customer_id."
            ),
            handler=get_customer_orders,
            input_schema=CustomerOrdersArgs,
            output_schema=CustomerOrdersLookupResult
        )
    )