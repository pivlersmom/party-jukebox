"""
Govee-Lampen mit Segmenten als Pegel-Balken / Spektrum – direkt im Heimnetz, in Echtzeit.

  Music Assistant ──Sendspin (Rolle "visualizer")──► Add-on ──Govee-LAN, Echtzeit-Modus (UDP 4003)──► Lampe

Govees normale LAN-Steuerung kann nur die ganze Lampe (an/aus, Farbe, Helligkeit). Einzelne Segmente gehen sonst
nur über die Govee-Cloud – und die lässt nur wenige Befehle pro Minute zu (darum blieb der Balken über Home
Assistant stehen). Für PC-Sync/DreamView gibt es aber einen Echtzeit-Modus im LAN (Befehl "razer"): ein Paket
setzt alle Segmente auf einmal, viele Male pro Sekunde, ohne Cloud. Den benutzen wir hier.

Voraussetzung: In der Govee-App ist für die Lampe „LAN-Steuerung“ eingeschaltet.

Paket (vor der base64-Verpackung):  BB  Länge(2 Byte)  B0  Verlauf(0/1)  Anzahl  (R G B)×Anzahl  Prüfbyte(XOR über alles davor)
Echtzeit-Modus an:  BB 00 01 B1 01 0A      aus:  BB 00 01 B1 00 0B
Verschickt als JSON:  {"msg": {"cmd": "razer", "data": {"pt": "<base64>"}}}

Einstellungen (Add-on-Konfiguration):
  govee_host      IP-Adresse(n) der Govee-Lampen, mit Komma getrennt (leer = aus)
  govee_segments  Anzahl der Segmente (Standard 7)
  govee_effect    balken   = je lauter, desto mehr Segmente; Farbe wechselt im Takt (Standard)
                  ampel    = Balken mit festem Verlauf grün → rot
                  spektrum = jedes Segment ein Frequenzband (unten Bass, oben Höhen)
                  welle    = Bass-Welle + Funkeln: jeder Schlag schickt einen Lichtimpuls durch alle Segmente, Höhen lassen
                             einzelne Segmente aufblitzen (für Flächen mit vielen Segmenten)
                  puls     = wie der DMX-Spot: ganze Lampe blitzt auf jeden Schlag, Farbe wechselt im Takt
  govee_break     Effekt, solange der Bass aussetzt: ampel, balken oder spektrum.
                  Der Balken folgt dann dem, was noch läuft (Mitten: Gesang, Melodie). Leer = immer der normale Effekt. Beispiel: govee_effect puls + govee_break ampel.
  govee_profile   Licht-Profil: leer/auto = nach Musikrichtung des Titels (Elektro, Schlager/Party, Pop, Rock, Hip-Hop, Ruhig),
                  sonst fest: standard, elektro, party, pop, rock, hiphop, ruhig. Das Profil bestimmt Farbfolge, wie oft die
                  Farbe wechselt, wie stark es blitzt und ob Strobe erlaubt ist.
  govee_strobe_early_ms  Strobe aus der Wellenform um so viele Millisekunden vorziehen – Start und Ende (Standard 2000 ≈ ein Takt).
  govee_strobe_seconds  Dauer des Strobes in Sekunden (Standard 8).
  govee_strobe    Strobe im Aufbau: Kennt Music Assistant die Wellenform des Titels, blitzt die Lampe, während die Balken
                  ansteigen, und hört genau auf dem Einsatz auf (siehe wavecue.py). Ohne Wellenform wie bisher:
                  Beim Drop (Bass fällt weg, es baut sich auf, Bass kommt zurück) weißes Strobe (Standard: an).
                  Erkennung und Dauer wie beim DMX-Licht (dmx_drop_build, dmx_drop_sensitivity, dmx_drop_cooldown, dmx_drop_seconds).
  govee_reverse   Balken von oben nach unten (falls er verkehrt herum läuft)
  govee_entity    Dieselbe(n) Lampe(n) in Home Assistant (z. B. light.stehleuchte). Dann merkt sich das Add-on vor dem
                  Start, ob/wie die Lampe leuchtete, und stellt das danach wieder her (war sie aus, geht sie wieder aus).
  govee_lamps     Weitere Lampen, jede mit eigener Rolle. Je Zeile:
                  IP | Segmente | Effekt | Lampe in Home Assistant | Feinabgleich ms | Effekt ohne Bass-Beat | umdrehen | Lautsprecher
                  (Lautsprecher leer = wie die erste Lampe; sonst folgt diese Lampe dem genannten – eigener Raum)
  govee_player    Lautsprecher (Name oder ID), dem das Licht folgt (leer = Party-Player)
  govee_delay_ms  Feinabgleich: positiv = Licht später, negativ = früher
"""
import asyncio
import base64
import colorsys
import json
import logging
import math
import re
import socket
import struct
import time
from collections import deque

from raumbild import PICTURE, PICTURES, PLACES, SPOTS, Stage, side_of
from huestream import stretch
from wavecue import PROFILES, WaveCues
from dmxlight import DmxLight, T_BEAT, T_LOUD, T_PEAK, T_SPEC, us

log = logging.getLogger("jukebox")

PORT = 4003
FPS = 20
ON = bytes.fromhex("bb0001b1010a")
OFF = bytes.fromhex("bb0001b1000b")
SWING_MIN = 0.12           # so weit muss der Bass in 2 s auf- und abspringen, damit es als Bass-Beat zählt (0,12 ≈ 7 dB)
RISE_MIN = 0.05            # so viel müssen Lautstärke oder Höhen im Aufbau steigen (0,05 ≈ 3 dB), sonst kein Strobe
KEEP_S = 2.0               # so oft „Echtzeit-Modus an“ wiederholen
EFFECTS = ("balken", "ampel", "spektrum", "puls", "welle", "beat")
# Lernkarte: Nicht jedes Govee-Modell versteht dieselbe Form des Echtzeit-Pakets. Darum je Lampe wählbar:
#   standard  B0 mit echter Längenangabe (Stehleuchte, Dreiecke, Stripes)
#   razer     B0 mit fester Längenangabe 0x0E (so sendet Razer Chroma)
#   dreams    B0 mit fester Längenangabe 0xFA (manche neueren Stripes zeigen nur so die ganze Länge)
#   v2        B4 mit einem Zonen-Byte hinter jeder Farbe („DreamView V2“, neuere Modelle)
#   app       kein Echtzeit-Modus: der Segment-Farbbefehl der Govee-App (langsam, höchstens ~4 Bilder/s)
#   ganz      kein Echtzeit-Modus: ganze Lampe in der Durchschnittsfarbe (amtlicher Befehl, höchstens ~8/s, weich)
# Zusatz „+halten“ (z. B. standard+halten): „Echtzeit-Modus an“ alle 2 s wiederholen – für Lampen, die sonst herausfallen.
#   wled      kein Govee: ein WLED-Streifen. Die Jukebox rechnet das Bild selbst und schickt jeder LED ihre Farbe
#             (WLED-Echtzeit „DRGB“, UDP 21324). So bekommt der Streifen dieselben Effekte wie die Govee-Lampen – auch Strobe.
#   hue       kein Govee: ein Entertainment-Bereich der Philips Hue Bridge (schnell wie Govee) – siehe huestream.py
PROTOS = ("standard", "razer", "dreams", "v2", "app", "ganz", "wled", "hue")
WLED_PORT = 21324
NO_RT = ("app", "ganz", "wled", "hue")      # diese Wege kennen Govees „Echtzeit-Modus an/aus“ nicht
SLOW = {"app": 0.25, "ganz": 0.12}   # Mindestabstand zwischen zwei Bildern (s)


def lamp_options(opt):
    """Aus der Add-on-Konfiguration eine Liste von Einstellungen machen – eine je Lampe.
    Lampe 1 sind die Optionen govee_host, govee_segments … Weitere Lampen stehen in govee_lamps, je Zeile:
        IP | Segmente | Effekt | Lampe in Home Assistant | Feinabgleich ms | Effekt ohne Bass-Beat | umdrehen | Lautsprecher | Paket-Form | Farbe
    umdrehen: „umdrehen“ = Bild andersherum, „spiegeln“ = Bild an der Mitte gespiegelt (für Lampen, die als Rahmen oder Bogen hängen:
    beide Enden zeigen dasselbe, die Mitte ist „oben“).  Farbe: „raum“ = alle Lampen am selben Lautsprecher wechseln gemeinsam die
    Farbe, „gegen“ = wie raum, aber die Gegenfarbe dazu; leer = jede Lampe wechselt für sich.
    Nur die IP ist Pflicht; leere Felder übernehmen Standardwerte. Beispiel:  192.168.1.20 | 20 | welle | light.couch | -250
    Lautsprecher (Name oder ID aus Music Assistant): Diese Lampe folgt einem anderen Lautsprecher als die erste – so bekommt
    jeder Raum sein eigenes Licht (z. B. Wohnzimmer → ein Lautsprecher, Hobbyraum → ein anderer)."""
    if OVERRIDE is not None:                                         # auf der Licht-Seite eingestellt: das gilt
        return [page_opt(opt, d) for d in OVERRIDE if str(d.get("ip") or "").strip()]
    out = []
    if str(opt.get("govee_host") or "").strip():
        o = dict(opt)
        o["govee_keep"] = KEEP_S                                     # die erste Lampe frischt den Echtzeit-Modus alle 2 s auf
        out.append(o)
    for line in opt.get("govee_lamps") or []:
        f = [x.strip() for x in str(line).split("|")] + [""] * 10
        if not f[0]:
            continue
        o = dict(opt)
        o.update({"govee_host": f[0], "govee_segments": f[1] or 10, "govee_effect": f[2] or "welle", "govee_entity": f[3],
                  "govee_delay_ms": int(f[4]) if f[4].lstrip("+-").isdigit() else opt.get("govee_delay_ms") or 0,
                  "govee_break": f[5], "govee_reverse": f[6].lower() in ("1", "ja", "true", "x", "umdrehen"),
                  "govee_mirror": f[6].lower() == "spiegeln", "govee_color": f[9].lower()})
        if f[7]:
            o["govee_player"] = f[7]
        m = re.search(r"\+halten(\d*)$", f[8].lower())
        o["govee_keep"] = (float(m.group(1)) if m.group(1) else KEEP_S) if m else 0
        o["govee_proto"] = re.sub(r"\+halten\d*$", "", f[8].lower())
        out.append(o)
    return out


OVERRIDE = None    # Liste von Lampen, wie die Licht-Seite sie speichert (/data/licht.json) – None = Add-on-Konfiguration gilt


def lamp_page(o):
    """Einstellungen einer Lampe so, wie die Licht-Seite sie zeigt und speichert."""
    def pct(v):
        try:
            return None if v is None or v == "" else int(round(float(v)))
        except (TypeError, ValueError):
            return None
    try:
        seg = max(1, min(60, int(o.get("govee_segments") or 7)))
    except (TypeError, ValueError):
        seg = 7
    try:
        delay = int(o.get("govee_delay_ms") or 0)
    except (TypeError, ValueError):
        delay = 0
    eff = str(o.get("govee_effect") or "balken").strip().lower()
    brk = str(o.get("govee_break") or "").strip().lower()
    pr = str(o.get("govee_proto") or "").strip().lower()
    col = str(o.get("govee_color") or "").strip().lower()
    place = str(o.get("govee_place") or "").strip().lower()
    if place not in PLACES or (place.startswith("auto") and pr != "hue"):
        place = ""
    return {"name": str(o.get("govee_name") or "")[:40], "ip": str(o.get("govee_host") or "").strip(), "seg": seg,
            "effect": eff if eff in EFFECTS else "balken", "brk": brk if brk in EFFECTS else "",
            "entity": str(o.get("govee_entity") or "").strip(), "delay": max(-2000, min(2000, delay)),
            "dir": "spiegeln" if o.get("govee_mirror") else "umdrehen" if o.get("govee_reverse") else "",
            "player": str(o.get("govee_player") or "").strip()[:80], "proto": pr if pr in PROTOS else "standard",
            "keep": max(0, min(120, int(float(o.get("govee_keep") or 0)))), "color": col if col in ("raum", "gegen") else "",
            "floor": pct(o.get("govee_floor")), "punch": pct(o.get("govee_punch")), "strobe": o.get("govee_strobe") is not False,
            "slen": None if pct(o.get("govee_strobe_len")) is None else max(1, min(30, pct(o.get("govee_strobe_len")))),
            "sshift": max(-4000, min(4000, pct(o.get("govee_strobe_shift_ms")) or 0)),
            "decay": None if pct(o.get("govee_decay_ms")) is None else max(60, min(800, pct(o.get("govee_decay_ms")))),
            "lfrom": max(0, min(1500, pct(o.get("wled_from")) or 0)), "lcount": max(0, min(1500, pct(o.get("wled_count")) or 0)),
            "area": str(o.get("hue_area") or "").strip()[:60], "pause": str(o.get("hue_pause") or "").strip().lower()[:80],
            "place": place}


def page_opt(opt, d):
    """Umgekehrt: aus einem Eintrag der Licht-Seite die Einstellungen für eine Lampe machen."""
    o = dict(opt)
    o.update({"govee_name": d.get("name") or "", "govee_host": d.get("ip") or "", "govee_segments": d.get("seg") or 7,
              "govee_effect": d.get("effect") or "balken", "govee_break": d.get("brk") or "", "govee_entity": d.get("entity") or "",
              "govee_delay_ms": d.get("delay") or 0, "govee_reverse": d.get("dir") == "umdrehen", "govee_mirror": d.get("dir") == "spiegeln",
              "govee_proto": d.get("proto") or "standard", "govee_keep": d.get("keep") or 0, "govee_color": d.get("color") or "",
              "govee_floor": d.get("floor"), "govee_punch": d.get("punch"), "govee_strobe": d.get("strobe") is not False,
              "govee_strobe_len": d.get("slen"), "govee_strobe_shift_ms": d.get("sshift") or 0, "govee_decay_ms": d.get("decay"),
              "wled_from": d.get("lfrom") or 0, "wled_count": d.get("lcount") or 0,
              "hue_area": d.get("area") or "", "hue_pause": d.get("pause") or "", "govee_place": d.get("place") or ""})
    if d.get("player"):
        o["govee_player"] = d["player"]
    return o


# Lernkarte – Lounge-Modus
#   „Party“ ist das volle Programm: harte Schläge, Dunkel-Phasen, Strobe. Für den Anfang eines Abends ist das zu viel.
#   Im Lounge-Modus bleiben alle Lampen bei ihrem Effekt, aber das fertige Bild wird nachbearbeitet, bevor es zur Lampe geht:
#     1. Weichzeichnen in der Zeit: Farbe und Helligkeit nähern sich dem neuen Wert nur ein Stück pro Bild (statt zu springen).
#        Aus einem harten Schlag wird so ein sanftes An- und Abschwellen, aus einem Farbsprung ein Überblenden (5–6 s).
#     2. Nie dunkel, nie grell: Die Helligkeit wird in einen engen Bereich gelegt (LOUNGE_MIN … LOUNGE_MAX).
#     3. Eine Farbreise je Musikstimmung (LOUNGE_COLORS in wavecue.py), Nachbarfarben fließen ineinander: Der Effekt der Lampe bestimmt nur noch
#        die Helligkeit. Die weißen Funken der „Welle“ entfallen und ihr Lauflicht zieht langsam.
#     4. Kein Strobe, und die nächste Farbe kommt frühestens nach LOUNGE_BARS Takten.
#     5. Die Helligkeit atmet langsam, einmal in rund 7 Sekunden (LOUNGE_BREATH_S). Läuft ein Bass-Beat, pulsiert sie dazu mittelstark (LOUNGE_KICK).
#   Umgeschaltet wird für alle Lampen zugleich (Licht-Knopf in der Lautsprecherliste: Aus → Party → Lounge).
MOOD = {"lounge": False}
# Lernkarte: Geglättet wird ZWEIMAL hintereinander. Einmal glätten macht aus einem Schlag immer noch einen kleinen Knick –
#   das Auge sieht ihn als leichtes Blitzen. Beim zweiten Mal verschwindet auch der Knick, das Licht gleitet nur noch.
LOUNGE_COLOR = 0.030                    # Farbe: Anteil pro Bild und Stufe (20 Bilder/s) ≈ 5–6 s für einen Farbwechsel
LOUNGE_LIGHT = 0.040                    # Helligkeit: folgt der Stimmung über ein paar Takte, nicht mehr dem einzelnen Schlag
LOUNGE_MIN, LOUNGE_MAX = 0.32, 0.78
# Lernkarte: Das Atmen liegt ÜBER dem geglätteten Bild, so bleiben Farbe und Grundhelligkeit ruhig. Zuerst ging es auf jeden Schlag –
#   zwei Mal pro Sekunde wirkt aber hektisch, egal wie klein der Hub ist. Jetzt ist es eine langsame Welle (Sinus) wie ruhiges
#   Atmen. Sie hängt an der Uhr statt am Schlag: Darum atmen alle Lampen genau zusammen, und nichts kann ruckeln.
LOUNGE_BREATH_S = 7.0                   # Sekunden für einmal heller und wieder dunkler
LOUNGE_BREATH = 0.06                    # so viel heller bzw. dunkler (0 = aus, 0,06 = 6 %) – Hauptsache ist die Wellenform (SWELL)
LOUNGE_BREATH_CALM = 0.35               # Stellen ohne Bass: nur ein Hauch
LOUNGE_BARS = 4                         # frühestens nach so vielen Takten kommt die nächste Farbe
# Lernkarte – Puls im Lounge-Modus: Ein harter Schlag (an/aus) wirkte hektisch, gar kein Schlag langweilig. Dazwischen liegt eine Welle:
#   Das Licht schwillt weich an und sinkt gemächlich wieder. Jeder Schlag war zu schnell (zwei Mal pro Sekunde) – darum nur Schlag 1 und 3,
#   bei sehr schnellen Titeln nur die 1. Und nur bei Musik, die von der Bassdrum lebt (Elektro, House, Techno, Dance-Pop = Profil mit
#   "swell"): Bei Jingle Bells wirkt ein Puls fehl am Platz. Ohne Bass-Beat bleibt es beim langsamen Atmen.
LOUNGE_KICK = 0.70                      # Stärke des Schwellens (0 = aus; 0,70 ergibt rund 40 % Unterschied zwischen dunkel und hell)
LOUNGE_KICK_MIN = 0.80                  # mindestens so viele Sekunden zwischen zwei Schwellen
LOUNGE_KICK_S = 0.50                    # so gemächlich sinkt es wieder (Sekunden)


# Lernkarte – Helligkeit folgt der Wellenform (Party und Lounge)
#   Flache Welle (ruhige Strophe, Pause) = gedimmt, hohe Welle (Refrain, Drop) = hell, dazwischen gleitet es hinauf und hinunter.
#   Die Welle des ganzen Titels ist vorher bekannt, darum kommt der Anstieg genau mit der Musik. Fehlt sie (Radio, neuer Titel),
#   wird die gehörte Lautstärke mit der lautesten der letzten Zeit verglichen.
#   Ausnahme: Strobe läuft immer mit voller Kraft, egal wie flach die Welle gerade ist (render ruft show dann ohne swell auf).
#   Je Stimmung: (so hell an den flachsten Stellen, Anteil je Bild = wie zügig es folgt: 0,12 ≈ 0,4 s, 0,03 ≈ 1,6 s)
BASS_GONE = 0.12                        # Bass-Kurve der Analyse (0 weg … 1 lauteste Stelle des Titels): darunter gibt es keinen Beat
SWELL = {"party": (0.28, 0.12), "lounge": (0.58, 0.03)}


WHITE_MIX = (0.0, 0.08, 0.43, 0.90)     # kühles Weiß auf RGBW: Anteile Rot, Grün, Blau, Weiß-LED


def white_mix(r, g, b):
    """Farbe für eine RGBW-LED: den Weiß-Anteil übernimmt die Weiß-LED (plus etwas Blau, siehe wled_packets)."""
    w = min(r, g, b)
    if w <= 0:
        return bytes((r, g, b, 0))
    m = WHITE_MIX
    return bytes((min(255, int(r - w + m[0] * w)), min(255, int(g - w + m[1] * w)), min(255, int(b - w + m[2] * w)), max(1, int(m[3] * w))))


def wled_white(d):
    """Welche LEDs haben eine eigene Weiß-LED? Aus der Antwort von WLED (json/) → Liste (von, bis) – bis nicht mehr dabei."""
    led, segs = (d.get("info") or {}).get("leds") or {}, (d.get("state") or {}).get("seg") or []
    caps, out = led.get("seglc") or [], []
    for i, sg in enumerate(segs):
        c = sg.get("lc") if isinstance(sg.get("lc"), int) else caps[i] if i < len(caps) else led.get("lc")
        if isinstance(c, int) and c & 1 and c & 2 and isinstance(sg.get("start"), int) and isinstance(sg.get("stop"), int) and sg["stop"] > sg["start"]:   # 1 = Farbe, 2 = Weiß
            out.append((sg["start"], sg["stop"]))
    return out


def wled_packets(colors, leds, start=0, white=None):
    """Bild (wenige „Segmente“) weich auf alle LEDs des Streifens strecken → WLED-Echtzeit-Pakete.
    Lernkarte: Die Effekte rechnen mit höchstens 60 Segmenten (das reicht fürs Auge und kostet wenig). Ein Streifen hat
    aber oft 100–300 LEDs. Darum wird zwischen zwei Segment-Farben weich überblendet – so sieht man keine Stufen.
    Paket: 02 = „DRGB“ (alle LEDs ab der ersten), 04 = „DNRGB“ (mit Start-Nummer – für Streifen über 490 LEDs und für
    Teil-Bereiche: mehrere „Lampen“ teilen sich dann einen Streifen, jede malt nur ihren Abschnitt);
    das zweite Byte sagt WLED, nach wie vielen Sekunden ohne neues Bild es wieder sein eigenes Programm zeigt.
    Lernkarte – white: Manche Streifen haben neben Rot/Grün/Blau eine vierte LED für Weiß (RGBW). Zwei Dinge gingen damit schief:
      1. Schickt man nur Rot/Grün/Blau, schaltet WLED die (meist warme) Weiß-LED von selbst dazu – das Strobe wurde gelblich.
      2. Lässt man sie aus und mischt Weiß aus Rot+Grün+Blau, ziehen alle drei zugleich vollen Strom. Auf einem langen Streifen
         bricht dabei die Spannung ein; Blau und Grün fallen zuerst aus, übrig bleibt ORANGE.
    Darum machen wir den Weiß-Anteil einer Farbe mit der Weiß-LED und geben etwas Blau dazu (WHITE_MIX): Das ergibt kühles Weiß
    mit etwa der Hälfte des Stroms. white sagt je LED, ob sie so eine vierte LED hat (05 = „DNRGBW“, vier Werte je LED).
    Alle übrigen bekommen weiter reine Farben; steht der Weiß-Wert auf 1, rechnet WLED selbst nichts dazu."""
    n = len(colors)
    out = bytearray()
    for i in range(leds):
        x = (i + 0.5) * n / leds - 0.5
        a = max(0, min(n - 1, int(math.floor(x))))
        b = min(n - 1, a + 1)
        f = max(0.0, min(1.0, x - a))
        ca, cb = colors[a], colors[b]
        out += bytes(max(0, min(255, int(ca[k] + (cb[k] - ca[k]) * f))) for k in range(3))
    if white:
        px = b"".join(white_mix(*out[i * 3:i * 3 + 3]) if any(a <= start + i < b for a, b in white)
                      else bytes(out[i * 3:i * 3 + 3]) + (b"\x01" if min(out[i * 3:i * 3 + 3]) > 0 else b"\x00") for i in range(leds))
        return [bytes([5, 2]) + struct.pack(">H", start + st) + px[st * 4:(st + 366) * 4] for st in range(0, leds, 366)]
    if leds <= 490 and not start:
        return [bytes([2, 2]) + bytes(out)]
    return [bytes([4, 2]) + struct.pack(">H", start + st) + bytes(out[st * 3:(st + 489) * 3]) for st in range(0, leds, 489)]


def wrap(raw):
    return json.dumps({"msg": {"cmd": "razer", "data": {"pt": base64.b64encode(raw).decode()}}}).encode()


def xor_end(raw):
    x = 0
    for b in raw:
        x ^= b
    return raw + bytes([x])


def app_packets(colors):
    """Segment-Farbbefehl der Govee-App (20 Bytes: 33 05 15 01 r g b 0 0 0 0 0 <Segment-Maske>, mit Nullen aufgefüllt, Prüfbyte).
    Je Farbe ein Paket; ähnliche Farben werden zusammengelegt, damit es wenige Pakete bleiben."""
    groups = {}
    for i, rgb in enumerate(colors):
        key = tuple(max(0, min(255, int(c))) // 32 * 32 for c in rgb)
        groups[key] = groups.get(key, 0) | (1 << i)
    out = []
    for (r, g, b), mask in groups.items():
        m = mask.to_bytes(max(2, (len(colors) + 7) // 8), "little")
        out.append(xor_end((bytes([0x33, 0x05, 0x15, 0x01, r, g, b, 0, 0, 0, 0, 0]) + m).ljust(19, b"\0")))
    return out


def frame(colors, gradient=False, proto="standard"):
    """Alle Segmente auf einmal: colors = [(r, g, b), …] mit Werten 0..255."""
    rgb3 = [bytes(max(0, min(255, int(c))) for c in rgb) for rgb in colors]
    if proto == "v2":
        body = bytes([0xB4, 1 if gradient else 0, len(colors)]) + b"".join(c + bytes([1 if i < 36 else 2]) for i, c in enumerate(rgb3))
    else:
        body = bytes([0xB0, 1 if gradient else 0, len(colors)]) + b"".join(rgb3)
    if proto in ("razer", "dreams"):
        return xor_end(b"\xbb\x00" + (b"\x0e" if proto == "razer" else b"\xfa") + body)
    raw = b"\xbb" + struct.pack(">H", len(body) - 1) + body
    x = 0
    for b in raw:
        x ^= b
    return raw + bytes([x])


class BeatGuess:
    """Geschätzter Takt für einen Lautsprecher, wenn Music Assistant keine Schläge mitschickt.

    Lernkarte: Music Assistant kennt den Takt eines Titels erst, wenn der Titel einmal ganz gelaufen ist. Beim ersten
    Hören kommen nur Lautstärke, Spektrum und Bass-Spitzen an. Früher zählte dann jede Lampe ihre Bass-Spitzen selbst:
    die Farben wechselten selten und liefen zwischen den Lampen auseinander. Jetzt schätzen wir aus den Bass-Spitzen
    EINEN Takt je Lautsprecher (Tempo und Lage der Schläge) und alle Lampen dort richten sich danach.

    So wird geschätzt: Wir merken uns die Zeitpunkte der Bass-Spitzen der letzten 16 Sekunden. Für jedes Tempo von 80 bis
    180 Schlägen pro Minute prüfen wir, wie gut die Spitzen auf ein gleichmäßiges Raster fallen (alle Spitzen als Zeiger
    auf einer Uhr, die genau einen Schlag lang läuft – fallen sie ins Raster, zeigen alle Zeiger in dieselbe Richtung).
    Das Tempo mit der größten Einigkeit gewinnt; die gemeinsame Richtung sagt, WO im Raster die Schläge liegen.
    Die Zeiten sind die der Musik (Server-Zeit in Mikrosekunden), darum gilt das Raster für alle Lampen gleich."""
    all = {}
    WIN, MIN_GAP = 16_000_000, 120_000                 # Gedächtnis 16 s · zwei Spitzen näher als 120 ms sind dieselbe

    def __init__(self, name=""):
        self.name = name
        self.peaks = deque()                           # (Zeit, Stärke)
        self.last_peak = self.est_at = 0
        self.period, self.phase, self.sure, self.locked = 0.0, 0.0, 0.0, False
        self.beats = deque(maxlen=96)                  # fertige Schläge (Zeit, ist Eins) – für alle Lampen dieselben
        self.gen_t, self.count, self.one_at = 0, 0, 0  # bis wohin erzeugt · laufende Nummer · Nummer der letzten festen Eins
        self.said = 0.0

    def feed(self, ts, val):
        """Eine Bass-Spitze (jede Lampe meldet sie; doppelte werden hier aussortiert)."""
        if val < 0.35 or ts - self.last_peak < self.MIN_GAP:
            return
        gap = ts - self.last_peak
        self.last_peak = ts
        self.peaks.append((ts, val))
        while self.peaks and ts - self.peaks[0][0] > self.WIN:
            self.peaks.popleft()
        if self.locked and self.period and gap > 2.5 * self.period:
            # Bass war weg und setzt wieder ein: das ist fast immer die Eins → der nächste erzeugte Schlag zählt als Eins
            self.one_at = self.count
        if ts - self.est_at >= 1_000_000:
            self.est_at = ts
            self.estimate()

    def estimate(self):
        if len(self.peaks) < 8:
            return
        best = (0.0, 0.0, 0.0)                         # (Einigkeit, Schlag-Dauer, Lage)
        total = sum(v for _, v in self.peaks)
        t0 = self.peaks[0][0]
        for half in range(160, 361):                   # 80,0 bis 180,0 BPM in halben Schritten
            per = 60_000_000.0 / (half / 2.0)
            x = y = 0.0
            for t, v in self.peaks:
                a = 2 * math.pi * ((t - t0) % per) / per
                x += v * math.cos(a)
                y += v * math.sin(a)
            r = math.hypot(x, y) / total
            # ein langsameres Tempo muss klar besser sein als das bisher beste (sonst gewinnt bei 90 BPM gern 180)
            if r > best[0] * (1.03 if best[0] else 1):
                best = (r, per, (math.atan2(y, x) % (2 * math.pi)) / (2 * math.pi) * per + t0)
        r, per, ph = best
        if r < 0.55:
            return                                     # zu uneinig: lieber beim bisherigen Raster bleiben
        if self.locked and abs(per - self.period) / self.period < 0.04:
            # nur nachstellen: Tempo sanft, Lage auf den nächstgelegenen Schlag des alten Rasters beziehen
            self.period += (per - self.period) * 0.3
            near = ph + round((self.phase - ph) / per) * per
            self.phase += (near - self.phase) * 0.3
        else:
            self.period, self.phase = per, ph
            if not self.locked or abs(60e6 / per - self.said) > 3:
                self.said = 60e6 / per
                log.info("Licht „%s“: keine Schläge von Music Assistant – Takt geschätzt auf %.0f BPM (Sicherheit %.2f)", self.name, self.said, r)
        self.sure, self.locked = r, True

    def due(self, seen, t):
        """Alle Schläge mit seen < Zeit ≤ t (für eine Lampe; seen = bis wohin sie schon gefragt hat)."""
        if not self.locked:
            return ()
        if t - self.last_peak > 20_000_000:            # 20 s keine Bass-Spitze: Raster nicht mehr glaubwürdig
            self.locked = False
            return ()
        if self.gen_t < t - 2_000_000:                 # frisch gestartet oder lange nicht gefragt: nicht nachholen
            self.gen_t = t - self.period
        nxt = self.phase + math.ceil((self.gen_t - self.phase) / self.period + 1e-6) * self.period
        if nxt - self.gen_t < 0.5 * self.period:       # Raster wurde gerade nachgestellt: keinen Doppelschlag erzeugen
            nxt += self.period
        while nxt <= t:
            self.beats.append((nxt, (self.count - self.one_at) % 4 == 0))
            self.count += 1
            self.gen_t = nxt
            nxt += self.period
        return [b for b in self.beats if seen < b[0] <= t]


class Room:
    """Gemeinsame Farbe aller Lampen, die demselben Lautsprecher folgen: eine Lampe zählt die Takte, die anderen übernehmen."""
    all = {}

    def __init__(self):
        self.color_no, self.leader = 0, None


REST = 0.14                                 # so hell steht die ruhende Seite (Party), wenn kein Grundleuchten eingestellt ist
LOUNGE_REST = 0.60                          # Lounge: ruhende Seite auf diesen Anteil gedimmt


def mix(a, b, k):
    """Zwei Farben mischen: k = 0 → a, k = 1 → b."""
    return b if k >= 0.999 else tuple(int(round(x + (y - x) * k)) for x, y in zip(a, b))


class GoveeSync(DmxLight):
    # Lernkarte – gemeinsamer Drop
    #   Ohne Wellenform hört jede Lampe selbst mit, ob ein Drop kommt. Weil jede ein wenig anders eingestellt ist, lag die
    #   Entscheidung manchmal knapp auseinander: sechs Lampen blitzten, eine nicht. Darum gilt jetzt: Erkennt EINE Lampe an
    #   einem Lautsprecher den Drop, blitzen ALLE Lampen dieses Lautsprechers mit (hier steht, wann das zuletzt war).
    drops = {}
    # Lernkarte – Strobe auf den Punkt beenden
    #   Die Strobe-Stellen aus der Wellenform sind an den Titel „angelegt“ (Takt-Abgleich). Bei gleichmäßigem Takt kann der
    #   Abgleich um einen oder zwei Schläge danebenliegen – der Strobe lief dann bis zu 1 s in den Bass-Einsatz hinein.
    #   Die Lampe hört aber selbst, wann der Bass wirklich zurückkommt. Passiert das in den letzten Sekunden eines Aufbaus,
    #   endet der Strobe genau dann – für alle Lampen am selben Lautsprecher (hier steht, wann das zuletzt war).
    cuts = {}
    client_id, name, tag = "pj-govee", "Jukebox Govee-Licht", "Govee-Licht"
    all = []                                # alle Lampen (für die Umschaltung der Paket-Form im laufenden Betrieb)

    def __init__(self, session, opt, ma_cmds, ma_host, idx=1):
        super().__init__(session, opt, ma_cmds, ma_host)
        # mehrere Lampen: jede meldet sich als eigenes Licht-Gerät bei Music Assistant an (eigene Rolle, eigener Effekt)
        if idx > 1:
            self.client_id, self.name, self.tag = "pj-govee%d" % idx, "Jukebox Govee-Licht %d" % idx, "Govee-Licht %d" % idx
        self.scene = "party_jukebox_govee%s_vorher" % ("" if idx == 1 else idx)
        self.hosts = [h.strip() for h in str(opt.get("govee_host") or "").replace(";", ",").split(",") if h.strip()]
        try:
            self.n = max(1, min(60, int(opt.get("govee_segments") or 7)))
        except (TypeError, ValueError):
            self.n = 7
        GoveeSync.all.append(self)
        self.mirror = bool(opt.get("govee_mirror"))
        self.n_out = self.n
        if self.mirror:                                              # gespiegelt: nur die halbe Lampe berechnen, die zweite Hälfte ist das Spiegelbild
            self.n = (self.n + 1) // 2
        col = str(opt.get("govee_color") or "").strip().lower()
        self.room, self.hue_off, self.room_seen = None, (0.5 if col == "gegen" else 0.0), -1
        key = str(opt.get("govee_player") or opt.get("wled_player") or opt.get("dmx_player") or opt.get("party_player") or "").strip().lower()
        self.key = key
        self.guess = BeatGuess.all.setdefault(key, BeatGuess(key))    # geschätzter Takt: einer je Lautsprecher, für alle Lampen dort
        self.guess_seen, self.guess_on = 0, False
        if col in ("raum", "gegen"):
            self.room = Room.all.setdefault(key, Room())
        self.place = str(opt.get("govee_place") or "").strip().lower()
        self.stage, self.voc_hi = Stage.of(key), 0.0                 # Raumbild (raumbild.py): eine Bühne je Lautsprecher
        pr = str(opt.get("govee_proto") or "").strip().lower()
        # Lernkarte: „Echtzeit-Modus an“ alle 2 s zu wiederholen braucht die Stehleuchte (sie fällt sonst heraus). Andere Modelle
        # (Stripes, Neon-Schlauch) zucken aber bei jeder Wiederholung kurz – bei Tempo 120 sind 2 s genau ein Takt, das sah aus
        # wie ein Zucken „immer auf der Eins“. Darum: nur die erste Lampe wiederholt von selbst; weitere Lampen nur mit dem
        # Zusatz „+halten“ an der Paket-Form (z. B. „standard+halten“).
        # „+halten20“ = nur alle 20 s wiederholen: viele Modelle fallen erst nach rund einer Minute heraus – so zuckt es selten.
        ks = float(opt.get("govee_keep") or 0)                       # Sekunden; 0 = nie auffrischen
        self.keep, self.keep_s = ks > 0, max(1.0, ks)
        pr = re.sub(r"\+halten\d*$", "", pr) or "standard"
        self.idx, self.label, self.quick, self.testing = idx, str(opt.get("govee_name") or "").strip(), False, False

        def frac(key):                                               # Prozent von der Licht-Seite → 0..1 (leer = Automatik)
            try:
                return None if opt.get(key) in (None, "") else max(0.0, min(1.0, float(opt.get(key)) / 100.0))
            except (TypeError, ValueError):
                return None
        self.floor_opt, self.punch_opt = frac("govee_floor"), frac("govee_punch")
        try:                                                         # Abklingen nach dem Schlag (ms, leer = wie das Licht-Profil vorgibt)
            self.decay_opt = None if opt.get("govee_decay_ms") in (None, "") else max(0.06, min(0.8, float(opt.get("govee_decay_ms")) / 1000.0))
        except (TypeError, ValueError):
            self.decay_opt = None
        # Strobe vor dem Einsatz: wie lange höchstens (Sekunden, leer = ganzer Aufbau) und um wie viel verschoben (ms, + = später)
        try:
            self.strobe_len = None if opt.get("govee_strobe_len") in (None, "") else max(1.0, min(30.0, float(opt.get("govee_strobe_len"))))
            self.strobe_shift = max(-4.0, min(4.0, float(opt.get("govee_strobe_shift_ms") or 0) / 1000.0))
        except (TypeError, ValueError):
            self.strobe_len, self.strobe_shift = None, 0.0
        self.proto = pr if pr in PROTOS else "standard"
        self.white = []                     # nur WLED: LED-Bereiche mit eigener Weiß-LED (siehe wled_packets)
        self.leds = 0                       # nur WLED: Anzahl der LEDs (fragt das Add-on beim Streifen selbst ab)
        def _int(key):
            try:
                return max(0, min(1500, int(float(opt.get(key) or 0))))
            except (TypeError, ValueError):
                return 0
        self.bridge = None                  # nur Philips Hue: die Verbindung zur Bridge (self.hue ist schon der Farbton!)
        if self.proto == "hue" and self.hosts:                       # Hue: die „Lampe“ ist ein ganzer Entertainment-Bereich der Bridge
            from huestream import HueStream
            self.bridge = HueStream(session, self.hosts[0], opt.get("hue_area"), self.tag, ha=self.ha, pause_entity=opt.get("hue_pause"))
        self.led_start = max(0, _int("wled_from") - 1)               # auf der Seite zählt die erste LED als 1
        self.led_count = _int("wled_count")                          # 0 = bis zum Ende des Streifens
        self.slow_at = 0.0
        eff = str(opt.get("govee_effect") or "balken").strip().lower()
        self.effect = eff if eff in EFFECTS else "balken"
        self.nb = max(1, int(round(self.n * 2 / 7)))                 # so viele Bänder unten sind „Bass“ (bis ca. 220 Hz), oben „Höhen“
        self.waves = []                     # Welle: laufende Lichtimpulse [Position, Stärke]
        self.kick, self.kick_at, self.glow, self.sway, self.bar_pos = 0.0, 0.0, 0.0, 0.0, 0   # Lounge: Schwellen auf den Schlag (siehe LOUNGE_KICK)
        self.line_k = 0                    # Welle: Nummer der gesungenen Zeile, die zuletzt Weiß ausgelöst hat
        self.lo_prev, self.sang = 0.0, False   # Welle: Bass im Bild davor; läuft gerade eine Gesangs-Zeile?
        self.hi_prev = 0.0
        self.was_calm = False               # kam gerade eine fast stille Stelle? Dann startet das Lauflicht auf dem nächsten Schlag neu
        self.voice, self.launches = 0.0, 0   # Gesang geglättet (ca. 0,25 s), gestartete Lichtimpulse (fürs Protokoll)
        self.mel_hi, self.wave_at = 0.0, -1e9   # lautester Gesang im Titel, letzter Start eines Lichtimpulses
        self.busy = 0.5                     # wie viel gerade los ist (0 = fast still, 1 = volle Stelle), geglättet
        self.strobe = opt.get("govee_strobe") is not False          # Strobe beim Drop (Standard: an)
        self.flip = False
        try:
            self.cue_early = float(opt.get("govee_strobe_early_ms") if opt.get("govee_strobe_early_ms") is not None else 2000) / 1000.0
        except (TypeError, ValueError):
            self.cue_early = 2.0                # Strobe aus der Wellenform so viel früher (Start und Ende)
        self.now_srv, self.one_src = None, "geschätzt"   # Server-Zeit des gerade Gezeigten; woher die „Eins“ kommt
        self.sat, self.bar_no, self.color_no = 1.0, 0, 0   # Sättigung der Takt-Farbe, Takt-Zähler, Platz in der Farbfolge
        fp = str(opt.get("govee_profile") or "").strip().lower()
        self.forced_profile = fp if fp in PROFILES else ""
        self.cues, self.cue_on = None, False   # Aufbauten aus der Wellenform des Titels (wavecue.py)
        try:
            self.drop_s = max(1.0, min(30.0, float(opt.get("govee_strobe_seconds") or 8)))   # Dauer des Strobes
        except (TypeError, ValueError):
            self.drop_s = 8.0
        self.acc, self.acc_n, self.prev_vec = [0.0] * self.n, 0, None   # Klang seit dem letzten Schlag / beim Schlag davor
        self.one_score, self.one_pos, self.one_moves = [0.0] * 4, 0, 0  # Einsätze je Schlag-Position, vermutete Eins
        self.bass_beats, self.one_set = deque(maxlen=3), -99            # Bass der letzten drei Schläge; wann die Eins zuletzt festgesetzt wurde
        self.build = []                     # (Lautstärke, Höhen) während der Bass weg ist – daraus: baut sich etwas auf?
        brk = str(opt.get("govee_break") or "").strip().lower()
        self.break_effect = brk if brk in EFFECTS else ""
        self.low, self.low_hi, self.mel = 0.0, 0.0, 0.0   # Bass geglättet, sein gewohnter Pegel, Mitte (Stimme) geglättet
        self.voc, self.voc_since, self.voc_log = False, None, -1e9   # läuft gerade KEIN Bass-Beat?
        self.win = deque([0.0], maxlen=int(1.5 * FPS))    # Bass der letzten 1,5 s
        self.low_min, self.low_max, self.voc_s = 1.0, 0.0, 0.0   # fürs Protokoll
        self.reverse = bool(opt.get("govee_reverse"))
        self.player = str(opt.get("govee_player") or opt.get("wled_player") or opt.get("dmx_player") or opt.get("party_player") or "").strip()
        self.delay_us = int(opt.get("govee_delay_ms") or 0) * 1000
        self.viz = {"types": ["loudness", "beat", "peak", "spectrum"], "rate_max": FPS,
                    "spectrum": {"n_disp_bins": max(4, self.n), "scale": "log", "f_min": 50, "f_max": 9000}}
        self.targets = []
        self.spec = [0.0] * self.n          # zuletzt fällige Bänder (0..1)
        self.bands = [0.0] * self.n         # geglättet für die Anzeige
        self.band_hi = 0.3                  # gewohntes Maximum der Bänder (leise/laute Titel gleich hoch)
        self.bar_hi, self.bar_lo = 0.0, 1.0  # was in den letzten Sekunden laut/leise war
        self.level = 0.0                    # Pegel des Balkens: springt sofort hoch, fällt in ca. 0,3 s ab
        self.entities = [e.strip().lower() for e in str(opt.get("govee_entity") or "").replace(";", ",").split(",") if e.strip().lower().startswith("light.")]
        self.lounge = lambda: MOOD["lounge"]   # vom Add-on gesetzt: Stimmung des Lautsprechers, dem diese Lampe folgt
        self.token = ""                     # vom Add-on gesetzt: Zugang zu Home Assistant (für „Zustand vorher“)
        self.mark, self.look_at, self.again, self.look_job, self.hold_till = (0, 0, 0), 0.0, 0, None, 0.0   # siehe still_ours() / test_pattern()
        self.on_at = 0.0                    # wann zuletzt „Echtzeit-Modus an“ geschickt wurde
        self.taken = False
        self.sent = 0
        self.lit_sum, self.e_min, self.e_max = 0, 1.0, 0.0   # fürs Protokoll: wie viele Segmente an, Bass von–bis

    # ------------------------------------------------------------------ Senden
    def push(self, data):
        for t in self.targets:
            try:
                self.sock.sendto(data, t)
            except OSError as e:
                if self.stat.get("err") != str(e):
                    self.stat["err"] = str(e)
                    log.info(self.tag + ": Senden an %s fehlgeschlagen: %s", t[0], e)

    def swell(self):
        """Helligkeit nach der Wellenform → Faktor (siehe Lernkarte bei SWELL). Einmal je Bild aufrufen."""
        x = self.cues.hill(-self.delay_us / 1e6, self.now_srv or None) if self.cues else None
        if x is None:                                                # keine Welle bekannt: gehörte Lautstärke, über ca. 2 s geglättet
            avg, top = getattr(self, "heard", None) or (self.loud, self.loud)
            avg += (self.loud - avg) * 0.025
            top = max(top * 0.9999, avg)
            self.heard = (avg, top)
            x = max(0.0, 1.0 - (top - avg) / 0.18)
        low, step = SWELL["lounge" if self.lounge() else "party"]
        self.hill = (x if getattr(self, "hill", None) is None else self.hill + (x - self.hill) * step)
        return low + (1.0 - low) * self.hill

    def breathe(self):
        """Lounge: langsames Atmen der Helligkeit → (Puls auf den Schlag, Atmen), beides Faktoren um 1 (Lernkarte bei LOUNGE_BREATH_S)."""
        amp = getattr(self, "breath", None) or 1.0
        self.breath = amp + ((LOUNGE_BREATH_CALM if self.voc else 1.0) - amp) * 0.02      # mit/ohne Bass langsam überblenden
        self.kick *= math.exp(-1.0 / FPS / LOUNGE_KICK_S)
        self.glow += (self.kick - self.glow) * 0.22                  # Anstieg abrunden: kein Blitz, sondern ein Schwellen
        self.sway += ((1.0 if self.prof().get("swell") and not self.voc else 0.0) - self.sway) * 0.05 # Puls beim Wechsel mit/ohne Bass langsam ein- und ausblenden
        pulse = 1.0 + LOUNGE_KICK * self.sway * (self.glow - 0.45)
        return pulse, (1.0 + LOUNGE_BREATH * self.breath * math.sin(2 * math.pi * time.monotonic() / LOUNGE_BREATH_S))

    def beat_kick(self, one, ts=None):
        """Schlag fürs Schwellen im Lounge-Modus merken: nur Schlag 1 und 3, bei sehr schnellen Titeln nur die 1.
        Dazu das Raumbild weiterzählen (ts = Server-Zeit des Schlags; umgerechnet auf unsere Uhr ist sie für alle Lampen gleich)."""
        self.bar_pos = 0 if one else self.bar_pos + 1
        now = time.monotonic()
        t = ts - self.offset if isinstance(ts, (int, float)) and self.offset is not None else us()
        self.stage.beat(t, one, getattr(self, "hill", None) or 0.0, self.voc or self.lounge())

    # ------------------------------------------------------------------ Raumbild
    def spots(self):
        """Plätze dieser Lampe: ein Wert – oder bei Hue „auto“ einer je Lampen-Kanal. None = ohne Platz."""
        if self.place.startswith("auto"):
            # Lernkarte: In der Hue-App schaut man ZUM Fernseher, unsere Plätze gelten vom Fernseher in den Raum. Darum ist
            # das Links der Hue-App (x negativ) bei uns rechts. „autod“ dreht es um, falls der Bereich anders angelegt ist.
            k = 1 if self.place == "autod" else -1
            return [(k * x, (1 - y) / 2) for x, y in (self.bridge.xy if self.bridge else [])]
        return [SPOTS.get(self.place)]

    def voice_level(self):
        """Wie präsent ist der Gesang gerade (0..1)? Aus der Klang-Analyse, sonst geschätzt aus den mittleren Bändern."""
        v = self.cues.curve("vocal", self.now_srv) if self.cues and self.now_srv else None
        if v is not None:
            return (v - 0.15) / 0.35
        m = self.mids()
        self.voc_hi = max(self.voc_hi * 0.9995, m)
        return (m - self.voc_hi + 0.30) / 0.25

    def acting(self, dt):
        return self.stage.look(self, self.spots(), us() - self.delay_us, dt, self.voice_level(), self.lounge())

    def rest_frame(self, eff):
        """So steht die ruhende Seite: Farben des Effekts, aber ohne jede Bewegung."""
        v, m = REST if self.floor_opt is None else self.floor_opt, max(1, self.n - 1)
        if eff == "ampel":
            return [colorsys_rgb(0.33 * (1 - i / m), v) for i in range(self.n)]
        if eff == "spektrum" and not self.room:
            return [colorsys_rgb(0.75 * i / m, v) for i in range(self.n)]
        return [colorsys_rgb(self.hue, v, self.sat)] * self.n

    async def blink(self):
        """Lampe zeigen: dreimal weiß blinken. Hue mit „auto“: erst alles, was als links gilt, danach rechts – zur Kontrolle der Seiten."""
        if self.testing:
            return
        self.testing, was = True, self.taken                         # solange malt das Takt-Licht nicht dazwischen
        log.info(self.tag + ": blinkt zur Kontrolle (Platz %s)", self.place or "keiner")
        try:
            if not was:
                await self.take()
            sides = [side_of(p, 0) if p else None for p in self.spots()]
            for only in ((0, 1) if len(sides) > 1 else (None,)):
                act = None if only is None else [(1.0 if s == only else 0.0, False) for s in sides]
                for _ in range(3):
                    for v in (255, 0):
                        for _ in range(8):                           # laufend senden: manche Lampen fallen sonst heraus
                            self.show([(v, v, v)] * self.n, act=act, rest=[(0, 0, 0)] * self.n, solid=[(0, 0, 0)] * self.n)
                            await asyncio.sleep(0.05)
                await asyncio.sleep(0.5)
            if not was:
                await self.give_back("Blinken fertig")
        finally:
            self.testing = False

    def soften(self, colors, swell=1.0):
        """Bild für den Lounge-Modus weich und gleichmäßig hell machen (siehe Lernkarte oben).
        Vom Effekt zählt nur die Helligkeit; die Farbe kommt aus der Lounge-Palette: Jede Lampe mit mehreren Segmenten
        zeigt die jetzige Farbe und die nächste ineinander übergehend (Lampen mit nur einem Segment nur die jetzige).
        Ergebnis: (Bild, dasselbe für die ruhende Seite – ohne Puls und gedimmt, dasselbe ohne Puls in voller Helligkeit)."""
        pal = self.prof().get("lounge") or PROFILES["standard"]["lounge"]
        no = (self.room.color_no if self.room else self.color_no) + (2 if self.hue_off else 0)      # „Gegenfarbe“ = zwei Farben weiter
        n = len(colors)
        spots = 3 if n >= 10 else 2                                  # lange Lampen zeigen drei Farben ineinander, kurze zwei
        pts = [colorsys_rgb(h, 1.0, sa) for h, sa in (pal[(no + j) % len(pal)] for j in range(spots))]
        prev = getattr(self, "soft", None)
        if not prev or len(prev) != n:
            prev = None
        pulse, breath = self.breathe()
        breath *= swell
        new, out, rest, solid = [], [], [], []
        for i, c in enumerate(colors):
            x = i / (n - 1.0) if n > 1 else 0.0
            j = min(spots - 2, int(x * (spots - 1)))                  # zwischen welchen beiden Farben liegt dieses Segment?
            want = [a + (b - a) * (x * (spots - 1) - j) for a, b in zip(pts[j], pts[j + 1])] + [max(c) / 255.0]              # Rot, Grün, Blau, Helligkeit
            one, two = prev[i] if prev else (want, want)
            step = (LOUNGE_COLOR,) * 3 + (LOUNGE_LIGHT,)
            one = [o + (w - o) * k for o, w, k in zip(one, want, step)]                       # 1. Stufe
            two = [t + (o - t) * k for t, o, k in zip(two, one, step)]                        # 2. Stufe glättet die erste noch einmal
            new.append((one, two))
            k = (LOUNGE_MIN + (LOUNGE_MAX - LOUNGE_MIN) * two[3]) * breath * 255.0 / max(1.0, *two[:3])   # Mischfarben nicht dunkler werden lassen
            out.append(tuple(int(round(min(255.0, t * k * pulse))) for t in two[:3]))
            rest.append(tuple(int(round(min(255.0, t * k * LOUNGE_REST))) for t in two[:3]))
            solid.append(tuple(int(round(min(255.0, t * k))) for t in two[:3]))
        self.soft = new
        return out, rest, solid

    def show(self, colors, swell=1.0, act=None, rest=None, solid=None):
        """Bild an die Lampe. act = Raumbild, je Ausgang (Mitmachen 0..1, ruhig statt Effekt?): 1 zeigt das Bild (bzw. solid = ruhig
        leuchtend in der Takt-Farbe), 0 das stehende Bild (rest).
        Ohne act bleibt alles beim Bild selbst – so laufen Strobe, Testmuster und das Aufleuchten im Quiz immer unverändert."""
        if self.lounge() and not self.testing:
            colors, rest, solid = self.soften(colors, swell)
        else:
            self.soft = None
            if swell < 0.999:
                dim = lambda img: [tuple(int(round(x * swell)) for x in c) for c in img] if img else img
                colors, rest, solid = dim(colors), dim(rest), dim(solid)
        if act and len(act) == 1:                                    # die ganze Lampe steht an einem Platz
            k, calm = act[0]
            colors, act = [mix(a, b, k) for a, b in zip(rest, solid if calm else colors)], None
        colors = self.turn(colors)
        if self.bridge:
            n = len(act or ())
            if n:                                                    # Hue „auto“: jeder Lampen-Kanal hat seinen eigenen Platz
                full, still, flat = (stretch(x, n) for x in (colors, self.turn(rest), self.turn(solid)))
                colors = [mix(b, c if calm else a, k) for a, b, c, (k, calm) in zip(full, still, flat, act)]
            self.bridge.send(colors)
        elif self.proto == "wled":
            for pkt in wled_packets(colors, self.leds or len(colors), self.led_start, self.white):
                self.push(pkt)
        elif self.proto in SLOW:                                     # langsame Wege: nicht jedes Bild schicken
            now = time.monotonic()
            if now - self.slow_at < SLOW[self.proto]:
                return
            self.slow_at = now
            if self.proto == "ganz":
                r, g, b = (sum(c[k] for c in colors) // max(1, len(colors)) for k in range(3))
                self.push(json.dumps({"msg": {"cmd": "colorwc", "data": {"color": {"r": int(r), "g": int(g), "b": int(b)}, "colorTemInKelvin": 0}}}).encode())
            else:
                self.push(json.dumps({"msg": {"cmd": "ptReal", "data": {"command": [base64.b64encode(x).decode() for x in app_packets(colors)]}}}).encode())
        else:
            self.push(wrap(frame(colors, proto=self.proto)))
        self.sent += 1
        self.lit_sum += sum(1 for c in colors if max(c) > 40)

    def turn(self, colors):
        """Bild so drehen oder spiegeln, wie die Lampe hängt."""
        if self.reverse:
            colors = colors[::-1]
        if self.mirror:
            colors = list(colors) + list(colors[::-1])[self.n_out % 2:]
        return colors

    async def take(self):
        """Lampe einschalten und in den Echtzeit-Modus bringen (zweimal – direkt nach dem Einschalten geht das erste oft unter)."""
        self.taken = True
        if self.entities:                                            # Zustand vorher merken (aus bleibt später aus)
            await self.ha("scene", "create", {"scene_id": self.scene, "snapshot_entities": self.entities})
        if self.bridge:
            await self.bridge.start()
            self.on_at = time.monotonic()
            return
        if self.proto == "wled":
            await self.wled_take()
            return
        self.push(json.dumps({"msg": {"cmd": "turn", "data": {"value": 1}}}).encode())
        await asyncio.sleep(0.2)
        # Lernkarte: Stand die Lampe vorher auf „Weißton“ (Farbtemperatur), zeigte sie im Echtzeit-Modus nur zwei Weißtöne
        # statt Farben. Darum zuerst kurz eine Farbe setzen – das schaltet sie in den Farb-Modus. (Der Zustand von vorher
        # kommt am Ende über „Lampe in Home Assistant“ zurück.)
        r, g_, b = colorsys_rgb(self.hue, 0.3, 1.0)
        self.mark, self.look_at, self.again = (r, g_, b), time.monotonic() + 8, 0
        self.push(json.dumps({"msg": {"cmd": "colorwc", "data": {"color": {"r": r, "g": g_, "b": b}, "colorTemInKelvin": 0}}}).encode())
        await asyncio.sleep(0.3)
        if self.proto not in NO_RT:
            self.push(wrap(ON))
            await asyncio.sleep(0.5)
            self.push(wrap(ON))
        self.on_at = time.monotonic()
        log.info(self.tag + ": Echtzeit-Modus an (%s, %d Segmente, Effekt %s, Paket-Form %s) · Feinabgleich %d ms · Strobe %s, verschoben %d ms, Länge %s, vorgezogen %d ms",
                 ", ".join(t[0] for t in self.targets), self.n, self.effect, self.proto, self.delay_us // 1000, "an" if self.strobe else "aus",
                 round(self.strobe_shift * 1000), "ganzer Aufbau" if self.strobe_len is None else "%g s" % self.strobe_len, round(self.cue_early * 1000))

    async def still_ours(self):
        """Hat jemand die Lampe umgeschaltet, während sie uns folgt? Dann zurückholen.
        Lernkarte: Beim Übernehmen setzen wir eine Farbe. Zeigt Home Assistant später eine andere (oder Weißton), kam danach noch ein Befehl an –
        z. B. ein verspätetes „wie vorher“ nach einem Neustart. Die Lampe hat den Echtzeit-Modus dann verlassen und steht still, obwohl wir weiter
        Bilder schicken. Höchstens dreimal je Übernahme, damit wir uns nicht mit einer Automation streiten."""
        try:
            async with self.session.get("http://supervisor/core/api/states/" + self.entities[0], headers={"Authorization": f"Bearer {self.token}"}, timeout=6) as r:
                a = (await r.json()).get("attributes") or {} if r.status == 200 else {}
        except Exception:
            return
        rgb, mode = a.get("rgb_color"), a.get("color_mode")
        if not self.taken or not mode or (mode != "color_temp" and rgb and max(abs(x - y) for x, y in zip(rgb, self.mark)) <= 14):
            return
        self.again += 1
        log.info(self.tag + ": Lampe wurde zwischendurch umgeschaltet (%s) → Echtzeit-Modus neu angefordert", "Weißton" if mode == "color_temp" else "andere Farbe")
        r, g_, b = self.mark
        self.push(json.dumps({"msg": {"cmd": "colorwc", "data": {"color": {"r": r, "g": g_, "b": b}, "colorTemInKelvin": 0}}}).encode())
        await asyncio.sleep(0.3)
        self.push(wrap(ON))
        await asyncio.sleep(0.4)
        self.push(wrap(ON))

    async def wled_http(self, host, body=None):
        """WLED über seine eigene Schnittstelle fragen (ohne body) oder schalten (mit body). Fehler → None."""
        try:
            url = "http://%s/json/%s" % (host, "state" if body is not None else "")
            kw = {"timeout": 4}
            async with (self.session.post(url, json=body, **kw) if body is not None else self.session.get(url, **kw)) as r:
                return await r.json(content_type=None) if r.status == 200 else None
        except Exception as e:
            log.info(self.tag + ": WLED %s nicht erreichbar – %s", host, e)
            return None

    async def wled_take(self):
        """WLED-Streifen übernehmen: LED-Anzahl erfragen, einschalten (vorher merken, ob er an war)."""
        self.wled_was = {}
        for host, _ in self.targets:
            d = await self.wled_http(host) or {}
            led = (d.get("info") or {}).get("leds") or {}
            n = led.get("count")
            self.white = wled_white(d) or self.white
            if isinstance(n, int) and n > 0:
                rest = max(1, n - self.led_start)                    # so viele LEDs liegen ab unserer ersten noch auf dem Streifen
                self.leds = max(self.leds, min(1500, rest, self.led_count or rest))
            st = d.get("state") or {}
            self.wled_was[host] = st.get("on")
            if st.get("on") is False:
                await self.wled_http(host, {"on": True})
        if not self.leds:
            self.leds = self.led_count or self.n_out * 4                               # Anzahl nicht erfragbar: Schätzwert, lieber zu wenig als nichts
        self.on_at = time.monotonic()
        log.info(self.tag + ": WLED-Streifen übernommen (%s, LED %d–%d, Bild aus %d Segmenten, Effekt %s%s)",
                 ", ".join(t[0] for t in self.targets), self.led_start + 1, self.led_start + self.leds, self.n_out, self.effect,
                 ", Weiß-LED auf %d davon" % sum(any(a <= i < b for a, b in self.white) for i in range(self.led_start, self.led_start + self.leds)) if self.white else "")

    async def give_back(self, why):
        self.taken = False
        if self.bridge:                                              # die Bridge stellt die Lampen selbst wieder her
            await self.bridge.stop()
            return
        self.show([(0, 0, 0)] * self.n)
        await asyncio.sleep(0.1)
        if self.proto == "wled":                                     # ohne neue Bilder zeigt WLED nach 2 s wieder sein eigenes Programm
            for host, was in (getattr(self, "wled_was", None) or {}).items():
                if was is False and not self.entities and not any(x is not self and x.taken and host in x.hosts for x in GoveeSync.all):   # ein anderer Abschnitt läuft noch: anlassen
                    await self.wled_http(host, {"on": False})
        for _ in range(2 if self.proto not in NO_RT else 0):
            self.push(wrap(OFF))
            await asyncio.sleep(0.3)
        if self.entities:
            await self.ha("scene", "turn_on", {"entity_id": "scene." + self.scene})
        log.info(self.tag + ": %s – Echtzeit-Modus aus, Lampe wieder %s", why, "wie vorher" if self.entities else "frei")

    async def ha(self, domain, service, data):
        if not self.token:
            return
        try:
            async with self.session.post(f"http://supervisor/core/api/services/{domain}/{service}", json=data,
                                         headers={"Authorization": f"Bearer {self.token}"}, timeout=8) as r:
                if r.status >= 400:
                    log.info(self.tag + ": %s.%s → %s", domain, service, r.status)
        except Exception as e:
            log.info(self.tag + ": %s.%s fehlgeschlagen: %s", domain, service, e)

    # ------------------------------------------------------------------ Grundgerüst anpassen
    async def setup(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setblocking(False)
            loop = asyncio.get_running_loop()
            for h in self.hosts:
                self.targets.append(((await loop.getaddrinfo(h, PORT, family=socket.AF_INET))[0][4][0], WLED_PORT if self.proto == "wled" else PORT))
        except Exception as e:
            log.info(self.tag + ": Adresse aus govee_host nicht erreichbar: %s", e)
            return False
        if self.targets:
            self.cues = WaveCues.get(self.session, self.ma_cmds, self.player)   # je Lautsprecher einmal, alle Lampen teilen sie sich
            if self.forced_profile:
                self.cues.forced = self.forced_profile
        return bool(self.targets)

    async def test_pattern(self, stay=False):
        """Beim Start: Lauflicht einmal hoch und wieder runter – zeigt, ob die Lampe den Echtzeit-Modus versteht."""
        log.info(self.tag + ": Testmuster an %s (Port %d)", ", ".join(t[0] for t in self.targets), PORT)
        self.testing = True                                          # solange malt das Takt-Licht nicht dazwischen
        try:
            await self.take()
            for i in list(range(1, self.n + 1)) + list(range(self.n - 1, -1, -1)):
                self.show([colorsys_rgb(0.33 * (1 - k / max(1, self.n - 1))) if k < i else (0, 0, 0) for k in range(self.n)])
                await asyncio.sleep(0.12)
            if stay:                                                 # nur, wenn dort gerade Musik läuft
                pl = (await self.ma_cmds(self.session, [("players/all", {})]))[0] or []
                want = str(self.player).lower()
                stay = any(want and want in (str(x.get("player_id", "")).lower(), str(x.get("name", "")).lower()) and "playing" in (x.get("playback_state"), x.get("state")) for x in pl if isinstance(x, dict))
            if stay:                                                 # Start: nicht erst „wie vorher“ und gleich wieder übernehmen – render() gibt ohne Musik selbst frei
                self.hold_till = time.monotonic() + 25
                self.show([(0, 0, 0)] * self.n)
            else:
                await self.give_back("Testmuster fertig")
        finally:
            self.testing = False

    def status(self):
        """Für die Licht-Seite: was macht diese Lampe gerade?"""
        return {"an": bool(self.enabled()), "aktiv": bool(self.taken), "bilder": self.sent, "folgt": self.player,
                "verbunden": bool(getattr(self, "playing", False)), "form": self.proto, "sperre": self.blocked}

    def send(self, v=None, rgb=None):
        return                                                       # das Grundgerüst sendet DMX – hier nichts zu tun

    def arrived(self, ts, kind, val):
        """Paket ist da (noch VOR dem Ton): Drop-Erkennung wie beim DMX-Licht – der Bass fällt eine Weile weg und kommt zurück."""
        if kind == T_LOUD:
            self.loud_in = val
        elif kind == T_SPEC and self.strobe and val:
            self.bass = sum(val[:self.nb]) / max(1, len(val[:self.nb]))
            hit = self.detector.feed(ts, self.bass, self.loud_in)
            if self.detector.low_since is not None:                  # Bass ist gerade weg: Spannung mitschreiben
                highs = sum(val[-self.nb:]) / self.nb if len(val) >= 4 else self.loud_in
                self.build.append((self.loud_in, highs))
                if len(self.build) > 2400:
                    del self.build[:1200]
            if hit:
                rise = self.build_rise()
                self.build = []
                if rise >= RISE_MIN:
                    self.events.append((ts, "drop", hit))           # wird im Bild genau zum Ton ausgelöst
                    log.info(self.tag + ": Drop erkannt · Aufbau %s s · Bass %s → %s (gewohnt %s) · Spannung stieg um %.2f"
                             % (hit["build_s"], hit["bass_before"], hit["bass"], hit["level"], rise))
                else:
                    log.info(self.tag + ": Bass kam zurück, aber ohne Aufbau (Spannung %+.2f, nötig %.2f) – kein Strobe · Pause %s s"
                             % (rise, RISE_MIN, hit["build_s"]))
            elif self.detector.low_since is None and self.build:
                self.build = []
        return False                                                 # alles normal einreihen (das Spektrum brauchen wir auch fürs Bild)

    def status_extra(self):
        n, self.sent = self.sent, 0
        lit, self.lit_sum = self.lit_sum / max(1, n), 0
        lo, hi, self.e_min, self.e_max = self.e_min, self.e_max, 1.0, 0.0
        txt = " · %d Bilder an die Lampe · im Schnitt %.1f von %d Segmenten an · Bass %.2f–%.2f" % (n, lit, self.n, lo, hi)
        if self.one_src == "Analyse":
            txt += " · Eins aus der Analyse"
        else:
            txt += " · Eins geschätzt auf Position %d (Einsätze %s, %d× verschoben)" % (self.one_pos + 1, "/".join("%.1f" % x for x in self.one_score), self.one_moves)
        self.one_moves = 0
        if self.effect == "welle" or self.break_effect == "welle":
            txt += " · %d Lichtimpulse (Gesang %.0f %% da)" % (self.launches, self.busy * 100)
            self.launches = 0
        if self.break_effect:
            txt += " · Bass-Hub %.2f–%.2f (lautester Bass %.2f) · %d s ohne Bass-Beat" % (self.low_min, self.low_max, self.low_hi, self.voc_s)
            self.low_min, self.low_max, self.voc_s = 1.0, 0.0, 0.0
        return txt

    def vocals_only(self, dt, now):
        """Läuft gerade KEIN Bass-Beat? (True = ruhige Stelle / nur Gesang → Equalizer statt Blitzen)
        Lernkarte: Erst wurde der Bass mit seinem „gewohnten“ Pegel der letzten 20 s verglichen. In einer langen ruhigen
        Stelle wurde die Ruhe selbst zum Gewohnten – das Licht sprang zurück aufs Blitzen, obwohl kein Beat lief.
        Jetzt zählt, was ein Bass-Beat wirklich ist: Die Bassdrum lässt das unterste Band im Sekundentakt auf- und
        abspringen. Wir sehen uns die letzten 1,5 s an: Wie weit springt der Bass (Hub), und kommt er dabei in die Nähe
        dessen, was in diesem Titel laut ist? Nur Gesang oder eine Fläche: wenig Hub oder zu leise → kein Beat."""
        bass = self.lows()
        self.win.append(bass)
        self.low += (bass - self.low) * (1 - math.exp(-dt / 0.3))
        top, bottom = max(self.win), min(self.win)
        self.low_hi = max(top, self.low_hi * math.exp(-dt / 90.0))  # lautester Bass im Titel (verblasst über ca. 90 s)
        swing = top - bottom
        # zwei Schwellen (an bei +0,02, aus bei −0,02): genau an der Grenze sprang es sonst alle paar Sekunden hin und her
        beat = swing >= SWING_MIN + (0.02 if self.voc else -0.02) and top >= 0.6 * self.low_hi
        # Lernkarte: Beginnt ein Titel ohne Bass, kennt das Mithören noch keinen lauten Bass – dann galt schon leises Brummen als Beat und die
        # Lampe pulsierte. Die Analyse kennt den ganzen Titel: Steht ihre Bass-Kurve hier (fast) auf null, ist kein Beat da. Punkt.
        low = self.cues.curve("low", self.now_srv) if self.cues and self.now_srv else None
        if low is not None and low < BASS_GONE:
            beat = False
        self.low_min, self.low_max = min(self.low_min, swing), max(self.low_max, swing)
        if beat != (not self.voc):                                   # Zustand will wechseln – aber erst, wenn es anhält
            self.voc_since = self.voc_since or now
            # Beat setzt ein: schnell reagieren (0,25 s). Beat setzt aus: erst wenn 1,5 s lang kein Schlag mehr kam, plus 0,5 s (insgesamt ca. 2 s).
            if now - self.voc_since > (0.25 if beat else 0.5):
                self.voc, self.voc_since = not beat, None
                if now - self.voc_log > 2:
                    self.voc_log = now
                    log.info(self.tag + ": %s (Hub %.2f, Spitze %.2f, lautester Bass %.2f) → %s",
                             "Bass-Beat da" if beat else "kein Bass-Beat", swing, top, self.low_hi, self.effect if beat else (self.break_effect or self.effect + " ohne Aufblitzen"))
        else:
            self.voc_since = None
        if self.voc:
            self.voc_s += dt
        return self.voc

    def lows(self):
        """Bass: das lauteste der unteren Bänder (bis ca. 220 Hz)."""
        return max(self.spec[:self.nb])

    def highs(self):
        return sum(self.spec[-self.nb:]) / self.nb

    def mids(self):
        """Mittlere Bänder (bei 7 Segmenten: Band 3–5, ca. 220–2000 Hz) – dort liegt die Stimme."""
        a, b = (self.nb, max(self.nb + 1, self.n - self.nb)) if self.n >= 5 else (min(1, self.n - 1), self.n)
        return sum(self.spec[a:b]) / max(1, b - a)

    def find_one(self):
        """Welcher der vier Schläge ist die „Eins“?
        Lernkarte: Music Assistant liefert hier nur die Schläge, nicht den Taktanfang (tracks_downbeats: false). Erst wurde
        einfach jeder 4. Schlag ab Start gezählt – die Farbe wechselte dann irgendwo im Takt. Jetzt hören wir hin:
        Neues setzt in der Musik fast immer auf der Eins ein (Bass kommt zurück, neue Spur, Akkordwechsel). Darum
        merken wir uns je Schlag-Position (1–4), wie stark der Klang dort gegenüber dem Schlag davor ZUGELEGT hat.
        Die Position mit den meisten Einsätzen gilt als Eins. Ältere Takte verblassen (ca. 30 Takte Gedächtnis).
        Gerechnet wird im 4/4-Takt (bei elektronischer Musik fast immer richtig). Dazu ein fester Anker: Setzt der Bass
        nach einer Pause wieder ein, ist das die Eins – dann wird sie sofort festgesetzt, nicht erst nach vielen Takten."""
        pos = self.beats % 4
        if self.acc_n:
            vec = [a / self.acc_n for a in self.acc]
            if self.prev_vec:
                gain = sum(max(0.0, c - p) for c, p in zip(vec, self.prev_vec))
                # der Klang seit dem letzten Schlag gehört zum Schlag davor: dort hat etwas eingesetzt
                was = (pos - 1) % 4
                self.one_score = [x * 0.992 for x in self.one_score]
                self.one_score[was] += gain
            self.prev_vec = vec
            # Stärkster Hinweis im 4/4-Takt: Nach einer Pause setzt der Bass praktisch immer auf der Eins wieder ein.
            # War der Bass in den drei Schlägen davor klar leiser und ist jetzt laut da → dieser Schlag ist die Eins (festsetzen).
            bass_now = max(vec[:self.nb])
            if (len(self.bass_beats) >= 3 and bass_now - max(self.bass_beats) >= 0.12 and bass_now >= 0.6 * self.low_hi
                    and self.beats - self.one_set > 8):
                was = (pos - 1) % 4
                self.one_score = [min(x, 2.0) for x in self.one_score]
                self.one_score[was] = 8.0
                if was != self.one_pos:
                    self.one_moves += 1
                    log.info(self.tag + ": Bass setzt ein → Eins neu gesetzt (Position %d)", was + 1)
                self.one_pos, self.one_set = was, self.beats
            self.bass_beats.append(bass_now)
        self.acc, self.acc_n = [0.0] * self.n, 0
        best = max(range(4), key=lambda i: self.one_score[i])
        rest = sorted(self.one_score)[-2]
        # nur umspringen, wenn die neue Position klar vorn liegt – sonst bleibt die bisherige Eins
        if best != self.one_pos and self.one_score[best] > 0.3 and self.one_score[best] > 1.25 * max(rest, self.one_score[self.one_pos]):
            self.one_pos = best
            self.one_moves += 1
        return pos == self.one_pos

    def build_rise(self):
        """Hat sich der Drop aufgebaut? Lernkarte: Erst blitzte es nach jeder Bass-Pause (auch nach einer ruhigen Strophe).
        Ein echter Aufbau wird aber lauter und heller (Trommelwirbel, Rauschen, das hochzieht). Darum vergleichen wir
        das letzte Viertel der Pause mit dem ersten: um wie viel sind Lautstärke oder Höhen gestiegen? (0,05 ≈ 3 dB)"""
        b = self.build
        if len(b) < 8:
            return 0.0
        q = max(2, len(b) // 4)
        avg = lambda part, i: sum(x[i] for x in part) / len(part)
        return max(avg(b[-q:], 0) - avg(b[:q], 0), avg(b[-q:], 1) - avg(b[:q], 1))

    def test_drop(self):
        """Von der Jukebox (Licht-Knopf lange drücken): Strobe von Hand auslösen."""
        self.drop_at = time.monotonic()
        log.info(self.tag + ": Drop-Test → Strobe")
        self.fire_drop({"bass": round(self.bass, 2), "bass_before": round(self.bass, 2)}, manual=True)
        return "Strobe an der Govee-Lampe (%d s)" % int(self.drop_s)

    def prof(self):
        """Licht-Profil des laufenden Titels (nach Musikrichtung, siehe wavecue.py)."""
        return self.cues.profile if self.cues else PROFILES["standard"]

    def next_color(self):
        """Am Taktanfang: nächste Farbe aus der Farbfolge des Profils – je nach Profil nur jeden 2. oder 4. Takt."""
        p = self.prof()
        self.bar_no += 1
        if self.bar_no % (max(LOUNGE_BARS, p["bars"] * 2) if self.lounge() else p["bars"]):
            return
        if self.room:
            # Lernkarte: Jede Lampe zählt die Takte für sich – ohne Abstimmung laufen die Farben nach kurzer Zeit auseinander.
            # Darum zählt im Raum nur EINE Lampe (die erste, die einen Farbwechsel meldet); alle übernehmen deren Stand.
            if self.room.leader is None:
                self.room.leader = self
            if self.room.leader is self:
                self.room.color_no += 1
            return
        self.color_no += 1                                           # läuft durch: Party- und Lounge-Palette sind verschieden lang
        self.hue, self.sat = p["colors"][self.color_no % len(p["colors"])]

    def room_color(self):
        """Stand der Raumfarbe übernehmen (jedes Bild geprüft, kostet nichts)."""
        if self.room and self.room.color_no != self.room_seen:
            self.room_seen = self.room.color_no
            cols = self.prof()["colors"]
            hue, self.sat = cols[self.room_seen % len(cols)]
            self.hue = (hue + self.hue_off) % 1.0

    # Lernkarte – Strobe gleichzeitig
    #   Der Feinabgleich je Lampe gleicht aus, dass manche beim Beat träger wirken. Beim Strobe verschob er aber auch den Einsatz:
    #   Eine Lampe mit −250 ms fing eine Viertelsekunde vor den anderen an, und das sieht man sofort. Darum gilt fürs Strobe EIN
    #   gemeinsamer Wert für alle Lampen am selben Lautsprecher (der mittlere). Wer eine Lampe trotzdem verschieben will, nimmt
    #   „Strobe verschieben“. Außerdem rechnen alle Lampen ihre Bilder im selben Uhr-Raster (tick), damit Hell und Dunkel zusammenfallen.
    def common_us(self):
        d = sorted(x.delay_us for x in GoveeSync.all if x.key == self.key) or [self.delay_us]
        return d[len(d) // 2]

    def shared_at(self, now):
        """Diese Lampe hat gerade etwas gehört – wann ist das für ALLE Lampen dran? (Sie selbst hört es je nach Feinabgleich früher.)"""
        return max(now, now + (self.common_us() - self.delay_us) / 1e6)

    @staticmethod
    async def tick(dt):
        """Bis zum nächsten Strich im gemeinsamen Raster warten (alle dt Sekunden einer)."""
        w = dt - time.time() % dt
        await asyncio.sleep(w if w > 0.004 else w + dt)

    def strobe_frame(self, now):
        """Weißes Strobe über die ganze Lampe: jedes zweite Bild hell (bei 20 Bildern/s = 10 Blitze pro Sekunde)."""
        # Takt des Blitzens aus der Uhr (nicht je Lampe mitzählen): so blitzen alle Lampen gleichzeitig statt abwechselnd
        self.flip = int((time.time() + 0.005) / 0.05) % 2 == 0      # Nummer des Bildes im gemeinsamen Raster: gerade = hell
        return [(255, 255, 255) if self.flip else (0, 0, 0)] * self.n

    def beat_only(self, dt):
        """Nur Bass-Beat: Die Lampe leuchtet ruhig in der Takt-Farbe (Grundleuchten) und pulsiert ausschließlich, wenn
        wirklich ein Bass-Schlag zu hören ist.
        Lernkarte: Die erste Fassung blitzte aufs Takt-Raster von Music Assistant, solange „ein Bass-Beat läuft“. Das Raster
        zählt aber auch in leiseren Stellen weiter, und die Erkennung „Beat läuft“ ist großzügig – das Licht pulsierte also
        auch dort, wo man keinen Bass hört. Jetzt zählt nur noch der Bass selbst: Springt der Pegel der tiefsten Töne
        plötzlich deutlich nach oben (ein Schlag der Bassdrum) und ist er dabei laut genug für diesen Titel, gibt es einen
        Impuls. Kein Schlag – kein Impuls, egal was Raster, Gesang oder Höhen tun."""
        now = time.monotonic()
        bass = self.lows()
        was = getattr(self, "kick_lvl", bass)
        self.kick_lvl = was + (bass - was) * 0.5                     # kurzes Gedächtnis: der Pegel „gerade eben“
        ref = max(0.15, self.low_hi)                                 # lautester Bass dieses Titels
        if bass - was > 0.18 * ref and bass > 0.5 * ref and now - getattr(self, "kick_at", 0.0) > 0.18:
            self.kick_at = now
            self.env = self.prof()["flash"]
        self.env *= math.exp(-dt / (self.decay_opt or self.prof()["decay"]))
        floor = 0.15 if self.floor_opt is None else self.floor_opt
        punch = 1.0 if self.punch_opt is None else self.punch_opt
        return [colorsys_rgb(self.hue, floor + (1 - floor) * punch * min(1.0, self.env), self.sat)] * self.n

    def pulse(self, dt):
        """Wie der DMX-Spot: ganze Lampe in der Takt-Farbe, blitzt auf jeden Schlag auf und klingt in ca. 0,2 s ab."""
        # Lernkarte: Das Grundleuchten hing hier zusätzlich an der Lautstärke im Moment – die Lampe zuckte also auch neben dem Schlag.
        # Jetzt steht es still: Bewegung kommt nur vom Schlag, und wie hell das Ganze ist, bestimmt die Wellenform (swell).
        # Ohne Bass-Beat blitzt nichts; dafür glimmt die Lampe heller, damit man den Farbwechsel im Takt sieht (wie bei der Welle).
        self.env *= math.exp(-dt / (self.decay_opt or self.prof()["decay"]))
        floor = 0.10 if self.floor_opt is None else self.floor_opt
        want = max(0.32, floor) if self.voc else floor
        self.smooth += (want - self.smooth) * 0.08                   # gleitend, kein Sprung
        punch = 1.0 if self.punch_opt is None else self.punch_opt
        return [colorsys_rgb(self.hue, max(punch * self.env, self.smooth), self.sat)] * self.n

    def parse(self, kind, d):
        if kind == T_SPEC and len(d) >= 2:
            n = min(self.n, len(d) // 2)
            return [v / 65535.0 for v in struct.unpack(">%dH" % n, d[:2 * n])]
        return super().parse(kind, d)

    # ------------------------------------------------------------------ Licht berechnen
    async def render(self):
        dt = 1.0 / FPS
        idle = 0.0
        while True:
            await self.tick(dt)
            now = time.monotonic()
            if self.testing:
                continue
            on = self.enabled()
            active = on and self.playing and now - self.last_frame < 3
            if on and 0 <= now - self.drop_at < self.drop_s and not active:   # Drop-Test ohne Musik: Strobe trotzdem zeigen
                if not self.taken:
                    await self.take()
                self.show(self.strobe_frame(now))
                idle = 0.0
                continue
            if not active:
                idle += dt
                # Schalter aus: sofort freigeben. Musikpause: erst nach 5 s (Titelwechsel soll nicht flackern).
                if self.taken and (not on or (idle > 5 and now > self.hold_till)):
                    await self.give_back("Licht-Schalter aus" if not on else "Musik aus")
                continue
            idle = 0.0
            if self.offset is not None:
                due = us() + self.offset - self.delay_us
                self.now_srv = due                                   # Server-Zeit dessen, was die Lampe gerade zeigt
                while self.events and self.events[0][0] <= due:
                    ts, kind, val = self.events.popleft()
                    if kind == T_LOUD:
                        self.loud = val
                    elif kind == T_SPEC:
                        self.spec = list(val) + [0.0] * (self.n - len(val))
                        self.acc = [a + b for a, b in zip(self.acc, self.spec)]
                        if self.cues and isinstance(ts, int):        # Bass und Lautstärke mitschreiben: damit findet der Takt-Abgleich die Stelle im Titel
                            nb = max(1, int(round(self.n * 0.21)))   # so viele der unteren Bänder liegen unter ca. 150 Hz
                            self.cues.heard(ts, sum(self.spec[:nb]) / nb, self.loud)
                        self.acc_n += 1
                    elif kind == "drop":
                        if self.cues and self.cues.have:             # Wellenform kennt die Aufbauten schon – Mithören löst dann nichts aus …
                            rest = self.cues.left(-self.delay_us / 1e6 + self.cue_early, self.now_srv, self.strobe_shift)
                            if self.cue_on and rest is not None and rest <= 3.0:     # … beendet aber einen Strobe kurz vor Schluss auf den Punkt
                                if now - GoveeSync.cuts.get(self.key, -1e9) > 5.0:
                                    GoveeSync.cuts[self.key] = self.shared_at(now)
                                    log.info(self.tag + ": Bass-Einsatz gehört – Strobe endet jetzt (laut Wellenform wären es noch %.1f s)", rest)
                            continue
                        if now - GoveeSync.drops.get(self.key, -1e9) < 3.0:
                            continue                                 # eine andere Lampe am selben Lautsprecher war schneller – läuft schon
                        self.drop_at = GoveeSync.drops[self.key] = self.shared_at(now)
                        log.info(self.tag + ": Drop ausgelöst → Strobe (alle Lampen an diesem Lautsprecher)")
                        self.fire_drop(val, manual=False)          # Ereignis „party_jukebox_drop“ an Home Assistant, wie beim DMX-Licht
                    elif kind == T_BEAT:
                        self.beats += 1
                        self.last_beat = now
                        # Ist das die „Eins“? Am besten weiß es die Analyse von Music Assistant (echte Taktanfänge);
                        # liegt keine vor oder fehlt der Abgleich noch, schätzen wir wie bisher.
                        guess = self.find_one()
                        sure = None
                        if self.cues and isinstance(ts, int):
                            self.cues.beat(ts)
                            sure = self.cues.is_one(ts)
                        self.one_src = "Analyse" if sure is not None else "geschätzt"
                        one = bool(val) or (sure if sure is not None else guess)
                        # aufblitzen nur, solange wirklich ein Bass-Beat läuft – das Takt-Raster zählt auch in ruhigen Stellen weiter
                        if self.effect != "beat":                    # „Nur Bass-Beat“ blitzt nicht aufs Takt-Raster, sondern auf echte Bass-Schläge (beat_only)
                            self.env = 0.0 if self.voc else (1.0 if one else 0.8) * self.prof()["flash"]
                        self.beat_kick(one, ts)
                        if one:                                      # Taktanfang: je nach Profil jeden, jeden 2. oder 4. Takt die nächste Farbe
                            self.next_color()
                    elif kind == T_PEAK and now - self.last_beat > 5:   # Music Assistant schickt keine Schläge (Titel noch nicht analysiert)
                        if isinstance(ts, int):
                            self.guess.feed(ts, val)                 # Bass-Spitze für den geschätzten Takt des Lautsprechers
                        if self.effect != "beat" and val > 0.35:
                            if not self.voc:
                                self.env = max(self.env, val * self.prof()["flash"])   # aufblitzen weiter auf die echte Bass-Spitze
                            if not self.guess.locked:                # noch kein Takt geschätzt: wie bisher jede 8. Spitze die Farbe wechseln
                                self.beats += 1
                                self.beat_kick(self.beats % 4 == 0, ts)
                                if self.beats % 8 == 0:
                                    self.next_color()
                # Geschätzter Takt: Schläge aus dem gemeinsamen Raster des Lautsprechers – Farbwechsel auf der Eins, bei allen Lampen gleichzeitig
                self.guess_on = now - self.last_beat > 5 and self.guess.locked
                if self.guess_on:
                    for bt, one in self.guess.due(self.guess_seen, due):
                        self.guess_seen = bt
                        self.beats += 1
                        self.one_src = "Schätzung"
                        self.beat_kick(one, bt)
                        if one:
                            self.next_color()
                else:
                    self.guess_seen = due
            self.room_color()
            if not self.taken:
                await self.take()
            elif self.entities and self.token and self.proto not in NO_RT and not self.bridge and self.again < 3 and now > self.look_at:
                self.look_at = now + (10 if now - self.on_at < 60 or self.keep else 30)
                self.look_job = asyncio.ensure_future(self.still_ours())
            elif self.keep and now - self.on_at > self.keep_s:
                # Lernkarte: Die Stehleuchte (H6076) fiel nach einigen Sekunden von selbst aus dem Echtzeit-Modus zurück
                # in ihr eigenes Programm – unsere Bilder kamen an, wurden aber nicht mehr gezeigt. Darum den Modus
                # regelmäßig neu anfordern.
                self.on_at = now
                if self.proto not in NO_RT:
                    self.push(wrap(ON))
            # Strobe: während eines Aufbaus laut Wellenform (endet genau auf dem Einsatz) – oder, ohne Wellenform, ein paar
            # Sekunden nach einem mitgehörten Drop – oder von Hand (Drop-Test)
            shared = GoveeSync.drops.get(self.key, -1e9)             # Drop, den eine andere Lampe hier erkannt hat: mitblitzen
            if shared > self.drop_at and self.strobe and not (self.cues and self.cues.have):
                self.drop_at = shared
            base = self.common_us()                                  # Strobe: gemeinsamer Feinabgleich statt des eigenen
            cue = bool(self.strobe and self.prof()["strobe"] and self.cues and self.cues.strobe(-base / 1e6 + self.cue_early, None if self.offset is None else us() + self.offset - base, self.strobe_shift, self.strobe_len))
            cut = GoveeSync.cuts.get(self.key, -1e9)                 # Bass-Einsatz gehört: Schluss für alle zugleich
            if cue and 0 <= now - cut < 6.0:
                cue = False
            if cue != self.cue_on:
                self.cue_on = cue
                if cue:
                    log.info(self.tag + ": Aufbau laut Wellenform → Strobe bis zum Einsatz")
            swell = self.swell()
            if (cue or 0 <= now - self.drop_at < self.drop_s) and not self.lounge():   # Lounge: nie Strobe
                self.show(self.strobe_frame(now))
            else:
                nobeat = self.vocals_only(dt, now)                   # läuft gerade kein Bass-Beat? (steuert auch das Aufblitzen)
                voc = bool(self.break_effect) and nobeat and self.effect != "beat"   # „Nur Bass-Beat“ kennt keinen Ersatz-Effekt
                eff = self.break_effect if voc else self.effect
                # Bass weg: der Balken folgt dann den Mitten (Gesang, Melodie) statt dem Bass, der ja gerade fehlt
                self.show(self.beat_only(dt) if eff == "beat" else self.spectrum(dt) if eff == "spektrum" else self.pulse(dt) if eff == "puls"
                          else self.wave(dt) if eff == "welle" else self.bar(dt, eff, voc), swell, self.acting(dt), self.rest_frame(eff), [colorsys_rgb(self.hue, 1.0, self.sat)] * self.n)

    def wave(self, dt):
        """Welle + Puls – für Flächen mit vielen Segmenten (z. B. 20 Dreiecke). Zwei Dinge, jedes an etwas anderem:
        - Puls (Schläge): Die ganze Fläche glimmt in der Takt-Farbe und pulsiert auf jeden Schlag kurz auf.
        - Lauflicht (Stimme): Beginnt eine Zeile oder Silbe, läuft ein WEISSER Impuls mit Schweif vom ersten zum letzten Segment.
          Keine Stimme = kein Weiß.
        Lernkarte: Früher blitzten dazu bei jeder Hi-Hat ein bis drei zufällige Segmente weiß auf. Bei schneller Musik ist das
        mehrmals pro Sekunde – es „hagelte“, und das Lauflicht ging darin unter. Darum ist Weiß jetzt allein der Stimme vorbehalten."""
        # Das Lauflicht hängt am Gesang (mittlere Bänder, ca. 220–2000 Hz – dort liegt die Stimme, aber auch Gitarre/Synth):
        # Wie präsent ist er? Gemessen am Lautesten des Titels in diesem Bereich: bis 6 dB darunter = voll da (1),
        # 18 dB darunter oder mehr = so gut wie weg (0).
        m = self.mids()
        self.mel_hi = max(self.mel_hi * 0.9995, m)
        lv = max(0.0, min(1.0, (m - self.mel_hi + 0.30) / 0.20))
        # Besser als raten: die Gesangs-Kurve aus der Analyse von Music Assistant (echte Stimm-Erkennung). Liegt sie vor
        # und stimmt der Takt-Abgleich, zählt nur sie – Gitarre oder Synth im selben Tonbereich lösen dann nichts mehr aus.
        voice = self.cues.curve("vocal", self.now_srv) if self.cues and self.now_srv else None
        if voice is not None:
            lv = max(0.0, min(1.0, (voice - 0.15) / 0.35))
        # leiser werden: gemächlich (0,8 s) – wieder da: sofort (0,1 s)
        self.busy += (lv - self.busy) * (1 - math.exp(-dt / (0.1 if lv > self.busy else 0.8)))
        full = self.busy
        if full < 0.4:
            self.was_calm = True
        # Einsatz der Stimme (neue Silbe/Zeile): die Mitte springt gegenüber dem Schnitt der letzten ca. 0,25 s nach oben
        now, calm = time.monotonic(), self.lounge()
        jump = m - self.voice
        self.voice += (m - self.voice) * (1 - math.exp(-dt / 0.25))
        # Trommeln und Becken springen auch in der Mitte hoch – aber mindestens so stark unten bzw. oben. Eine Stimme nicht.
        lo, hi = self.lows(), self.highs()
        drum = max(lo - self.lo_prev, hi - self.hi_prev)
        self.lo_prev, self.hi_prev = lo, hi
        sing = voice > 0.4 if voice is not None else full > 0.75     # ohne Analyse: nur, wenn die Mitte wirklich voll da ist
        start = sing and not self.sang                               # eine Zeile beginnt
        hop = sing and jump > 0.05 and drum < jump
        if voice is not None:
            # Lernkarte: Früher löste, solange „Stimme“ gemeldet war, jeder Sprung in den Mitten Weiß aus – auch ein Synthesizer. Jetzt zählen
            # nur noch die Zeilen-Anfänge (wavecue.sung_starts), und zwar genau in dem Moment, in dem sie zu hören sind.
            k, since = self.cues.line(self.now_srv)
            start, hop = k != self.line_k and since is not None and since < 0.4, False
            self.line_k = k
        self.sang = sing or (self.sang and full > 0.35)              # kurze Lücken zwischen Wörtern sind keine neue Zeile
        if (start or hop) and now - self.wave_at > (1.5 if calm else 0.6):
            self.wave_at = now
            if self.was_calm and full > 0.6:                         # Gesang ist zurück: langsame Reste weg, frisch starten
                self.was_calm, self.waves = False, []
            self.waves.append([0.0, min(1.0, 0.75 + max(0.0, jump) * 3)])
            self.launches += 1
        self.env *= math.exp(-dt / (self.decay_opt or self.prof()["decay"]))             # zusätzlich pulsiert die ganze Fläche auf jeden Schlag
        # ohne Bass-Beat: kein Aufblitzen – dafür glimmt die Fläche heller, damit man den Farbwechsel im Takt sieht
        # Lernkarte: Mit Grundhelligkeit 0,10 ging ein Stripe zwischen zwei Schlägen fast aus – im Raum wirkte das hart.
        # Lampen mit Raumfarbe glimmen darum deutlich heller (0,34); der Schlag hebt nur noch an statt ein- und auszuschalten.
        # … und der Schlag darf dafür bis zur vollen Helligkeit gehen (vorher nur bis 55 % – über dem helleren Grund sah man ihn kaum).
        # Lernkarte: Helligkeit wird nicht gleichmäßig empfunden – ein LED-Wert von 28 % sieht schon gut halb so hell aus wie 100 %.
        # Mit 28 % Grundleuchten war der Unterschied zwischen Schlag und Pause darum kaum zu sehen. 14 % wirkt wie „deutlich gedimmt“.
        floor = (0.14 if self.room else 0.10) if self.floor_opt is None else self.floor_opt
        punch = (1.0 if self.room else 0.55) if self.punch_opt is None else self.punch_opt
        base = max(max(0.32, floor) if self.voc else floor, punch * self.env)
        # Tempo des Lauflichts: Gesang voll da → in ca. 0,9 s einmal durch; Gesang fast weg → nur noch ein Fünftel so schnell
        speed = self.n / (3.0 if calm else 0.9) * (0.2 + 0.8 * full)      # Lounge: in 3 s gemächlich durch
        tail = 7.0 if calm else max(3.5, self.n * 0.4)
        for w in self.waves:
            w[0] += speed * dt
        self.waves = [w for w in self.waves if w[0] < self.n + tail][-6:]
        out = []
        for i in range(self.n):
            run = 0.0
            for pos, power in self.waves:
                d = pos - i                                          # Impuls: vorn scharf, nach hinten ca. 3 Segmente Schweif
                if 0 <= d < tail:
                    run = max(run, power * (1 - d / tail))
            r, g_, b = colorsys_rgb(self.hue, max(base, run), self.sat)
            if self.waves and voice is not None and not calm:         # solange Weiß läuft, tritt die Farbe zurück – sonst geht es neben hellen Schlägen unter
                r, g_, b = r * 0.45, g_ * 0.45, b * 0.45
            # Weiß nur bei echter Stimm-Erkennung (Klang-Analyse). Ohne sie ist „Stimme“ geraten → Impuls in der Takt-Farbe
            out.append((r + (255 - r) * run, g_ + (255 - g_) * run, b + (255 - b) * run) if run > 0.02 and voice is not None else (r, g_, b))
        return out

    def bar(self, dt, eff=None, voice=False):
        """Pegel aus dem Bass (die zwei untersten Bänder) – jeder Bassschlag lässt den Balken hochspringen.
        Lernkarte: Erst hing der Balken an der Gesamt-Lautstärke mit sehr trägem Abgleich (Minuten). Nach einem leisen
        Intro stand er dann dauernd auf Anschlag – alle Segmente an, eine Farbe. Darum jetzt: Bass statt Lautstärke
        und ein Abgleich über wenige Sekunden (was gerade leise/laut ist, zählt – nicht was vor zwei Minuten war)."""
        e = self.mids() if voice else self.lows()
        if e <= 0.0:
            e = self.loud                                            # kein Spektrum da → Lautstärke nehmen
        self.e_min, self.e_max = min(self.e_min, e), max(self.e_max, e)
        k = math.exp(-dt / 6.0)                                      # Abgleich über ca. 6 s
        self.bar_hi = max(e, self.bar_hi * k + e * (1 - k))
        self.bar_lo = min(e, self.bar_lo * k + e * (1 - k))
        lv = max(0.0, min(1.0, (e - self.bar_lo) / max(0.08, self.bar_hi - self.bar_lo)))
        lv = lv ** 1.5                                               # Ausschläge deutlicher: nur echte Spitzen füllen den Balken
        self.level = max(lv, self.level * math.exp(-dt / 0.25))
        pos = self.level * self.n                                    # z. B. 4,6 → 4 Segmente voll, das 5. zu 60 %
        out = []
        for i in range(self.n):
            part = max(0.0, min(1.0, pos - i))
            if i == 0:
                part = max(part, 0.25)                               # unterstes Segment glimmt immer (Lampe wirkt nicht "aus")
            hue = 0.33 * (1 - i / max(1, self.n - 1)) if (eff or self.effect) == "ampel" else self.hue
            out.append(colorsys_rgb(hue, part, 1.0 if (eff or self.effect) == "ampel" else self.sat))
        return out

    def spectrum(self, dt):
        self.band_hi = max(self.band_hi * 0.9995, max(self.spec) if self.spec else 0.0, 0.05)
        floor = 0.14 if self.floor_opt is None else self.floor_opt
        punch = 1.0 if self.punch_opt is None else self.punch_opt
        # Lernkarte: Das Spektrum zeigte nur, wie laut jedes Frequenzband ist. Läuft Musik durch, sind die Bänder dauernd voll –
        # zwischen zwei Schlägen wurde es nicht dunkler. Darum pulsiert es jetzt mit: auf den Schlag volle Höhe, dazwischen
        # sackt es auf rund ein Drittel ab. Ohne Bass-Beat (ruhige Stelle) bleibt es beim reinen Spektrum.
        self.env *= math.exp(-dt / (self.decay_opt or max(0.18, self.prof()["decay"])))
        beat = 1.0 if self.voc else 0.32 + 0.68 * min(1.0, self.env)
        out = []
        for i in range(self.n):
            v = max(0.0, min(1.0, self.spec[i] / self.band_hi))
            # Lernkarte: Mit „v * v“ und schnellem Abklingen ging die Lampe zwischen zwei Schlägen fast aus – das wirkte hart
            # wie ein Blinken. Jetzt: sanftere Kurve, langsameres Abklingen und ein Grundleuchten, auf dem die Ausschläge sitzen.
            v = v ** 1.5
            if self.voc:                                             # kein Bass-Beat: nichts zappelt, die Bänder gleiten nur langsam mit
                self.bands[i] += (v - self.bands[i]) * (1 - math.exp(-dt / 1.5))
            else:
                self.bands[i] = max(v, self.bands[i] * math.exp(-dt / 0.3))
            if self.room:                                            # Raumfarbe: enger Farbverlauf um die eigene Farbe statt Regenbogen
                out.append(colorsys_rgb(self.hue - 0.10 + 0.20 * i / max(1, self.n - 1), min(1.0, floor + (1 - floor) * punch * beat * self.bands[i]), self.sat))
            else:
                out.append(colorsys_rgb(0.0 + 0.75 * i / max(1, self.n - 1), min(1.0, floor + (1 - floor) * punch * beat * self.bands[i])))   # Bass rot … Höhen violett
        return out


def colorsys_rgb(hue, v=1.0, sat=1.0):
    return tuple(int(round(x * 255)) for x in colorsys.hsv_to_rgb(hue % 1.0, max(0.0, min(1.0, sat)), max(0.0, min(1.0, v))))
