"""
examination_management.py
-------------------------
Streamlit UI for recording subject-wise marks, calculating total marks,
percentages, Pass/Fail status, and viewing examination records.
"""

import streamlit as st

from database import (
    PASS_PERCENTAGE,
    add_exam_mark,
    delete_exam_record,
    get_all_students,
    get_exam_records,
    get_student_exam_summary,
)


def render_examination_management() -> None:
    """Render the Examination Management module in Streamlit."""
    st.header("Examination Management")
    st.caption(
        f"Record subject-wise marks and view total marks, percentage, and Pass/Fail status (Pass threshold: {PASS_PERCENTAGE:g}% per subject)."
    )

    students_df = get_all_students()
    if students_df.empty:
        st.info("No students found. Please add students in the Student Management module first.")
        return

    student_options = {
        f"{row['student_id']} - {row['name']}": row["student_id"]
        for _, row in students_df.iterrows()
    }

    tab_add, tab_summary, tab_records = st.tabs(
        ["Add Subject Marks", "Student Results Summary", "Subject-wise Records"]
    )

    # ------------------------------------------------------------------
    # Tab 1: Add Subject-wise Marks
    # ------------------------------------------------------------------
    with tab_add:
        st.subheader("Enter Subject-wise Marks")
        with st.form("add_exam_mark_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                selected_label = st.selectbox("Select Student *", list(student_options.keys()))
                subject_name = st.text_input(
                    "Subject Name *", placeholder="e.g., Data Structures"
                )
            with col2:
                max_marks = st.number_input(
                    "Maximum Marks *", min_value=1.0, max_value=1000.0, value=100.0, step=1.0
                )
                marks_obtained = st.number_input(
                    "Marks Obtained *", min_value=0.0, max_value=1000.0, value=0.0, step=0.5
                )

            submit_marks = st.form_submit_button("Save Marks", type="primary")
            if submit_marks:
                student_id = student_options[selected_label]
                try:
                    add_exam_mark(
                        student_id=student_id,
                        subject=subject_name,
                        marks_obtained=float(marks_obtained),
                        max_marks=float(max_marks),
                    )
                    st.success(
                        f"Saved {marks_obtained:g}/{max_marks:g} in '{subject_name.strip()}' for {selected_label}."
                    )
                except ValueError as err:
                    st.error(str(err))

    # ------------------------------------------------------------------
    # Tab 2: Student-wise Total Marks, Percentage & Overall Pass/Fail
    # ------------------------------------------------------------------
    with tab_summary:
        st.subheader("Overall Student Results")
        summary_df = get_student_exam_summary()

        if summary_df.empty:
            st.info("No examination results recorded yet.")
        else:
            display_summary = summary_df.rename(
                columns={
                    "student_id": "Student ID",
                    "name": "Name",
                    "department": "Department",
                    "subjects_count": "Subjects",
                    "total_marks": "Total Marks",
                    "total_max_marks": "Max Marks",
                    "overall_percentage": "Percentage (%)",
                    "overall_status": "Result",
                }
            )
            st.dataframe(display_summary, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Tab 3: Detailed Subject-wise Examination Records
    # ------------------------------------------------------------------
    with tab_records:
        st.subheader("Subject-wise Examination Records")
        filter_choices = {"All Students": None, **student_options}
        selected_filter = st.selectbox(
            "Filter by Student",
            list(filter_choices.keys()),
            key="exam_filter_student",
        )

        records_df = get_exam_records(student_id=filter_choices[selected_filter])
        st.write(f"Showing **{len(records_df)}** examination record(s).")

        if records_df.empty:
            st.info("No examination records found for the selected filter.")
        else:
            display_records = records_df.rename(
                columns={
                    "exam_id": "Exam ID",
                    "student_id": "Student ID",
                    "name": "Name",
                    "department": "Department",
                    "subject": "Subject",
                    "marks_obtained": "Marks Obtained",
                    "max_marks": "Max Marks",
                    "percentage": "Percentage (%)",
                    "status": "Status",
                }
            )
            st.dataframe(display_records, use_container_width=True, hide_index=True)

            with st.expander("Delete an Examination Record"):
                exam_map = {
                    f"#{row['exam_id']} | {row['student_id']} ({row['name']}) - {row['subject']}: {row['marks_obtained']:g}/{row['max_marks']:g}": int(
                        row["exam_id"]
                    )
                    for _, row in records_df.iterrows()
                }
                exam_to_del = st.selectbox(
                    "Select Exam Record to Remove",
                    list(exam_map.keys()),
                    key="delete_exam_select",
                )
                if st.button("Delete Exam Record", key="delete_exam_btn"):
                    try:
                        delete_exam_record(exam_map[exam_to_del])
                        st.success("Examination record deleted.")
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
