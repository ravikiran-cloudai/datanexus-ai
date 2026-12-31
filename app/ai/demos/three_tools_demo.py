import json
import math

from app.ai.llm.openai_service import OpenAIService


# 1. Python functions

def add_numbers(a, b):
    return a + b

def sub_numbers(a, b):
    return a - b

def multiply_numbers(a, b, c):
    return a * b * c


def square_root(number):
    if number < 0:
        raise ValueError("Number must be non-negative")

    return math.sqrt(number)


# 2. Tool definitions

TOOLS = [
    {
        "type": "function",
        "name": "add_numbers",
        "description": "Add two numbers.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "sub_numbers",
        "description": "Substract two numbers.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "multiply_numbers",
        "description": "Multiply three numbers.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"},
                "c": {"type": "number"}
            },
            "required": ["a", "b", "c"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "square_root",
        "description": "Calculate the square root of a non-negative number.",
        "parameters": {
            "type": "object",
            "properties": {
                "number": {"type": "number"}
            },
            "required": ["number"],
            "additionalProperties": False
        },
        "strict": True
    }
]


# 3. Function mapping

FUNCTIONS = {
    "add_numbers": add_numbers,
    "sub_numbers": sub_numbers,
    "multiply_numbers": multiply_numbers,
    "square_root": square_root
}


EXPECTED_ARGS = {
    "add_numbers": {"a", "b"},
    "sub_numbers": {"a", "b"},
    "multiply_numbers": {"a", "b", "c"},
    "square_root": {"number"}
}


# 4. Customer input

question = input("Enter your question:")

service = OpenAIService()

try:

    response = service.client.responses.create(
        model=service.config.model,
        # instructions="you are Genious in Maths",
        input=question,
        tools=TOOLS,
        tool_choice="required",
        parallel_tool_calls=True,
        store=False
    )

    print(json.dumps(
        [item.model_dump(mode="json") for item in response.output],
        indent=2
    ))

    for item in response.output:

        if item.type == "function_call":

            name = item.name

            arguments = json.loads(item.arguments)

            print("\n")
            print("SELECTED TOOL:", name)
            print("ARGUMENTS:", arguments)

            function = FUNCTIONS.get(name)

            if function is None:
                raise ValueError("Unknown tool")

            if (
                not isinstance(arguments, dict)
                or set(arguments) != EXPECTED_ARGS[name]
                or any(
                    type(value) not in (int, float)
                    for value in arguments.values()
                )
            ):
                raise ValueError("Invalid arguments")

            result = function(**arguments)

            print("RESULT:", result)

finally:

    service.close()