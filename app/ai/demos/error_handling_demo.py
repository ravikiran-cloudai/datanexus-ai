from openai import (
    OpenAI,
    OpenAIError,
    AuthenticationError,
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    APIStatusError
)

from app.ai.config import get_llm_config


def main():

    config = get_llm_config()

    try:

        with OpenAI(
            timeout=config.timeout_seconds,
            max_retries=config.max_retries
        ) as client:

            response = client.responses.create(
                model=config.model,
                input="Explain delivery performance in one sentence.",
                reasoning={"effort": config.reasoning_effort},
                max_output_tokens=config.max_output_tokens,
                store=False
            )

        if response.status != "completed":
            print("LLM response did not complete")
            return 1

        print("Status: SUCCESS")
        print("Response:", response.output_text)

        return 0

    except AuthenticationError:
        print("ERROR: Authentication failed")

    except RateLimitError as exc:

        if exc.code == "insufficient_quota":
            print("ERROR: API quota exhausted")
        else:
            print("ERROR: API rate limit exceeded")

    except APITimeoutError:
        print("ERROR: Request timed out")

    except APIConnectionError:
        print("ERROR: Unable to connect to OpenAI")

    except APIStatusError as exc:
        print("ERROR: OpenAI API request failed")
        print("HTTP status:", exc.status_code)
        print("Request ID:", exc.request_id)

    except OpenAIError:
        print("ERROR: OpenAI client failure")

    return 1


if __name__ == "__main__":
    raise SystemExit(main())