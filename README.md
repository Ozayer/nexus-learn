# Nexus Learn

A generalized LLM-powered training assistant that lets trainers upload learning materials and learners study, practice, and get assessed — all grounded in the uploaded content via a RAG (Retrieval-Augmented Generation) pipeline.

> Thesis project — evolved from APUOPE-RE (a Requirements Engineering course assistant) into a domain-agnostic training platform.

---

## Features

- **Trainer** uploads materials (PDF) — students cannot upload or delete
- **Study mode** — generate summaries, conceptual examples, and key contents from any material
- **Quiz mode** — auto-generated quizzes (MCQ, True/False) grounded in uploaded material
- **Assignment mode** — generate and submit conceptual assignments
- **Feedback** — anonymous learner feedback visible to trainers
- **Relevance check** — semantic similarity + keyword overlap scoring on generated content

---

## Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Roles

| Role | Capabilities |
|---|---|
| Trainer | Upload/delete materials, view quiz results, view assignments, view feedback |
| Learner | Study materials, take quizzes, submit assignments, submit feedback |

---

## Tech Stack

- **Frontend:** Streamlit
- **Database:** SQLite
- **LLM:** Local (Ollama / LLaMA 3.1) — OpenAI fallback
- **Vector Store:** ChromaDB (RAG pipeline)
- **Embeddings:** nomic-embed-text (local)
- **PDF Extraction:** PyMuPDF

---

## Thesis

This project is the implementation artifact for a Master's thesis exploring RAG-based educational content generation, structured quiz evaluation, and multi-format material ingestion.

See [`THESIS_TRACKING.md`](./THESIS_TRACKING.md) for full progress tracking.
