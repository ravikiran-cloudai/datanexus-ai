import json

from langchain_core.tools import StructuredTool

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor


def make_handler(
    executor: ToolExecutor,
    tool_name: str,
    user_permissions: frozenset[str]
):

    def handler(**kwargs):

        return executor.execute_safe(
            tool_name=tool_name,
            arguments_json=json.dumps(kwargs),
            user_permissions=user_permissions
        )

    return handler


def build_langchain_tools(
    registry: ToolRegistry,
    executor: ToolExecutor,
    user_permissions: frozenset[str]
) -> list[StructuredTool]:

    langchain_tools = []

    authorized_definitions = (
        registry.get_authorized_definitions(
            user_permissions
        )
    )

    for definition in authorized_definitions:

        registered_tool = registry.get(
            definition["name"]
        )

        handler = make_handler(
            executor,
            registered_tool.name,
            user_permissions
        )

        langchain_tool = StructuredTool.from_function(
            func=handler,
            name=registered_tool.name,
            description=registered_tool.description,
            args_schema=registered_tool.input_schema
        )

        langchain_tools.append(langchain_tool)

    return langchain_tools