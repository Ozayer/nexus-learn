import os
import streamlit as st
import pandas as pd
from datetime import datetime
from db import get_lectures, save_generated_assignment, submit_student_assignment, get_all_assignments, get_student_assignments
from rag import retrieve, build_context
from llm import chat
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

SUBMISSION_DIR = "submitted_assignments"
GENERATED_DIR = "generated_assignments"
os.makedirs(SUBMISSION_DIR, exist_ok=True)
os.makedirs(GENERATED_DIR, exist_ok=True)


def generate_conceptual_assignment(lecture_title, lecture_id):
    """Generate a scenario-based assignment grounded in RAG-retrieved content."""
    chunks = retrieve(lecture_id, "assignment scenario real-world application")
    context = build_context(chunks) if chunks else f"Lecture: {lecture_title}"
    prompt = (
        f"Create a real-world, scenario-based conceptual assignment based on the following course material.\n\n"
        f"{context}\n\n"
        f"The assignment should be practical, clear, and tied to real-life situations."
    )
    try:
        return chat(
            [{"role": "user", "content": prompt}],
            system="You are an assistant that generates practical scenario-based assignments grounded in course material."
        )
    except Exception as e:
        st.error(f"Error generating assignment: {e}")
        return None


def save_assignment_pdf(assignment_text, title):
    """Save assignment text as a PDF file."""
    file_path = os.path.join(GENERATED_DIR, f"{title}_assignment.pdf")
    try:
        c = canvas.Canvas(file_path, pagesize=letter)
        c.setFont("Helvetica", 12)
        y, line_height = 750, 15
        for line in assignment_text.split("\n"):
            if y < 50:
                c.showPage()
                c.setFont("Helvetica", 12)
                y = 750
            c.drawString(50, y, line)
            y -= line_height
        c.save()
        return file_path
    except Exception as e:
        st.error(f"Error saving PDF: {e}")
        return None


def save_uploaded_pdf(uploaded_file, student_name):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = os.path.join(SUBMISSION_DIR, f"{student_name}_{timestamp}.pdf")
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


def conceptual_assignments():
    st.markdown("<h1 style='color: #4CAF50;'>Assignments</h1>", unsafe_allow_html=True)

    user = st.session_state.get("user", {"role": "learner", "id": "unknown"})

    lectures = get_lectures()
    if not lectures:
        st.warning("No lecture materials available.")
        return

    lecture_data = pd.DataFrame(lectures, columns=["ID", "Title", "Upload Date", "File Path"])
    lecture_titles = lecture_data["Title"].tolist()
    selected_title = st.selectbox("Select a lecture:", lecture_titles)
    selected_row = lecture_data.loc[lecture_data["Title"] == selected_title].iloc[0]
    lecture_id = str(selected_row["ID"])

    if user["role"] == "learner":
        if st.button("Generate Assignment"):
            with st.spinner("Generating assignment from course material..."):
                generated = generate_conceptual_assignment(selected_title, lecture_id)
            if generated:
                st.markdown("### Generated Assignment")
                st.markdown(generated)
                pdf_path = save_assignment_pdf(generated, selected_title)
                if pdf_path:
                    with open(pdf_path, "rb") as f:
                        st.download_button("Download Assignment (PDF)", f,
                                           file_name=os.path.basename(pdf_path),
                                           mime="application/pdf")
                save_generated_assignment(selected_title, generated)

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Submit Your Assignment</h3>", unsafe_allow_html=True)
        with st.form("submission_form"):
            student_email = st.text_input("Your Email Address")
            uploaded_file = st.file_uploader("Upload Assignment (PDF)", type=["pdf"])
            if st.form_submit_button("Submit Assignment"):
                if not student_email:
                    st.error("Please provide your email address.")
                elif not uploaded_file:
                    st.error("Please upload your assignment as a PDF.")
                else:
                    file_path = save_uploaded_pdf(uploaded_file, student_email)
                    submit_student_assignment(user["id"], student_email, selected_title, file_path)
                    st.success("Assignment submitted successfully!")

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Your Submissions</h3>", unsafe_allow_html=True)
        for assignment in get_student_assignments(user["id"]):
            st.write(f"**Title**: {assignment[0]}")
            if assignment[2] and os.path.exists(assignment[2]):
                with open(assignment[2], "rb") as f:
                    st.download_button("Download Submission", f,
                                       file_name=os.path.basename(assignment[2]),
                                       mime="application/pdf")
            st.write("---")

    elif user["role"] == "trainer":
        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>All Submissions</h3>", unsafe_allow_html=True)
        learner_filter = st.text_input("Filter by Learner ID (optional):")
        assignments = get_all_assignments()

        if learner_filter:
            assignments = [a for a in assignments if str(a[0]) == learner_filter]

        if not assignments:
            st.info("No assignments found.")
        else:
            for idx, a in enumerate(assignments):
                st.write(f"**Learner ID**: {a[0]} | **Email**: {a[1]} | **Title**: {a[2]}")
                if a[4] and os.path.exists(a[4]):
                    with open(a[4], "rb") as f:
                        st.download_button("Download Submission", f,
                                           file_name=os.path.basename(a[4]),
                                           mime="application/pdf",
                                           key=f"sub_{idx}")
                st.write("---")
