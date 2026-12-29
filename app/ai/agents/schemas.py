from typing import Literal

from pydantic import BaseModel, ConfigDict


class IntentResponse(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    intent: Literal[
        "ORDER_LOOKUP",
        "ANALYTICS",
        "KNOWLEDGE",
        "UNSUPPORTED"
    ]

    requires_clarification: bool