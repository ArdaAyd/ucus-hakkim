"""One small client for any server that speaks the OpenAI chat format."""
import json
import os

import requests

URL = os.getenv("LLM_URL", "http://localhost:1234/v1")  # LM Studio's default address
MODEL = os.getenv("LLM_MODEL", "gemma-4-e2b-it")
EXTRA = json.loads(os.getenv("LLM_EXTRA", "{}"))  # more settings for the request, tests/evaluate.py has an example
HEADERS = {"Authorization": f"Bearer {os.environ['LLM_KEY']}"} if os.getenv("LLM_KEY") else {}


def chat(system, user, schema=None, temperature=0.0, max_tokens=400, model=None):
    """Send one system and one user message, return the text of the reply.

    With a JSON schema the server only lets the model write tokens that fit it,
    so the reply always parses.
    """
    body = {
        "model": model or MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "reasoning_effort": "none",  # answer straight away, the app needs speed
        **EXTRA,
    }
    if schema:
        body["response_format"] = {"type": "json_schema", "json_schema": {"name": "cevap", "strict": True, "schema": schema}}
    r = requests.post(f"{URL}/chat/completions", json=body, headers=HEADERS, timeout=180)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()
