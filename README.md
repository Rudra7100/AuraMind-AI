# AuraMind AI (part 1)
Chat with saved history, model routing, Devil's Advocate, wallpapers and a memory vault.

## Run locally (Python 3.11+)
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env    # add GROQ_API_KEY
    streamlit run app.py
    python -m pytest

## Publish and deploy
    git init && git add . && git commit -m "AuraMind part 1" && git branch -M main
    git remote add origin https://github.com/YOUR_USER/AuraMind-AI.git && git push -u origin main
On share.streamlit.io create an app from the repo with `app.py`. Put `GROQ_API_KEY="..."` in the app's Secrets.

## Limits
Single user only: anyone who can open a deployed copy shares one database and, if set, your API key. Keep it private.
Community Cloud storage is not permanent, so SQLite data can be lost. The secret filter is pattern-based and can miss things.
Messages, recalled memories and recent history are sent to Groq.
