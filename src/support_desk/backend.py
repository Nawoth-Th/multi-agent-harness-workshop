"""Mock railway backend: the demo data and the logic behind every tool.

Everything here is made up for the workshop. It is not a real timetable,
fare table or booking system. The Kochchi Desk API on Railway (api/app.py)
serves this same code over HTTP, and the tools fall back to it when the API
cannot be reached.
"""

import copy

# Each train lists its stops in travel order with the departure time at each stop.
TRAINS: list[dict] = [
    {
        "train_no": "1005",
        "name": "Podi Menike",
        "stops": {"Colombo Fort": "05:55", "Peradeniya": "08:40", "Kandy": "09:05",
                  "Nanu Oya": "12:35", "Ella": "15:10", "Badulla": "16:20"},
        "fares_lkr": {"observation": 3000, "second": 1500, "third": 800},
    },
    {
        "train_no": "1015",
        "name": "Udarata Menike",
        "stops": {"Colombo Fort": "08:30", "Peradeniya": "11:10", "Nanu Oya": "14:20",
                  "Ella": "16:55", "Badulla": "18:00"},
        "fares_lkr": {"observation": 3000, "second": 1500, "third": 800},
    },
    {
        "train_no": "1009",
        "name": "Intercity Express",
        "stops": {"Colombo Fort": "15:35", "Peradeniya": "17:50", "Kandy": "18:05"},
        "fares_lkr": {"first": 2000, "second": 1000},
    },
    {
        "train_no": "1046",
        "name": "Hill Country Express",
        "stops": {"Kandy": "11:10", "Peradeniya": "11:25", "Nanu Oya": "14:40",
                  "Ella": "17:05", "Badulla": "18:10"},
        "fares_lkr": {"observation": 2500, "second": 1200, "third": 600},
    },
    {
        "train_no": "8050",
        "name": "Galu Kumari",
        "stops": {"Colombo Fort": "16:10", "Mount Lavinia": "16:35", "Aluthgama": "17:45",
                  "Hikkaduwa": "18:40", "Galle": "19:15", "Matara": "20:20"},
        "fares_lkr": {"second": 700, "third": 400},
    },
    {
        "train_no": "4017",
        "name": "Yal Devi",
        "stops": {"Colombo Fort": "05:45", "Polgahawela": "07:05", "Anuradhapura": "09:40",
                  "Vavuniya": "10:45", "Kilinochchi": "12:00", "Jaffna": "12:50"},
        "fares_lkr": {"first": 3200, "second": 1800, "third": 1000},
    },
]

BOOKINGS: dict[str, dict] = {
    "KD1001": {"passenger": "Nimal Perera", "train": "1005 Podi Menike", "from": "Kandy",
               "to": "Ella", "date": "2026-12-20", "class": "observation", "seat": "OBS-14",
               "fare_lkr": 3000, "status": "confirmed"},
    "KD1002": {"passenger": "Ayesha Fernando", "train": "1015 Udarata Menike",
               "from": "Colombo Fort", "to": "Ella", "date": "2026-12-22", "class": "second",
               "seat": "2B-31", "fare_lkr": 1500, "status": "confirmed"},
    "KD1003": {"passenger": "Kasun Silva", "train": "4017 Yal Devi", "from": "Colombo Fort",
               "to": "Jaffna", "date": "2026-12-18", "class": "first", "seat": "1A-07",
               "fare_lkr": 3200, "status": "cancelled"},
    "KD1004": {"passenger": "Tharushi Jayasinghe", "train": "8050 Galu Kumari",
               "from": "Colombo Fort", "to": "Galle", "date": "2026-12-24", "class": "second",
               "seat": "2C-12", "fare_lkr": 700, "status": "confirmed"},
    "KD1005": {"passenger": "Dilan Herath", "train": "1046 Hill Country Express",
               "from": "Kandy", "to": "Badulla", "date": "2026-12-27", "class": "third",
               "seat": None, "fare_lkr": 600, "status": "waitlisted"},
}

# A pristine copy, so tests and notebook re-runs can undo cancellations.
_STARTING_BOOKINGS = copy.deepcopy(BOOKINGS)


def reset_local_bookings() -> None:
    """Put the local booking table back to how it started."""
    BOOKINGS.clear()
    BOOKINGS.update(copy.deepcopy(_STARTING_BOOKINGS))


def find_booking(bookings: dict[str, dict], booking_id: str) -> dict:
    """One booking by ID, or an error."""
    key = booking_id.strip().upper()
    if key not in bookings:
        return {"error": f"No booking found with ID {booking_id}."}
    return {"booking_id": key, **bookings[key]}


def find_trains(origin: str, destination: str, travel_class: str = "") -> dict:
    """Direct trains between two stations, with departure times and fares."""
    stations = {stop.lower(): stop for train in TRAINS for stop in train["stops"]}
    for name in (origin, destination):
        if name.strip().lower() not in stations:
            return {"error": f"Unknown station {name}. Known stations: {sorted(stations.values())}"}
    start, end = stations[origin.strip().lower()], stations[destination.strip().lower()]
    wanted = travel_class.strip().lower()
    matches = []
    for train in TRAINS:
        stops = list(train["stops"])
        # Direct means both stations are on this train, in the right order.
        if start in stops and end in stops and stops.index(start) < stops.index(end):
            fares = {c: p for c, p in train["fares_lkr"].items() if not wanted or c == wanted}
            if fares:
                matches.append({"train": f"{train['train_no']} {train['name']}",
                                "departs": train["stops"][start], "arrives": train["stops"][end],
                                "fares_lkr": fares})
    return {"origin": start, "destination": end, "trains": matches}


def cancel(bookings: dict[str, dict], booking_id: str, reason: str) -> dict:
    """Cancel a booking and report the refund, or an error."""
    key = booking_id.strip().upper()
    if key not in bookings:
        return {"error": f"No booking found with ID {booking_id}."}
    if bookings[key]["status"] == "cancelled":
        return {"error": f"Booking {key} is already cancelled."}
    bookings[key]["status"] = "cancelled"
    return {"booking_id": key, "status": "cancelled",
            "refund_lkr": bookings[key]["fare_lkr"], "reason": reason}
