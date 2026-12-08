# College ERP Management System

A beginner-friendly, database-backed **College ERP Management System** built strictly with **Python, Streamlit, SQLite, SQL, and Pandas**.

All dashboards, tables, and charts read and write directly to a persistent SQLite database (`college_erp.db`).

---

## Project Structure

```text
ERP SYSTEM/
├── app.py                              # Main Streamlit entry point & sidebar navigation
├── database.py                         # SQLite schema, sample seeding, SQL/Pandas CRUD & reports
├── init_db.py                          # Standalone script to initialize & seed the database
├── requirements.txt                    # Python dependencies (streamlit, pandas)
├── college_erp.db                      # SQLite database file (created automatically)
├── modules/
│   ├── __init__.py
│   ├── student_management.py           # Add, view, search, update, and delete students
│   ├── attendance_management.py        # Mark Present/Absent, prevent duplicates, % summary
│   ├── examination_management.py       # Subject marks, total/percentage, Pass/Fail status
│   └── reports_dashboard.py            # Live KPI cards, charts, and summary tables
└── tests/
    ├── test_erp.py                     # Unit tests for CRUD, attendance, exams, & SQLite persistence
    └── test_ui.py                      # End-to-end Streamlit AppTest UI & restart tests
```

---

## Setup & Execution Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Initialize the Database (Optional — also runs automatically)

Running `app.py` automatically creates `college_erp.db` and inserts starter sample records on first launch. You can also initialize it manually:

```bash
python init_db.py
```

### 3. Run the Application

```bash
streamlit run app.py
```

Then open the local URL printed by Streamlit (typically `http://localhost:8501`) in your browser.

### 4. Run Automated Tests

```bash
python -m unittest discover -s tests -v
```

---

## Database Schema (`database.py`)

Foreign key enforcement (`PRAGMA foreign_keys = ON;`) is enabled on every SQLite connection.

1. **`students`**
   - `student_id TEXT PRIMARY KEY`
   - `name TEXT NOT NULL`
   - `department TEXT NOT NULL`
   - `year INTEGER NOT NULL CHECK (year BETWEEN 1 AND 4)`
   - `email TEXT NOT NULL UNIQUE`
   - `created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP`

2. **`attendance`**
   - `attendance_id INTEGER PRIMARY KEY AUTOINCREMENT`
   - `student_id TEXT NOT NULL` (Foreign Key -> `students(student_id)` with `ON DELETE CASCADE`)
   - `attendance_date TEXT NOT NULL`
   - `status TEXT NOT NULL CHECK (status IN ('Present', 'Absent'))`
   - `UNIQUE (student_id, attendance_date)` — prevents duplicate attendance entries for the same student and date

3. **`examinations`**
   - `exam_id INTEGER PRIMARY KEY AUTOINCREMENT`
   - `student_id TEXT NOT NULL` (Foreign Key -> `students(student_id)` with `ON DELETE CASCADE`)
   - `subject TEXT NOT NULL`
   - `marks_obtained REAL NOT NULL CHECK (marks_obtained >= 0)`
   - `max_marks REAL NOT NULL CHECK (max_marks > 0)`
   - `CHECK (marks_obtained <= max_marks)`
   - `UNIQUE (student_id, subject)` — prevents duplicate subject entries for the same student

---

## Modules Overview

1. **Reports Dashboard (`modules/reports_dashboard.py`)**: Displays live KPI cards (Total Students, Overall Attendance %, Average Exam Score %, Exam Pass Rate %), department-wise student distribution charts/tables, attendance breakdown, and examination performance summary.
2. **Student Management (`modules/student_management.py`)**: Full CRUD workflow—view all students, search by ID or name, add new students, update details, and delete students with explicit confirmation.
3. **Attendance Management (`modules/attendance_management.py`)**: Select student and date, mark Present or Absent, block duplicate entries for the same student and date, view student-wise attendance percentages, and inspect/filter attendance history.
4. **Examination Management (`modules/examination_management.py`)**: Enter subject-wise marks, automatically calculate total marks, percentage, and Pass/Fail status (Pass requires `>= 40%` in each subject), and browse subject-wise or overall student results.
