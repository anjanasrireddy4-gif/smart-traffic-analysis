"""Traffic-conservation model and a manual Gaussian Elimination solver."""

from __future__ import annotations

from typing import Sequence

import numpy as np


INTERSECTIONS = ("A", "B", "C", "D")
Route = tuple[str, str, float, float]
SCENARIO_NAMES = ("Normal", "Peak Hour", "Heavy Traffic")
SCENARIO_FACTORS = {
    "Normal": (1.0, 1.0),
    "Peak Hour": (1.35, 1.0),
    "Heavy Traffic": (1.8, 0.85),
}
SAMPLE_ARRIVALS = np.array([120.0, 80.0, 90.0, 60.0])
ROUTES: tuple[Route, ...] = (
    ("A", "B", 0.25, 50.0),
    ("A", "C", 0.20, 55.0),
    ("B", "A", 0.15, 35.0),
    ("B", "D", 0.30, 45.0),
    ("C", "B", 0.20, 65.0),
    ("C", "D", 0.25, 45.0),
    ("D", "A", 0.15, 35.0),
    ("D", "C", 0.20, 45.0),
)


def scenario_inputs(name: str) -> tuple[np.ndarray, list[Route]]:
    """Return one deterministic teaching scenario's arrivals and capacities."""
    if name not in SCENARIO_FACTORS:
        raise ValueError(f"Unknown traffic scenario: {name}.")
    demand_factor, capacity_factor = SCENARIO_FACTORS[name]
    arrivals = SAMPLE_ARRIVALS * demand_factor
    routes = [
        (origin, destination, share, capacity * capacity_factor)
        for origin, destination, share, capacity in ROUTES
    ]
    return arrivals, routes


def build_system(
    arrivals: Sequence[float],
    routes: Sequence[Route] = ROUTES,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build routing P, balance matrix A = I − P, and arrival vector b."""
    if len(arrivals) != len(INTERSECTIONS):
        raise ValueError(f"Provide exactly {len(INTERSECTIONS)} intersection arrival values.")
    arrival_vector = np.asarray(arrivals, dtype=float)
    if not np.all(np.isfinite(arrival_vector)) or np.any(arrival_vector < 0):
        raise ValueError("Arrivals must be finite, non-negative numbers.")

    intersection_index = {name: index for index, name in enumerate(INTERSECTIONS)}
    routing = np.zeros((len(INTERSECTIONS), len(INTERSECTIONS)), dtype=float)
    shares_by_origin = {name: 0.0 for name in INTERSECTIONS}
    for origin, destination, share, capacity in routes:
        if origin not in intersection_index or destination not in intersection_index:
            raise ValueError(f"Unknown intersection in route {origin}→{destination}.")
        if origin == destination:
            raise ValueError("A road cannot route traffic back to the same intersection.")
        if not np.isfinite(share) or share < 0 or share > 1:
            raise ValueError("Each route share must be between 0 and 100%.")
        if not np.isfinite(capacity) or capacity <= 0:
            raise ValueError("Road capacities must be finite and greater than zero.")
        routing[intersection_index[destination], intersection_index[origin]] += share
        shares_by_origin[origin] += share

    if any(total > 1 + 1e-12 for total in shares_by_origin.values()):
        raise ValueError("Route shares from any one intersection cannot exceed 100%.")

    return routing, np.eye(len(INTERSECTIONS)) - routing, arrival_vector


def classify_system(matrix: Sequence[Sequence[float]], rhs: Sequence[float]) -> str:
    """Classify a square linear system by coefficient and augmented ranks."""
    coefficients = np.asarray(matrix, dtype=float)
    constants = np.asarray(rhs, dtype=float)
    if coefficients.ndim != 2 or coefficients.shape[0] != coefficients.shape[1]:
        raise ValueError("The coefficient matrix must be square.")
    if constants.shape != (coefficients.shape[0],):
        raise ValueError("The right-hand side must match the matrix size.")
    if not np.all(np.isfinite(coefficients)) or not np.all(np.isfinite(constants)):
        raise ValueError("The system must contain only finite numbers.")

    coefficient_rank = np.linalg.matrix_rank(coefficients)
    augmented_rank = np.linalg.matrix_rank(np.column_stack((coefficients, constants)))
    if augmented_rank > coefficient_rank:
        return "inconsistent"
    if coefficient_rank < coefficients.shape[0]:
        return "underdetermined"
    return "unique"


def gaussian_elimination(
    matrix: Sequence[Sequence[float]],
    rhs: Sequence[float],
) -> tuple[np.ndarray, list[dict[str, object]], list[str]]:
    """Solve Ax=b with partial pivoting and retain each augmented row state."""
    coefficients = np.asarray(matrix, dtype=float).copy()
    constants = np.asarray(rhs, dtype=float).copy()
    if coefficients.ndim != 2 or coefficients.shape[0] != coefficients.shape[1]:
        raise ValueError("The coefficient matrix must be square.")
    if constants.shape != (coefficients.shape[0],):
        raise ValueError("The right-hand side must match the matrix size.")
    if not np.all(np.isfinite(coefficients)) or not np.all(np.isfinite(constants)):
        raise ValueError("The system must contain only finite numbers.")

    size = len(constants)
    history: list[dict[str, object]] = [
        {
            "operation": "Starting augmented matrix [A | b]",
            "matrix": np.column_stack((coefficients, constants)).copy(),
            "highlight_rows": (),
        }
    ]
    for pivot_index in range(size):
        pivot_row = pivot_index + int(np.argmax(np.abs(coefficients[pivot_index:, pivot_index])))
        if np.isclose(coefficients[pivot_row, pivot_index], 0.0):
            raise ValueError("The coefficient matrix is singular.")
        if pivot_row != pivot_index:
            coefficients[[pivot_index, pivot_row]] = coefficients[[pivot_row, pivot_index]]
            constants[[pivot_index, pivot_row]] = constants[[pivot_row, pivot_index]]
            history.append(
                {
                    "operation": f"Swap R{pivot_index + 1} ↔ R{pivot_row + 1}",
                    "matrix": np.column_stack((coefficients, constants)).copy(),
                    "highlight_rows": (pivot_index, pivot_row),
                }
            )
        for row in range(pivot_index + 1, size):
            factor = coefficients[row, pivot_index] / coefficients[pivot_index, pivot_index]
            coefficients[row, pivot_index:] -= factor * coefficients[pivot_index, pivot_index:]
            constants[row] -= factor * constants[pivot_index]
            history.append(
                {
                    "operation": f"R{row + 1} ← R{row + 1} − ({factor:.5g})R{pivot_index + 1}",
                    "matrix": np.column_stack((coefficients, constants)).copy(),
                    "highlight_rows": (pivot_index, row),
                }
            )

    history.append(
        {
            "operation": "Forward elimination complete · upper-triangular system",
            "matrix": np.column_stack((coefficients, constants)).copy(),
            "highlight_rows": tuple(range(size)),
        }
    )
    solution = np.zeros(size, dtype=float)
    back_substitution: list[str] = []
    for row in range(size - 1, -1, -1):
        known_terms = coefficients[row, row + 1 :] @ solution[row + 1 :]
        solution[row] = (constants[row] - known_terms) / coefficients[row, row]
        back_substitution.append(
            f"x_{INTERSECTIONS[row]} = ({constants[row]:.5g} − {known_terms:.5g}) / "
            f"{coefficients[row, row]:.5g} = {solution[row]:.5f} vehicles/hour"
        )
    return solution, history, back_substitution


def road_results(
    intersection_volumes: Sequence[float],
    routes: Sequence[Route] = ROUTES,
) -> list[dict[str, float | str]]:
    """Calculate each outgoing road's flow, capacity utilization and status."""
    volumes = np.asarray(intersection_volumes, dtype=float)
    if volumes.shape != (len(INTERSECTIONS),) or not np.all(np.isfinite(volumes)):
        raise ValueError("Provide one finite solved flow for each intersection.")
    intersection_index = {name: index for index, name in enumerate(INTERSECTIONS)}
    results: list[dict[str, float | str]] = []
    for origin, destination, share, capacity in routes:
        flow = float(volumes[intersection_index[origin]] * share)
        utilization = flow / capacity
        results.append(
            {
                "Road": f"{origin}→{destination}",
                "Origin": origin,
                "Destination": destination,
                "Flow (vehicles/hour)": flow,
                "Capacity (vehicles/hour)": capacity,
                "Utilization (%)": utilization * 100,
                "Congestion": congestion_level(utilization),
            }
        )
    return results


def scenario_flow_matrix(
    routes: Sequence[Route],
) -> tuple[list[str], list[str], np.ndarray]:
    """Return calculated road flows across the three teaching traffic periods."""
    periods: list[str] = []
    road_names: list[str] = []
    columns: list[list[float]] = []
    for scenario in SCENARIO_NAMES:
        arrivals, scenario_routes = scenario_inputs(scenario)
        _, coefficients, rhs = build_system(arrivals, routes or scenario_routes)
        solution, _, _ = gaussian_elimination(coefficients, rhs)
        roads = road_results(solution, routes or scenario_routes)
        if not road_names:
            road_names = [str(road["Road"]) for road in roads]
        columns.append([float(road["Flow (vehicles/hour)"]) for road in roads])
        periods.append(scenario)
    return road_names, periods, np.asarray(columns, dtype=float).T


def congestion_level(utilization: float) -> str:
    """Classify capacity utilization for a simple educational traffic indicator."""
    if utilization < 0.50:
        return "Low"
    if utilization < 0.75:
        return "Moderate"
    if utilization < 0.90:
        return "High"
    return "Severe"
