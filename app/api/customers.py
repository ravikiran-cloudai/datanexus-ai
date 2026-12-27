from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, HTTPException
from sqlalchemy.orm import Session

from app.db_pg.session import get_db

from app.db_pg.repositories.customers import (
    get_customer_orders
)

from app.schemas.customers import (
    CustomerOrdersResponse
)


router = APIRouter(
    prefix="/api/v1/customers",
    tags=["Customers"]
)


@router.get(
    "/{customer_unique_id}/orders",
    response_model=CustomerOrdersResponse
)
def lookup_customer_orders(
    customer_unique_id: Annotated[
        str,
        Path(pattern=r"^[a-f0-9]{32}$")
    ],
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0
):

    result =  get_customer_orders(
        db,
        customer_unique_id,
        limit=limit,
        offset=offset
        )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    return result