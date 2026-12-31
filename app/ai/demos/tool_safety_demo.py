import json

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.postgres_tools import (
    register_postgres_tools
)

from app.ai.tools.analytics_duckdb_tools import (
    register_analytics_tools
)


def main():

    registry = ToolRegistry()

    register_postgres_tools(registry)

    register_analytics_tools(
        registry,
        gold_run_id="20261226T175943Z-0d5f4d4d"
    )

    executor = ToolExecutor(registry)

    permissions = frozenset({"analytics:read"})

    print("AUTHORIZED TOOLS:")

    for tool in registry.get_authorized_definitions(
        permissions
    ):
        print(tool["name"])

    cases = [
        (
            "get_delivery_performance",
            '{"customer_state": "ZZ"}'
        ),
        (
            "get_order_details",
            '{"order_id": "0006ec9db01a64e59a68b2c340bf65a7"}'
        ),
        (
            "unknown_tool",
            '{}'
        )
    ]

    for name, arguments in cases:

        result = executor.execute_safe(
            name,
            arguments,
            permissions
        )

        print("\nTOOL:", name)
        print(json.dumps(json.loads(result), indent=2))


if __name__ == "__main__":
    main()