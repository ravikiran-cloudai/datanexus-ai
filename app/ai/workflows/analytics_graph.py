from langchain_core.messages import AIMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode

from app.ai.workflows.schemas import AnalyticsState


def build_analytics_graph(
    model,
    tools,
    max_llm_calls=5,
    max_tool_calls=10
):

    if max_llm_calls < 1 or max_tool_calls < 0:
        raise ValueError("Invalid execution limits")

    model_with_tools = model.bind_tools(tools)

    # Node 1: Execute LLM
    def call_model(state: AnalyticsState):

        response = model_with_tools.invoke(
            state["messages"]
        )

        if response.invalid_tool_calls:
            raise RuntimeError("Invalid model tool request")

        if not response.tool_calls and not response.text.strip():
            raise RuntimeError("Empty model response")

        return {
            "messages": [response],
            "llm_calls": 1,
            "executed_nodes": ["llm"],
            "status": (
                "TOOL_REQUESTED"
                if response.tool_calls
                else "COMPLETED"
            )
        }

    # Conditional routing
    def route_after_model(state: AnalyticsState):

        last_message = state["messages"][-1]

        pending_calls = len(last_message.tool_calls)

        if pending_calls == 0:
            return END

        if state["llm_calls"] >= max_llm_calls:
            return "limit"

        if state["tool_calls"] + pending_calls > max_tool_calls:
            return "limit"

        return "tools"

    # Node 3: Record tool executions
    def record_tools(state: AnalyticsState):

        for message in reversed(state["messages"]):

            if isinstance(message, AIMessage):

                return {
                    "tool_calls": len(message.tool_calls),
                    "executed_nodes": [
                        "tools",
                        "record_tools"
                    ],
                    "status": "TOOLS_COMPLETED"
                }

        raise RuntimeError("Missing tool request")

    # Node 4: Handle execution limit
    def limit_reached(state: AnalyticsState):

        pending = state["messages"][-1].tool_calls

        messages = [
            ToolMessage(
                content="Tool not executed: execution limit reached.",
                tool_call_id=call["id"],
                name=call["name"]
            )
            for call in pending
        ]

        messages.append(
            AIMessage(
                content=(
                    "I could not complete your request within "
                    "the execution limits. Please narrow your question."
                )
            )
        )

        return {
            "messages": messages,
            "status": "LIMIT_REACHED",
            "executed_nodes": ["limit"]
        }

    builder = StateGraph(AnalyticsState)

    builder.add_node("llm", call_model)

    builder.add_node(
        "tools",
        ToolNode(
            tools,
            handle_tool_errors="Tool execution failed."
        )
    )

    builder.add_node("record_tools", record_tools)
    builder.add_node("limit", limit_reached)

    builder.add_edge(START, "llm")

    builder.add_conditional_edges(
        "llm",
        route_after_model,
        {
            "tools": "tools",
            "limit": "limit",
            END: END
        }
    )

    builder.add_edge("tools", "record_tools")
    builder.add_edge("record_tools", "llm")
    builder.add_edge("limit", END)

    return builder.compile()