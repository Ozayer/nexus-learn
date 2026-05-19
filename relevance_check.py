import spacy
from sklearn.metrics.pairwise import cosine_similarity
from llm import embed, chat

nlp = spacy.load("en_core_web_sm")

# NexusLearn Relevance Score (NRS) weights — must sum to 1.0
# S (semantic similarity): 0.5 — highest weight, captures meaning via embeddings
# L (LLM score):           0.3 — holistic judgment, non-deterministic so not dominant
# K (keyword F1):          0.2 — surface signal, weakest method
WEIGHT_SEMANTIC = 0.5
WEIGHT_LLM = 0.3
WEIGHT_KEYWORD = 0.2


def extract_keywords(text):
    doc = nlp(text)
    return {token.text.lower() for token in doc if token.is_alpha and not token.is_stop}


def calculate_semantic_similarity(course_material, generated_content):
    try:
        course_emb = embed(course_material)
        generated_emb = embed(generated_content)
        return round(cosine_similarity([course_emb], [generated_emb])[0][0], 3)
    except Exception as e:
        print(f"Error calculating semantic similarity: {e}")
        return None


def calculate_keyword_overlap(course_material, generated_content):
    """
    F1-style keyword overlap — harmonic mean of precision and recall.
    Precision: how much of the generated content's keywords appear in the source.
    Recall: how much of the source keywords are covered by the generated content.
    More balanced than recall-only (overlap / course_keywords).
    """
    try:
        course_kw = extract_keywords(course_material)
        generated_kw = extract_keywords(generated_content)
        if not course_kw or not generated_kw:
            return 0.0
        overlap = course_kw.intersection(generated_kw)
        precision = len(overlap) / len(generated_kw)
        recall = len(overlap) / len(course_kw)
        if precision + recall == 0:
            return 0.0
        f1 = 2 * (precision * recall) / (precision + recall)
        return round(f1, 3)
    except Exception as e:
        print(f"Error calculating keyword overlap: {e}")
        return None


def calculate_feedback_score(course_material, generated_content):
    prompt = f"""You are an academic evaluator assessing whether generated educational content is grounded in the provided source material.

Evaluate the generated content against the source material on these criteria:
- Factual grounding: are the facts and concepts drawn from the source?
- Topic coverage: does it address the main topics present in the source?
- No hallucination: does it avoid introducing information not in the source?

Note: the generated content may be shorter or more condensed than the source — this is expected and should NOT reduce the score.

Source Material:
{course_material}

Generated Content:
{generated_content}

Respond in this exact format:
SCORE: <integer 0-10>
REASON: <one sentence>"""
    try:
        response = chat([{"role": "user", "content": prompt}],
                        system="You are an academic evaluator. Always respond in the exact format requested.")
        score = None
        for line in response.splitlines():
            if line.strip().startswith("SCORE:"):
                score = int(line.split(":")[1].strip())
                break
        return score, response
    except Exception as e:
        print(f"Error in feedback loop: {e}")
        return None, "Failed to get feedback."


def calculate_nrs(semantic: float, keyword: float, llm_score: float) -> float:
    """
    NexusLearn Relevance Score (NRS) — weighted composite of all three metrics.

    Formula: NRS = α·S + β·K + γ·(L/10)
      S = semantic similarity (0–1)     weight α = 0.5
      K = keyword F1 score (0–1)        weight β = 0.2
      L = LLM feedback score (0–10)     weight γ = 0.3  (normalized to 0–1)

    Returns a single score in [0, 1].
    """
    s = semantic or 0.0
    k = keyword or 0.0
    l_norm = (llm_score / 10.0) if llm_score is not None else 0.0
    nrs = WEIGHT_SEMANTIC * s + WEIGHT_KEYWORD * k + WEIGHT_LLM * l_norm
    return round(nrs, 3)
