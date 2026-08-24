"""
data_gen.py — SkyRoute dataset generator

Generates 100+ cities and 1000+ directed flight edges, and writes them to
flights.csv. All the "scale" complexity of this project lives here, not in
graph.py or app.py, which stay short, hand-built DSA implementations.

Run once:
    python data_gen.py

This commits flights.csv to the repo so the deployed Streamlit app never
needs to regenerate data at runtime.
"""

import csv
import random
from datetime import datetime, timedelta

random.seed(42)  # reproducible dataset

# ---------------------------------------------------------------------------
# 1. Cities
# ---------------------------------------------------------------------------

CITIES = [
    "Delhi", "Mumbai", "Bengaluru", "Chennai", "Kolkata", "Hyderabad", "Pune",
    "Ahmedabad", "Jaipur", "Goa", "Dubai", "Abu Dhabi", "Doha", "Riyadh",
    "Kuwait City", "Muscat", "Istanbul", "Cairo", "Tel Aviv", "Amman",
    "London", "Paris", "Berlin", "Madrid", "Rome", "Amsterdam", "Vienna",
    "Zurich", "Geneva", "Brussels", "Dublin", "Lisbon", "Athens", "Prague",
    "Warsaw", "Budapest", "Copenhagen", "Stockholm", "Oslo", "Helsinki",
    "Moscow", "Frankfurt", "Munich", "Milan", "Barcelona", "Manchester",
    "Edinburgh", "New York", "Los Angeles", "Chicago", "San Francisco",
    "Boston", "Miami", "Seattle", "Dallas", "Houston", "Atlanta", "Denver",
    "Toronto", "Vancouver", "Montreal", "Mexico City", "Sao Paulo",
    "Rio de Janeiro", "Buenos Aires", "Santiago", "Bogota", "Lima",
    "Tokyo", "Osaka", "Seoul", "Beijing", "Shanghai", "Hong Kong",
    "Singapore", "Bangkok", "Kuala Lumpur", "Jakarta", "Manila",
    "Ho Chi Minh City", "Hanoi", "Taipei", "Sydney", "Melbourne", "Brisbane",
    "Perth", "Auckland", "Wellington", "Nairobi", "Lagos", "Cairo2",
    "Johannesburg", "Cape Town", "Casablanca", "Addis Ababa", "Accra",
    "Dakar", "Tunis", "Algiers", "Karachi", "Lahore", "Islamabad", "Dhaka",
    "Colombo", "Kathmandu", "Tashkent", "Baku", "Tbilisi", "Yerevan",
    "Reykjavik", "Porto", "Krakow", "Bucharest", "Sofia", "Belgrade",
    "Zagreb", "Ljubljana", "Kyiv",
]
CITIES[CITIES.index("Cairo2")] = "Alexandria"  # fix accidental duplicate-ish name

assert len(set(CITIES)) == len(CITIES), "duplicate city names!"
assert 100 <= len(CITIES) <= 150, f"expected 100-150 cities, got {len(CITIES)}"

# ---------------------------------------------------------------------------
# 2. Flight generation — two passes, guarantees connectivity
# ---------------------------------------------------------------------------

TARGET_MIN_EDGES = 1000
TARGET_MAX_EDGES = 1200
NUM_HUBS = 9

HUBS = random.sample(CITIES, NUM_HUBS)


def random_duration_minutes():
    """Generate a positive duration directly. Never derive this by
    subtracting two independently-random clock times."""
    return random.randint(30, 900)


def random_cost(is_hub_route):
    base = random.randint(50, 900)
    if is_hub_route:
        base += random.randint(0, 300)
    return min(base, 1200)


def random_dep_time():
    hour = random.randint(0, 23)
    minute = random.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
    return f"{hour:02d}:{minute:02d}"


def compute_arrival(dep_time_str, duration_minutes):
    """Compute arr_time from dep_time + duration using datetime/timedelta,
    so it wraps correctly across midnight and can never underflow."""
    dep = datetime.strptime(dep_time_str, "%H:%M")
    arr = dep + timedelta(minutes=duration_minutes)
    next_day = arr.date() != dep.date()
    return arr.strftime("%H:%M"), next_day


def make_edge(source, destination, is_hub_route=False):
    duration = random_duration_minutes()
    cost = random_cost(is_hub_route)
    dep_time = random_dep_time()
    arr_time, next_day = compute_arrival(dep_time, duration)
    return {
        "source": source,
        "destination": destination,
        "cost": cost,
        "duration_minutes": duration,
        "dep_time": dep_time,
        "arr_time": arr_time,
        "next_day": next_day,
    }


def generate_flights():
    edges = []
    seen_pairs = set()

    def add_edge(src, dst, is_hub_route=False):
        if src == dst:
            return
        pair = (src, dst)
        if pair in seen_pairs:
            return
        seen_pairs.add(pair)
        edges.append(make_edge(src, dst, is_hub_route))

    # --- PASS 1: connectivity backbone ---
    shuffled = CITIES[:]
    random.shuffle(shuffled)
    for i in range(len(shuffled) - 1):
        add_edge(shuffled[i], shuffled[i + 1])
        add_edge(shuffled[i + 1], shuffled[i])  # both directions

    # hub-and-spoke: each hub connects to a large fraction of other cities
    for hub in HUBS:
        others = [c for c in CITIES if c != hub]
        spokes = random.sample(others, k=int(len(others) * 0.6))
        for city in spokes:
            add_edge(hub, city, is_hub_route=True)
            add_edge(city, hub, is_hub_route=True)

    # --- PASS 2: density — add random edges until target reached ---
    attempts = 0
    while len(edges) < TARGET_MIN_EDGES and attempts < TARGET_MIN_EDGES * 20:
        src, dst = random.sample(CITIES, 2)
        is_hub_route = src in HUBS or dst in HUBS
        add_edge(src, dst, is_hub_route=is_hub_route)
        attempts += 1

    # trim / cap at TARGET_MAX_EDGES if pass 1 alone overshot
    if len(edges) > TARGET_MAX_EDGES:
        # keep all backbone edges (first N from pass 1 are safest to keep),
        # so only trim from the tail (pass 2 additions)
        edges = edges[:TARGET_MAX_EDGES]

    return edges


# ---------------------------------------------------------------------------
# 3. Validation
# ---------------------------------------------------------------------------

def validate_edges(edges):
    for e in edges:
        assert e["duration_minutes"] > 0, f"non-positive duration: {e}"
        assert e["cost"] > 0, f"non-positive cost: {e}"


# ---------------------------------------------------------------------------
# 4. Connectivity sanity check (BFS reachability on a handful of pairs)
# ---------------------------------------------------------------------------

def build_adjacency(edges):
    adj = {}
    for e in edges:
        adj.setdefault(e["source"], []).append(e["destination"])
        adj.setdefault(e["destination"], [])  # ensure node exists even if only a sink
    return adj


def bfs_reachable(adj, source, destination):
    if source == destination:
        return True
    visited = {source}
    queue = [source]
    while queue:
        node = queue.pop(0)
        for neighbor in adj.get(node, []):
            if neighbor == destination:
                return True
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return False


def connectivity_sample_check(edges, sample_size=20):
    adj = build_adjacency(edges)
    successes = 0
    for _ in range(sample_size):
        src, dst = random.sample(CITIES, 2)
        if bfs_reachable(adj, src, dst):
            successes += 1
    return successes, sample_size


# ---------------------------------------------------------------------------
# 5. Write CSV
# ---------------------------------------------------------------------------

FIELDNAMES = [
    "source", "destination", "cost", "duration_minutes",
    "dep_time", "arr_time", "next_day",
]


def write_csv(edges, path="flights.csv"):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for e in edges:
            writer.writerow(e)


def main():
    edges = generate_flights()
    validate_edges(edges)
    successes, sample_size = connectivity_sample_check(edges)
    write_csv(edges)

    print(f"Generated {len(CITIES)} cities, {len(edges)} flights.")
    print("Validated: no negative or zero durations/costs.")
    print(f"Connectivity check: {successes}/{sample_size} sample pairs reachable.")
    print(f"Hub cities used: {', '.join(HUBS)}")


if __name__ == "__main__":
    main()
