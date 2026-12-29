"""Turn the words that the model copied from the story into facts the calculator can use.

The model only copies: "3 saat 50dk", "iki hafta". Code turns that into numbers and drops
every city and duration that is not in the story, because a small model sometimes
repeats a value from the examples in its prompt.
"""
import re
from difflib import SequenceMatcher

from .rules import AIRPORTS, city_name, distance_km, find_city, fold

NUMBERS = {"yarim": .5, "bucuk": .5, "ceyrek": .25, "bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7,
           "sekiz": 8, "dokuz": 9, "on": 10, "yirmi": 20, "otuz": 30, "kirk": 40, "elli": 50, "altmis": 60, "yuz": 100}
UNITS = {"saat": 1, "sa": 1, "dakika": 1 / 60, "dakka": 1 / 60, "dk": 1 / 60, "gun": 24, "hafta": 7 * 24, "ay": 30 * 24,
         "hour": 1, "minute": 1 / 60, "day": 24, "week": 7 * 24}
TAKE_OFF, LANDING = "kalk|havalan", "vard|varm|varab|indi|ini|inm|ulas"
SAME_DAY = ("ayni gun", "bugun", "havaalan", "havaliman", "kapida", "anons", "check")  # who hears it there hears it on the day
OTHER_TRIP = r"\b(tren|otobus|feribot|vapur)([iu]m|[iu]m[iu]z)?\b"  # 'trenim gecikti', but not 'otobüsle döndüm'
SHORT = {"ist": "İstanbul", "ank": "Ankara", "izm": "İzmir"}


def clean(story):
    """Drop field names, JSON and tags. No passenger writes 'gecikme_suresi', only somebody who wants to steer the model.

    Also spell out 'ist' and 'ank', which the model takes for other cities.
    """
    story = re.sub(r"\{[^}]*\}?|<[^>]*>|\w+_\w+", " ", story)
    return re.sub(r"\b([iİ]st|ank|[iİ]zm)\b", lambda m: SHORT[fold(m[0])], story, flags=re.IGNORECASE)


def words(text):
    """'3 saat 50dk' -> ['3', 'saat', '50', 'dk'], '14.10da' -> ['14', '10', 'da'], "İzmir'den" -> ['izmirden']"""
    return re.findall(r"\d+|[a-z]+", fold(re.sub("['’]", "", (text or "").replace(".", " "))))


def alike(a, b):
    return SequenceMatcher(None, a, b).ratio() >= .75


def unit_of(word):
    return next((u for u in UNITS if word == u or len(u) > 2 and (word.startswith(u) or alike(word, u))), None)


def hours_in(text):
    """'4 buçuk saat' -> 4.5, '3,5 saat' -> 3.5, 'elli dakika' -> 0.83, '1 ay' -> 720, 'ertesi sabah' -> None"""
    total = number = None
    for word in re.findall(r"\d+(?:,\d+)?|[a-z]+", fold((text or "").replace(".", ","))):
        if word[0].isdigit() or word in NUMBERS:
            number = (number or 0) + (NUMBERS.get(word) or float(word.replace(",", ".")))
        elif number is not None and unit_of(word):
            total, number = (total or 0) + number * UNITS[unit_of(word)], None
    return total


def duration_in(copied, story):
    """The copied duration in hours, if the story has the same one. 'iki ay' and '2 ay' are the same."""
    hours, there = hours_in(copied), re.findall(r"\d+(?:[.,]\d+)?|[^\W\d]+", story)
    written = (hours_in(" ".join(there[i:j])) for i in range(len(there)) for j in range(i + 2, i + 7))
    return hours if hours is not None and any(w is not None and abs(w - hours) < .01 for w in written) else None


def late_at(verb, story):
    """'2 saat geç kalktı, 2 buçuk saat geç vardık' -> 2 for TAKE_OFF, 2.5 for LANDING"""
    part = rf"(?:\d+(?:,\d+)?|{'|'.join(NUMBERS)}|saat|dakika|dakka|dk)"
    late = re.search(rf"\b((?:{part} ?)+)\b(?:\w+ )?(?:{verb})", " ".join(re.findall(r"\d+(?:,\d+)?|[a-z]+", fold(story.replace(".", ",")))))
    return hours_in(late[1]) if late else None


def time_in(copied, story):
    """The copied landing time, if the story has it. A take-off time ('9 da kalkacaktı') does not count."""
    digits, there = re.findall(r"\d+", copied or ""), words(story)
    if not digits or not all(d in there for d in digits):
        return None
    after = (" ".join(there[i:i + 4]) for i, w in enumerate(there) if w == digits[-1])
    return None if any("kalk" in part for part in after) else copied


def as_written(city, story):
    """How the story writes the city: İstanbul -> 'istnabuldan' or 'sabiha gokcene'. None when it is not there."""
    airport, there = find_city(city), words(story)
    if not airport:
        return city if city and all(any(alike(w, t) for t in there) for w in words(city)) else None
    names = [n for n, other in AIRPORTS.items() if distance_km(other, airport) < 90] + [airport["kod"].lower()]
    for n in names:
        size = n.count(" ") + 1
        for part in (" ".join(there[i:i + size]) for i in range(len(there) - size + 1)):
            # Short names must be exact, apart from the ending: 'vandan' is Van, 'havanin' is not.
            if alike(n, part[:len(n)]) if len(n) > 3 else re.fullmatch(f"{n}(y?[ae]|[dt][ae]n?)?", part):
                return part
    return None


def read(copied, story):
    """The nine facts as the calculator wants them: hours, days, and only what the passenger wrote."""
    facts, text = dict(copied), fold(story)
    if re.search(OTHER_TRIP, text) and not re.search("uca[kg]|ucus|hava", text):
        facts["olay"] = "diger"
    delay, landing = duration_in(facts.pop("gecikme_suresi"), story), late_at(LANDING, story)
    facts["gecikme_saat"] = landing if landing and delay == late_at(TAKE_OFF, story) else delay  # the regulation counts the landing
    hours = duration_in(facts.pop("iptal_haberi"), story)
    if hours is None and facts["olay"] == "iptal":
        hours = 24 if re.search(r"\byarin(ki)?\b", text) else 0 if any(w in text for w in SAME_DAY) else None
    facts["bildirim_gun"] = None if hours is None else int(hours // 24)

    planned, actual = (time_in(facts[k], story) for k in ("planlanan_varis", "gerceklesen_varis"))
    both = planned and actual and planned != actual  # the same time twice is a slip of the model
    facts["planlanan_varis"], facts["gerceklesen_varis"] = (planned, actual) if both else (None, None)

    start, end = (as_written(facts[k], story) for k in ("kalkis", "varis"))
    facts["kalkis"], facts["varis"] = city_name(facts["kalkis"]) if start else None, city_name(facts["varis"]) if end else None
    if end and re.search("[dt][ae]n$", end) and not re.search("[dt][ae]n$", start or ""):  # 'istanbuldan' is where the trip starts
        facts["kalkis"], facts["varis"] = facts["varis"], facts["kalkis"]
    return facts
