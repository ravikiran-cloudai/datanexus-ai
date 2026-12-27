from datetime import datetime

from pydantic import BaseModel


class CustomerOrderSummary(BaseModel):

    order_id: str
    order_status: str
    customer_state: str | None
    purchase_timestamp: datetime | None


class CustomerOrdersResponse(BaseModel):

    customer_unique_id: str
    limit: int
    offset: int
    has_more: bool

    orders: list[CustomerOrderSummary]