from pydantic import BaseModel


class LLMResponse(BaseModel):

    provider: str
    model: str
    response_id: str
    text: str
    status: str

    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None

    latency_ms: float