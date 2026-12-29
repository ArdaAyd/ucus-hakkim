"""Run one prompt version on the stories and count the correct amounts.

    python -m tests.evaluate v4                     # the 40 development stories
    python -m tests.evaluate v4 --set test          # the 40 test stories

Gemma 4 E4B often starts to think although reasoning is off. Token 100 opens that section, so it is forbidden:
    LLM_EXTRA='{"logit_bias": {"100": -100}}' python -m tests.evaluate understand --set dogrulama --model gemma-4-e4b-it
"""
import argparse
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.assistant import COPIED, FACTS, as_schema, calculate, load_prompt, understand
from app.llm import MODEL, chat
from app.reading import clean, read
from app.rules import find_city

HERE = Path(__file__).parent
RESULTS = HERE.parent / "results"
AMOUNT = as_schema({"tazminat_avro": {"type": ["number", "null"]}})


def amount_in_text(text):
    """Read the amount in a free-text reply. None means that it did not commit to one amount."""
    found = {float(n.replace(".", "").replace(",", ".")) for n in re.findall(r"(\d[\d.,]*)\s*(?:€|avro|euro|eur)", text.lower())}
    if len(found) == 1:
        return found.pop()
    if not found and re.search(r"hakk\w* (yok|bulunm[au]|doğmaz|doğmuyor)|tazminat (yok|ödenmez|ödenmiyor)", text.lower()):
        return 0
    return None


def same(got, want):
    """Compare one extracted fact with the expected one. '*' means that any value is fine."""
    if want == "*":
        return True
    if isinstance(want, list):
        return any(same(got, one) for one in want)
    if find_city(want if isinstance(want, str) else None):
        return find_city(got) == find_city(want)
    if isinstance(want, (int, float)) and isinstance(got, (int, float)):
        return abs(got - want) <= 0.1
    return got == want


def grade_facts(case, facts):
    result = calculate(facts)
    read = {**facts, "gecikme_saat": result["gecikme_saat"]}
    return {"bilgiler": facts, "tutar": result["tutar"], "soru": result.get("alan"),
            "yanlis_alanlar": [k for k, want in case["beklenen"].items() if not same(read[k], want)]}


def facts_of(version, story, **settings):
    """The nine facts, read by the app itself or by an older prompt."""
    if version in ("understand", "english"):
        return understand(story, prompt="understand" if version == "understand" else "history/v9_english", **settings)
    if version == "v8":  # the first version that copies, with another name for the news of the cancellation
        fields = {"bildirim_suresi" if k == "iptal_haberi" else k: v for k, v in COPIED.items()}
        copied = json.loads(chat(load_prompt("history/v8"), f"<hikaye>{clean(story)}</hikaye>", schema=as_schema(fields), **settings))
        return read({"iptal_haberi" if k == "bildirim_suresi" else k: v for k, v in copied.items()}, clean(story))
    fields = {k: v for k, v in FACTS.items() if version == "v7" or not k.endswith("_varis")}  # landing times came with version 7
    return json.loads(chat(load_prompt(f"history/{version}"), story, schema=as_schema(fields), **settings))


def is_right(case, result):
    """The right amount, or the right question when a fact is missing."""
    return result["tutar"] == case["beklenen_tutar"] and result["soru"] == case.get("beklenen_soru")


def run(case, version, model=None):
    start = time.time()
    out = {"id": case["id"], "konu": case["konu"], "beklenen": case["beklenen_tutar"], "soru": None}  # versions 1 to 3 cannot ask
    if version == "v1":
        out["cevap"] = chat(load_prompt("history/v1"), case["hikaye"], model=model)
        out["tutar"] = amount_in_text(out["cevap"])
    elif version in ("v2", "v3"):
        reply = json.loads(chat(load_prompt(f"history/{version}"), case["hikaye"], schema=AMOUNT, model=model))
        out["tutar"] = reply["tazminat_avro"]
    else:
        try:
            out |= grade_facts(case, facts_of(version, case["hikaye"], model=model))
        except json.JSONDecodeError:  # an empty reply or one that was cut off, the app shows an error then
            out |= {"bilgiler": {}, "tutar": None, "yanlis_alanlar": list(case["beklenen"])}
    out["dogru"] = is_right(case, out)
    out["saniye"] = round(time.time() - start, 1)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("version")
    p.add_argument("--set", default="gelistirme", choices=["gelistirme", "dogrulama", "test"])
    p.add_argument("--model", default=MODEL)
    p.add_argument("--workers", type=int, default=4)
    a = p.parse_args()
    cases = json.loads((HERE / "scenarios.json").read_text("utf-8"))[a.set]
    start = time.time()
    with ThreadPoolExecutor(a.workers) as pool:
        rows = list(pool.map(lambda c: run(c, a.version, a.model), cases))
    good = sum(r["dogru"] for r in rows)
    minutes = f"{(time.time() - start) / 60:.1f}"
    alone = round(sum(run(c, a.version, a.model)["saniye"] for c in cases[:4]) / 4, 1)  # speed without a queue
    name = f"{a.version}_{a.set}" + ("" if a.model == MODEL else f"_{a.model}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps({"surum": a.version, "set": a.set, "model": a.model, "sure": alone, "dogru": good, "toplam": len(rows), "sonuclar": rows}, ensure_ascii=False, indent=1), "utf-8")
    for r in rows:
        if not r["dogru"] or r.get("yanlis_alanlar"):
            print("  " if r["dogru"] else "X ", r["id"], r["konu"], "| beklenen", r["beklenen"], "| çıkan", r["tutar"],
                  "|", {k: r["bilgiler"].get(k) for k in r.get("yanlis_alanlar", [])} if "bilgiler" in r else r.get("cevap", "")[:110].replace("\n", " "))
    print(f"{name}: {good}/{len(rows)} doğru tutar, {minutes} dk, tek başına {alone} sn")


if __name__ == "__main__":
    main()
