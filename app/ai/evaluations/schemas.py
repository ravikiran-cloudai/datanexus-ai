from typing import Literal

from pydantic import BaseModel, ConfigDict


AnswerStatus = Literal[
    "ANSWERED",
    "INSUFFICIENT_INFORMATION"
]


class PromptEvalCase(BaseModel):

    model_config = ConfigDict(extra="forbid")

    id: str
    question: str
    business_data: dict[str, str | int | float]
    expected_status: AnswerStatus
    expected_value: float | None


class PromptEvalAnswer(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: AnswerStatus
    value: float | None
    summary: str