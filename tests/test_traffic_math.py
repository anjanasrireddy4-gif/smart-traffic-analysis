import unittest

import numpy as np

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


class TrafficMathTests(unittest.TestCase):
    def setUp(self):
        self.routing, self.coefficients, self.arrivals = build_system(SAMPLE_ARRIVALS)

    def test_build_system_uses_destination_rows_and_origin_columns(self):
        self.assertTrue(np.allclose(self.coefficients, np.eye(4) - self.routing))
        self.assertAlmostEqual(self.routing[1, 0], 0.25)
        self.assertAlmostEqual(self.routing[0, 1], 0.15)
        self.assertTrue(np.all(self.routing.sum(axis=0) <= 1))

    def test_manual_gaussian_elimination_matches_numpy_and_records_rows(self):
        solution, history, back_substitution = gaussian_elimination(
            self.coefficients, self.arrivals
        )
        expected = np.linalg.solve(self.coefficients, self.arrivals)

        self.assertTrue(np.allclose(solution, expected, atol=1e-10))
        self.assertTrue(np.allclose(self.coefficients @ solution, self.arrivals))
        self.assertGreater(len(history), 1)
        self.assertGreater(len(back_substitution), 0)
        self.assertEqual(history[0]["highlight_rows"], ())
        self.assertTrue(all("highlight_rows" in step for step in history))

    def test_gaussian_elimination_uses_partial_pivoting(self):
        solution, history, _ = gaussian_elimination([[0, 1], [2, 3]], [1, 5])
        self.assertTrue(np.allclose(solution, [1, 1]))
        self.assertIn("Swap", str(history[1]["operation"]))
        self.assertEqual(history[1]["highlight_rows"], (0, 1))

    def test_singular_systems_are_classified_as_inconsistent_or_underdetermined(self):
        matrix = [[1, 1], [2, 2]]
        self.assertEqual(classify_system(matrix, [2, 5]), "inconsistent")
        self.assertEqual(classify_system(matrix, [2, 4]), "underdetermined")
        with self.assertRaisesRegex(ValueError, "singular"):
            gaussian_elimination(matrix, [2, 4])

    def test_route_shares_capacities_and_arrivals_are_validated(self):
        invalid_routes = list(ROUTES)
        invalid_routes[0] = ("A", "B", 0.8, 50)
        invalid_routes[1] = ("A", "C", 0.3, 55)
        with self.assertRaisesRegex(ValueError, "cannot exceed 100%"):
            build_system(self.arrivals, invalid_routes)
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            build_system(self.arrivals, [("A", "B", 0.2, 0)])
        with self.assertRaisesRegex(ValueError, "non-negative"):
            build_system([120, -1, 90, 60])

    def test_road_flow_and_capacity_status_are_calculated_from_solution(self):
        solution, _, _ = gaussian_elimination(self.coefficients, self.arrivals)
        roads = road_results(solution)
        self.assertEqual(len(roads), len(ROUTES))
        self.assertAlmostEqual(
            roads[0]["Flow (vehicles/hour)"], solution[0] * ROUTES[0][2]
        )
        self.assertEqual(
            [congestion_level(value) for value in (0.49, 0.50, 0.75, 0.90)],
            ["Low", "Moderate", "High", "Severe"],
        )

    def test_named_scenarios_and_road_by_period_matrix_are_calculated(self):
        normal_arrivals, _ = scenario_inputs("Normal")
        peak_arrivals, _ = scenario_inputs("Peak Hour")
        heavy_arrivals, _ = scenario_inputs("Heavy Traffic")
        self.assertTrue(np.allclose(normal_arrivals, SAMPLE_ARRIVALS))
        self.assertTrue(np.all(peak_arrivals > normal_arrivals))
        self.assertTrue(np.all(heavy_arrivals > peak_arrivals))

        road_names, periods, values = scenario_flow_matrix(ROUTES)
        self.assertEqual(len(road_names), len(ROUTES))
        self.assertEqual(periods, list(SCENARIO_NAMES))
        self.assertEqual(values.shape, (len(ROUTES), 3))
        self.assertTrue(np.all(values[:, 1] > values[:, 0]))
        self.assertTrue(np.all(values[:, 2] > values[:, 1]))

    def test_invalid_system_shapes_are_reported(self):
        with self.assertRaisesRegex(ValueError, "square"):
            gaussian_elimination([[1, 2, 3], [4, 5, 6]], [1, 2])
        with self.assertRaisesRegex(ValueError, "match the matrix size"):
            classify_system([[1, 0], [0, 1]], [1])


if __name__ == "__main__":
    unittest.main()
