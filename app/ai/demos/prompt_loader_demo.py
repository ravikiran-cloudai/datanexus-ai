import json

from app.ai.prompts.loader import (
    load_prompt,
    render_prompt
)

from app.ai.llm.openai_service import OpenAIService


def main():

    prompt = load_prompt(
        name="analytics",
        version="v2"
    )

    rendered = render_prompt(
        prompt,
        {
            "source": "Olist Gold analytics",
            "business_data": json.dumps({
                "total_orders": 99441,
                "delivered_orders": 96478,
                "delivery_rate_pct": 97.02
            }),
            "question": "How is our delivery performance?"
        }
    )

    print("PROMPT:", rendered.name)
    print("VERSION:", rendered.version)

    service = OpenAIService()

    try:

        result = service.generate(
            instructions=rendered.instructions,
            user_input=rendered.user_input
        )

        print("\nAI RESPONSE:")
        print(result.text)

        print("\nTOKENS:", result.total_tokens)
        print("LATENCY MS:", result.latency_ms)

    finally:
        service.close()


if __name__ == "__main__":
    main()