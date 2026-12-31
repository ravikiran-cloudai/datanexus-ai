import argparse
import json

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.analytics_duckdb_tools import (
    register_analytics_tools
)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--gold-run-id",
        required=True
    )

    args = parser.parse_args()

    registry = ToolRegistry()

    register_analytics_tools(
        registry,
        gold_run_id=args.gold_run_id
    )

    executor = ToolExecutor(registry)

    result = executor.execute(
        tool_name="get_delivery_performance",
        arguments_json=json.dumps({
            "customer_state": "RJ"
        }),
        user_permissions=frozenset({
            "analytics:read"
        })
    )

    print("DELIVERY PERFORMANCE:")

    print(
        json.dumps(
            json.loads(result),
            indent=2
        )
    )


if __name__ == "__main__":
    main()