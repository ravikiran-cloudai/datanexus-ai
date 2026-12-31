import json
import unittest

from unittest.mock import Mock, patch
from types import SimpleNamespace

from app.ai.tools import analytics_duckdb_tools
from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor

from app.ai.tools.langchain_adapter import (
    build_langchain_tools
)

from app.ai.llm.tool_call_loop import (
    run_tool_loop,
    ToolLoopError
)


class TestToolIntegration(unittest.TestCase):

    def setUp(self):

        self.run_id = "20261226T175943Z-0d5f4d4d"

        analytics_patch = patch.object(
            analytics_duckdb_tools,
            "run_analytics"
        )

        self.mock_analytics = analytics_patch.start()
        self.addCleanup(analytics_patch.stop)

        self.mock_analytics.return_value = {
            "status": "PASS",
            "gold_run_id": self.run_id,
            "truncated": False,
            "results": [
                {
                    "customer_state": "RJ",
                    "total_orders": 100,
                    "delivered_orders": 100,
                    "eligible_deliveries": 100,
                    "excluded_deliveries": 0,
                    "late_deliveries": 10,
                    "on_time_deliveries": 90,
                    "late_delivery_pct": 10.0
                }
            ]
        }

        self.registry = ToolRegistry()

        analytics_duckdb_tools.register_analytics_tools(
            self.registry,
            self.run_id
        )

        self.executor = ToolExecutor(self.registry)

        self.permissions = frozenset({
            "analytics:read"
        })

    def test_authorized_tool_definitions(self):

        definitions = (
            self.registry.get_authorized_definitions(
                self.permissions
            )
        )

        self.assertEqual(len(definitions), 2)

        unauthorized = (
            self.registry.get_authorized_definitions(
                frozenset()
            )
        )

        self.assertEqual(unauthorized, [])

    def test_unauthorized_execution(self):

        result = self.executor.execute_safe(
            "get_delivery_performance",
            '{"customer_state": "RJ"}',
            frozenset()
        )

        data = json.loads(result)

        self.assertEqual(
            data["error"]["code"],
            "ACCESS_DENIED"
        )

        self.mock_analytics.assert_not_called()

    def test_langchain_adapter(self):

        tools = build_langchain_tools(
            self.registry,
            self.executor,
            self.permissions
        )

        tools_by_name = {
            tool.name: tool
            for tool in tools
        }

        result = tools_by_name[
            "get_delivery_performance"
        ].invoke({
            "customer_state": "RJ"
        })

        data = json.loads(result)

        self.assertEqual(data["status"], "SUCCESS")

        self.assertEqual(
            data["data"]["late_delivery_pct"],
            10.0
        )

    def test_invalid_output(self):

        self.mock_analytics.return_value[
            "results"
        ][0]["late_delivery_pct"] = 500

        result = self.executor.execute_safe(
            "get_delivery_performance",
            '{"customer_state": "RJ"}',
            self.permissions
        )

        self.assertEqual(
            json.loads(result)["error"]["code"],
            "INVALID_OUTPUT"
        )

    def test_tool_execution_failure(self):

        self.mock_analytics.side_effect = RuntimeError(
            "Database connection failed"
        )

        result = self.executor.execute_safe(
            "get_delivery_performance",
            '{"customer_state": "RJ"}',
            self.permissions
        )

        self.assertEqual(
            json.loads(result)["error"]["code"],
            "TOOL_EXECUTION_FAILED"
        )

    def test_multiple_calls_with_partial_failure(self):

        client = Mock()

        client.responses.create.side_effect = [

            SimpleNamespace(
                status="completed",
                output=[
                    SimpleNamespace(
                        type="function_call",
                        name="get_delivery_performance",
                        arguments='{"customer_state":"RJ"}',
                        call_id="call_001"
                    ),
                    SimpleNamespace(
                        type="function_call",
                        name="get_delivery_performance",
                        arguments='{"customer_state":"ZZ"}',
                        call_id="call_002"
                    )
                ]
            ),

            SimpleNamespace(
                status="completed",
                output=[],
                output_text=(
                    "RJ late delivery rate is 10%. "
                    "ZZ is not a valid state."
                )
            )
        ]

        result = run_tool_loop(
            client=client,
            model="test-model",
            registry=self.registry,
            executor=self.executor,
            question="Compare delivery rates in RJ and ZZ",
            instructions="Use verified tool results.",
            user_permissions=self.permissions
        )

        self.assertIn("10%", result)

        # Only the valid tool reached the analytics engine
        self.mock_analytics.assert_called_once()

        second_request = (
            client.responses.create.call_args_list[1]
            .kwargs["input"]
        )

        outputs = [
            json.loads(item["output"])
            for item in second_request
            if isinstance(item, dict)
            and item.get("type") == "function_call_output"
        ]

        self.assertEqual(len(outputs), 2)
        self.assertEqual(outputs[0]["status"], "SUCCESS")
        self.assertEqual(outputs[1]["status"], "ERROR")

        self.assertEqual(
            outputs[1]["error"]["code"],
            "INVALID_ARGUMENTS"
        )

    def test_tool_call_limit(self):

        client = Mock()

        client.responses.create.return_value = (
            SimpleNamespace(
                status="completed",
                output=[
                    SimpleNamespace(
                        type="function_call",
                        name="get_delivery_performance",
                        arguments='{"customer_state":"RJ"}',
                        call_id="call_001"
                    )
                ]
            )
        )

        with self.assertRaises(ToolLoopError):

            run_tool_loop(
                client=client,
                model="test-model",
                registry=self.registry,
                executor=self.executor,
                question="Show RJ delivery rate",
                instructions="Use verified results.",
                user_permissions=self.permissions,
                max_tool_calls=0
            )

        self.mock_analytics.assert_not_called()


if __name__ == "__main__":
    unittest.main()