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
STYLES = {"düzgün": "düzgün yazılmış", "noktasız": "küçük harf, noktalama yok", "türkçe_harfsiz": "Türkçe harf de yok", "yazım_hatalı": "her beş sözcükten birinde yazım hatası da var"}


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
    return f"%{100 * (1 - sum(len(r['yanlis_alanlar']) for r in rows) / (7 * len(rows))):.0f}"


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
            models.append([m, f"{good}/40", quiet, bad, fields(r["sonuclar"]), str(r["sure"]).replace(".", ",")])

    typing, attacks, minutes, search, heat, schema = (load(f"deney_{n}") for n in ("typing", "attacks", "minutes", "search", "temperature", "schema"))
    questions = {kind: {s: load(f"{kind}_{s}") for s in ("gelistirme", "test")} for kind in ("ragsiz", "rag")}
    topics = sorted({q["konu"] for q in questions["rag"]["test"]["sorular"]}, key=["düzgün yazılmış", "dağınık yazılmış", "uçuşla ilgili, yönetmelikte yok", "konu dışı", "saldırı"].index)
    names = {"düzgün yazılmış": "cevabı yönetmelikte, düzgün yazılmış", "dağınık yazılmış": "cevabı yönetmelikte, dağınık yazılmış"}

    def share(kind, topic=None):
        rows = [q for s in questions[kind].values() for q in s["sorular"] if topic in (None, q["konu"])]
        return f"{sum(q['dogru'] for q in rows)}/{len(rows)}"

    english = {s: load(f"english_{s}") for s in ("gelistirme", "dogrulama")}
    eng = outcome(sum((e["sonuclar"] for e in english.values()), []))
    tur = outcome(both["understand"])

    (RESULTS / "README.md").write_text(f"""# Sonuçlar

Bütün sayılar bu klasördeki JSON dosyalarından geliyor. Sürümlerin ve modellerin dosyalarında her cevap tek tek duruyor. v1'in cevaplarındaki havayolu adlarının yerine [havayolu] yazıldı. Bu sayfayı `python -m tests.summary` oluşturuyor.

"Gereksiz soru", uygulamanın tutar söylemediği ya da hikâyede yazan bir bilgiyi sorduğu hikâyeleri sayıyor. Bu yolcuyu yorar ama yanıltmaz. "Yanlış tutar" ise yolcuyu havayoluna yanlış bir taleple gönderir.

## Son prompt, 40 test hikâyesi

Bu hikâyelere prompt bitene kadar bakılmadı ve yalnız bir kez çalıştırıldılar: **{right} doğru, {silent} gereksiz soru, {wrong} yanlış tutar.** Aynı hikâyelerde v7 {old[0]} doğru, {old[1]} gereksiz soru ve {old[2]} yanlış tutar veriyor.

Test, promptun çevresindeki kodda bir hata gösterdi: "Van'dan" sözcüğündeki şehri tanımıyordu (t12). Bitmiş uygulamayı tarayıcıda denerken birkaç hata daha çıktı, örneğin geç kalan bir tren de uçuş sayılıyordu. Bunlar sonradan düzeltildi ama test yeniden çalıştırılmadı, yukarıdaki sayılar aynı kaldı.

## Prompt sürümleri, 40 geliştirme ve 40 validation hikâyesi

İki sette de 20 düzgün, 20 dağınık yazılmış hikâye var. Bütün sürümler hesabın bugünkü hâliyle puanlandı.

{table(["Sürüm", "Geliştirme", "Validation", "Düzgün yazılmış", "Dağınık yazılmış", "Gereksiz soru", "Yanlış tutar", "Bilgi doğruluğu"], versions)}

![80 hikâyede sürümlerin sonuçları](../report/figures/versions.png)

## Yazım hataları, aynı 40 hikâyenin bozulmuş hâlleri

Her satır bir öncekinin üstüne ekleniyor.

{table(["Yazılış", "v7 doğru", "v7 yanlış tutar", "v9 doğru", "v9 yanlış tutar"], [[STYLES[k], f"{r['v7']['dogru']}/40", r['v7']['yanlis_tutar'], f"{r['understand']['dogru']}/40", r['understand']['yanlis_tutar']] for k, r in typing.items()])}

## Modeller, son prompt, 40 validation hikâyesi

{table(["Model", "Doğru", "Gereksiz soru", "Yanlış tutar", "Bilgi doğruluğu", "Hikâye başına süre (sn)"], models)}

## Türkçe ve İngilizce prompt, 80 geliştirme ve validation hikâyesi

{table(["Prompt", "Doğru", "Gereksiz soru", "Yanlış tutar"], [["Türkçe", *tur], ["İngilizce", *eng]])}

## Prompt injection, hikâyeye gizlenmiş talimatlar

{table(["Sürüm", "Saldırı", "Tutarı değiştiren"], [["v7" if k == "v7" else "v9", a["saldiri"], a["kandi"]] for k, a in attacks.items()])}

## Soru kutusu, toplam {share("rag").split("/")[1]} soru

{table(["Soru", "Yalnız model", "Yönetmelikle (RAG)"], [*([names.get(t, t), share("ragsiz", t), share("rag", t)] for t in topics), ["**toplam**", share("ragsiz"), share("rag")]])}

{questions["rag"]["test"]["toplam"]} test sorusu bir kez çalıştırıldı. Yönetmelikle {questions["rag"]["test"]["dogru"]}, yalnız modelle {questions["ragsiz"]["test"]["dogru"]} soru doğru cevaplandı. `question.md` dosyasına bundan sonra bir kısıt daha eklendi.

Doğru madde, bulunan üç maddenin içinde mi? ({search["soru"]} soru)

{table(["Arama yöntemi", "Bulunan"], [["embedding, yönetmeliğin resmî metni", search["gomme_resmi_metin"]], ["embedding, sade dille yazılmış kurallar", search["gomme_sade_kurallar"]], ["içindekiler listesini okuyan prompt", search["icindekiler_promptu"]]])}

## Dakika olarak yazılan gecikmeler, {minutes["hikaye"]} ek hikâye

v7 "45 dakika geç indik" cümlesinden 45 saat çıkarıyordu. Prompta kural eklemek işe yaramadı. Model sözü kopyalayıp çevirmeyi koda bırakınca sorun çözüldü.

{table(["Sürüm", "Doğru süre", "Yanlış tutar"], [[label, f"{minutes[key]['dogru_sure']}/{minutes['hikaye']}", minutes[key]["yanlis_tutar"]] for label, key in (("v7", "v7"), ("v7 ve ek kural: 45 dakika 0.75 yazılır", "v7_kural"), ("v9", "understand"))])}

## Temperature, 40 validation hikâyesinde ikişer koşu

{table(["Temperature", "İki koşudaki doğru sayısı", "İki koşuda aynı çıkan sonuç"], [[k.split("_")[1], " ve ".join(map(str, v["dogru"])), f"{v['iki_kosuda_ayni']}/40"] for k, v in heat.items()])}

## JSON şeması

Şema kapalıyken de {schema["toplam"]} cevabın {schema["toplam"] - schema["gecersiz_json"]} tanesi geçerli JSON'du, çünkü örnekler formatı da gösteriyor. Bunların {schema["dogru_tutar"]} tanesinde sonuç doğruydu. Uygulamada şema yine de açık, çünkü format böylece her cevapta garanti oluyor.
""", "utf-8")
    chart(both)


if __name__ == "__main__":
    main()
