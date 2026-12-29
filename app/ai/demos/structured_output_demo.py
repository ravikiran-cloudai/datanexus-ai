from app.ai.llm.openai_service import OpenAIService

from app.ai.agents.schemas import IntentResponse


INSTRUCTIONS = """
You are the DataNexus AI supervisor.

Classify the customer request into:

ORDER_LOOKUP:
Individual order and customer information.

ANALYTICS:
Business metrics, trends and rankings.

KNOWLEDGE:
Business documentation and metric definitions.

UNSUPPORTED:
Questions outside the supported domain.

Set requires_clarification to true when required
information is missing or the request is ambiguous.

Do not answer the customer question.
"""


def main():

    service = OpenAIService()

    try:

        result = service.generate_structured(
            instructions=INSTRUCTIONS,
            user_input=(
                "Which state has the highest "
                "late delivery percentage?"
            ),
            schema=IntentResponse
        )

        print("OBJECT TYPE:", type(result).__name__)

        print("INTENT:", result.intent)

        print(
            "CLARIFICATION:",
            result.requires_clarification
        )

        print("\nJSON RESPONSE:")
        print(result.model_dump_json(indent=2))

    finally:
        service.close()


if __name__ == "__main__":
    main()