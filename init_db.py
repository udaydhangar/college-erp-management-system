"""
init_db.py
----------
Standalone database creation script.
Initializes the SQLite schema and seeds sample records if the students table is empty.
Run directly with: python init_db.py
"""

from database import DEFAULT_DB_PATH, init_db, seed_sample_data


def main() -> None:
    """Create database tables and insert starter sample data if empty."""
    init_db(DEFAULT_DB_PATH)
    seeded = seed_sample_data(DEFAULT_DB_PATH)
    if seeded:
        print(f"Database initialized and sample data inserted at: {DEFAULT_DB_PATH}")
    else:
        print(f"Database already initialized with existing data at: {DEFAULT_DB_PATH}")


if __name__ == "__main__":
    main()
