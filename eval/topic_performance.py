"""
Topic Performance Breakdown Chart — NexusLearn Thesis
======================================================
Queries the DB for quiz results grouped by topic and produces a horizontal
bar chart showing average learner score per topic, with weak areas highlighted.

Usage:
    cd /path/to/nexus-learn
    python eval/topic_performance.py

Output:
    eval/results/topic_performance.png
    Terminal summary
"""

import sys
import os
import sqlite3

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import matplotlib.pyplot as plt

DB_PATH = "lecture_summaries.db"
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
WEAK_THRESHOLD = 60.0  # matches the app's weak area threshold


def get_topic_data():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT topic, AVG(is_correct) * 100 as avg_score, COUNT(*) as total
        FROM quiz_questions
        GROUP BY topic
        ORDER BY avg_score ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def run():
    print("\n" + "="*50)
    print("  Topic Performance Breakdown")
    print("="*50 + "\n")

    rows = get_topic_data()
    if not rows:
        print("No quiz question data found. Take some quizzes first.")
        return

    topics = [r[0] for r in rows]
    scores = [round(r[1], 1) for r in rows]
    totals = [r[2] for r in rows]

    print(f"{'Topic':<35} {'Avg Score':>10} {'Questions':>10}")
    print("-" * 58)
    for topic, score, total in zip(topics, scores, totals):
        flag = " ⚠️" if score < WEAK_THRESHOLD else ""
        print(f"{topic:<35} {score:>9.1f}% {total:>10}{flag}")

    weak_count = sum(1 for s in scores if s < WEAK_THRESHOLD)
    print(f"\nTotal topics: {len(topics)}  |  Weak areas (< {WEAK_THRESHOLD}%): {weak_count}")

    # --- Horizontal bar chart ---
    colors = ["#EF5350" if s < WEAK_THRESHOLD else "#4CAF50" for s in scores]

    fig, ax = plt.subplots(figsize=(10, max(6, len(topics) * 0.5)))
    bars = ax.barh(topics, scores, color=colors)

    # Weak threshold line
    ax.axvline(WEAK_THRESHOLD, color="#B71C1C", linestyle="--",
               linewidth=1.2, label=f"Weak area threshold ({int(WEAK_THRESHOLD)}%)")

    # Value labels
    for bar, score in zip(bars, scores):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2,
                f"{score:.1f}%", va="center", fontsize=9)

    ax.set_xlabel("Average Score (%)")
    ax.set_title("Learner Performance by Topic\nNexus Learn — Weak Area Identification")
    ax.set_xlim(0, 115)
    ax.legend()
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    chart_path = os.path.join(RESULTS_DIR, "topic_performance.png")
    plt.savefig(chart_path, dpi=150)
    plt.close()
    print(f"Chart saved: {chart_path}")


if __name__ == "__main__":
    run()
