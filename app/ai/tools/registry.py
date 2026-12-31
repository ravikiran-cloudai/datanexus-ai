from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel

from app.ai.tools.definitions import build_tool_definition

from app.ai.guardrails.tool_policy import (
    authorize_tool,
    ToolAuthorizationError
)

@dataclass(frozen=True)
class RegisteredTool:

    name: str
    description: str
    handler: Callable
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]


class ToolRegistry:

    def __init__(self):

        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:

        if tool.name in self._tools:
            raise ValueError(
                f"Tool already registered: {tool.name}"
            )

        self._tools[tool.name] = tool

    def get(self, name: str) -> RegisteredTool:

        if name not in self._tools:
            raise UnknownToolError(f"Unknown tool: {name}")

        return self._tools[name]

    def get_definitions(self) -> list[dict]:

        return [
            build_tool_definition(
                name=tool.name,
                description=tool.description,
                args_schema=tool.input_schema
            )
            for tool in self._tools.values()
        ]

    def get_authorized_definitions(
        self,
        user_permissions: frozenset[str]
    ) -> list[dict]:

        definitions = []

        for tool in self._tools.values():

            try:
                authorize_tool(
                    tool.name,
                    user_permissions
                )

            except ToolAuthorizationError:
                continue

            definitions.append(
                build_tool_definition(
                    name=tool.name,
                    description=tool.description,
                    args_schema=tool.input_schema
                )
            )

        return definitions


class UnknownToolError(ValueError):
    pass

