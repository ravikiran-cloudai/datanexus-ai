from time import perf_counter

from openai import OpenAI

from app.ai.config import get_llm_config


def main():

    config = get_llm_config()

    start = perf_counter()
    first_text_time = None
    final_response = None

    with OpenAI(
        timeout=config.timeout_seconds,
        max_retries=config.max_retries
    ) as client:

        with client.responses.create(
            model=config.model,
            instructions="You are an AWS Expert",
            input="Explain five important things on S3 bucket",
            reasoning={"effort": config.reasoning_effort},
            max_output_tokens=config.max_output_tokens,
            store=False,
            stream=True
        ) as stream:

            for event in stream:

                if event.type == "response.output_text.delta":

                    if first_text_time is None:
                        first_text_time = perf_counter()

                    print(
                        event.delta,
                        end="",
                        flush=True
                    )

                elif event.type == "response.completed":

                    final_response = event.response

                elif event.type in (
                    "response.failed",
                    "response.incomplete",
                    "error"
                ):
                    raise RuntimeError(
                        f"Streaming ended: {event.type}"
                    )

    end = perf_counter()

    if final_response is None:
        raise RuntimeError("Stream ended without completion")

    print("\n\nStream completed")

    if first_text_time is not None:
        print(
            f"Time to first text: "
            f"{first_text_time - start:.2f} seconds"
        )

    print(f"Total latency: {end - start:.2f} seconds")

    if final_response.usage is not None:
        print(
            f"Total tokens: "
            f"{final_response.usage.total_tokens}"
        )


if __name__ == "__main__":
    main()