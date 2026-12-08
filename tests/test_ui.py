"""
tests/test_ui.py
----------------
End-to-end Streamlit UI and persistence tests using Streamlit's AppTest.
"""

import unittest

from streamlit.testing.v1 import AppTest

import database as db


class TestStreamlitUI(unittest.TestCase):
    """Verify all Streamlit pages render cleanly and persist changes across restarts."""

    def test_all_pages_render_without_exceptions(self) -> None:
        """Navigate through all 4 ERP pages and ensure zero UI exceptions."""
        db.ensure_database_ready()
        at = AppTest.from_file("app.py", default_timeout=15)
        at.run()
        self.assertFalse(at.exception)

        nav = at.sidebar.radio[0]
        for page_name in [
            "Reports Dashboard",
            "Student Management",
            "Attendance Management",
            "Examination Management",
        ]:
            nav.set_value(page_name).run()
            self.assertFalse(
                at.exception,
                msg=f"Exception encountered on page '{page_name}': {at.exception}",
            )

    def test_persistence_across_app_restart(self) -> None:
        """
        Verify that adding a student, restarting the AppTest instance,
        and reading from SQLite preserves the record, then clean up.
        """
        db.ensure_database_ready()
        test_id = "CS999"

        # Clean up beforehand in case of an earlier failed run
        if db.get_student_by_id(test_id):
            db.delete_student(test_id)

        try:
            db.add_student(
                test_id,
                "Persistence Test Student",
                "Computer Science",
                1,
                "persist.test@college.edu",
            )

            # Simulate fresh Streamlit app restart
            restarted_app = AppTest.from_file("app.py", default_timeout=15)
            restarted_app.run()
            self.assertFalse(restarted_app.exception)

            persisted = db.get_student_by_id(test_id)
            self.assertIsNotNone(persisted)
            self.assertEqual(persisted["name"], "Persistence Test Student")
        finally:
            if db.get_student_by_id(test_id):
                db.delete_student(test_id)


if __name__ == "__main__":
    unittest.main()
