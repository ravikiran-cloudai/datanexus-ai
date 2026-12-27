import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db_pg.models import Order, OrderItem


def get_order_details(db: Session, order_id: str):

    if not re.fullmatch(r"[a-f0-9]{32}", order_id):
        raise ValueError("Invalid Olist order ID")

    statement = select(Order).where(
        Order.order_id == order_id
    )

    order = db.execute(
        statement
    ).scalar_one_or_none()

    if order is None:
        return None

    items_statement = (
        select(OrderItem)
        .where(OrderItem.order_id == order_id)
        .order_by(OrderItem.order_item_id)
    )

    items = db.execute(
        items_statement
    ).scalars().all()

    # None means the order has not been delivered yet
    is_late = None

    if (
        order.order_delivered_customer_date
        and order.order_estimated_delivery_date
    ):
        is_late = (
            order.order_delivered_customer_date.date()
            > order.order_estimated_delivery_date.date()
        )

    return {
        "order_id": order.order_id,
        "customer_id": order.customer_id,
        "customer_state": order.customer_state,
        "order_status": order.order_status,
        "order_delivered_customer_date": order.order_delivered_customer_date,
        "order_estimated_delivery_date": order.order_estimated_delivery_date,
        "is_late": is_late,

        "purchase_timestamp": (
            order.order_purchase_timestamp.isoformat()
            if order.order_purchase_timestamp
            else None
        ),

        "source_gold_run_id": order.source_gold_run_id,

        "items": [
            {
                "order_item_id": item.order_item_id,
                "product_id": item.product_id,
                "seller_id": item.seller_id,
                "item_value": str(item.item_value)
                    if item.item_value is not None else None,
                "freight_value": str(item.freight_value)
                    if item.freight_value is not None else None,
            }
            for item in items
        ]
    }


def get_orders_by_item_filter(
    db: Session,
    condition,
    limit: int = 20,
    offset: int = 0):

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    if offset < 0:
        raise ValueError("Offset cannot be negative")

    matching_orders = select(
        OrderItem.order_id
    ).where(condition)

    statement = (
        select(Order)
        .where(Order.order_id.in_(matching_orders))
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

    return {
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