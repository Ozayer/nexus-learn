# Thesis Project Tracking Guide
## APUOPE-RE → Generalized LLM-Powered Training Assistant

---

## Project Overview

**Original Project:** APUOPE-RE — An LLM-powered teaching assistant specifically for a Requirements Engineering (RE) university course.

**Thesis Direction (Option 1 + Generalization):** Transform APUOPE-RE into a **domain-agnostic training assistant** using a RAG (Retrieval-Augmented Generation) pipeline, while exploring richer practice modes, multi-format material support, and quiz evaluation metrics.

**Thesis Title (Draft):** *"From Course-Specific to General-Purpose: A RAG-Based LLM Training Assistant with Structured Learning and Evaluation"*

---

## Current System Analysis

### Tech Stack
| Layer | Current |
|---|---|
| Frontend | Streamlit |
| Backend | Python (no framework) |
| Database | SQLite (`lecture_summaries.db`) |
| LLM | OpenAI API (gpt-4, gpt-4o, gpt-4o-mini) — 3 models used inconsistently |
| Embeddings | OpenAI `text-embedding-ada-002` |
| PDF Extraction | PyMuPDF + PyPDF2 |
| Relevance Check | spaCy (keyword overlap) + cosine similarity + LLM feedback |
| Auth | Custom session-state auth (plaintext passwords in SQLite) |
| File Storage | Local filesystem (`uploaded_pdfs/`) |

### Current Features
| Feature | Status | Notes |
|---|---|---|
| Teacher uploads PDF materials | ✅ Working | Only PDFs, local storage |
| Student views materials | ✅ Working | Read-only |
| Generate Summary / Conceptual Example / Find Contents | ✅ Working | Full PDF dumped into prompt — no chunking |
| Custom prompt on material | ✅ Working | Same issue — no RAG |
| Quiz generation (MCQ, T/F) | ✅ Working | Fragile JSON parsing, uses gpt-4 |
| Quiz evaluation + score saving | ✅ Working | Basic correct/incorrect only |
| Assignment generation + PDF download | ✅ Working | Uses lecture title only, not content |
| Student assignment submission | ✅ Working | PDF upload |
| Feedback (anonymous) | ✅ Working | No analysis |
| Dashboard | ⚠️ Dummy data | Not connected to real data |
| Progress tracking | ⚠️ Dummy data | Hardcoded RE topics |
| Relevance check | ✅ Working | Semantic similarity + keyword overlap + LLM score |
| Conversation memory | ❌ Missing | Single-turn only |
| RAG pipeline | ❌ Missing | Core thesis contribution |
| Multi-format material support | ❌ Missing | PDF only |

### Known Technical Debt (from Thesis Proposal)
- Entire PDF dumped into LLM prompt (no chunking → context overflow on large files)
- 3 different OpenAI models used inconsistently
- Old OpenAI SDK v0.28 (deprecated APIs)
- Fragile JSON parsing for quiz generation
- Assignment generation uses only lecture title, not actual content
- No conversation memory
- Passwords stored in plaintext in SQLite
- Dashboard and progress tracking use hardcoded dummy data

---

## Thesis Goals & Scope

### Core Thesis Contribution (Option 1 — RAG Pipeline)
Build a RAG pipeline to replace the current "dump full PDF into prompt" approach:
1. **Chunk** uploaded documents into smaller segments
2. **Embed** chunks using a local embedding model
3. **Store** embeddings in a local vector store (ChromaDB)
4. **Retrieve** relevant chunks at query time
5. **Generate** grounded responses using a local LLM

### Generalization Goal
Remove all RE-specific hardcoding and make the app work for **any training domain** (corporate training, medical education, legal training, language learning, etc.).

---

## Supervisor-Agreed Exploration Areas

| # | Topic | Priority | Feasibility | Notes |
|---|---|---|---|---|
| 1 | Generalize to any training domain | High | High | Remove RE-specific content, rename app |
| 2 | Let users choose practice mode (Quiz / Multimedia?) | Medium | Medium | Quiz is already there; multimedia TBD |
| 3 | Only trainer uploads materials (Speech/PDF/Legal Docs/Videos) | High | Medium | PDF ✅ already; Speech/Video = new work |
| 4 | Quiz generation referencing materials (RAG-grounded) | High | High | Core RAG contribution |
| 5 | Quiz evaluation metrics | High | High | Bloom's taxonomy, difficulty calibration, per-topic scoring |

---

## Recommended Local LLM

### Best Free Local LLM for This Project

**Recommendation: `Mistral 7B Instruct` or `LLaMA 3.1 8B Instruct`** via [Ollama](https://ollama.com/)

| Model | Params | VRAM Needed | Quality | License |
|---|---|---|---|---|
| **LLaMA 3.1 8B Instruct** | 8B | ~6GB (Q4) | ⭐⭐⭐⭐⭐ | Meta Llama 3 (free for research) |
| **Mistral 7B Instruct v0.3** | 7B | ~5GB (Q4) | ⭐⭐⭐⭐ | Apache 2.0 (fully open) |
| **Qwen2.5 14B Instruct** | 14B | ~10GB (Q4) | ⭐⭐⭐⭐⭐ | Apache 2.0 — best if GPU allows |
| **Phi-3.5 Mini Instruct** | 3.8B | ~3GB (Q4) | ⭐⭐⭐ | MIT — fallback for low-resource |

**Primary recommendation: LLaMA 3.1 8B** — best balance of quality, size, and license for a thesis.  
**If GPU has 10GB+ VRAM: Qwen2.5 14B** — noticeably better reasoning.

**For embeddings (local):** `nomic-embed-text` via Ollama — free, fast, 768-dim, works great with ChromaDB.

**How to run:**
```bash
# Install Ollama: https://ollama.com/
ollama pull llama3.1:8b
ollama pull nomic-embed-text
```

**Integration:** Use `langchain-ollama` or direct HTTP calls to `http://localhost:11434/api/generate`.

---

## Planned Architecture (Target State)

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
  Vector Store (ChromaDB — local)
        ↓
  ┌─────────────────────────────────────┐
  │         RAG Query Engine            │
  │  User Query → Retrieve top-k chunks │
  │  → Build prompt → Local LLM         │
  └─────────────────────────────────────┘
        ↓
  Response + Source References
```

---

## Work Breakdown & Progress Tracking

### Phase 0 — Cleanup & Refactor (Foundation)
| Task | Status | Notes |
|---|---|---|
| Upgrade OpenAI SDK from v0.28 to v1.x | ✅ Done | Replaced with openai>=1.0.0 |
| Consolidate to single LLM model | ✅ Done | Created llm.py — single entry point |
| Fix plaintext password storage (hash with bcrypt) | ✅ Done | bcrypt.hashpw / checkpw |
| Remove all RE-specific hardcoding (topics, labels) | ✅ Done | Roles renamed, RE labels removed |
| Rename app title from "APUOPE-RE" to generic name | ✅ Done | Nexus Learn |
| Fix fragile JSON quiz parsing | ✅ Done | Strips markdown fences before json.loads() |

### Phase 1 — Local LLM Integration
| Task | Status | Notes |
|---|---|---|
| Install and configure Ollama | ✅ Done | llama3.1:8b + nomic-embed-text pulled |
| Integrate LLaMA 3.1 8B (or Qwen2.5 14B) | ✅ Done | Primary via llm.py |
| Integrate nomic-embed-text for local embeddings | ✅ Done | llm.embed() via Ollama |
| Test basic generation (summary, examples) with local LLM | ✅ Done | All components use llm.chat() |
| Benchmark local vs OpenAI quality (for thesis) | ⬜ Todo | To do after RAG evaluation |

### Phase 2 — RAG Pipeline (Core Thesis)
| Task | Status | Notes |
|---|---|---|
| Add LangChain / LlamaIndex dependency | ✅ Done | langchain-text-splitters + chromadb |
| Implement document chunking (RecursiveTextSplitter) | ✅ Done | chunk=500, overlap=50 |
| Set up ChromaDB local vector store | ✅ Done | PersistentClient, cosine similarity |
| Embed and store chunks on material upload | ✅ Done | index_document() in rag.py |
| Implement retrieval at query time (top-k chunks) | ✅ Done | retrieve() top_k=5 |
| Replace full-PDF prompts with RAG-retrieved context | ✅ Done | conceptual_examples.py, quizzes.py |
| Add source chunk references to responses | ✅ Done | Expander shows page number (PDF) or chunk index (audio/video/text) in study and quiz pages |
| Evaluate RAG vs non-RAG (relevance scores) | ⬜ Todo | Thesis comparison |

### Phase 3 — Generalization
| Task | Status | Notes |
|---|---|---|
| Remove RE-specific content from dashboard/progress | ✅ Done | Real data from DB |
| Make progress tracking pull from real quiz data | ✅ Done | Groups by lecture + difficulty |
| Support any domain material (not just RE lectures) | ✅ Done | Domain-agnostic by design |
| Rename roles: "teacher" → "trainer", "student" → "learner" | ✅ Done | Applied across all files |
| Multi-domain material organization (tags/categories) | ❌ Deferred | Not critical for thesis scope |

### Phase 4 — Multi-Format Material Support (Exploratory)
| Task | Status | Feasibility | Notes |
|---|---|---|---|
| PDF upload | ✅ Done | — | Already working |
| Explore free local transcription tools | ✅ Done | — | faster-whisper selected over openai-whisper, Vosk, cloud APIs |
| Audio upload + transcription (faster-whisper) | ✅ Done | High | `faster-whisper` small model, fully local |
| Video upload + transcript extraction | ✅ Done | High | ffmpeg + faster-whisper |
| Plain text / .txt support | ✅ Done | Very High | Zero new dependencies |
| Web URL ingestion | ❌ Deferred | Medium | Out of thesis scope |

### Phase 5 — Practice Modes
| Task | Status | Notes |
|---|---|---|
| Quiz mode (RAG-grounded) | ✅ Done | Phase 2 |
| Flashcard mode | ✅ Done | Session-based, flip + known/review tracking |
| Open-ended Q&A / chat with material | ⬜ Todo | Conversational RAG |
| Fill-in-the-blank mode | ❌ Deferred | Out of thesis scope |

### Phase 6 — Quiz Evaluation Metrics (Thesis Contribution)
| Task | Status | Notes |
|---|---|---|
| Per-question difficulty tracking | ✅ Done | bloom_level + topic per question |
| Per-topic performance breakdown | ✅ Done | get_topic_performance() |
| Bloom's taxonomy level tagging for questions | ✅ Done | LLM assigns level at generation time |
| Learner weak-area identification | ✅ Done | Topics < 60% flagged in quiz page |
| Trainer dashboard with real analytics | ✅ Done | Bloom's chart + topic table |
| Quiz score trend over time (per learner) | ⬜ Todo | Future enhancement |

### Phase 7 — Evaluation & Thesis Writing
| Task | Status | Notes |
|---|---|---|
| Define evaluation metrics (RAGAS, relevance, accuracy) | ⬜ Todo | |
| Run before/after comparison (no-RAG vs RAG) | ⬜ Todo | Core thesis result — use eval/rag_vs_norag.py |
| Generate Bloom's level distribution chart | ⬜ Todo | Data already in DB — bar chart for thesis |
| Generate topic performance breakdown chart | ⬜ Todo | Data already in DB — per-learner weak areas |
| Generate multi-format processing comparison table | ⬜ Todo | PDF vs audio vs video — timing + accuracy |
| User study / UAT with real users | ⬜ Todo | Min 3-5 participants, 1-5 usefulness rating |
| Write thesis chapters | ⬜ Todo | |

### Phase 8 — Data Generation for Thesis

These are the concrete data artifacts needed for the PowerPoint and paper.

#### 8.1 RAG vs No-RAG Comparison (Headline Result)
- Run the same 10-15 queries against a test material, once with RAG and once with full-PDF dump
- Measure: semantic similarity score, keyword overlap score, LLM feedback score (all via `relevance_check.py`)
- Output: side-by-side table + bar chart (RAG wins on all three metrics)
- Script to build: `eval/rag_vs_norag.py`

#### 8.2 Bloom's Taxonomy Distribution (Quiz Quality)
- Query DB for all saved quiz questions and group by `bloom_level`
- Output: bar chart — e.g. "Remember: 12, Understand: 18, Apply: 9, Analyze: 6"
- Shows the system generates cognitively diverse questions, not just recall
- Script to build: `eval/bloom_distribution.py`

#### 8.3 Topic Performance Breakdown (Learner Analytics)
- Query DB for quiz results grouped by topic and difficulty
- Output: heatmap or grouped bar chart — topic vs avg score %
- Shows the system identifies weak areas per learner
- Script to build: `eval/topic_performance.py`

#### 8.4 Multi-Format Ingestion Table
- Upload one PDF, one audio file, one video file of similar content length
- Measure: ingestion time (seconds), chunk count, avg relevance score on a test query
- Output: 3-row comparison table (PDF / Audio / Video)
- Script to build: `eval/format_comparison.py`

#### 8.5 User Study (UAT)
- 3-5 participants: give them a material, ask them to study + take a quiz
- Collect: task completion time, quiz score, usefulness rating (1-5), open feedback
- Output: summary table + average satisfaction score
- Template to build: `eval/user_study_template.md`

#### Status
| Artifact | Status | Script |
|---|---|---|
| RAG vs No-RAG comparison | ⬜ Todo | `eval/rag_vs_norag.py` |
| Bloom's distribution chart | ⬜ Todo | `eval/bloom_distribution.py` |
| Topic performance chart | ⬜ Todo | `eval/topic_performance.py` |
| Multi-format ingestion table | ⬜ Todo | `eval/format_comparison.py` |
| User study results | ⬜ Todo | `eval/user_study_template.md` |

---

## Status Legend
| Symbol | Meaning |
|---|---|
| ✅ | Done |
| ⚠️ | Partial / needs improvement |
| ⬜ | Todo |
| 🔄 | In progress |
| ❌ | Blocked / not feasible |

---

## Key Decisions Log

| Date | Decision | Rationale |
|---|---|---|
| 2025 | Chose Option 1 (RAG) as thesis direction | Clear before/after comparison, measurable, solves real problems |
| 2025 | Generalize beyond RE domain | Broader thesis impact, more applicable |
| 2025 | Use local LLM (Ollama) | Budget-friendly, privacy, thesis novelty |
| 2025 | ChromaDB as vector store | Local, no infrastructure needed, easy Python integration |
| 2025 | Renamed project to Nexus Learn | Domain-agnostic name, clean break from RE-specific branding |
| 2025 | Moved repo to github.com/Ozayer/nexus-learn | Personal ownership, fresh history without leaked API keys |
| 2025 | faster-whisper over openai-whisper for transcription | Same accuracy, 4x faster on CPU, lower memory, fully local |
| 2025 | Whisper `small` model selected | Best accuracy/speed trade-off for CPU-only demo hardware |
| 2025 | ffmpeg for video audio extraction | Free, industry standard, no Python overhead |
| 2025 | Cloud transcription APIs rejected (OpenAI Whisper API, AssemblyAI) | Cost, privacy, no offline reproducibility |
| TBD | Adaptive difficulty | Could merge with Option 2 ideas |

---

## Open Questions / To Discuss with Supervisor

- [ ] Should we keep OpenAI as a fallback option alongside local LLM, or go fully local?
- [ ] What is the minimum viable set of practice modes for the thesis scope?
- [ ] Is audio/video transcription in scope or just exploratory mention in thesis?
- [ ] How many evaluation runs / user study participants are needed?
- [ ] Should "trainer" be able to create structured courses (ordered materials) or just upload freely?
- [ ] Do we need multi-tenancy (multiple trainers with separate material sets)?

---

## File Structure (Current)
```
/
├── app.py                    # Main Streamlit entry point
├── auth.py                   # Login/register/session logic
├── db.py                     # SQLite DB operations
├── llm.py                    # Unified LLM client (Ollama primary, OpenAI fallback)
├── rag.py                    # RAG engine (chunk, embed, store, retrieve)
├── quiz_handler.py           # Quiz generation + evaluation logic
├── pdf_extractor.py          # PDF text extraction (PyMuPDF)
├── relevance_check.py        # Semantic similarity + keyword overlap + LLM score
├── requirements.txt          # Dependencies
├── components/
│   ├── dashboard.py          # Dashboard (to be connected to real data)
│   ├── lecture_summaries.py  # Material upload/list (trainer only)
│   ├── conceptual_examples.py # Study page — RAG-grounded
│   ├── quizzes.py            # Quiz take + history — RAG-grounded
│   ├── assignment.py         # Assignment generate + submit
│   ├── feedback.py           # Anonymous feedback
│   └── progress_tracking.py  # Progress chart (to be connected to real data)
├── chroma_store/             # ChromaDB persistent vector store (gitignored)
├── uploaded_pdfs/            # Uploaded material files
├── THESIS_TRACKING.md        # This file
├── THESIS_DOCUMENTATION.md   # Living thesis narrative doc
└── Thesis_Proposal.pptx      # Original proposal slides
```

---

## Planned New Files / Modules
```
/
├── rag/
│   ├── chunker.py            # Document chunking logic
│   ├── embedder.py           # Embedding via local model
│   ├── vector_store.py       # ChromaDB interface
│   └── retriever.py          # Query → retrieve → prompt builder
├── llm/
│   ├── client.py             # Unified LLM client (Ollama / OpenAI fallback)
│   └── prompts.py            # Centralized prompt templates
├── ingest/
│   ├── pdf_ingest.py         # PDF → chunks → embed → store
│   ├── audio_ingest.py       # Audio → Whisper → chunks (exploratory)
│   └── video_ingest.py       # Video → Whisper → chunks (exploratory)
└── components/
    └── analytics.py          # Real trainer analytics dashboard
```

---

*Last updated: 2025*
