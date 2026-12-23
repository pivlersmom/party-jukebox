"""
Strobe-Stellen im Voraus aus der Wellenform des Titels lesen.

Music Assistant kennt von jedem Titel die Wellenform – die Balken, die man in der Oberfläche über der Zeitleiste sieht
(Befehl "audio_analysis/wave_form": 1800 Werte von 0 bis 1 über die ganze Länge). Einen Aufbau erkennt man darin mit
bloßem Auge: Die Balken werden über mehrere Sekunden stetig höher, dann steht alles auf Anschlag.

    ▁▁▁▁▂▂▃▃▄▅▆▇███████        ← hier soll es blitzen (während die Balken steigen), mit dem Anschlag ist Schluss
        └─ Aufbau ─┘└ voll

Vorteil gegenüber dem Mithören: Wir wissen schon beim Titelstart, wann die Aufbauten kommen – das Strobe kann
WÄHREND des Aufbaus laufen und genau auf dem Einsatz enden. (Mithören merkt den Aufbau erst, wenn er vorbei ist.)

WaveCues holt je Lautsprecher die Wellenform des laufenden Titels, sucht die Aufbauten und sagt den Lampen,
ob an der aktuellen Stelle des Titels gerade einer läuft.
"""
import asyncio
import base64
import bisect
import json
import logging
import math
import os
import re
import sqlite3
import time
from collections import deque

log = logging.getLogger("jukebox")

MIN_RISE = 0.22            # so viel müssen die Balken im Aufbau steigen (Skala 0..1)
MIN_FIT = 0.70             # wie gleichmäßig der Anstieg sein muss (1 = schnurgerade)
MAX_STROBE_S = 12.0        # höchstens so lange blitzen, auch wenn der Aufbau länger ist


def envelope(wave, bin_s):
    """Hüllkurve: Die Rohwerte springen mit jedem Schlag auf und ab. Je Stelle den höchsten Wert im Umkreis von 0,7 s
    nehmen (= Oberkante der Balken) und über 1 s glätten."""
    n = len(wave)
    r = max(1, int(round(0.7 / bin_s)))
    top = [max(wave[max(0, i - r):i + r + 1]) for i in range(n)]
    s = max(1, int(round(0.5 / bin_s)))
    return [sum(top[max(0, i - s):i + s + 1]) / len(top[max(0, i - s):i + s + 1]) for i in range(n)]


def line_fit(y):
    """Gerade durch die Werte legen: (Anstieg über die ganze Strecke, Güte 0..1)."""
    n = len(y)
    mx, my = (n - 1) / 2, sum(y) / n
    sxx = sum((i - mx) ** 2 for i in range(n))
    sxy = sum((i - mx) * (v - my) for i, v in enumerate(y))
    syy = sum((v - my) ** 2 for v in y)
    if sxx == 0 or syy == 0:
        return 0.0, 0.0
    slope = sxy / sxx
    return slope * (n - 1), (sxy * sxy) / (sxx * syy)


def hills(wave, duration):
    """Berg und Tal der Wellenform für die Helligkeit: 0 = flachste Stellen dieses Titels, 1 = höchste.
    Lernkarte: Jeder Titel ist anders laut abgemischt. Darum zählt nicht die Höhe selbst, sondern der Vergleich mit den übrigen
    Stellen DESSELBEN Titels. Ist er durchgehend gleich hoch (Unterschied kleiner als 0,35), bleibt das Licht einfach hell."""
    if not wave or not duration:
        return []
    env = envelope(wave, duration / len(wave))
    srt = sorted(env)
    lo, hi = srt[int(len(srt) * 0.05)], srt[int(len(srt) * 0.90)]
    span = max(0.35, hi - lo)
    return [max(0.0, min(1.0, 1.0 - (hi - x) / span)) for x in env]


def find_builds(wave, duration):
    """Aufbauten suchen → Liste (Start, Ende) in Sekunden: die Strecke, auf der geblitzt wird.
    Ein Aufbau: über 4–16 s steigen die Balken gleichmäßig um mindestens MIN_RISE, fangen dabei klar unter „voll“ an
    und enden nahe „voll“."""
    n = len(wave)
    if n < 50 or not duration or duration < 30:
        return []
    bin_s = duration / n
    env = envelope(wave, bin_s)
    full = sorted(env)[int(n * 0.9)]                                 # was in diesem Titel „voll“ ist
    sec = max(1, int(round(1.0 / bin_s)))                           # so viele Werte sind 1 s
    marks = [False] * n
    for win_s in (4, 6, 8, 12, 16):
        w = int(round(win_s / bin_s))
        if w < 6 or w >= n:
            continue
        step = max(1, w // 8)
        for a in range(0, n - w, step):
            seg = env[a:a + w]
            rise, fit = line_fit(seg)
            if not (rise >= MIN_RISE and fit >= MIN_FIT and seg[0] <= 0.7 * full and seg[-1] >= 0.75 * full):
                continue
            # Sprung statt Aufbau? Wenn fast der ganze Anstieg innerhalb einer Sekunde passiert, ist es nur ein Einsatz
            # (leise Strophe → voller Refrain) – kein Aufbau, also kein Strobe.
            jump = max(seg[k + sec] - seg[k] for k in range(len(seg) - sec))
            if jump > 0.45 * rise:
                continue
            for i in range(a, a + w):
                marks[i] = True
    shift = 0.7                                                      # die Hüllkurve „sieht“ 0,7 s voraus – wieder abziehen
    out, i = [], 0
    while i < n:
        if not marks[i]:
            i += 1
            continue
        j = i
        while j < n and marks[j]:
            j += 1
        top = max(env[i:j])
        end = next(k for k in range(i, j) if env[k] >= 0.95 * top)   # oben angekommen = Ende des Aufbaus (der Einsatz)
        low = min(env[i:end + 1])
        start = max(k for k in range(i, end + 1) if env[k] <= low + 0.12 * (top - low))   # dort beginnt der Anstieg wirklich
        a, b = start * bin_s + shift, end * bin_s + shift
        if b - a >= 3.0:
            out.append((round(max(a, b - MAX_STROBE_S), 1), round(b, 1)))
        i = j + 1
    merged = []
    for a, b in out:                                                 # Aufbauten, die fast aneinanderstoßen, zusammenlegen
        if merged and a - merged[-1][1] < 2.0:
            merged[-1] = (merged[-1][0], b)
        else:
            merged.append((a, b))
    return merged


def find_drops(d, duration, bars=4):
    """Aufbauten vor einem Bass-Einsatz suchen – aus den Band-Kurven der Analyse → Liste (Start, Ende) in Sekunden.
    Lernkarte: Die Wellenform allein findet nur Aufbauten, bei denen es insgesamt lauter wird. In elektronischer Musik
    läuft es meist anders: Der Bass setzt aus, oben wirbelt und zischt es weiter (Trommelwirbel, Riser) – und dann
    knallt der Bass auf der Eins wieder rein. Die Gesamt-Lautstärke macht dabei nur einen Sprung, keine Rampe.
    Darum suchen wir hier genau dieses Muster in der Bass-Kurve:
      1. Bass mindestens 4 s lang weg (unter 35 % von „voll“)
      2. dann schlagartig wieder da (über 70 %)
      3. in den Takten davor ist oben herum etwas los (keine Stille)
    Geblitzt wird die letzten `bars` Takte vor dem Einsatz (bei kürzerer Pause: die ganze Pause), Ende genau auf dem Einsatz."""
    low, high = d.get("low"), d.get("high") or d.get("mid")
    if not low or not duration or len(low) < 100:
        return []
    n = len(low)
    bin_s = duration / n
    k = max(1, int(round(0.5 / bin_s)))
    sm = lambda c: [sum(c[max(0, i - k):i + k + 1]) / len(c[max(0, i - k):i + k + 1]) for i in range(n)]
    L = sm(low)
    full = sorted(L)[int(n * 0.9)]
    if full < 12:                                                    # Titel fast ohne Bass: nichts zu erkennen
        return []
    H = sm(high) if high else None
    h_mid = sorted(H)[n // 2] if H else 0
    beats, ones = d.get("beats") or [], d.get("downbeats") or []
    bar_s = (ones[len(ones) // 2] - ones[len(ones) // 2 - 1]) if len(ones) > 4 else (4 * (beats[len(beats) // 2] - beats[len(beats) // 2 - 1]) if len(beats) > 4 else 2.0)
    bar_s = min(4.0, max(1.2, bar_s))
    out, i, gone = [], 0, None
    while i < n:
        if L[i] < 0.35 * full:
            gone = i if gone is None else gone
        elif L[i] > 0.7 * full:
            if gone is not None and (i - gone) * bin_s >= 4.0:
                # schlagartig? Von „weg“ bis „da“ höchstens 1,5 s
                j = i
                while j > gone and L[j] >= 0.35 * full:
                    j -= 1
                if (i - j) * bin_s <= 1.5:
                    t = (j + 1) * bin_s
                    if ones:                                         # der Einsatz liegt auf einer Eins: dorthin rücken
                        near = min(ones, key=lambda x: abs(x - t))
                        if abs(near - t) < bar_s / 2:
                            t = near
                    a = max(gone * bin_s, t - bars * bar_s)
                    lo_i, hi_i = int(a / bin_s), max(int(a / bin_s) + 1, int(t / bin_s))
                    busy = (sum(H[lo_i:hi_i]) / (hi_i - lo_i)) if H else 255
                    # Lernkarte: Bei „Catch Me“ blitzte es vor einer Stelle, an der der Bass nur dünner war (ein Drittel),
                    # nicht weg. Vor einem echten Einsatz ist der Bass kurz davor wirklich abgeschaltet – das verlangen
                    # wir jetzt: in den letzten 4 s vor dem Einsatz muss er einmal unter 18 % fallen.
                    tail = L[max(gone, j - int(4.0 / bin_s)):j + 1]
                    cut = min(tail) <= 0.18 * full if tail else False
                    if t - a >= 2.0 and busy >= 0.4 * h_mid and t > 8.0 and cut:
                        out.append((round(a, 2), round(t, 2)))
            gone = None
        i += 1
    return out


def merge_spans(spans, gap=1.0):
    out = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] < gap:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def join_builds(ramps, drops):
    """Strobe-Stellen aus beiden Erkennungen zusammenführen.
    Lernkarte: „Lauter werdend“ kommt aus der groben Wellenform (ein Punkt ≈ 1 s), „vor Bass-Einsatz“ aus der Analyse und
    ist auf den Schlag genau. Früher zählte bei Überschneidung das spätere Ende – der Strobe lief dann bis zu 2 s über
    den Einsatz hinaus. Jetzt gilt: Kennt die Analyse den Bass-Einsatz, endet der Strobe genau dort."""
    out = []
    for a, b in merge_spans(list(ramps) + list(drops)):
        ends = [db for da, db in drops if da < b and db > a]
        out.append((a, max(ends) if ends else b))
    return [(a, b) for a, b in out if b - a >= 1.0]


def sketch(wave, duration, per_s=3.0):
    """Wellenform als Ziffernzeile fürs Protokoll (0 = still, 9 = voll, ein Zeichen je 3 s) – zum Vergleichen mit der Oberfläche."""
    n = len(wave)
    if not n or not duration:
        return ""
    env = envelope(wave, duration / n)
    k = max(1, int(round(per_s / (duration / n))))
    return "".join(str(min(9, int(max(env[i:i + k]) * 10))) for i in range(0, n, k))


# ---------------------------------------------------------------------------------------------------------------------
# Licht-Profile nach Musikrichtung
#
# Music Assistant kennt zu vielen Titeln die Richtung (kommt vom Anbieter, z. B. Tidal: "Schlager", "Pop") und das Tempo.
# Daraus wählen wir ein Profil – angelehnt an das, was in der Lichttechnik üblich ist:
#   Elektro:  kräftige Neonfarben, alles hart auf den Beat, Strobe gezielt an den Höhepunkten
#   Rock:     warme Farben und Weiß, kräftige Akzente, Wechsel eher phrasenweise
#   Ruhiges:  warme, weiche Töne, langsame Wechsel, kein Strobe
# Felder:
#   colors  Farbfolge als (Farbton 0..1, Sättigung 0..1) – 0 = rot, 0,33 = grün, 0,66 = blau; Sättigung 0 = weiß
#   bars    alle wie viele Takte die Farbe wechselt
#   flash   wie stark das Aufblitzen auf den Schlag ist (0..1)
#   decay   wie lange ein Blitz nachklingt (Sekunden)
#   strobe  Strobe im Aufbau erlaubt?
# Strobe gibt es nur bei elektronischer Musik (Aufbau → Drop). Bei Schlager, Pop, Rock oder unbekannter Richtung wirkt es fehl am Platz.
PROFILES = {
    "standard": {"name": "Standard", "colors": [(h / 6.0 + 0.02, 1.0) for h in (0, 1, 2, 3, 4, 5)], "bars": 1, "flash": 1.0, "decay": 0.18, "strobe": False},
    "elektro":  {"name": "Elektro", "colors": [(0.83, 1.0), (0.55, 1.0), (0.33, 1.0), (0.97, 1.0), (0.66, 1.0), (0.14, 1.0)], "bars": 1, "flash": 1.0, "decay": 0.15, "strobe": True, "swell": True},
    "party":    {"name": "Schlager/Party", "colors": [(0.0, 1.0), (0.11, 1.0), (0.90, 1.0), (0.33, 1.0), (0.16, 1.0), (0.58, 1.0)], "bars": 1, "flash": 0.9, "decay": 0.2, "strobe": False},
    "partymix": {"name": "Schlager-Remix", "colors": [(0.0, 1.0), (0.11, 1.0), (0.90, 1.0), (0.33, 1.0), (0.16, 1.0), (0.58, 1.0)], "bars": 1, "flash": 0.9, "decay": 0.2, "strobe": True},
    "pop":      {"name": "Pop", "colors": [(0.90, 0.85), (0.55, 0.85), (0.12, 0.85), (0.75, 0.85), (0.45, 0.85)], "bars": 2, "flash": 0.75, "decay": 0.22, "strobe": False},
    "rock":     {"name": "Rock", "colors": [(0.0, 1.0), (0.07, 1.0), (0.10, 0.25), (0.0, 1.0), (0.62, 1.0), (0.10, 0.25)], "bars": 2, "flash": 0.95, "decay": 0.2, "strobe": False},
    "hiphop":   {"name": "Hip-Hop", "colors": [(0.78, 1.0), (0.66, 1.0), (0.0, 1.0)], "bars": 4, "flash": 1.0, "decay": 0.32, "strobe": False},
    "ruhig":    {"name": "Ruhig", "colors": [(0.08, 0.9), (0.05, 0.8), (0.11, 0.7), (0.60, 0.6)], "bars": 4, "flash": 0.3, "decay": 0.5, "strobe": False},
}
# Lernkarte – Farben im Lounge-Modus
#   Erst waren es je Musikstimmung nur drei Farben – das wirkte auf Dauer eintönig. Jetzt ist es ein WEG durch den Farbkreis mit sechs
#   bis sieben Farben: Nachbarn auf dem Weg liegen nah beieinander, dann ist auch jede Mischung dazwischen schön. (Bernstein und Petrol
#   liegen sich gegenüber: Die Mitte wäre ein fahles Grün. Darum springt der Weg am Ende nicht zurück, sondern läuft dieselbe Strecke wieder heim.)
WARM, AMBER, COPPER, ROSE, MAGENTA = (0.09, 0.50), (0.07, 0.95), (0.03, 0.95), (0.95, 0.70), (0.88, 0.90)
VIOLET, BLUE, PETROL = (0.76, 0.90), (0.62, 0.95), (0.50, 1.0)
GOLD, MINT, RED = (0.12, 0.90), (0.42, 0.85), (0.99, 0.95)
LOUNGE_COLORS = {
    "standard": (GOLD, COPPER, ROSE, MAGENTA, VIOLET, BLUE, PETROL),
    "elektro":  (MINT, PETROL, BLUE, VIOLET, MAGENTA, ROSE, COPPER),
    "party":    (GOLD, AMBER, COPPER, ROSE, MAGENTA, VIOLET, BLUE),
    "partymix": (GOLD, COPPER, ROSE, MAGENTA, VIOLET, BLUE, PETROL),
    "pop":      (COPPER, ROSE, MAGENTA, VIOLET, BLUE, PETROL, MINT),
    "rock":     (GOLD, AMBER, COPPER, RED, MAGENTA, VIOLET),
    "hiphop":   (PETROL, BLUE, VIOLET, MAGENTA, ROSE, COPPER),
    "ruhig":    (WARM, AMBER, COPPER, ROSE, VIOLET, BLUE),
}
for _k, _v in LOUNGE_COLORS.items():
    PROFILES[_k]["lounge"] = _v + _v[-2:0:-1]                        # hin und wieder zurück

# Stichwörter in der Richtungs-Angabe → Profil. Reihenfolge zählt: das erste passende gewinnt.
GENRE_WORDS = [
    ("ruhig", ("ballad", "acoustic", "akustik", "singer", "songwriter", "classical", "klassik", "jazz", "ambient", "chill", "lounge", "folk", "blues", "soul", "piano", "soundtrack", "meditation", "sleep")),
    ("hiphop", ("hip-hop", "hip hop", "hiphop", "rap", "trap", "r&b", "rnb", "grime", "reggaeton", "afrobeat")),
    ("rock", ("rock", "metal", "punk", "grunge", "hardcore", "alternative", "indie")),
    ("party", ("schlager", "volksmusik", "karneval", "kölsch", "koelsch", "party", "ballermann", "mallorca", "après", "apres", "fasching")),
    ("elektro", ("electro", "elektro", "dance", "house", "techno", "edm", "trance", "drum", "dubstep", "club", "hardstyle", "rave", "garage", "disco", "eurodance")),
    ("pop", ("pop", "latin", "k-pop", "charts")),
]


def pick_profile(genres, bpm=None, name="", energy=None):
    """Aus den Richtungs-Angaben (und notfalls Titel-Zusatz/Tempo/Energie) das Profil wählen → (Schlüssel, Grund).
    energy: Energie-Stufe 1..10, die Music Assistant ab 2.11 je Titel mitliefert (None = unbekannt)."""
    text = " | ".join(str(g).lower() for g in genres or [])
    title = str(name or "").lower()
    # Remix/Extended/Club-Mix: tanzbare Fassung – auch wenn der Anbieter „Schlager, Pop“ dazuschreibt, gelten harte Beats
    if any(w in title for w in ("extended", "club mix", "remix", "rmx", "bootleg", "festival mix")) and not any(w in text for w in GENRE_WORDS[0][1]):
        if any(w in text for w in GENRE_WORDS[3][1]):
            return "partymix", "Party-Remix (%s)" % text
        return "elektro", "Remix/Extended%s" % (" (%s)" % text if text else "")
    # Tidal schreibt „R&B/Soul“ an viele Dance-Titel. „Soul“ gilt als ruhig, „R&B“ als Hip-Hop – steht Dance, House & Co. dabei, zählt das nicht
    if any(w in text for w in GENRE_WORDS[4][1]):
        text = " | ".join(g for g in text.split(" | ") if g not in ("r&b/soul", "soul/r&b", "r&b", "soul", "blues")) or text
    for key, words in GENRE_WORDS:
        if any(w in text for w in words):
            return key, text
    if not text and any(w in title for w in GENRE_WORDS[3][1] + ("malle", "saufen", "bier", "playa")):
        return "party", "keine Richtung bekannt, Titel klingt nach Party"
    # Lernkarte: Ohne Richtungs-Angabe hilft die Energie-Stufe von Music Assistant (1 = ganz ruhig … 10 = volle Wucht).
    # Sie sagt mehr als das Tempo allein: eine Ballade mit 120 BPM bleibt ruhig, ein Brett mit 100 BPM nicht.
    if not text and isinstance(energy, (int, float)):
        if energy >= 7 and (not bpm or bpm >= 105):
            return "elektro", "keine Richtung bekannt, Energie %d von 10" % energy
        if energy <= 3:
            return "ruhig", "keine Richtung bekannt, Energie %d von 10" % energy
    if not text and bpm:
        if bpm >= 118:
            return "elektro", "keine Richtung bekannt, Tempo %d" % bpm
        if bpm < 90:
            return "ruhig", "keine Richtung bekannt, Tempo %d" % bpm
    return "standard", text or "keine Richtung bekannt"


# Von Hand gewähltes Licht-Profil je Titel: {Kennung: Profil}. Gespeichert wird es in den Einstellungen des Add-ons (server.py).
# Lernkarte: Die Kennung ist „Interpret|Titel“ in Kurzform statt der Nummer beim Musikdienst – so gilt die Wahl auch,
# wenn derselbe Titel einmal von Tidal und einmal von Spotify kommt.
PICKS = {}


def song_keys(mi, name=""):
    """Kennungen eines Titels: aus den Angaben (Interpret, Titel, Fassung) und aus dem Namen in der Warteschlange („Interpret - Titel (Fassung)“)."""
    flat = lambda x: re.sub(r"[\W_]+", "", str(x or "").lower())
    out, mi = [], mi or {}
    arts = [a for a in mi.get("artists") or [] if isinstance(a, dict)]
    if arts and mi.get("name"):
        out.append(flat(arts[0].get("name")) + "|" + flat(str(mi["name"]) + str(mi.get("version") or "")))
    if " - " in str(name or ""):
        a, t = str(name).split(" - ", 1)
        out.append(flat(a.split("/")[0]) + "|" + flat(t))
    return list(dict.fromkeys(k for k in out if len(k) > 3))


def judge(mi, name="", d=None):
    """Profil aus allem wählen, was über den Titel bekannt ist: Angaben von Music Assistant (mi), sonst die Klang-Analyse (d).
    → (Profil-Schlüssel, Grund, Tempo oder None)
    Lernkarte: Music Assistant liefert das Tempo nicht immer mit. Derselbe Titel war dann einmal „Elektro“ (mit Strobe) und beim
    nächsten Mal „Standard“ (ohne). Fehlt es, rechnen wir es aus den Schlägen der Klang-Analyse aus."""
    am = (mi or {}).get("audio_metadata") or {}
    bpm = am.get("bpm")
    if not bpm and d and len(d.get("beats") or []) >= 24:
        gaps = sorted(b - a for a, b in zip(d["beats"], d["beats"][1:]))
        mid = gaps[len(gaps) // 2]
        bpm = round(60.0 / mid) if mid > 0.2 else None
    mine = next((PICKS[k] for k in song_keys(mi, name) if PICKS.get(k) in PROFILES), None)
    if mine:
        return mine, "von Hand gewählt", bpm
    key, why = pick_profile(((mi or {}).get("metadata") or {}).get("genres") or [], bpm, name, am.get("energy_level"))
    if d and key in ("standard", "elektro") and why.startswith("keine Richtung"):
        # Nur nach dem Tempo geraten: Die Stimmungs-Werte der Analyse dürfen widersprechen
        wild = d.get("arousal")
        if wild is not None and wild < 0.4 and key == "elektro" and not am.get("energy_level"):
            key, why = "standard", why + ", aber laut Analyse ruhig"
    if d and (d.get("acousticness") or 0) > 0.75 and (d.get("arousal") if d.get("arousal") is not None else 1) < 0.35:
        key, why = "ruhig", "laut Analyse akustisch und ruhig"
    return key, why, bpm


# ---------------------------------------------------------------------------------------------------------------------
# Die fertige Klang-Analyse von Music Assistant
#
# Music Assistant hat jeden Titel schon gründlich untersucht (Schläge, Taktanfänge, Gesangs-Kurve, Bass-/Mitten-/
# Höhen-Kurven, Stimmungs-Werte), gibt das aber über seine Schnittstelle nicht heraus. Das freiwillige Zusatz-Add-on
# „JUKEIT Klang-Analyse“ (Ordner jukeit_analyse) holt die Daten ab und legt sie in /share/ma_analyse/analyse.db. Wir lesen hier NUR diese Datei.
# Gibt es sie nicht (z. B. bei anderen Nutzern), läuft alles wie bisher mit Mithören und Schätzen.
ANALYSIS_DB = "/share/ma_analyse/analyse.db"
CURVES = ("wave", "vocal", "low", "low_mid", "mid", "high")


# Camelot-Rad: jede Tonart als Zahl 1–12 plus A (Moll) oder B (Dur) – dieselbe Schreibweise wie in DJ-Programmen (z. B. Engine DJ).
# Nachbarn im Rad passen harmonisch zusammen: gleiche Angabe, eine Zahl daneben, oder gleiche Zahl mit anderem Buchstaben.
_FLAT = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}
_CAM_DUR = {"C": 8, "G": 9, "D": 10, "A": 11, "E": 12, "B": 1, "F#": 2, "C#": 3, "G#": 4, "D#": 5, "A#": 6, "F": 7}
_CAM_MOLL = {"A": 8, "E": 9, "B": 10, "F#": 11, "C#": 12, "G#": 1, "D#": 2, "A#": 3, "F": 4, "C": 5, "G": 6, "D": 7}


def camelot(key, mode):
    """Tonart ("A", "F#", "Bb") + "major"/"minor" → "8A", "11B" … oder None."""
    key = _FLAT.get(str(key or ""), str(key or ""))
    num = (_CAM_DUR if mode == "major" else _CAM_MOLL if mode == "minor" else {}).get(key)
    return "%d%s" % (num, "B" if mode == "major" else "A") if num else None


def load_tags(provider, item_id, path=None):
    """Nur Tempo und Tonart eines Titels aus der Analyse-Datei → {"bpm": 128.0, "key": "9A"} (Werte können fehlen) oder None."""
    path = path or ANALYSIS_DB
    if not provider or item_id is None or not os.path.exists(path):
        return None
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=3)
        try:
            row = None
            for key in dict.fromkeys((str(provider), str(provider).split("--")[0])):
                row = con.execute("SELECT data FROM tracks WHERE provider=? AND item_id=?", (key, str(item_id))).fetchone()
                if row:
                    break
        finally:
            con.close()
        if not row:
            return None
        d = json.loads(row[0])
        bpm = d.get("bpm")
        if not isinstance(bpm, (int, float)) or bpm <= 0:
            beats = [float(x) for x in d.get("beats") or []]
            gaps = sorted(b - a for a, b in zip(beats, beats[1:]) if b > a)
            bpm = 60.0 / gaps[len(gaps) // 2] if len(gaps) >= 15 and gaps[len(gaps) // 2] > 0 else None
        out = {"bpm": round(float(bpm), 1) if bpm else None, "key": camelot(d.get("key"), d.get("mode"))}
        return out if out["bpm"] or out["key"] else None
    except Exception:
        return None


def load_analysis(provider, item_id, path=None):
    """Analyse eines Titels aus der abgelegten Datei lesen → dict oder None.
    Kurven werden zu Bytes (0..255, 1800 Punkte über die Titellänge), beats/downbeats zu Sekunden-Listen."""
    path = path or ANALYSIS_DB
    if not provider or not item_id or not os.path.exists(path):
        return None
    try:
        con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=3)
        try:
            row = None
            for key in dict.fromkeys((str(provider), str(provider).split("--")[0])):   # erst das Konto, dann nur der Anbieter
                row = con.execute("SELECT data FROM tracks WHERE provider=? AND item_id=?", (key, str(item_id))).fetchone()
                if row:
                    break
        finally:
            con.close()
        if not row:
            return None
        d = json.loads(row[0])
        for k in CURVES:
            if isinstance(d.get(k), str):
                d[k] = base64.b64decode(d[k])
        d["beats"] = [float(x) for x in d.get("beats") or []]
        d["downbeats"] = [float(x) for x in d.get("downbeats") or []]
        d["ones"] = {round(x, 3) for x in d["downbeats"]}
        return d
    except (sqlite3.Error, ValueError, TypeError, OSError) as e:
        log.info("Analyse-Datei: %s", e)
        return None


# ---------------------------------------------------------------------------------------------------------------------
# Wann setzt die Stimme ein? (für das weiße Lauflicht)
#
# Lernkarte: Eine eigene Gesangs-Spur gibt es nicht. Wir haben zwei Hinweise und nehmen sie zusammen:
#   1. die Gesangs-Kurve aus der Analyse: „Wie sicher ist hier eine Stimme zu hören?“ – echte Stimm-Erkennung, aber grob
#      (1800 Punkte je Titel, bei 7 Minuten also nur vier je Sekunde). Bei Hall oder Sprechgesang bleibt sie einfach oben.
#   2. der zeitgenaue Songtext (LRC): Beginn jeder Zeile, oft auf einige Zehntel genau. Er kann aber zu einer anderen Fassung gehören.
# Der Text wird darum an der Kurve geprüft und bei Bedarf verschoben. Passt er nicht, zählt nur die Kurve.
def lrc_times(raw):
    """Zeitgenauer Songtext → Beginn jeder Zeile mit Text in Sekunden. Der Text selbst wird nicht behalten."""
    raw = str(raw or "")
    m = re.search(r"\[offset:\s*([+-]?\d+)\]", raw, re.I)
    off, out = int(m.group(1)) / 1000.0 if m else 0.0, set()
    for line in raw.splitlines():
        marks = re.findall(r"\[(\d{1,3}):(\d{1,2}(?:[.:]\d{1,3})?)\]", line)
        text = re.sub(r"\[[^\]]*\]|<[^>]*>", "", line)
        if marks and re.search(r"\w", text):
            for a, b in marks:
                out.add(round(max(0.0, int(a) * 60 + float(b.replace(":", ".")) - off), 2))
    return sorted(out)


def voice_onsets(vocal, dur):
    """Gesangs-Kurve (Bytes) → (Einsätze in Sekunden, Abschnitte mit Stimme [(von, bis)])."""
    n = len(vocal or b"")
    if n < 100 or dur <= 0:
        return [], []
    v, step = [x / 255.0 for x in vocal], dur / n
    at = lambda i, level: (i - 0.5 + (level - v[i - 1]) / max(1e-6, v[i] - v[i - 1])) * step if i else 0.0   # wo zwischen zwei Punkten wird die Marke gekreuzt?
    starts, runs, on, peak, low, i0, first = [], [], False, 0.0, 1.0, 0, 0      # first: Platz des ersten Einsatzes in diesem Abschnitt
    for i, x in enumerate(v):
        if not on and x >= 0.5:
            on, i0, peak, low, first = True, i, x, 1.0, len(starts)
            starts.append(at(i, 0.5))
        elif on and x < 0.3:
            on = False
            if max(v[i0:i]) < 0.6 or (i - i0) * step < 0.3:   # kurzer oder unsicherer Ausreißer
                del starts[first:]
            else:
                # Hier stand starts[-1] – der LETZTE Einsatz im Abschnitt. Die Abschnitte waren dadurch viel zu kurz, und fast jeder
                # Songtext galt als „passt nicht“.
                runs.append((starts[first], i * step))
        elif on:
            peak, low = max(peak, x), min(low, x)
            if x < peak - 0.2:                               # Luft geholt: Kurve sinkt …
                peak, low = x + 0.2, x
            elif low < 0.99 and x - low >= 0.2 and i and v[i - 1] - low < 0.2:       # … und steigt wieder: neuer Einsatz
                starts.append(at(i, low + 0.2))
                peak, low = x, 1.0
    if on:
        runs.append((starts[first], dur))
    return starts, runs


def sung_starts(vocal, dur, lines=()):
    """Beginn der gesungenen Zeilen → (Sekunden-Liste, Herkunft als Text)."""
    onsets, runs = voice_onsets(vocal, dur)
    lines = [t for t in lines if t < dur]
    if not runs:
        return [], "keine Stimme"
    near = lambda t: min(onsets, key=lambda o: abs(o - t)) if onsets else None
    out, src = list(onsets), "Kurve"
    if len(lines) >= 4:
        def hit(s):                                          # wie gut treffen die Zeilen die Einsätze der Kurve, wenn man sie um s verschiebt?
            return sum(math.exp(-((near(t + s) - t - s) ** 2) / 0.08) for t in lines) / len(lines)
        shifts = [k * 0.05 for k in range(-30, 31)]
        best = max(shifts, key=lambda s: hit(s) - 0.02 * abs(s))
        if hit(best) < 0.3 or hit(best) < hit(0.0) + 0.1:    # kein klarer Gewinn: nicht verschieben
            best = 0.0
        # Andere Fassung mit längerem Vorspiel: gleicher Text, nur um Sekunden bis Minuten später. Weit verschieben nur, wenn es wirklich auffällig gut passt.
        if hit(best) < 0.45 and len(lines) >= 6:
            far = max((k * 0.1 for k in range(int(-lines[0] * 10), int((dur - lines[-1]) * 10) + 1)), key=hit, default=0.0)
            if hit(far) >= 0.6 and hit(far) >= hit(best) + 0.2:
                best = far
        moved = [t + best for t in lines]
        inside = sum(1 for t in moved if any(a < t + 1.5 and b > t - 0.3 for a, b in runs)) / len(moved)
        # Viele Einsätze in der Kurve, aber die Zeilen treffen sie nur zufällig: andere Fassung. Wenige Einsätze (Kurve klebt oben): dem Text glauben.
        chance = hit(best) < 0.28 and len(onsets) >= 0.6 * len(moved)
        if inside >= 0.7 and not chance:                     # Text gehört wirklich zu dieser Fassung
            moved = [t for t in moved if any(a < t + 1.5 and b > t - 0.3 for a, b in runs)]
            moved = [near(t) if near(t) is not None and abs(near(t) - t) <= 0.35 else t for t in moved]
            # Wo es Text gibt, zählt nur er: Die Kurve hält auch gesangsähnliche Synthesizer manchmal für eine Stimme.
            # Nach der letzten Zeile (längere Fassung) hilft die Kurve weiter.
            out, src = moved + [o for o in onsets if moved and o > moved[-1] + 4], "Songtext%s" % (" %+.2f s" % best if best else "")
        else:
            src = "Kurve (Songtext passt nicht)"
    res = []
    for t in sorted(max(0.0, x) for x in out):
        if not res or t - res[-1] >= 0.6:
            res.append(t)
    return res, src


def corr(x, y):
    """Wie ähnlich verlaufen zwei Reihen? 1 = gleich, 0 = nichts miteinander zu tun."""
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sx, sy = sum((v - mx) ** 2 for v in x), sum((v - my) ** 2 for v in y)
    return 0.0 if sx <= 0 or sy <= 0 else sum((p - mx) * (q - my) for p, q in zip(x, y)) / math.sqrt(sx * sy)


def smooth(v, r):
    out, s, n = [], [0.0], len(v)
    for x in v:
        s.append(s[-1] + x)
    for i in range(n):
        a, b = max(0, i - r), min(n, i + r + 1)
        out.append((s[b] - s[a]) / (b - a))
    return out


def match_beats(stamps, beats, guess, span=6.0):
    """Welche Stelle im Titel läuft gerade – auf die Millisekunde?
    Lernkarte: Music Assistant meldet die Stelle im Titel nur alle paar Sekunden und ungefähr. Für „welcher Schlag ist
    die Eins“ reicht das nicht. Aber: Die Schläge, die im Licht-Datenstrom ankommen, sind genau die Schläge aus der
    Analyse – mit denselben winzigen Unregelmäßigkeiten in den Abständen. Wir legen die letzten empfangenen Schläge
    wie einen Fingerabdruck an die Analyse an und suchen (in der Nähe der ungefähren Stelle) die Position, an der die
    Abstände am besten passen.
      stamps  Zeitstempel der zuletzt empfangenen Schläge (Sekunden, Server-Uhr), lückenlos aufeinander folgend
      beats   Schläge laut Analyse (Sekunden im Titel)
      guess   ungefähre Stelle des letzten Schlags im Titel
    → (Index des letzten Schlags in beats, Abweichung in s, eindeutig?, [alle gleich guten Stellen]) oder None."""
    m = len(stamps)
    if m < 8 or len(beats) < m + 2:
        return None
    lo = max(m - 1, bisect.bisect_left(beats, guess - span))
    hi = min(len(beats) - 1, bisect.bisect_right(beats, guess + span))
    rel = [stamps[-1] - x for x in stamps[:-1]]
    found = []
    for k in range(lo, hi + 1):
        err = sum(abs(rel[i] - (beats[k] - beats[k - (m - 1) + i])) for i in range(m - 1)) / (m - 1)
        found.append((err, k))
    if not found:
        return None
    found.sort()
    err, k = found[0]
    if err > 0.02:
        return None
    # eindeutig, wenn die zweitbeste Stelle deutlich schlechter passt; sonst (völlig gleichmäßiges Raster) die nächstgelegene
    clear = len(found) == 1 or found[1][0] > 2.5 * err + 0.003
    near = [found[0]] if clear else [f for f in found if f[0] <= err + 0.003]
    if not clear:
        err, k = min(near, key=lambda f: abs(beats[f[1]] - guess))
    return k, err, clear, [f[1] for f in near]


def mmss(t):
    return "%d:%02d" % (int(t) // 60, int(t) % 60)


class WaveCues:
    """Je Lautsprecher einmal: verfolgt den laufenden Titel und kennt dessen Aufbauten."""
    all = {}
    on_missing = None               # vom Add-on gesetzt: melden, wenn für einen Titel die Analyse fehlt (→ Helfer starten)

    @classmethod
    def get(cls, session, ma_cmds, player):
        key = str(player).lower()
        if key not in cls.all:
            cls.all[key] = c = cls(session, ma_cmds, player)
            c.task = asyncio.create_task(c.run())
        return cls.all[key]

    def __init__(self, session, ma_cmds, player):
        self.session, self.ma_cmds, self.player = session, ma_cmds, str(player)
        self.sung, self.sung_job = [], None                  # Beginn der gesungenen Zeilen (Sekunden im Titel)
        self.queue = None           # ID des Lautsprechers (bzw. seines Gruppen-Chefs)
        self.item = None            # laufender Titel
        self.builds = []            # [(Start, Ende)] in Sekunden
        self.hills = []             # Berg und Tal der Wellenform (0..1 über die Titellänge) – für die Helligkeit
        self.have = False           # Wellenform für den laufenden Titel vorhanden?
        self.profile = PROFILES["standard"]   # Licht-Profil des laufenden Titels (nach Musikrichtung)
        self.hurry = False          # Profil wurde gerade von Hand geändert: gleich neu bestimmen
        self.forced = None          # fest eingestelltes Profil (Option) statt Automatik
        self.playing = False
        self.pos, self.pos_at = 0.0, 0.0   # Stelle im Titel und wann (Uhrzeit) sie galt
        self.task = None
        self.data = None            # fertige Analyse von Music Assistant für den laufenden Titel (oder None)
        self.dur = 0.0              # Länge des laufenden Titels
        self.stamps = []            # Zeitstempel der zuletzt empfangenen Schläge (Sekunden, Server-Uhr)
        self.anchor = None          # Server-Uhrzeit (s), zu der der Titel bei 0:00 war – daraus folgt die genaue Stelle
        self.anchor_note = ""
        self.live = deque(maxlen=800)   # mitgehört: (Zeit, Bass, Lautstärke), 20 je Sekunde, also die letzten 40 s
        self.bias = 0.0             # so weit liegt die genaue Stelle neben der Meldung von Music Assistant
        self.beat_no, self.off = 0, 0   # Schlag-Zähler; wie oft hintereinander die Stelle nicht zur Meldung passte
        self.missing_at = 0.0
        self.sig, self.todo = None, 0   # was über den laufenden Titel bekannt ist; wie oft wir noch nach Fehlendem fragen

    # ------------------------------------------------------------------ genaue Stelle im Titel (über die Schläge)
    def heard(self, ts_us, low, loud):
        """Von den Lampen: Bass und Lautstärke zu einem Server-Zeitstempel (die erste Lampe zählt, die übrigen hören dasselbe)."""
        t = ts_us / 1e6
        if self.live and t < self.live[-1][0] - 2.0:
            self.live.clear()
        if not self.live or t - self.live[-1][0] > 0.04:
            self.live.append((t, low, loud))

    def fit(self, anchors):
        """Lernkarte – welcher Schlag ist es denn nun?
        Bei elektronischer Musik ist das Raster völlig gleichmäßig: Der Fingerabdruck aus den Schlag-Abständen passt dann an
        JEDER Stelle. Bisher nahmen wir die, die der Meldung von Music Assistant am nächsten lag. Die springt aber um ein paar
        Zehntel und liegt nach einem Übergang auch mal Sekunden daneben – das Strobe endete dann neben dem Bass-Einsatz.
        Darum vergleichen wir, was die Lampen in den letzten 40 s gehört haben (Bass und Lautstärke), mit den Kurven der
        Analyse: Wo der Bass aussetzt und wiederkommt, verrät die richtige Stelle.
        → {Anfangszeit: Ähnlichkeit} oder None, wenn der gehörte Abschnitt zu gleichförmig ist, um etwas zu sagen."""
        d, h = self.data or {}, list(self.live)
        curves = [(d.get(k), i) for k, i in (("low", 1), ("wave", 2)) if d.get(k)]
        if len(h) < 160 or self.dur <= 0 or not curves:
            return None
        out, lively = {}, False
        heard = {i: smooth([x[i] for x in h], 4)[::3] for _, i in curves}
        times = [x[0] for x in h][::3]
        for a in anchors:
            tot = w = 0.0
            for c, i in curves:
                n = len(c)
                r = max(1, int(round(0.2 / self.dur * n)))
                idx = [(t - a) / self.dur * n for t in times]
                ok = [k for k, x in enumerate(idx) if 0 <= x < n]
                if len(ok) < 50:
                    continue
                y = []
                for k in ok:
                    p = int(idx[k]); part = c[max(0, p - r):p + r + 1]
                    y.append(sum(part) / len(part) / 255.0)
                my = sum(y) / len(y)
                if math.sqrt(sum((v - my) ** 2 for v in y) / len(y)) > 0.12:
                    lively = True
                g = 2.0 if i == 1 else 1.0                           # der Bass sagt am meisten
                tot += g * corr([heard[i][k] for k in ok], y); w += g
            if w:
                out[a] = tot / w
        return out if lively and out else None

    def beat(self, ts_us):
        """Von den Lampen: ein Schlag mit Server-Zeitstempel kam an. Daraus die genaue Stelle im Titel bestimmen."""
        d = self.data
        if not d or len(d["beats"]) < 24:
            return
        t = ts_us / 1e6
        if self.stamps and t - self.stamps[-1] < 0.05:               # derselbe Schlag von einer zweiten Lampe
            return
        if self.stamps and (t < self.stamps[-1] or t - self.stamps[-1] > 1.6):
            self.stamps = []                                         # Lücke oder Sprung: Kette neu beginnen
        self.stamps = (self.stamps + [t])[-20:]
        self.beat_no += 1
        guess = self.position()
        if guess is None:
            return
        # Lernkarte: Nach dem Zurückspulen stimmte nichts mehr – der Abgleich galt noch für die alte Stelle und wurde nie
        # erneuert. Darum prüfen wir bei jedem Schlag: Liegt unsere genaue Stelle mehr als 3 s neben dem, was Music
        # Assistant meldet (zweimal hintereinander), wurde gespult → Abgleich verwerfen und neu einrasten lassen.
        if self.anchor is not None:
            self.off = self.off + 1 if abs((t - self.anchor) - guess - self.bias) > 3.0 else 0
            if self.off >= 2:
                log.info("Takt-Abgleich: Stelle hat sich geändert (gespult) – raste neu ein")
                self.anchor, self.stamps, self.off, self.anchor_note, self.bias = None, [t], 0, "", 0.0
                self.live.clear()
                return
        if len(self.stamps) < 12 or (self.anchor is not None and self.beat_no % 8):
            return
        # Haben wir schon eine Stelle, bleiben wir dabei (sonst sprang sie mit jeder ungenauen Meldung um einen Schlag hin und her)
        want = guess if self.anchor is None else t - self.anchor
        hit = match_beats(self.stamps, d["beats"], want, 10.0)
        if not hit:
            return
        k, err, clear, near = hit
        how = "eindeutig" if clear else "Raster gleichmäßig, nächstgelegene Stelle genommen"
        if not clear and len(near) > 1:
            here = t - d["beats"][k]
            score = self.fit([t - d["beats"][x] for x in near])
            if score and here in score:
                best = max(score, key=score.get)
                if best != here and score[best] >= 0.65 and score[best] - score[here] >= 0.04:
                    k = min(near, key=lambda x: abs(t - d["beats"][x] - best))
                    how = "am Bass-Verlauf erkannt (Ähnlichkeit %.2f statt %.2f)" % (score[best], score[here])
        anchor = t - d["beats"][k]
        if self.anchor is None or abs(anchor - self.anchor) > 0.05:
            note = "Stelle im Titel %s · passt auf %.0f ms · %s · Music Assistant meldete %+.1f s daneben" % (
                mmss(d["beats"][k]), err * 1000, how, guess - d["beats"][k])
            if note != self.anchor_note:
                self.anchor_note = note
                log.info("Takt-Abgleich: %s", note)
        self.anchor, self.bias = anchor, d["beats"][k] - guess

    def track_time(self, srv_us):
        """Genaue Stelle im Titel (s) zu einem Server-Zeitstempel – None, solange der Abgleich fehlt."""
        return None if self.anchor is None else srv_us / 1e6 - self.anchor

    def is_one(self, ts_us):
        """Ist der Schlag mit diesem Zeitstempel ein Taktanfang? True/False laut Analyse, None = unbekannt."""
        d, t = self.data, self.track_time(ts_us)
        if not d or t is None or not d["ones"]:
            return None
        b = d["beats"]
        i = bisect.bisect_left(b, t)
        k = min((j for j in (i - 1, i) if 0 <= j < len(b)), key=lambda j: abs(b[j] - t), default=None)
        if k is None or abs(b[k] - t) > 0.09:
            return None
        return round(b[k], 3) in d["ones"]

    def curve(self, name, srv_us):
        """Wert einer Kurve (vocal, low, mid, high, wave) an der Stelle, die gerade gezeigt wird: 0..1 oder None."""
        d, t = self.data, self.track_time(srv_us)
        c = d.get(name) if d else None
        if not c or t is None or self.dur <= 0:
            return None
        return c[max(0, min(len(c) - 1, int(t / self.dur * len(c))))] / 255.0

    def line(self, srv_us):
        """Letzter Beginn einer gesungenen Zeile an der gezeigten Stelle → (Nummer, Sekunden seither) oder (0, None)."""
        t = self.track_time(srv_us)
        if t is None:
            return 0, None
        k = bisect.bisect_right(self.sung, t)
        return k, t - self.sung[k - 1] if k else None

    async def lyric_lines(self, mi, ci, prov, item_id):
        """Zeilen-Zeiten des Songtexts: erst aus Music Assistant, sonst von lrclib.net (wie die TV-Anzeige)."""
        raw = lambda o: str(((o or {}).get("metadata") or {}).get("lrc_lyrics") or "") if isinstance(o, dict) else ""
        got = lrc_times(raw(mi))
        if got:
            return got
        try:
            full = (await self.ma_cmds(self.session, [("music/item_by_uri", {"uri": "%s://track/%s" % (prov, item_id)})]))[0]
            got = lrc_times(raw(full))
            if not got and isinstance(full, dict):
                x = (await self.ma_cmds(self.session, [("metadata/get_track_lyrics", {"track": full})]))[0]
                got = lrc_times(" ".join(["\n".join(str(y or "") for y in x)]) if isinstance(x, (list, tuple)) else (x or {}).get("lrc_lyrics") if isinstance(x, dict) else x)
            if not got and isinstance(full, dict) and full.get("artists"):
                q = {"artist_name": str((full["artists"][0] or {}).get("name") or ""), "track_name": str(full.get("name") or ""), "duration": str(int(self.dur))}
                async with self.session.get("https://lrclib.net/api/get", params=q, timeout=8) as r:
                    got = lrc_times((await r.json()).get("syncedLyrics")) if r.status == 200 else []
        except Exception as e:
            log.info("Songtext-Zeiten: %s", e or type(e).__name__)
        return got

    async def lyric_versions(self, mi, ci):
        """Songtext-Zeiten anderer Fassungen gleicher Länge (lrclib-Suche) – von einem Titel gibt es oft Radio-, Album- und lange Fassung."""
        art = (mi.get("artists") or [{}])[0] or {}
        name = re.sub(r"\s*[\(\[].*$", "", str(mi.get("name") or "")).strip()
        if not name or not art.get("name"):
            return []
        try:
            async with self.session.get("https://lrclib.net/api/search", params={"artist_name": str(art["name"]), "track_name": name}, timeout=12) as r:
                hits = await r.json() if r.status == 200 else []
        except Exception as e:
            log.info("Songtext-Suche: %s", e or type(e).__name__)
            return []
        hits = [h for h in hits if isinstance(h, dict) and h.get("syncedLyrics") and abs(float(h.get("duration") or 0) - self.dur) <= 5]
        hits.sort(key=lambda h: abs(float(h["duration"]) - self.dur))
        return [lrc_times(h["syncedLyrics"]) for h in hits[:4]]

    async def find_sung(self, mi, ci, prov, item_id):
        item, vocal = self.item, (self.data or {}).get("vocal")
        if not vocal:
            return
        self.sung, src = sung_starts(vocal, self.dur)        # sofort mit der Kurve anfangen, der Text kommt nach
        lines = await self.lyric_lines(mi, ci, prov, item_id)
        if self.item != item:
            return
        self.sung, src = sung_starts(vocal, self.dur, lines)
        if not src.startswith("Songtext"):                   # kein Text oder einer für eine andere Fassung → passende Länge suchen
            for other in await self.lyric_versions(mi, ci):
                if self.item != item:
                    return
                got, how = sung_starts(vocal, self.dur, other)
                if how.startswith("Songtext"):
                    self.sung, src, lines = got, how, other
                    break
        log.info("Gesang „%s“: %d Einsätze (%s, %d Textzeilen) · erste: %s", ci.get("name"), len(self.sung), src, len(lines), ", ".join("%s" % mmss(t) for t in self.sung[:8]) or "–")
        log.info("Gesangs-Kurve (je Zeichen 3 s, 0 weg … 9 sicher Stimme): %s", sketch([x / 255.0 for x in vocal], self.dur))

    def hill(self, ahead_s=0.0, srv_us=None):
        """Wie hoch ist die Wellenform gerade (0 = flach … 1 = hoch)? None = keine Wellenform oder Stelle unbekannt."""
        t = self.track_time(srv_us) if srv_us is not None else None
        if t is None:
            t = self.position()
            if t is None:
                return None
            t += ahead_s
        h = self.hills
        if not h or self.dur <= 0:
            return None
        x = max(0.0, min(len(h) - 1.0, t / self.dur * len(h) - 0.5))
        i = int(x)
        return h[i] + (h[min(i + 1, len(h) - 1)] - h[i]) * (x - i)    # zwischen zwei Punkten gleiten statt stufen

    def position(self):
        """Aktuelle Stelle im Titel in Sekunden (hochgerechnet seit der letzten Meldung), None wenn nichts läuft."""
        if not self.playing:
            return None
        return self.pos + min(30.0, max(0.0, time.time() - self.pos_at))

    def strobe(self, ahead_s=0.0, srv_us=None, shift=0.0, maxlen=None):
        """Läuft gerade ein Aufbau? Mit Takt-Abgleich an der genauen Stelle (srv_us), sonst an der ungefähren
        (ahead_s Sekunden vorgezogen, weil die Meldung von Music Assistant nachhinkt).
        shift: das Strobe-Fenster um so viele Sekunden verschieben (+ später, − früher).
        maxlen: nur die letzten so vielen Sekunden vor dem Einsatz blitzen (None = der ganze Aufbau)."""
        t = self.track_time(srv_us) if srv_us is not None else None
        if t is None:
            t = self.position()
            if t is None:
                return False
            t += ahead_s
        elif not self.playing:
            return False
        t -= shift
        return any((a if maxlen is None else max(a, b - maxlen)) <= t < b for a, b in self.builds)

    def left(self, ahead_s=0.0, srv_us=None, shift=0.0):
        """Wie viele Sekunden dauert der laufende Aufbau laut Wellenform noch? None = gerade kein Aufbau."""
        t = self.track_time(srv_us) if srv_us is not None else None
        if t is None:
            t = self.position()
            if t is None:
                return None
            t += ahead_s
        t -= shift
        return next((b - t for a, b in self.builds if a <= t < b), None)

    async def run(self):
        tick = 0
        while True:
            await asyncio.sleep(2)
            try:
                if not self.queue or tick % 30 == 0:
                    pl = (await self.ma_cmds(self.session, [("players/all", {})]))[0] or []
                    want = self.player.lower()
                    tgt = next((x for x in pl if want and (str(x.get("player_id", "")).lower() == want or str(x.get("name", "")).lower() == want)), None)
                    self.queue = (tgt.get("synced_to") or tgt.get("player_id")) if tgt else None
                tick += 1
                if not self.queue:
                    continue
                qu = (await self.ma_cmds(self.session, [("player_queues/get", {"queue_id": self.queue})]))[0] or {}
                self.playing = qu.get("state") == "playing"
                self.pos = float(qu.get("elapsed_time") or 0.0)
                self.pos_at = float(qu.get("elapsed_time_last_updated") or time.time())
                ci = qu.get("current_item") or {}
                key = ci.get("queue_item_id")
                if key and key != self.item:
                    self.item, self.builds, self.have, self.hills = key, [], False, []
                    self.data, self.stamps, self.anchor, self.anchor_note, self.off, self.bias = None, [], None, "", 0, 0.0
                    self.sig, self.sung = None, []
                    await self.load(ci)
                elif key and self.hurry:
                    self.hurry, self.sig = False, None
                    await self.load(ci)
                elif key and self.todo and tick % 5 == 0:            # alle 10 s: Fehlendes nachholen (Tempo, Analyse, Wellenform)
                    self.todo -= 1
                    await self.load(ci)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log.info("Wellenform: %s", e)

    async def load(self, ci):
        """Alles über den laufenden Titel holen. Wird wiederholt aufgerufen, bis nichts mehr fehlt; ändert sich nichts, passiert nichts."""
        mi = ci.get("media_item") or {}
        sd = ci.get("streamdetails") or {}
        item_id, prov = sd.get("item_id") or mi.get("item_id"), sd.get("provider") or mi.get("provider")
        dur = float(ci.get("duration") or mi.get("duration") or 0)
        track = (mi.get("media_type") or sd.get("media_type")) in (None, "track") and item_id and prov and dur >= 30   # Radio, Podcast …: keine Wellenform
        d, wave = None, []
        if track:
            d = await asyncio.get_running_loop().run_in_executor(None, load_analysis, prov, item_id)
            wave = (await self.ma_cmds(self.session, [("audio_analysis/wave_form", {"item_id": str(item_id), "provider_instance_id_or_domain": prov})]))[0]
            wave = [float(x) for x in wave or [] if isinstance(x, (int, float))]
            if not (mi.get("metadata") or {}).get("genres") and not (mi.get("audio_metadata") or {}).get("bpm"):
                # In der Warteschlange steht oft nur eine Kurzfassung des Titels – die vollständige kennt Richtung und Tempo
                full = (await self.ma_cmds(self.session, [("music/item_by_uri", {"uri": "%s://track/%s" % (prov, item_id)})]))[0]
                if isinstance(full, dict):
                    mi = dict(mi, metadata=full.get("metadata") or mi.get("metadata"), audio_metadata=full.get("audio_metadata") or mi.get("audio_metadata"))
        key, why, bpm = judge(mi, ci.get("name"), d)
        if self.forced in PROFILES:
            key, why = self.forced, "fest eingestellt"
        # Lernkarte: Music Assistant legt die Analyse in Etappen ab – erst Stimmung/Tanzbarkeit, später Schläge und Kurven. Ein Eintrag allein
        # heißt also nicht „fertig“. Früher wurde hier nur „Eintrag da?“ gemerkt, und die nachgelieferten Schläge kamen nie an.
        full = bool(d and d["beats"] and d.get("vocal"))
        complete = bool(full and bpm and len(wave) >= 50) or not track
        sig = (key, bool(d), len((d or {}).get("beats") or []), bool((d or {}).get("vocal")), len(wave) >= 50)
        if self.sig is None:
            self.todo = 0 if complete else 30                        # höchstens 5 Minuten lang nachfragen
        elif complete:
            self.todo = 0
        if sig == self.sig:
            return
        first, self.sig = self.sig is None, sig
        self.profile = PROFILES[key]
        log.info("Licht-Profil „%s“ für „%s“ (%s%s)%s", self.profile["name"], ci.get("name"), why, ", Tempo %d" % bpm if bpm else "",
                 "" if first else " – nachgeliefert")
        if not track:
            return
        self.dur = dur
        self.data = d
        if d:
            if d.get("duration"):
                self.dur = float(d["duration"])
            feel = ", ".join("%s %.2f" % (n, d[k]) for n, k in (("tanzbar", "danceability"), ("Stimmung", "valence"), ("aufgedreht", "arousal"),
                                                                ("instrumental", "instrumentalness"), ("akustisch", "acousticness")) if d.get(k) is not None)
            log.info("Analyse „%s“: %d Schläge, %d Taktanfänge%s, Kurven: %s%s", ci.get("name"), len(d["beats"]), len(d["downbeats"]),
                     " (%d/4-Takt)" % d["beats_per_bar"] if d.get("beats_per_bar") else "",
                     ", ".join(k for k in CURVES if d.get(k)) or "keine", " · " + feel if feel else "")
        if not full and os.path.exists(ANALYSIS_DB) and time.time() - self.missing_at > 120:
            self.missing_at = time.time()
            log.info("Analyse: für „%s“ liegt %s vor – Helfer wird angefragt", ci.get("name"), "erst ein Teil" if d else "noch nichts")
            if WaveCues.on_missing:
                WaveCues.on_missing({"name": ci.get("name"), "item_id": str(item_id), "provider": prov})
        if d and not self.sung:
            self.sung_job = asyncio.ensure_future(self.find_sung(mi, ci, prov, item_id))
        self.hills = hills(wave, dur) if len(wave) >= 50 else hills([x / 255.0 for x in (d or {}).get("wave") or b""], self.dur)
        if len(wave) < 50:
            log.info("Wellenform: für „%s“ liegt (noch) keine vor – Strobe über Mithören", ci.get("name"))
            return
        ramps = find_builds(wave, dur)
        drops = find_drops(self.data, self.dur) if self.data else []
        self.builds = join_builds(ramps, drops)
        self.have = True
        txt = lambda sp: ", ".join("%s–%s" % (mmss(a), mmss(b)) for a, b in sp) or "–"
        log.info("Strobe-Stellen „%s“ (%s): %s · lauter werdend: %s · vor Bass-Einsatz: %s", ci.get("name"), mmss(dur),
                 txt(self.builds) if self.builds else "keine", txt(ramps), txt(drops) if self.data else "keine Analyse")
        if self.data and self.data.get("low"):
            log.info("Bass-Kurve  (je Zeichen 3 s, 0 weg … 9 voll): %s", sketch([x / 255.0 for x in self.data["low"]], self.dur))
        log.info("Wellenform (je Zeichen 3 s, 0 still … 9 voll): %s", sketch(wave, dur))
