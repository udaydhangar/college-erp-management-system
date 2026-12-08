"""
reports_dashboard.py
--------------------
Streamlit UI for the live College ERP Reports Dashboard.
Displays KPI summary cards, department-wise student distribution,
attendance summaries, and examination performance tables and charts.
"""

import streamlit as st

from database import (
    get_dashboard_metrics,
    get_department_attendance_summary,
    get_department_student_counts,
    get_student_attendance_summary,
    get_student_exam_summary,
)


def render_reports_dashboard() -> None:
    """Render the Reports Dashboard using live data from SQLite."""
    st.header("Reports Dashboard")
    st.caption("Real-time overview computed directly from SQLite student, attendance, and examination records.")

    metrics = get_dashboard_metrics()

    # ------------------------------------------------------------------
    # Top KPI Summary Cards
    # ------------------------------------------------------------------
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Students", metrics["total_students"])
    col2.metric("Overall Attendance", f"{metrics['overall_attendance_pct']:.2f}%")
    col3.metric("Average Exam Score", f"{metrics['average_exam_pct']:.2f}%")
    col4.metric("Exam Pass Rate", f"{metrics['pass_rate_pct']:.2f}%")

    st.divider()

    # ------------------------------------------------------------------
    # Department-wise Student Count & Department Attendance
    # ------------------------------------------------------------------
    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("Department-wise Student Count")
        dept_counts_df = get_department_student_counts()
        if dept_counts_df.empty:
            st.info("No student records available yet.")
        else:
            st.bar_chart(dept_counts_df.set_index("department")["student_count"])
            st.dataframe(
                dept_counts_df.rename(
                    columns={"department": "Department", "student_count": "Students"}
                ),
                use_container_width=True,
                hide_index=True,
            )

    with right_col:
        st.subheader("Department-wise Attendance (%)")
        dept_att_df = get_department_attendance_summary()
        if dept_att_df.empty:
            st.info("No attendance records available yet.")
        else:
            st.bar_chart(dept_att_df.set_index("department")["attendance_percentage"])
            st.dataframe(
                dept_att_df.rename(
                    columns={
                        "department": "Department",
                        "total_records": "Total Entries",
                        "present_count": "Present",
                        "attendance_percentage": "Attendance (%)",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

    st.divider()

    # ------------------------------------------------------------------
    # Student Attendance & Examination Performance Summary
    # ------------------------------------------------------------------
    att_col, exam_col = st.columns(2)

    with att_col:
        st.subheader("Student Attendance Breakdown")
        student_att_df = get_student_attendance_summary()
        if student_att_df.empty:
            st.info("No student attendance data available.")
        else:
            st.dataframe(
                student_att_df.rename(
                    columns={
                        "student_id": "ID",
                        "name": "Name",
                        "total_classes": "Classes",
                        "present_count": "Present",
                        "absent_count": "Absent",
                        "attendance_percentage": "Attendance (%)",
                    }
                )[["ID", "Name", "Classes", "Present", "Absent", "Attendance (%)"]],
                use_container_width=True,
                hide_index=True,
            )

    with exam_col:
        st.subheader("Examination Performance Summary")
        exam_summary_df = get_student_exam_summary()
        if exam_summary_df.empty:
            st.info("No examination records available yet.")
        else:
            status_counts = (
                exam_summary_df["overall_status"]
                .value_counts()
                .rename_axis("Status")
                .reset_index(name="Students")
            )
            st.bar_chart(status_counts.set_index("Status")["Students"])
            st.dataframe(
                exam_summary_df.rename(
                    columns={
                        "student_id": "ID",
                        "name": "Name",
                        "subjects_count": "Subjects",
                        "total_marks": "Total",
                        "total_max_marks": "Max",
                        "overall_percentage": "Percentage (%)",
                        "overall_status": "Status",
                    }
                )[["ID", "Name", "Subjects", "Total", "Max", "Percentage (%)", "Status"]],
                use_container_width=True,
                hide_index=True,
            )
