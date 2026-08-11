"""
ai_engine.py
------------
The "AI" layer of AI Study Buddy.

This ships with a lightweight, dependency-free rule-based engine so the
project runs fully offline out of the box (no API key required) — good for
demos, grading, and portfolios. It's intentionally isolated behind a small
function-based interface (`generate_flashcards_from_text`,
`build_quiz_questions`) so it can be swapped for a real LLM call later
without touching views.py.

To upgrade to a real LLM (e.g. the Anthropic API):
    1. `pip install anthropic` and set ANTHROPIC_API_KEY in your environment.
    2. Replace the body of `generate_flashcards_from_text` with a prompt
       that asks the model to return JSON: [{"question": ..., "answer": ...}, ...]
    3. Everything downstream (models, views, templates) stays the same.
"""
import random
import re

STOPWORDS = {
    'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being',
    'and', 'or', 'but', 'if', 'then', 'so', 'because', 'of', 'to', 'in',
    'on', 'for', 'with', 'as', 'by', 'at', 'from', 'that', 'this', 'these',
    'those', 'it', 'its', 'into', 'than', 'which', 'who', 'whom', 'their',
    'there', 'also', 'can', 'will', 'may', 'not', 'such', 'used', 'use',
    'when', 'where', 'while', 'about', 'you', 'your', 'has', 'have', 'had',
}


def _split_sentences(text):
    text = re.sub(r'\s+', ' ', text.strip())
    # split on sentence-ending punctuation, keep reasonably long sentences
    raw = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in raw if len(s.strip().split()) >= 4]


def _key_terms(sentence):
    """Pick candidate 'important' words to quiz on: capitalized words,
    numbers, or the longest non-stopword tokens."""
    words = re.findall(r"[A-Za-z][A-Za-z\-']+|\d+(?:\.\d+)?%?", sentence)
    candidates = []
    for w in words:
        clean = w.strip('.,;:')
        if not clean:
            continue
        if clean[0].isupper() and clean.lower() not in STOPWORDS and len(clean) > 2:
            candidates.append(clean)
        elif clean.isdigit():
            candidates.append(clean)
    if not candidates:
        # fall back to the longest non-stopword token
        non_stop = [w for w in words if w.lower() not in STOPWORDS and len(w) > 4]
        candidates = sorted(non_stop, key=len, reverse=True)[:1]
    return candidates


def generate_flashcards_from_text(text, max_cards=12):
    """
    Turn free-form notes into a list of {"question", "answer"} dicts using a
    fill-in-the-blank strategy: find a key term in each sentence, blank it
    out, and use the original term as the answer.
    """
    sentences = _split_sentences(text)
    cards = []
    seen_answers = set()

    for sentence in sentences:
        terms = _key_terms(sentence)
        if not terms:
            continue
        term = terms[0]
        if term.lower() in seen_answers:
            continue
        # blank out the FIRST occurrence of the term
        pattern = re.compile(re.escape(term))
        blanked, n = pattern.subn('_____', sentence, count=1)
        if n == 0:
            continue
        cards.append({'question': blanked, 'answer': term})
        seen_answers.add(term.lower())
        if len(cards) >= max_cards:
            break

    return cards


def build_quiz_questions(flashcards, num_questions=None):
    """
    Turn a queryset/list of Flashcard objects into multiple-choice question
    dicts, using other flashcards' answers in the same subject as distractors.
    """
    flashcards = list(flashcards)
    if len(flashcards) < 2:
        return []

    if num_questions is None:
        num_questions = min(len(flashcards), 10)

    pool = flashcards[:]
    random.shuffle(pool)
    chosen = pool[:num_questions]

    all_answers = [f.answer for f in flashcards]
    questions = []

    for card in chosen:
        distractors = [a for a in all_answers if a.lower() != card.answer.lower()]
        random.shuffle(distractors)
        distractors = distractors[:3]
        while len(distractors) < 3:
            # not enough distinct wrong answers yet — pad with a filler
            filler = f"None of the above ({len(distractors) + 1})"
            if filler not in distractors:
                distractors.append(filler)

        options = distractors + [card.answer]
        random.shuffle(options)
        correct_index = options.index(card.answer)
        correct_letter = ['a', 'b', 'c', 'd'][correct_index]

        questions.append({
            'flashcard': card,
            'prompt': card.question,
            'options': options,
            'correct_option': correct_letter,
        })

    return questions
