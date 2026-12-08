"""
database.py
-----------
Handles SQLite database connection, table creation, sample data seeding,
and all SQL/Pandas CRUD operations for the College ERP Management System.
"""

import os
import re
import sqlite3
from contextlib import contextmanager
from typing import Iterator, Optional

import pandas as pd

# Default path for the SQLite database file in the project root
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "college_erp.db")

# Passing threshold percentage (40% or above in each subject is Pass)
PASS_PERCENTAGE = 40.0

DEPARTMENTS = [
    "Computer Science",
    "Information Technology",
    "Electronics & Communication",
    "Mechanical Engineering",
    "Civil Engineering",
    "Electrical Engineering",
]


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """
    Create and return a SQLite database connection.
    Enables foreign key constraints so ON DELETE CASCADE works properly.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def connect_db(db_path: str = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    """
    Open a SQLite connection and guarantee it is closed when the block exits.
    """
    conn = get_connection(db_path)
    try:
        yield conn
    finally:
        conn.close()


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """
    Initialize the SQLite database by creating the students, attendance,
    and examinations tables with primary keys, foreign keys, and constraints.
    """
    with connect_db(db_path) as conn:
        cursor = conn.cursor()

        # 1. Students Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                year INTEGER NOT NULL CHECK (year BETWEEN 1 AND 4),
                email TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # 2. Attendance Table
        # UNIQUE(student_id, attendance_date) prevents duplicate attendance on the same day.
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS attendance (
                attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                attendance_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('Present', 'Absent')),
                FOREIGN KEY (student_id)
                    REFERENCES students(student_id)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,
                UNIQUE (student_id, attendance_date)
            );
            """
        )

        # 3. Examinations Table (subject-wise marks per student)
        # UNIQUE(student_id, subject) ensures one record per student per subject.
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS examinations (
                exam_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                marks_obtained REAL NOT NULL CHECK (marks_obtained >= 0),
                max_marks REAL NOT NULL CHECK (max_marks > 0),
                CHECK (marks_obtained <= max_marks),
                FOREIGN KEY (student_id)
                    REFERENCES students(student_id)
                    ON DELETE CASCADE
                    ON UPDATE CASCADE,
                UNIQUE (student_id, subject)
            );
            """
        )

        conn.commit()


def seed_sample_data(db_path: str = DEFAULT_DB_PATH) -> bool:
    """
    Insert starter sample records into students, attendance, and examinations
    only if the students table is currently empty.
    Returns True if sample data was inserted, False if data already existed.
    """
    with connect_db(db_path) as conn:
        existing_count = conn.execute("SELECT COUNT(*) FROM students;").fetchone()[0]
        if existing_count > 0:
            return False

        sample_students = [
            ("CS101", "Aarav Sharma", "Computer Science", 2, "aarav.sharma@college.edu"),
            ("CS102", "Priya Patel", "Computer Science", 3, "priya.patel@college.edu"),
            ("IT201", "Rohan Verma", "Information Technology", 2, "rohan.verma@college.edu"),
            ("EC301", "Sneha Nair", "Electronics & Communication", 4, "sneha.nair@college.edu"),
            ("ME401", "Kabir Singh", "Mechanical Engineering", 1, "kabir.singh@college.edu"),
        ]
        conn.executemany(
            """
            INSERT INTO students (student_id, name, department, year, email)
            VALUES (?, ?, ?, ?, ?);
            """,
            sample_students,
        )

        sample_attendance = [
            ("CS101", "2026-12-01", "Present"),
            ("CS101", "2026-12-02", "Present"),
            ("CS101", "2026-12-03", "Absent"),
            ("CS102", "2026-12-01", "Present"),
            ("CS102", "2026-12-02", "Present"),
            ("IT201", "2026-12-01", "Absent"),
            ("IT201", "2026-12-02", "Present"),
            ("EC301", "2026-12-01", "Present"),
            ("EC301", "2026-12-02", "Present"),
            ("ME401", "2026-12-01", "Absent"),
        ]
        conn.executemany(
            """
            INSERT INTO attendance (student_id, attendance_date, status)
            VALUES (?, ?, ?);
            """,
            sample_attendance,
        )

        sample_exams = [
            ("CS101", "Data Structures", 85, 100),
            ("CS101", "Database Systems", 78, 100),
            ("CS101", "Operating Systems", 82, 100),
            ("CS102", "Computer Networks", 91, 100),
            ("CS102", "Software Engineering", 88, 100),
            ("IT201", "Web Technologies", 64, 100),
            ("IT201", "Database Systems", 72, 100),
            ("EC301", "Digital Electronics", 79, 100),
            ("EC301", "Signals & Systems", 34, 100),
            ("ME401", "Engineering Mechanics", 55, 100),
        ]
        conn.executemany(
            """
            INSERT INTO examinations (student_id, subject, marks_obtained, max_marks)
            VALUES (?, ?, ?, ?);
            """,
            sample_exams,
        )

        conn.commit()
        return True


def ensure_database_ready(db_path: str = DEFAULT_DB_PATH) -> None:
    """
    Create tables if needed and seed sample records only on first-time setup
    (when the database file did not exist beforehand).
    """
    is_new_db = not os.path.exists(db_path)
    init_db(db_path)
    if is_new_db:
        seed_sample_data(db_path)


# ---------------------------------------------------------------------------
# Validation Helpers
# ---------------------------------------------------------------------------

def _is_valid_email(email: str) -> bool:
    """Return True if the email address matches a basic valid format."""
    pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    return bool(re.match(pattern, email))


def _validate_student_fields(
    student_id: str, name: str, department: str, year: int, email: str
) -> tuple[str, str, str, int, str]:
    """Validate and normalize student fields, raising ValueError on invalid input."""
    clean_id = student_id.strip().upper()
    clean_name = name.strip()
    clean_dept = department.strip()
    clean_email = email.strip().lower()

    if not clean_id:
        raise ValueError("Student ID is required.")
    if not clean_name:
        raise ValueError("Student name is required.")
    if not clean_dept:
        raise ValueError("Department is required.")
    if not isinstance(year, int) or not (1 <= year <= 4):
        raise ValueError("Year must be an integer between 1 and 4.")
    if not _is_valid_email(clean_email):
        raise ValueError("Please enter a valid email address.")

    return clean_id, clean_name, clean_dept, year, clean_email


# ---------------------------------------------------------------------------
# Student Management Functions
# ---------------------------------------------------------------------------

def add_student(
    student_id: str,
    name: str,
    department: str,
    year: int,
    email: str,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """Insert a new student record into the students table."""
    clean_id, clean_name, clean_dept, year, clean_email = _validate_student_fields(
        student_id, name, department, year, email
    )

    try:
        with connect_db(db_path) as conn:
            conn.execute(
                """
                INSERT INTO students (student_id, name, department, year, email)
                VALUES (?, ?, ?, ?, ?);
                """,
                (clean_id, clean_name, clean_dept, year, clean_email),
            )
            conn.commit()
    except sqlite3.IntegrityError as exc:
        error_msg = str(exc).lower()
        if "students.student_id" in error_msg or "primary key" in error_msg:
            raise ValueError(f"A student with ID '{clean_id}' already exists.") from exc
        if "students.email" in error_msg:
            raise ValueError(f"A student with email '{clean_email}' already exists.") from exc
        raise ValueError("Could not add student due to a database constraint.") from exc


def get_all_students(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Fetch all students ordered by student_id as a Pandas DataFrame."""
    with connect_db(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT student_id, name, department, year, email, created_at
            FROM students
            ORDER BY student_id ASC;
            """,
            conn,
        )


def search_students(query: str, db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Search students by partial match on student_id or name (case-insensitive)."""
    clean_query = query.strip()
    if not clean_query:
        return get_all_students(db_path)

    like_pattern = f"%{clean_query}%"
    with connect_db(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT student_id, name, department, year, email, created_at
            FROM students
            WHERE LOWER(student_id) LIKE LOWER(?)
               OR LOWER(name) LIKE LOWER(?)
            ORDER BY student_id ASC;
            """,
            conn,
            params=(like_pattern, like_pattern),
        )


def get_student_by_id(student_id: str, db_path: str = DEFAULT_DB_PATH) -> Optional[dict]:
    """Retrieve a single student record by student_id, or None if not found."""
    with connect_db(db_path) as conn:
        row = conn.execute(
            """
            SELECT student_id, name, department, year, email, created_at
            FROM students
            WHERE student_id = ?;
            """,
            (student_id.strip().upper(),),
        ).fetchone()
        return dict(row) if row else None


def update_student(
    student_id: str,
    name: str,
    department: str,
    year: int,
    email: str,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """Update an existing student's name, department, year, and email."""
    clean_id, clean_name, clean_dept, year, clean_email = _validate_student_fields(
        student_id, name, department, year, email
    )

    try:
        with connect_db(db_path) as conn:
            cursor = conn.execute(
                """
                UPDATE students
                SET name = ?, department = ?, year = ?, email = ?
                WHERE student_id = ?;
                """,
                (clean_name, clean_dept, year, clean_email, clean_id),
            )
            if cursor.rowcount == 0:
                raise ValueError(f"Student ID '{clean_id}' was not found.")
            conn.commit()
    except sqlite3.IntegrityError as exc:
        if "students.email" in str(exc).lower():
            raise ValueError(f"Another student already uses email '{clean_email}'.") from exc
        raise ValueError("Could not update student due to a database constraint.") from exc


def delete_student(student_id: str, db_path: str = DEFAULT_DB_PATH) -> None:
    """
    Delete a student record by student_id.
    Related attendance and examination records are removed automatically via ON DELETE CASCADE.
    """
    clean_id = student_id.strip().upper()
    with connect_db(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM students WHERE student_id = ?;",
            (clean_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Student ID '{clean_id}' was not found.")
        conn.commit()


# ---------------------------------------------------------------------------
# Attendance Management Functions
# ---------------------------------------------------------------------------

def mark_attendance(
    student_id: str,
    attendance_date: str,
    status: str,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """
    Mark attendance ('Present' or 'Absent') for a student on a given date (YYYY-MM-DD).
    Prevents duplicate entries for the same student and date.
    """
    clean_id = student_id.strip().upper()
    clean_date = attendance_date.strip()
    clean_status = status.strip().capitalize()

    if clean_status not in ("Present", "Absent"):
        raise ValueError("Status must be either 'Present' or 'Absent'.")

    try:
        with connect_db(db_path) as conn:
            conn.execute(
                """
                INSERT INTO attendance (student_id, attendance_date, status)
                VALUES (?, ?, ?);
                """,
                (clean_id, clean_date, clean_status),
            )
            conn.commit()
    except sqlite3.IntegrityError as exc:
        err = str(exc).lower()
        if "unique" in err:
            raise ValueError(
                f"Attendance for '{clean_id}' on {clean_date} has already been recorded."
            ) from exc
        if "foreign key" in err:
            raise ValueError(f"Student ID '{clean_id}' does not exist.") from exc
        raise ValueError("Could not record attendance due to a database error.") from exc


def get_attendance_records(
    student_id: Optional[str] = None, db_path: str = DEFAULT_DB_PATH
) -> pd.DataFrame:
    """
    Fetch attendance records joined with student details.
    Optionally filter by a specific student_id.
    """
    base_query = """
        SELECT
            a.attendance_id,
            a.student_id,
            s.name,
            s.department,
            a.attendance_date,
            a.status
        FROM attendance a
        INNER JOIN students s ON a.student_id = s.student_id
    """
    params: tuple = ()
    if student_id:
        base_query += " WHERE a.student_id = ?"
        params = (student_id.strip().upper(),)

    base_query += " ORDER BY a.attendance_date DESC, a.student_id ASC;"

    with connect_db(db_path) as conn:
        return pd.read_sql_query(base_query, conn, params=params)


def get_student_attendance_summary(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """
    Calculate total classes, present count, absent count, and attendance percentage
    for every student in the database.
    """
    with connect_db(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT
                s.student_id,
                s.name,
                s.department,
                COUNT(a.attendance_id) AS total_classes,
                COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) AS present_count,
                COALESCE(SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END), 0) AS absent_count,
                ROUND(
                    CASE
                        WHEN COUNT(a.attendance_id) = 0 THEN 0.0
                        ELSE (SUM(CASE WHEN a.status = 'Present' THEN 1.0 ELSE 0.0 END) / COUNT(a.attendance_id)) * 100.0
                    END,
                    2
                ) AS attendance_percentage
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id, s.name, s.department
            ORDER BY s.student_id ASC;
            """,
            conn,
        )


def delete_attendance_record(attendance_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Delete a specific attendance entry by its attendance_id."""
    with connect_db(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM attendance WHERE attendance_id = ?;",
            (attendance_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Attendance record #{attendance_id} not found.")
        conn.commit()


# ---------------------------------------------------------------------------
# Examination Management Functions
# ---------------------------------------------------------------------------

def add_exam_mark(
    student_id: str,
    subject: str,
    marks_obtained: float,
    max_marks: float = 100.0,
    db_path: str = DEFAULT_DB_PATH,
) -> None:
    """
    Add a subject-wise examination mark for a student.
    Validates that 0 <= marks_obtained <= max_marks and max_marks > 0.
    """
    clean_id = student_id.strip().upper()
    clean_subject = subject.strip()

    if not clean_subject:
        raise ValueError("Subject name is required.")
    if max_marks <= 0:
        raise ValueError("Maximum marks must be greater than 0.")
    if marks_obtained < 0 or marks_obtained > max_marks:
        raise ValueError(
            f"Marks obtained must be between 0 and {max_marks:g}."
        )

    try:
        with connect_db(db_path) as conn:
            conn.execute(
                """
                INSERT INTO examinations (student_id, subject, marks_obtained, max_marks)
                VALUES (?, ?, ?, ?);
                """,
                (clean_id, clean_subject, float(marks_obtained), float(max_marks)),
            )
            conn.commit()
    except sqlite3.IntegrityError as exc:
        err = str(exc).lower()
        if "unique" in err:
            raise ValueError(
                f"Marks for '{clean_subject}' already exist for student '{clean_id}'."
            ) from exc
        if "foreign key" in err:
            raise ValueError(f"Student ID '{clean_id}' does not exist.") from exc
        raise ValueError("Could not save examination mark due to a database constraint.") from exc


def get_exam_records(
    student_id: Optional[str] = None, db_path: str = DEFAULT_DB_PATH
) -> pd.DataFrame:
    """
    Fetch subject-wise examination records with calculated percentage and Pass/Fail status.
    """
    base_query = f"""
        SELECT
            e.exam_id,
            e.student_id,
            s.name,
            s.department,
            e.subject,
            e.marks_obtained,
            e.max_marks,
            ROUND((e.marks_obtained / e.max_marks) * 100.0, 2) AS percentage,
            CASE
                WHEN (e.marks_obtained / e.max_marks) * 100.0 >= {PASS_PERCENTAGE} THEN 'Pass'
                ELSE 'Fail'
            END AS status
        FROM examinations e
        INNER JOIN students s ON e.student_id = s.student_id
    """
    params: tuple = ()
    if student_id:
        base_query += " WHERE e.student_id = ?"
        params = (student_id.strip().upper(),)

    base_query += " ORDER BY e.student_id ASC, e.subject ASC;"

    with connect_db(db_path) as conn:
        return pd.read_sql_query(base_query, conn, params=params)


def get_student_exam_summary(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """
    Calculate total marks, maximum marks, overall percentage, and overall Pass/Fail status
    for each student who has at least one examination record.
    A student passes overall only if they score >= 40% in every subject.
    """
    with connect_db(db_path) as conn:
        return pd.read_sql_query(
            f"""
            SELECT
                s.student_id,
                s.name,
                s.department,
                COUNT(e.exam_id) AS subjects_count,
                ROUND(SUM(e.marks_obtained), 2) AS total_marks,
                ROUND(SUM(e.max_marks), 2) AS total_max_marks,
                ROUND((SUM(e.marks_obtained) / SUM(e.max_marks)) * 100.0, 2) AS overall_percentage,
                CASE
                    WHEN MIN((e.marks_obtained / e.max_marks) * 100.0) >= {PASS_PERCENTAGE} THEN 'Pass'
                    ELSE 'Fail'
                END AS overall_status
            FROM students s
            INNER JOIN examinations e ON s.student_id = e.student_id
            GROUP BY s.student_id, s.name, s.department
            ORDER BY overall_percentage DESC, s.student_id ASC;
            """,
            conn,
        )


def delete_exam_record(exam_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Delete an examination record by its exam_id."""
    with connect_db(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM examinations WHERE exam_id = ?;",
            (exam_id,),
        )
        if cursor.rowcount == 0:
            raise ValueError(f"Exam record #{exam_id} not found.")
        conn.commit()


# ---------------------------------------------------------------------------
# Reports & Dashboard Aggregation Functions
# ---------------------------------------------------------------------------

def get_dashboard_metrics(db_path: str = DEFAULT_DB_PATH) -> dict:
    """
    Compute top-level KPI metrics directly from SQLite records:
    - total_students
    - overall_attendance_pct
    - total_attendance_records
    - average_exam_pct
    - pass_rate_pct
    """
    with connect_db(db_path) as conn:
        total_students = conn.execute("SELECT COUNT(*) FROM students;").fetchone()[0]

        att_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_records,
                COALESCE(SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END), 0) AS present_records
            FROM attendance;
            """
        ).fetchone()
        total_att = att_row["total_records"]
        overall_att_pct = (
            round((att_row["present_records"] / total_att) * 100.0, 2)
            if total_att > 0
            else 0.0
        )

    exam_summary = get_student_exam_summary(db_path)
    if not exam_summary.empty:
        avg_exam_pct = round(float(exam_summary["overall_percentage"].mean()), 2)
        pass_count = int((exam_summary["overall_status"] == "Pass").sum())
        pass_rate_pct = round((pass_count / len(exam_summary)) * 100.0, 2)
    else:
        avg_exam_pct = 0.0
        pass_rate_pct = 0.0

    return {
        "total_students": int(total_students),
        "overall_attendance_pct": overall_att_pct,
        "total_attendance_records": int(total_att),
        "average_exam_pct": avg_exam_pct,
        "pass_rate_pct": pass_rate_pct,
    }


def get_department_student_counts(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Return student count grouped by department."""
    with connect_db(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT
                department,
                COUNT(*) AS student_count
            FROM students
            GROUP BY department
            ORDER BY student_count DESC, department ASC;
            """,
            conn,
        )


def get_department_attendance_summary(db_path: str = DEFAULT_DB_PATH) -> pd.DataFrame:
    """Return attendance percentage grouped by department."""
    with connect_db(db_path) as conn:
        return pd.read_sql_query(
            """
            SELECT
                s.department,
                COUNT(a.attendance_id) AS total_records,
                COALESCE(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END), 0) AS present_count,
                ROUND(
                    CASE
                        WHEN COUNT(a.attendance_id) = 0 THEN 0.0
                        ELSE (SUM(CASE WHEN a.status = 'Present' THEN 1.0 ELSE 0.0 END) / COUNT(a.attendance_id)) * 100.0
                    END,
                    2
                ) AS attendance_percentage
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.department
            ORDER BY attendance_percentage DESC, s.department ASC;
            """,
            conn,
        )
