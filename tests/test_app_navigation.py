import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardNavigationTests(unittest.TestCase):
    def test_home_and_four_member_sections_render(self):
        app_path = Path(__file__).resolve().parents[1] / "app.py"
        app = AppTest.from_file(str(app_path)).run(timeout=20)

        self.assertFalse(app.exception)
        expected_pages = [
            "🏙️  Start here",
            "🚦  Part 1 · Data & vectors",
            "▦  Part 2 · Matrices",
            "＝  Part 3 · Equations",
            "⇌  Part 4 · Gaussian & results",
        ]
        self.assertEqual(list(app.radio[0].options), expected_pages)

        for page in expected_pages:
            app.radio[0].set_value(page).run(timeout=20)
            self.assertFalse(app.exception, f"Page failed to render: {page}")
            self.assertEqual(app.radio[0].value, page)

        app.radio[0].set_value(expected_pages[0]).run(timeout=20)
        app.button[0].click().run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.radio[0].value, expected_pages[1])


if __name__ == "__main__":
    unittest.main()
