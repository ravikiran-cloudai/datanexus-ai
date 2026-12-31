import json

from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.postgres_tools import (
    register_postgres_tools
)


def main():

    registry = ToolRegistry()

    register_postgres_tools(registry)

    executor = ToolExecutor(registry)

    permissions = frozenset({"orders:read"})

    # Test 1: Order details
    order_result = executor.execute(
        tool_name="get_order_details",
        arguments_json=json.dumps({
            "order_id": "0006ec9db01a64e59a68b2c340bf65a7"
        }),
        user_permissions=permissions
    )

    print("ORDER DETAILS:")
    print(json.dumps(json.loads(order_result), indent=2))

    # Test 2: Customer orders
    customer_result = executor.execute(
        tool_name="get_customer_orders",
        arguments_json=json.dumps({
            "customer_unique_id":
                "7ed0ea20347f67fe61d1c99fdf8556ae",
            "limit": 5,
            "offset": 0
        }),
        user_permissions=permissions
    )

    print("\nCUSTOMER ORDERS:")
    print(json.dumps(json.loads(customer_result), indent=2))

    # Test 3: Missing order
    missing_order = executor.execute(
        tool_name="get_order_details",
        arguments_json=json.dumps({
            "order_id": "00000000000000000000000000000000"
        }),
        user_permissions=permissions
    )

    print("\nMISSING ORDER:")
    print(json.dumps(json.loads(missing_order), indent=2))


if __name__ == "__main__":
    main()