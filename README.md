# SkyRoute

A small flight route finder over a graph of **118 cities and 1,200 flight
connections**, built to demonstrate two classic graph algorithms:

- **BFS** — finds the route with the **fewest flights** (treats every leg
  as equal weight).
- **Dijkstra's algorithm** — finds the route with the **cheapest total
  cost**, using a min-heap over non-negative edge weights.

At this scale the two algorithms usually disagree on which route is
"best" — the fewest-flights path is often more expensive, and the
cheapest path often takes more layovers. The app lets you compare both
side by side for any city pair.

## Running locally

```bash
pip install -r requirements.txt
python data_gen.py
streamlit run app.py
```

## Files

- `app.py` — Streamlit UI.
- `graph.py` — `Graph` class plus the hand-built BFS and Dijkstra implementations.
- `data_gen.py` — generates `flights.csv` (cities, flights, guarantees connectivity via a hub-and-spoke backbone).
- `flights.csv` — the generated dataset, committed so the deployed app never needs write access to disk.

## A note on the "negative duration" bug

Flight durations are generated as a **positive value first**, and arrival
time is derived from `departure_time + duration`, using
`datetime`/`timedelta` so it wraps correctly past midnight. Duration is
never computed by subtracting two independently-random clock times —
that's what causes the classic negative-edge-weight bug, which would
silently break Dijkstra's correctness guarantee. This is validated twice:
once when `flights.csv` is written, and again defensively when the graph
is built from it.
