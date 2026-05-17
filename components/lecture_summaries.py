import streamlit as st
import pandas as pd
from db import init_db, save_to_db, get_lectures, delete_from_db
from auth import has_role
from rag import index_document, delete_document
from ingest import extract_text, ALL_SUPPORTED, get_file_type
from pdf_extractor import extract_pages_from_pdf
import os

UPLOAD_DIR = "uploaded_pdfs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Strip the leading dot for Streamlit's type filter
ACCEPTED_TYPES = [ext.lstrip(".") for ext in ALL_SUPPORTED]


def lecture_summaries():
    init_db()
    st.markdown("<h1 style='color: #4CAF50;'>Lecture Materials</h1>", unsafe_allow_html=True)

    if has_role("trainer"):
        st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Upload Materials</h3>", unsafe_allow_html=True)
        st.caption(f"Supported formats: PDF, audio (mp3, wav, m4a), video (mp4, mov), plain text (txt, md)")

        uploaded_file = st.file_uploader("Upload material", type=ACCEPTED_TYPES)
        if uploaded_file is not None:
            file_path = os.path.join(UPLOAD_DIR, uploaded_file.name.replace(" ", "_"))
            with open(file_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            fmt = get_file_type(file_path)
            spinner_msg = {
                "pdf":   "Extracting and indexing PDF...",
                "audio": "Transcribing audio and indexing... (this may take a minute)",
                "video": "Extracting audio, transcribing, and indexing... (this may take a few minutes)",
                "text":  "Indexing text document...",
            }.get(fmt, "Processing and indexing...")

            with st.spinner(spinner_msg):
                try:
                    text = extract_text(file_path)
                    if text:
                        lecture_id = save_to_db(uploaded_file.name, file_path)
                        if fmt == "pdf":
                            pages = extract_pages_from_pdf(file_path)
                            index_document(str(lecture_id), pages=pages)
                        else:
                            index_document(str(lecture_id), text=text)
                        st.success(f"Uploaded and indexed successfully! ({fmt.upper()})")
                    else:
                        st.error("Could not extract text from this file.")
                except Exception as e:
                    st.error(f"Failed to process file: {e}")

    st.markdown("<h3 style='color: #362f2f; font-weight: bold;'>Uploaded Materials</h3>", unsafe_allow_html=True)
    lectures = get_lectures()
    if lectures:
        lecture_data = pd.DataFrame(lectures, columns=["ID", "Title", "Upload Date", "File Path"])
        for _, row in lecture_data.iterrows():
            col1, col2 = st.columns([4, 2])
            with col1:
                fmt = get_file_type(row["File Path"])
                fmt_badge = {"pdf": "📄", "audio": "🎵", "video": "🎬", "text": "📝"}.get(fmt, "📁")
                st.markdown(f"""
                    <div class="lecture-row">
                        <strong>{fmt_badge} {row["Title"]}</strong><br>
                        <small>Uploaded on: {row["Upload Date"]}</small>
                    </div>
                """, unsafe_allow_html=True)
            with col2:
                if has_role("trainer"):
                    if st.button("Delete", key=f"delete_{row['ID']}"):
                        delete_file(row["ID"], row["File Path"])
                else:
                    st.button("Delete", key=f"disabled_delete_{row['ID']}", disabled=True)
    else:
        st.write("No materials uploaded yet.")


def delete_file(lecture_id, file_path):
    if os.path.exists(file_path):
        os.remove(file_path)
    delete_from_db(lecture_id)
    delete_document(str(lecture_id))
    st.success("Material deleted successfully!")
