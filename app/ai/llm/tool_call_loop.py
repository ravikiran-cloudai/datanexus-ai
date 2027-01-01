from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor
import logging

logger = logging.getLogger(__name__)


class ToolLoopError(Exception):
    pass


def run_tool_loop(
    client,
    model: str,
    registry: ToolRegistry,
    executor: ToolExecutor,
    question: str,
    instructions: str,
    user_permissions: frozenset[str],
    max_llm_calls: int = 5,
    max_tool_calls: int = 10,
    max_output_tokens: int = 2000
) -> str:

    if max_llm_calls < 1 or max_tool_calls < 0:
        raise ValueError("Invalid execution limits")

    # Obtain only authorized tools
    tools = registry.get_authorized_definitions(
        user_permissions
    )

    messages = [
        {
            "role": "user",
            "content": question
        }
    ]

    tool_call_count = 0

    # Bounded LLM execution loop
    for round_number in range(max_llm_calls):

        # 1. Call LLM
        response = client.responses.create(
            model=model,
            instructions=instructions,
            input=list(messages),
            tools=tools,
            tool_choice="auto",
            parallel_tool_calls=True,
            max_output_tokens=max_output_tokens,
            store=False
        )

        if response.status != "completed":
            raise ToolLoopError(
                "LLM response did not complete"
            )

        # 2. Extract requested function calls
        function_calls = [
            item
            for item in response.output
            if item.type == "function_call"
        ]

        # 3. No more tools: return final answer
        if not function_calls:

            if not response.output_text:
                raise ToolLoopError("No final answer")

            return response.output_text

        # 4. Check remaining execution budget
        if (
            tool_call_count + len(function_calls)
            > max_tool_calls
        ):
            raise ToolLoopError(
                "Maximum tool calls exceeded"
            )

        if round_number == max_llm_calls - 1:
            raise ToolLoopError(
                "Maximum LLM calls exceeded"
            )

        # 5. Preserve response items
        messages.extend(response.output)

        # 6. Execute requested tools
        for item in function_calls:

            tool_call_count += 1

            logger.info(
                "Round=%s Tool=%r",
                round_number + 1,
                item.name
            )

            result = executor.execute_safe(
                tool_name=item.name,
                arguments_json=item.arguments,
                user_permissions=user_permissions
            )

            # 7. Append tool result
            messages.append({
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": result
            })

    raise ToolLoopError(
        "Tool execution loop exhausted"
    )