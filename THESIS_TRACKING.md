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
| Upgrade OpenAI SDK from v0.28 to v1.x | ⬜ Todo | Or replace with local LLM entirely |
| Consolidate to single LLM model | ⬜ Todo | |
| Fix plaintext password storage (hash with bcrypt) | ⬜ Todo | Security baseline |
| Remove all RE-specific hardcoding (topics, labels) | ⬜ Todo | Generalization |
| Rename app title from "APUOPE-RE" to generic name | ⬜ Todo | |
| Fix fragile JSON quiz parsing | ⬜ Todo | Use structured output / JSON mode |

### Phase 1 — Local LLM Integration
| Task | Status | Notes |
|---|---|---|
| Install and configure Ollama | ⬜ Todo | |
| Integrate LLaMA 3.1 8B (or Qwen2.5 14B) | ⬜ Todo | Replace OpenAI calls |
| Integrate nomic-embed-text for local embeddings | ⬜ Todo | Replace OpenAI embeddings |
| Test basic generation (summary, examples) with local LLM | ⬜ Todo | |
| Benchmark local vs OpenAI quality (for thesis) | ⬜ Todo | Document results |

### Phase 2 — RAG Pipeline (Core Thesis)
| Task | Status | Notes |
|---|---|---|
| Add LangChain / LlamaIndex dependency | ⬜ Todo | |
| Implement document chunking (RecursiveTextSplitter) | ⬜ Todo | |
| Set up ChromaDB local vector store | ⬜ Todo | |
| Embed and store chunks on material upload | ⬜ Todo | |
| Implement retrieval at query time (top-k chunks) | ⬜ Todo | |
| Replace full-PDF prompts with RAG-retrieved context | ⬜ Todo | |
| Add source chunk references to responses | ⬜ Todo | Grounding / transparency |
| Evaluate RAG vs non-RAG (relevance scores) | ⬜ Todo | Thesis comparison |

### Phase 3 — Generalization
| Task | Status | Notes |
|---|---|---|
| Remove RE-specific content from dashboard/progress | ⬜ Todo | |
| Make progress tracking pull from real quiz data | ⬜ Todo | |
| Support any domain material (not just RE lectures) | ⬜ Todo | |
| Rename roles: "teacher" → "trainer", "student" → "learner" (optional) | ⬜ Todo | |
| Multi-domain material organization (tags/categories) | ⬜ Todo | |

### Phase 4 — Multi-Format Material Support (Exploratory)
| Task | Status | Feasibility | Notes |
|---|---|---|---|
| PDF upload | ✅ Done | — | Already working |
| Audio upload + transcription (Whisper) | ⬜ Todo | Medium | `openai-whisper` local model |
| Video upload + transcript extraction | ⬜ Todo | Low-Medium | ffmpeg + Whisper |
| Legal document / plain text support | ⬜ Todo | High | Easy extension |
| Web URL ingestion | ⬜ Todo | Medium | LangChain WebLoader |

### Phase 5 — Practice Modes
| Task | Status | Notes |
|---|---|---|
| Quiz mode (existing, to be RAG-grounded) | ⚠️ Partial | Needs RAG grounding |
| Flashcard mode | ⬜ Todo | Exploratory |
| Open-ended Q&A mode (chat with material) | ⬜ Todo | Conversational RAG |
| Fill-in-the-blank mode | ⬜ Todo | Exploratory |

### Phase 6 — Quiz Evaluation Metrics (Thesis Contribution)
| Task | Status | Notes |
|---|---|---|
| Per-question difficulty tracking | ⬜ Todo | |
| Per-topic performance breakdown | ⬜ Todo | |
| Bloom's taxonomy level tagging for questions | ⬜ Todo | |
| Student weak-area identification | ⬜ Todo | |
| Trainer dashboard with real analytics | ⬜ Todo | Replace dummy data |
| Quiz score trend over time (per learner) | ⬜ Todo | |

### Phase 7 — Evaluation & Thesis Writing
| Task | Status | Notes |
|---|---|---|
| Define evaluation metrics (RAGAS, relevance, accuracy) | ⬜ Todo | |
| Run before/after comparison (no-RAG vs RAG) | ⬜ Todo | Core thesis result |
| User study / UAT with real users | ⬜ Todo | |
| Write thesis chapters | ⬜ Todo | |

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
| TBD | Audio/Video support | Exploratory — include if time permits |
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
├── chatbot.py                # Standalone chatbot page (unused in main app)
├── quiz_handler.py           # Quiz generation + evaluation logic
├── pdf_extractor.py          # PDF text extraction (PyMuPDF)
├── file_storage.py           # File save utility
├── relevance_check.py        # Semantic similarity + keyword overlap + LLM score
├── requirements.txt          # Dependencies
├── components/
│   ├── dashboard.py          # Dashboard (dummy data)
│   ├── lecture_summaries.py  # Material upload/list (teacher)
│   ├── conceptual_examples.py # Study page (summary, examples, custom prompt)
│   ├── quizzes.py            # Quiz take + history
│   ├── assignment.py         # Assignment generate + submit
│   ├── feedback.py           # Anonymous feedback
│   └── progress_tracking.py  # Progress chart (dummy data)
├── tests/                    # Pytest test suite
├── uploaded_pdfs/            # Uploaded material files
├── THESIS_TRACKING.md        # This file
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
