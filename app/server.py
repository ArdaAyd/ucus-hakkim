"""The web app. Every step of the chain is one small request.

    python -m app.server      ->  http://localhost:5002
"""
import json

import requests
from flask import Flask, jsonify, render_template, request

from . import assistant
from .llm import MODEL, URL
from .rules import CITY_NAMES, city_name
from .search import ARTICLES

app = Flask(__name__)
MAX_LENGTH = 1500


@app.get("/")
def home():
    return render_template("index.html", model=MODEL, local="localhost" in URL or "127.0.0.1" in URL,
                           titles={n: a["baslik"] for n, a in ARTICLES.items()}, cities=CITY_NAMES)


def text_from(field):
    """Check the input before it reaches the model."""
    text = (request.get_json(silent=True) or {}).get(field)
    if not isinstance(text, str) or len(text.strip()) < 5:
        raise ValueError("Biraz daha ayrıntı yazar mısın?")
    if len(text) > MAX_LENGTH:
        raise ValueError(f"Metin en fazla {MAX_LENGTH} karakter olabilir.")
    return text.strip()


def facts_from_request():
    """Facts come back from the browser after a correction, so check them like any other input."""
    facts = (request.get_json(silent=True) or {}).get("facts")
    fields = assistant.FACTS
    if not isinstance(facts, dict) or set(facts) != set(fields):
        raise ValueError("Eksik bilgi geldi, sayfayı yenileyip tekrar dener misin?")
    for name, value in facts.items():
        rule = fields[name]
        if "enum" in rule and value not in rule["enum"]:
            raise ValueError("Geçersiz bir seçim geldi.")
        if "number" in rule["type"] and not (value is None or (type(value) in (int, float) and 0 <= value <= 999)):
            raise ValueError("Sayıyı 0 ile 999 arasında yazar mısın?")
        if "enum" not in rule and "string" in rule["type"] and not (value is None or (isinstance(value, str) and len(value) <= 60)):
            raise ValueError("Şehir adını kontrol eder misin?")
    return {**facts, "kalkis": city_name(facts["kalkis"]), "varis": city_name(facts["varis"])}


@app.post("/api/check")
def check():
    facts = assistant.understand(text_from("story"))
    result = assistant.calculate(facts)
    # The correction form shows the delay that was used, also when code took it from the landing times.
    return jsonify(facts={**facts, "gecikme_saat": result["gecikme_saat"]}, result=result)


@app.post("/api/recheck")
def recheck():
    facts = facts_from_request()
    return jsonify(facts=facts, result=assistant.calculate(facts))


@app.post("/api/explain")
def explain():
    return jsonify(text=assistant.explain(assistant.calculate(facts_from_request())))


@app.post("/api/petition")
def petition():
    story, facts = text_from("story"), facts_from_request()
    if not assistant.calculate(facts)["tutar"]:
        raise ValueError("Tazminat hakkı olmayan bir uçuş için dilekçe yazamıyorum.")
    return jsonify(text=assistant.write_petition(story, facts))


@app.post("/api/ask")
def ask():
    return jsonify(assistant.answer_question(text_from("question")))


@app.errorhandler(ValueError)
def bad_input(error):
    return jsonify(error=str(error)), 400


@app.errorhandler(json.JSONDecodeError)
def cut_off_reply(error):
    return jsonify(error="Bunu tam anlayamadım. Biraz daha kısa ve açık yazar mısın?"), 502


@app.errorhandler(requests.RequestException)
def model_is_down(error):
    return jsonify(error="Dil modeline ulaşamadım. LM Studio açık mı ve sunucusu çalışıyor mu?"), 503


if __name__ == "__main__":
    app.run(port=5002, threaded=True)
