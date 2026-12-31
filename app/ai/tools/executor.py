import logging

from pydantic import ValidationError

from app.ai.tools.registry import (
    ToolRegistry,
    UnknownToolError
)

from app.ai.guardrails.tool_policy import (
    authorize_tool,
    ToolAuthorizationError
)

from app.ai.tools.schemas import (
    ToolExecutionResult,
    ToolExecutionError
)


logger = logging.getLogger(__name__)


class ToolExecutor:

    def __init__(self, registry: ToolRegistry):

        self.registry = registry

    def _prepare(
        self,
        tool_name,
        arguments_json,
        user_permissions
    ):

        tool = self.registry.get(tool_name)

        authorize_tool(
            tool_name,
            user_permissions
        )

        arguments = tool.input_schema.model_validate_json(
            arguments_json
        )

        return tool, arguments

    # Existing execution method
    def execute(
        self,
        tool_name: str,
        arguments_json: str,
        user_permissions: frozenset[str]
    ) -> str:

        tool, arguments = self._prepare(
            tool_name,
            arguments_json,
            user_permissions
        )

        result = tool.handler(
            **arguments.model_dump()
        )

        validated_result = tool.output_schema.model_validate(
            result
        )

        return validated_result.model_dump_json()

    # Common error response
    def _error(self, code: str, message: str) -> str:

        return ToolExecutionResult(
            status="ERROR",
            data=None,
            error=ToolExecutionError(
                code=code,
                message=message
            )
        ).model_dump_json()

    # Safe execution for LLM workflows
    def execute_safe(
        self,
        tool_name: str,
        arguments_json: str,
        user_permissions: frozenset[str]
    ) -> str:

        # 1. Retrieve, authorize and validate input
        try:

            tool, arguments = self._prepare(
                tool_name,
                arguments_json,
                user_permissions
            )

        except UnknownToolError:

            return self._error(
                "UNKNOWN_TOOL",
                "Requested tool is not available."
            )

        except ToolAuthorizationError:

            return self._error(
                "ACCESS_DENIED",
                "Tool execution is not permitted."
            )

        except ValidationError:

            return self._error(
                "INVALID_ARGUMENTS",
                "Tool arguments failed validation."
            )

        # 2. Execute actual tool
        try:

            result = tool.handler(
                **arguments.model_dump()
            )

        except Exception as exc:

            logger.warning(
                "Tool execution failed: %s",
                type(exc).__name__
            )

            return self._error(
                "TOOL_EXECUTION_FAILED",
                "Unable to retrieve the requested data."
            )

        # 3. Validate and serialize output
        try:

            validated = tool.output_schema.model_validate(
                result
            )

            return ToolExecutionResult(
                status="SUCCESS",
                data=validated.model_dump(mode="json"),
                error=None
            ).model_dump_json()

        except ValidationError:

            return self._error(
                "INVALID_OUTPUT",
                "Tool returned an invalid result."
            )