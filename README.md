# AuraMind AI
A single-user AI workspace built with Streamlit, SQLite and Groq.

## Features
Chat with history, model routing, Devil's Advocate and chat-to-action; memory vault; document Q&A with page
citations; tasks, goals, habits and AI planner; flashcards and quizzes; text-only agent; research and coding
helpers; journal, knowledge graph, analytics, model comparison, backup and restore.

## Architecture
`app.py` routes to `modules/` (pages), which use `core/` (AI and logic) and `database/` (SQLite).
Documents are chunked, embedded locally with fastembed and ranked by cosine similarity.

## Run (Python 3.11+)
    python -m venv .venv
    .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    copy .env.example .env        # macOS/Linux: cp; then add GROQ_API_KEY
    streamlit run app.py
    python -m pytest

## Deploy
Create an app on share.streamlit.io from the repo with `app.py`, and add `GROQ_API_KEY="..."` under Secrets.

## Limitations
- Single user, no login: visitors to a public deployment share data and API quota. Keep it private.
- Community Cloud storage is temporary. The database is not encrypted.
- Prompt-injection and secret filtering reduce risk but cannot eliminate it.
- Research has no live web access; the agent only writes text.
- Not built: OCR for scanned PDFs, document comparison view, error logging, document/journal graph links.
