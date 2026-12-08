"""
attendance_management.py
------------------------
Streamlit UI for marking daily attendance, preventing duplicates,
calculating attendance percentages, and viewing attendance history.
"""

from datetime import date

import streamlit as st

from database import (
    delete_attendance_record,
    get_all_students,
    get_attendance_records,
    get_student_attendance_summary,
    mark_attendance,
)


def render_attendance_management() -> None:
    """Render the Attendance Management module in Streamlit."""
    st.header("Attendance Management")
    st.caption(
        "Mark Present or Absent per student and date. Duplicate entries for the same student and date are blocked."
    )

    students_df = get_all_students()
    if students_df.empty:
        st.info("No students found. Please add students in the Student Management module first.")
        return

    student_options = {
        f"{row['student_id']} - {row['name']}": row["student_id"]
        for _, row in students_df.iterrows()
    }

    tab_mark, tab_summary, tab_records = st.tabs(
        ["Mark Attendance", "Attendance Percentage", "Attendance Records"]
    )

    # ------------------------------------------------------------------
    # Tab 1: Mark Attendance
    # ------------------------------------------------------------------
    with tab_mark:
        st.subheader("Record Daily Attendance")
        with st.form("mark_attendance_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                selected_label = st.selectbox("Select Student *", list(student_options.keys()))
            with col2:
                selected_date = st.date_input("Attendance Date *", value=date.today())
            with col3:
                selected_status = st.radio("Status *", ["Present", "Absent"], horizontal=True)

            submit_att = st.form_submit_button("Save Attendance", type="primary")
            if submit_att:
                student_id = student_options[selected_label]
                try:
                    mark_attendance(
                        student_id=student_id,
                        attendance_date=selected_date.isoformat(),
                        status=selected_status,
                    )
                    st.success(
                        f"Marked '{selected_status}' for {selected_label} on {selected_date.isoformat()}."
                    )
                except ValueError as err:
                    st.error(str(err))

    # ------------------------------------------------------------------
    # Tab 2: Student-wise Attendance Percentage
    # ------------------------------------------------------------------
    with tab_summary:
        st.subheader("Student Attendance Percentage")
        summary_df = get_student_attendance_summary()

        if summary_df.empty:
            st.info("No attendance summary available.")
        else:
            display_summary = summary_df.rename(
                columns={
                    "student_id": "Student ID",
                    "name": "Name",
                    "department": "Department",
                    "total_classes": "Total Classes",
                    "present_count": "Present",
                    "absent_count": "Absent",
                    "attendance_percentage": "Attendance (%)",
                }
            )
            st.dataframe(display_summary, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Tab 3: Detailed Attendance Records
    # ------------------------------------------------------------------
    with tab_records:
        st.subheader("Attendance History")
        filter_choices = {"All Students": None, **student_options}
        selected_filter = st.selectbox(
            "Filter by Student",
            list(filter_choices.keys()),
            key="attendance_filter_student",
        )

        records_df = get_attendance_records(student_id=filter_choices[selected_filter])
        st.write(f"Showing **{len(records_df)}** attendance record(s).")

        if records_df.empty:
            st.info("No attendance records found for the selected filter.")
        else:
            display_records = records_df.rename(
                columns={
                    "attendance_id": "Record ID",
                    "student_id": "Student ID",
                    "name": "Name",
                    "department": "Department",
                    "attendance_date": "Date",
                    "status": "Status",
                }
            )
            st.dataframe(display_records, use_container_width=True, hide_index=True)

            with st.expander("Delete an Attendance Record"):
                record_map = {
                    f"#{row['attendance_id']} | {row['student_id']} ({row['name']}) on {row['attendance_date']} - {row['status']}": int(
                        row["attendance_id"]
                    )
                    for _, row in records_df.iterrows()
                }
                rec_to_del = st.selectbox(
                    "Select Record to Remove",
                    list(record_map.keys()),
                    key="delete_attendance_select",
                )
                if st.button("Delete Attendance Entry", key="delete_attendance_btn"):
                    try:
                        delete_attendance_record(record_map[rec_to_del])
                        st.success("Attendance record deleted.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
