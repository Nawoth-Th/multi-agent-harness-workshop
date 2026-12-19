"""Wire the nodes into graphs, plus small helpers to run and watch them."""

import json

from langchain_core.messages import AIMessage, AnyMessage, ToolMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from support_desk.agents import (
    agent_node,
    bookings_agent,
    bookings_tools,
    human_approval,
    should_continue,
    supervisor,
    timetable_agent,
    timetable_tools,
    tool_node,
)
from support_desk.observability import show_trace, traced
from support_desk.state import AgentState, DeskState


def build_single_agent(checkpointer: BaseCheckpointSaver | None = None) -> CompiledStateGraph:
    """Part 1: one agent, one tool, and the loop between them."""
    builder = StateGraph(AgentState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", should_continue)
    builder.add_edge("tools", "agent")
    return builder.compile(checkpointer=checkpointer, name="kochchi-agent")


def build_support_desk(checkpointer: BaseCheckpointSaver | None = None) -> CompiledStateGraph:
    """Part 2 and 3: a supervisor, two specialists and a human approval gate."""
    builder = StateGraph(DeskState)
    builder.add_node("supervisor", supervisor)
    builder.add_node("bookings_agent", bookings_agent)
    builder.add_node("bookings_tools", bookings_tools)
    builder.add_node("human_approval", human_approval)
    builder.add_node("timetable_agent", timetable_agent)
    builder.add_node("timetable_tools", timetable_tools)
    # Agents choose their next step with Command, so only fixed edges are declared.
    builder.add_edge(START, "supervisor")
    builder.add_edge("bookings_tools", "bookings_agent")
    builder.add_edge("timetable_tools", "timetable_agent")
    return builder.compile(checkpointer=checkpointer, name="kochchi-desk")


def show_graph(graph: CompiledStateGraph) -> None:
    """Draw the graph in the notebook, or print Mermaid text if drawing fails."""
    from IPython.display import Image, display  # only available inside notebooks

    try:
        # The PNG comes from the mermaid.ink web service, so it can fail offline.
        display(Image(graph.get_graph().draw_mermaid_png()))
    except Exception:
        print(graph.get_graph().draw_mermaid())


def summarize(message: AnyMessage, width: int = 80) -> str:
    """One short line for a message in the run log."""
    if isinstance(message, AIMessage) and message.tool_calls:
        calls = [f"{c['name']}({', '.join(f'{k}={v!r}' for k, v in c['args'].items())})"
                 for c in message.tool_calls]
        return "calls " + "; ".join(calls)
    text = " ".join(message.text.split())
    text = text if len(text) <= width else text[:width] + "..."
    return f"{message.name} -> {text}" if isinstance(message, ToolMessage) else f'says "{text}"'


def describe(update: dict | tuple | None) -> str:
    """One readable line for a node's state update."""
    if isinstance(update, tuple):  # an interrupt arrives as a tuple of Interrupt objects
        return "PAUSED, waiting for a human: " + json.dumps(update[0].value)
    if not update:
        return "(no state change)"
    parts = [f"route -> {update['active_agent']}"] if "active_agent" in update else []
    for message in update.get("messages", []):
        # Handoff receipts are bookkeeping for the model, not news for you.
        if not (isinstance(message, ToolMessage) and message.name.startswith("transfer_to")):
            parts.append(summarize(message))
    return " | ".join(parts)


def watch(graph: CompiledStateGraph, inputs: dict, config: dict | None = None) -> dict:
    """Run the graph, print each node as it finishes, and return the final state."""
    # Name the run after what started it, so each trace says what happened.
    started_by = f"human {inputs.resume}" if isinstance(inputs, Command) else "passenger message"
    config = {**(config or {}), "run_name": f"{graph.name}: {started_by}"}
    config, trace_id = traced(config)  # also send it to Langfuse, if keys are set
    final: dict = {}
    for mode, chunk in graph.stream(inputs, config, stream_mode=["updates", "values"]):
        if mode == "values":
            final = chunk
            continue
        for node, update in chunk.items():
            print(f"{node:>16} | {describe(update)}")
    show_trace(trace_id)
    return final


def final_answer(state: dict) -> str:
    """The desk's last reply, or a note if the run is paused for approval."""
    if "__interrupt__" in state:
        return "(paused: waiting for human approval)"
    for message in reversed(state.get("messages", [])):
        if isinstance(message, AIMessage) and message.text:
            return message.text
    return "(no answer)"
