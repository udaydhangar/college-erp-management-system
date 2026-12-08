"""
student_management.py
---------------------
Streamlit UI for managing student records (Add, View, Search, Update, Delete).
"""

import streamlit as st

from database import (
    DEPARTMENTS,
    add_student,
    delete_student,
    get_all_students,
    get_student_by_id,
    search_students,
    update_student,
)


def render_student_management() -> None:
    """Render the Student Management module in Streamlit."""
    st.header("Student Management")
    st.caption("Add, search, view, update, and delete student records stored in SQLite.")

    tab_view, tab_add, tab_update, tab_delete = st.tabs(
        ["View & Search Students", "Add Student", "Update Student", "Delete Student"]
    )

    # ------------------------------------------------------------------
    # Tab 1: View & Search Students
    # ------------------------------------------------------------------
    with tab_view:
        st.subheader("Student Directory")
        search_query = st.text_input(
            "Search by Student ID or Name",
            placeholder="e.g., CS101 or Aarav",
            key="student_search_input",
        )

        students_df = search_students(search_query)
        st.write(f"Showing **{len(students_df)}** student record(s).")

        if students_df.empty:
            st.info("No matching student records found.")
        else:
            display_df = students_df.rename(
                columns={
                    "student_id": "Student ID",
                    "name": "Name",
                    "department": "Department",
                    "year": "Year",
                    "email": "Email",
                    "created_at": "Created At",
                }
            )
            st.dataframe(display_df, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # Tab 2: Add Student
    # ------------------------------------------------------------------
    with tab_add:
        st.subheader("Add New Student")
        with st.form("add_student_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                new_id = st.text_input("Student ID *", placeholder="e.g., CS105")
                new_name = st.text_input("Full Name *", placeholder="e.g., Neha Kulkarni")
                new_dept = st.selectbox("Department *", DEPARTMENTS)
            with col2:
                new_year = st.selectbox("Year *", [1, 2, 3, 4])
                new_email = st.text_input(
                    "Email Address *", placeholder="e.g., neha.kulkarni@college.edu"
                )

            submitted = st.form_submit_button("Add Student", type="primary")
            if submitted:
                try:
                    add_student(new_id, new_name, new_dept, int(new_year), new_email)
                    st.success(f"Student '{new_id.strip().upper()}' added successfully.")
                except ValueError as err:
                    st.error(str(err))

    # ------------------------------------------------------------------
    # Tab 3: Update Student
    # ------------------------------------------------------------------
    with tab_update:
        st.subheader("Update Student Details")
        all_students = get_all_students()

        if all_students.empty:
            st.info("No students available to update. Add a student first.")
        else:
            options = {
                f"{row['student_id']} - {row['name']}": row["student_id"]
                for _, row in all_students.iterrows()
            }
            selected_label = st.selectbox(
                "Select Student to Update",
                list(options.keys()),
                key="update_student_select",
            )
            selected_id = options[selected_label]
            student = get_student_by_id(selected_id)

            if student:
                dept_options = (
                    DEPARTMENTS
                    if student["department"] in DEPARTMENTS
                    else [student["department"]] + DEPARTMENTS
                )
                with st.form("update_student_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.text_input("Student ID", value=student["student_id"], disabled=True)
                        upd_name = st.text_input("Full Name *", value=student["name"])
                        upd_dept = st.selectbox(
                            "Department *",
                            dept_options,
                            index=dept_options.index(student["department"]),
                        )
                    with col2:
                        upd_year = st.selectbox(
                            "Year *",
                            [1, 2, 3, 4],
                            index=int(student["year"]) - 1,
                        )
                        upd_email = st.text_input("Email Address *", value=student["email"])

                    update_btn = st.form_submit_button("Save Changes", type="primary")
                    if update_btn:
                        try:
                            update_student(
                                student["student_id"],
                                upd_name,
                                upd_dept,
                                int(upd_year),
                                upd_email,
                            )
                            st.success(
                                f"Student '{student['student_id']}' updated successfully."
                            )
                        except ValueError as err:
                            st.error(str(err))

    # ------------------------------------------------------------------
    # Tab 4: Delete Student (with confirmation)
    # ------------------------------------------------------------------
    with tab_delete:
        st.subheader("Delete Student Record")
        all_students = get_all_students()

        if all_students.empty:
            st.info("No students available to delete.")
        else:
            options = {
                f"{row['student_id']} - {row['name']}": row["student_id"]
                for _, row in all_students.iterrows()
            }
            del_label = st.selectbox(
                "Select Student to Delete",
                list(options.keys()),
                key="delete_student_select",
            )
            del_id = options[del_label]
            student = get_student_by_id(del_id)

            if student:
                st.warning(
                    f"You are about to delete **{student['name']} ({student['student_id']})** "
                    f"from **{student['department']} (Year {student['year']})**. "
                    "All attendance and examination records for this student will also be deleted."
                )
                confirm_delete = st.checkbox(
                    f"I confirm I want to permanently delete student {student['student_id']}.",
                    key="confirm_delete_checkbox",
                )
                if st.button(
                    "Delete Student",
                    type="primary",
                    disabled=not confirm_delete,
                    key="confirm_delete_button",
                ):
                    try:
                        delete_student(student["student_id"])
                        st.success(
                            f"Student '{student['student_id']}' has been deleted."
                        )
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))
