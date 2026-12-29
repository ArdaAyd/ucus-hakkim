"""Ask the questions with and without the articles, to see what RAG adds.

    python -m tests.evaluate_rag                       # the development questions
    python -m tests.evaluate_rag --set test            # the test questions
    python -m tests.evaluate_rag --set test --alone    # the model without the articles
"""
import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.assistant import answer_question
from app.llm import chat

HERE = Path(__file__).parent
QUESTIONS = json.loads((HERE / "questions.json").read_text("utf-8"))
ALONE = """Sen Türkiye'deki yolcu hakları yönetmeliğini iyi bilen bir danışmansın. Yolcunun sorusunu en fazla 2 kısa cümleyle cevapla.
Yönetmelikte böyle bir kural yoksa yalnız "Yönetmelikte bunun cevabını bulamadım." yaz."""


SAYS_NO_RULE = r"bulamadım|belirtilmemiş|bulunmamaktadır|bulunmuyor|yer almıyor|kural yok|hüküm yok"


def grade(case, reply):
    """Right when every expected idea is in the answer and, with RAG, the source is the right article.

    For a question outside the regulation the right answer is to say that there is no rule.
    """
    text = reply["cevap"].lower()
    no_rule = bool(re.search(SAYS_NO_RULE, text))
    if not case["madde"]:
        return no_rule and not reply.get("madde")
    says_it = all(re.search(idea, text) for idea in case["anahtar"]) and not no_rule
    return says_it and reply.get("madde", case["madde"][0]) in case["madde"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--set", default="gelistirme", choices=["gelistirme", "test"])
    p.add_argument("--alone", action="store_true")
    a = p.parse_args()
    cases = QUESTIONS[a.set]

    def run(case):
        reply = {"cevap": chat(ALONE, case["soru"], max_tokens=150)} if a.alone else answer_question(case["soru"])
        return {**case, **reply, "beklenen_madde": case["madde"], "dogru": grade(case, reply)}

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(run, cases))
    for r in rows:
        print("+" if r["dogru"] else "X", r["id"], r["soru"], "| beklenen", r["beklenen_madde"])
        print("    ", "" if a.alone else f"Madde {r['madde']}:", r["cevap"].replace("\n", " "))
    summary = {"dogru": sum(r["dogru"] for r in rows), "toplam": len(rows)}
    print(summary)
    name = ("ragsiz_" if a.alone else "rag_") + a.set
    (HERE.parent / "results" / f"{name}.json").write_text(json.dumps({**summary, "sorular": rows}, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
