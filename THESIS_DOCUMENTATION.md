# Nexus Learn — Thesis Documentation
## From Course-Specific to General-Purpose: A RAG-Based LLM Training Assistant

> This document is a living record of the thesis implementation.
> It captures the problem, design decisions, technical rationale, and outcomes at each phase.
> Use this as the primary source when writing the thesis chapters or building the final presentation.

---

## 1. Problem Statement

Educational tools powered by LLMs often rely on dumping entire documents into a prompt — a brittle approach that breaks on large files, wastes tokens, and produces responses not grounded in specific content.

The original system (APUOPE-RE) suffered from exactly this: it was built for a single university course (Requirements Engineering), used the full PDF as context, had no retrieval mechanism, and was tightly coupled to RE-specific content.

**The thesis asks:** Can we transform a course-specific LLM assistant into a domain-agnostic training platform, grounded in uploaded materials via a RAG pipeline, that any trainer can use for any subject?

---

## 2. Original System (APUOPE-RE) — Baseline

| Aspect | State |
|---|---|
| Domain | Requirements Engineering course only |
| LLM | OpenAI API (gpt-4, gpt-4o, gpt-4o-mini) — 3 models used inconsistently |
| Embeddings | OpenAI `text-embedding-ada-002` |
| Context strategy | Full PDF dumped into prompt (no chunking) |
| PDF extraction | PyMuPDF + PyPDF2 |
| Auth | Plaintext passwords in SQLite |
| Dashboard | Hardcoded dummy data |
| RAG | None |
| Conversation memory | None |

**Key limitations identified:**
- Context overflow on large PDFs
- No retrieval — responses not grounded in specific content
- Hardcoded RE topics throughout the UI
- Fragile JSON parsing for quiz generation
- Deprecated OpenAI SDK (v0.28)
- No security baseline (plaintext passwords)

---

## 3. Thesis Goals

### Primary Contribution — RAG Pipeline
Replace the full-PDF-in-prompt approach with a proper Retrieval-Augmented Generation pipeline:
1. Chunk uploaded documents into smaller segments
2. Embed chunks using a local embedding model
3. Store embeddings in a local vector store (ChromaDB)
4. Retrieve relevant chunks at query time
5. Generate grounded responses using a local LLM

### Secondary Contribution — Generalization
Remove all RE-specific hardcoding and make the platform work for **any training domain** — corporate training, medical education, legal training, language learning, etc.

### Exploratory Areas (Supervisor-Agreed)
- Multi-format material support (audio/video via Whisper)
- Richer practice modes (flashcards, open Q&A, fill-in-the-blank)
- Quiz evaluation metrics (Bloom's taxonomy, per-topic scoring, difficulty calibration)

---

## 4. Target Architecture

```
User Upload (PDF / Audio / Video)
        ↓
  Document Processor
  ├── PDF → text (PyMuPDF)
  ├── Audio → text (Whisper local)        [exploratory]
  └── Video → transcript (Whisper local)  [exploratory]
        ↓
  Chunker (LangChain RecursiveTextSplitter)
        ↓
  Embedder (nomic-embed-text via Ollama)
        ↓
  Vector Store (ChromaDB — local, persistent)
        ↓
  ┌─────────────────────────────────────┐
  │         RAG Query Engine            │
  │  User Query → Retrieve top-k chunks │
  │  → Build prompt → Local LLM         │
  └─────────────────────────────────────┘
        ↓
  Response + Source References
```

**Why local LLM (Ollama)?**
- No API costs — important for a thesis with repeated testing
- Data stays local — no content sent to external APIs
- Reproducible — same model version across all experiments
- Demonstrates the system works without cloud dependency

**Why ChromaDB?**
- Lightweight, file-based, no server needed
- Native Python integration
- Persistent storage across sessions
- Well-suited for local/offline thesis demos

**Why nomic-embed-text?**
- Free, local, fast
- 768-dim embeddings — good quality for retrieval
- Runs via Ollama — same infrastructure as the LLM

---

## 5. Implementation Phases

### Phase 0 — Cleanup & Refactor
**Goal:** Establish a clean, secure, generalized foundation before adding new features.

**What we did:**
- [x] Upgraded OpenAI SDK from v0.28 to v1.x (`requirements.txt`)
- [x] Consolidated to a single LLM entry point — created `llm.py`
- [x] Fixed plaintext password storage → bcrypt hashing (`db.py`)
- [x] Renamed roles: `teacher` → `trainer`, `student` → `learner` across `db.py`, `auth.py`, `app.py`, `lecture_summaries.py`, `quizzes.py`
- [x] Fixed fragile JSON quiz parsing — strips markdown code fences before `json.loads()` (`quiz_handler.py`)
- [x] Migrated all `openai.ChatCompletion.create()` calls to `llm.chat()` (`conceptual_examples.py`, `quiz_handler.py`, `relevance_check.py`)
- [x] Migrated embeddings to `llm.embed()` — uses `nomic-embed-text` locally, falls back to OpenAI `text-embedding-ada-002`

**Key decisions:**
- Used `bcrypt.hashpw` / `bcrypt.checkpw` — industry standard, no custom crypto. Existing plaintext accounts in the DB must be re-registered.
- Created `llm.py` as the single LLM abstraction layer — all components import from here, zero direct `openai` imports remain in components.
- `llm.py` checks Ollama availability via a lightweight `/api/tags` ping before every call — if Ollama is down, silently falls back to OpenAI without crashing the app.
- Kept OpenAI as fallback intentionally — useful during development when Ollama is not running, and for thesis benchmarking (local vs cloud quality comparison).
- Model and URL are configurable via `.env` (`OLLAMA_MODEL`, `OLLAMA_BASE_URL`, `OPENAI_MODEL`) — no hardcoded model names in components.
- Role rename applied at DB schema level, auth, UI, and all role checks simultaneously to avoid inconsistency.

**Outcome:**
- App no longer requires an OpenAI API key to run — fully functional with Ollama locally.
- Single place to swap LLM model: set `OLLAMA_MODEL` in `.env`.
- Quiz JSON parsing is now resilient to LLM responses wrapped in markdown code fences.
- Passwords are hashed at rest — security baseline established.

---

### Phase 1 — Local LLM Integration
**Goal:** Replace OpenAI API calls with a fully local LLM stack via Ollama.

**What we did:**
- [x] Integrated LLaMA 3.1 8B as primary LLM via Ollama (`llm.py`)
- [x] Integrated `nomic-embed-text` for local embeddings (`llm.py`)
- [x] OpenAI kept as silent fallback — app works with or without Ollama running
- [ ] Benchmark local vs OpenAI quality *(to do — after RAG is in place)*

**Key decisions:**
- LLaMA 3.1 8B chosen over Mistral 7B for better instruction-following quality at similar resource cost.
- `nomic-embed-text` chosen for embeddings — runs via the same Ollama stack, no extra infrastructure.
- Fallback to OpenAI is transparent to all components — they call `llm.chat()` and never know which backend responded.

**Outcome:**
- All generation and embedding now runs locally by default.
- No API key required for normal operation.
- Benchmark results to be recorded once RAG pipeline is in place for a fair comparison.

---

### Phase 2 — RAG Pipeline (Core Thesis Contribution)
**Goal:** Replace full-PDF prompts with a proper retrieval-augmented generation pipeline.

**What we did:**
- [x] Added `langchain-text-splitters` and `chromadb` dependencies
- [x] Created `rag.py` — full RAG engine (chunk → embed → store → retrieve)
- [x] `index_document()` — chunks PDF text with `RecursiveCharacterTextSplitter`, embeds with `nomic-embed-text`, stores in ChromaDB on upload
- [x] `retrieve()` — embeds query, fetches top-k most relevant chunks at query time
- [x] `delete_document()` — removes ChromaDB collection when a lecture is deleted
- [x] `save_to_db()` now returns the new lecture ID so it can be passed to `index_document()`
- [x] `lecture_summaries.py` — triggers `index_document()` on upload, `delete_document()` on delete
- [x] `conceptual_examples.py` — all generation (summary, example, find contents, custom Q&A) now uses RAG-retrieved chunks instead of full PDF
- [x] `quiz_handler.py` — accepts pre-retrieved context instead of full PDF content
- [x] `quizzes.py` — retrieves RAG context before generating quiz, uses DB lecture list instead of filesystem scan
- [ ] Evaluate RAG vs non-RAG using relevance scores *(to do — after testing)*

**Key decisions:**
- `RecursiveCharacterTextSplitter` with `chunk_size=500`, `chunk_overlap=50` — small enough to stay within LLM context, overlap preserves sentence continuity across chunk boundaries
- ChromaDB `PersistentClient` with cosine similarity space — persists vectors to `./chroma_store` across app restarts
- One ChromaDB collection per lecture (`lecture_{id}`) — isolates retrieval per document, avoids cross-lecture contamination
- `top_k=5` chunks retrieved per query — enough context without overwhelming the prompt
- All RAG parameters (`CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K`, `CHROMA_DIR`) configurable via `.env` — easy to tune for thesis experiments
- Query strings for fixed buttons (summary, example, find contents) use descriptive keywords to guide retrieval toward relevant chunks

**Outcome:**
- App no longer dumps full PDFs into prompts — only the most relevant chunks are sent to the LLM
- Responses are now grounded in specific retrieved content with source traceability
- Large PDFs no longer risk context overflow
- RAG vs non-RAG comparison to be documented once test materials are uploaded

---

### Phase 3 — Generalization
**Goal:** Make the platform domain-agnostic — usable for any training subject.

**What we did:**
- [x] Removed RE-specific hardcoded topics from `progress_tracking.py` — now reads real quiz results from DB
- [x] Removed hardcoded dummy data from `dashboard.py` — now shows real stats (materials, quiz attempts, avg score, assignments, feedback count)
- [x] Dashboard is role-aware: learners see their own progress, trainers see platform-wide overview
- [x] `assignment.py` — replaced `openai.ChatCompletion.create()` with `llm.chat()`, assignment generation now RAG-grounded
- [x] `feedback.py` — fixed `student`/`teacher` role checks to `learner`/`trainer`
- [x] `assignment.py` — fixed `student`/`teacher` role checks to `learner`/`trainer`
- [ ] Multi-domain material organization (tags/categories) — deferred, not critical for thesis scope

**Key decisions:**
- Dashboard pulls live data from SQLite on every render — no caching needed at this scale
- Progress tracking groups quiz results by lecture and difficulty — gives a meaningful per-topic breakdown without needing extra DB tables
- Assignment generation now uses RAG context (same as study/quiz) — consistent grounding across all features
- Tags/categories deferred — the app is already domain-agnostic by design; categories add UI complexity without thesis value

**Outcome:**
- Dashboard and progress tracking now reflect real learner activity
- No RE-specific content remains anywhere in the UI
- All four main features (study, quiz, assignment, feedback) use consistent `learner`/`trainer` roles
- Assignment generation is RAG-grounded, not just title-based

---

### Phase 4 — Multi-Format Material Support *(Exploratory)*
**Goal:** Accept more than just PDFs — audio, video, and plain text — feeding all formats into the same RAG pipeline.

#### 4.1 Exploration & Tool Selection

Before implementing, we explored what is available **completely free and locally runnable** — no cloud APIs, no costs, reproducible for thesis evaluation.

**The core question:** How do we convert audio and video into text that can be chunked and embedded into ChromaDB, the same way PDFs are?

**Tools evaluated:**

| Tool | What it does | Cost | Local? | Notes |
|---|---|---|---|---|
| `openai-whisper` | Speech-to-text transcription | Free | ✅ Yes | Original OpenAI Whisper, runs fully offline |
| `faster-whisper` | Same as above, 4x faster | Free | ✅ Yes | Uses CTranslate2 backend, lower memory usage |
| `ffmpeg` | Extracts audio track from video files | Free | ✅ Yes | Industry standard, installable via Homebrew |
| OpenAI Whisper API | Cloud transcription | Paid per minute | ❌ No | Rejected — cost, privacy, no offline use |
| AssemblyAI / Deepgram | Cloud transcription APIs | Paid | ❌ No | Rejected — same reasons |
| Vosk | Offline speech recognition | Free | ✅ Yes | Lower accuracy than Whisper, less maintained |

**Why `faster-whisper` over `openai-whisper`:**
- Identical model weights and accuracy — same underlying Whisper models from OpenAI
- 4x faster inference on CPU due to CTranslate2 quantization
- Lower peak memory usage — important for running alongside the LLM
- Actively maintained, same API surface
- For a thesis demo environment (CPU-only MacBook), speed matters

**Why `ffmpeg` for video:**
- Video files (`.mp4`, `.mov`) contain an audio track that Whisper cannot read directly
- `ffmpeg` extracts the audio stream to a `.wav` file in one command
- Free, open source, installable via `brew install ffmpeg`
- No Python dependency — called as a subprocess

**Whisper model size trade-offs:**

| Model | Size | Speed (CPU) | Accuracy | Chosen? |
|---|---|---|---|---|
| `tiny` | 75 MB | Very fast | Basic | No — too inaccurate for academic content |
| `base` | 145 MB | Fast | Decent | Fallback option |
| `small` | 465 MB | Medium | Good | ✅ **Selected** — best balance for thesis demo |
| `medium` | 1.5 GB | Slow | Very good | Too slow for interactive demo |
| `large` | 3 GB | Very slow | Best | Impractical on CPU |

**Decision: `small` model** — good enough accuracy for lecture-style speech, runs in reasonable time on a MacBook CPU, small enough to not conflict with the LLM running in parallel via Ollama.

**Plain text support:**
- Requires zero new dependencies — just read the file and pass the text to the existing RAG pipeline
- Covers `.txt`, legal documents, markdown notes, transcripts
- Highest feasibility, lowest effort

**Pipeline for all formats (unified):**
```
PDF (.pdf)          → PyMuPDF → text
Audio (.mp3/.wav)   → faster-whisper → transcript text
Video (.mp4/.mov)   → ffmpeg (extract audio) → faster-whisper → transcript text
Plain text (.txt)   → read directly → text
                              ↓
                    Same RAG pipeline (chunk → embed → ChromaDB)
```

This is architecturally clean — the ingest layer produces text regardless of format, and everything downstream (chunking, embedding, retrieval) is unchanged.

**What we did:**
- [x] Explored and documented all available free local transcription tools
- [x] Selected `faster-whisper` (small model) + `ffmpeg` for audio/video
- [x] Created `ingest.py` — unified format handler (PDF / audio / video / text)
- [x] Updated `lecture_summaries.py` to accept all formats with format badges in UI
- [x] Whisper model lazy-loaded — only downloaded on first audio/video upload
- [x] `ffmpeg` extracts audio from video to a temp `.wav` file, cleaned up after transcription
- [x] Plain text (`.txt`, `.md`) supported at zero extra cost
- [x] All formats feed into the same `rag.index_document()` call — no changes to RAG pipeline needed

**Key decisions:**
- `faster-whisper` chosen over `openai-whisper` — same accuracy, 4x faster on CPU, lower memory
- `small` Whisper model chosen — best accuracy/speed trade-off for a thesis demo on CPU hardware
- `ffmpeg` for video audio extraction — industry standard, free, no Python overhead
- Plain text support added at zero cost — just a file read
- All formats feed into the existing RAG pipeline unchanged — no new chunking or embedding logic needed
- Cloud transcription APIs (OpenAI Whisper API, AssemblyAI) explicitly rejected — cost, privacy, and reproducibility concerns

**Outcome:**
- Trainers can now upload PDFs, audio recordings, video lectures, and plain text documents
- All formats are transcribed/extracted locally — no cloud API calls
- The RAG pipeline is unchanged — ingest layer abstracts format differences
- UI shows format badges (📄 PDF, 🎵 Audio, 🎬 Video, 📝 Text) for uploaded materials
- Whisper model is lazy-loaded — no startup cost unless audio/video is actually uploaded

---

### Phase 5 — Practice Modes *(Exploratory)*
**Goal:** Expand beyond quiz — add more ways for learners to engage with material.

**What we did:**
- [x] Flashcard mode — RAG-grounded, flip interaction, known/review tracking, session summary
- [ ] Open-ended Q&A / chat with material — conversational RAG *(next)*
- [ ] Fill-in-the-blank mode *(future)*

**Key decisions:**
- Flashcards are session-based (not persisted to DB) — generated on demand from RAG context, no extra tables needed
- LLM generates 8 cards per session — enough to be useful without overwhelming
- Known/review tracking is in-session only — learner sees a summary at the end with cards to revisit
- Card UI uses colour coding: green for term (front), blue for definition (back)
- Auto-advances to next card after marking known or review — keeps the flow moving

**Outcome:**
- Learners can now study key concepts in a flashcard format grounded in uploaded materials
- Session summary shows which cards need revisiting
- Adds a third distinct learning mode alongside Study and Quiz

---

### Phase 6 — Quiz Evaluation Metrics *(Thesis Contribution)*
**Goal:** Go beyond correct/incorrect — add structured evaluation aligned with learning theory.

**What we did:**
- [x] Bloom's taxonomy level tagging per question — LLM assigns `bloom_level` to each generated question
- [x] Topic tagging per question — LLM assigns a short `topic` label derived from the material
- [x] New `quiz_questions` DB table — stores per-question results (bloom_level, topic, is_correct)
- [x] `save_quiz_questions()` — called on quiz submit, persists every question's outcome
- [x] `get_bloom_distribution()` — returns correct/incorrect counts per Bloom's level
- [x] `get_topic_performance()` — returns avg score per topic, filterable by learner
- [x] Trainer dashboard — Bloom's distribution bar chart + per-topic performance table
- [x] Learner quiz page — weak area identification (topics scoring below 60%)
- [ ] Difficulty calibration: compare assigned difficulty vs actual performance *(future)*

**Key decisions:**
- Bloom's levels mapped to difficulty: easy → remember/understand, medium → apply/analyze, hard → evaluate/create. This gives a natural alignment between quiz difficulty and cognitive depth.
- LLM assigns both `bloom_level` and `topic` in the same generation call — no extra API call needed
- `setdefault()` guards ensure missing fields never crash the app if the LLM omits them
- Weak area threshold set at 60% — a common academic pass threshold, easy to adjust
- `quiz_questions` table uses a FK to `quiz_results` for traceability, but queries work independently for analytics

**Outcome:**
- Every quiz attempt now produces granular per-question data
- Trainers can see which Bloom's levels learners struggle with across all materials
- Learners see their own weak topics immediately after taking a quiz
- Data is ready for thesis evaluation — can compare Bloom's distribution across difficulty levels

---

## 6. Key Design Decisions Log

> Use this section to record important decisions as they happen, with rationale.
> This is the most valuable section for thesis writing — reviewers always ask "why did you choose X over Y?"

| # | Decision | Alternatives Considered | Rationale | Phase |
|---|---|---|---|---|
| 1 | Use Ollama for local LLM | OpenAI API, HuggingFace Transformers | No cost, reproducible, offline-capable | Phase 1 |
| 2 | Use ChromaDB for vector store | FAISS, Pinecone, Weaviate | Lightweight, file-based, no server, easy Python integration | Phase 2 |
| 3 | Use nomic-embed-text for embeddings | OpenAI ada-002, sentence-transformers | Free, local, runs via same Ollama stack | Phase 2 |
| 5 | bcrypt for password hashing | plaintext, SHA-256, MD5 | Industry standard, built-in salt, resistant to rainbow table attacks | Phase 0 |
| 6 | Single `llm.py` abstraction layer | Direct openai calls per file | One place to swap models, add fallback logic, or add caching later | Phase 0/1 |
| 7 | Ollama availability ping before each call | Config flag, env variable | Runtime detection — app works regardless of whether Ollama is running | Phase 1 |
| 8 | `faster-whisper` over `openai-whisper` | openai-whisper, Vosk, cloud APIs (AssemblyAI, Deepgram) | Same accuracy, 4x faster on CPU, lower memory, fully local | Phase 4 |
| 9 | Whisper `small` model | tiny, base, medium, large | Best accuracy/speed trade-off for CPU-only thesis demo hardware | Phase 4 |
| 10 | `ffmpeg` for video audio extraction | moviepy, pydub | Industry standard, zero Python overhead, free, one-command extraction | Phase 4 |
| 11 | All formats feed into same RAG pipeline | Separate pipelines per format | Architecturally clean — ingest layer produces text, everything downstream unchanged | Phase 4 |

---

## 7. Evaluation Strategy

### RAG vs Non-RAG Comparison (Phase 2)
- Generate responses with and without RAG on the same queries
- Score using existing relevance check (semantic similarity + keyword overlap)
- Document score distributions and qualitative differences

### Quiz Quality Metrics (Phase 6)
- Bloom's taxonomy level distribution across generated questions
- Per-topic accuracy rates from learner quiz attempts
- Difficulty calibration: compare assigned difficulty vs actual learner performance

---

## 8. Limitations & Future Work

> *(Fill in as the project progresses)*

---

## 9. References & Tools

| Tool / Library | Purpose | Version |
|---|---|---|
| Streamlit | Frontend UI | latest |
| SQLite | Relational database | built-in |
| ChromaDB | Vector store | latest |
| LangChain | Chunking, RAG orchestration | latest |
| Ollama | Local LLM runtime | latest |
| LLaMA 3.1 8B | Primary LLM | 3.1 |
| nomic-embed-text | Local embeddings | via Ollama |
| PyMuPDF | PDF text extraction | latest |
| bcrypt | Password hashing | latest |
| openai-whisper | Audio/video transcription | latest (exploratory) |

---

*Last updated: Phase 5 (flashcards) complete — RAG-grounded flashcard mode with flip, known/review tracking*
