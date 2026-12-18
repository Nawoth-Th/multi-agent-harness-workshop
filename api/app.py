"""Kochchi Desk API: the workshop's mock railway backend, served over HTTP.

Runs on Railway. Every notebook sends its own X-Session-Id header and gets its
own copy of the bookings, so a room full of people can cancel KD1002 without
changing each other's data. Nothing here is real: no real trains, fares or
passengers.
"""

import copy
from collections import OrderedDict

from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel

try:
    from support_desk import backend
except ImportError:  # in the Docker image, backend.py sits next to this file
    import backend

app = FastAPI(
    title="Kochchi Desk API",
    version="1.0.0",
    description="Mock train bookings and timetable for the DevFest Sri Lanka harness workshop. "
                "All data is made up.",
)

MAX_SESSIONS = 5000  # oldest sessions are dropped first, so memory stays small
_sessions: "OrderedDict[str, dict[str, dict]]" = OrderedDict()


def bookings_for(session_id: str) -> dict[str, dict]:
    """This session's own copy of the bookings, created on first use."""
    if session_id not in _sessions:
        _sessions[session_id] = copy.deepcopy(backend._STARTING_BOOKINGS)
        while len(_sessions) > MAX_SESSIONS:
            _sessions.popitem(last=False)
    _sessions.move_to_end(session_id)
    return _sessions[session_id]


def reply(result: dict) -> JSONResponse:
    """The backend's answer, with an HTTP status that matches it."""
    error = result.get("error", "")
    status = 404 if error.startswith("No booking") else 409 if "already" in error else 400 if error else 200
    return JSONResponse(result, status_code=status)


class CancelRequest(BaseModel):
    reason: str


@app.get("/")
def index() -> dict:
    return {"service": "Kochchi Desk API", "docs": "/docs", "note": "All data is made up."}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/trains")
def search_trains(origin: str, destination: str, travel_class: str = "") -> JSONResponse:
    return reply(backend.find_trains(origin, destination, travel_class))


@app.get("/bookings/{booking_id}")
def lookup_booking(booking_id: str, x_session_id: str = Header("public")) -> JSONResponse:
    return reply(backend.find_booking(bookings_for(x_session_id), booking_id))


@app.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: str, body: CancelRequest,
                   x_session_id: str = Header("public")) -> JSONResponse:
    return reply(backend.cancel(bookings_for(x_session_id), booking_id, body.reason))


@app.post("/reset")
def reset(x_session_id: str = Header("public")) -> dict:
    _sessions[x_session_id] = copy.deepcopy(backend._STARTING_BOOKINGS)
    return {"status": "reset"}
