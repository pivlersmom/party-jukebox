"""Alexa-Skill für JUKEIT: prüfen, ob eine Anfrage wirklich von Amazon kommt, den Satz zusammensetzen, das Sprachmodell erzeugen.

Lernkarte – so läuft ein Satz:
  Echo → Amazon → deine Home-Assistant-Adresse (Erweiterung „JUKEIT Alexa“) → hier → voice.py → Music Assistant
Amazon schickt keinen freien Text, sondern Bausteine: {titel}, {art}, {person}, {ort}. Welche Wörter dort zu erwarten sind, steht im
Sprachmodell. Darum trägt JUKEIT eure eigenen Podcasts, Namen und Lautsprecher dort ein – so versteht Alexa sie viel besser.
"""
import asyncio
import base64
import datetime
import os
import re
import tempfile
from urllib.parse import urlparse

# Rufname: „Jukebox“ allein ist zu allgemein – ein Echo Show mit Fire TV öffnet dann eine App aus dem Store
NAME_DE, NAME_EN = "meine jukebox", "my jukebox"
ARTEN = {"podcast": ["podcasts"], "hörbuch": ["hörspiel"], "album": ["platte"], "lied": ["song", "titel"], "playlist": ["wiedergabeliste"],
         "radio": ["sender", "radiosender"], "künstler": ["band", "gruppe"]}
KINDS_EN = {"podcast": ["podcasts"], "audiobook": ["audio book"], "album": ["record"], "song": ["track"], "playlist": [], "radio": ["station", "radio station"], "artist": ["band"]}
# Beispiele, damit Alexa die Vielfalt von Titeln lernt; dazu kommen die eigenen aus Music Assistant
SEED_DE = ["Die drei Fragezeichen", "Bibi Blocksberg", "Benjamin Blümchen", "Tagesschau in hundert Sekunden", "Weihnachtslieder", "Queen", "Abba", "Helene Fischer",
           "Neunziger Party", "Sherlock Holmes", "Die Schule der magischen Tiere", "Nachrichten", "Lustiges für die Autofahrt", "Rock Klassiker"]
SEED_EN = ["The Daily", "Sherlock Holmes", "Bedtime Stories", "Queen", "Abba", "Christmas songs", "Nineties party", "Morning news", "Rock classics", "Stuff You Should Know"]


# ---------------------------------------------------------------- Kommt die Anfrage von Amazon?
_CERTS = {}


def cert_url_ok(url):
    u = urlparse(url or "")
    try:
        port = u.port
    except ValueError:
        return False
    return (u.scheme.lower() == "https" and (u.hostname or "").lower() == "s3.amazonaws.com" and port in (None, 443)
            and os.path.normpath(u.path).startswith("/echo.api/"))


async def _ssl(*args, data=None):
    p = await asyncio.create_subprocess_exec("openssl", *args, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, err = await asyncio.wait_for(p.communicate(data), 5)
    return p.returncode, out, err


async def verify_signature(session, url, sig, raw):
    """Unterschrift von Amazon prüfen (Zertifikatskette, Name echo-api.amazon.com, SHA-256)."""
    if not cert_url_ok(url) or not sig:
        return False
    pem = _CERTS.get(url)
    if not pem:
        async with session.get(url, timeout=5) as r:
            if r.status != 200:
                return False
            pem = await r.text()
        if len(pem) > 60000:
            return False
    certs = re.findall(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", pem, re.S)
    if not certs:
        return False
    with tempfile.TemporaryDirectory() as d:
        leaf, chain, pub, sf = (os.path.join(d, x) for x in ("leaf.pem", "chain.pem", "pub.pem", "sig"))
        for path, text in ((leaf, certs[0]), (chain, "\n".join(certs[1:]) or certs[0])):
            with open(path, "w") as f:
                f.write(text + "\n")
        rc, _, _ = await _ssl("verify", "-verify_hostname", "echo-api.amazon.com", "-untrusted", chain, leaf)
        if rc:
            return False
        rc, key, _ = await _ssl("x509", "-in", leaf, "-pubkey", "-noout")
        if rc:
            return False
        try:
            with open(pub, "wb") as f:
                f.write(key)
            with open(sf, "wb") as f:
                f.write(base64.b64decode(sig, validate=True))
        except ValueError:
            return False
        rc, _, _ = await _ssl("dgst", "-sha256", "-verify", pub, "-signature", sf, data=raw)
    if rc == 0:
        _CERTS.clear()
        _CERTS[url] = pem
    return rc == 0


def fresh(ts, now=None):
    """Höchstens 150 Sekunden alt – sonst könnte jemand eine alte Anfrage wiederholen."""
    try:
        t = datetime.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        return abs(((now or datetime.datetime.now(datetime.timezone.utc)) - t).total_seconds()) <= 150
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------- Bausteine → Satz
def slot(intent, name):
    """Wert eines Bausteins; kennt Alexa den Eintrag aus unserem Modell, gilt dessen Schreibweise."""
    s = (intent.get("slots") or {}).get(name) or {}
    for a in (s.get("resolutions") or {}).get("resolutionsPerAuthority") or []:
        if ((a.get("status") or {}).get("code")) == "ER_SUCCESS_MATCH" and a.get("values"):
            return str((a["values"][0].get("value") or {}).get("name") or "").strip()
    v = str(s.get("value") or "").strip()
    return "" if v == "?" else v


def sentence(intent):
    """Absicht + Bausteine → deutscher Satz für voice.py. None = keine Musik-Absicht."""
    n = intent.get("name") or ""
    titel, art, person, ort, frei = (slot(intent, x) for x in ("titel", "art", "person", "ort", "frei"))
    tail = (" für " + person if person else "") + (" auf " + ort if ort else "")
    if n in ("AMAZON.PauseIntent", "AMAZON.StopIntent", "PauseIntent"):
        return "Stopp" + (" auf " + ort if ort else "")
    if n == "AMAZON.ResumeIntent":
        return "Weiter"
    if n in ("AMAZON.NextIntent", "AMAZON.PreviousIntent"):
        return "Nächstes Lied" if n == "AMAZON.NextIntent" else "Vorheriges Lied"
    if n in ("VorIntent", "ZurueckIntent", "WeiterspielenIntent") and ort:
        return {"V": "Nächstes Lied", "Z": "Vorheriges Lied", "W": "Musik weiter"}[n[0]] + " auf " + ort
    if n == "OrtIntent" and ort:                             # Antwort auf „Welcher Raum?“ – siehe party_alexa()
        return ort
    if n == "WasIntent":
        return "Was läuft" + (" auf " + ort if ort else "")
    if n in ("LauterIntent", "LeiserIntent"):
        return ("Lauter" if n == "LauterIntent" else "Leiser") + (" auf " + ort if ort else "")
    ort2 = slot(intent, "zweiter")
    was = "Übertrage den Podcast" if art in ("podcast", "hörbuch", "audiobook") else "Übertrage die Musik"
    if n == "VerbindeIntent" and (ort or ort2):              # zwei Räume – versteht Alexa nur einen, kommt er zur laufenden Musik dazu
        return "Verbinde " + " mit ".join(x for x in (ort, ort2) if x)
    if n == "TrenneIntent" and (ort or ort2):
        return "Trenne " + " von ".join(x for x in (ort, ort2) if x)
    if n == "DazuIntent" and ort:
        return "Verbinde " + ort
    if n == "RausIntent" and ort:
        return "Trenne " + ort
    if n == "UmzugIntent" and ort and ort2:
        return was + " von " + ort + " auf " + ort2
    if n == "MitnehmenIntent":                               # ohne Raum: {} füllt party_alexa() nach der Rückfrage
        return was + " auf " + (ort or "{}")
    if n in ("UeberallIntent", "AufloesenIntent"):
        return "Musik überall" if n == "UeberallIntent" else "Gruppe auflösen"
    if n == "SpieleIntent" and titel:
        return "Spiele " + ("den " + art + " " if art else "") + titel + tail
    if n == "WeiterIntent" and titel:
        return "Setze " + ("den " + art + " " if art else "") + titel + tail + " fort"
    if n == "MeinIntent":
        return "Setze meinen " + (art or "podcast") + tail + " fort"
    if n == "NeuesteIntent" and titel:
        return "Spiele die neueste Folge von " + titel + tail
    if n == "ErsteIntent" and titel:
        return "Spiele die erste Folge von " + titel + tail
    if n == "FreiIntent" and frei:
        return "Spiele " + frei
    return None


def answer(text, end=True, ask="", directives=None, keep=None):
    r = {"shouldEndSession": end}
    if text:
        r["outputSpeech"] = {"type": "PlainText", "text": text[:600]}
    if ask:
        r["reprompt"] = {"outputSpeech": {"type": "PlainText", "text": ask}}
    if directives:
        r["directives"] = directives
    return {"version": "1.0", "response": r, **({"sessionAttributes": keep} if keep else {})}


# ---------------------------------------------------------------- Sprachmodell mit den eigenen Namen
def call_name(name, en=False):
    """Rufname prüfen: nur Buchstaben und Leerzeichen, klein, 2 bis 50 Zeichen."""
    s = re.sub(r"\s+", " ", re.sub(r"[^a-zäöüß' ]", " ", str(name or "").lower())).strip()
    return s if 2 <= len(s) <= 50 and "alexa" not in s else NAME_EN if en else NAME_DE


def spoken(name):
    """Titel so, wie Alexa ihn als Wert annimmt: ohne Sonderzeichen, einzelne Großbuchstaben als „T. S.“."""
    s = str(name or "").replace("???", " Fragezeichen ").replace("&", " und ").replace("+", " plus ")
    s = re.sub(r"[^\w\s.'-]", " ", s).replace("_", " ")
    s = re.sub(r"\b(?=[A-ZÄÖÜ]{2,3}\b)(?=[A-Z]*)([BCDFGHJKLMNPQRSTVWXZ]{2,3})\b", lambda m: " ".join(c + "." for c in m.group(1)), s)
    return re.sub(r"\s+", " ", s).strip(" .-'") + ("." if re.search(r"\b[A-Z]\.$", re.sub(r"\s+", " ", s).strip()) else "")


def values(names, limit):
    """Liste von Namen → Slot-Werte ohne Doppelte. Der Name bleibt erhalten, die gesprochene Form wird Synonym."""
    out, seen = [], set()
    for n in names:
        n = re.sub(r"\s+", " ", str(n or "")).strip()[:120]
        sp = spoken(n)[:120]
        if not n or not sp or n.lower() in seen:
            continue
        seen.add(n.lower())
        clean = re.fullmatch(r"[\w\s.'-]+", n)
        v = {"value": n if clean else sp}
        if clean and sp.lower() != n.lower():
            v["synonyms"] = [sp]
        out.append({"name": v})
        if len(out) >= limit:
            break
    return out


def _samples_de():
    T = ["", " für {person}", " im {ort}", " in der {ort}", " auf {ort}", " für {person} im {ort}", " für {person} in der {ort}", " für {person} auf {ort}"]
    A = ["den {art} {titel}", "das {art} {titel}", "die {art} {titel}", "{art} {titel}"]
    return {
        "SpieleIntent": [v + " " + x + t for v in ("spiele", "spiel", "starte") for x in ["{titel}"] + A[:3] for t in T] + ["höre {titel}", "ich möchte {titel} hören", "ich will {titel} hören", "spiele {art} {titel}"],
        "WeiterIntent": [x + t + " fort" for x in ("setze {titel}", "setze die wiedergabe von {titel}", "setze den {art} {titel}", "setze das {art} {titel}") for t in T]
        + ["spiele {titel}" + t + " weiter" for t in T] + ["mach mit {titel} weiter", "weiter mit {titel}", "höre {titel} weiter"],
        "MeinIntent": ["spiele " + m + " {art}" + t for m in ("meinen", "mein") for t in T] + ["setze " + m + " {art}" + t + " fort" for m in ("meinen", "mein") for t in T]
        + ["spiele " + m + " {art} weiter" for m in ("meinen", "mein")],
        "NeuesteIntent": ["spiele die " + w + " folge von {titel}" + t for w in ("neueste", "neuste", "aktuelle", "letzte") for t in T],
        "ErsteIntent": ["spiele die erste folge von {titel}" + t for t in T],
        "PauseIntent": [w + p + " {ort}" for w in ("stopp", "pause", "pausiere") for p in (" im", " in der", " auf")],
        "WasIntent": ["was läuft", "was läuft gerade", "was ist das für ein lied", "wer singt das"] + ["was läuft" + p + " {ort}" for p in (" im", " in der", " auf")],
        "LauterIntent": ["lauter", "musik lauter", "mach lauter", "mach die musik lauter"] + ["mach" + p + " {ort} lauter" for p in (" im", " in der")] + ["lauter" + p + " {ort}" for p in (" im", " in der", " auf")],
        "LeiserIntent": ["leiser", "musik leiser", "mach leiser", "mach die musik leiser"] + ["mach" + p + " {ort} leiser" for p in (" im", " in der")] + ["leiser" + p + " {ort}" for p in (" im", " in der", " auf")],
        "VerbindeIntent": ["verbinde " + a + "{ort} mit " + b + "{zweiter}" for a in ("", "die ", "das ") for b in ("", "der ", "dem ")]
        + ["verbinde {ort} und {zweiter}", "verbinde die {ort} und das {zweiter}", "{ort} mit {zweiter} verbinden", "{ort} und {zweiter} verbinden", "gruppiere {ort} mit {zweiter}", "gruppiere {ort} und {zweiter}"],
        "TrenneIntent": ["trenne " + a + "{ort} " + b + " {zweiter}" for a in ("", "die ", "das ") for b in ("von", "von der", "vom")] + ["trenne {ort} und {zweiter}", "{ort} und {zweiter} trennen"],
        "DazuIntent": ["nimm " + a + "{ort} dazu" for a in ("", "die ", "das ")] + ["hole " + a + "{ort} dazu" for a in ("", "die ", "das ")]
        + ["verbinde " + a + "{ort}" for a in ("", "die ", "das ")] + ["{ort} dazu", "{ort} dazunehmen", "musik auch in der {ort}", "musik auch im {ort}"],
        "RausIntent": ["nimm " + a + "{ort} " + w for a in ("", "die ", "das ") for w in ("raus", "heraus", "weg")] + ["trenne " + a + "{ort}" for a in ("", "die ", "das ")] + ["{ort} raus"],
        "UmzugIntent": [v + a + "{ort} " + b + " {zweiter}" for v in ("übertrage die musik ", "bring die musik ", "übertrage den {art} ", "übertrage das {art} ") for a in ("vom ", "von ", "von der ", "aus der ") for b in ("ins", "in die", "auf")],
        "MitnehmenIntent": ["übertrage die musik", "musik übertragen", "nimm die musik mit", "übertrage den {art}", "übertrage das {art}", "nimm den {art} mit"] + ["übertrage " + a + " {art} " + p + " {ort}" for a in ("den", "das") for p in ("in die", "ins", "in den", "auf")] + ["übertrage die musik " + p + " {ort}" for p in ("in die", "ins", "in den", "auf", "nach")] + ["nimm die musik mit " + p + " {ort}" for p in ("in die", "ins", "in den")]
        + ["hole die musik " + p + " {ort}" for p in ("in die", "ins", "in den")],
        "UeberallIntent": ["musik überall", "spiele die musik überall", "spiele überall", "musik in allen räumen", "musik im ganzen haus", "alle lautsprecher verbinden", "verbinde alle lautsprecher"],
        "AufloesenIntent": ["gruppe auflösen", "löse die gruppe auf", "alle lautsprecher trennen", "trenne alle lautsprecher"],
        "VorIntent": [x + p + " {ort}" for x in ("nächstes lied", "lied vor", "nächster titel", "spiele das nächste lied") for p in (" im", " in der", " auf")],
        "ZurueckIntent": [x + p + " {ort}" for x in ("vorheriges lied", "lied zurück") for p in (" im", " in der", " auf")],
        "WeiterspielenIntent": [x + p + " {ort}" for x in ("musik weiter", "weiter") for p in (" im", " in der", " auf")],
        "OrtIntent": ["{ort}", "im {ort}", "in der {ort}", "auf {ort}", "das {ort}", "die {ort}", "ich meine {ort}"],
        "FreiIntent": ["suche {frei}", "suche nach {frei}", "finde {frei}"],
    }


def _samples_en():
    T = ["", " for {person}", " in the {ort}", " on {ort}", " for {person} in the {ort}", " for {person} on {ort}"]
    return {
        "SpieleIntent": [v + " " + x + t for v in ("play", "start") for x in ("{titel}", "the {art} {titel}") for t in T] + ["listen to {titel}", "play {art} {titel}", "i want to listen to {titel}"],
        "WeiterIntent": [v + " {titel}" + t for v in ("continue", "resume", "keep playing") for t in T] + ["continue the {art} {titel}" + t for t in T],
        "MeinIntent": [v + " my {art}" + t for v in ("play", "continue", "resume") for t in T],
        "NeuesteIntent": ["play the " + w + " episode of {titel}" + t for w in ("latest", "newest") for t in T],
        "ErsteIntent": ["play the first episode of {titel}" + t for t in T],
        "PauseIntent": [w + p + " {ort}" for w in ("stop", "pause") for p in (" in the", " on")],
        "WasIntent": ["what's playing", "what is playing", "what song is this", "who sings this", "what's playing in the {ort}", "what's playing on {ort}"],
        "LauterIntent": ["turn it up", "turn the music up", "turn it up in the {ort}", "turn it up on {ort}"],
        "LeiserIntent": ["turn it down", "turn the music down", "turn it down in the {ort}", "turn it down on {ort}"],
        "VerbindeIntent": [v + " " + a + "{ort} " + w + " " + b + "{zweiter}" for v in ("connect", "group") for w in ("with", "and") for a, b in (("", ""), ("the ", "the "))],
        "TrenneIntent": [v + " " + a + "{ort} from " + b + "{zweiter}" for v in ("separate", "disconnect") for a, b in (("", ""), ("the ", "the "))],
        "DazuIntent": ["add {ort}", "add the {ort}", "add the {ort} to the group", "also play in the {ort}"],
        "RausIntent": ["remove {ort}", "remove the {ort}", "remove the {ort} from the group", "disconnect the {ort}"],
        "UmzugIntent": [v + " from " + a + "{ort} to " + a + "{zweiter}" for v in ("move the music", "transfer the music", "move the {art}", "transfer the {art}") for a in ("", "the ")],
        "MitnehmenIntent": ["move the music", "transfer the music", "move the {art}", "transfer the {art}"] + [v + " the {art} to " + a + "{ort}" for v in ("move", "transfer") for a in ("", "the ")] + [v + " the music to " + a + "{ort}" for v in ("move", "transfer") for a in ("", "the ")],
        "UeberallIntent": ["play everywhere", "music everywhere", "play the music everywhere", "music in all rooms"],
        "AufloesenIntent": ["ungroup", "ungroup all speakers", "dissolve the group"],
        "VorIntent": ["next song in the {ort}", "next song on {ort}", "skip in the {ort}"],
        "ZurueckIntent": ["previous song in the {ort}", "previous song on {ort}"],
        "WeiterspielenIntent": ["resume the music in the {ort}", "resume the music on {ort}"],
        "OrtIntent": ["{ort}", "the {ort}", "in the {ort}", "on {ort}"],
        "FreiIntent": ["search {frei}", "search for {frei}", "find {frei}"],
    }


def model(locale, titles, persons, places, name=""):
    """Sprachmodell (JSON für den „JSON Editor“ in der Alexa-Konsole) mit den eigenen Titeln, Namen und Lautsprechern."""
    en = locale.startswith("en")
    slots = {"titel": "JUKEIT_TITEL", "art": "JUKEIT_ART", "person": "JUKEIT_PERSON", "ort": "JUKEIT_ORT", "zweiter": "JUKEIT_ORT", "frei": "AMAZON.SearchQuery"}
    more = {} if en else {"Next": ["lied vor", "ein lied vor", "nächstes lied", "nächster titel", "spiele nächstes lied", "spiele das nächste lied", "lied überspringen", "überspringe das lied"],
                          "Previous": ["lied zurück", "ein lied zurück", "vorheriges lied", "letztes lied", "spiele das vorherige lied"],
                          "Pause": ["musik pause", "pausiere die musik", "musik anhalten"], "Resume": ["musik weiter", "musik fortsetzen"]}
    intents = [{"name": "AMAZON." + n + "Intent", "samples": more.get(n, [])} for n in ("Cancel", "Help", "Stop", "Pause", "Resume", "Next", "Previous", "NavigateHome", "Fallback")]
    for intent, samples in (_samples_en() if en else _samples_de()).items():
        samples = list(dict.fromkeys(samples))
        used = [s for s in slots if any("{" + s + "}" in x for x in samples)]
        intents.append({"name": intent, "slots": [{"name": s, "type": slots[s]} for s in used], "samples": samples})
    kinds = [{"name": dict({"value": k}, **({"synonyms": v} if v else {}))} for k, v in (KINDS_EN if en else ARTEN).items()]
    ty = [{"name": "JUKEIT_TITEL", "values": values(list(titles) + (SEED_EN if en else SEED_DE), 900)}, {"name": "JUKEIT_ART", "values": kinds},
          {"name": "JUKEIT_PERSON", "values": values(list(persons) or ["Max", "Lena"], 60)},
          {"name": "JUKEIT_ORT", "values": values(list(places) or (["kitchen", "bathroom"] if en else ["Küche", "Bad"]), 100)}]
    first = next(i for i in intents if i["name"] == "SpieleIntent")      # Namen nachreichen (dynamic) erlaubt Amazon nur mit einem Dialog-Teil
    dialog = {"intents": [{"name": "SpieleIntent", "confirmationRequired": False, "prompts": {},
                           "slots": [dict(s, confirmationRequired=False, elicitationRequired=False, prompts={}) for s in first["slots"]]}],
              "delegationStrategy": "SKILL_RESPONSE"}
    return {"interactionModel": {"languageModel": {"invocationName": call_name(name, en), "intents": intents, "types": ty}, "dialog": dialog}}


def dynamic(titles, persons, places):
    """Namen für die laufende Unterhaltung nachreichen („Alexa, öffne Jukebox“) – höchstens 100 Einträge samt Synonymen."""
    types, left = [], 95
    for name, names, cap in (("JUKEIT_PERSON", persons, 10), ("JUKEIT_ORT", places, 20), ("JUKEIT_TITEL", titles, 60)):
        vals = []
        for v in values(names, cap):
            n = 1 + len(v["name"].get("synonyms") or [])
            if left - n < 0:
                break
            left -= n
            vals.append(v)
        if vals:
            types.append({"name": name, "values": vals})
    return [{"type": "Dialog.UpdateDynamicEntities", "updateBehavior": "REPLACE", "types": types}] if types else None
