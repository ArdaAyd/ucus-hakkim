"""The tool the language model calls.

A language model can read a messy story, but it cannot be trusted with exact
arithmetic or exact law. So the model only fills in the arguments, and this
file applies the regulation (SHY-YOLCU, last amended 10 December 2024).
"""
import json
import math
import re
from pathlib import Path

REFUND = "bilet iadesi ya da başka bir uçuş"
REFUND_DELAY = "uçmaktan vazgeçtiysen bilet iadesi ya da başka bir uçuş"
CARE = "beklerken ücretsiz yemek ve içecek, gece kaldıysan otel"


def fold(text):
    """Lower case without Turkish letters, because many passengers type 'Diyarbakir' or 'munih'."""
    return text.replace("İ", "i").lower().translate(str.maketrans("çğıöşü", "cgiosu", ".")).replace("'", " ").strip()


CITIES = json.loads((Path(__file__).parent.parent / "data" / "airports.json").read_text("utf-8"))
AIRPORTS = {fold(city): airport for city, airport in CITIES.items()}
CODES = {airport["kod"].lower(): airport for airport in AIRPORTS.values()}
# One Turkish name for each airport: {"IST": "İstanbul", ...}
NAMES = {airport["kod"]: " ".join(w[0].replace("i", "İ").upper() + w[1:] for w in city.split())
         for city, airport in reversed(CITIES.items())}
CITY_NAMES = sorted(NAMES.values(), key=fold)  # offered while the passenger types


def find_city(name):
    """'İzmir Adnan Menderes', 'izmir' or 'ADB' -> the airport record of İzmir, or None."""
    key = fold(name or "")
    for text in (key, re.sub(r"(y?[ae]|[dt][ae]n?)$", "", key)):  # 'munihe' -> 'munih'
        # The longest city name found inside the text wins ("new york jfk" -> "new york").
        hits = [city for city in AIRPORTS if f" {city} " in f" {text} "]
        if hits:
            return AIRPORTS[max(hits, key=len)]
    return CODES.get(key)


def city_name(text):
    """'london' -> 'Londra'. A city without an airport in the list stays as it was typed."""
    airport = find_city(text)
    return NAMES[airport["kod"]] if airport else text


def distance_km(a, b):
    """Great-circle distance, the method Article 8(5) asks for."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a["enlem"], a["boylam"], b["enlem"], b["boylam"]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def minutes_of(time):
    """'14.10' -> 850, '8 buçuk' -> 510, None -> None"""
    t = re.search(r"(\d{1,2})(?:[.: ](\d{2}))?", time or "")
    return int(t[1]) * 60 + int(t[2] or 30 * ("buçuk" in time or "bucuk" in time)) if t else None


def hours_late(planned, actual):
    """'14.10' and '18.40' -> 4.5. Landing past midnight counts as the next day.

    '9' and '1' -> 4, because people also say one o'clock when they mean 13.00.
    """
    start, end = minutes_of(planned), minutes_of(actual)
    if start is None or end is None:
        return None
    exact = all(re.search(r"\d[.: ]\d", t) for t in (planned, actual))
    return (end - start) % (60 * (24 if exact else 12)) / 60


def duration(hours):
    """4.5 -> '4 saat 30 dakika'"""
    hours, minutes = divmod(round(hours * 60), 60)
    return " ".join([f"{hours} saat"] * bool(hours) + [f"{minutes} dakika"] * bool(minutes)) or "0 saat"


def hak_hesapla(olay, kalkis=None, varis=None, gecikme_saat=None, planlanan_varis=None, gerceklesen_varis=None,
                bildirim_gun=None, neden="belirtilmedi", havayolu="belirtilmedi"):
    """Work out what the regulation gives this passenger.

    durum: "var" (compensation is due), "yok" (it is not), "eksik" (one fact is
    missing, `soru` asks for it) or "kapsam_disi" (another rule book applies).
    """
    route, km = None, None
    late = hours_late(planlanan_varis, gerceklesen_varis)
    late = gecikme_saat if late is None else late
    notice = bildirim_gun

    def answer(durum, gerekce, maddeler, tutar=0, haklar=(), **more):
        return {"durum": durum, "tutar": tutar, "gerekce": gerekce, "maddeler": maddeler, "haklar": list(haklar),
                "rota": route, "mesafe_km": km, "gecikme_saat": late, "gecikme": None if late is None else duration(late), **more}

    def ask(field, question, maddeler):
        return answer("eksik", question, maddeler, None, alan=field, soru=question)

    if olay == "diger":
        return answer("kapsam_disi", "Yazdıklarında gecikme, iptal ya da uçağa alınmama göremedim. "
                      "Nereden nereye uçtuğunu ve ne olduğunu yazarsan hesaplarım. Bavul ve ikram şikâyetleri bu yönetmelikte yok.", [1])

    a, b = find_city(kalkis), find_city(varis)
    for city, name, field, question in ((a, kalkis, "kalkis", "Hangi şehirden kalkıyordun?"), (b, varis, "varis", "Hangi şehre uçuyordun?")):
        if not city:
            return ask(field, f"{name} için bir havalimanı bulamadım. {question}" if name else question, [8])
    route, km = [a["kod"], b["kod"]], round(distance_km(a, b))
    domestic = a["ulke"] == b["ulke"] == "TR"

    # Article 2: every flight from Turkey, but only Turkish airlines on the way in.
    if "TR" not in (a["ulke"], b["ulke"]):
        return answer("kapsam_disi", "Uçuşun Türkiye'den kalkmıyor ve Türkiye'ye gelmiyor.", [2])
    if a["ulke"] != "TR" and havayolu == "belirtilmedi":
        return ask("havayolu", "Havayolu Türk şirketi miydi?", [2])
    if a["ulke"] != "TR" and havayolu == "yabanci":
        return answer("kapsam_disi", "Yabancı bir havayolunun Türkiye'ye gelen uçuşu bu yönetmeliğe girmiyor. "
                      "Avrupa Birliği'nden kalktıysan AB'nin 261/2004 sayılı kuralına bakabilirsin.", [2])

    if neden == "yolcu_kaynakli":
        return answer("yok", "Uçağa binmemenin sebebi havayolu değil, bu durumda tazminat ödenmiyor.", [4, 13])
    if olay == "ucaga_alinmama" and neden == "belirtilmedi":
        return ask("neden", "Seni uçağa neden almadılar?", [4, 5])
    if olay == "ucaga_alinmama" and neden == "olaganustu":  # Article 4(n)
        return answer("yok", "Yolcu sağlık ya da güvenlik gibi haklı bir sebeple uçağa alınmadıysa tazminat ödenmiyor.", [4])

    # Article 8: how much, by distance.
    band = 0 if domestic or km <= 1500 else 1 if km <= 3500 else 2
    full = 100 if domestic else (250, 400, 600)[band]

    if olay == "gecikme":
        if late is None:
            return ask("gecikme_saat", "Varış yerine kaç saat geç ulaştın?", [7])
        rights = [CARE] * (late >= 2 + band) + [REFUND_DELAY] * (late >= 5)
        if neden == "olaganustu":
            return answer("yok", "Kötü hava ya da grev gibi olağanüstü hallerde tazminat ödenmiyor.", [4, 7, 10], haklar=rights)
        if late < 3:
            return answer("yok", f"Varış yerine {duration(late)} geç ulaştın, tazminat için en az 3 saat gerekiyor.", [7, 10], haklar=rights)
        arrival = "Havayolundan kaynaklanan bir sebeple varış" if neden == "teknik_operasyonel" else "Varış"
        return answer("var", f"{arrival} yerine {duration(late)} geç ulaştın. Tazminat 3 saatte başlıyor.", [7, 8, 9, 10],
                      full, [CARE] * (late >= 2 + band) + [REFUND_DELAY], sarta_bagli=neden == "belirtilmedi")

    if olay == "iptal":
        if neden == "olaganustu":
            return answer("yok", "İptal kötü hava ya da grev gibi olağanüstü bir halden kaynaklandı, bu durumda tazminat ödenmiyor.",
                          [4, 6, 9, 10], haklar=[REFUND, CARE])
        if notice is None:
            return ask("bildirim_gun", "İptali uçuştan kaç gün önce öğrendin? Aynı günse 0 yaz.", [6])
        if notice >= 14:
            return answer("yok", f"Havayolu iptali {notice:g} gün önceden haber verdi, iki hafta önceden haber vermesi yetiyordu.",
                          [6, 9], haklar=[REFUND])
        if late is not None and late <= (4 if notice >= 7 else 2):
            return answer("yok", f"Verdikleri yeni uçuş seni planlanandan {duration(late)} sonra ulaştırdı. Bu kadar yakın bir uçuşta tazminat ödenmiyor.",
                          [6, 9, 10], haklar=[REFUND, CARE])
        when = f"uçuşa {notice:g} gün kala" if notice else "aynı gün"
        reason, articles = f"İptali {when} haber verdiler, oysa en az iki hafta önce haber vermeleri gerekiyordu.", [6, 8, 9, 10]
    else:
        reason, articles = "Biletin olduğu halde uçağa alınmadın.", [5, 8, 9, 10]

    # Article 8(3): a quick replacement flight lets the airline pay half.
    half = late is not None and late <= 2 + band
    if half:
        reason += " Yeni uçuş az geciktiği için havayolu tutarı yarıya indirebiliyor."
    return answer("var", reason, articles, full // 2 if half else full, [REFUND, CARE],
                  sarta_bagli=olay == "iptal" and neden == "belirtilmedi")
