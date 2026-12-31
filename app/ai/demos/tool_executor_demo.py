import json

from app.ai.tools.registry import (
    RegisteredTool,
    ToolRegistry
)

from app.ai.tools.executor import ToolExecutor

from app.ai.tools.schemas import (
    DeliveryPerformanceArgs,
    DeliveryPerformanceResult
)


def get_delivery_performance(customer_state: str):

    # Demo data only
    if customer_state != "RJ":
        raise ValueError("Demo supports RJ only")

    return {
        "customer_state": customer_state,
        "total_orders": 12852,
        "delivered_orders": 12350,
        "eligible_deliveries": 12350,
        "excluded_deliveries": 0,
        "late_deliveries": 1495,
        "on_time_deliveries": 10855,
        "late_delivery_pct": 12.11,
        "gold_run_id": "20261226T175943Z-0d5f4d4d"
    }


def main():

    # Create tool registry
    registry = ToolRegistry()

    # Register our tool
    registry.register(
        RegisteredTool(
            name="get_delivery_performance",
            description="Retrieve delivery performance by state",
            handler=get_delivery_performance,
            input_schema=DeliveryPerformanceArgs,
            output_schema=DeliveryPerformanceResult
        )
    )

    print("REGISTERED TOOL DEFINITIONS:")

    #Create the defination
    registry.get_definitions()

    print(
        json.dumps(
            registry.get_definitions(),
            indent=2
        )
    )

    # Initialize executor
    executor = ToolExecutor(registry)

    # Simulate arguments received from LLM
    result = executor.execute(
        tool_name="get_delivery_performance",
        arguments_json='{"customer_state": "RJ"}',
        user_permissions=frozenset({"analytics:read"})
    )

    print("\nTOOL EXECUTION RESULT:")

    print(json.dumps(json.loads(result), indent=2))


if __name__ == "__main__":
    main()