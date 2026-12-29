"""The prompt chain: understand -> calculate -> explain, plus the petition and free questions."""
import json
import re
from pathlib import Path

from .llm import chat
from .reading import clean, read
from .rules import REFUND_DELAY, city_name, hak_hesapla
from .search import find_articles, rules_of

PROMPTS = Path(__file__).parent.parent / "prompts"

TEXT = {"type": ["string", "null"]}
NUMBER = {"type": ["number", "null"]}
EVENT = {"type": "string", "enum": ["gecikme", "iptal", "ucaga_alinmama", "diger"]}
REASON = {"type": "string", "enum": ["teknik_operasyonel", "olaganustu", "yolcu_kaynakli", "belirtilmedi"]}
AIRLINE = {"type": "string", "enum": ["turk", "yabanci", "belirtilmedi"]}

# What the model writes. Durations stay in the passenger's own words, reading.py turns them into numbers.
COPIED = {"olay": EVENT, "kalkis": TEXT, "varis": TEXT, "iptal_haberi": TEXT, "gecikme_suresi": TEXT,
          "planlanan_varis": TEXT, "gerceklesen_varis": TEXT, "neden": REASON, "havayolu": AIRLINE}
# The arguments of the tool. The browser sends the same nine back after a correction.
FACTS = {"olay": EVENT, "kalkis": TEXT, "varis": TEXT, "gecikme_saat": NUMBER, "planlanan_varis": TEXT,
         "gerceklesen_varis": TEXT, "bildirim_gun": NUMBER, "neden": REASON, "havayolu": AIRLINE}


def as_schema(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def load_prompt(name):
    return (PROMPTS / f"{name}.md").read_text("utf-8")


def understand(story, prompt="understand", **settings):
    """Step 1: the model copies nine facts from the story, code checks them and turns them into numbers."""
    story = clean(story)
    copied = json.loads(chat(load_prompt(prompt), f"<hikaye>{story}</hikaye>", schema=as_schema(COPIED), **settings))
    return read(copied, story)


def calculate(facts):
    """Step 2: plain Python, no model."""
    return hak_hesapla(**facts)


UNLESS = "Havayolu kötü hava ya da grev gibi olağanüstü bir sebep kanıtlarsa tazminat ödemez."  # code adds it, the model sometimes left it out


def explain(result):
    """Step 3: the model puts the result into plain words. Code checks the numbers it wrote."""
    if not (result["tutar"] or result["haklar"]):
        return result["gerekce"]  # nothing to add, so no model call
    given = {"sonuc": f"{result['tutar']} avro tazminat hakkı var" if result["tutar"] else "tazminat hakkı yok",
             "neden": result["gerekce"],
             "diger_haklar": [r for r in result["haklar"] if r != REFUND_DELAY]}  # who arrived late did fly
    text = checked(load_prompt("explain"), json.dumps(given, ensure_ascii=False)) or result["gerekce"]
    return f"{text} {UNLESS}" if result.get("sarta_bagli") else text


FIGURE = r"\d+(?:[.,]\d+)*"


def numbers_in(text):
    """'4,5 saat, 400 avro' -> {'4,5', '400'}"""
    return set(re.findall(FIGURE, text))


def amounts_in(text):
    """'4,5 saat, 400 avro' -> {'400'}"""
    return {n for pair in re.findall(rf"({FIGURE})\s*(?:avro|euro|€)|€\s*({FIGURE})", text.lower()) for n in pair if n}


def checked(prompt, given, banned=frozenset()):
    """A text with a number that the model was not given goes back to it once. If that does not help, None."""
    allowed = numbers_in(given) - banned
    question = given
    for _ in range(2):
        text = chat(prompt, question, max_tokens=220)
        wrong = numbers_in(text) - allowed
        if not wrong:
            return text
        question = f"{given}\n\nÖnceki cevabında sana verilmeyen sayılar vardı: {', '.join(sorted(wrong))}. Onları kullanmadan yeniden yaz."
    return None


PETITION = """[Havayolunun adı] Müşteri İlişkileri'ne

Konu: {event} nedeniyle {euros} avro tazminat talebi

{story}

Havayolu ile Seyahat Eden Yolcuların Haklarına Dair Yönetmelik'in (SHY-YOLCU) {articles} maddeleri uyarınca bu uçuş için {euros} avro tazminat hakkım bulunmaktadır. Tutarın, ödeme günündeki Türkiye Cumhuriyet Merkez Bankası döviz satış kuru üzerinden aşağıdaki hesaba ödenmesini talep ederim. Yönetmelik'in 19. maddesindeki kanun yollarına başvurma hakkım saklıdır.

Ad soyad: [ ]
Rezervasyon kodu (PNR): [ ]
Uçuş numarası ve tarihi: [ ]
IBAN: [ ]
Tarih ve imza: [ ]"""


def write_petition(story, facts):
    """The model turns the story into formal language, code gives it the facts and adds the law and the amount."""
    result = calculate(facts)
    event = {"gecikme": "Uçuş gecikmesi", "iptal": "Uçuş iptali", "ucaga_alinmama": "Uçağa alınmama"}[facts["olay"]]
    numbers = [f"{n}." for n in result["maddeler"] if n in (5, 6, 7, 8)]
    known = [event, f"{city_name(facts['kalkis'])} - {city_name(facts['varis'])}"]
    if result["gecikme"]:
        known.append(f"varış yerine {result['gecikme']} geç ulaştı")
    if facts["olay"] == "iptal":
        known.append(f"uçuştan {facts['bildirim_gun']:g} gün önce haber verildi" if facts["bildirim_gun"] else "uçuş günü haber verildi")
    formal = checked(load_prompt("petition"), f"OLAY: {', '.join(known)}\nYOLCU: {clean(story)}", banned=amounts_in(story)) or story
    return PETITION.format(event=event, euros=result["tutar"], articles=" ve ".join(numbers), story=formal)


NOT_FOUND = "Yönetmelikte bunun cevabını bulamadım."


def answer_question(question):
    """RAG: the rules of three articles go into the prompt and the model answers only from them.

    The schema lists the rule numbers the model may cite, so it cannot invent a source.
    """
    rules = rules_of(find_articles(question))
    if not rules:
        return {"cevap": NOT_FOUND, "madde": None, "kural": None}
    schema = as_schema({"kural": {"type": "string", "enum": [*rules, "yok"]}, "cevap": {"type": "string"}})
    listed = "\n".join(f"{number} {rule}" for number, rule in rules.items())
    reply = json.loads(chat(load_prompt("question"), f"KURALLAR\n{listed}\n\nSORU: {question}", schema=schema))
    if reply["kural"] == "yok":
        return {"cevap": NOT_FOUND, "madde": None, "kural": None}
    return {"cevap": reply["cevap"], "madde": int(reply["kural"].split(".")[0]), "kural": rules[reply["kural"]]}
