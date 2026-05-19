import streamlit as st
from db import get_lectures
from rag import retrieve, build_context
from relevance_check import calculate_semantic_similarity, calculate_keyword_overlap, calculate_feedback_score, calculate_nrs
from llm import chat
import pandas as pd
import time


def generate_content(prompt):
    try:
        return chat(
            [{"role": "user", "content": prompt}],
            system="You are an assistant that generates conceptual examples, summaries, and key contents based on course material."
        )
    except Exception as e:
        return f"Error generating content: {e}"


def typing_effect(text):
    placeholder = st.empty()
    typed_text = ""
    for char in text:
        typed_text += char
        placeholder.markdown(typed_text + "▌")
        time.sleep(0.01)
    placeholder.markdown(typed_text)


def conceptual_examples():
    st.markdown("<h1 style='color: #4CAF50;'>Studying Lectures</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Choose a lecture from the below list and study</h3>", unsafe_allow_html=True)

    lectures = get_lectures()
    if not lectures:
        st.write("No lecture materials available.")
        return

    lecture_data = pd.DataFrame(lectures, columns=["ID", "Title", "Upload Date", "File Path"])
    lecture_titles = lecture_data["Title"].tolist()
    selected_lecture_title = st.selectbox("Select a lecture:", lecture_titles)

    selected_row = lecture_data.loc[lecture_data["Title"] == selected_lecture_title].iloc[0]
    lecture_id = str(selected_row["ID"])

    if "generated_content" not in st.session_state:
        st.session_state.generated_content = None
    if "rag_context" not in st.session_state:
        st.session_state.rag_context = None
    if "rag_chunks" not in st.session_state:
        st.session_state.rag_chunks = []
    if "relevance_summary" not in st.session_state:
        st.session_state.relevance_summary = None

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("Generate Conceptual Example"):
            query = "conceptual example key concepts"
            chunks = retrieve(lecture_id, query)
            context = build_context(chunks)
            st.session_state.rag_context = context
            st.session_state.rag_chunks = chunks
            prompt = f"Generate a conceptual example based on the following course material:\n\n{context}"
            st.session_state.generated_content = generate_content(prompt)
            st.session_state.relevance_summary = None
            typing_effect(st.session_state.generated_content)

    with col2:
        if st.button("Generate Summary"):
            query = "main topics summary overview"
            chunks = retrieve(lecture_id, query)
            context = build_context(chunks)
            st.session_state.rag_context = context
            st.session_state.rag_chunks = chunks
            prompt = f"Generate a concise summary of the following course material:\n\n{context}"
            st.session_state.generated_content = generate_content(prompt)
            st.session_state.relevance_summary = None
            typing_effect(st.session_state.generated_content)

    with col3:
        if st.button("Find Contents"):
            query = "key sections topics contents"
            chunks = retrieve(lecture_id, query)
            context = build_context(chunks)
            st.session_state.rag_context = context
            st.session_state.rag_chunks = chunks
            prompt = f"List the key contents and sections from the following course material:\n\n{context}"
            st.session_state.generated_content = generate_content(prompt)
            st.session_state.relevance_summary = None
            typing_effect(st.session_state.generated_content)

    if st.session_state.generated_content and st.session_state.rag_chunks:
        with st.expander(f"📄 Sources ({len(st.session_state.rag_chunks)} chunks used)"):
            for chunk in st.session_state.rag_chunks:
                meta = chunk.get("metadata") or {}
                if meta.get("source_type") == "pdf":
                    label = f"Page {meta['page']}"
                else:
                    label = f"Chunk {chunk['chunk_id'].split('_chunk_')[-1]}"
                st.caption(label)
                st.markdown(chunk["text"])
                st.divider()

    if st.session_state.generated_content:
        st.markdown("### Check the Relevance of Generated Content")
        if st.button("Check Relevance"):
            context = st.session_state.rag_context or ""
            semantic_score = calculate_semantic_similarity(context, st.session_state.generated_content)
            keyword_overlap = calculate_keyword_overlap(context, st.session_state.generated_content)
            feedback_score, _ = calculate_feedback_score(context, st.session_state.generated_content)
            nrs = calculate_nrs(semantic_score, keyword_overlap, feedback_score)
            st.session_state.relevance_summary = {
                "NexusLearn Relevance Score (NRS)": f"{nrs:.3f} / 1.000",
                "Semantic Similarity (α=0.5)": f"{semantic_score:.3f}",
                "Keyword F1 Overlap (β=0.2)": f"{keyword_overlap:.3f}",
                "LLM Feedback Score (γ=0.3)": f"{feedback_score}/10" if feedback_score else "N/A",
            }

        if st.session_state.relevance_summary:
            st.success("Relevance Check Summary:")
            for key, value in st.session_state.relevance_summary.items():
                st.write(f"**{key}**: {value}")

    # Custom prompt — RAG-grounded
    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Ask anything about this lecture:</h3>", unsafe_allow_html=True)
    user_prompt = st.text_area("Enter your question:")
    if st.button("Generate Custom Response"):
        if user_prompt.strip():
            chunks = retrieve(lecture_id, user_prompt)
            context = build_context(chunks)
            st.session_state.rag_context = context
            st.session_state.rag_chunks = chunks
            full_prompt = f"Based on the following course material from '{selected_lecture_title}':\n\n{context}\n\nQuestion: {user_prompt}"
            st.session_state.generated_content = generate_content(full_prompt)
            st.session_state.relevance_summary = None
            typing_effect(st.session_state.generated_content)
        else:
            st.warning("Please enter a question.")

    if st.session_state.generated_content and st.button("Check Custom Response Relevance"):
        context = st.session_state.rag_context or ""
        semantic_score = calculate_semantic_similarity(context, st.session_state.generated_content)
        keyword_overlap = calculate_keyword_overlap(context, st.session_state.generated_content)
        feedback_score, _ = calculate_feedback_score(context, st.session_state.generated_content)
        nrs = calculate_nrs(semantic_score, keyword_overlap, feedback_score)
        st.session_state.relevance_summary = {
            "NexusLearn Relevance Score (NRS)": f"{nrs:.3f} / 1.000",
            "Semantic Similarity (α=0.5)": f"{semantic_score:.3f}",
            "Keyword F1 Overlap (β=0.2)": f"{keyword_overlap:.3f}",
            "LLM Feedback Score (γ=0.3)": f"{feedback_score}/10" if feedback_score else "N/A",
        }

    if st.session_state.relevance_summary:
        st.success("Relevance Check Summary:")
        for key, value in st.session_state.relevance_summary.items():
            st.write(f"**{key}**: {value}")


if __name__ == "__main__":
    conceptual_examples()
