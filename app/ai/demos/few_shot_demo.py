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
    - 
"""

EXAMPLES = [
    ("Track order ABC123.", "ORDER_LOOKUP"),
    ("Show monthly sales growth.", "ANALYTICS"),
    ("What does GMV mean?", "KNOWLEDGE"),
    ("Tell me today's cricket score.", "UNSUPPORTED")
]


TEST_CASES = [
    ("Show my order XYZ456.", "ORDER_LOOKUP"),
    ("What is our delivery rate?", "ANALYTICS"),
    ("What does delivery rate mean?", "KNOWLEDGE"),
    ("Who is the best football player?", "UNSUPPORTED")
]


def build_prompt(examples):

    prompt = INSTRUCTIONS

    if examples:

        prompt += "\nEXAMPLES:\n"

        for question, intent in examples:

            prompt += (
                f"\nQuestion: {question}\n"
                f"Intent: {intent}\n"
            )

    return prompt


def evaluate(service, name, examples):

    instructions = build_prompt(examples)

    correct = 0
    total_tokens = 0
    total_latency = 0

    print(f"\n{name}")
    print("=" * 60)

    for question, expected in TEST_CASES:

        result = service.generate(
            instructions=instructions,
            user_input=question
        )

        predicted = result.text.strip()

        if predicted not in ALLOWED_INTENTS:
            predicted = "INVALID_OUTPUT"

        passed = predicted == expected

        correct += int(passed)

        total_tokens += result.total_tokens or 0
        total_latency += result.latency_ms

        print("Question:", question)
        print("Expected:", expected)
        print("Predicted:", predicted)
        print("Result:", "PASS" if passed else "FAIL")
        print("-" * 60)

    accuracy = correct / len(TEST_CASES) * 100

    return {
        "technique": name,
        "accuracy": round(accuracy, 2),
        "total_tokens": total_tokens,
        "avg_latency_ms": round(
            total_latency / len(TEST_CASES), 2
        )
    }


def main():

    service = OpenAIService()

    try:

        results = [
            evaluate(service, "ZERO_SHOT", []),

            evaluate(service, "ONE_SHOT", EXAMPLES[:1]),

            evaluate(service, "FEW_SHOT", EXAMPLES)
        ]

        print("\nCOMPARISON RESULTS")
        print("=" * 60)

        for result in results:
            print(result)

    finally:
        service.close()


if __name__ == "__main__":
    main()