"""Writes the explanation and the petition paragraph of the 40 test stories to results/texts.md.

Amounts can be scored by code, sentences cannot. This page is there to be read by a person.
Run: python -m tests.texts   (after tests.evaluate, it uses the facts saved there)
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app.assistant import calculate, explain, write_petition

ROOT = Path(__file__).parent.parent


def texts(item):
    story, facts = item
    result = calculate(facts)
    petition = write_petition(story, facts).split("\n\n")[2] if result["durum"] == "var" else None
    return result, result["soru"] if result["durum"] == "eksik" else explain(result), petition


def main():
    page = ["# Explanations and petitions", "", "What the app writes for each of the 40 test stories. `python -m tests.texts` writes this page."]
    stories = {c["id"]: c["hikaye"] for c in json.loads((ROOT / "tests" / "scenarios.json").read_text("utf-8"))["test"]}
    saved = json.loads((ROOT / "results" / "understand_test.json").read_text("utf-8"))["sonuclar"]
    with ThreadPoolExecutor(4) as pool:
        for r, (result, text, petition) in zip(saved, pool.map(texts, [(stories[r["id"]], r["bilgiler"]) for r in saved])):
            page += ["", f"**{r['id']}** {stories[r['id']]}", ""]
            page.append(f"- {'Question' if result['durum'] == 'eksik' else 'Explanation'}: {' '.join(text.split())}")
            if petition:
                page.append(f"- Petition: {petition}")
    (ROOT / "results" / "texts.md").write_text("\n".join(page) + "\n", "utf-8")


if __name__ == "__main__":
    main()
