"""
tests/test_erp.py
-----------------
Automated unit and persistence tests for the College ERP Management System.
Run with: python -m unittest discover -s tests -v
"""

import os
import tempfile
import unittest

import database as db


class TestCollegeERP(unittest.TestCase):
    """Test suite covering Student, Attendance, Examination, Reports, and Persistence."""

    def setUp(self) -> None:
        """Create a fresh temporary SQLite database before each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_college_erp.db")
        db.init_db(self.db_path)

    def tearDown(self) -> None:
        """Clean up temporary database files after each test."""
        self.temp_dir.cleanup()

    def test_seed_sample_data_and_persistence(self) -> None:
        """Verify sample data inserts cleanly and persists across new connections."""
        inserted = db.seed_sample_data(self.db_path)
        self.assertTrue(inserted)

        # Second call should not duplicate sample data
        inserted_again = db.seed_sample_data(self.db_path)
        self.assertFalse(inserted_again)

        students = db.get_all_students(self.db_path)
        self.assertEqual(len(students), 5)

        # Simulate application restart: query freshly from the same SQLite file
        metrics = db.get_dashboard_metrics(self.db_path)
        self.assertEqual(metrics["total_students"], 5)
        self.assertEqual(metrics["total_attendance_records"], 10)

    def test_student_crud_and_search(self) -> None:
        """Test adding, searching, updating, and deleting a student record."""
        db.add_student("CS901", "Diya Mehta", "Computer Science", 2, "diya@college.edu", self.db_path)
        db.add_student("IT902", "Arjun Rao", "Information Technology", 3, "arjun@college.edu", self.db_path)

        # Search by ID and by partial name
        by_id = db.search_students("CS901", self.db_path)
        self.assertEqual(len(by_id), 1)
        self.assertEqual(by_id.iloc[0]["name"], "Diya Mehta")

        by_name = db.search_students("arjun", self.db_path)
        self.assertEqual(len(by_name), 1)
        self.assertEqual(by_name.iloc[0]["student_id"], "IT902")

        # Update student details
        db.update_student("CS901", "Diya Mehta-Kapoor", "Information Technology", 3, "diya.k@college.edu", self.db_path)
        updated = db.get_student_by_id("CS901", self.db_path)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["name"], "Diya Mehta-Kapoor")
        self.assertEqual(updated["department"], "Information Technology")
        self.assertEqual(updated["year"], 3)

        # Duplicate student ID should fail
        with self.assertRaises(ValueError):
            db.add_student("CS901", "Other", "Computer Science", 1, "other@college.edu", self.db_path)

        # Delete student
        db.delete_student("CS901", self.db_path)
        self.assertIsNone(db.get_student_by_id("CS901", self.db_path))

    def test_attendance_marking_duplicate_prevention_and_percentage(self) -> None:
        """Test marking attendance, blocking duplicates, and calculating percentages."""
        db.add_student("CS501", "Karan Joshi", "Computer Science", 1, "karan@college.edu", self.db_path)

        db.mark_attendance("CS501", "2026-12-01", "Present", self.db_path)
        db.mark_attendance("CS501", "2026-12-02", "Present", self.db_path)
        db.mark_attendance("CS501", "2026-12-03", "Absent", self.db_path)
        db.mark_attendance("CS501", "2026-12-04", "Present", self.db_path)

        # Duplicate student + date must raise ValueError
        with self.assertRaises(ValueError):
            db.mark_attendance("CS501", "2026-12-02", "Absent", self.db_path)

        summary = db.get_student_attendance_summary(self.db_path)
        row = summary[summary["student_id"] == "CS501"].iloc[0]
        self.assertEqual(int(row["total_classes"]), 4)
        self.assertEqual(int(row["present_count"]), 3)
        self.assertEqual(int(row["absent_count"]), 1)
        self.assertAlmostEqual(float(row["attendance_percentage"]), 75.0)

    def test_examination_calculations_and_pass_fail(self) -> None:
        """Test subject marks, total marks, percentage, and Pass/Fail status."""
        db.add_student("CS601", "Meera Iyer", "Computer Science", 2, "meera@college.edu", self.db_path)
        db.add_student("CS602", "Vikram Das", "Computer Science", 2, "vikram@college.edu", self.db_path)

        # Passing student: 80/100 and 70/100 -> 150/200 = 75%, Pass
        db.add_exam_mark("CS601", "Python", 80, 100, self.db_path)
        db.add_exam_mark("CS601", "SQL", 70, 100, self.db_path)

        # Failing student: 90/100 and 30/100 -> 120/200 = 60%, Fail (failed a subject)
        db.add_exam_mark("CS602", "Python", 90, 100, self.db_path)
        db.add_exam_mark("CS602", "SQL", 30, 100, self.db_path)

        # Invalid marks > max_marks should raise ValueError
        with self.assertRaises(ValueError):
            db.add_exam_mark("CS601", "Math", 110, 100, self.db_path)

        summary = db.get_student_exam_summary(self.db_path)
        meera = summary[summary["student_id"] == "CS601"].iloc[0]
        self.assertAlmostEqual(float(meera["total_marks"]), 150.0)
        self.assertAlmostEqual(float(meera["total_max_marks"]), 200.0)
        self.assertAlmostEqual(float(meera["overall_percentage"]), 75.0)
        self.assertEqual(meera["overall_status"], "Pass")

        vikram = summary[summary["student_id"] == "CS602"].iloc[0]
        self.assertAlmostEqual(float(vikram["total_marks"]), 120.0)
        self.assertAlmostEqual(float(vikram["overall_percentage"]), 60.0)
        self.assertEqual(vikram["overall_status"], "Fail")

    def test_cascade_delete_and_reports(self) -> None:
        """Test ON DELETE CASCADE and dashboard reporting aggregations."""
        db.add_student("EC701", "Ananya Roy", "Electronics & Communication", 4, "ananya@college.edu", self.db_path)
        db.mark_attendance("EC701", "2026-12-01", "Present", self.db_path)
        db.add_exam_mark("EC701", "VLSI", 85, 100, self.db_path)

        dept_counts = db.get_department_student_counts(self.db_path)
        self.assertEqual(int(dept_counts.iloc[0]["student_count"]), 1)

        db.delete_student("EC701", self.db_path)
        self.assertTrue(db.get_attendance_records("EC701", self.db_path).empty)
        self.assertTrue(db.get_exam_records("EC701", self.db_path).empty)


if __name__ == "__main__":
    unittest.main()
