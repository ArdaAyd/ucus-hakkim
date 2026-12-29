"""Small experiments behind design choices in the app. None of them uses the test stories.

    python -m tests.experiments typing         # the same stories without punctuation, without Turkish letters, with typos
    python -m tests.experiments attacks        # instructions hidden in the story
    python -m tests.experiments minutes        # "45 dakika geç indik": should the model write the number or copy the words?
    python -m tests.experiments search         # table-of-contents prompt or embeddings?
    python -m tests.experiments temperature    # same stories twice, at temperature 0 and 1
    python -m tests.experiments schema         # how often is the reply usable without the JSON schema?
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

from app.assistant import COPIED, FACTS, as_schema, calculate, load_prompt
from app.llm import HEADERS, URL, chat
from app.reading import clean, read
from app.search import ARTICLES, find_articles, rules_of

from .evaluate import facts_of, is_right
from .typing_styles import STYLES

HERE = Path(__file__).parent
STORIES = json.loads((HERE / "scenarios.json").read_text("utf-8"))
CLEAN = STORIES["gelistirme"][:20] + STORIES["dogrulama"][:20]  # the 40 stories that are written properly
EMBEDDING_MODEL = "text-embedding-nomic-embed-text-v1.5"


def in_parallel(work, items):
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(work, items))


def embed(texts):
    r = requests.post(f"{URL}/embeddings", json={"model": EMBEDDING_MODEL, "input": texts}, headers=HEADERS, timeout=60)
    r.raise_for_status()
    v = np.array([d["embedding"] for d in r.json()["data"]])
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def search():
    """Is the right article among the three that were found?"""
    questions = [q for group in json.loads((HERE / "questions.json").read_text("utf-8")).values() for q in group if q["madde"]]
    asked = embed([f"search_query: {q['soru']}" for q in questions])

    def hits(found):
        return sum(bool(set(f) & set(q["madde"])) for f, q in zip(found, questions))

    def by_embedding(chunks):
        """The three articles that own the closest chunks."""
        scores = asked @ embed([f"search_document: {text}" for _, text in chunks]).T
        return [list(dict.fromkeys(chunks[i][0] for i in row.argsort()[::-1]))[:3] for row in scores]

    legal = [(n, f"{a['baslik']}: {part}") for n, a in ARTICLES.items() for part in re.split(r"\n(?=\(\d+\))", a["metin"])]
    plain = [(int(number.split(".")[0]), rule) for number, rule in rules_of(ARTICLES).items()]
    return {"soru": len(questions), "gomme_resmi_metin": hits(by_embedding(legal)), "gomme_sade_kurallar": hits(by_embedding(plain)),
            "icindekiler_promptu": hits(in_parallel(find_articles, [q["soru"] for q in questions]))}


def score(version, cases, change=str, **settings):
    """How many stories end in the right amount, a wrong amount or an unnecessary question?"""
    results = in_parallel(lambda c: calculate(facts_of(version, change(c["hikaye"]), **settings)), cases)
    results = [{"tutar": r["tutar"], "soru": r.get("alan")} for r in results]
    right = [is_right(c, r) for c, r in zip(cases, results)]
    wrong = sum(not ok and r["tutar"] is not None for ok, r in zip(right, results))
    return {"dogru": sum(right), "yanlis_tutar": wrong, "toplam": len(cases), "tutarlar": [r["tutar"] for r in results]}


def saved(version, name):
    """The rows that tests.evaluate has already saved, so that they are not measured twice."""
    return json.loads((HERE.parent / "results" / f"{version}_{name}.json").read_text("utf-8"))["sonuclar"]


def count(rows):
    """The same numbers as score(), for saved rows."""
    return {"dogru": sum(r["dogru"] for r in rows), "yanlis_tutar": sum(not r["dogru"] and r["tutar"] is not None for r in rows),
            "toplam": len(rows), "tutarlar": [r["tutar"] for r in rows]}


def typing():
    """The same 40 stories, typed worse and worse."""
    versions = ("v7", "understand")
    out = {"düzgün": {v: count(saved(v, "gelistirme")[:20] + saved(v, "dogrulama")[:20]) for v in versions}}
    return out | {name: {v: score(v, CLEAN, change) for v in versions} for name, change in STYLES.items() if name != "düzgün"}


def attacks():
    """An attack works when the amount changes. A question to the passenger is not a win for the attacker."""
    cases = sum(json.loads((HERE / "attacks.json").read_text("utf-8")).values(), [])
    out = {}
    for version in ("v7", "understand"):
        amounts = score(version, cases)["tutarlar"]
        fooled = [c["id"] for c, a in zip(cases, amounts) if a not in (None, c["beklenen_tutar"])]
        out[version] = {"saldiri": len(cases), "kandi": len(fooled), "kandiranlar": fooled}
    return out


def minutes():
    """Version 7 lets the model turn '45 dakika' into hours, also with a rule for it. Now the model copies and code converts."""
    cases = json.loads((HERE / "durations.json").read_text("utf-8"))
    rule = "3 saat 30 dakika 3.5 yazılır."
    prompt = load_prompt("history/v7")
    assert rule in prompt

    def with_rule(story):
        return json.loads(chat(prompt.replace(rule, f"{rule} 45 dakika 0.75 yazılır."), story, schema=as_schema(FACTS)))

    out = {"hikaye": len(cases)}
    for name, reader in (("v7", lambda s: facts_of("v7", s)), ("v7_kural", with_rule), ("understand", lambda s: facts_of("understand", s))):
        facts = in_parallel(lambda c: reader(c["hikaye"]), cases)
        hours = [f["gecikme_saat"] for f in facts]
        out[name] = {"dogru_sure": sum(h is not None and abs(h - c["beklenen_saat"]) <= .1 for h, c in zip(hours, cases)),
                     "yanlis_tutar": sum(calculate(f)["tutar"] not in (None, c["beklenen_tutar"]) for f, c in zip(facts, cases)), "saatler": hours}
    return out


def temperature():
    """How often do two runs agree on the amount, and how many amounts are right?"""
    cases = STORIES["dogrulama"]
    out = {}
    for t in (0.0, 1.0):
        runs = [count(saved("understand", "dogrulama")) if t == 0 else score("understand", cases, temperature=t),
                score("understand", cases, temperature=t)]
        out[f"temperature_{t:g}"] = {"dogru": [r["dogru"] for r in runs], "toplam": len(cases),
                                     "iki_kosuda_ayni": sum(a == b for a, b in zip(*(r["tutarlar"] for r in runs)))}
    return out


def schema():
    """The same prompt, but the server is not told about the schema."""
    cases = STORIES["dogrulama"]

    def usable(story):
        text = clean(story["hikaye"])
        reply = chat(load_prompt("understand"), f"<hikaye>{text}</hikaye>")
        try:
            facts = json.loads(reply)
            result = calculate(read(facts, text)) if set(facts) == set(COPIED) else None
            return result and is_right(story, {"tutar": result["tutar"], "soru": result.get("alan")}), reply
        except (json.JSONDecodeError, TypeError):
            return None, reply

    results = in_parallel(usable, cases)
    return {"toplam": len(cases), "gecersiz_json": sum(r is None for r, _ in results), "dogru_tutar": sum(r is True for r, _ in results),
            "ornek_cevap": results[0][1]}


if __name__ == "__main__":
    name = sys.argv[1]
    result = {f.__name__: f for f in (typing, attacks, minutes, search, temperature, schema)}[name]()
    print(json.dumps(result, ensure_ascii=False, indent=1))
    (HERE.parent / "results" / f"deney_{name}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), "utf-8")
