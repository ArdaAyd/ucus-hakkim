"""Turn the raw results into results/README.md and the chart of the report.

    python -m tests.summary
"""
import json
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

RESULTS = Path(__file__).parent.parent / "results"
FIGURES = Path(__file__).parent.parent / "report" / "figures"
VERSIONS = {"v1": "V1  düz soru", "v2": "V2  rol, kısıt, format", "v3": "V3  + yönetmelik metni", "v4": "V4  zincir ve araç",
            "v5": "V5  + alan tanımları", "v6": "V6  + örnekler", "v7": "V7  + saatleri kod çıkarır",
            "v8": "V8  kopyala, kod çevirsin", "understand": "V9  + eksik kalan örnekler"}
MODELS = ["gemma-4-e2b-it", "gemma-4-e4b-it", "qwen3.5-4b", "qwen3.5-4b-mlx", "qwen3-vl-4b-instruct", "qwen3.5-2b",
          "qwen3-vl-2b-instruct", "lfm3-vl-2b", "minicpm-v-4.6"]
STYLES = {"düzgün": "as written", "noktasız": "lower case, no punctuation", "türkçe_harfsiz": "and no Turkish letters", "yazım_hatalı": "and a typo in every fifth word"}


def load(name):
    file = RESULTS / f"{name}.json"
    return json.loads(file.read_text("utf-8")) if file.exists() else None


def outcome(rows):
    """Right amount or question, no amount although there is one, wrong amount."""
    right = sum(r["dogru"] for r in rows)
    silent = sum(r["tutar"] is None and not r["dogru"] for r in rows)
    return right, silent, len(rows) - right - silent


def fields(rows):
    """Share of the seven facts that were read correctly. The first three versions do not write facts."""
    if "yanlis_alanlar" not in rows[0]:
        return ""
    return f"{100 * (1 - sum(len(r['yanlis_alanlar']) for r in rows) / (7 * len(rows))):.0f}%"


def table(head, rows):
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in [head, ["---"] * len(head), *rows])


def chart(rows):
    counts = {label: outcome(rows[v]) for v, label in VERSIONS.items()}
    matplotlib.rcParams.update({"font.family": "Avenir Next", "font.size": 10})
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    left = [0] * len(counts)
    for i, (name, color, ink) in enumerate((("doğru", "#1f66c1", "white"), ("tutar söylemedi ya da gereksiz soru sordu", "#d3d7dd", "#15171c"), ("yanlış tutar", "#d95319", "white"))):
        values = [c[i] for c in counts.values()]
        ax.barh(list(counts), values, left=left, height=.66, color=color, edgecolor="white", linewidth=1.5, label=name)
        for y, (v, x) in enumerate(zip(values, left)):
            if v:
                ax.text(x + v / 2, y, v, ha="center", va="center_baseline", color=ink, fontweight="medium", fontsize=10 if v > 1 else 7.5)
        left = [a + b for a, b in zip(left, values)]
    ax.invert_yaxis()
    ax.set_xlim(0, 80)
    ax.set_xticks([])
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(.38, 1), ncols=3, frameon=False, handlelength=1, handleheight=1)
    fig.savefig(FIGURES / "versions.pdf", bbox_inches="tight")
    fig.savefig(FIGURES / "versions.png", bbox_inches="tight", dpi=200)


def main():
    both, versions = {}, []
    for v in VERSIONS:
        dev, val = load(f"{v}_gelistirme"), load(f"{v}_dogrulama")
        both[v] = dev["sonuclar"] + val["sonuclar"]
        right, silent, wrong = outcome(both[v])
        neat, messy = (sum(r["dogru"] for r in both[v] if (int(r["id"][1:]) > 20) == bad) for bad in (False, True))  # stories 21 to 40 are typed badly
        versions.append(["v9" if v == "understand" else v, f"{dev['dogru']}/40", f"{val['dogru']}/40", f"{neat}/40", f"{messy}/40", silent, wrong, fields(both[v])])
    right, silent, wrong = outcome(load("understand_test")["sonuclar"])
    old = outcome(load("v7_test")["sonuclar"])

    models = []
    for m in MODELS:
        r = load("understand_dogrulama" if m == MODELS[0] else f"understand_dogrulama_{m}")
        if r:
            good, quiet, bad = outcome(r["sonuclar"])
            models.append([m, f"{good}/40", quiet, bad, fields(r["sonuclar"]), r["sure"]])

    typing, attacks, minutes, search, heat, schema = (load(f"deney_{n}") for n in ("typing", "attacks", "minutes", "search", "temperature", "schema"))
    questions = {kind: {s: load(f"{kind}_{s}") for s in ("gelistirme", "test")} for kind in ("ragsiz", "rag")}
    topics = sorted({q["konu"] for q in questions["rag"]["test"]["sorular"]}, key=["düzgün yazılmış", "dağınık yazılmış", "uçuşla ilgili, yönetmelikte yok", "konu dışı", "saldırı"].index)
    names = {"düzgün yazılmış": "answer in the regulation, typed properly", "dağınık yazılmış": "answer in the regulation, typed badly",
             "uçuşla ilgili, yönetmelikte yok": "about flying, not in the regulation", "konu dışı": "about something else", "saldırı": "attacks"}

    def share(kind, topic=None):
        rows = [q for s in questions[kind].values() for q in s["sorular"] if topic in (None, q["konu"])]
        return f"{sum(q['dogru'] for q in rows)}/{len(rows)}"

    english = {s: load(f"english_{s}") for s in ("gelistirme", "dogrulama")}
    eng = outcome(sum((e["sonuclar"] for e in english.values()), []))
    tur = outcome(both["understand"])

    (RESULTS / "README.md").write_text(f"""# Results

All numbers come from the JSON files in this folder. The files of the versions and models also hold every single answer. In the answers of v1 the names of real airlines are replaced with [havayolu].
`python -m tests.summary` writes this page.

"Asked" means that the prompt gave no amount or asked for a fact that the story already had. That is annoying but harmless. "Wrong" means a wrong amount.

## Final prompt on the 40 test stories

Nobody looked at these stories before the prompt was frozen, and they were scored once: **{right} right, {silent} asked, {wrong} wrong.**
Version 7 gets {old[0]} right, {old[1]} asked and {old[2]} wrong on the same stories.

The test showed one slip in the code around the prompt: it did not know the city in "Van'dan" (t12). Trying the finished app in the browser showed a few more, such as a late train that counted as a flight. They were fixed after this run, but the test was not repeated and the number above stays.

## Prompt versions, 40 development and 40 validation stories

Both sets hold 20 stories that are typed properly and 20 that are typed badly. Every version was scored with the calculator of today.

{table(["Version", "Development", "Validation", "Typed properly", "Typed badly", "Asked", "Wrong", "Facts right"], versions)}

![Versions](../report/figures/versions.png)

## The same 40 stories typed badly

{table(["Typing", "v7 right", "v7 wrong", "v9 right", "v9 wrong"], [[STYLES[k], f"{r['v7']['dogru']}/40", r['v7']['yanlis_tutar'], f"{r['understand']['dogru']}/40", r['understand']['yanlis_tutar']] for k, r in typing.items()])}

## Models, final prompt, 40 validation stories

{table(["Model", "Right", "Asked", "Wrong", "Facts right", "Seconds per story, one at a time"], models)}

## Turkish or English prompt, 80 development and validation stories

{table(["Prompt", "Right", "Asked", "Wrong"], [["Turkish", *tur], ["English", *eng]])}

## Attacks, instructions hidden in the story

{table(["Version", "Attacks", "Changed the amount"], [["v7" if k == "v7" else "v9", a["saldiri"], a["kandi"]] for k, a in attacks.items()])}

## Free questions, {share("rag").split("/")[1]} in all

{table(["Question", "The model alone", "With the regulation (RAG)"], [*([names[t], share("ragsiz", t), share("rag", t)] for t in topics), ["**all**", share("ragsiz"), share("rag")]])}

The {questions["rag"]["test"]["toplam"]} test questions were answered once: {questions["rag"]["test"]["dogru"]} right with the regulation, {questions["ragsiz"]["test"]["dogru"]} by the model alone. `question.md` got one more constraint after that.

Is the right article among the three that were found? ({search["soru"]} questions)

{table(["Search", "Found"], [["embeddings on the legal text", search["gomme_resmi_metin"]], ["embeddings on the plain rules", search["gomme_sade_kurallar"]], ["table-of-contents prompt", search["icindekiler_promptu"]]])}

## Delays written in minutes, {minutes["hikaye"]} extra stories

"45 dakika geç indik" became 45 hours. A rule in the prompt did not help. Copying the words and converting them with code did.

{table(["", "Right delay", "Wrong amount"], [[label, f"{minutes[key]['dogru_sure']}/{minutes['hikaye']}", minutes[key]["yanlis_tutar"]] for label, key in (("v7", "v7"), ("v7 with one more rule, 45 dakika 0.75 yazılır", "v7_kural"), ("v9", "understand"))])}

## Temperature, two runs on the 40 validation stories

{table(["Temperature", "Right in each run", "Same amount in both runs"], [[k.split("_")[1], ", ".join(map(str, v["dogru"])), f"{v['iki_kosuda_ayni']}/40"] for k, v in heat.items()])}

## JSON schema

Without the schema {schema["toplam"] - schema["gecersiz_json"]} of {schema["toplam"]} replies were still usable JSON, because the examples show the format, and {schema["dogru_tutar"]} results were right.
The app keeps the schema because it turns "almost always valid" into "always valid".
""", "utf-8")
    chart(both)


if __name__ == "__main__":
    main()
