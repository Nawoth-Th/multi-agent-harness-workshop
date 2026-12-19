"""The model, the prompts and every node in the graph.

Each node is a plain function: it reads the state, makes at most one visible
model call, and returns either a state update (Part 1) or a Command that also
says which node runs next (Part 2 and 3).
"""

import json
from typing import Literal

from langchain_core.runnables import Runnable, RunnableLambda
from langchain_core.messages import AIMessage, SystemMessage, ToolMessage
from langgraph.store.base import BaseStore
from langchain_core.tools import BaseTool, tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END
from langgraph.types import Command, interrupt

from support_desk.observability import load_prompt
from support_desk.state import AgentState, DeskState
from support_desk.tools import cancel_booking, lookup_booking, search_trains

MODEL_NAME = "gemini-3.8-flash"
FALLBACK_MODELS = ["gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]

# The notebook defines `llm` at the top level and these nodes read it the same
# way, so every notebook cell is copied from this file unchanged. Set it with
# `agents.llm = make_llm()` (or a stub in tests) before running a graph.
llm: Runnable | None = None
# Long-term memory (Part 3). None until the notebook opens the SQLite memory file.
store: BaseStore | None = None


def make_llm() -> Runnable:
    """Create the Gemini chat model every agent shares, with fallback models."""
    # Low thinking keeps each call quick. Each model gets 30 seconds and no retries:
    # if it is busy (503), rate limited (429) or unreachable, the next model takes
    # over straight away. bind_tools() and invoke() work the same on the whole chain.
    settings = dict(thinking_level="low", max_retries=0, timeout=30)
    # name= is what traces show for each call: the model, not the class name.
    return ChatGoogleGenerativeAI(model=MODEL_NAME, name=MODEL_NAME, **settings).with_fallbacks(
        [ChatGoogleGenerativeAI(model=name, name=name, **settings) for name in FALLBACK_MODELS]
    )


# ---------------------------------------------------------------- Part 1

AGENT_PROMPT = load_prompt("kochchi-agent", fallback=(
    "You are Kochchi Desk, the helpdesk of a Sri Lankan train booking service. "
    "Use your tools to look up bookings and never invent booking details. "
    "Answer in two short sentences or fewer."
))
AGENT_TOOLS: list[BaseTool] = [lookup_booking]


def agent_node(state: AgentState) -> dict:
    """One model call: the model either answers or asks for a tool."""
    messages = [SystemMessage(AGENT_PROMPT), *state["messages"]]
    response = llm.bind_tools(AGENT_TOOLS).invoke(messages, config={"run_name": "agent: decide"})
    return {"messages": [response]}


def execute_tool_calls(message: AIMessage, tools: list[BaseTool]) -> list[ToolMessage]:
    """Run every tool call in the model's message and wrap each result for the model."""
    tools_by_name = {t.name: t for t in tools}
    results = []
    for call in message.tool_calls:
        chosen = tools_by_name.get(call["name"])
        # An unknown tool goes back to the model as an error so it can recover.
        output = chosen.invoke(call["args"]) if chosen else {"error": f"No tool {call['name']}"}
        results.append(ToolMessage(json.dumps(output), tool_call_id=call["id"], name=call["name"]))
    return results


def tool_node(state: AgentState) -> dict:
    """Run the tools the model asked for."""
    return {"messages": execute_tool_calls(state["messages"][-1], AGENT_TOOLS)}


def should_continue(state: AgentState) -> Literal["tools", "__end__"]:
    """Loop back to the tools while the model keeps asking for them."""
    return "tools" if state["messages"][-1].tool_calls else END


# ---------------------------------------------------------------- Part 2

SUPERVISOR_PROMPT = load_prompt("kochchi-supervisor", fallback=(
    "You are the front desk of Kochchi Desk, a Sri Lankan train booking helpdesk. "
    "Questions about a booking (status, seat, cancellation, refund): call "
    "transfer_to_bookings_agent. Questions about trains (times, routes, classes, fares): "
    "call transfer_to_timetable_agent. Answer other train travel questions yourself in "
    "one or two sentences, using only the desk facts below and any facts from memory; "
    "if they do not cover it, say you do not know and suggest asking at a station. "
    "Politely decline anything that is not about Kochchi Desk or train travel. "
    "Desk facts: luggage limit 30 kg per passenger; the desk is open "
    "6 AM to 10 PM every day; refunds reach the passenger's card in 5 working days."
))
BOOKINGS_PROMPT = load_prompt("kochchi-bookings", fallback=(
    "You are the bookings agent at Kochchi Desk. Use lookup_booking to answer questions "
    "about a booking. When the passenger asks to cancel, call cancel_booking straight "
    "away: a human reviews every cancellation before it runs, so do not ask for "
    "confirmation. Never invent booking details. Answer in two short sentences or fewer."
))
TIMETABLE_PROMPT = load_prompt("kochchi-timetable", fallback=(
    "You are the timetable agent at Kochchi Desk. Use search_trains for questions about "
    "trains, departure times, classes and fares in LKR. Never invent trains. "
    "Answer in three short lines or fewer."
))


@tool
def transfer_to_bookings_agent(reason: str) -> str:
    """Hand the passenger to the bookings agent: booking status, seats, cancellations, refunds."""
    return "Transferred to bookings_agent."


@tool
def transfer_to_timetable_agent(reason: str) -> str:
    """Hand the passenger to the timetable agent: train times, routes, classes, fares."""
    return "Transferred to timetable_agent."


HANDOFF_TOOLS: list[BaseTool] = [transfer_to_bookings_agent, transfer_to_timetable_agent]
HANDOFFS = {
    "transfer_to_bookings_agent": "bookings_agent",
    "transfer_to_timetable_agent": "timetable_agent",
}
# The model can ask for a tool it was never given. Send that request to the specialist
# that owns the tool, which decides again with its own tools (and its own gates).
TOOL_OWNERS = {
    "lookup_booking": "bookings_agent",
    "cancel_booking": "bookings_agent",
    "search_trains": "timetable_agent",
}
BOOKING_TOOLS: list[BaseTool] = [lookup_booking, cancel_booking]
TIMETABLE_TOOLS: list[BaseTool] = [search_trains]


def recall(namespace: str, state: DeskState, limit: int = 2) -> str:
    """Long-term memory: the items in a namespace closest in meaning to the latest question."""
    if store is None:
        return ""
    question = next((m.text for m in reversed(state["messages"]) if m.type == "human"), "")

    def search(query: str) -> list[str]:
        return [item.value["text"] for item in store.search((namespace,), query=query, limit=limit)]

    try:  # RunnableLambda only gives the search its own step in the trace
        texts = RunnableLambda(search).invoke(question, config={"run_name": f"memory: recall {namespace}"})
    except Exception:  # noqa: BLE001  memory is a bonus: never stop the desk for it
        return ""
    return f"\n\nFrom memory ({namespace}):\n" + "\n".join(f"- {text}" for text in texts)


def supervisor(state: DeskState) -> Command[Literal["bookings_agent", "timetable_agent", "__end__"]]:
    """Read the request, then hand off to a specialist or answer directly."""
    messages = [SystemMessage(SUPERVISOR_PROMPT + recall("facts", state)), *state["messages"]]
    response = llm.bind_tools(HANDOFF_TOOLS).invoke(messages, config={"run_name": "supervisor: decide"})
    if not response.tool_calls:
        return Command(goto=END, update={"messages": [response], "active_agent": "supervisor"})
    requested = response.tool_calls[0]["name"]
    destination = HANDOFFS.get(requested) or TOOL_OWNERS.get(requested, "bookings_agent")
    # The model expects a reply to every tool call, handoffs included. A tool the
    # supervisor was never given did NOT run, and the reply must say so, or the
    # specialist reads it as done and tells the passenger something false.
    receipts = [ToolMessage("Transferred." if c["name"] in HANDOFFS else
                            f"NOT RUN: the supervisor cannot use {c['name']}. "
                            f"Handed to {destination}, which must call it itself.",
                            tool_call_id=c["id"], name=c["name"])
                for c in response.tool_calls]
    return Command(goto=destination,
                   update={"messages": [response, *receipts], "active_agent": destination})


def bookings_agent(state: DeskState) -> Command[Literal["bookings_tools", "human_approval", "__end__"]]:
    """Answer booking questions; send any cancellation to a human first."""
    messages = [SystemMessage(BOOKINGS_PROMPT + recall("procedures", state, limit=1)),
                *state["messages"]]
    response = llm.bind_tools(BOOKING_TOOLS).invoke(messages, config={"run_name": "bookings_agent: decide"})
    if any(call["name"] == "cancel_booking" for call in response.tool_calls):
        return Command(goto="human_approval", update={"messages": [response]})
    if not response.tool_calls:
        return Command(goto=END, update={"messages": [response]})
    return Command(goto="bookings_tools", update={"messages": [response]})


def bookings_tools(state: DeskState) -> dict:
    """Run the bookings agent's tool calls."""
    return {"messages": execute_tool_calls(state["messages"][-1], BOOKING_TOOLS)}


def timetable_agent(state: DeskState) -> Command[Literal["timetable_tools", "__end__"]]:
    """Answer timetable and fare questions with search_trains."""
    messages = [SystemMessage(TIMETABLE_PROMPT), *state["messages"]]
    response = llm.bind_tools(TIMETABLE_TOOLS).invoke(messages, config={"run_name": "timetable_agent: decide"})
    goto = "timetable_tools" if response.tool_calls else END
    return Command(goto=goto, update={"messages": [response]})


def timetable_tools(state: DeskState) -> dict:
    """Run the timetable agent's tool calls."""
    return {"messages": execute_tool_calls(state["messages"][-1], TIMETABLE_TOOLS)}


# ---------------------------------------------------------------- Part 3

def human_approval(state: DeskState) -> Command[Literal["bookings_tools", "bookings_agent"]]:
    """Pause the graph and let a human approve or reject a cancellation."""
    request = state["messages"][-1]
    # Everything above interrupt() runs again on resume, so keep it read-only.
    bookings = [lookup_booking.invoke({"booking_id": c["args"].get("booking_id", "")},
                                      config={"run_name": "human_approval: fetch booking for reviewer"})
                for c in request.tool_calls if c["name"] == "cancel_booking"]
    decision = interrupt({"question": "Approve this cancellation and refund?", "bookings": bookings})
    if decision == "approve":
        return Command(goto="bookings_tools")
    # Anything but an explicit "approve" is a no: the safe default for a refund.
    rejected = {"error": "A human reviewer rejected this request. Nothing was changed."}
    replies = [ToolMessage(json.dumps(rejected), tool_call_id=c["id"], name=c["name"])
               for c in request.tool_calls]
    return Command(goto="bookings_agent", update={"messages": replies})
