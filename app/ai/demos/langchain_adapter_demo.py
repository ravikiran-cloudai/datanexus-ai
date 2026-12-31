import json

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.analytics_duckdb_tools import (
    register_analytics_tools
)

from app.ai.tools.langchain_adapter import (
    build_langchain_tools
)


def main():

    registry = ToolRegistry()

    register_analytics_tools(
        registry,
        gold_run_id="20261226T175943Z-0d5f4d4d"
    )

    executor = ToolExecutor(registry)

    tools = build_langchain_tools(
        registry,
        executor,
        frozenset({"analytics:read"})
    )

    tools_by_name = {
        tool.name: tool
        for tool in tools
    }

    print("LANGCHAIN TOOLS:")

    for name in tools_by_name:
        print(name)

    result = tools_by_name[
        "get_delivery_performance"
    ].invoke({
        "customer_state": "RJ"
    })

    print("\nRESULT:")

    print(json.dumps(
        json.loads(result),
        indent=2
    ))


if __name__ == "__main__":
    main()