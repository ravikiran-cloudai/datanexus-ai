TOOL_PERMISSIONS = {
    "get_order_details": "orders:read",
    "get_customer_orders": "orders:read",
    "get_seller_performance": "analytics:read",
    "get_delivery_performance": "analytics:read",
    "search_documents": "knowledge:read"
}


class ToolAuthorizationError(PermissionError):
    pass


def authorize_tool(
    tool_name: str,
    user_permissions: frozenset[str]
) -> None:

    required_permission = TOOL_PERMISSIONS.get(
        tool_name
    )

    # Deny tools that are not registered

    if required_permission is None:

        raise ToolAuthorizationError(
            "Tool is not permitted"
        )

    # Deny users without the required permission

    if required_permission not in user_permissions:

        raise ToolAuthorizationError(
            "Insufficient permissions"
        )