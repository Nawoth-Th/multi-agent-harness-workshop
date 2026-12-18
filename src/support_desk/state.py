"""Graph state: the shared memory every node reads from and writes to."""

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """Part 1 state: just the conversation."""

    # add_messages appends each node's new messages instead of replacing the list.
    messages: Annotated[list[AnyMessage], add_messages]


class DeskState(AgentState):
    """Part 2 and 3 state: the conversation plus who is handling it."""

    # Written by the supervisor's handoff, so every node (and you) can see the route.
    active_agent: str
