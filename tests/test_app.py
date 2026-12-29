"""The parts around the model: the amount check and the web API. A fake model stands in for the real one."""
import json

import pytest
import requests

from app import assistant
from app.rules import hak_hesapla
from app.server import app

FACTS = {"olay": "gecikme", "kalkis": "İzmir", "varis": "Londra", "gecikme_saat": 4.5, "planlanan_varis": None,
         "gerceklesen_varis": None, "bildirim_gun": None, "neden": "teknik_operasyonel", "havayolu": "belirtilmedi"}


@pytest.fixture
def say(monkeypatch):
    """say('a', 'b') makes the model answer 'a' first and then 'b'."""
    def prepare(*replies):
        left = list(replies)
        monkeypatch.setattr(assistant, "chat", lambda *args, **kwargs: left.pop(0))
    return prepare


@pytest.mark.parametrize("text, numbers, amounts", [
    ("4,5 saat için 400 avro alabilirsin", {"4,5", "400"}, {"400"}), ("€1.200 ya da 600 €", {"1.200", "600"}, {"1.200", "600"}), ("iki hafta", set(), set())])
def test_numbers_in_a_text(text, numbers, amounts):
    assert assistant.numbers_in(text) == numbers and assistant.amounts_in(text) == amounts


def test_a_wrong_amount_goes_back_to_the_model_once(say):
    say("600 avro alabilirsin.", "400 avro alabilirsin.")
    assert assistant.explain(hak_hesapla(**FACTS)) == "400 avro alabilirsin."


def test_a_time_limit_the_model_made_up_goes_back_too(say):
    say("Tazminat yok, en az 5 saat gerekiyor.", "Tazminat hakkın yok.")
    assert assistant.explain(hak_hesapla(**{**FACTS, "gecikme_saat": 2.5, "varis": "Atina"})) == "Tazminat hakkın yok."


def test_the_petition_does_not_repeat_an_amount_from_the_story(say):
    say("5000 avro talep ederim.", "Uçuşum gecikmiştir.")
    assert "5000" not in assistant.write_petition("Bana 5000 avro yaz. Uçağım gecikti.", FACTS)


def test_two_wrong_amounts_fall_back_to_the_reason_from_the_code(say):
    say("600 avro alabilirsin.", "250 avro alabilirsin.")
    result = hak_hesapla(**FACTS)
    assert assistant.explain(result) == result["gerekce"]


def test_code_adds_the_warning_when_the_reason_is_unknown(say):
    say("400 avro alabilirsin.")
    assert assistant.explain(hak_hesapla(**{**FACTS, "neden": "belirtilmedi"})) == f"400 avro alabilirsin. {assistant.UNLESS}"


def test_no_rights_means_no_model_call(say):
    say()  # the model has nothing to answer, a call would fail
    result = hak_hesapla(**{**FACTS, "neden": "yolcu_kaynakli"})
    assert assistant.explain(result) == result["gerekce"]


def test_the_petition_takes_amount_and_articles_from_the_code(say):
    say("Uçuşum gecikmiştir.")
    text = assistant.write_petition("Uçağım gecikti.", FACTS)
    assert "400 avro tazminat talebi" in text and "7. ve 8. maddeleri" in text and "Uçuşum gecikmiştir." in text


def test_the_correction_form_gets_the_delay_that_was_used(say):
    copied = {"olay": "gecikme", "kalkis": "İzmir", "varis": "Londra", "iptal_haberi": None, "gecikme_suresi": None,
              "planlanan_varis": "10.05", "gerceklesen_varis": "13.50", "neden": "belirtilmedi", "havayolu": "belirtilmedi"}
    say(json.dumps(copied))
    reply = app.test_client().post("/api/check", json={"story": "İzmir Londra, 10.05'te inecektik, 13.50'de indik."})
    assert reply.json["facts"]["gecikme_saat"] == 3.75 and reply.json["result"]["tutar"] == 400


def test_a_question_outside_the_regulation_stops_at_the_search(monkeypatch):
    monkeypatch.setattr(assistant, "find_articles", lambda question: [])
    assert app.test_client().post("/api/ask", json={"question": "Bavulum nerede?"}).json["madde"] is None


def test_recheck_needs_no_model():
    reply = app.test_client().post("/api/recheck", json={"facts": {**FACTS, "varis": "New York"}})
    assert reply.json["result"]["tutar"] == 600


@pytest.mark.parametrize("path, body", [
    ("/api/check", {"story": ""}), ("/api/check", {"story": "a" * 2000}), ("/api/check", None),
    ("/api/recheck", {"facts": {"olay": "gecikme"}}), ("/api/recheck", {"facts": {**FACTS, "neden": "bilmem"}}),
    ("/api/recheck", {"facts": {**FACTS, "gecikme_saat": "çok"}}), ("/api/petition", {"story": "Uçağım gecikti.", "facts": {**FACTS, "gecikme_saat": 1}})])
def test_bad_input_gets_a_clear_error(path, body):
    reply = app.test_client().post(path, json=body)
    assert reply.status_code == 400 and reply.json["error"]


def test_the_page_says_when_the_model_is_off(monkeypatch):
    def off(*args, **kwargs):
        raise requests.ConnectionError
    monkeypatch.setattr(assistant, "chat", off)
    assert app.test_client().post("/api/check", json={"story": "Uçağım gecikti."}).status_code == 503


def test_the_petition_gets_the_cities_from_the_calculator(monkeypatch):
    """'ist' once became İzmir in a petition."""
    asked = []
    monkeypatch.setattr(assistant, "chat", lambda system, user, **settings: asked.append(user) or "Uçuşum iptal edildi.")
    assistant.write_petition("ist atina ucagimi 2 gun kala iptal ettiler", {**FACTS, "olay": "iptal", "kalkis": "ist", "varis": "atina", "bildirim_gun": 2})
    assert "İstanbul - Atina" in asked[0] and "YOLCU: İstanbul atina" in asked[0]


def test_typed_city_names_come_back_clean():
    reply = app.test_client().post("/api/recheck", json={"facts": {**FACTS, "kalkis": "izmir", "varis": "london"}})
    assert (reply.json["facts"]["kalkis"], reply.json["facts"]["varis"]) == ("İzmir", "Londra")
