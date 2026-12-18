"""The tools the agents can call. Each one is a call to the Kochchi Desk API.

The API runs on Railway and serves the mock railway backend (backend.py) over
HTTP. If it cannot be reached, each tool answers from the same backend locally,
so the workshop keeps working offline.
"""

import os
import uuid
from urllib.parse import quote

import httpx
from langchain_core.tools import tool

from support_desk.backend import BOOKINGS, TRAINS, cancel, find_booking, find_trains, reset_local_bookings  # noqa: F401

# Set KOCHCHI_API to an empty string to stay offline and use the local copy only.
KOCHCHI_API = os.environ.get("KOCHCHI_API", "https://kochchi-api-production.up.railway.app")
# Each notebook gets its own copy of the bookings on the server, so one person's
# cancellation never changes anyone else's data.
SESSION = {"X-Session-Id": uuid.uuid4().hex}


def call_api(method: str, path: str, fallback, **request) -> dict:
    """Call the Kochchi Desk API; if it is unreachable, answer from the local backend."""
    if KOCHCHI_API:
        try:
            response = httpx.request(method, KOCHCHI_API + path, headers=SESSION, timeout=5, **request)
            if response.status_code < 500:  # 4xx replies carry an {"error": ...} the model can read
                return response.json()
        except (httpx.HTTPError, ValueError):
            pass  # network trouble or a reply that is not JSON: use the local copy
    return fallback()


def reset_bookings() -> None:
    """Put this notebook's bookings back to how they started, on the API and locally."""
    reset_local_bookings()
    call_api("POST", "/reset", lambda: {"status": "reset"})


@tool
def lookup_booking(booking_id: str) -> dict:
    """Look up a train booking by its ID, for example KD1001.

    Returns the passenger, train, route, date, class, seat, fare and status.
    """
    return call_api("GET", f"/bookings/{quote(booking_id.strip(), safe='')}",
                    lambda: find_booking(BOOKINGS, booking_id))


@tool
def search_trains(origin: str, destination: str, travel_class: str = "") -> dict:
    """Find direct trains between two stations, with departure times and fares in LKR.

    travel_class is optional: one of observation, first, second or third.
    """
    return call_api("GET", "/trains",
                    lambda: find_trains(origin, destination, travel_class),
                    params={"origin": origin, "destination": destination, "travel_class": travel_class})


@tool
def cancel_booking(booking_id: str, reason: str) -> dict:
    """Cancel a booking and refund the full fare to the passenger.

    This changes data, so the desk pauses for human approval before it runs.
    """
    return call_api("POST", f"/bookings/{quote(booking_id.strip(), safe='')}/cancel",
                    lambda: cancel(BOOKINGS, booking_id, reason), json={"reason": reason})
