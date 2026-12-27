import re

from sqlalchemy.orm import Session

from app.db_pg.models import OrderItem
from app.db_pg.repositories.orders import (
    get_orders_by_item_filter
)


def get_product_orders(
    db: Session,
    product_id: str,
    limit: int = 20,
    offset: int = 0
):

    if not re.fullmatch(r"[a-f0-9]{32}", product_id):
        raise ValueError("Invalid product ID")

    result = get_orders_by_item_filter(
        db,
        OrderItem.product_id == product_id,
        limit,
        offset
    )

    return {
        "product_id": product_id,
        **result
    }