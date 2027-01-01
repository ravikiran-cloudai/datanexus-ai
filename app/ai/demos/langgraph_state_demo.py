from operator import add
from typing import Annotated

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START
)

from langgraph.prebuilt import tools_condition


class AnalyticsState(MessagesState):

    llm_calls: Annotated[int, add]

    tool_calls: Annotated[int, add]

    executed_nodes: Annotated[list[str], add]

    status: str


def mock_llm(state: AnalyticsState):

    if isinstance(state["messages"][-1], ToolMessage):

        response = AIMessage(
            content="RJ late delivery rate is 12.11%."
        )

    else:

        response = AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "get_delivery_performance",
                    "args": {"customer_state": "RJ"},
                    "id": "demo_call_1"
                }
            ]
        )

    return {
        "messages": [response],
        "llm_calls": 1,
        "executed_nodes": ["llm"],
        "status": "LLM_COMPLETED"
    }


def mock_tools(state: AnalyticsState):

    return {
        "messages": [
            ToolMessage(
                content='{"late_delivery_pct": 12.11}',
                tool_call_id="demo_call_1"
            )
        ],
        "tool_calls": 1,
        "executed_nodes": ["tools"],
        "status": "TOOLS_COMPLETED"
    }


builder = StateGraph(AnalyticsState)

builder.add_node("llm", mock_llm)
builder.add_node("tools", mock_tools)

builder.add_edge(START, "llm")
builder.add_conditional_edges("llm", tools_condition)
builder.add_edge("tools", "llm")

graph = builder.compile()

result = graph.invoke({
    "messages": [
        HumanMessage(content="What is the late delivery rate in RJ?")
    ],
    "llm_calls": 0,
    "tool_calls": 0,
    "executed_nodes": [],
    "status": "STARTED"
})

print("LLM CALLS:", result["llm_calls"])
print("TOOL CALLS:", result["tool_calls"])
print("EXECUTED NODES:", result["executed_nodes"])
print("STATUS:", result["status"])
print("FINAL ANSWER:", result["messages"][-1].content)