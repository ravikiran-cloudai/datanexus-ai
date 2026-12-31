from pydantic import ValidationError

from app.ai.tools.schemas import (
    OrderDetailsArgs,
    DeliveryPerformanceArgs,
    DeliveryPerformanceResult
)


def main():

    # Valid order ID
    args = OrderDetailsArgs.model_validate({
        "order_id": "0006ec9db01a64e59a68b2c340bf65a7"
    })

    print("VALID ORDER INPUT:")
    print(args.model_dump_json(indent=2))

    # Invalid order ID
    try:
        OrderDetailsArgs.model_validate({
            "order_id": "12345"
        })

    except ValidationError as e:
        print("\nINVALID ORDER INPUT:")
        print(e)

    # Valid delivery input
    args = DeliveryPerformanceArgs.model_validate({
        "customer_state": "RJ"
    })

    print("\nVALID DELIVERY INPUT:")
    print(args.model_dump_json(indent=2))

    # Validate historical analytics result
    result = DeliveryPerformanceResult.model_validate({
        "customer_state": "RJ",
        "total_orders": 12852,
        "delivered_orders": 12350,
        "eligible_deliveries": 12350,
        "excluded_deliveries": 0,
        "late_deliveries": 1495,
        "on_time_deliveries": 10855,
        "late_delivery_pct": 12.11,
        "gold_run_id": "20261226T175943Z-0d5f4d4d"
    })

    print("\nVALIDATED TOOL OUTPUT:")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()