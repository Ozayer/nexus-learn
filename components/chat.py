import streamlit as st
import pandas as pd
from db import get_lectures
from rag import retrieve, build_context
from llm import chat as llm_chat

SYSTEM_PROMPT = (
    "You are a study assistant. Answer the learner's question using ONLY the provided course material. "
    "If the answer is not in the material, say so. Be concise and clear."
)


def _build_messages(history: list[dict], context: str, user_input: str) -> list[dict]:
    """Build the message list: context injection + history + new user message."""
    messages = []
    if history:
        messages.extend(history)
    messages.append({
        "role": "user",
        "content": f"Course material:\n{context}\n\nQuestion: {user_input}"
    })
    return messages


def chat_with_material():
    st.markdown("<h1 style='color: #4CAF50;'>Chat with Material</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Ask anything about your selected material</h3>",
                unsafe_allow_html=True)

    user = st.session_state.get("user")
    if not user:
        st.warning("You must be logged in.")
        return

    lectures = get_lectures()
    if not lectures:
        st.info("No materials available yet.")
        return

    lecture_data = pd.DataFrame(lectures, columns=["ID", "Title", "Upload Date", "File Path"])
    selected_title = st.selectbox("Select a material:", lecture_data["Title"].tolist(), key="chat_lecture_select")
    selected_row = lecture_data.loc[lecture_data["Title"] == selected_title].iloc[0]
    lecture_id = str(selected_row["ID"])

    # Reset history when material changes
    if st.session_state.get("chat_lecture_id") != lecture_id:
        st.session_state.chat_history = []
        st.session_state.chat_lecture_id = lecture_id

    if st.button("🗑️ Clear conversation"):
        st.session_state.chat_history = []
        st.rerun()

    # Render existing history
    for msg in st.session_state.get("chat_history", []):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat input
    user_input = st.chat_input("Ask a question about this material...")
    if not user_input:
        return

    # Show user message immediately
    with st.chat_message("user"):
        st.markdown(user_input)

    # Retrieve relevant chunks and generate response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            chunks = retrieve(lecture_id, user_input)
            if not chunks:
                reply = "No indexed content found for this material. Please ask your trainer to re-upload it."
            else:
                context = build_context(chunks)
                history = st.session_state.get("chat_history", [])
                messages = _build_messages(history, context, user_input)
                reply = llm_chat(messages, system=SYSTEM_PROMPT)

        st.markdown(reply)

        # Show source chunks
        if chunks:
            with st.expander("📄 Source chunks"):
                for c in chunks:
                    meta = c.get("metadata", {})
                    label = f"Page {meta['page']}" if meta.get("source_type") == "pdf" else f"Chunk {meta.get('chunk_index', c['chunk_id'])}"
                    st.caption(f"**{label}:** {c['text']}")

    # Persist to history (store clean user message, not the context-injected one)
    st.session_state.chat_history.append({"role": "user", "content": user_input})
    st.session_state.chat_history.append({"role": "assistant", "content": reply})
