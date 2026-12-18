"""Langfuse: prompt management and traces. Optional.

With Langfuse keys set, every agent's system prompt is loaded from Langfuse
prompt management, and every watch() run is sent to Langfuse as a trace: each
model call with its prompt version, tokens, cost and latency. Without keys, the
prompts written in the code are used and nothing is sent anywhere.
"""

import os

try:
    from langfuse import Langfuse
    from langfuse.langchain import CallbackHandler
except ImportError:  # langfuse not installed: stay off
    Langfuse = None

_langfuse = None
PROMPTS: dict = {}  # prompts loaded from Langfuse, by name


def langfuse_client():
    """The Langfuse client, or None when Langfuse is off (no keys or no package)."""
    global _langfuse
    keys = os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY")
    if Langfuse is None or not keys:
        return None
    if _langfuse is None:
        _langfuse = Langfuse()  # reads LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL
    return _langfuse


def load_prompt(name: str, fallback: str) -> str:
    """The production version of a prompt from Langfuse, or the fallback text."""
    langfuse = langfuse_client()
    if langfuse is None:
        return fallback
    try:
        # cache_ttl_seconds=0: re-running the cell picks up an edit made in Langfuse.
        prompt = langfuse.get_prompt(name, label="production", fallback=fallback,
                                     cache_ttl_seconds=0, fetch_timeout_seconds=5, max_retries=0)
    except Exception:  # noqa: BLE001  network trouble: never stop the workshop
        return fallback
    if prompt.is_fallback:
        print(f"{name}: Langfuse unreachable, using the text in the code")
        return fallback
    PROMPTS[name] = prompt
    print(f"{name}: Langfuse prompt v{prompt.version}")
    return prompt.compile()


if Langfuse is not None:
    class PromptLinkedHandler(CallbackHandler):
        """Langfuse's LangChain handler, plus: link each model call to its prompt version."""

        def on_chat_model_start(self, serialized, messages, *, run_id, parent_run_id=None, **kwargs):
            system = next((m.content for m in messages[0] if m.type == "system"), "")
            for prompt in PROMPTS.values():  # the agent's prompt opens its system message
                if parent_run_id and isinstance(system, str) and system.startswith(prompt.compile()):
                    self._prompt_to_parent_run_map[parent_run_id] = prompt
                    break
            return super().on_chat_model_start(serialized, messages, run_id=run_id,
                                               parent_run_id=parent_run_id, **kwargs)


def traced(config: dict | None) -> tuple[dict | None, str | None]:
    """Add a Langfuse trace to a run config. Returns the config and the trace ID."""
    langfuse = langfuse_client()
    if langfuse is None:
        return config, None
    trace_id = Langfuse.create_trace_id()
    config = dict(config or {})
    config["callbacks"] = [*config.get("callbacks", []),
                           PromptLinkedHandler(trace_context={"trace_id": trace_id})]
    metadata = {**config.get("metadata", {}), "langfuse_tags": ["kochchi-desk"]}
    thread_id = config.get("configurable", {}).get("thread_id")
    if thread_id:  # one Langfuse session per conversation thread
        metadata["langfuse_session_id"] = thread_id
    config["metadata"] = metadata
    return config, trace_id


def show_trace(trace_id: str | None) -> None:
    """Send the trace now and print its Langfuse link."""
    langfuse = langfuse_client()
    if langfuse is None or trace_id is None:
        return
    langfuse.flush()
    print("Trace:", langfuse.get_trace_url(trace_id=trace_id))
