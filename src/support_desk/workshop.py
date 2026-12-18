"""Workshop scaffolding: friendly error messages.

None of this is agent code. The notebooks paste this file into one collapsed
cell, so a rate limit, a busy model or a cell run out of order prints one clear line instead
of a long traceback.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from langchain_core.exceptions import ModelRateLimitError

RATE_LIMIT_MESSAGE = (
    "Gemini rate limit reached (HTTP 429). Wait about 30 seconds, then re-run this cell."
)
BUSY_MESSAGE = (
    "Every Gemini model in the fallback list is busy (HTTP 503). Wait a minute, then re-run this cell."
)


def is_rate_limit(error: BaseException) -> bool:
    """True when Gemini refused the call because of a rate or quota limit."""
    return (
        isinstance(error, ModelRateLimitError)
        or getattr(error, "code", None) == 429
        or "RESOURCE_EXHAUSTED" in str(error)
    )


def is_busy(error: BaseException) -> bool:
    """True when Gemini is overloaded: the model is up but has no capacity right now."""
    return getattr(error, "code", None) == 503 or "UNAVAILABLE" in str(error)


def explain(error: BaseException) -> str | None:
    """One clear line for the errors people hit most, or None for a real bug."""
    if is_rate_limit(error):
        return RATE_LIMIT_MESSAGE
    if is_busy(error):
        return BUSY_MESSAGE
    if isinstance(error, NameError):
        return (f"'{error.name}' is not defined. Run every cell above in order "
                "(Runtime > Run before), then re-run this one.")
    return None


@contextmanager
def friendly_errors() -> Iterator[None]:
    """Print one clear line for a rate limit or a skipped cell; let real bugs through."""
    try:
        yield
    except Exception as error:
        message = explain(error)
        if message is None:
            raise
        print(message)
