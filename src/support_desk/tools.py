"""The tools the agents can call. Each one is a call to the Kochchi Desk API.

The API runs on Railway and serves the mock railway backend (backend.py) over
HTTP. If it is down, overloaded (429, 5xx) or too slow, the tools switch to the
same backend locally and stay there, so the workshop keeps working.
"""

import os
import uuid

import httpx
from langchain_core.tools import tool

from support_desk.backend import BOOKINGS, TRAINS, cancel, find_booking, find_trains, reset_local_bookings  # noqa: F401

# Set KOCHCHI_API to an empty string to stay offline and use the local copy only.
KOCHCHI_API = os.environ.get("KOCHCHI_API", "https://kochchi-api-production.up.railway.app")
# Each notebook gets its own copy of the bookings on the server, so one person's
# cancellation never changes anyone else's data.
SESSION = {"X-Session-Id": uuid.uuid4().hex}


# True until the API fails once. Then every tool uses the local copy, so a busy API
# costs one slow call, not one per tool, and the bookings never mix the two sources.
api_online = True


def call_api(method: str, path: str, offline, **request) -> dict:
    """Call the Kochchi Desk API. If it is down, busy or slow, return offline() instead."""
    global api_online
    if KOCHCHI_API and api_online:
        try:
            response = httpx.request(method, KOCHCHI_API + path, headers=SESSION, timeout=5, **request)
            body = response.json()
            # A success, or the API's own answer about the request ("No booking found",
            # "already cancelled"), which the model should read. Anything else, such as
            # 429 Too Many Requests or 503, means the API is not serving us right now.
            if response.status_code < 300 or (response.status_code < 500 and "error" in body):
                return body
            problem = f"HTTP {response.status_code}"
        except (httpx.HTTPError, ValueError) as error:  # unreachable, too slow, or not JSON
            problem = type(error).__name__
        api_online = False
        print(f"Kochchi API unavailable ({problem}), so the tools use the local copy from now on.")
    return offline()


def reset_bookings() -> None:
    """Put this notebook's bookings back to how they started, on the API and locally."""
    global api_online
    api_online = True  # give the API another chance
    reset_local_bookings()
    call_api("POST", "/reset", offline=lambda: {"status": "reset"})


@tool
def lookup_booking(booking_id: str) -> dict:
    """Look up a train booking by its ID, for example KD1001.

    Returns the passenger, train, route, date, class, seat, fare and status.
    """
    return call_api("GET", f"/bookings/{booking_id.strip()}",
                    offline=lambda: find_booking(BOOKINGS, booking_id))


@tool
def search_trains(origin: str, destination: str, travel_class: str = "") -> dict:
    """Find direct trains between two stations, with departure times and fares in LKR.

    travel_class is optional: one of observation, first, second or third.
    """
    return call_api("GET", "/trains",
                    offline=lambda: find_trains(origin, destination, travel_class),
                    params={"origin": origin, "destination": destination, "travel_class": travel_class})


@tool
def cancel_booking(booking_id: str, reason: str) -> dict:
    """Cancel a booking and refund the full fare to the passenger.

    This changes data, so the desk pauses for human approval before it runs.
    """
    return call_api("POST", f"/bookings/{booking_id.strip()}/cancel",
                    offline=lambda: cancel(BOOKINGS, booking_id, reason), json={"reason": reason})
