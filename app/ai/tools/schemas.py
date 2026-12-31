import re
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


# Common input configuration
class ToolInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )


# Common output configuration
class ToolOutput(BaseModel):
    model_config = ConfigDict(
        extra="forbid"
    )

class ToolExecutionError(ToolOutput):

    code: str
    message: str


class ToolExecutionResult(ToolOutput):

    status: Literal["SUCCESS", "ERROR"]
    data: dict | None
    error: ToolExecutionError | None


# ----------------------------------
# Order lookup input
# ----------------------------------

class OrderDetailsArgs(ToolInput):

    order_id: str

    @field_validator("order_id")
    @classmethod
    def validate_order_id(cls, value: str) -> str:

        if not re.fullmatch(r"[0-9a-f]{32}", value):
            raise ValueError("Invalid order ID")

        return value


# ----------------------------------
# Order lookup output
# ----------------------------------

class OrderItemResult(ToolOutput):

    order_item_id: int
    product_id: str
    seller_id: str
    item_value: Decimal | None
    freight_value: Decimal | None


class OrderDetailsResult(ToolOutput):

    order_id: str
    customer_id: str
    customer_state: str
    order_status: str

    order_delivered_customer_date: datetime | None
    order_estimated_delivery_date: datetime | None
    is_late: bool | None

    purchase_timestamp: datetime | None
    source_gold_run_id: str | None

    items: list[OrderItemResult]

# ----------------------------------
# Delivery performance input
# ----------------------------------

class DeliveryPerformanceArgs(ToolInput):

    customer_state: str

    @field_validator("customer_state")
    @classmethod
    def validate_state(cls, value: str) -> str:

        valid_states = {
            "AC", "AL", "AP", "AM", "BA", "CE",
            "DF", "ES", "GO", "MA", "MT", "MS",
            "MG", "PA", "PB", "PR", "PE", "PI",
            "RJ", "RN", "RS", "RO", "RR", "SC",
            "SP", "SE", "TO"
        }

        if value not in valid_states:
            raise ValueError("Invalid Brazilian state")

        return value


# ----------------------------------
# Delivery performance output
# ----------------------------------

class DeliveryPerformanceResult(ToolOutput):

    customer_state: str
    total_orders: int = Field(ge=0)
    delivered_orders: int = Field(ge=0)
    eligible_deliveries: int = Field(ge=0)
    excluded_deliveries: int = Field(ge=0)
    late_deliveries: int = Field(ge=0)
    on_time_deliveries: int = Field(ge=0)
    late_delivery_pct: float = Field(ge=0, le=100)
    gold_run_id: str


# ----------------------------------
# Seller performance input
# ----------------------------------

class SellerPerformanceArgs(ToolInput):

    # seller_performance.sql returns the top 10 sellers
    limit: int = Field(
        ge=1,
        le=10,
        description="Number of top sellers to return, from 1 to 10"
    )


# ----------------------------------
# Seller performance output
# ----------------------------------

class SellerPerformanceItem(ToolOutput):

    seller_id: str
    total_orders: int = Field(ge=0)
    delivered_orders: int = Field(ge=0)
    delivery_rate_pct: float = Field(ge=0, le=100)
    seller_rank: int = Field(ge=1)


class SellerPerformanceResult(ToolOutput):

    row_count: int = Field(ge=0)
    results: list[SellerPerformanceItem]
    gold_run_id: str


# ----------------------------------
# Customer orders input
# ----------------------------------

class CustomerOrdersArgs(ToolInput):

    customer_unique_id: str
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)

    @field_validator("customer_unique_id")
    @classmethod
    def validate_customer_id(cls, value: str) -> str:

        if not re.fullmatch(r"[a-f0-9]{32}", value):
            raise ValueError("Invalid customer unique ID")

        return value


# ----------------------------------
# Customer orders output
# ----------------------------------

class CustomerOrderItem(ToolOutput):

    order_id: str
    order_status: str
    customer_state: str
    purchase_timestamp: datetime | None


class CustomerOrdersResult(ToolOutput):

    customer_unique_id: str
    limit: int
    offset: int
    has_more: bool
    orders: list[CustomerOrderItem]


# ----------------------------------
# Lookup response schemas
# ----------------------------------

class OrderLookupResult(ToolOutput):

    found: bool
    order_id: str
    data: OrderDetailsResult | None


class CustomerOrdersLookupResult(ToolOutput):

    found: bool
    customer_unique_id: str
    data: CustomerOrdersResult | None