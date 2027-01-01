from operator import add
from typing import Annotated

from langgraph.graph import MessagesState


class AnalyticsState(MessagesState):

    llm_calls: Annotated[int, add]

    tool_calls: Annotated[int, add]

    executed_nodes: Annotated[list[str], add]

    status: str