import json
import streamlit as st
import pandas as pd
from db import get_lectures
from rag import retrieve, build_context
from llm import chat


def generate_flashcards(context: str) -> list[dict]:
    """Ask the LLM to generate flashcards from RAG-retrieved context."""
    prompt = f"""You are a study assistant. Based on the course material below, generate 8 flashcards.

Each flashcard must have:
- A short "term" (concept, keyword, or question — max 10 words)
- A clear "definition" (explanation or answer — 1-3 sentences)

Return ONLY a valid JSON array, no explanation, no markdown.

Format:
[
  {{"term": "...", "definition": "..."}}
]

Course Material:
{context}"""

    try:
        raw = chat(
            [{"role": "user", "content": prompt}],
            system="You are a flashcard generator. Return only valid JSON."
        )
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw.strip())
    except Exception as e:
        print(f"Flashcard generation error: {e}")
        return []


def flashcards():
    st.markdown("<h1 style='color: #4CAF50;'>Flashcards</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Study key concepts from your materials</h3>",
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
    selected_title = st.selectbox("Select a lecture:", lecture_data["Title"].tolist())
    selected_row = lecture_data.loc[lecture_data["Title"] == selected_title].iloc[0]
    lecture_id = str(selected_row["ID"])

    # Generate button
    if st.button("Generate Flashcards"):
        with st.spinner("Retrieving content and generating flashcards..."):
            chunks = retrieve(lecture_id, "key concepts terms definitions")
            if not chunks:
                st.error("No indexed content found. Please ask your trainer to re-upload the material.")
                return
            context = build_context(chunks)
            cards = generate_flashcards(context)

        if not cards:
            st.error("Failed to generate flashcards. Please try again.")
            return

        st.session_state.fc_cards = cards
        st.session_state.fc_index = 0
        st.session_state.fc_flipped = False
        st.session_state.fc_known = set()
        st.session_state.fc_review = set()
        st.session_state.fc_lecture = selected_title

    # ── Flashcard display ──────────────────────────────────────
    if not st.session_state.get("fc_cards"):
        return

    cards = st.session_state.fc_cards
    idx = st.session_state.fc_index
    flipped = st.session_state.fc_flipped
    total = len(cards)
    card = cards[idx]

    st.markdown("---")

    # Progress bar
    known_count = len(st.session_state.fc_known)
    review_count = len(st.session_state.fc_review)
    st.caption(f"Card {idx + 1} of {total}  ·  ✅ Known: {known_count}  ·  🔁 Review: {review_count}")
    st.progress((idx + 1) / total)

    # Card face
    if not flipped:
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #2E7D32, #43A047);
            border-radius: 16px;
            padding: 48px 32px;
            text-align: center;
            min-height: 180px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 16px 0;
        ">
            <div>
                <p style="color: #C8E6C9; font-size: 13px; margin-bottom: 8px;">TERM</p>
                <p style="color: white; font-size: 22px; font-weight: bold; margin: 0;">{card['term']}</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div style="
            background: linear-gradient(135deg, #1565C0, #1976D2);
            border-radius: 16px;
            padding: 48px 32px;
            text-align: center;
            min-height: 180px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 16px 0;
        ">
            <div>
                <p style="color: #BBDEFB; font-size: 13px; margin-bottom: 8px;">DEFINITION</p>
                <p style="color: white; font-size: 16px; margin: 0;">{card['definition']}</p>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Flip button
    col_flip, _, _ = st.columns([1, 2, 1])
    with col_flip:
        if st.button("🔄 Flip", use_container_width=True):
            st.session_state.fc_flipped = not st.session_state.fc_flipped
            st.rerun()

    # Known / Review buttons (only show when flipped)
    if flipped:
        col_k, col_r = st.columns(2)
        with col_k:
            if st.button("✅ I know this", use_container_width=True):
                st.session_state.fc_known.add(idx)
                st.session_state.fc_review.discard(idx)
                _advance(total)
        with col_r:
            if st.button("🔁 Need review", use_container_width=True):
                st.session_state.fc_review.add(idx)
                st.session_state.fc_known.discard(idx)
                _advance(total)

    # Prev / Next navigation
    col_prev, col_next = st.columns(2)
    with col_prev:
        if st.button("← Previous", disabled=(idx == 0), use_container_width=True):
            st.session_state.fc_index -= 1
            st.session_state.fc_flipped = False
            st.rerun()
    with col_next:
        if st.button("Next →", disabled=(idx == total - 1), use_container_width=True):
            st.session_state.fc_index += 1
            st.session_state.fc_flipped = False
            st.rerun()

    # ── Summary (shown when all cards reviewed) ────────────────
    reviewed = st.session_state.fc_known | st.session_state.fc_review
    if len(reviewed) == total:
        st.markdown("---")
        st.success(f"🎉 Session complete!  ✅ Known: {known_count}  ·  🔁 Need review: {review_count}")

        if st.session_state.fc_review:
            st.markdown("**Cards to review again:**")
            for i in sorted(st.session_state.fc_review):
                st.markdown(f"- **{cards[i]['term']}** — {cards[i]['definition']}")

        if st.button("🔄 Restart Session"):
            st.session_state.fc_index = 0
            st.session_state.fc_flipped = False
            st.session_state.fc_known = set()
            st.session_state.fc_review = set()
            st.rerun()


def _advance(total: int):
    """Move to next card after marking known/review."""
    if st.session_state.fc_index < total - 1:
        st.session_state.fc_index += 1
    st.session_state.fc_flipped = False
    st.rerun()
