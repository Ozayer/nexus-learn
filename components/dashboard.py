import streamlit as st
import pandas as pd
from db import get_lectures, get_all_quiz_results, get_student_quiz_results, get_all_feedback, get_all_assignments, get_bloom_distribution, get_topic_performance


def dashboard():
    st.markdown("<h1 style='color: #4CAF50;'>Dashboard</h1>", unsafe_allow_html=True)

    user = st.session_state.get("user")
    if not user:
        return

    role = user["role"]
    user_id = user["id"]

    lectures = get_lectures()
    total_materials = len(lectures)

    if role == "learner":
        results = get_student_quiz_results(user_id)
        total_quizzes = len(results)
        avg_score = (
            round(sum(r[2] / r[3] for r in results if r[3] > 0) / total_quizzes * 100, 1)
            if total_quizzes > 0 else 0
        )
        progress = avg_score / 100

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Overall Progress</h3>", unsafe_allow_html=True)
        progress_color = "#4CAF50" if progress > 0.7 else "#FFC107" if progress > 0.4 else "#F44336"
        st.markdown(f"""
            <div style="background:#e0e0e0; border-radius:8px; height:24px; width:100%;">
                <div style="width:{progress*100:.1f}%; background:{progress_color}; height:24px; border-radius:8px;"></div>
            </div>
            <p style="margin-top:4px;">{progress*100:.1f}% average quiz score</p>
        """, unsafe_allow_html=True)

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Quick Stats</h3>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns(3)
        col1.metric("Available Materials", total_materials)
        col2.metric("Quizzes Taken", total_quizzes)
        col3.metric("Avg Quiz Score", f"{avg_score}%")

        if results:
            st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Recent Quiz Results</h3>", unsafe_allow_html=True)
            df = pd.DataFrame(results, columns=["Lecture", "Difficulty", "Score", "Total", "Date"])
            df["Result"] = df.apply(lambda r: f"{r['Score']}/{r['Total']}", axis=1)
            st.dataframe(df[["Lecture", "Difficulty", "Result", "Date"]], use_container_width=True)

    elif role == "trainer":
        all_results = get_all_quiz_results()
        all_feedback = get_all_feedback()
        all_assignments = get_all_assignments()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Materials", total_materials)
        col2.metric("Quiz Attempts", len(all_results))
        col3.metric("Assignments", len(all_assignments))
        col4.metric("Feedback Received", len(all_feedback))

        if all_results:
            st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Quiz Results Overview</h3>", unsafe_allow_html=True)
            df = pd.DataFrame(all_results, columns=["Learner ID", "Lecture", "Difficulty", "Score", "Total", "Date"])
            df["Result"] = df.apply(lambda r: f"{r['Score']}/{r['Total']}", axis=1)
            st.dataframe(df[["Learner ID", "Lecture", "Difficulty", "Result", "Date"]], use_container_width=True)
        else:
            st.info("No quiz attempts yet.")

        # Bloom's taxonomy distribution
        bloom_rows = get_bloom_distribution()
        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Bloom's Taxonomy Distribution</h3>", unsafe_allow_html=True)
        if bloom_rows:
            bloom_df = pd.DataFrame(bloom_rows, columns=["Bloom Level", "Correct", "Count"])
            bloom_df["Status"] = bloom_df["Correct"].map({1: "Correct", 0: "Incorrect"})
            pivot = bloom_df.pivot_table(index="Bloom Level", columns="Status", values="Count", fill_value=0)
            st.bar_chart(pivot)
        else:
            st.info("No question-level data yet. This chart will populate after learners submit quizzes.")

        # Per-topic performance
        topic_rows = get_topic_performance()
        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Per-Topic Performance</h3>", unsafe_allow_html=True)
        if topic_rows:
            topic_df = pd.DataFrame(topic_rows, columns=["Topic", "Avg Score (%)"])
            topic_df["Avg Score (%)"] = topic_df["Avg Score (%)"].round(1)
            st.dataframe(topic_df, use_container_width=True)
            st.bar_chart(topic_df.set_index("Topic"))
        else:
            st.info("No topic data yet. This chart will populate after learners submit quizzes.")
