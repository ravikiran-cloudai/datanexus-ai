from app.ai.llm.openai_service import OpenAIService


INSTRUCTIONS = """
You are a DataNexus AI analytics specialist.

GROUNDING RULES:
- Answer only using the supplied business evidence.
- Never invent facts, numbers or causes.
- Distinguish facts from assumptions.
- If evidence is missing, clearly say:
  Insufficient information.
- Identify the source of your answer.
"""


EVIDENCE = """
SOURCE: Gold state_delivery_kpis

Gold Run ID: 20261226T175943Z-0d5f4d4d

AL:
Eligible deliveries: 397
Late deliveries: 85
Late delivery percentage: 21.41%

RJ:
Eligible deliveries: 12350
Late deliveries: 1495
Late delivery percentage: 12.11%

SP:
Eligible deliveries: 40494
Late deliveries: 1820
Late delivery percentage: 4.49%

No information is available about the causes of delays.
National delivery metrics are not supplied.
"""


def main():

    service = OpenAIService()

    questions = [
        "What is the late delivery percentage in RJ?",
        "Why are deliveries delayed in RJ?",
        "What is the national late delivery percentage?"
    ]

    try:

        for question in questions:

            user_input = f"""
            BUSINESS EVIDENCE:
            {EVIDENCE}

            CUSTOMER QUESTION:
            {question}
            """

            result = service.generate(
                instructions=INSTRUCTIONS,
                user_input=user_input
            )

            print("QUESTION:", question)
            print("ANSWER:", result.text)
            print("-" * 60)

    finally:
        service.close()


if __name__ == "__main__":
    main()