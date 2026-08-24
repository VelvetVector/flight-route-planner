"""
graph.py — SkyRoute graph model + BFS and Dijkstra

Hand-built, no networkx: the point of this project is implementing the
algorithms, not calling a library that does it for you.
"""

import csv
import heapq
from collections import deque
from dataclasses import dataclass


@dataclass
class Edge:
    destination: str
    cost: int
    duration_minutes: int
    dep_time: str
    arr_time: str
    next_day: bool


class Graph:
    def __init__(self):
        self.adjacency = {}  # dict[str, list[Edge]]

    def add_edge(self, source, destination, cost, duration_minutes,
                 dep_time, arr_time, next_day):
        # Defensive second check, in case flights.csv is ever hand-edited
        # or regenerated differently — Dijkstra assumes non-negative
        # edge weights, so we never let a bad row reach the algorithm.
        if duration_minutes <= 0 or cost <= 0:
            raise ValueError(
                f"Negative or zero flight duration/cost detected for "
                f"{source}->{destination}: cannot build graph"
            )
        self.adjacency.setdefault(source, [])
        self.adjacency.setdefault(destination, [])
        self.adjacency[source].append(
            Edge(destination, cost, duration_minutes, dep_time, arr_time, next_day)
        )

    def cities(self):
        return sorted(self.adjacency.keys())

    def num_cities(self):
        return len(self.adjacency)

    def num_flights(self):
        return sum(len(edges) for edges in self.adjacency.values())


def load_graph(csv_path="flights.csv"):
    graph = Graph()
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            graph.add_edge(
                source=row["source"],
                destination=row["destination"],
                cost=int(row["cost"]),
                duration_minutes=int(row["duration_minutes"]),
                dep_time=row["dep_time"],
                arr_time=row["arr_time"],
                next_day=row["next_day"] == "True",
            )
    return graph


def _summarize_path(graph, path):
    """Given a list of city names, sum the cost/duration of the actual
    edges used along the path (picking the cheapest parallel edge for
    each hop, since duplicate source->destination flights can exist)."""
    total_cost = 0
    total_duration = 0
    legs = []
    for i in range(len(path) - 1):
        src, dst = path[i], path[i + 1]
        candidates = [e for e in graph.adjacency[src] if e.destination == dst]
        best = min(candidates, key=lambda e: e.cost)
        total_cost += best.cost
        total_duration += best.duration_minutes
        legs.append((src, dst, best))
    return legs, total_cost, total_duration


def bfs_min_flights(graph, source, destination):
    """BFS explores level by level, so the first time we reach the
    destination it's guaranteed to be via the minimum number of
    edges (hops) — every edge is treated as weight 1."""
    if source not in graph.adjacency or destination not in graph.adjacency:
        return None

    if source == destination:
        return [source], [], 0, 0

    visited = {source}
    queue = deque([source])
    parent = {}

    found = False
    while queue:
        node = queue.popleft()
        for edge in graph.adjacency[node]:
            if edge.destination not in visited:
                visited.add(edge.destination)
                parent[edge.destination] = node
                if edge.destination == destination:
                    found = True
                    break
                queue.append(edge.destination)
        if found:
            break

    if not found:
        return None  # no route found

    # reconstruct path
    path = [destination]
    while path[-1] != source:
        path.append(parent[path[-1]])
    path.reverse()

    legs, total_cost, total_duration = _summarize_path(graph, path)
    return path, legs, total_cost, total_duration


def dijkstra_min_cost(graph, source, destination):
    """Dijkstra requires non-negative edge weights; validated at graph
    construction time in Graph.add_edge()."""
    if source not in graph.adjacency or destination not in graph.adjacency:
        return None

    if source == destination:
        return [source], [], 0, 0

    best_cost = {source: 0}
    parent = {}
    visited = set()
    heap = [(0, source)]

    while heap:
        cost_so_far, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)

        if node == destination:
            break

        for edge in graph.adjacency[node]:
            new_cost = cost_so_far + edge.cost
            if edge.destination not in best_cost or new_cost < best_cost[edge.destination]:
                best_cost[edge.destination] = new_cost
                parent[edge.destination] = node
                heapq.heappush(heap, (new_cost, edge.destination))

    if destination not in parent:
        return None  # no route found

    # reconstruct path
    path = [destination]
    while path[-1] != source:
        path.append(parent[path[-1]])
    path.reverse()

    legs, total_cost, total_duration = _summarize_path(graph, path)
    return path, legs, total_cost, total_duration
