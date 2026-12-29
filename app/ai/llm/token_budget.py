from dataclasses import dataclass

import tiktoken


@dataclass(frozen=True)
class TokenBudget:

    input_tokens: int
    context_window: int
    reserved_output_tokens: int
    safety_margin: int

    @property
    def max_input_tokens(self) -> int:
        return (
            self.context_window
            - self.reserved_output_tokens
            - self.safety_margin
        )

    @property
    def remaining_tokens(self) -> int:
        return self.max_input_tokens - self.input_tokens

    @property
    def fits(self) -> bool:
        return self.remaining_tokens >= 0


def count_tokens(
    text: str,
    encoding_name: str = "o200k_base"
) -> int:

    encoding = tiktoken.get_encoding(encoding_name)

    return len(encoding.encode_ordinary(text))


def check_token_budget(
    text: str,
    *,
    context_window: int,
    reserved_output_tokens: int,
    safety_margin: int = 100,
    encoding_name: str = "o200k_base"
) -> TokenBudget:

    if context_window <= 0:
        raise ValueError("Context window must be positive")

    if reserved_output_tokens < 0 or safety_margin < 0:
        raise ValueError("Token reserves cannot be negative")

    if reserved_output_tokens + safety_margin >= context_window:
        raise ValueError("No input token capacity remaining")

    return TokenBudget(
        input_tokens=count_tokens(text, encoding_name),
        context_window=context_window,
        reserved_output_tokens=reserved_output_tokens,
        safety_margin=safety_margin
    )