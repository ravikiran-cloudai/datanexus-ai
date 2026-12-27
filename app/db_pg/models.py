from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import String, Integer, Numeric
from sqlalchemy import DateTime, ForeignKey

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship
)


class Base(DeclarativeBase):
    pass


class Order(Base):

    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(
        String(32),
        primary_key=True
    )

    customer_id: Mapped[str] = mapped_column(
        String(32),
        index=True
    )

    customer_unique_id: Mapped[str] = mapped_column(
        String(32),
        index=True
    )

    customer_state: Mapped[str | None] = mapped_column(
        String(2)
    )

    order_status: Mapped[str] = mapped_column(
        String(32)
    )

    order_purchase_timestamp: Mapped[datetime] = mapped_column(
        DateTime
    )

    # Empty until the order is delivered
    order_delivered_customer_date: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    order_estimated_delivery_date: Mapped[datetime | None] = mapped_column(
        DateTime
    )

    items: Mapped[list[OrderItem]] = relationship(
        back_populates="order"
    )

    source_gold_run_id: Mapped[str | None] = mapped_column(
    String(64),
    nullable=True
    )


class OrderItem(Base):

    __tablename__ = "order_items"

    order_id: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("orders.order_id"),
        primary_key=True
    )

    order_item_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=False
    )

    product_id: Mapped[str] = mapped_column(
        String(32)
    )

    seller_id: Mapped[str] = mapped_column(
        String(32),
        index=True
    )

    item_value: Mapped[Decimal] = mapped_column(
        Numeric(18, 2)
    )

    freight_value: Mapped[Decimal] = mapped_column(
        Numeric(18, 2)
    )

    order: Mapped[Order] = relationship(
        back_populates="items"
    )