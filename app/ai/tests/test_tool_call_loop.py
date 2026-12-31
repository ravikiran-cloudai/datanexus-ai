import unittest

from types import SimpleNamespace
from unittest.mock import Mock

from app.ai.llm.tool_call_loop import run_tool_loop


class TestToolCallLoop(unittest.TestCase):

    def test_multiple_tool_calls(self):

        client = Mock()
        registry = Mock()
        executor = Mock()

        registry.get_authorized_definitions.return_value = []

        client.responses.create.side_effect = [

            # LLM response 1: two tools
            SimpleNamespace(
                status="completed",
                output=[
                    SimpleNamespace(
                        type="function_call",
                        name="get_order_details",
                        arguments='{"order_id": "example"}',
                        call_id="call_001"
                    ),
                    SimpleNamespace(
                        type="function_call",
                        name="get_seller_performance",
                        arguments='{"limit": 3}',
                        call_id="call_002"
                    )
                ]
            ),

            # LLM response 2: final answer
            SimpleNamespace(
                status="completed",
                output=[],
                output_text="Order and seller details retrieved."
            )
        ]

        executor.execute_safe.side_effect = [
            '{"status": "SUCCESS", "data": {"state": "RJ"}}',
            '{"status": "SUCCESS", "data": {"seller_count": 3}}'
        ]

        result = run_tool_loop(
            client=client,
            model="test-model",
            registry=registry,
            executor=executor,
            question="Show order and seller details",
            instructions="Use authorized tools.",
            user_permissions=frozenset({
                "orders:read",
                "analytics:read"
            })
        )

        self.assertEqual(
            client.responses.create.call_count,
            2
        )

        self.assertEqual(
            executor.execute_safe.call_count,
            2
        )

        self.assertEqual(
            result,
            "Order and seller details retrieved."
        )

        # Verify both tool outputs went back to the LLM
        second_request = (
            client.responses.create.call_args_list[1]
            .kwargs["input"]
        )

        tool_outputs = [
            item for item in second_request
            if isinstance(item, dict)
            and item.get("type") == "function_call_output"
        ]

        self.assertEqual(
            [item["call_id"] for item in tool_outputs],
            ["call_001", "call_002"]
        )


if __name__ == "__main__":
    unittest.main()