from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy.orm import Session

from app.db_pg.session import get_db
from app.db_pg.repositories.orders import get_order_details
from app.schemas.orders import OrderDetailResponse


router = APIRouter(
    prefix="/api/v1/orders",
    tags=["Orders"]
)


@router.get(
    "/{order_id}",
    response_model=OrderDetailResponse
)
def lookup_order(
    order_id: Annotated[
        str,
        Path(pattern=r"^[a-f0-9]{32}$")
    ],
    db: Annotated[Session, Depends(get_db)]
):

    result = get_order_details(db, order_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return result