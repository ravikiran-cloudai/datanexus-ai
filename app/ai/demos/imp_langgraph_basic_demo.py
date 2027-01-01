from typing import TypedDict

from langgraph.graph import StateGraph, START, END


# Shared state
class AgentState(TypedDict):

    number: int


# Node 1
def add_ten(state: AgentState):

    return {
        "number": state["number"] + 10
    }


# Node 2
def multiply_two(state: AgentState):

    return {
        "number": state["number"] * 2
    }


# Create graph
builder = StateGraph(AgentState)

# Register nodes
builder.add_node("add", add_ten)
builder.add_node("multiply", multiply_two)

# Connect edges
builder.add_edge(START, "add")
builder.add_edge("add", "multiply")
builder.add_edge("multiply", END)

# Compile
graph = builder.compile()

# Execute
result = graph.invoke({
    "number": 5
})

print("FINAL RESULT:", result)