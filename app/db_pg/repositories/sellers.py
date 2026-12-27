import re

from sqlalchemy.orm import Session

from app.db_pg.models import OrderItem
from app.db_pg.repositories.orders import (
    get_orders_by_item_filter
)


def get_seller_orders(
    db: Session,
    seller_id: str,
    limit: int = 20,
    offset: int = 0
):

    if not re.fullmatch(r"[a-f0-9]{32}", seller_id):
        raise ValueError("Invalid seller ID")

    result = get_orders_by_item_filter(
        db,
        OrderItem.seller_id == seller_id,
        limit,
        offset
    )

    return {
        "seller_id": seller_id,
        **result
    }