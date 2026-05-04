import streamlit as st
import pandas as pd
from db import get_student_quiz_results


def progress_tracking():
    st.markdown("<h1 style='color: #4CAF50;'>Progress Tracking</h1>", unsafe_allow_html=True)

    user = st.session_state.get("user")
    if not user or user["role"] != "learner":
        return

    results = get_student_quiz_results(user["id"])
    if not results:
        st.info("No quiz results yet. Take a quiz to start tracking your progress.")
        return

    df = pd.DataFrame(results, columns=["Lecture", "Difficulty", "Score", "Total", "Date"])
    df["Completion (%)"] = (df["Score"] / df["Total"] * 100).round(1)

    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Score per Lecture</h3>", unsafe_allow_html=True)
    summary = df.groupby("Lecture")["Completion (%)"].mean().round(1).reset_index()
    summary.columns = ["Lecture", "Avg Score (%)"]
    st.dataframe(summary, use_container_width=True)
    st.bar_chart(summary.set_index("Lecture"))

    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Score by Difficulty</h3>", unsafe_allow_html=True)
    by_diff = df.groupby("Difficulty")["Completion (%)"].mean().round(1)
    st.bar_chart(by_diff)
