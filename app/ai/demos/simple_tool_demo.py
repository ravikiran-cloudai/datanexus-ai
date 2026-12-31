import json

from app.ai.llm.openai_service import OpenAIService


def add_numbers(a, b):
    return a + b


TOOLS = [
    {
        "type": "function",
        "name": "add_numbers",
        "description": "Add two integer numbers.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "integer"},
                "b": {"type": "integer"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    }
]


service = OpenAIService()

try:

    response = service.client.responses.create(
        model=service.config.model,
        input="Add 10 and 20",
        tools=TOOLS,
        tool_choice="required",
        parallel_tool_calls=False,
        store=False
    )

    for item in response.output:

        if item.type == "function_call":

            print("FUNCTION:", item.name)
            print("ARGUMENTS:", item.arguments)

            arguments = json.loads(item.arguments)

            if (
                item.name != "add_numbers"
                or not isinstance(arguments, dict)
                or set(arguments) != {"a", "b"}
                or type(arguments["a"]) is not int
                or type(arguments["b"]) is not int
            ):
                raise ValueError("Invalid tool call")

            result = add_numbers(**arguments)

            print("RESULT:", result)

finally:

    service.close()