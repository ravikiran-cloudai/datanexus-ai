from time import perf_counter
from openai import OpenAI

from app.ai.config import get_llm_config


def main():

    config = get_llm_config()

    start = perf_counter()

    with OpenAI(
        timeout=config.timeout_seconds,
        max_retries=config.max_retries
    ) as client:

        response = client.responses.create(
            model=config.model,
            instructions="You are an e-commerce analytics assistant.",
            input="Explain late delivery percentage in two sentences.",
            reasoning={"effort": config.reasoning_effort},
            max_output_tokens=config.max_output_tokens,
            store=False
        )

    latency = perf_counter() - start

    print("Response:", response.output_text)
    print("Model:", response.model)
    print("Status:", response.status)
    print(f"Latency: {latency:.2f} seconds")

    usage = response.usage

    if usage is None:
        print("Usage information unavailable")
        return

    print("\nToken Usage:")
    print(usage.model_dump_json(indent=2))

    input_tokens = usage.input_tokens
    output_tokens = usage.output_tokens
    cached_tokens = usage.input_tokens_details.cached_tokens

    uncached_tokens = input_tokens - cached_tokens

    if config.model != "gpt-6-luna":
        print("Pricing not configured for this model")
        return

    cache_write_tokens = getattr(
        usage.input_tokens_details,
        "cache_write_tokens",
        0
    ) or 0

    if cache_write_tokens or input_tokens > 272_000:
        print("Request requires additional pricing rules")
        return

    input_cost = (uncached_tokens / 1_000_000) * 0.10

    cached_cost = (cached_tokens / 1_000_000) * 0.01

    output_cost = (output_tokens / 1_000_000) * 0.50

    total_cost = input_cost + cached_cost + output_cost

    print("\nCost Summary:")
    print(f"Input cost:  ${input_cost:.8f}")
    print(f"Cached cost: ${cached_cost:.8f}")
    print(f"Output cost: ${output_cost:.8f}")
    print(f"Total estimated cost: ${total_cost:.8f}")


if __name__ == "__main__":
    main()