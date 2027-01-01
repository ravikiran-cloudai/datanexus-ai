import unittest
from unittest.mock import Mock

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage
)

from langchain_core.tools import StructuredTool

from app.ai.workflows.analytics_graph import (
    build_analytics_graph
)


class TestAnalyticsGraph(unittest.TestCase):

    def setUp(self):

        self.model = Mock()

        self.model.bind_tools.return_value = self.model

        self.delivery_handler = Mock(
            return_value={
                "customer_state": "RJ",
                "late_delivery_pct": 12.11
            }
        )

        self.order_handler = Mock(
            return_value={
                "order_status": "delivered",
                "customer_state": "RJ"
            }
        )

        def get_delivery_performance(customer_state: str):
            """Retrieve delivery performance by state."""
            return self.delivery_handler(customer_state)

        def get_order_details(order_id: str):
            """Retrieve order details."""
            return self.order_handler(order_id)

        self.tools = [
            StructuredTool.from_function(
                get_delivery_performance
            ),
            StructuredTool.from_function(
                get_order_details
            )
        ]

    def run_graph(self, responses, **limits):

        self.model.invoke.side_effect = responses

        graph = build_analytics_graph(
            self.model,
            self.tools,
            **limits
        )

        return graph.invoke(
            {
                "messages": [
                    HumanMessage(content="Test question")
                ],
                "llm_calls": 0,
                "tool_calls": 0,
                "executed_nodes": [],
                "status": "STARTED"
            },
            config={"recursion_limit": 24}
        )

    def delivery_call(self):

        return {
            "name": "get_delivery_performance",
            "args": {"customer_state": "RJ"},
            "id": "call_delivery"
        }

    def order_call(self):

        return {
            "name": "get_order_details",
            "args": {"order_id": "test-order"},
            "id": "call_order"
        }

    def test_direct_response(self):

        result = self.run_graph([
            AIMessage(content="Hello")
        ])

        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["llm_calls"], 1)
        self.assertEqual(result["tool_calls"], 0)

        self.delivery_handler.assert_not_called()
        self.order_handler.assert_not_called()

    def test_single_tool(self):

        result = self.run_graph([
            AIMessage(
                content="",
                tool_calls=[self.delivery_call()]
            ),
            AIMessage(content="Late delivery rate is 12.11%")
        ])

        self.assertEqual(result["status"], "COMPLETED")
        self.assertEqual(result["llm_calls"], 2)
        self.assertEqual(result["tool_calls"], 1)

        self.delivery_handler.assert_called_once_with("RJ")

    def test_multiple_tools(self):

        result = self.run_graph([
            AIMessage(
                content="",
                tool_calls=[
                    self.delivery_call(),
                    self.order_call()
                ]
            ),
            AIMessage(content="Both results retrieved")
        ])

        self.assertEqual(result["llm_calls"], 2)
        self.assertEqual(result["tool_calls"], 2)

        self.delivery_handler.assert_called_once_with("RJ")
        self.order_handler.assert_called_once_with("test-order")

    def test_dependent_tools(self):

        result = self.run_graph([
            AIMessage(
                content="",
                tool_calls=[self.order_call()]
            ),
            AIMessage(
                content="",
                tool_calls=[self.delivery_call()]
            ),
            AIMessage(content="Order delivered. RJ rate is 12.11%")
        ])

        self.assertEqual(result["llm_calls"], 3)
        self.assertEqual(result["tool_calls"], 2)

        second_llm_input = (
            self.model.invoke.call_args_list[1].args[0]
        )

        tool_result = second_llm_input[-1]

        self.assertIsInstance(tool_result, ToolMessage)
        self.assertEqual(tool_result.tool_call_id, "call_order")
        self.assertIn("RJ", str(tool_result.content))

    def test_llm_limit(self):

        result = self.run_graph(
            [
                AIMessage(
                    content="",
                    tool_calls=[self.delivery_call()]
                )
            ],
            max_llm_calls=1
        )

        self.assertEqual(result["status"], "LIMIT_REACHED")
        self.assertEqual(result["llm_calls"], 1)
        self.assertEqual(result["tool_calls"], 0)

        self.delivery_handler.assert_not_called()

    def test_tool_limit(self):

        result = self.run_graph(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        self.delivery_call(),
                        self.order_call()
                    ]
                )
            ],
            max_tool_calls=1
        )

        self.assertEqual(result["status"], "LIMIT_REACHED")
        self.assertEqual(result["tool_calls"], 0)

        self.delivery_handler.assert_not_called()
        self.order_handler.assert_not_called()

    def test_tool_exception(self):

        self.delivery_handler.side_effect = RuntimeError(
            "Simulated internal failure"
        )

        result = self.run_graph([
            AIMessage(
                content="",
                tool_calls=[self.delivery_call()]
            ),
            AIMessage(content="Unable to retrieve delivery data")
        ])

        self.assertEqual(result["llm_calls"], 2)
        self.assertEqual(result["tool_calls"], 1)

        tool_messages = [
            message
            for message in result["messages"]
            if isinstance(message, ToolMessage)
        ]

        self.assertEqual(len(tool_messages), 1)
        self.assertIn(
            "Tool execution failed",
            str(tool_messages[0].content)
        )

        self.assertNotIn(
            "Simulated internal failure",
            str(tool_messages[0].content)
        )


if __name__ == "__main__":
    unittest.main()