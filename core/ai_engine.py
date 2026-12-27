import os

FAST = os.getenv("FAST_MODEL", "openai/gpt-oss-20b")
SMART = os.getenv("SMART_MODEL", "openai/gpt-oss-120b")


def route(text):
    hard = ("plan", "analy", "design", "debug", "explain why", "compare", "write", "code")
    return SMART if len(text) > 300 or any(w in text.lower() for w in hard) else FAST


def client(key):
    if os.getenv("MULTI_USER") == "true":
        from database import db
        db.use_quota(int(os.getenv("DAILY_LIMIT", "50")))
    from openai import OpenAI
    return OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1", timeout=60, max_retries=2)


def stream(key, model, messages):
    for chunk in client(key).chat.completions.create(model=model, messages=messages, stream=True):
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def complete(key, model, system, user):
    r = client(key).chat.completions.create(model=model, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": user}])
    return r.choices[0].message.content or ""
