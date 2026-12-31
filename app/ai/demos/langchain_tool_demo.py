import json

from langchain_core.tools import tool


@tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers and return their sum."""

    return a + b


print("OBJECT TYPE:", type(add_numbers).__name__)

print("TOOL NAME:", add_numbers.name)

print("DESCRIPTION:", add_numbers.description)

print("INPUT SCHEMA:")

print(json.dumps(
    add_numbers.args,
    indent=2
))

print("RESULT:", add_numbers.invoke({
    "a": 10,
    "b": 20
}))