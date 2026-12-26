"""Works out the route and the price between two stations.

All money in MetroGo is stored in paise (100 paise = 1 rupee), so there are
no rounding surprises.
"""
import json
from pathlib import Path

NETWORK = json.loads((Path(__file__).parent / "data" / "stations.json").read_text("utf-8"))
LINES = NETWORK["lines"]
INTERCHANGE = NETWORK["interchange"]
ALL_STATIONS = {name for line in LINES for name in line["stations"]}

# Number of stations travelled -> fare in rupees. 5 or more costs MAX_FARE.
FARES = {1: 10, 2: 15, 3: 20, 4: 25}
MAX_FARE = 30

# Card type -> discount in percent
DISCOUNTS = {"General": 10, "Student": 25}


def _ride(line, start, end):
    """Stations from start to end on one line, in travel order."""
    names = line["stations"]
    a, b = names.index(start), names.index(end)
    part = names[a : b + 1] if a <= b else names[b : a + 1][::-1]
    return [{"name": name, "line": line["id"]} for name in part]


def find_route(start, end):
    """Every station on the trip, changing lines at the interchange if needed."""
    if start not in ALL_STATIONS or end not in ALL_STATIONS:
        raise ValueError("Choose a station from the list.")
    if start == end:
        raise ValueError("Choose two different stations.")

    for line in LINES:
        if start in line["stations"] and end in line["stations"]:
            return _ride(line, start, end)

    first = next(line for line in LINES if start in line["stations"])
    second = next(line for line in LINES if end in line["stations"])
    # [1:] so that the interchange is not counted twice
    return _ride(first, start, INTERCHANGE) + _ride(second, INTERCHANGE, end)[1:]


def quote(start, end, card_type=None):
    """Route, full fare, discount and final fare for a trip."""
    route = find_route(start, end)
    stops = len(route) - 1
    full = FARES.get(stops, MAX_FARE) * 100
    percent = DISCOUNTS.get(card_type, 0)
    discount = full * percent // 100
    return {
        "from": start,
        "to": end,
        "route": route,
        "stops": stops,
        "full_fare": full,
        "discount_percent": percent,
        "discount": discount,
        "fare": full - discount,
    }
