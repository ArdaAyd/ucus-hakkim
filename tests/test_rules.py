"""The tool must follow the regulation exactly, so every branch has a test."""
import json
from pathlib import Path

import pytest

from app.rules import distance_km, duration, find_city, hak_hesapla, hours_late


def amount(**facts):
    r = hak_hesapla(**facts)
    return r["durum"], r["tutar"]


@pytest.mark.parametrize("a, b, expected", [("istanbul", "londra", 2500), ("istanbul", "new york", 8020), ("izmir", "ankara", 530)])
def test_distance(a, b, expected):
    assert distance_km(find_city(a), find_city(b)) == pytest.approx(expected, rel=0.03)


@pytest.mark.parametrize("text, code", [("İzmir", "ADB"), ("ISPARTA", "ISE"), ("İstanbul Sabiha Gökçen", "SAW"), ("New York JFK", "JFK"), ("diyarbakir", "DIY"), ("Munih", "MUC"), ("London", "LHR"), ("St. Petersburg", "LED"), ("ist", "IST"), ("ADB", "ADB"), ("asdf", None), ("Narnia", None), (None, None)])
def test_city_names(text, code):
    city = find_city(text)
    assert (city and city["kod"]) == code


@pytest.mark.parametrize("to, euros", [("Ankara", 100), ("Atina", 250), ("Londra", 400), ("New York", 600)])
def test_amount_grows_with_distance(to, euros):
    assert amount(olay="gecikme", kalkis="İstanbul", varis=to, gecikme_saat=5, neden="teknik_operasyonel") == ("var", euros)


@pytest.mark.parametrize("planned, actual, hours", [
    ("14.10", "18.40", 4.5), ("23:30", "03:00", 3.5), ("14.10", None, None),
    ("8 buçukta", "12", 3.5), ("akşam 11", "gece 3", 4), ("9", "1", 4)])
def test_hours_late(planned, actual, hours):
    assert hours_late(planned, actual) == hours


@pytest.mark.parametrize("hours, text", [(4.5, "4 saat 30 dakika"), (6, "6 saat"), (3.67, "3 saat 40 dakika"), (0.25, "15 dakika"), (0, "0 saat")])
def test_duration(hours, text):
    assert duration(hours) == text


@pytest.mark.parametrize("hours, result", [(2.9, ("yok", 0)), (3, ("var", 400)), (None, ("eksik", None))])
def test_delay_needs_three_hours(hours, result):
    assert amount(olay="gecikme", kalkis="İzmir", varis="Londra", gecikme_saat=hours) == result


def test_storm_pays_nothing_but_food_stays():
    r = hak_hesapla("gecikme", "Trabzon", "İstanbul", 6, neden="olaganustu")
    assert (r["durum"], r["tutar"]) == ("yok", 0) and len(r["haklar"]) == 2


@pytest.mark.parametrize("days, late, result", [
    (14, None, ("yok", 0)), (13, None, ("var", 400)), (10, 4, ("yok", 0)), (10, 4.5, ("var", 400)),
    (3, 2, ("yok", 0)), (3, 2.5, ("var", 200)), (3, 3.5, ("var", 400)), (None, None, ("eksik", None))])
def test_cancellation_notice(days, late, result):
    assert amount(olay="iptal", kalkis="İstanbul", varis="Londra", bildirim_gun=days, gecikme_saat=late) == result


def test_denied_boarding():
    trip = dict(olay="ucaga_alinmama", kalkis="İstanbul", varis="New York")
    assert amount(**trip, neden="teknik_operasyonel") == ("var", 600)
    assert amount(**trip, neden="teknik_operasyonel", gecikme_saat=4) == ("var", 300)
    assert amount(**trip, neden="yolcu_kaynakli") == ("yok", 0)
    assert amount(**trip, neden="olaganustu") == ("yok", 0)  # health or security, Article 4(n)
    assert hak_hesapla(**trip)["alan"] == "neden"  # full plane or no visa? The passenger has to tell


def test_an_unknown_city_is_named_in_the_question():
    assert hak_hesapla("gecikme", "Narnia", "Londra", 4)["soru"].startswith("Narnia için")


@pytest.mark.parametrize("airline, result", [("turk", ("var", 400)), ("yabanci", ("kapsam_disi", 0)), ("belirtilmedi", ("eksik", None))])
def test_inbound_flights_depend_on_the_airline(airline, result):
    assert amount(olay="gecikme", kalkis="Frankfurt", varis="İzmir", gecikme_saat=5, havayolu=airline) == result


def test_out_of_scope():
    assert amount(olay="diger", kalkis="İstanbul", varis="Paris")[0] == "kapsam_disi"
    assert amount(olay="gecikme", kalkis="Paris", varis="Londra", gecikme_saat=5)[0] == "kapsam_disi"
    assert amount(olay="gecikme", kalkis=None, varis="Londra", gecikme_saat=5)[0] == "eksik"


def scenarios():
    data = json.loads((Path(__file__).parent / "scenarios.json").read_text("utf-8"))
    return sum(data.values(), [])


@pytest.mark.parametrize("case", scenarios(), ids=lambda c: c["id"])
def test_hand_written_answers_match_the_tool(case):
    """Every expected answer was worked out from the regulation. The tool must agree."""
    facts = {k: v[0] if isinstance(v, list) else None if v == "*" else v for k, v in case["beklenen"].items()}
    result = hak_hesapla(**{**facts, "neden": facts["neden"] or "belirtilmedi"})
    assert (result["tutar"], result.get("alan")) == (case["beklenen_tutar"], case.get("beklenen_soru"))
