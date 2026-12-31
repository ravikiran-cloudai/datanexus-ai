import unittest

from pydantic import ValidationError

from app.ai.tools.schemas import (
    OrderDetailsArgs,
    DeliveryPerformanceArgs,
    DeliveryPerformanceResult
)


class TestToolSchemas(unittest.TestCase):

    def test_valid_order_id(self):

        args = OrderDetailsArgs(
            order_id="0006ec9db01a64e59a68b2c340bf65a7"
        )

        self.assertEqual(len(args.order_id), 32)

    def test_invalid_order_id(self):

        with self.assertRaises(ValidationError):
            OrderDetailsArgs(order_id="12345")

    def test_invalid_order_id_type(self):

        with self.assertRaises(ValidationError):
            OrderDetailsArgs(order_id=12345)

    def test_extra_argument(self):

        with self.assertRaises(ValidationError):
            DeliveryPerformanceArgs(
                customer_state="RJ",
                password="unexpected"
            )

    def test_valid_state(self):

        args = DeliveryPerformanceArgs(
            customer_state="RJ"
        )

        self.assertEqual(args.customer_state, "RJ")

    def test_invalid_state(self):

        with self.assertRaises(ValidationError):
            DeliveryPerformanceArgs(
                customer_state="ZZ"
            )

    def test_invalid_percentage(self):

        with self.assertRaises(ValidationError):
            DeliveryPerformanceResult(
                customer_state="RJ",
                total_orders=100,
                delivered_orders=100,
                eligible_deliveries=100,
                excluded_deliveries=0,
                late_deliveries=10,
                on_time_deliveries=90,
                late_delivery_pct=150,
                gold_run_id="test-run"
            )


if __name__ == "__main__":
    unittest.main()