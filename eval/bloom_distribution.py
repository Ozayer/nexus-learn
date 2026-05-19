"""
Bloom's Taxonomy Distribution Chart — NexusLearn Thesis
========================================================
Queries the DB for all saved quiz questions, groups by Bloom's level,
and produces a bar chart showing the cognitive diversity of generated questions.

Usage:
    cd /path/to/nexus-learn
    python eval/bloom_distribution.py

Output:
    eval/results/bloom_distribution.png
    Terminal summary
"""

import sys
import os
import sqlite3

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import matplotlib.pyplot as plt

DB_PATH = "lecture_summaries.db"
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")

# Bloom's levels in cognitive order (low → high)
BLOOM_ORDER = ["remember", "understand", "apply", "analyze", "evaluate", "create"]
BLOOM_COLORS = ["#90CAF9", "#64B5F6", "#42A5F5", "#1E88E5", "#1565C0", "#0D47A1"]


def get_bloom_data():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT bloom_level, 
               SUM(is_correct) as correct,
               COUNT(*) as total
        FROM quiz_questions
        GROUP BY bloom_level
    """)
    rows = cursor.fetchall()
    conn.close()
    return {row[0].lower(): {"correct": row[1], "total": row[2]} for row in rows}


def run():
    print("\n" + "="*50)
    print("  Bloom's Taxonomy Distribution")
    print("="*50 + "\n")

    data = get_bloom_data()
    if not data:
        print("No quiz question data found. Take some quizzes first.")
        return

    # Build ordered lists — include all 6 levels, 0 if no data
    totals = [data.get(level, {}).get("total", 0) for level in BLOOM_ORDER]
    corrects = [data.get(level, {}).get("correct", 0) for level in BLOOM_ORDER]
    incorrects = [t - c for t, c in zip(totals, corrects)]

    print(f"{'Level':<12} {'Total':>6} {'Correct':>8} {'Incorrect':>10}")
    print("-" * 40)
    for level, total, correct, incorrect in zip(BLOOM_ORDER, totals, corrects, incorrects):
        print(f"{level.capitalize():<12} {total:>6} {correct:>8} {incorrect:>10}")
    print(f"\nTotal questions: {sum(totals)}")

    # --- Bar chart ---
    x = range(len(BLOOM_ORDER))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))
    bars_correct = ax.bar([i - width/2 for i in x], corrects, width,
                          label="Correct", color="#4CAF50")
    bars_incorrect = ax.bar([i + width/2 for i in x], incorrects, width,
                            label="Incorrect", color="#EF9A9A")

    # Value labels
    for bar in bars_correct:
        if bar.get_height() > 0:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    str(int(bar.get_height())), ha="center", va="bottom", fontsize=9)
    for bar in bars_incorrect:
        if bar.get_height() > 0:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    str(int(bar.get_height())), ha="center", va="bottom", fontsize=9)

    ax.set_xlabel("Bloom's Taxonomy Level (low → high cognitive complexity)")
    ax.set_ylabel("Number of Questions")
    ax.set_title("Quiz Question Distribution by Bloom's Taxonomy Level\nNexus Learn — Generated Question Cognitive Diversity")
    ax.set_xticks(list(x))
    ax.set_xticklabels([l.capitalize() for l in BLOOM_ORDER])
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()

    os.makedirs(RESULTS_DIR, exist_ok=True)
    chart_path = os.path.join(RESULTS_DIR, "bloom_distribution.png")
    plt.savefig(chart_path, dpi=150)
    plt.close()
    print(f"\nChart saved: {chart_path}")


if __name__ == "__main__":
    run()
