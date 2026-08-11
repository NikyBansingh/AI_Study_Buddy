# AI Study Buddy

A full-stack study companion: paste in your notes, and it automatically
generates flashcards and multiple-choice quizzes from them. Built with
Django on the backend and hand-written HTML/CSS/JavaScript on the frontend
(no frontend framework, no build step).

## Features

- **Accounts** — sign up, log in/out, all data scoped to the logged-in user
- **Subjects** — colour-coded decks for each course or topic
- **Notes → Flashcards** — a rule-based text engine (`buddy/ai_engine.py`)
  reads pasted notes and generates fill-in-the-blank flashcards by finding
  key terms in each sentence — no external API key required
- **Flip-card study mode** — click/tap or arrow keys to flip through a deck,
  mark each card "still learning" or "got it" (saved via `fetch()`, no
  page reload)
- **Auto-generated quizzes** — turns a subject's flashcards into a
  multiple-choice quiz, pulling wrong answers from the deck's own material
- **Focus timer** — a Pomodoro-style countdown on the dashboard; log
  finished sessions per subject and track total minutes studied
- **Django admin** — full CRUD over every model at `/admin/`

## Tech stack

| Layer     | Tech |
|-----------|------|
| Backend   | Django 4.2+ (SQLite by default) |
| Frontend  | Plain HTML5, CSS3 (custom properties, flip-card 3D transforms), vanilla JavaScript (`fetch`, no jQuery/React) |
| Auth      | Django's built-in auth system |
| Fonts     | Fraunces (display), Inter (body), JetBrains Mono (data/timer) via Google Fonts |

## Project structure

```
ai_study_buddy/
├── config/              # Django project settings, root urls, wsgi/asgi
├── buddy/                # the main app
│   ├── models.py         # Subject, Note, Flashcard, Quiz, QuizQuestion, StudySession
│   ├── ai_engine.py       # rule-based flashcard/quiz generator
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   ├── admin.py
│   └── templates/
├── static/
│   ├── css/style.css     # design system + all page styles
│   └── js/script.js      # flip-card demo, study viewer, focus timer
├── manage.py
└── requirements.txt
```

## Setup

```bash
# 1. create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. create the database
python manage.py makemigrations
python manage.py migrate

# 4. (optional) create an admin user
python manage.py createsuperuser

# 5. run the dev server
python manage.py runserver
```

Then open **http://127.0.0.1:8000/** — sign up, add a subject, paste in a
paragraph of notes, and click "Generate flashcards."

## How the flashcard generator works

`buddy/ai_engine.py` is intentionally isolated from the rest of the app so
it can be swapped for a real LLM call later without touching views or
templates:

1. Notes are split into sentences.
2. Each sentence is scanned for a "key term" — a capitalized word, a number,
   or (as a fallback) the longest meaningful word.
2. The term is blanked out (`_____`) to form the flashcard's question; the
   original term becomes the answer.
3. When you generate a quiz, each flashcard's answer becomes the correct
   option, and three distractors are pulled from other answers in the same
   subject.

To upgrade this to a real LLM (e.g. the Anthropic API), replace the body of
`generate_flashcards_from_text()` with a prompt asking the model to return
JSON — everything downstream (models, views, templates) stays the same.

## Notes for deployment

- Set `DEBUG = False` and a real `SECRET_KEY` (from an environment
  variable) in `config/settings.py` before deploying.
- Swap the SQLite `DATABASES` config for Postgres in production.
- Run `python manage.py collectstatic` and serve `/static/` via whatever
  your host provides (Whitenoise, Nginx, S3, etc).

## Resume blurb

> **AI Study Buddy** — Full-stack Django web app that converts pasted study
> notes into flashcards and auto-generated multiple-choice quizzes using a
> custom text-analysis engine; built responsive UI with vanilla JS
> (flip-card interactions, AJAX progress tracking, live Pomodoro timer) and
> Django's ORM/auth system for multi-user data isolation.
