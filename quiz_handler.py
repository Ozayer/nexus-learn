import json
from llm import chat

BLOOM_LEVELS = ["remember", "understand", "apply", "analyze", "evaluate", "create"]


def generate_quiz(context, difficulty, num_questions=7):
    """
    Generate quiz questions grounded in RAG-retrieved context.
    Each question includes a bloom_level and topic tag.

    Args:
        context: Retrieved chunks from the RAG pipeline.
        difficulty: 'easy', 'medium', or 'hard'.

    Returns:
        tuple: (list of question dicts, dict of correct answers)
    """
    bloom_guidance = {
        "easy": "remember, understand",
        "medium": "apply, analyze",
        "hard": "evaluate, create"
    }

    question_spec = {
        "easy":   f"{num_questions - 2} MCQ single-answer (4 options each) and 2 True/False",
        "medium":  f"{num_questions - 3} MCQ single-answer (4 options each), 2 MCQ multiple-answer (4 options each), and 1 True/False",
        "hard":    f"{num_questions - 3} MCQ single-answer (4 options each), 2 MCQ multiple-answer (4 options each), and 1 True/False",
    }

    prompt = f"""You are a teaching assistant. Based on the course material below, generate a quiz.

Requirements:
- Difficulty: {difficulty}
- Generate exactly: {question_spec[difficulty]}
- MCQ questions MUST have exactly 4 distinct options — never use True/False as MCQ options
- True/False questions MUST have exactly 2 options: ["True", "False"]
- Tag each question with a bloom_level from: {bloom_guidance[difficulty]}
- Tag each question with a short topic (2-4 words) in lowercase derived from the material
- Return ONLY a valid JSON array, no explanation, no markdown.

Format:
[
  {{
    "question": "Question text",
    "type": "mcq_single | mcq_multiple | true_false",
    "options": ["Option1", "Option2", "Option3", "Option4"],
    "answer": "Correct answer or list of correct answers",
    "bloom_level": "remember | understand | apply | analyze | evaluate | create",
    "topic": "short topic label in lowercase"
  }}
]

Course Material:
{context}"""

    try:
        raw = chat([{"role": "user", "content": prompt}],
                   system="You are a quiz generator. Return only valid JSON.")

        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]

        quiz_questions = json.loads(raw.strip())

        # Normalize questions — ensure required fields always exist
        for q in quiz_questions:
            q.setdefault("bloom_level", "remember")
            q.setdefault("topic", "general")
            q["topic"] = q["topic"].strip().lower()
            # true_false questions sometimes come back without options
            if q.get("type") == "true_false" and not q.get("options"):
                q["options"] = ["True", "False"]
            # Fix misclassified type: if options exist and aren't just True/False, treat as mcq_single
            opts = q.get("options", [])
            true_false_values = {o.strip().lower() for o in opts}
            if q.get("type") == "true_false" and true_false_values != {"true", "false"}:
                q["type"] = "mcq_single"
            # Fix opposite: if type is mcq but options are only True/False, correct to true_false
            if q.get("type") in ("mcq_single", "mcq_multiple") and true_false_values == {"true", "false"}:
                q["type"] = "true_false"

        correct_answers = {idx: q["answer"] for idx, q in enumerate(quiz_questions)}
        return quiz_questions, correct_answers

    except json.JSONDecodeError as e:
        print(f"JSON parse error: {e}")
        return [], {}
    except Exception as e:
        print(f"Quiz generation error: {e}")
        return [], {}


def evaluate_quiz(submitted_answers, correct_answers):
    """
    Evaluate submitted answers against correct answers.

    Returns:
        tuple: (score, total, feedback dict)
    """
    score = 0
    feedback = {}

    for idx, correct in correct_answers.items():
        submitted = submitted_answers.get(idx)
        if isinstance(correct, list):
            if submitted and set(submitted) == set(correct):
                score += 1
                feedback[idx] = "Correct"
            else:
                feedback[idx] = f"Incorrect. Correct answers: {', '.join(correct)}"
        else:
            if submitted == correct:
                score += 1
                feedback[idx] = "Correct"
            else:
                feedback[idx] = f"Incorrect. Correct answer: {correct}"

    return score, len(correct_answers), feedback
