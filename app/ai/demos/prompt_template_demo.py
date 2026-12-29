import json
from pathlib import Path
from string import Template

import yaml

from app.ai.llm.openai_service import OpenAIService


PROMPT_FILE = (
    Path(__file__).resolve().parents[1]
    / "prompts"
    / "analytics"
    / "v2.yaml"
)


def main():

    with PROMPT_FILE.open(encoding="utf-8") as file:
        prompt = yaml.safe_load(file)

    business_data = {
        "total_orders": 99441,
        "delivered_orders": 96478,
        "canceled_orders": 625,
        "delivery_rate_pct": 97.02
    }

    variables = {
        "source": "Olist Gold analytics",
        "business_data": json.dumps(
            business_data,
            indent=2
        ),
        "question": "How is our delivery performance?"
    }

    template = Template(prompt["user_input_template"])

    user_input = template.substitute(variables)

    print("PROMPT NAME:", prompt["name"])
    print("PROMPT VERSION:", prompt["version"])

    print("\nRENDERED USER INPUT:")
    print(user_input)

    service = OpenAIService()

    try:

        instructions = prompt["instructions"]

        examples = prompt.get("examples", [])

        if examples:

            instructions += """

            REFERENCE EXAMPLES:

            These examples demonstrate expected behavior only.
            Their values are not evidence for the current question.
            """

            for example in examples:

                instructions += f"""
                INPUT:
                {example["input"]}

                EXPECTED OUTPUT:
                {example["output"]}
                """


        result = service.generate(
            instructions=instructions,
            user_input=user_input
        )

        print("\nAI RESPONSE:")
        print(result.text)

        print("\nTOKEN USAGE:")
        print(result.total_tokens)

    finally:
        service.close()


if __name__ == "__main__":
    main()