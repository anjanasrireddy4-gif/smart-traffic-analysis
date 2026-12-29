"""Interactive, mathematics-first Streamlit application for traffic flow."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from traffic_math import (
    INTERSECTIONS,
    ROUTES,
    SCENARIO_NAMES,
    SAMPLE_ARRIVALS,
    build_system,
    classify_system,
    congestion_level,
    gaussian_elimination,
    road_results,
    scenario_flow_matrix,
    scenario_inputs,
)
from ui_styles import apply_styles


NAV_ITEMS = {
    "🏙️  Start here": "Home",
    "🚦  Part 1 · Data & vectors": "Member 1",
    "▦  Part 2 · Matrices": "Member 2",
    "＝  Part 3 · Equations": "Member 3",
    "⇌  Part 4 · Gaussian & results": "Member 4",
}
LEGACY_NAVIGATION = {
    "🏙️  Home": "🏙️  Start here",
    "🚦  Traffic Simulator": "🚦  Part 1 · Data & vectors",
    "↗️  Vector Explorer": "🚦  Part 1 · Data & vectors",
    "▦  Matrix Explorer": "▦  Part 2 · Matrices",
    "＝  Linear Equation Solver": "＝  Part 3 · Equations",
    "⇌  Gaussian Elimination": "⇌  Part 4 · Gaussian & results",
}
STATUS_COLORS = {
    "Low": "#35C895",
    "Moderate": "#F2C14E",
    "High": "#F08A4B",
    "Severe": "#F06473",
}
COLORS = {
    "navy": "#071522",
    "card": "#0D2031",
    "teal": "#43D6CA",
    "cyan": "#48C8F0",
    "text": "#E8F0F7",
    "muted": "#A9BBCB",
    "grid": "#1D3A4E",
}
TOLERANCE = 1e-8


def _initialise_state() -> None:
    st.session_state.setdefault("traffic_scenario", "Normal")
    st.session_state.setdefault("navigation", "🏙️  Start here")
    navigation = st.session_state["navigation"]
    if navigation not in NAV_ITEMS:
        st.session_state["navigation"] = LEGACY_NAVIGATION.get(
            navigation, "🏙️  Start here"
        )
    arrivals, _ = scenario_inputs(st.session_state["traffic_scenario"])
    for index, name in enumerate(INTERSECTIONS):
        st.session_state.setdefault(f"arrival_{name}", float(arrivals[index]))
    st.session_state.setdefault("gaussian_step_index", 0)


def _default_route_table(scenario: str) -> pd.DataFrame:
    _, routes = scenario_inputs(scenario)
    return pd.DataFrame(
        [
            {
                "From": origin,
                "To": destination,
                "Route share (%)": share * 100,
                "Capacity (vehicles/hour)": capacity,
            }
            for origin, destination, share, capacity in routes
        ]
    )


def _load_selected_scenario() -> None:
    arrivals, _ = scenario_inputs(st.session_state["traffic_scenario"])
    for index, name in enumerate(INTERSECTIONS):
        st.session_state[f"arrival_{name}"] = float(arrivals[index])
    st.session_state.pop("route_table", None)
    st.session_state["gaussian_step_index"] = 0


def _go_to(page: str) -> None:
    for label, page_name in NAV_ITEMS.items():
        if page_name == page:
            st.session_state["navigation"] = label
            return


def _read_scenario() -> tuple[list[float], list[tuple[str, str, float, float]]]:
    scenario = st.session_state["traffic_scenario"]
    baseline_arrivals, _ = scenario_inputs(scenario)
    arrivals = [
        float(st.session_state.get(f"arrival_{name}", baseline_arrivals[index]))
        for index, name in enumerate(INTERSECTIONS)
    ]
    table = _default_route_table(scenario)
    editor_state = st.session_state.get("route_table")
    if isinstance(editor_state, pd.DataFrame):
        table = editor_state.copy()
    elif isinstance(editor_state, dict):
        records = table.to_dict("records")
        for row_index, updates in editor_state.get("edited_rows", {}).items():
            index = int(row_index)
            if 0 <= index < len(records):
                records[index].update(updates)
        deleted = set(editor_state.get("deleted_rows", []))
        table = pd.DataFrame(
            [row for index, row in enumerate(records) if index not in deleted],
            columns=table.columns,
        )
    routes = [
        (
            str(row["From"]),
            str(row["To"]),
            float(row["Route share (%)"]) / 100,
            float(row["Capacity (vehicles/hour)"]),
        )
        for _, row in table.iterrows()
    ]
    return arrivals, routes


def _matrix_frame(
    values: np.ndarray,
    rows: tuple[str, ...] | list[str],
    columns: tuple[str, ...] | list[str],
    decimals: int = 2,
) -> pd.DataFrame:
    return pd.DataFrame(values, index=rows, columns=columns).round(decimals)


def _base_figure(height: int) -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        template="plotly_dark",
        height=height,
        margin={"l": 22, "r": 22, "t": 62, "b": 35},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8,24,37,0.65)",
        font={"family": "Inter, Segoe UI, sans-serif", "color": COLORS["text"], "size": 12},
        title={"font": {"size": 17, "color": "#F3F8FC"}, "x": 0.02, "xanchor": "left"},
        hoverlabel={"bgcolor": "#10283B", "font_color": "#FFFFFF"},
        legend={"orientation": "h", "y": 1.13, "x": 0},
    )
    return figure


def _show_plot(figure: go.Figure, key: str) -> None:
    st.plotly_chart(
        figure,
        width="stretch",
        key=key,
        config={"displayModeBar": False, "responsive": True},
    )


def _plot_network(
    results: pd.DataFrame,
    volumes: np.ndarray,
    key: str,
    height: int = 430,
) -> None:
    coordinates = {"A": (-1.0, 1.0), "B": (1.0, 1.0), "C": (1.0, -1.0), "D": (-1.0, -1.0)}
    directed = set(zip(results["Origin"], results["Destination"]))
    figure = _base_figure(height)
    roads: list[tuple[float, float, float, float, int, str]] = []
    largest_flow = max(float(results["Flow (vehicles/hour)"].max()), 1.0)

    for _, road in results.iterrows():
        origin, destination = str(road["Origin"]), str(road["Destination"])
        x0, y0 = coordinates[origin]
        x1, y1 = coordinates[destination]
        dx, dy = x1 - x0, y1 - y0
        length = max(float(np.hypot(dx, dy)), 0.01)
        normal_x, normal_y = -dy / length, dx / length
        has_reverse = (destination, origin) in directed
        lane = (0.075 if origin < destination else -0.075) if has_reverse else 0
        start_x, start_y = x0 + normal_x * lane, y0 + normal_y * lane
        end_x, end_y = x1 + normal_x * lane, y1 + normal_y * lane
        flow = float(road["Flow (vehicles/hour)"])
        level = str(road["Congestion"])
        color = STATUS_COLORS[level]
        marker_count = max(1, round(1 + 2 * flow / largest_flow))
        roads.append((start_x, start_y, end_x, end_y, marker_count, color))

        figure.add_trace(
            go.Scatter(
                x=[start_x, end_x],
                y=[start_y, end_y],
                mode="lines",
                line={"color": color, "width": 4},
                hoverinfo="skip",
                showlegend=False,
            )
        )
        figure.add_annotation(
            x=end_x - dx * 0.09,
            y=end_y - dy * 0.09,
            ax=start_x + dx * 0.08,
            ay=start_y + dy * 0.08,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1,
            arrowwidth=2,
            arrowcolor=color,
        )
        figure.add_annotation(
            x=(start_x + end_x) / 2 + normal_x * 0.12,
            y=(start_y + end_y) / 2 + normal_y * 0.12,
            text=f"<b>{origin} → {destination}</b><br>{flow:.0f} veh/h",
            showarrow=False,
            align="center",
            bgcolor="#0D2031",
            bordercolor="#25445A",
            borderwidth=1,
            borderpad=4,
            font={"size": 10, "color": "#EAF3F8"},
        )

    figure.add_trace(
        go.Scatter(
            x=[coordinates[name][0] for name in INTERSECTIONS],
            y=[coordinates[name][1] for name in INTERSECTIONS],
            mode="markers+text",
            text=[f"<b>{name}</b><br>{volumes[i]:.0f} veh/h" for i, name in enumerate(INTERSECTIONS)],
            textposition="middle center",
            textfont={"size": 11, "color": "#EAF3F8"},
            marker={
                "size": 62,
                "color": "#123A4B",
                "line": {"color": COLORS["teal"], "width": 2.5},
            },
            hovertemplate="%{text}<extra>Intersection</extra>",
            showlegend=False,
        )
    )
    marker_x: list[float] = []
    marker_y: list[float] = []
    marker_color: list[str] = []
    marker_road: list[str] = []
    for road_index, (_, road) in enumerate(results.iterrows()):
        x0, y0, x1, y1, count, color = roads[road_index]
        for index in range(count):
            position = 0.18 + 0.64 * (index + 0.5) / count
            marker_x.append(x0 + (x1 - x0) * position)
            marker_y.append(y0 + (y1 - y0) * position)
            marker_color.append(color)
            marker_road.append(str(road["Road"]))
    marker_trace = len(figure.data)
    figure.add_trace(
        go.Scatter(
            x=marker_x,
            y=marker_y,
            mode="markers",
            marker={"size": 8, "color": marker_color, "line": {"color": "#FFFFFF", "width": 1}},
            customdata=marker_road,
            hovertemplate="Flow marker · %{customdata}<extra></extra>",
            showlegend=False,
        )
    )
    frames = []
    for frame_index in range(18):
        progress = 0.12 + 0.72 * frame_index / 17
        frame_x: list[float] = []
        frame_y: list[float] = []
        for x0, y0, x1, y1, count, _ in roads:
            for marker_index in range(count):
                position = 0.12 + (progress + marker_index / count * 0.72) % 0.76
                frame_x.append(x0 + (x1 - x0) * position)
                frame_y.append(y0 + (y1 - y0) * position)
        frames.append(
            go.Frame(
                name=f"traffic-{frame_index}",
                data=[go.Scatter(x=frame_x, y=frame_y)],
                traces=[marker_trace],
            )
        )
    figure.frames = frames
    figure.update_layout(
        title="Connected intersections · color shows capacity use",
        xaxis={"visible": False, "range": [-1.72, 1.72], "fixedrange": True},
        yaxis={"visible": False, "range": [-1.52, 1.52], "fixedrange": True, "scaleanchor": "x"},
        showlegend=False,
        updatemenus=[
            {
                "type": "buttons",
                "direction": "left",
                "x": 0.02,
                "y": 1.12,
                "showactive": False,
                "buttons": [
                    {
                        "label": "▶ Flow",
                        "method": "animate",
                        "args": [
                            None,
                            {
                                "frame": {"duration": 120, "redraw": True},
                                "transition": {"duration": 0},
                                "fromcurrent": True,
                            },
                        ],
                    },
                    {
                        "label": "Ⅱ Pause",
                        "method": "animate",
                        "args": [
                            [None],
                            {"frame": {"duration": 0}, "mode": "immediate"},
                        ],
                    },
                ],
            }
        ],
    )
    _show_plot(figure, key)


def _plot_flow_and_capacity(results: pd.DataFrame, key: str, height: int = 430) -> None:
    figure = _base_figure(height)
    figure.add_trace(
        go.Bar(
            x=results["Road"],
            y=results["Flow (vehicles/hour)"],
            name="Calculated flow",
            marker_color=[STATUS_COLORS[level] for level in results["Congestion"]],
            customdata=results[["Capacity (vehicles/hour)", "Utilization (%)", "Congestion"]],
            hovertemplate=(
                "<b>%{x}</b><br>Flow %{y:.1f} veh/h"
                "<br>Capacity %{customdata[0]:.1f} veh/h"
                "<br>Utilization %{customdata[1]:.1f}% · %{customdata[2]}<extra></extra>"
            ),
        )
    )
    figure.add_trace(
        go.Bar(
            x=results["Road"],
            y=results["Capacity (vehicles/hour)"],
            name="Road capacity",
            marker_color="#365166",
            hovertemplate="%{x}<br>Capacity %{y:.1f} veh/h<extra></extra>",
        )
    )
    figure.update_layout(
        title="Calculated road flow vs capacity",
        barmode="group",
        xaxis_title="Directed road",
        yaxis_title="Vehicles / hour",
        xaxis={"tickangle": -25},
        yaxis={"gridcolor": COLORS["grid"], "rangemode": "tozero"},
    )
    _show_plot(figure, key)


def _plot_vector(results: pd.DataFrame, key: str, height: int = 380) -> None:
    figure = _base_figure(height)
    figure.add_trace(
        go.Bar(
            x=results["Road"],
            y=results["Flow (vehicles/hour)"],
            marker_color=[STATUS_COLORS[level] for level in results["Congestion"]],
            hovertemplate="%{x}<br>%{y:.2f} vehicles/hour<extra></extra>",
            name="Road-flow vector",
        )
    )
    figure.update_layout(
        title="Road-flow vector components",
        xaxis_title="Road",
        yaxis_title="Vehicles / hour",
        xaxis={"tickangle": -25},
        yaxis={"gridcolor": COLORS["grid"]},
    )
    _show_plot(figure, key)


def _plot_heatmap(
    values: np.ndarray,
    row_labels: list[str] | tuple[str, ...],
    column_labels: list[str] | tuple[str, ...],
    title: str,
    key: str,
    colorbar_title: str,
    height: int = 420,
    text_suffix: str = "",
) -> None:
    labels = np.empty(values.shape, dtype=object)
    for row in range(values.shape[0]):
        for column in range(values.shape[1]):
            labels[row, column] = f"{values[row, column]:.0f}{text_suffix}"
    figure = _base_figure(height)
    figure.add_trace(
        go.Heatmap(
            z=values,
            x=column_labels,
            y=row_labels,
            text=labels,
            texttemplate="%{text}",
            colorscale=[
                [0, "#10283B"],
                [0.35, "#12606D"],
                [0.7, "#1BB4AE"],
                [1, "#76E3CF"],
            ],
            colorbar={"title": colorbar_title},
            xgap=4,
            ygap=4,
            hovertemplate="%{y} / %{x}: %{z:.2f}<extra></extra>",
        )
    )
    figure.update_layout(title=title, xaxis_title="Column", yaxis_title="Row")
    _show_plot(figure, key)


def _page_header(eyebrow: str, title: str, description: str) -> None:
    st.markdown(f'<div class="page-kicker">{eyebrow}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<p class="page-description">{description}</p>', unsafe_allow_html=True)


def _section_header(kicker: str, title: str) -> None:
    st.markdown(
        f'<div class="section-row"><div><div class="section-kicker">{kicker}</div>'
        f"<h3>{title}</h3></div></div>",
        unsafe_allow_html=True,
    )


def _scenario_description(scenario: str) -> str:
    descriptions = {
        "Normal": "Illustrative baseline demand and road capacities.",
        "Peak Hour": "External arrivals increase by 35%; road capacities stay at baseline.",
        "Heavy Traffic": "External arrivals increase by 80%; road capacities reduce by 15%.",
    }
    return descriptions[scenario]


def _concept_card(icon: str, title: str, body: str) -> None:
    st.markdown(
        f'<div class="concept-card"><div class="concept-icon">{icon}</div>'
        f"<h3>{title}</h3><p>{body}</p></div>",
        unsafe_allow_html=True,
    )


def _render_home(
    arrivals: list[float],
    routing: np.ndarray,
    solution: np.ndarray | None,
    results: pd.DataFrame | None,
) -> None:
    total_external = sum(arrivals)
    total_flow = float(solution.sum()) if solution is not None else None
    average_utilization = (
        float(results["Utilization (%)"].mean()) if results is not None else None
    )
    congested = (
        int(results["Congestion"].isin(["High", "Severe"]).sum())
        if results is not None
        else None
    )
    st.markdown(
        f"""
        <section class="hero">
          <div class="hero-label">SMART CITY · LINEAR ALGEBRA · ILLUSTRATIVE NETWORK</div>
          <div class="hero-grid">
            <div>
              <h1>Smart Traffic Analysis System</h1>
              <p>Follow traffic conservation from road counts to a solved intersection flow.
              Explore each vector, matrix and row operation using the same editable network.</p>
            </div>
            <div class="hero-stat">
              <small>CONNECTED MODEL</small>
              <strong>04</strong><span>intersections · 08 directed roads</span>
              <span class="hero-equation">A x = b</span>
            </div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="hero-note">Teaching example only · not live sensor traffic</p>',
        unsafe_allow_html=True,
    )
    metric_columns = st.columns(4)
    metric_columns[0].metric("External arrivals", f"{total_external:,.0f}", "vehicles/hour")
    metric_columns[1].metric(
        "Solved intersection flow",
        f"{total_flow:,.1f}" if total_flow is not None else "No unique solution",
        "vehicles/hour" if total_flow is not None else None,
    )
    metric_columns[2].metric(
        "Average road capacity used",
        f"{average_utilization:.1f}%" if average_utilization is not None else "—",
    )
    metric_columns[3].metric(
        "High / severe roads",
        f"{congested} / 8" if congested is not None else "—",
        "calculated status" if congested is not None else None,
    )

    _section_header("PROJECT WORKFLOW", "Four member sections · follow in order")
    concept_columns = st.columns(4)
    concepts = (
        ("↗", "Member 1 · Data & vectors", "Enter arrivals and see the traffic values as ordered vectors."),
        ("▦", "Member 2 · Matrices", "Organize traffic by road and period in matrices and heatmaps."),
        ("＝", "Member 3 · Equations", "Build conservation equations and their coefficient matrices."),
        ("⇌", "Member 4 · Gaussian", "Follow row operations, solve flows, and inspect capacity use."),
    )
    for column, concept in zip(concept_columns, concepts):
        with column:
            _concept_card(*concept)

    _section_header("NETWORK OVERVIEW", "Calculated traffic at a glance")
    if results is None or solution is None:
        st.warning(
            "This scenario does not have one unique traffic solution. Review the equations "
            "in Part 3 · Member 3 before interpreting road-flow charts."
        )
    else:
        network_column, chart_column = st.columns([1.05, 0.95], gap="large")
        with network_column:
            with st.container(border=True):
                _plot_network(results, solution, "home_network", height=430)
        with chart_column:
            with st.container(border=True):
                _plot_flow_and_capacity(results, "home_flow_capacity", height=430)

        status_columns = st.columns(4)
        counts = results["Congestion"].value_counts()
        for column, level in zip(status_columns, ("Low", "Moderate", "High", "Severe")):
            with column:
                st.markdown(
                    f'<span class="status-chip" style="--status-color:{STATUS_COLORS[level]}">'
                    f'<span class="status-dot"></span>{level}</span>',
                    unsafe_allow_html=True,
                )
                st.metric("Roads", int(counts.get(level, 0)))

    _section_header("WHY THE MATH MATTERS", "One intersection, one conservation equation")
    example_column, action_column = st.columns([1.35, 0.65], gap="large")
    with example_column:
        with st.container(border=True):
            st.markdown("#### Intersection B · actual values from this scenario")
            st.write(
                "Traffic at B is the outside arrival plus traffic routed into B from A and C."
            )
            st.latex(r"x_B=b_B+p_{B,A}x_A+p_{B,C}x_C")
            if solution is not None:
                incoming = routing @ solution
                a_index, b_index, c_index = 0, 1, 2
                st.latex(
                    rf"x_B={arrivals[b_index]:.0f}"
                    rf"+{routing[b_index,a_index]:.2f}({solution[a_index]:.2f})"
                    rf"+{routing[b_index,c_index]:.2f}({solution[c_index]:.2f})"
                    rf"={solution[b_index]:.2f}\ \mathrm{{vehicles/hour}}"
                )
                st.caption(
                    f"Known outside arrivals: {arrivals[b_index]:.0f}; routed arrivals: "
                    f"{incoming[b_index]:.2f}; calculated total at B: {solution[b_index]:.2f}."
                )
            else:
                st.caption("Use the solver page to inspect the current system's rank and consistency.")
    with action_column:
        with st.container(border=True):
            st.markdown("#### Start the project walkthrough")
            st.write("Begin with Member 1, then follow the four sections in order.")
            st.button(
                "Start Part 1 · Member 1  →",
                type="primary",
                width="stretch",
                on_click=_go_to,
                args=("Member 1",),
            )


def _render_simulator(
    arrivals: list[float],
    routes: list[tuple[str, str, float, float]],
    solution: np.ndarray | None,
    results: pd.DataFrame | None,
    input_error: str | None = None,
    include_header: bool = True,
) -> None:
    if include_header:
        _page_header(
            "LIVE MODEL · ILLUSTRATIVE INPUTS",
            "Traffic Simulator",
            "Choose a teaching scenario, edit the external arrivals and road capacities, "
            "then inspect the recalculated network.",
        )
    scenario = st.selectbox(
        "Traffic scenario",
        SCENARIO_NAMES,
        key="traffic_scenario",
        on_change=_load_selected_scenario,
        help="Each named scenario is a transparent illustrative demand/capacity preset.",
    )
    st.caption(_scenario_description(scenario))
    if input_error:
        st.error(input_error)
        st.info("Edit the routing shares below or reload the selected scenario.")

    input_column, network_column = st.columns([1, 1], gap="large")
    with input_column:
        with st.container(border=True):
            st.markdown("#### 01 · Known arrivals at each intersection")
            st.caption("External traffic entering the modeled network, in vehicles/hour.")
            arrival_columns = st.columns(2)
            for index, name in enumerate(INTERSECTIONS):
                with arrival_columns[index % 2]:
                    st.number_input(
                        f"Intersection {name}",
                        min_value=0.0,
                        max_value=10000.0,
                        step=10.0,
                        format="%.0f",
                        key=f"arrival_{name}",
                    )
            values = np.asarray(arrivals, dtype=float)
            vector_table = pd.DataFrame(
                {
                    "Intersection": INTERSECTIONS,
                    "Known arrival b (veh/h)": values,
                    "Calculated total x (veh/h)": (
                        solution if solution is not None else [np.nan] * len(INTERSECTIONS)
                    ),
                }
            )
            st.dataframe(
                vector_table.fillna("No unique solution").round(2),
                hide_index=True,
                height=212,
                width="stretch",
            )
    with network_column:
        with st.container(border=True):
            st.markdown("#### Connected-road map")
            if solution is not None and results is not None:
                _plot_network(results, solution, "simulator_network", height=420)
            else:
                st.info("A unique flow is not available, so road arrows are not assigned invented values.")

    road_input_column, road_result_column = st.columns([1, 1], gap="large")
    with road_input_column:
        with st.container(border=True):
            st.markdown("#### 02 · Routing shares and road capacity")
            st.caption(
                "Each outgoing share is a percent of its origin intersection's solved flow. "
                "Shares from one origin must total at most 100%."
            )
            st.data_editor(
                _default_route_table(scenario),
                key="route_table",
                hide_index=True,
                num_rows="fixed",
                disabled=["From", "To"],
                column_config={
                    "Route share (%)": st.column_config.NumberColumn(
                        min_value=0, max_value=100, step=5, format="%.0f%%"
                    ),
                    "Capacity (vehicles/hour)": st.column_config.NumberColumn(
                        min_value=1, max_value=10000, step=5, format="%.0f"
                    ),
                },
                height=350,
                width="stretch",
            )
    with road_result_column:
        with st.container(border=True):
            st.markdown("#### 03 · Calculated road performance")
            st.caption("Flow = origin volume × route share; utilization = flow ÷ capacity.")
            if results is not None:
                table = results[
                    ["Road", "Flow (vehicles/hour)", "Capacity (vehicles/hour)", "Utilization (%)", "Congestion"]
                ].round(1)
                st.dataframe(table, hide_index=True, height=373, width="stretch")
            else:
                st.warning("Road flows are unavailable until the system has one unique solution.")

    if results is not None:
        most_congested = results.loc[results["Utilization (%)"].idxmax()]
        st.info(
            f"Most congested: **{most_congested['Road']}** · "
            f"{most_congested['Utilization (%)']:.1f}% capacity used."
        )


def _render_vector_explorer(
    arrivals: np.ndarray,
    solution: np.ndarray | None,
    results: pd.DataFrame | None,
    include_header: bool = True,
) -> None:
    if include_header:
        _page_header(
            "CONCEPT 01 · ORDERED VALUES",
            "Vector Explorer",
            "A vector is an ordered list. Here, each position belongs to one named intersection or directed road.",
        )
    st.markdown(
        '<div class="math-callout"><strong>Why vectors?</strong> '
        "They keep related vehicle rates in a fixed order so matrix equations can operate on them.</div>",
        unsafe_allow_html=True,
    )
    left, right = st.columns([1, 1], gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Known arrival vector · b")
            st.latex(r"\mathbf{b}=[b_A,b_B,b_C,b_D]^T")
            st.latex(
                rf"\mathbf{{b}}=[{', '.join(f'{value:.0f}' for value in arrivals)}]^T"
            )
            st.write("Actual entered arrivals, in the same A–D order used by the equation system.")
            st.dataframe(
                pd.DataFrame(
                    {"Position": [1, 2, 3, 4], "Intersection": INTERSECTIONS, "b (vehicles/hour)": arrivals}
                ).round(2),
                hide_index=True,
                height=250,
                width="stretch",
            )
    with right:
        with st.container(border=True):
            st.markdown("#### Solved intersection vector · x")
            st.latex(r"\mathbf{x}=[x_A,x_B,x_C,x_D]^T")
            if solution is None:
                st.warning("No unique vector exists for the current system.")
            else:
                st.write("Each x value includes outside arrivals and traffic routed in from other intersections.")
                st.latex(
                    rf"\mathbf{{x}}=[{', '.join(f'{value:.2f}' for value in solution)}]^T"
                )
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Position": [1, 2, 3, 4],
                            "Intersection": INTERSECTIONS,
                            "x (vehicles/hour)": solution,
                        }
                    ).round(2),
                    hide_index=True,
                    height=250,
                    width="stretch",
                )
    if results is None:
        return
    _section_header("ROAD VECTOR", "One component per directed road")
    road_labels = results["Road"].tolist()
    road_flows = results["Flow (vehicles/hour)"].to_numpy(dtype=float)
    chart_column, table_column = st.columns([1.05, 0.95], gap="large")
    with chart_column:
        with st.container(border=True):
            _plot_vector(results, "road_vector_chart", height=402)
    with table_column:
        with st.container(border=True):
            st.markdown("#### Road-flow vector · q")
            st.latex(r"\mathbf{q}=[q_{A\to B},q_{A\to C},\ldots,q_{D\to C}]^T")
            st.dataframe(
                pd.DataFrame(
                    {
                        "Component": [f"q{i + 1}" for i in range(len(road_labels))],
                        "Road": road_labels,
                        "Flow (vehicles/hour)": road_flows,
                    }
                ).round(2),
                hide_index=True,
                height=300,
                width="stretch",
            )
    st.caption(
        "These values are flow rates (vehicles/hour), not a count of every vehicle physically on a road."
    )


def _render_member1(
    arrivals: list[float],
    routes: list[tuple[str, str, float, float]],
    solution: np.ndarray | None,
    results: pd.DataFrame | None,
    input_error: str | None = None,
) -> None:
    _page_header(
        "PART 1 · MEMBER 1",
        "Traffic Data & Vector Representation",
        "Enter illustrative traffic counts, then inspect the same inputs and calculated flows as vectors.",
    )
    input_tab, vector_tab = st.tabs(["Traffic input", "Vector representation"])
    with input_tab:
        _section_header("TRAFFIC INPUT", "Edit arrivals, routes and road capacities")
        _render_simulator(
            arrivals,
            routes,
            solution,
            results,
            input_error=input_error,
            include_header=False,
        )
    with vector_tab:
        _section_header("VECTOR REPRESENTATION", "One ordered value for each intersection or road")
        _render_vector_explorer(
            np.asarray(arrivals, dtype=float),
            solution,
            results,
            include_header=False,
        )


def _render_matrix_explorer(
    routing: np.ndarray,
    coefficients: np.ndarray,
    solution: np.ndarray | None,
    routes: list[tuple[str, str, float, float]],
) -> None:
    _page_header(
        "PART 2 · MEMBER 2",
        "Matrix Representation",
        "Organize traffic by road and time period, then read the values as matrices and heatmaps.",
    )
    st.markdown(
        '<div class="math-callout"><strong>Dimensions matter.</strong> '
        "P is 4 × 4: destination intersections are rows; origin intersections are columns. "
        "A zero means no direct road in that direction.</div>",
        unsafe_allow_html=True,
    )
    matrix_column, heatmap_column = st.columns([0.9, 1.1], gap="large")
    with matrix_column:
        with st.container(border=True):
            st.markdown("#### Routing-share matrix · P")
            st.caption("Rows: where traffic arrives. Columns: where traffic starts.")
            st.latex(r"\mathbf{x}=\mathbf{P}\mathbf{x}+\mathbf{b}")
            st.dataframe(
                _matrix_frame(routing, INTERSECTIONS, INTERSECTIONS),
                height=250,
                width="stretch",
            )
    with heatmap_column:
        with st.container(border=True):
            _plot_heatmap(
                routing * 100,
                list(INTERSECTIONS),
                list(INTERSECTIONS),
                "Routing shares · percent",
                "routing_share_heatmap",
                "Routed (%)",
                height=390,
                text_suffix="%",
            )

    _section_header("MATRIX OPERATIONS", "Use the same matrices in the traffic equation")
    operation_column, result_column = st.columns([1, 1], gap="large")
    with operation_column:
        with st.container(border=True):
            st.markdown("#### Addition · A + P")
            st.latex(r"\mathbf{A}=\mathbf{I}-\mathbf{P}\quad\Longrightarrow\quad\mathbf{A}+\mathbf{P}=\mathbf{I}")
            st.write("Adding the balance and routing matrices returns the identity matrix.")
            st.dataframe(
                _matrix_frame(coefficients + routing, INTERSECTIONS, INTERSECTIONS),
                height=225,
                width="stretch",
            )
    with result_column:
        with st.container(border=True):
            st.markdown("#### Multiplication · P × x")
            st.latex(r"\mathbf{P}\mathbf{x}=\text{traffic routed into each intersection}")
            if solution is None:
                st.warning("A routed-in traffic vector requires a unique solution.")
            else:
                routed_in = routing @ solution
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Destination": INTERSECTIONS,
                            "Routed-in flow (vehicles/hour)": routed_in,
                        }
                    ).round(2),
                    hide_index=True,
                    height=255,
                    width="stretch",
                )
                st.caption("Then add b: P x + b = x, which checks conservation.")

    try:
        road_names, periods, measurement_matrix = scenario_flow_matrix(routes)
    except ValueError as error:
        st.warning(
            "The road-by-period matrix cannot be calculated until the routing system has a unique solution: "
            f"{error}"
        )
        return
    _section_header("ROADS × SCENARIOS", "A traffic measurement matrix")
    st.write(
        "Rows are directed roads; columns are the three named illustrative traffic periods. "
        "Every cell is calculated by solving that period's conservation equations. "
        f"Dimensions: {measurement_matrix.shape[0]} roads × {measurement_matrix.shape[1]} periods."
    )
    matrix, heatmap = st.columns([1, 1], gap="large")
    with matrix:
        with st.container(border=True):
            st.markdown("#### Flow matrix · vehicles/hour")
            st.dataframe(
                _matrix_frame(measurement_matrix, road_names, periods),
                height=345,
                width="stretch",
            )
    with heatmap:
        with st.container(border=True):
            _plot_heatmap(
                measurement_matrix,
                road_names,
                periods,
                "Road flow across scenarios",
                "scenario_flow_matrix",
                "Vehicles/hour",
                height=390,
                text_suffix="",
            )


def _equation_text(
    row_index: int,
    routing: np.ndarray,
    arrivals: np.ndarray,
) -> str:
    terms = [f"{arrivals[row_index]:.0f}"]
    terms.extend(
        f"{routing[row_index, column]:.2f}x_{{{INTERSECTIONS[column]}}}"
        for column in range(len(INTERSECTIONS))
        if not np.isclose(routing[row_index, column], 0)
    )
    return rf"x_{{{INTERSECTIONS[row_index]}}} = " + " + ".join(terms)


def _render_linear_solver(
    routing: np.ndarray,
    coefficients: np.ndarray,
    arrivals: np.ndarray,
    solution: np.ndarray | None,
) -> None:
    _page_header(
        "PART 3 · MEMBER 3",
        "System of Linear Equations",
        "Every intersection balances outside arrivals with traffic routed in from connected roads.",
    )
    st.markdown(
        '<div class="math-callout"><strong>Why equations?</strong> '
        "A road count alone does not reveal the total traffic at an intersection. "
        "Conservation gives one equation for each unknown intersection flow.</div>",
        unsafe_allow_html=True,
    )
    st.markdown("#### Real-world intersection example · B")
    example_column, formula_column = st.columns([0.8, 1.2], gap="large")
    with example_column:
        with st.container(border=True):
            st.markdown("**Connected traffic paths into B**")
            st.markdown(
                f"- Outside arrival: **{arrivals[1]:.0f} vehicles/hour**\n"
                f"- From A: **{routing[1, 0] * 100:.0f}%** of A's total flow\n"
                f"- From C: **{routing[1, 2] * 100:.0f}%** of C's total flow"
            )
            st.caption("The routing shares shown here come from the editable simulator inputs.")
    with formula_column:
        with st.container(border=True):
            st.markdown("**Traffic conservation at B**")
            st.latex(r"x_B=b_B+p_{B,A}x_A+p_{B,C}x_C")
            if solution is not None:
                st.latex(_equation_text(1, routing, arrivals))
                st.caption(
                    f"Using the solved A and C flows gives x_B = {solution[1]:.2f} vehicles/hour."
                )

    _section_header("FORM THE SYSTEM", "From four balance equations to A x = b")
    st.latex(r"\mathbf{x}=\mathbf{P}\mathbf{x}+\mathbf{b}")
    st.latex(r"(\mathbf{I}-\mathbf{P})\mathbf{x}=\mathbf{b}\quad\text{where}\quad\mathbf{A}=\mathbf{I}-\mathbf{P}")
    equation_column, matrix_column, augmented_column = st.columns([1.05, 0.95, 1.15], gap="medium")
    with equation_column:
        with st.container(border=True):
            st.markdown("#### Four conservation equations")
            for index in range(len(INTERSECTIONS)):
                st.latex(_equation_text(index, routing, arrivals))
    with matrix_column:
        with st.container(border=True):
            st.markdown("#### Coefficient matrix · A")
            st.dataframe(
                _matrix_frame(coefficients, INTERSECTIONS, INTERSECTIONS),
                height=235,
                width="stretch",
            )
    with augmented_column:
        with st.container(border=True):
            st.markdown("#### Augmented matrix · [A | b]")
            augmented = np.column_stack((coefficients, arrivals))
            st.dataframe(
                _matrix_frame(
                    augmented,
                    INTERSECTIONS,
                    [*INTERSECTIONS, "b"],
                ),
                height=235,
                width="stretch",
            )
    st.caption(
        f"Known vector b = [{', '.join(f'{value:.0f}' for value in arrivals)}] vehicles/hour. "
        "Set those known arrivals in the Member 1 traffic input."
    )

    kind = classify_system(coefficients, arrivals)
    if kind == "inconsistent":
        st.error(
            "This system is inconsistent: the augmented matrix has a higher rank than A, "
            "so no traffic-flow vector satisfies all equations."
        )
    elif kind == "underdetermined":
        st.warning(
            "This system is underdetermined: the equations are consistent but do not "
            "contain enough independent information for one unique traffic-flow vector."
        )
    elif solution is not None:
        st.success(
            "Unique solution · "
            + " · ".join(
                f"x_{name} = {value:.2f}" for name, value in zip(INTERSECTIONS, solution)
            )
            + " vehicles/hour."
        )


def _move_gaussian_step(delta: int, maximum: int) -> None:
    current = int(st.session_state.get("gaussian_step_index", 0))
    st.session_state["gaussian_step_index"] = min(max(current + delta, 0), maximum)


def _reset_gaussian_step() -> None:
    st.session_state["gaussian_step_index"] = 0


def _render_gaussian_elimination(
    coefficients: np.ndarray,
    arrivals: np.ndarray,
    solution: np.ndarray | None,
    history: list[dict[str, object]],
    back_substitution: list[str],
    results: pd.DataFrame | None,
) -> None:
    _page_header(
        "PART 4 · MEMBER 4",
        "Gaussian Elimination & Results",
        "Reduce the augmented traffic matrix one row operation at a time, then compare solved flows with road capacity.",
    )
    st.markdown(
        '<div class="math-callout"><strong>In simple terms.</strong> '
        "Use row swaps when needed, then subtract a multiple of each pivot row to make "
        "zeros below the diagonal. These operations preserve the equation's solution.</div>",
        unsafe_allow_html=True,
    )
    if solution is None or not history:
        kind = classify_system(coefficients, arrivals)
        st.error(
            "Gaussian Elimination cannot produce one unique traffic-flow vector: "
            + (
                "the system is inconsistent."
                if kind == "inconsistent"
                else "the system is underdetermined."
            )
        )
        st.info("Adjust the arrival values or road routing shares in the Member 1 traffic input.")
        return

    st.markdown("#### Starting augmented matrix · [A | b]")
    st.latex(r"\left[\mathbf{A}\mid\mathbf{b}\right]\quad\longrightarrow\quad\mathbf{x}")
    maximum = len(history) - 1
    step_key = "gaussian_step_index"
    st.session_state[step_key] = min(max(int(st.session_state.get(step_key, 0)), 0), maximum)
    previous, slider_column, next_column, reset = st.columns([1.2, 5, 1, 1.1])
    previous.button(
        "← Previous",
        key="gaussian_previous",
        disabled=st.session_state[step_key] == 0,
        on_click=_move_gaussian_step,
        args=(-1, maximum),
        width="stretch",
    )
    next_column.button(
        "Next →",
        key="gaussian_next",
        disabled=st.session_state[step_key] == maximum,
        on_click=_move_gaussian_step,
        args=(1, maximum),
        width="stretch",
    )
    reset.button(
        "↺ Reset",
        key="gaussian_reset",
        on_click=_reset_gaussian_step,
        width="stretch",
    )
    with slider_column:
        index = st.slider(
            "Row-operation step",
            min_value=0,
            max_value=maximum,
            key=step_key,
            format="Step %d",
        )
    active = history[index]
    matrix = np.asarray(active["matrix"], dtype=float)
    affected = set(active["highlight_rows"])
    display = pd.DataFrame(
        matrix,
        index=[f"R{row + 1}" for row in range(matrix.shape[0])],
        columns=[*INTERSECTIONS, "b"],
    ).round(4)

    def highlight_rows(row: pd.Series) -> list[str]:
        style = "background-color: #14515C; color: #F3FCFF; font-weight: 700"
        return [style if row.name in {f"R{item + 1}" for item in affected} else ""] * len(row)

    st.info(f"Step {index + 1} of {len(history)} · {active['operation']}")
    st.dataframe(
        display.style.apply(highlight_rows, axis=1),
        hide_index=False,
        width="stretch",
    )
    if affected:
        st.caption(
            "Highlighted rows are the pivot and/or target rows used by this operation."
        )

    if index == maximum:
        st.markdown("#### Back-substitution")
        for step in back_substitution:
            st.code(step, language="text")
        st.success(
            "Calculated intersection flows · "
            + " · ".join(
                f"x_{name} = {value:.2f}" for name, value in zip(INTERSECTIONS, solution)
            )
            + " vehicles/hour."
        )
        if results is not None:
            st.markdown("#### Road flow compared with capacity")
            road_results_table = results[
                [
                    "Road",
                    "Flow (vehicles/hour)",
                    "Capacity (vehicles/hour)",
                    "Utilization (%)",
                    "Congestion",
                ]
            ].round(1)
            st.dataframe(
                road_results_table,
                hide_index=True,
                height=350,
                width="stretch",
            )
            st.caption(
                "Capacity use = flow ÷ capacity. It is a capacity ratio, not physical density in vehicles/km."
            )
            most_congested = results.loc[results["Utilization (%)"].idxmax()]
            st.info(
                f"Most congested road: **{most_congested['Road']}** · "
                f"{most_congested['Utilization (%)']:.1f}% of capacity used."
            )
            st.markdown("#### Put the solution back on the road network")
            _plot_network(results, solution, "gaussian_solution_network", height=410)


def _render_sidebar() -> str:
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
              <div class="sidebar-mark">∑</div>
              <div><strong>SMART TRAFFIC</strong><small>LINEAR ALGEBRA LAB</small></div>
            </div>
            <div class="sidebar-kicker">PROJECT NAVIGATION</div>
            """,
            unsafe_allow_html=True,
        )
        selected = st.radio(
            "Project navigation",
            list(NAV_ITEMS),
            key="navigation",
            label_visibility="collapsed",
        )
        st.markdown(
            '<div class="sidebar-status">MODEL ONLINE <span>4 NODES · 8 ROADS</span></div>',
            unsafe_allow_html=True,
        )
    return NAV_ITEMS[selected]


def main() -> None:
    st.set_page_config(
        page_title="Smart Traffic Analysis System",
        page_icon="🚦",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _initialise_state()
    apply_styles()
    page = _render_sidebar()
    try:
        arrivals, routes = _read_scenario()
        routing, coefficients, arrival_vector = build_system(arrivals, routes)
    except (ValueError, KeyError, TypeError) as error:
        st.error(f"Cannot calculate this traffic input: {error}")
        if page == "Member 1":
            st.info("The routing table remains available below so you can correct the input.")
            _render_member1(arrivals, routes, None, None, str(error))
        else:
            st.warning("Open Part 1 · Member 1 to fix the invalid routing share or capacity.")
            st.button(
                "Open Part 1 · Member 1",
                on_click=_go_to,
                args=("Member 1",),
            )
        st.stop()

    system_kind = classify_system(coefficients, arrival_vector)
    solution: np.ndarray | None = None
    history: list[dict[str, object]] = []
    back_substitution: list[str] = []
    road_frame: pd.DataFrame | None = None
    if system_kind == "unique":
        try:
            solution, history, back_substitution = gaussian_elimination(
                coefficients, arrival_vector
            )
            road_frame = pd.DataFrame(road_results(solution, routes))
        except ValueError as error:
            st.error(f"The current system could not be solved: {error}")
            st.stop()

    if page == "Home":
        _render_home(arrivals, routing, solution, road_frame)
    elif page == "Member 1":
        _render_member1(arrivals, routes, solution, road_frame)
    elif page == "Member 2":
        _render_matrix_explorer(routing, coefficients, solution, routes)
    elif page == "Member 3":
        _render_linear_solver(routing, coefficients, arrival_vector, solution)
    elif page == "Member 4":
        _render_gaussian_elimination(
            coefficients,
            arrival_vector,
            solution,
            history,
            back_substitution,
            road_frame,
        )


if __name__ == "__main__":
    main()
