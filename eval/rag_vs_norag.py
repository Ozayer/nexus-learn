"""
RAG vs No-RAG Evaluation — NexusLearn Thesis
=============================================
Compares two generation pipelines on the same queries against the same material:

  RAG mode:    retrieve top-k chunks → build context → generate → score with NRS
  No-RAG mode: full PDF text dumped into prompt → generate → score with NRS

The only variable between the two pipelines is the context passed to the LLM.
The generation prompt, LLM model, and NRS scoring are identical in both cases,
ensuring a clean, defensible comparison.

Usage:
    cd /path/to/nexus-learn
    python eval/rag_vs_norag.py <lecture_id>

Output:
    eval/results/rag_vs_norag.csv   — per-query scores for both pipelines
    eval/results/rag_vs_norag.png   — bar chart comparing NRS scores
    Terminal summary table
"""

import sys
import os
import csv
import sqlite3

# Allow imports from project root
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import matplotlib.pyplot as plt
from llm import chat
from rag import retrieve, build_context
from pdf_extractor import extract_text_from_pdf
from relevance_check import (
    calculate_semantic_similarity,
    calculate_keyword_overlap,
    calculate_feedback_score,
    calculate_nrs,
)

DB_PATH = "lecture_summaries.db"
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")

# Fixed test queries — representative of real learner use cases
TEST_QUERIES = [
    "Summarize the main topics covered in this material",
    "What are the key concepts explained in this material?",
    "Give a conceptual example of the main idea",
    "What are the most important definitions in this material?",
    "Explain the core principles described in this material",
    "What problems or challenges does this material address?",
    "List the key steps or processes described in this material",
    "What conclusions or outcomes are presented in this material?",
    "How are the main concepts related to each other?",
    "What should a learner take away from this material?",
]

# Identical generation prompt for both pipelines — only context differs
GENERATION_PROMPT = "Based on the following course material, answer the question clearly and concisely.\n\nMaterial:\n{context}\n\nQuestion: {query}"
GENERATION_SYSTEM = "You are a study assistant. Answer using only the provided material."


def get_lecture(lecture_id: str) -> tuple:
    """Fetch lecture title and file path from DB."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT title, file_path FROM lectures WHERE id = ?", (lecture_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise ValueError(f"Lecture ID {lecture_id} not found in database.")
    return row[0], row[1]


def generate(context: str, query: str) -> str:
    """Generate a response given a context and query."""
    prompt = GENERATION_PROMPT.format(context=context, query=query)
    return chat([{"role": "user", "content": prompt}], system=GENERATION_SYSTEM)


def score(context: str, generated: str) -> dict:
    """Compute all three NRS components and the composite NRS."""
    s = calculate_semantic_similarity(context, generated)
    k = calculate_keyword_overlap(context, generated)
    l, _ = calculate_feedback_score(context, generated)
    nrs = calculate_nrs(s, k, l)
    return {"semantic": s, "keyword": k, "llm": l, "nrs": nrs}


def run(lecture_id: str):
    print(f"\n{'='*60}")
    print(f"  NexusLearn — RAG vs No-RAG Evaluation")
    print(f"  Lecture ID: {lecture_id}")
    print(f"{'='*60}\n")

    title, file_path = get_lecture(lecture_id)
    print(f"Material: {title}")
    print(f"File:     {file_path}\n")

    # Extract full PDF text for No-RAG pipeline
    print("Extracting full PDF text for No-RAG pipeline...")
    full_text = extract_text_from_pdf(file_path)
    # Truncate to ~8000 chars to avoid LLM context overflow while still being representative
    norag_context = full_text[:8000]
    print(f"Full text length: {len(full_text)} chars — using first {len(norag_context)} chars for No-RAG\n")

    rows = []

    for i, query in enumerate(TEST_QUERIES, 1):
        print(f"[{i}/{len(TEST_QUERIES)}] Query: {query}")

        # --- RAG pipeline ---
        chunks = retrieve(lecture_id, query)
        rag_context = build_context(chunks)
        rag_response = generate(rag_context, query)
        rag_scores = score(rag_context, rag_response)
        print(f"  RAG    NRS: {rag_scores['nrs']:.3f}  (S={rag_scores['semantic']:.3f}, K={rag_scores['keyword']:.3f}, L={rag_scores['llm']})")

        # --- No-RAG pipeline ---
        norag_response = generate(norag_context, query)
        norag_scores = score(norag_context, norag_response)
        print(f"  No-RAG NRS: {norag_scores['nrs']:.3f}  (S={norag_scores['semantic']:.3f}, K={norag_scores['keyword']:.3f}, L={norag_scores['llm']})")

        delta = round(rag_scores["nrs"] - norag_scores["nrs"], 3)
        print(f"  Δ NRS: {delta:+.3f}\n")

        rows.append({
            "query": query,
            "rag_nrs": rag_scores["nrs"],
            "rag_semantic": rag_scores["semantic"],
            "rag_keyword": rag_scores["keyword"],
            "rag_llm": rag_scores["llm"],
            "norag_nrs": norag_scores["nrs"],
            "norag_semantic": norag_scores["semantic"],
            "norag_keyword": norag_scores["keyword"],
            "norag_llm": norag_scores["llm"],
            "delta_nrs": delta,
        })

    # --- Summary ---
    avg_rag = round(sum(r["rag_nrs"] for r in rows) / len(rows), 3)
    avg_norag = round(sum(r["norag_nrs"] for r in rows) / len(rows), 3)
    avg_delta = round(avg_rag - avg_norag, 3)

    print(f"{'='*60}")
    print(f"  SUMMARY")
    print(f"  Average RAG NRS:    {avg_rag:.3f}")
    print(f"  Average No-RAG NRS: {avg_norag:.3f}")
    print(f"  Average Δ NRS:      {avg_delta:+.3f}")
    print(f"{'='*60}\n")

    # --- Save CSV ---
    os.makedirs(RESULTS_DIR, exist_ok=True)
    csv_path = os.path.join(RESULTS_DIR, "rag_vs_norag.csv")
    fieldnames = ["lecture_id", "lecture_title", "query", "rag_nrs", "rag_semantic", "rag_keyword", "rag_llm",
                  "norag_nrs", "norag_semantic", "norag_keyword", "norag_llm", "delta_nrs"]

    file_exists = os.path.isfile(csv_path)
    with open(csv_path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        for row in rows:
            writer.writerow({"lecture_id": lecture_id, "lecture_title": title, **row})
        writer.writerow({
            "lecture_id": lecture_id, "lecture_title": title,
            "query": "AVERAGE",
            "rag_nrs": avg_rag, "rag_semantic": "", "rag_keyword": "", "rag_llm": "",
            "norag_nrs": avg_norag, "norag_semantic": "", "norag_keyword": "", "norag_llm": "",
            "delta_nrs": avg_delta,
        })
    print(f"CSV saved (appended): {csv_path}")

    # --- Bar chart ---
    labels = [f"Q{i+1}" for i in range(len(rows))]
    rag_vals = [r["rag_nrs"] for r in rows]
    norag_vals = [r["norag_nrs"] for r in rows]

    x = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(12, 6))
    bars_rag = ax.bar([i - width/2 for i in x], rag_vals, width, label="RAG", color="#4CAF50")
    bars_norag = ax.bar([i + width/2 for i in x], norag_vals, width, label="No-RAG", color="#F44336")

    # Avg lines
    ax.axhline(avg_rag, color="#2E7D32", linestyle="--", linewidth=1.2, label=f"RAG avg ({avg_rag:.3f})")
    ax.axhline(avg_norag, color="#B71C1C", linestyle="--", linewidth=1.2, label=f"No-RAG avg ({avg_norag:.3f})")

    ax.set_xlabel("Query")
    ax.set_ylabel("NexusLearn Relevance Score (NRS)")
    ax.set_title(f"RAG vs No-RAG — NRS Comparison\n{title}")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    # Value labels on bars
    for bar in bars_rag:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8)
    for bar in bars_norag:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    chart_path = os.path.join(RESULTS_DIR, f"rag_vs_norag_lecture_{lecture_id}.png")
    plt.savefig(chart_path, dpi=150)
    plt.close()
    print(f"Chart saved: {chart_path}\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python eval/rag_vs_norag.py <lecture_id>")
        sys.exit(1)
    run(sys.argv[1])
