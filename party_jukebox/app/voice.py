"""Sprachbefehle für JUKEIT: einen Satz verstehen und in Music Assistant das Richtige starten.

Lernkarte – wie ein Satz zerlegt wird
  „Spiele den Podcast Benjamin Blümchen für Lena in der Küche“
     Aktion    spiele                       → abspielen
     Art       Podcast                      → nur in Podcasts suchen
     Person    für Lena                  → Benutzer in Music Assistant (eigene Hörstelle!)
     Ort       in der Küche                 → Lautsprecher, dessen Beschreibung „Küche“ enthält
     Rest      Benjamin Blümchen            → danach wird gesucht
  Woher der Satz kommt (Textfeld, Assist, später Alexa), ist hier egal: Alle geben nur den Text ab.
  Steuer-Sätze („lauter“, „nächstes Lied“, „Küche dazu“) stehen in voice_ctl.py.
  Dieses Modul kennt Home Assistant nicht – es braucht nur eine Funktion, die Befehle an Music Assistant schickt.
"""
import asyncio
import re
import unicodedata
from difflib import SequenceMatcher

KINDS = {   # Wort im Satz → Medienart in Music Assistant
    "podcast": "podcast", "podcasts": "podcast", "hörbuch": "audiobook", "hoerbuch": "audiobook", "hörspiel": "", "hoerspiel": "",
    "audiobook": "audiobook", "playlist": "playlist", "wiedergabeliste": "playlist", "album": "album", "radio": "radio", "sender": "radio",
    "radiosender": "radio", "lied": "track", "song": "track", "titel": "track", "track": "track", "künstler": "artist", "band": "artist", "artist": "artist",
}
STORY = ("podcast", "audiobook")                                   # „nur Podcasts und Hörbücher“
ORDER = ("podcast", "audiobook", "playlist", "artist", "album", "track", "radio")   # bei Gleichstand gewinnt das Vordere
LISTS = {"podcast": "podcasts", "audiobook": "audiobooks", "playlist": "playlists", "artist": "artists", "album": "albums", "track": "tracks", "radio": "radio"}
START = r"(?:spiele?|starte?|höre?|mach(?:e)?|play|start|listen to)\b"
STOP = re.compile(r"^(?:bitte |please )?(?:stopp?e?|pause|pausiere?|halt an|anhalten|mach(?:e)? (?:die )?(?:musik )?aus|sei still)(?: (?:die |den |das |the )?(?:musik|podcast|wiedergabe|hörbuch|hörspiel|audiobook|playback|music))?$")
POLITE = re.compile(r"^(?:(?:kannst|könntest|würdest) du |ich (?:möchte|will|würde gerne?|mag) |(?:can|could) you |i (?:want|would like) to |bitte |please |jetzt |mal |mir |uns |gerne? )+")
FORT = r"(?:fort|weiter|fortsetzen|fortfahren|weiterhören|weiterspielen|weiterlaufen|weiter hören|weiter spielen|weiter laufen)"
VERB = r"(?:setz(?:t|te|en|e)?|führ(?:e|t)?|fahr(?:e|t)?|spiel(?:e|t|en)?|hör(?:e|t|en)?|mach(?:e|t|en)?|lass(?:e|t)?|geh(?:e|t)?)"
FILL = re.compile(r"^(?:(?:mit )?(?:der|die|das|dem|the) )?(?:wiedergabe|abspielen|playback)(?: (?:von|vom|of))? ")
GO = re.compile(r"^(?:(?:" + VERB + r" )?(?:(?:die |the )?(?:wiedergabe|musik|playback|music) )?" + FORT + r"|(?:resume|continue)(?: (?:the )?(?:playback|music))?)$")
PREP = r"(?:im|in der|in dem|in den|in|auf der|auf dem|auf|am|an der|bei|beim|on the|in the|on|at the)"


def norm(s):
    """Klein, ohne Satzzeichen, einfache Leerzeichen (Umlaute bleiben)."""
    s = str(s or "").replace("???", " fragezeichen ").replace("&", " und ")
    s = unicodedata.normalize("NFC", str(s or "")).lower()
    s = re.sub(r"\s+", " ", re.sub(r"[^\w\s&+'-]", " ", s)).strip()
    return re.sub(r"\b([a-zäöü]) (?=[a-zäöü]\b)", r"\1", s)     # einzeln gesprochene Buchstaben zusammenziehen: „t. s.“ → „ts“


def sound(s):
    """Wie klingt das? Lernkarte: Die Spracherkennung kennt deine Schreibweise nicht – sie schreibt „Stefan“ statt „Stephan“ oder
    „coper“ statt „Copa“. Verglichen wird darum eine vereinfachte Lautschrift, in der beides gleich aussieht."""
    out = []
    for w in norm(s).split():
        for a, b in (("sch", "§"), ("ch", "%"), ("ph", "f"), ("th", "t"), ("dt", "t"), ("ck", "k"), ("qu", "kw"), ("tz", "z"), ("ts", "z"), ("ß", "s"), ("x", "ks"), ("c", "k"),
                     ("v", "f"), ("w", "f"), ("y", "i"), ("ie", "i"), ("äu", "eu"), ("ai", "ei"), ("ä", "e")):
            w = w.replace(a, b)
        w = re.sub(r"(?<=[aeiouöü])h(?![aeiouöü])", "", w)     # stummes h: „Bahn“ = „Ban“
        w = re.sub(r"(.)\1+", r"\1", w)                        # Doppelbuchstaben
        w = re.sub(r"(?<=[^aeiouöü])er$", "a", w)               # „coper“ = „copa“
        out.append(w)
    return " ".join(out)


def respell(t, known):
    """Wörter im Satz, die wie ein bekannter Ort oder Name klingen, durch dessen Schreibweise ersetzen."""
    for k in sorted({x for x in known if x}, key=len, reverse=True):
        ks, n = sound(k).replace(" ", ""), len(k.split())
        ws = t.split()
        if " %s " % k in " %s " % t:                         # steht schon richtig da
            continue
        for size in (n, n + 1, n - 1):
            for i in range(len(ws) - size + 1) if size > 0 else ():
                part = " ".join(ws[i:i + size])
                ps = sound(part).replace(" ", "")
                if ps == ks or size == n and len(ks) >= 8 and SequenceMatcher(None, ps, ks).ratio() >= 0.9:
                    return respell(" ".join(ws[:i] + [k] + ws[i + size:]), [x for x in known if x != k])
    return t


def words(desc):
    """Beschreibung „Kinderzimmer, oben“ → Liste der Wörter/Wortgruppen, lange zuerst."""
    return sorted({w for w in (norm(x) for x in re.split(r"[,;/\n]", str(desc or ""))) if len(w) >= 2}, key=len, reverse=True)


ROOMY = re.compile(r"^(?:verbinde|gruppiere|trenne|nimm|nehme|übertrage?|hole?|bringe?|verschiebe?) ")
BARE = re.compile(r"^(?:bitte )?(?:(übertrage?|übergib|übergebe|verschiebe?|nimm|hole?|bringe?|move|transfer|bring) (?:den |die |das |the )?(musik|wiedergabe|warteschlange|playlist|podcast|hörbuch|folge|music|queue|audiobook)|(musik|warteschlange|podcast) übertragen)"
                  r"(?: hierher| her| zu mir| hier hin| mit| here)?$")

# „Verbinde die Musik“, „Musik auch hier“, „Trenne mich“: gemeint ist der Raum, in dem man spricht
_THIS = r"(?:(?:die )?(?:musik|wiedergabe|music)(?: (?:hier|hierher|mit hier|here))?|mich|dich|uns|me|us|hier|diesen raum|this room)"
HOOK = re.compile(r"^(?:bitte )?(?:(?:verbinde?|gruppiere|connect|join) " + _THIS + r"|(?:die )?(?:musik|music) (?:auch|also) (?:hier|hierher|here)|hier auch(?: (?:die )?musik)?|(?:musik|music) verbinden)$")
UNHOOK = re.compile(r"^(?:bitte )?(?:trenne?|disconnect) " + _THIS + r"$")


def mend(text, entries):
    """Raum falsch verstanden („Trenne Bart“ statt „Bad“)? Nur in Sätzen, die einen Raum brauchen, und nur bei großer Ähnlichkeit im Klang."""
    def soft(w):                                             # am Wortende klingen d/t, g/k und b/p gleich
        return re.sub(r"[dgb]$", lambda m: {"d": "t", "g": "k", "b": "p"}[m.group()], sound(w))
    t = norm(text)
    if not ROOMY.match(t):
        return text
    names, ws = {w for e in entries for w in called(e) if len(w) >= 3 and " " not in w}, t.split()
    small = {"die", "der", "das", "den", "dem", "vom", "von", "mit", "und", "ins", "in", "auf", "aus", "raus", "dazu", "heraus", "weg", "musik", "podcast", "warteschlange", "gruppe", "alle", "lautsprecher"}
    for i, w in enumerate(ws):
        if i == 0 or w in small or w in names or len(w) < 3:
            continue
        best = sorted(((SequenceMatcher(None, soft(w), soft(n)).ratio(), n) for n in names), reverse=True)[:2]
        if best and best[0][0] >= 0.8 and (len(best) < 2 or best[0][0] > best[1][0]):
            ws[i] = best[0][1]
    return " ".join(ws)


def called(e):
    """Alle Wörter, mit denen man einen Lautsprecher ansprechen kann: Beschreibung, Name und Gerätetyp („Move“)."""
    return [w for w in dict.fromkeys(words(e.get("desc")) + [norm(e.get("name"))] + [norm(x) for x in e.get("also") or []]) if w]


def _cut(text, m):
    return re.sub(r"\s+", " ", (text[:m.start()] + " " + text[m.end():])).strip()


def understand(text, entries, users, source="", who=None, strict=False):
    """Satz zerlegen.
    entries: [{player, name, desc, user, story, vol}] · users: [{id, names:[…]}] · source: Gerät oder Raum, in das gesprochen wurde.
    Rückgabe: {action, query, kind, user, entry, latest, begin}"""
    t = respell(norm(text), [w for e in entries if not e.get("auto") for w in called(e)] + [norm(n) for u in users for n in u["names"] if len(norm(n)) >= 2])
    out = {"action": "play", "query": "", "kind": None, "user": None, "entry": None, "latest": False, "begin": False, "first": False, "cont": False, "soft": ""}
    # 1. Ort: Beschreibung mit „in/im/auf …“ davor, sonst nur ganz am Ende des Satzes (sonst würde „Küchenlied“ stören)
    best = None
    extra = {id(e): {norm(x) for x in e.get("also") or []} for e in entries}
    for e in entries:                                        # auto = nicht eingetragen: nur mit „in/auf …“ davor
        for w in called(e):
            loose = e.get("auto") or w in extra[id(e)] and w not in words(e.get("desc"))
            m = re.search(r"\b" + PREP + r" (?:der |dem |den |the )?" + re.escape(w) + r"\b", t) or (None if loose else re.search(r"(?<=\s)" + re.escape(w) + r"$", t))
            if m and loose and not re.sub(r"^" + START, "", _cut(t, m)).strip():
                continue                                     # „Spiele On the Move“ ist ein Titel, kein Ort
            if m and (best is None or len(w) > best[0]):
                best = (len(w), m, e)
    if best:
        out["entry"] = best[2]
        t = _cut(t, best[1])
    spare, entries = [e for e in entries if e.get("auto")], [e for e in entries if not e.get("auto")]
    # 2. Person: „für Lena“ oder der Name am Ende
    best = None
    for u in users:
        for n in (norm(x) for x in u["names"]):
            if len(n) < 2:
                continue
            m = re.search(r"\b(?:für|fuer|for)\s+" + re.escape(n) + r"\b", t) or re.search(r"(?<=\s)" + re.escape(n) + r"$", t)
            if m and (best is None or len(n) > best[0]):
                best = (len(n), m, u)
    if best:
        out["user"] = best[2]["id"]
        t = _cut(t, best[1])
    # 3. Nichts zum Ort gesagt: Gerät, in das gesprochen wurde → Lautsprecher der Person → erster Eintrag ohne Person
    if not out["entry"] and source:                          # fest zugeordnetes Mikrofon („Wird bedient über“) gilt vor allem anderen
        srcs = {norm(x) for x in ([source] if isinstance(source, str) else source)} - {""}
        out["entry"] = next((e for e in entries if srcs & {norm(m) for m in e.get("mics") or []}), None)
    if not out["entry"] and source:
        for s in filter(None, (norm(x) for x in ([source] if isinstance(source, str) else source))):     # erst der Raum, dann das Gerät
            out["entry"] = (next((e for e in entries if s in words(e.get("desc")) + [norm(e.get("name"))]), None)
                            or next((e for e in entries if any(re.search(r"\b" + re.escape(w) + r"\b", s) for w in words(e.get("desc")))), None))
            if out["entry"]:
                break
    if not out["entry"] and source and not strict:           # Raum ohne Eintrag, aber mit einem Lautsprecher gleichen Namens
        srcs = {norm(x) for x in ([source] if isinstance(source, str) else source)} - {""}
        out["entry"] = next((e for e in spare if srcs & set(called(e))), None)
    if not out["user"] and who:                              # an der Stimme erkannt (Alexa-Stimmprofil)
        out["user"] = who
    if not out["entry"] and out["user"]:
        out["entry"] = next((e for e in entries if e.get("user") == out["user"]), None)
    if not out["entry"] and strict:                          # unbekannter Echo: nicht irgendwo loslegen
        return out
    if not out["entry"]:
        out["entry"] = next((e for e in entries if not e.get("user")), None) or (entries[0] if entries else None)
    if not out["user"] and out["entry"]:
        out["user"] = out["entry"].get("user") or None
    # 4. Aktion
    t = re.sub(r" (?:bitte|please)$", "", POLITE.sub("", t))
    if STOP.match(t):
        out["action"] = "stop"
        return out
    if GO.match(t):
        out["action"] = "resume"
        return out
    # „Setze X fort“, „Spiele X weiter“, „Weiter mit X“: X ist etwas Angefangenes, also Podcast oder Hörbuch
    m = (re.match(r"^(?:" + VERB + r" )?weiter mit (.+)$", t) or re.match(r"^(?:" + VERB + r" )?(.+) " + FORT + "$", t)
         or re.match(r"^(?:continue|resume|keep playing) (.+)$", t))
    if m:
        whole = re.sub(r"^" + START + r"\s*", "", t)          # für Lieder wie „Immer weiter“
        out["cont"], t = True, FILL.sub("", re.sub(r"^(?:(?:bitte|mal|bei|mit|with|please) )+", "", m.group(1)))
        out["soft"] = whole if re.search(r" weiter$", whole) else t
    else:
        t = re.sub(r"^" + START + r"\s*", "", t)
        t = FILL.sub("", t)
        t = re.sub(r"^(?:mir|uns|me) (?:(?:bitte|mal|please) )*", "", t)
        if t.startswith("bitte "):                           # „Spiele bitte X“ – oder ein Lied, das mit „Bitte“ anfängt
            out["soft"], t = t, t[6:]
    t = re.sub(r"\s+(?:ab|an|vor|bitte|please|abspielen|spielen|hören)$", "", t)
    if re.fullmatch(r"(?:mein|meinen|meine|meinem|meiner|den|das|die|my|the)? ?(?:" + "|".join(KINDS) + r") (?:weiter|fort)", t):
        t = t.rsplit(" ", 1)[0]
    # 5. Zusätze
    m = re.search(r"\b(?:die |the )?(?:neueste|neuste|aktuelle|letzte|latest|newest)n? (?:folge|episode)(?: (?:von|vom|of))?\b", t)
    if m:
        out["latest"], out["kind"] = True, "podcast"
        t = _cut(t, m)
    m = re.search(r"\b(?:die |the )?(?:erste|first)n? (?:folge|episode)(?: (?:von|vom|of))?\b", t)
    if m:
        out["first"], out["kind"] = True, "podcast"
        t = _cut(t, m)
    m = re.search(r"\b(?:von vorne?|von anfang an|from the (?:start|beginning))\b", t)
    if m:
        out["begin"] = True
        t = _cut(t, m)
    # 6. Medienart: nur am Anfang („den Podcast …“) oder ganz am Ende („… Podcast“)
    m = re.match(r"^(?:den|die|das|der|ein|eine|einen|mein|meine|meinen|the|my)?\s*(" + "|".join(sorted(KINDS, key=len, reverse=True)) + r")\b\s*", t)
    if m and t[m.end():]:
        if t.startswith(m.group(1)):                         # ohne „den/das …“ davor: vielleicht Teil des Titels
            out["soft"] = t
        out["kind"] = KINDS[m.group(1)] or out["kind"]
        t = t[m.end():]
    t = re.sub(r"^(?:mit dem namen|namens|von|vom|called)\s+", "", t)
    t = re.sub(r"^(?:etwas |was |musik |ein paar lieder |some |music )+(?:von |vom |by |from )", "", t) if re.match(r"^(?:etwas|was|musik|ein paar lieder|some|music)\b", t) else t
    m = re.fullmatch(r"(?:(?:mein|meinen|meine|meinem|meiner|den|das|die|my|the) )?(" + "|".join(sorted(KINDS, key=len, reverse=True)) + ")", t)
    if m:                                                    # nur „(meinen) Podcast“: Angefangenes dieser Person fortsetzen
        out["kind"], out["soft"], t = KINDS[m.group(1)] or out["kind"], "", ""
        if out["kind"] in STORY or not out["kind"]:
            out["action"] = "continue"
    out["query"] = t.strip()
    return out


def _sim(a, b):
    """Ähnlichkeit 0…1, nach Schreibweise oder (etwas schwächer) nach Klang."""
    return max(_alike(norm(a), norm(b)), _alike(sound(a), sound(b)) * 0.96)


def _alike(a, b):
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    r = SequenceMatcher(None, a, b).ratio()
    if re.search(r"\b" + re.escape(a) + r"\b", b):          # Gesagtes steckt ganz im Namen („Benjamin Blümchen“ in „Benjamin Blümchen – der Podcast“)
        r = max(r, 0.9 - min(0.15, (len(b) - len(a)) / 200))
    return r


def _both(title, name, who, art):
    """Titel und Interpret getrennt gesagt: Beide müssen passen, sonst liefe irgendein anderes Lied desselben Interpreten."""
    a, b = _sim(title, name), _sim(who, art)
    return (a + b) / 2 if min(a, b) >= 0.6 else 0.0


def pick(found, query, kinds, heard=()):
    """Besten Treffer der Music-Assistant-Suche wählen → (Eintrag, Güte 0…1) oder (None, 0)."""
    m = re.match(r"^(.+?) (?:von|vom|by) (.+)$", query)
    w = re.match(r"^(.+?) (?:mit|with) (.+)$", query)
    best, best_s = None, 0.0
    for rank, kind in enumerate(ORDER):
        if kind not in kinds:
            continue
        for pos, it in enumerate((found or {}).get(LISTS[kind]) or []):
            name = it.get("name") or ""
            s = _sim(query, name)
            each = [str(a.get("name") or "") for a in it.get("artists") or []]
            for art in {*each, " ".join(each)} - {""}:       # jeder Interpret einzeln und alle zusammen
                if m:                                        # „Titel von Interpret“
                    s = max(s, _both(m.group(1), name, m.group(2), art))
                if w:                                        # „Interpret mit Titel“
                    s = max(s, _both(w.group(2), name, w.group(1), art))
                s = max(s, _sim(query, art + " " + name) - 0.03, _sim(query, name + " " + art) - 0.03)  # ohne Bindewort: „Interpret Titel“
            s -= rank * 0.004 + pos * 0.002                  # Gleichstand: Reihenfolge der Arten, dann der Suche
            if it.get("provider") == "library":
                s += 0.02                                    # Eigenes aus der Mediathek zuerst
            if (kind, norm(name)) in heard:
                s += 0.05                                    # schon einmal gehört: das ist wahrscheinlich gemeint
            if s > best_s:
                best, best_s = it, s
    return (best, round(best_s, 3)) if best_s >= 0.65 else (None, 0)


BARELY = 120_000                                             # ms: Kürzer angespielt zählt nicht als „gehört“ (Fehlstart, falsche Folge)


def _done(e):
    """Folge zu Ende gehört? Music Assistant meldet das nicht immer, dann zählt die Stelle kurz vor Schluss."""
    return bool(e.get("fully_played")) or (e.get("duration") or 0) > 0 and (e.get("resume_position_ms") or 0) >= e["duration"] * 970


def episode_for(eps, recent):
    """Welche Folge ist dran? eps: alle Folgen mit dem Stand dieser Person, recent: Kennungen der zuletzt gehörten Folgen, neueste zuerst.
    Lernkarte: Music Assistant nimmt von sich aus die ÄLTESTE offene Folge. Wer mitten in Folge 157 steckt, landet so bei Folge 1."""
    eps = sorted(eps, key=lambda e: e.get("position") or 0)
    if not eps:
        return None
    nr = {e.get("item_id"): i for i, e in enumerate(eps)}
    heard = [nr[r] for r in recent if r in nr]
    real = [i for i in heard if _done(eps[i]) or (eps[i].get("resume_position_ms") or 0) >= BARELY]
    if real or heard:
        i = (real or heard)[0]
        nxt = next((e for e in eps[i:] if not _done(e)), None)   # angefangene Folge weiter, sonst die nächste danach
        if nxt:
            return nxt
    return next((e for e in reversed(eps) if not _done(e)), eps[-1])  # noch nichts gehört oder nichts Neueres: neueste offene


def kinds_for(u):
    """Welche Medienarten dürfen es sein? Leer = nicht erlaubt."""
    e = u["entry"] or {}
    if u["kind"]:
        return (u["kind"],) if not e.get("story") or u["kind"] in STORY else ()
    return STORY if e.get("story") else ORDER


def others(entries, players):
    """Lautsprecher, die nicht eingetragen sind, trotzdem unter ihrem Namen ansprechbar machen. Eingetragene bekommen den Gerätetyp als weiteren Namen."""
    have, models = {e["player"]: e for e in entries}, {}
    for p in players or []:
        m = norm((p.get("device_info") or {}).get("model"))
        if len(m) >= 4:
            models.setdefault(m, []).append(str(p.get("player_id")))
    out = []
    for p in players or []:
        pid, m = str(p.get("player_id")), norm((p.get("device_info") or {}).get("model"))
        also = [m] if len(models.get(m) or []) == 1 else []  # nur, wenn es diesen Typ genau einmal gibt
        if pid in have:
            have[pid]["also"] = also
        elif p.get("available", True) and p.get("enabled", True) and p.get("type") != "visualizer" and not pid.startswith("pj-") and len(norm(p.get("name"))) >= 3:
            out.append({"player": pid, "name": str(p.get("name")), "desc": "", "user": "", "story": False, "vol": 0, "mics": [], "also": also, "auto": True})
    return out


def roam(entries, players, mic, at="", here="", text=""):
    """Ein Handy steht in keinem Raum: Es bedient den Lautsprecher, auf dem gerade Musik läuft (sonst den, der pausiert ist).
    Lautsprecher „nur Podcasts und Hörbücher“ (Kinder) bleiben außen vor. Nennt der Satz einen Raum, gilt immer der.
    Läuft irgendwo Musik, zählen laufende Podcasts und Hörbücher nicht mit: „Lied vor“ soll keinem Kind die Geschichte wegdrücken.
    Läuft in mehreren Räumen verschiedene Musik, kommen deren Namen zurück – dann fragt Alexa nach. at = der Raum aus der Antwort.
    here = Lautsprecher in dem Raum, in dem die Person gerade ist (where.py): Läuft dort etwas, ist der gemeint."""
    import voice_ctl as ctl
    house = ctl.House(players)
    if any(mic in (e.get("mics") or []) for e in entries):    # von Hand fest zugeordnet
        return []
    kids = {house.lead(e["player"]) for e in entries if e.get("story")}
    pool = [e for e in entries if not e.get("story") and not e.get("missing")] + others(entries, players)
    paused = lambda p: (house.p.get(house.lead(p)) or {}).get("playback_state") == "paused" and not house.tv(p)
    if at:
        t = respell(norm(at), [w for e in pool for w in called(e)])
        hit = [e for e in pool if t in called(e)]
    else:
        hit = []
        near = next((e for e in pool if e["player"] == here and house.lead(here) not in kids), None) if here else None
        if near:
            do = (ctl.parse(text, entries + others(entries, players)) or {}).get("do")
            if house.music(here) or do == "resume" and paused(here) or do in ("up", "down", "set") and house.tv(here):
                hit = [next((x for x in pool if x["player"] == house.lead(here)), near)]
    if not at and not hit:
        for ok in (lambda p: house.music(p) and not house.story(p), house.music, paused):
            found = {}
            for e in pool:                                   # je Gruppe ein Eintrag; am liebsten der Anführer, nur er hat eine Warteschlange
                top = house.lead(e["player"])
                if top not in kids and ok(e["player"]) and (top not in found or e["player"] == top):
                    found[top] = e
            if len(found) > 1:
                return [house.name(k) for k in found]
            if found:
                hit = list(found.values())
                break
    if hit:
        e = hit[0]
        if e.pop("auto", None):
            entries.append(dict(e, missing=False))
            e = entries[-1]
        e["mics"] = list(e.get("mics") or []) + [mic]
    return []


async def run(text, entries, users, cmd, source="", dry=False, who=None, strict=False, players=None, rooms=(), only=False, free=False, here=""):
    """Satz ausführen. cmd(befehl, argumente) spricht mit Music Assistant. dry=True: nur zeigen, was passieren würde.
    free: Es steht nicht fest, welcher Raum gemeint ist (Handy) – ohne genannten Raum lieber nachfragen (Antwort „no_mic“).
    here: Lautsprecher in dem Raum, in dem die Person gerade ist – dort starten Wünsche ohne genannten Raum.
    players: alle Lautsprecher mit Zustand – damit gehen auch nicht eingetragene Räume und die Steuer-Sätze (voice_ctl.py)."""
    import voice_ctl as ctl
    house, enq = ctl.House(players), None
    entries = entries + others(entries, players)
    bare, hook, unhook = BARE.match(norm(text)), HOOK.match(norm(text)), UNHOOK.match(norm(text))
    if bare or hook or unhook:                               # ohne genannten Raum: der Raum, in dem die Person ist – vom Handy gemeldet oder über das Mikrofon bekannt
        none = {"ok": False, "action": "", "query": "", "player": "", "user": ""}
        goal = next((e for e in entries if here and e["player"] == here), None)
        if not goal and source and not free:
            goal = understand("stopp", entries, users, source, None, True)["entry"]
        if not goal or not unhook and house.music(goal["player"]):
            return {**none, "code": "goal" if bare else "busy" if goal else "goal_join"}
        # Läuft in mehreren Räumen verschiedene Musik, wäre jede Wahl geraten. Kinder-Lautsprecher und Geschichten zählen nicht.
        kids = {house.lead(e["player"]) for e in entries if e.get("story")}
        run_ = {house.lead(e["player"]) for e in entries if house.music(e["player"]) and not house.story(e["player"])} - kids
        if not unhook and len(run_) > 1 and (bare.group(2) or bare.group(3) if bare else "") not in ("podcast", "hörbuch", "folge", "audiobook"):
            return {**none, "code": "from", "choice": [house.name(p) for p in run_], "to": goal.get("name") or "", "join": bool(hook)}
    if hook or unhook:
        c = {"do": "join" if hook else "leave", "entry": goal, "named": True, "n": None, "tale": False}
        return await ctl.run(c, entries, house, cmd, goal, {"ok": False, "latest": False, "begin": False}, dry, strict, rooms, free)
    if bare:
        what = bare.group(2) or bare.group(3)
        text = "übertrage %s %s auf %s" % ({"podcast": "den", "hörbuch": "das"}.get(what, "die"), what, called(goal)[0])
    c = ctl.parse(text, entries)
    if not c:
        fixed = mend(text, entries)
        c = ctl.parse(fixed, entries) if fixed != text else None
        c = c if c and c["do"] in ("join", "leave", "pair", "split", "transfer") else None
        text = fixed if c else text
    if c:
        c["mic"] = bool(source) and any(filter(None, [source] if isinstance(source, str) else source))
        base = understand("stopp", entries, users, source, who, strict)["entry"] if not free else None
        if c["do"] != "enqueue":
            return await ctl.run(c, entries, house, cmd, base, {"ok": False, "latest": False, "begin": False}, dry, strict, rooms, free)
        enq, text = c["how"], c["text"]
    elif only or re.match(r"(?:verbinde|gruppiere|trenne|disconnect) ", norm(text)):                                               # Assist meint einen Steuer-Satz, der Raum ist aber unbekannt: auf keinen Fall etwas suchen und starten
        return {"ok": False, "action": "", "query": "", "player": "", "user": "", "code": "no_room"}
    u = understand(text, entries, users, source, who, strict)
    if here and not enq:
        v = understand(text, entries, users, "", None, True)      # ohne Mikrofon ausgewertet: Steht ein Raum oder eine Person im Satz?
        spot = next((x for p in (house.lead(here), here) for x in entries if x["player"] == p and not x.get("story")), None)   # Gruppe: beim Anführer starten
        if not v["entry"] and spot:
            u["entry"], u["user"] = spot, v["user"] or who or spot.get("user") or None
    e = u["entry"]
    if enq and u["entry"]:                                   # in die laufende Warteschlange
        e = u["entry"] = ctl.target({**c, "entry": e}, entries, house, base, strict) or e
    who = next((x["names"][0] for x in users if x["id"] == u["user"]), "")
    out = {"ok": False, "action": u["action"], "query": u["query"], "kind": u["kind"] or "", "player": (e or {}).get("name") or "", "user": who,
           "latest": u["latest"], "begin": u["begin"]}
    if not e:
        return {**out, "code": "no_mic" if strict and entries else "no_player"}
    q = house.lead(e["player"]) if enq else e["player"]
    if enq == "next" and players and not house.music(q):
        enq = "play"                                         # es läuft nichts: gleich anfangen
    out.update({"enqueue": enq} if enq else {})
    if not u["query"] and u["action"] != "continue":
        return {**out, "code": "no_query"}
    kinds = kinds_for(u)
    if not kinds:
        return {**out, "code": "not_allowed"}
    me = {"user": u["user"]} if u["user"] else {}            # im Namen dieses Benutzers: seine Quellen, seine Hörstelle
    if u["cont"] and not u["kind"]:
        kinds = STORY
    if u["action"] == "continue":
        want = ["audiobook"] if u["kind"] == "audiobook" else ["podcast_episode"] if u["kind"] == "podcast" else ["podcast_episode", "audiobook"]
        args = {"limit": 1, "media_types": want, **({"userid": u["user"]} if u["user"] else {})}
        last = await cmd("music/recently_played_items", {**args, "fully_played_only": False})
        it, score = (last or [None])[0], 1.0
        if not it:
            return {**out, "code": "nothing_started"}
        if it.get("media_type") == "podcast_episode":        # über den Podcast gehen: Er weiß, welche Folge wirklich dran ist
            full = await cmd("music/item_by_uri", {"uri": it["uri"], **me})
            it = (full or {}).get("podcast") or it
    else:
        async def known():
            """Was diese Person zuletzt gehört hat – entscheidet, wenn Podcast, Playlist und Album gleich heißen."""
            types = [k for k in kinds if k not in ("track", "radio")]
            try:
                rec = await cmd("music/recently_played_items", {"limit": 200, "media_types": types, "fully_played_only": False,
                                                                **({"userid": u["user"]} if u["user"] else {})}) if types else []
            except Exception:
                rec = []
            return {(r.get("media_type"), norm(r.get("name"))) for r in rec or []}
        found, heard = await asyncio.gather(cmd("music/search", {"search_query": u["query"], "media_types": list(kinds), "limit": 8, **me}), known())
        it, score = pick(found, u["query"], kinds, heard)
        if score < 0.8 and set(kinds) & set(STORY):          # Falsch geschriebenes findet die Suche oft nicht: mit den eigenen Podcasts und Hörbüchern vergleichen
            own = {}
            for k in STORY:
                if k in kinds:
                    try:
                        own[LISTS[k]] = await cmd("music/%s/library_items" % LISTS[k], {"limit": 500, **me})
                    except Exception:
                        pass
            it2, s2 = pick(own, u["query"], STORY)
            if s2 > score:
                it, score = it2, s2
        if u["soft"] and score < 0.8:                        # „Radio Gaga“: Das Artwort kann auch zum Titel gehören
            wide = kinds_for({**u, "kind": None})
            it2, s2 = pick(await cmd("music/search", {"search_query": u["soft"], "media_types": list(wide), "limit": 8, **me}), u["soft"], wide)
            if s2 > score:
                it, score, out["query"], out["kind"] = it2, s2, u["soft"], ""
        if not it:
            return {**out, "code": "not_found"}
    out.update(found=it.get("name") or "", found_kind=it.get("media_type") or "", score=score, provider=str(it.get("provider") or "").split("--")[0],
               providers=sorted({str(p.get("provider_domain") or "") for p in it.get("provider_mappings") or []} - {""}))
    ep = None
    if out["found_kind"] == "podcast" and not u["latest"]:
        try:
            eps = await cmd("music/podcasts/podcast_episodes", {"item_id": it["item_id"], "provider_instance_id_or_domain": it["provider"], "limit": 0, **me}) or []
            if u["first"]:
                ep = min(eps, key=lambda e: e.get("position") or 0, default=None)
            else:
                rec = await cmd("music/recently_played_items", {"limit": 200, "media_types": ["podcast_episode"], "fully_played_only": False,
                                                                **({"userid": u["user"]} if u["user"] else {})})
                ep = episode_for(eps, [r.get("item_id") for r in rec or []])
        except Exception:                                    # dann entscheidet Music Assistant selbst
            ep = None
        if ep:
            out["episode"], out["at"] = ep.get("name") or "", 0 if u["begin"] or _done(ep) else int((ep.get("resume_position_ms") or 0) / 1000)
    if dry:
        return {**out, "ok": True}
    if not enq and house.lead(q) != q:                       # spielt gerade in einer Gruppe mit: herauslösen, sonst wechselt die Musik auch woanders
        await cmd("players/cmd/ungroup", {"player_id": q})
    top = int(e.get("vol") or 0)
    if top and not enq:                                                  # Lautstärke beim Start höchstens …
        p = await cmd("players/get", {"player_id": q})
        now = (p or {}).get("volume_level")
        if now is None or now > top:
            await cmd("players/cmd/volume_set", {"player_id": q, "volume_level": top})
    args = {"queue_id": q, "media": it["uri"], "option": enq or "replace", **me}
    if out["found_kind"] == "podcast" and u["latest"]:
        args["start_item"] = "latest"
    elif ep:
        args["start_item"] = ep["item_id"]                   # die Folgen danach reiht Music Assistant selbst ein
    if u["begin"] and out["found_kind"] in STORY:
        args["start_position"] = 0
    await cmd("player_queues/play_media", args)
    return {**out, "ok": True}


def speech(res, en=False):
    """Antwort zum Vorlesen (Assist, später Alexa)."""
    code = res.get("code")
    if code == "which":
        rs = res["choice"]
        if res.get("assist"):
            return ("Music is playing in several rooms. Add the room, for example: in the %s." if en else "Es läuft in mehreren Räumen Musik. Sag den Raum dazu, zum Beispiel: %s.") % rs[0]
        names = ", ".join(rs[:-1]) + (" or " if en else " oder ") + rs[-1]
        if res.get("tale"):
            return ("Several podcasts are playing. Which room: %s?" if en else "Es laufen mehrere Podcasts. Welcher Raum: %s?") % names
        return ("Music is playing in several rooms. Which one: %s?" if en else "Es läuft in mehreren Räumen Musik. Welcher: %s?") % names
    if code == "from":
        a, b = res["choice"][0], res["to"]
        if en:
            return "Different music is playing in several rooms. Say which one, for example: " + ("connect %s with %s." % (b, a) if res["join"] else "move the music from %s to %s." % (a, b))
        return "In mehreren Räumen läuft verschiedene Musik. Sag dazu, welche, zum Beispiel: " + ("Verbinde %s mit %s." % (b, a) if res["join"] else "Übertrage die Musik von %s auf %s." % (a, b))
    if code:
        de, eng = {"no_player": ("In JUKEIT ist noch kein Lautsprecher eingetragen.", "No speaker has been entered in JUKEIT yet."),
                   "no_mic": ("Diesen Echo kenne ich noch nicht. Ordne ihn in JUKEIT unter Sprachbefehle einem Lautsprecher zu.",
                              "I don't know this Echo yet. Assign it to a speaker in JUKEIT under voice commands."),
                   "goal": ("Wohin? Sag den Raum dazu, zum Beispiel: Übertrage die Musik ins Bad.", "Where to? Add the room, for example: move the music to the bathroom."),
                   "goal_join": ("Womit? Sag den Raum dazu, zum Beispiel: Verbinde Küche mit Wohnzimmer.", "Which room? For example: connect kitchen with living room."),
                   "busy": ("Hier läuft schon Musik. Sag, mit welchem Raum, zum Beispiel: Verbinde Küche mit Wohnzimmer.", "Music is already playing here. Say which room to connect with."),
                   "where": ("Gerade läuft nirgendwo Musik. Sag den Raum dazu, zum Beispiel: in der Küche.", "No music is playing right now. Add the room, for example: in the kitchen."),
                   "no_query": ("Ich habe nicht verstanden, was laufen soll.", "I did not understand what to play."),
                   "not_allowed": ("Dieser Lautsprecher spielt nur Podcasts und Hörbücher.", "This speaker only plays podcasts and audiobooks."),
                   "not_found": ("Dazu habe ich nichts Passendes gefunden.", "I found nothing that matches."),
                   "nothing_started": ("Hier ist noch nichts angefangen. Sag beim ersten Mal den Namen dazu.", "Nothing has been started yet. Say the name the first time."),
                   "no_room": ("Diesen Raum kenne ich nicht.", "I don't know this room."),
                   "nothing_playing": ("Gerade läuft nirgendwo Musik.", "No music is playing anywhere right now."),
                   "no_story": ("Gerade läuft nirgendwo ein Podcast oder Hörbuch.", "No podcast or audiobook is playing right now."),
                   "nothing_there": ("Dort läuft gerade keine Musik.", "No music is playing there right now."),
                   "not_grouped": ("Dieser Lautsprecher spielt nirgendwo mit.", "This speaker is not in a group."),
                   "no_group": ("Diese Lautsprecher lassen sich nicht verbinden.", "These speakers cannot be grouped."),
                   "no_tv": ("Dieser Lautsprecher hat keinen Fernseh-Eingang.", "This speaker has no TV input."),
                   "no_volume": ("Die Lautstärke lässt sich hier nicht ändern.", "The volume cannot be changed here."),
                   "player_off": ("Der Lautsprecher ist gerade nicht erreichbar.", "The speaker cannot be reached right now.")
                   }.get(code, ("Das hat nicht geklappt.", "That did not work."))
        return eng if en else de
    if res.get("label"):
        import voice_ctl
        return voice_ctl.speech(res, en)
    name, who, on = res.get("found") or "", res.get("user") or "", res.get("player") or ""
    art = {"playlist": ("Die Playlist ", "the playlist "), "album": ("Das Album ", "the album "), "radio": ("Der Sender ", "the station ")}.get(res.get("found_kind"), ("", ""))
    name = (art[1] if en else art[0]) + name                 # sagen, was es ist – sonst merkt man eine Verwechslung erst beim Hören
    if res.get("enqueue") in ("add", "next"):
        return ((name + " is in the queue." if en else name + " steht in der Warteschlange.") if res["enqueue"] == "add" else (name + " plays next." if en else name + " kommt als Nächstes."))
    if en:
        return ("%s continues" if res.get("at") else "Playing %s") % name + (" for " + who if who else "") + (". Speaker: %s." % on if on else ".")
    return name + (" geht" if res.get("at") else " läuft") + (" für " + who if who else "") + (" weiter" if res.get("at") else "") + (". Lautsprecher: %s." % on if on else ".")
