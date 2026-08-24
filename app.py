"""
app.py — SkyRoute Streamlit UI

A small DSA coursework demo: pick a source/destination and see the route
found by BFS (fewest flights) or Dijkstra (cheapest cost), or compare both
side by side.
"""

import streamlit as st
import pandas as pd

from graph import load_graph, bfs_min_flights, dijkstra_min_cost

st.set_page_config(page_title="SkyRoute", page_icon="✈️")


@st.cache_resource
def get_graph():
    return load_graph("flights.csv")


graph = get_graph()
cities = graph.cities()

st.title("✈️ SkyRoute — Flight Route Finder")
st.write(
    "Find a route between two cities using BFS (fewest flights) or "
    "Dijkstra's algorithm (cheapest total cost)."
)

# --- Sidebar ---
with st.sidebar:
    st.markdown(f"**Graph stats:** {graph.num_cities()} cities · {graph.num_flights()} flights")

    with st.expander("How BFS works here"):
        st.write(
            "BFS explores the graph level by level, one hop at a time. "
            "Because it visits all cities reachable in 1 hop before any "
            "city reachable in 2 hops, the first time it reaches the "
            "destination is guaranteed to be via the fewest possible "
            "number of flights. It ignores cost and duration while "
            "searching — those are only added up afterwards for display."
        )

    with st.expander("How Dijkstra works here"):
        st.write(
            "Dijkstra's algorithm repeatedly expands the cheapest "
            "not-yet-visited city using a min-heap, so it always finds "
            "the lowest-cost path first. It relies on every edge weight "
            "(cost) being non-negative, which is validated both when "
            "flights.csv is generated and again when the graph is built. "
            "The path it finds may use more flights than BFS's path, but "
            "it will always cost the same or less."
        )

# --- Route finder ---
col1, col2 = st.columns(2)
with col1:
    source = st.selectbox("From", cities, index=cities.index("Delhi") if "Delhi" in cities else 0)
with col2:
    destination = st.selectbox(
        "To", cities, index=cities.index("London") if "London" in cities else 1
    )

algorithm = st.radio(
    "Algorithm",
    ["BFS (fewest flights)", "Dijkstra (cheapest cost)"],
    horizontal=True,
)


def legs_to_dataframe(legs):
    rows = []
    for src, dst, edge in legs:
        arr_display = edge.arr_time + (" (+1 day)" if edge.next_day else "")
        rows.append(
            {
                "From": src,
                "To": dst,
                "Cost": edge.cost,
                "Duration (min)": edge.duration_minutes,
                "Departs": edge.dep_time,
                "Arrives": arr_display,
            }
        )
    return pd.DataFrame(rows)


def show_result(result, label):
    if result is None:
        st.warning(f"No route found from {source} to {destination}.")
        return
    path, legs, total_cost, total_duration = result
    st.markdown(f"**{label}:** " + " → ".join(path))
    if legs:
        st.dataframe(legs_to_dataframe(legs), use_container_width=True, hide_index=True)
    m1, m2, m3 = st.columns(3)
    m1.metric("Flights", len(path) - 1)
    m2.metric("Total cost", total_cost)
    m3.metric("Total duration (min)", total_duration)


if st.button("Find Route", type="primary"):
    if source == destination:
        st.info("Source and destination are the same city.")
    else:
        if algorithm.startswith("BFS"):
            result = bfs_min_flights(graph, source, destination)
            show_result(result, "BFS route (fewest flights)")
        else:
            result = dijkstra_min_cost(graph, source, destination)
            show_result(result, "Dijkstra route (cheapest cost)")

st.divider()

if st.button("Compare BFS vs Dijkstra"):
    if source == destination:
        st.info("Source and destination are the same city.")
    else:
        bfs_result = bfs_min_flights(graph, source, destination)
        dij_result = dijkstra_min_cost(graph, source, destination)

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("BFS (fewest flights)")
            show_result(bfs_result, "Path")
        with c2:
            st.subheader("Dijkstra (cheapest cost)")
            show_result(dij_result, "Path")
