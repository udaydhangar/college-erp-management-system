"""
app.py
------
Main entry point for the College ERP Management System built with Streamlit,
SQLite, SQL, and Pandas.

Run with:
    streamlit run app.py
"""

import streamlit as st

from database import ensure_database_ready, get_dashboard_metrics
from modules.attendance_management import render_attendance_management
from modules.examination_management import render_examination_management
from modules.reports_dashboard import render_reports_dashboard
from modules.student_management import render_student_management

# Configure the Streamlit page
st.set_page_config(
    page_title="College ERP Management System",
    page_icon="🎓",
    layout="wide",
)


def main() -> None:
    """Initialize the database and render sidebar navigation and active module."""
    # Automatically create tables and seed starter records on first run
    ensure_database_ready()

    # Sidebar Header & Navigation
    st.sidebar.title("College ERP System")
    st.sidebar.caption("University Academic & Student Portal")

    page = st.sidebar.radio(
        "Navigation",
        [
            "Reports Dashboard",
            "Student Management",
            "Attendance Management",
            "Examination Management",
        ],
    )

    st.sidebar.divider()
    metrics = get_dashboard_metrics()
    st.sidebar.subheader("Live System Summary")
    st.sidebar.write(f"**Students:** {metrics['total_students']}")
    st.sidebar.write(f"**Attendance Rate:** {metrics['overall_attendance_pct']:.1f}%")
    st.sidebar.write(f"**Exam Pass Rate:** {metrics['pass_rate_pct']:.1f}%")
    st.sidebar.caption("Storage: SQLite (`college_erp.db`)")

    # Route to selected module
    if page == "Reports Dashboard":
        render_reports_dashboard()
    elif page == "Student Management":
        render_student_management()
    elif page == "Attendance Management":
        render_attendance_management()
    elif page == "Examination Management":
        render_examination_management()


if __name__ == "__main__":
    main()
