from app.ai.llm.openai_service import OpenAIService


INSTRUCTIONS = """
ROLE:
    - You are a task planner for DataNexus AI.

AVAILABLE CAPABILITIES:

ORDER_LOOKUP:
Retrieve individual order and customer information.

ANALYTICS:
Retrieve business metrics and aggregated reports.

KNOWLEDGE:
Retrieve business documentation and metric definitions.

TASK:
Break the customer request into executable subtasks.

RULES:
    - Use only the listed capabilities.
    - Identify dependencies between tasks.
    - Identify missing required inputs.
    - Do not execute tasks.
    - Do not fabricate results or customer details.
    - Return a concise execution plan.
    - If unable to find data, say No data avilable

OUTPUT FORMAT:
    Task ID
    Capability
    Task description
    Depends on
    Required inputs

EXAMPLES = [
    ("Track order ABC123.", "ORDER_LOOKUP"),
    ("Show monthly sales growth.", "ANALYTICS"),
    ("What does GMV mean?", "KNOWLEDGE"),
    ("Tell me today's cricket score.", "UNSUPPORTED")
]

"""


def main():

    service = OpenAIService()

    question = """
    Show details of order 0006ec9db01a64e59a68b2c340bf65a7,
    and compare delivery performance in its
    customer state with the national delivery performance.
    """

    try:

        result = service.generate(
            instructions=INSTRUCTIONS,
            user_input=question
        )

        print("\nEXECUTION PLAN:")
        print(result.text)

        print("\nPERFORMANCE:")
        print("Input tokens:", result.input_tokens)
        print("Output tokens:", result.output_tokens)
        print("Latency MS:", result.latency_ms)

    finally:
        service.close()


if __name__ == "__main__":
    main()