import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_pg.models import Order


MAX_ROWS = 100


def get_customer_orders(
    db: Session,
    customer_unique_id: str,
    limit: int = 20,
    offset: int = 0
):

    if not re.fullmatch(
        r"[a-f0-9]{32}", customer_unique_id
    ):
        raise ValueError("Invalid customer unique ID")

    if not 1 <= limit <= MAX_ROWS:
        raise ValueError("Limit must be between 1 and 100")

    if offset < 0:
        raise ValueError("Offset cannot be negative")

    statement = (
        select(Order)
        .where(
            Order.customer_unique_id == customer_unique_id
        )
        .order_by(
            Order.order_purchase_timestamp.desc().nulls_last(),
            Order.order_id
        )
        .limit(limit + 1)
        .offset(offset)
    )

    orders = db.execute(
        statement
    ).scalars().all()

    # An empty first page means the customer does not exist
    if not orders and offset == 0:
        return None

    return {
        "customer_unique_id": customer_unique_id,
        "limit": limit,
        "offset": offset,
        "has_more": len(orders) > limit,

        "orders": [
            {
                "order_id": order.order_id,
                "order_status": order.order_status,
                "customer_state": order.customer_state,
                "purchase_timestamp": (
                    order.order_purchase_timestamp.isoformat()
                    if order.order_purchase_timestamp
                    else None
                )
            }
            for order in orders[:limit]
        ]
    }