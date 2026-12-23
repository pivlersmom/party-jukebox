"""In welchem Raum ist die Person? – für Sprachbefehle vom Handy (freiwillig, abschaltbar)

Lernkarte – so läuft es:
  ESPresense (kleine Bluetooth-Empfänger in den Räumen) sieht Handy oder Uhr → Home Assistant hat je Person einen Sensor, dessen Zustand
  der Raum ist („Küche“) → JUKEIT sucht den Lautsprecher zu diesem Raum.
Bluetooth springt gern zwischen zwei Räumen hin und her. Darum zählt nicht der letzte Wert, sondern wo die Person in der letzten Minute
am längsten war; die jüngsten Sekunden zählen mehr. Nach einem Raumwechsel steht der neue Raum so nach rund 20 Sekunden fest.
"""
import datetime
import re

import voice

WINDOW = 60.0                                                # Sekunden, die zählen
AWAY = {"", "not home", "abwesend", "away", "unknown", "unavailable", "home", "none", "unterwegs"}
# offene Wohnräume: Hat das Esszimmer keinen eigenen Lautsprecher, ist das Wohnzimmer gemeint (auf der Seite änderbar)
NEAR = {"esszimmer": ("wohnzimmer", "living room"), "essbereich": ("wohnzimmer",), "dining": ("living room", "wohnzimmer")}


def clean(state):
    """„kueche_esp_presence“ → „küche“; abwesend oder unbekannt → leer."""
    s = re.sub(r"_?esp(?:resense)?(?:_presence)?(?=_|$)", "", str(state or "").strip().lower())
    s = voice.norm(s.replace("_", " "))
    s = re.sub(r"\bkueche\b", "küche", re.sub(r"\bbuero\b", "büro", s))
    return "" if s in AWAY or s.startswith("zuhause") else s


def fits(room, word):
    """Passt der Raum zum Wort eines Lautsprechers? „fitnessraum“ zu „fitness“, „badezimmer“ zu „bad“."""
    return room == word or room.startswith(word) and (len(word) >= 4 or room[len(word):] in ("ezimmer", "zimmer"))


def speaker(room, entries, table=None):
    """Lautsprecher zum Raum → Kennung oder leer. table: was auf der Seite von Hand eingetragen ist („-“ = keiner)."""
    if not room:
        return ""
    if (table or {}).get(room):
        return "" if table[room] == "-" else table[room]
    for test in (lambda w: w == room, lambda w: fits(room, w)):
        for e in entries:
            if any(test(w) for w in voice.called(e)):
                return e["player"]
    for k, others in NEAR.items():
        if room.startswith(k):
            for o in others:
                hit = next((e["player"] for e in entries if o in voice.called(e)), "")
                if hit:
                    return hit
    return ""


def longest(rows, now, key):
    """rows: [(Zeit, Zustand), …] nach Zeit sortiert → key(Zustand), der in der letzten Minute überwog. Jüngere Zeit zählt mehr."""
    start, sums = now - WINDOW, {}
    for i, (t, state) in enumerate(rows):
        a, b = max(t, start), min(rows[i + 1][0] if i + 1 < len(rows) else now, now)
        if b > a:
            x, y = (a - start) / WINDOW, (b - start) / WINDOW
            k = key(state)
            sums[k] = sums.get(k, 0) + y * y - x * x
    return max(sums, key=sums.get) if sums else ""


def rows_of(data):
    """Antwort der Verlaufs-Schnittstelle von Home Assistant → [(Zeit, Zustand), …]."""
    out = []
    for r in (data or [[]])[0] if data else []:
        try:
            t = datetime.datetime.fromisoformat(str(r.get("last_changed") or r.get("last_updated")).replace("Z", "+00:00")).timestamp()
        except ValueError:
            continue
        out.append((t, str(r.get("state") or "")))
    return sorted(out, key=lambda x: x[0])


def guess(name, sensors):
    """Sensor zur Person vorschlagen: „sensor.max_raum“ vor „sensor.esp_room_max_handy“."""
    n = re.sub(r"\W+", "_", voice.norm(name).split(" ")[0].replace("ä", "a").replace("ö", "o").replace("ü", "u"))
    hits = [s["id"] for s in sensors if n and re.search(r"(?:\.|_)" + re.escape(n) + r"s?(?:_|$)", s["id"])]
    return min(hits, key=lambda x: (not re.fullmatch(r"sensor\." + re.escape(n) + r"_(?:raum|room|area|bereich)", x), len(x))) if hits else ""
