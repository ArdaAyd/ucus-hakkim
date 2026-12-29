"""RAG, the retrieval half: find the articles that can answer a question.

The regulation has only 20 articles, so the model reads the table of contents
and picks three of them. `tests/experiments.py search` shows why this replaced a
search with embeddings.

The answers come from data/plain_rules.json, where every article is rewritten
once, by hand, in the everyday words that passengers use.
"""
import json
from pathlib import Path

from .llm import chat

ROOT = Path(__file__).parent.parent
ARTICLES = {a["madde"]: a for a in json.loads((ROOT / "data" / "regulation.json").read_text("utf-8"))["maddeler"]}
PLAIN = {int(n): rules for n, rules in json.loads((ROOT / "data" / "plain_rules.json").read_text("utf-8")).items()}
CHOICE = {
    "type": "object",
    "properties": {"maddeler": {"type": "array", "items": {"type": "integer"}, "minItems": 1, "maxItems": 3}},
    "required": ["maddeler"],
    "additionalProperties": False,
}


def find_articles(question):
    """The three most likely articles. An empty list when the model chose 0, "not in the regulation"."""
    prompt = (ROOT / "prompts" / "find_articles.md").read_text("utf-8")
    chosen = json.loads(chat(prompt, question, schema=CHOICE))["maddeler"]
    return [] if chosen[0] == 0 else [n for n in dict.fromkeys(chosen) if n in ARTICLES]


def rules_of(numbers):
    """{'10.2': 'Gece kalman gerekiyorsa ...'} for the chosen articles."""
    return {f"{n}.{i}": rule for n in numbers for i, rule in enumerate(PLAIN[n], 1)}
