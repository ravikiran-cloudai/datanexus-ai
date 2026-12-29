import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import Literal

load_dotenv()


class LLMConfig(BaseModel):

    model: str = Field(min_length=1)

    reasoning_effort: Literal[
        "none", "low", "medium", "high", "xhigh", "max"
    ] = "none"

    max_output_tokens: int = Field(
        default=500, gt=0
    )

    timeout_seconds: float = Field(
        default=30.0, gt=0
    )

    max_retries: int = Field(
        default=2, ge=0
    )


def get_llm_config() -> LLMConfig:

    return LLMConfig(
        model=os.environ["OPENAI_MODEL"],
        reasoning_effort=os.getenv(
            "OPENAI_REASONING_EFFORT", "none"
        ),
        max_output_tokens=os.getenv(
            "OPENAI_MAX_OUTPUT_TOKENS", "500"
        ),
        timeout_seconds=os.getenv(
            "OPENAI_TIMEOUT_SECONDS", "30"
        ),
        max_retries=os.getenv(
            "OPENAI_MAX_RETRIES", "2"
        )
    )