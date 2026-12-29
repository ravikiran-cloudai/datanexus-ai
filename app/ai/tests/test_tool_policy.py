import unittest

from app.ai.guardrails.tool_policy import (
    authorize_tool,
    ToolAuthorizationError
)


class TestToolPolicy(unittest.TestCase):

    def test_authorized_tool(self):

        authorize_tool(
            "get_delivery_performance",
            frozenset({"analytics:read"})
        )

    def test_unauthorized_tool(self):

        with self.assertRaises(ToolAuthorizationError):

            authorize_tool(
                "get_order_details",
                frozenset({"analytics:read"})
            )

    def test_unregistered_tool(self):

        with self.assertRaises(ToolAuthorizationError):

            authorize_tool(
                "delete_orders",
                frozenset({"orders:read"})
            )

    def test_no_permissions(self):

        with self.assertRaises(ToolAuthorizationError):

            authorize_tool(
                "get_seller_performance",
                frozenset()
            )

    def test_multiple_permissions(self):

        authorize_tool(
            "get_customer_orders",
            frozenset({
                "orders:read",
                "analytics:read"
            })
        )


if __name__ == "__main__":
    unittest.main()