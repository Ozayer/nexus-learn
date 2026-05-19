import streamlit as st
import pandas as pd
from rag import retrieve, build_context
from quiz_handler import generate_quiz, evaluate_quiz
from db import save_quiz_result, save_quiz_questions, get_student_quiz_results, get_all_quiz_results, get_lectures, get_topic_performance
from relevance_check import calculate_semantic_similarity, calculate_keyword_overlap, calculate_feedback_score, calculate_nrs


def quizzes():
    st.markdown("<h1 style='color: #4CAF50;'>Take a Quiz</h1>", unsafe_allow_html=True)

    user = st.session_state.get("user")
    if not user:
        st.warning("You must be logged in to access this page.")
        return

    role = user["role"]
    student_id = user["id"]

    if role == "learner":
        lectures = get_lectures()
        if not lectures:
            st.warning("No lecture materials available.")
            return

        lecture_data = pd.DataFrame(lectures, columns=["ID", "Title", "Upload Date", "File Path"])
        lecture_titles = lecture_data["Title"].tolist()

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Select a Lecture</h3>", unsafe_allow_html=True)
        selected_title = st.selectbox("Choose a Lecture:", lecture_titles)
        selected_row = lecture_data.loc[lecture_data["Title"] == selected_title].iloc[0]
        lecture_id = str(selected_row["ID"])

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Choose Difficulty Level</h3>", unsafe_allow_html=True)
        difficulty = st.radio("Difficulty Level:", ["easy", "medium", "hard"])
        num_questions = st.slider("Number of questions:", min_value=5, max_value=10, value=7)

        if st.button("Generate Quiz"):
            with st.spinner("Retrieving relevant content and generating quiz..."):
                chunks = retrieve(lecture_id, f"{difficulty} quiz questions")
                if not chunks:
                    st.error("No indexed content found for this lecture. Please ask your trainer to re-upload the material.")
                    return
                context = build_context(chunks)
                quiz_questions, correct_answers = generate_quiz(context, difficulty, num_questions)

            if not quiz_questions:
                st.error("Failed to generate quiz. Please try again.")
                return

            st.session_state.quiz_questions = quiz_questions
            st.session_state.correct_answers = correct_answers
            st.session_state.selected_lecture = selected_title
            st.session_state.difficulty = difficulty
            st.session_state.num_questions = num_questions
            st.session_state.submitted = False
            st.session_state.quiz_chunks = chunks
            st.session_state.quiz_context = context
            st.session_state.quiz_nrs = None

        if st.session_state.get("quiz_chunks") and st.session_state.get("submitted", False):
            pass  # sources shown per question below

        # Display Quiz Form
        if "quiz_questions" in st.session_state and not st.session_state.get("submitted", False):
            st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Quiz Form</h3>", unsafe_allow_html=True)
            submitted_answers = {}
            for idx, question in enumerate(st.session_state.quiz_questions):
                st.markdown(f"**Q{idx + 1}: {question['question']}**")
                options = question.get("options") or ["True", "False"]
                if question["type"] == "mcq_single":
                    submitted_answers[idx] = st.radio("Choose:", options, key=f"q{idx}")
                elif question["type"] == "true_false":
                    submitted_answers[idx] = st.radio("True/False:", options, key=f"q{idx}")
                elif question["type"] == "mcq_multiple":
                    submitted_answers[idx] = st.multiselect("Select all:", options, key=f"q{idx}")

            if st.button("Submit Quiz"):
                score, total, feedback = evaluate_quiz(submitted_answers, st.session_state.correct_answers)
                st.session_state.submitted = True
                st.success(f"Quiz Submitted! Your Score: {score}/{total}")
                result_id = save_quiz_result(student_id, st.session_state.selected_lecture,
                                             st.session_state.difficulty, score, total)
                save_quiz_questions(result_id, student_id, st.session_state.selected_lecture,
                                    st.session_state.difficulty, st.session_state.quiz_questions, feedback)
                st.session_state.feedback = feedback

                # Compute NRS on quiz questions vs RAG context
                generated_text = " ".join(
                    q["question"] + " " + " ".join(q.get("options") or [])
                    for q in st.session_state.quiz_questions
                )
                context = st.session_state.get("quiz_context", "")
                with st.spinner("Calculating relevance score..."):
                    s = calculate_semantic_similarity(context, generated_text)
                    k = calculate_keyword_overlap(context, generated_text)
                    l, _ = calculate_feedback_score(context, generated_text)
                    st.session_state.quiz_nrs = {"nrs": calculate_nrs(s, k, l), "s": s, "k": k, "l": l}

        if st.session_state.get("submitted", False):
            st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Quiz Results</h3>", unsafe_allow_html=True)
            for idx, result in st.session_state.feedback.items():
                question = st.session_state.quiz_questions[idx]
                st.write(f"**Q{idx + 1}: {question['question']}**")
                st.write(f"{'✅' if result == 'Correct' else '❌'} {result}")
                # Retrieve most relevant chunk for this specific question
                chunks = retrieve(lecture_id, question["question"], top_k=1)
                if chunks:
                    chunk = chunks[0]
                    meta = chunk.get("metadata") or {}
                    label = f"Page {meta['page']}" if meta.get("source_type") == "pdf" else f"Chunk {chunk['chunk_id'].split('_chunk_')[-1]}"
                    with st.expander(f"📄 Source: {label}"):
                        st.caption(label)
                        st.markdown(chunk["text"])
                st.divider()

            nrs_data = st.session_state.get("quiz_nrs")
            if nrs_data:
                st.markdown("#### Quiz Relevance Score")
                st.metric("NexusLearn Relevance Score (NRS)", f"{nrs_data['nrs']:.3f} / 1.000")
                with st.expander("Component scores"):
                    st.write(f"**Semantic Similarity (α=0.5):** {nrs_data['s']:.3f}")
                    st.write(f"**Keyword F1 Overlap (β=0.2):** {nrs_data['k']:.3f}")
                    st.write(f"**LLM Feedback Score (γ=0.3):** {nrs_data['l']}/10" if nrs_data['l'] else "**LLM Feedback Score (γ=0.3):** N/A")

        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Your Quiz History</h3>", unsafe_allow_html=True)
        results = get_student_quiz_results(student_id)
        if not results:
            st.info("You have not taken any quizzes yet.")
        else:
            for result in results:
                st.write(f"**Lecture**: {result[0]}")
                st.write(f"**Difficulty**: {result[1]}")
                st.write(f"**Score**: {result[2]}/{result[3]}")
                st.write(f"**Date**: {result[4]}")
                st.write("---")

        # Weak area identification
        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Your Weak Areas</h3>", unsafe_allow_html=True)
        topic_perf = get_topic_performance(student_id)
        if topic_perf:
            df = pd.DataFrame(topic_perf, columns=["Topic", "Avg Score (%)"])
            df["Avg Score (%)"] = df["Avg Score (%)"].round(1)
            weak = df[df["Avg Score (%)"] < 60]
            if weak.empty:
                st.success("No weak areas detected — keep it up!")
            else:
                st.warning("Topics where you scored below 60%:")
                st.dataframe(weak, use_container_width=True)
            st.markdown("**All topics:**")
            st.dataframe(df, use_container_width=True)
        else:
            st.info("Submit a quiz to see your weak areas and topic performance here.")

    elif role == "trainer":
        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>All Learners' Quiz Results</h3>", unsafe_allow_html=True)
        learner_id_filter = st.text_input("Filter by Learner ID (optional):")
        all_results = get_all_quiz_results()

        if learner_id_filter:
            all_results = [r for r in all_results if str(r[0]) == learner_id_filter]

        if not all_results:
            st.info("No quiz results available yet.")
        else:
            for result in all_results:
                st.write(f"**Learner ID**: {result[0]}")
                st.write(f"**Lecture**: {result[1]}")
                st.write(f"**Difficulty**: {result[2]}")
                st.write(f"**Score**: {result[3]}/{result[4]}")
                st.write(f"**Date**: {result[5]}")
                st.write("---")
