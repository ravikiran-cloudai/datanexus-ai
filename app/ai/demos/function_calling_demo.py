import json

from app.ai.llm.openai_service import OpenAIService

from app.ai.guardrails.tool_policy import authorize_tool


# 1. Actual Python function

def get_delivery_performance(customer_state):

    data = {
        "AL": 21.41,
        "RJ": 12.11,
        "SP": 4.49
    }

    return {
        "customer_state": customer_state,
        "late_delivery_pct": data[customer_state],
        "source": "Historical Olist evaluation data"
    }


# 2. Define the tool for the LLM

TOOLS = [
    {
        "type": "function",

        "name": "get_delivery_performance",

        "description": (
            "Get the historical late delivery "
            "percentage for a Brazilian state."
        ),

        "parameters": {
            "type": "object",

            "properties": {
                "customer_state": { "type": "string", "enum": ["AL", "RJ", "SP"] }
            },

            "required": ["customer_state"],

            "additionalProperties": False
        },

        "strict": True
    }
]


INSTRUCTIONS = """
You are a DataNexus AI analytics specialist.

Use tools only when they are relevant to the
customer's business question.

Do not call tools for unrelated questions.

If a question is outside the supported e-commerce
domain, explain that it is unsupported.

Never invent statistics.
"""


def main():

    service = OpenAIService()

    config = service.config

    messages = [
        {
            "role": "user",
            "content": (
                "What is the late delivery percentage in RJ? "
            )
        }
    ]

    try:

        # 3. First LLM API call

        response = service.client.responses.create(

            model=config.model,

            instructions=INSTRUCTIONS,

            input=messages,

            tools=TOOLS,

            tool_choice="auto",

            parallel_tool_calls=False,

            reasoning={
                "effort": config.reasoning_effort
            },

            max_output_tokens=config.max_output_tokens,

            store=False
        )

        if response.status != "completed":
            raise RuntimeError("Incomplete LLM response")

        # 4. Preserve the response items

        messages.extend(response.output)

        tool_calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]

        if not tool_calls:
            print("NO TOOL SELECTED")
            print(response.output_text)
            return

        if len(tool_calls) > 1:
            raise RuntimeError("Unexpected multiple tool calls")

        for item in tool_calls:

            print("TOOL NAME:", item.name)
            print("CALL ID:", item.call_id)
            print("ARGUMENTS:", item.arguments)

            # 5. Validate and authorize

            if item.name != "get_delivery_performance":
                raise ValueError("Unexpected tool")

            arguments = json.loads(item.arguments)

            if (
                not isinstance(arguments, dict)
                or set(arguments) != {"customer_state"}
                or arguments["customer_state"] not in [
                    "AL", "RJ", "SP"
                ]
            ):
                raise ValueError("Invalid tool arguments")

            authorize_tool(
                item.name,
                frozenset({"analytics:read"})
            )

            # 6. Execute our Python function

            result = get_delivery_performance(
                **arguments
            )

            print("\nTOOL RESULT:")
            print(json.dumps(result, indent=2))

            # 7. Send the result back to the LLM

            messages.append({
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": json.dumps(result)
            })

        # 8. Second LLM API call

        final_response = service.client.responses.create(

            model=config.model,

            instructions=INSTRUCTIONS,

            input=messages,

            tools=TOOLS,

            tool_choice="none",

            reasoning={
                "effort": config.reasoning_effort
            },

            max_output_tokens=config.max_output_tokens,

            store=False
        )

        if final_response.status != "completed":
            raise RuntimeError("Incomplete final response")

        print("\nFINAL AI RESPONSE:")
        print(final_response.output_text)

    finally:

        service.close()


if __name__ == "__main__":
    main()