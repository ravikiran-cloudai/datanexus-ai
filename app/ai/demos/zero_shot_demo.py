from app.ai.llm.openai_service import OpenAIService


ALLOWED_INTENTS = {
    "ORDER_LOOKUP",
    "ANALYTICS",
    "KNOWLEDGE",
    "UNSUPPORTED"
}


INSTRUCTIONS = """
ROLE:
    You are an intent classifier for DataNexus AI.

TASK:
    Classify the customer question into exactly one category:

        ORDER_LOOKUP:
            Requests for individual order or customer records.

        ANALYTICS:
            Requests for aggregated metrics, trends, rankings
            or business performance.

        KNOWLEDGE:
            Requests for business definitions, documentation
            or explanations of metrics.

        UNSUPPORTED:
            Requests outside the supported e-commerce domain
            or requests that cannot be classified confidently.

RULES:
    - Return only the category name.
    - Do not answer the customer question.
    - Do not provide explanations.
    - Do not invent new categories.
"""


def main():

    service = OpenAIService()

    questions = [
        "What is the status of order ABC123?",
        "Which state has the highest late delivery rate?",
        "How is GMV calculated?",
        "Who won the cricket match?"
    ]

    try:

        for question in questions:

            result = service.generate(
                instructions=INSTRUCTIONS,
                user_input=question
            )

            intent = result.text.strip()

            if intent not in ALLOWED_INTENTS:
                intent = "INVALID_OUTPUT"

            print("Question:", question)
            print("Intent:", intent)
            print("Tokens:", result.total_tokens)
            print("Latency MS:", result.latency_ms)
            print("-" * 60)

    finally:
        service.close()


if __name__ == "__main__":
    main()