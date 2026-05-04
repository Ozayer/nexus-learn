import spacy
from sklearn.metrics.pairwise import cosine_similarity
from llm import embed, chat

nlp = spacy.load("en_core_web_sm")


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
    try:
        course_kw = extract_keywords(course_material)
        generated_kw = extract_keywords(generated_content)
        overlap = course_kw.intersection(generated_kw)
        return round(len(overlap) / len(course_kw), 3) if course_kw else 0.0
    except Exception as e:
        print(f"Error calculating keyword overlap: {e}")
        return None


def calculate_feedback_score(course_material, generated_content):
    prompt = f"""You are an evaluator. Compare the generated content with the course material.
Provide a relevance score from 0 (not relevant) to 10 (highly relevant), and explain why.

Course Material:
{course_material}

Generated Content:
{generated_content}"""
    try:
        response = chat([{"role": "user", "content": prompt}],
                        system="You are an evaluator who provides feedback on content relevance.")
        score = [int(s) for s in response.split() if s.isdigit()]
        return (score[0] if score else None), response
    except Exception as e:
        print(f"Error in feedback loop: {e}")
        return None, "Failed to get feedback."
