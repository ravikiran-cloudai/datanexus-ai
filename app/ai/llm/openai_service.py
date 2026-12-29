from time import perf_counter

from openai import (
    OpenAI,
    OpenAIError,
    AuthenticationError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError
)

from app.ai.config import LLMConfig, get_llm_config
from app.ai.llm.schemas import LLMResponse

from typing import TypeVar
from pydantic import BaseModel, ValidationError


SchemaT = TypeVar("SchemaT", bound=BaseModel)


class LLMServiceError(RuntimeError):
    pass


class OpenAIService:

    def __init__(
        self,
        config: LLMConfig | None = None,
        client: OpenAI | None = None
    ):

        self.config = (
            config if config is not None
            else get_llm_config()
        )

        self._owns_client = client is None

        self.client = (
            client if client is not None
            else OpenAI(
                timeout=self.config.timeout_seconds,
                max_retries=self.config.max_retries
            )
        )

    def generate(
        self,
        instructions: str,
        user_input: str
    ) -> LLMResponse:

        start = perf_counter()

        try:

            response = self.client.responses.create(
                model=self.config.model,
                instructions=instructions,
                input=user_input,
                reasoning={
                    "effort": self.config.reasoning_effort
                },
                max_output_tokens=(
                    self.config.max_output_tokens
                ),
                store=False
            )

        except AuthenticationError:
            raise LLMServiceError(
                "Authentication failed"
            ) from None

        except RateLimitError as exc:

            message = (
                "API quota exhausted"
                if exc.code == "insufficient_quota"
                else "API rate limit exceeded"
            )

            raise LLMServiceError(message) from None

        except APITimeoutError:
            raise LLMServiceError(
                "LLM request timed out"
            ) from None

        except APIConnectionError:
            raise LLMServiceError(
                "Unable to connect to LLM provider"
            ) from None

        except APIStatusError as exc:
            raise LLMServiceError(
                f"Provider HTTP error: {exc.status_code}"
            ) from None

        except OpenAIError:
            raise LLMServiceError(
                "OpenAI service failure"
            ) from None

        if response.status != "completed":
            raise LLMServiceError(
                f"Response status: {response.status}"
            )

        if not response.output_text.strip():
            raise LLMServiceError(
                "No text returned"
            )

        latency_ms = (
            perf_counter() - start
        ) * 1000

        usage = response.usage

        return LLMResponse(
            provider="openai",
            model=response.model,
            response_id=response.id,
            text=response.output_text,
            status=response.status,
            input_tokens=usage.input_tokens if usage else None,
            output_tokens=usage.output_tokens if usage else None,
            total_tokens=usage.total_tokens if usage else None,
            latency_ms=round(latency_ms, 2)
        )

    def close(self):
        if self._owns_client:
            self.client.close()

    def generate_structured(
        self,
        instructions: str,
        user_input: str,
        schema: type[SchemaT]
    ) -> SchemaT:

        try:

            response = self.client.responses.parse(

                model=self.config.model,
                instructions=instructions,
                input=user_input,
                text_format=schema,
                reasoning={
                    "effort": self.config.reasoning_effort
                },
                max_output_tokens=(
                    self.config.max_output_tokens
                ),

                store=False
            )

        except ValidationError:

            raise LLMServiceError(
                "Structured response validation failed"
            ) from None

        except OpenAIError:

            raise LLMServiceError(
                "Structured LLM request failed"
            ) from None

        if response.status != "completed":

            raise LLMServiceError(
                f"Response status: {response.status}"
            )

        parsed = response.output_parsed

        if parsed is None:

            raise LLMServiceError(
                "No structured output returned"
            )

        return parsed