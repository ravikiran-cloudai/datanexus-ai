from datetime import datetime

from pydantic import BaseModel


class OrderItemResponse(BaseModel):

    order_item_id: int
    product_id: str
    seller_id: str
    item_value: str | None
    freight_value: str | None


class OrderDetailResponse(BaseModel):

    order_id: str
    customer_id: str
    customer_state: str | None
    order_status: str
    purchase_timestamp: datetime | None
    source_gold_run_id: str | None

    items: list[OrderItemResponse]