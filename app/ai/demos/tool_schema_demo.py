import json

from pydantic import BaseModel, ConfigDict

from app.ai.tools.definitions import build_tool_definition


class CalculatorArgs(BaseModel):

    model_config = ConfigDict(extra="forbid")


class AddNumbersArgs(CalculatorArgs):

    a: float
    b: float


class MultiplyNumbersArgs(CalculatorArgs):

    a: float
    b: float
    c: float


class SquareRootArgs(CalculatorArgs):

    number: float


TOOLS = [
    build_tool_definition(
        name="add_numbers",
        description="Add two numbers.",
        args_schema=AddNumbersArgs
    ),
    build_tool_definition(
        name="multiply_numbers",
        description="Multiply three numbers.",
        args_schema=MultiplyNumbersArgs
    ),
    build_tool_definition(
        name="square_root",
        description="Calculate the square root of a number.",
        args_schema=SquareRootArgs
    )
]


print(json.dumps(TOOLS, indent=2))