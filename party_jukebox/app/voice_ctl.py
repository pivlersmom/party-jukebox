"""Steuer-Sätze für JUKEIT: lauter, nächstes Lied, „Was läuft?“, Gruppen, Musik übertragen, Fernsehton.

Lernkarte – welcher Lautsprecher ist gemeint, wenn keiner genannt wird?
  1. der Lautsprecher zum Mikrofon („Wird bedient über“ oder der Raum), falls dort gerade Musik läuft
  2. sonst der, auf dem gerade Musik läuft – aber nie von einem Echo oder einem Kinder-Lautsprecher aus (nur Podcasts und Hörbücher)
  3. sonst wieder der zum Mikrofon
Gehört ein Lautsprecher zu einer Gruppe, gehen Lied vor/zurück und Pause an den Anführer der Gruppe: Nur er hat eine Warteschlange.
"""
import re

import voice

NUM = {"null": 0, "ein": 1, "eins": 1, "one": 1, "zwei": 2, "two": 2, "drei": 3, "vier": 4, "fünf": 5, "five": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10, "ten": 10,
       "elf": 11, "zwölf": 12, "dreizehn": 13, "vierzehn": 14, "fünfzehn": 15, "sechzehn": 16, "siebzehn": 17, "achtzehn": 18, "neunzehn": 19, "hundert": 100, "einhundert": 100, "hundred": 100,
       "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
for _n, _w in enumerate(("zwanzig", "dreißig", "vierzig", "fünfzig", "sechzig", "siebzig", "achtzig", "neunzig"), 2):
    NUM[_w] = _n * 10
    for _k, _e in enumerate(("ein", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun"), 1):
        NUM[_e + "und" + _w] = _n * 10 + _k
N = r"(\d{1,3}|" + "|".join(sorted(NUM, key=len, reverse=True)) + r")"
ART = r"(?:der |die |das |den |dem |the )?"
TUNE = r"(?:musik|wiedergabe|lautstärke|musiklautstärke|ton|podcast|hörbuch|music|volume|sound)"
MAKE = r"(?:(?:mach|stell|dreh|setz|turn|set)e? )?(?:bitte )?(?:es |it )?(?:" + ART + TUNE + r" ?)?"
SONG = r"(?:lied|song|titel|track|stück|folge|episode|kapitel|chapter)"
TO = r"(?:in die|ins|in das|in den|in der|im|in|nach|zur|zum|zu|auf die|auf den|auf das|auf der|auf|an die|an das|an den|an|to the|to|on the|on)"
LIST = ART + r"(?:musik|wiedergabe|warteschlange|wiedergabeliste|playlist|music|queue|playback|podcast|hörbuch|hörspiel|folge|geschichte|episode|audiobook)"
TALE = re.compile(r"\b(?:podcast|hörbuch|hörspiel|folge|geschichte|episode|audiobook)\b")
SIMPLE = [   # (Aktion, Muster) – der Ort ist hier schon herausgenommen
    ("up", re.compile(r"^" + MAKE + r"(?:um )?(?:" + N + r" (?:prozent |percent )?)?(?:etwas |ein bisschen |ein wenig |viel |noch |a bit )?(?:lauter|louder|up)(?: machen| stellen| drehen)?$")),
    ("down", re.compile(r"^" + MAKE + r"(?:um )?(?:" + N + r" (?:prozent |percent )?)?(?:etwas |ein bisschen |ein wenig |viel |noch |a bit )?(?:leiser|quieter|softer|down)(?: machen| stellen| drehen)?$")),
    ("set", re.compile(r"^(?:(?:mach|stell|dreh|setz|turn|set)e? )?" + ART + TUNE + r" (?:auf |to )?" + N + r"(?: prozent| percent)?(?: stellen| setzen)?$")),
    ("next", re.compile(r"^(?:(?:spiele?|geh(?:e)? zum|mach|play|skip to) )?(?:" + ART + r"(?:nächste[nrs]?|next) " + SONG + r"|(?:ein(?:en|e)? |das )?" + SONG + r" (?:überspringen|weiter|vor)|überspring(?:e|en)?(?: " + ART + SONG + r")?|skip(?: (?:this|the) (?:song|track))?|next)$")),
    ("prev", re.compile(r"^(?:(?:spiele?|geh(?:e)? zum|play|go back to) )?(?:" + ART + r"(?:vorherige[nrs]?|vorige[nrs]?|letzte[nrs]?|previous|last) " + SONG + r"|(?:ein(?:en|e)? )?" + SONG + r" zurück)$")),
    ("what", re.compile(r"^(?:was (?:läuft|spielt|höre ich)(?: da| hier)?(?: gerade| grade)?(?: für (?:musik|ein " + SONG + r"))?|welche[rs]? (?:" + SONG + r"|musik) (?:läuft|spielt|ist das)(?: da| hier)?(?: gerade| grade)?|was ist das für (?:ein " + SONG + r"|musik)|wer singt (?:das|hier|da|gerade)(?: gerade)?|what's playing|what is playing|what song is this|who sings this)(?: right now| now)?$")),
    ("everywhere", re.compile(r"^(?:(?:spiele?|play|mach) )?(?:" + ART + r"(?:musik|music) )(?:überall|in allen räumen|im ganzen haus|everywhere|in all rooms)$|^alle lautsprecher (?:dazu|verbinden|gruppieren)$|^verbinde alle(?: lautsprecher)?$")),
    ("dissolve", re.compile(r"^(?:" + ART + r"gruppe auflösen|löse? " + ART + r"gruppe auf|alle(?: lautsprecher)? trennen|trenne alle(?: lautsprecher)?|ungroup(?: all)?)$")),
    ("tv", re.compile(r"^(?:(?:wechs(?:el|le)|schalte?|stelle?|setze?|gehe?|switch) )?(?:" + ART + r"(?:eingang|sonos|soundbar|ton|lautsprecher|speaker) )?(?:auf|zu|zum|to)(?: den| dem| the)? (?:eingang )?(?:tv|fernseher|fernsehton|fernsehen)(?: umschalten| wechseln)?$")),
    ("stop", re.compile(r"^(?:musik|music) (?:stopp?|stoppen|pause|pausieren|anhalten|aus)$|^(?:schalte?|mach) (?:die )?musik (?:aus|ab)$|^(?:halte?|stell) (?:die )?musik (?:an|ab)$|^beende (?:die )?(?:musik|wiedergabe)$")),
    ("resume", re.compile(r"^(?:musik|music) (?:wieder an|weiter|fortsetzen)$|^(?:schalte?|mach) (?:die )?musik (?:wieder )?an$")),
]
ENQ = [("add", re.compile(r"^(?:füge?|pack(?:e)?|setze?|stelle?|nimm|add|queue) (.+?) (?:(?:noch )?(?:zur|in die|auf die|to the) (?:warteschlange|liste|wiedergabeliste|queue)(?: hinzu| dazu)?|hinzu)$")),
       ("next", re.compile(r"^(?:" + voice.START + r" )?(?:als nächste[sn]?|next) (?:(?:will|möchte) ich |kommt |bitte )?(.+?)(?: hören| spielen)?$")),
       ("next", re.compile(r"^(?:" + voice.START + r" )?(.+?) als nächste[sn]?(?: spielen| hören| abspielen)?$")),
       ("next", re.compile(r"^play (.+) next$"))]
LABEL = {"up": "lauter", "down": "leiser", "set": "Lautstärke", "next": "nächster Titel", "prev": "vorheriger Titel", "what": "Was läuft?", "everywhere": "überall spielen",
         "dissolve": "Gruppe auflösen", "join": "dazunehmen", "leave": "herausnehmen", "pair": "verbinden", "split": "trennen", "transfer": "Musik übertragen", "tv": "Fernsehton", "stop": "Pause", "resume": "weiterspielen"}


def number(w, default):
    return default if not w else min(100, int(w)) if w.isdigit() else NUM.get(w, default)


def place(t, entries):
    """Ort im Satz suchen → (Eintrag, gefundenes Wort, Satz ohne Ort)."""
    best = None
    for e in entries:
        for w in voice.called(e):
            m = re.search(r"\b" + voice.PREP + r" (?:der |dem |den |the )?" + re.escape(w) + r"\b", t)
            if not m and not e.get("auto"):
                m = re.search(r"(?<=\s)" + re.escape(w) + r"$", t)
            if m and (best is None or len(w) > len(best[1])):
                best = (e, w, voice._cut(t, m))
    return best or (None, "", t)


def parse(text, entries):
    """Steuer-Satz erkennen → {do, entry, n, rest} oder None (dann ist es ein Wunsch wie „Spiele …“)."""
    own = [e for e in entries if not e.get("auto")]
    t = voice.respell(voice.norm(text), [w for e in own for w in voice.called(e)])
    t = re.sub(r" (?:bitte|please)$", "", voice.POLITE.sub("", t))
    ws = sorted({(w, i) for i, e in enumerate(entries) for w in voice.called(e)}, key=lambda x: (-len(x[0]), x[1]))
    if ws:                                                   # Sätze, in denen der Ort das Ziel ist
        where = {}
        for w, i in ws:
            where.setdefault(w, entries[i])
        W = ART + r"(?P<w>" + "|".join(re.escape(w) for w in where) + r")"
        # zwei Räume in einem Satz: „Verbinde Küche mit Wohnzimmer“, „Trenne die Küche vom Wohnzimmer“
        V = W.replace("(?P<w>", "(?P<v>")
        AND = r" (?:mit|und|with|and|to) (?:dem |der |den |the )?"
        MOVE = r"(?:übertrage?|übergib|übergebe|verschiebe?|schiebe?|nimm|nehme|hole?|bringe?|move|transfer|bring) " + LIST
        OUT = r" (?:von|vom|aus|from) (?:dem |der |den |the )?" + V
        for do, rx in (("transfer", MOVE + OUT + " " + TO + " " + W + r"(?: übertragen| mit)?"), ("transfer", MOVE + " " + TO + " " + W + OUT),
                       ("pair", r"(?:verbinde|verbinden|gruppiere|kopp(?:le|el)|connect|group|join|link) " + W + AND + V + r"(?: zusammen)?"),
                       ("pair", W + AND + V + r" (?:verbinden|gruppieren|koppeln|zusammen)"),
                       ("split", r"(?:trenne?|löse|disconnect|separate) " + W + r" (?:von|vom|und|from|and) (?:dem |der |den |the )?" + V),
                       ("split", W + r" (?:von|vom|und) (?:dem |der |den )?" + V + r" trennen")):
            m = re.fullmatch(rx, t)
            if m and where[m.group("w")]["player"] != where[m.group("v")]["player"]:
                return {"do": do, "entry": where[m.group("w")], "other": where[m.group("v")], "named": True, "n": None, "tale": bool(TALE.search(t))}
        for do, rx in (("transfer", r"(?:übertrage?|übergib|übergebe|verschiebe?|schiebe?|lege?|nimm|nehme|hole?|bringe?|move|transfer|bring) " + LIST + r"(?: mit)? " + TO + " " + W + r"(?: übertragen| mit)?"),
                       ("transfer", r"(?:musik|wiedergabe) " + TO + " " + W + r" (?:übertragen|übergeben|verschieben|mitnehmen|weiterspielen)"),
                       ("join", r"(?:nimm |nehme |hole? |mach(?:e)? )?" + W + r" (?:mit |auch )?(?:dazu|hinzufügen|dazunehmen|mitspielen|verbinden)"), ("join", r"(?:verbinde|add|join) " + W),
                       ("join", r"(?:die )?(?:musik|music) (?:auch|also) " + TO + " " + W),
                       ("leave", r"(?:nimm |nehme |mach(?:e)? )?" + W + r" (?:raus|heraus|weg|trennen|entfernen|aus der gruppe)"), ("leave", r"(?:trenne|remove|ungroup) " + W),
                       ("tv", r"(?:(?:wechs(?:el|le)|schalte?|stelle?|setze?|switch) )?" + W + r" (?:auf|zu|zum|to) (?:den |dem |the )?(?:tv|fernseher|fernsehton)")):
            m = re.fullmatch(rx, t)
            if m:
                return {"do": do, "entry": where[m.group("w")], "named": True, "n": None, "tale": bool(TALE.search(t))}
    e, w, rest = place(t, entries)
    for cand, ent in ((rest, e), (t, None)) if e else ((t, None),):
        for do, rx in SIMPLE:
            m = rx.match(cand)
            if m:
                n = next((g for g in m.groups() if g), None) if m.groups() else None
                return {"do": do, "entry": ent, "named": bool(ent), "n": number(n, None) if do == "set" else number(n, 20 if " viel " in " %s " % cand else 5 if re.search(r"etwas|bisschen|wenig|a bit", cand) else 10)}
        if voice.STOP.match(cand):
            return {"do": "stop", "entry": ent, "named": bool(ent), "n": None}
        if voice.GO.match(cand):
            return {"do": "resume", "entry": ent, "named": bool(ent), "n": None, "bare": cand == "weiter"}
    for how, rx in ENQ:
        m = rx.match(rest)
        if m and m.group(1) not in ("lied", "song", "titel"):
            return {"do": "enqueue", "how": how, "entry": e, "named": bool(e), "text": "spiele " + m.group(1) + (" in " + w if e else ""), "n": None}
    return None


class House:
    """Alle Lautsprecher mit ihrem Zustand: Wer spielt, wer führt die Gruppe an?"""

    def __init__(self, players):
        self.p = {str(x.get("player_id")): x for x in players or []}

    def lead(self, pid):
        x = self.p.get(pid) or {}
        top = str(x.get("synced_to") or x.get("active_group") or "")
        return top if top in self.p else pid

    def members(self, pid):
        """Alle Lautsprecher der Gruppe (ohne Licht-Teilnehmer)."""
        x = self.p.get(self.lead(pid)) or {}
        ids = [str(i) for i in x.get("group_members") or []] + ([] if x.get("type") == "group" else [self.lead(pid)])
        return [i for i in dict.fromkeys(ids) if i in self.p and self.p[i].get("type") != "visualizer" and not i.startswith("pj-")]

    def tv(self, pid):
        x = self.p.get(self.lead(pid)) or {}
        cm = x.get("current_media") or {}
        return x.get("active_source") == "tv" or cm.get("source_id") == "tv" or cm.get("uri") == "homeTheater-input"

    def music(self, pid):
        x = self.p.get(self.lead(pid)) or {}
        return (x.get("playback_state") or x.get("state")) == "playing" and not self.tv(pid)

    def story(self, pid):
        """Läuft dort ein Podcast oder Hörbuch?"""
        return ((self.p.get(self.lead(pid)) or {}).get("current_media") or {}).get("media_type") in ("podcast", "podcast_episode", "audiobook")

    def name(self, pid):
        return str((self.p.get(pid) or {}).get("name") or "")


def target(c, entries, house, base, strict):
    """Welcher Eintrag ist gemeint? (Regeln: siehe Lernkarte oben)"""
    if c["named"]:
        return c["entry"]
    if strict and not base:
        return None
    if base and (house.music(base["player"]) and (c.get("mic") or not (base.get("story") or house.story(base["player"]))) or strict or c.get("mic") and base.get("story")):
        return base
    own = [e for e in entries if not e.get("auto")]
    # Kinder-Lautsprecher zählen nie mit; anderswo gilt Musik vor Podcast und Hörbuch
    kids = {house.lead(e["player"]) for e in own if e.get("story")}
    busy = [e for e in own + [e for e in entries if e.get("auto")] if house.music(e["player"]) and house.lead(e["player"]) not in kids]
    busy.sort(key=lambda e: house.story(e["player"]))
    return (busy or [base])[0]


async def run(c, entries, house, cmd, base, out, dry=False, strict=False, rooms=(), free=False):
    """Steuer-Satz ausführen → Ergebnis wie voice.run()."""
    do, tgt = c["do"], c["entry"] if c["do"] in ("transfer", "join", "leave", "pair", "split") else target(c, entries, house, base, strict)
    out = {**out, "action": do, "label": LABEL[do], "query": "", "kind": "", "player": (tgt or {}).get("name") or "", "user": ""}
    if not tgt:
        return {**out, "code": "no_mic" if strict else "no_player"}
    pid = tgt["player"]
    lead = house.lead(pid)

    async def go(command, **args):
        if not dry:
            await cmd(command, args)
    if do == "resume" and c.get("bare") and house.music(pid) and ((house.p[lead].get("current_media") or {}).get("media_type") not in ("podcast_episode", "audiobook")):
        do = "next"                                          # „Weiter“, während schon Musik läuft: nächstes Lied
        out.update(action=do, label=LABEL[do])
    if do in ("stop", "resume", "next", "prev"):
        await go("player_queues/" + {"stop": "pause", "prev": "previous"}.get(do, do), queue_id=lead)
        return {**out, "ok": True}
    if do in ("up", "down", "set"):
        ids = [pid] if c["named"] and (house.p.get(pid) or {}).get("type") != "group" else house.members(pid)
        if do == "set":
            if len(ids) > 1:
                await go("players/cmd/group_volume", player_id=lead, volume_level=c["n"])
            else:
                await go("players/cmd/volume_set", player_id=ids[0] if ids else pid, volume_level=c["n"])
            return {**out, "ok": True, "level": c["n"]}
        new = {i: max(0, min(100, int(house.p[i]["volume_level"]) + (c["n"] if do == "up" else -c["n"]))) for i in ids if (house.p.get(i) or {}).get("volume_level") is not None}
        if not new:
            return {**out, "code": "no_volume"}
        for i, v in new.items():
            await go("players/cmd/volume_set", player_id=i, volume_level=v)
        return {**out, "ok": True, **({"level": next(iter(new.values()))} if len(new) == 1 else {})}
    if do == "what":
        cm = (house.p.get(lead) or {}).get("current_media") or {}
        title, artist = (cm.get("title"), cm.get("artist")) if house.music(pid) else (None, None)
        if house.music(pid) and not title:
            it = (await cmd("player_queues/get", {"queue_id": lead}) or {}).get("current_item") or {}
            title = (it.get("media_item") or {}).get("name") or it.get("name")
            artist = ", ".join(a.get("name") or "" for a in (it.get("media_item") or {}).get("artists") or [])
        return {**out, "ok": True, "title": title or "", "artist": artist or "", "tv": house.tv(pid)}
    if do == "tv":
        cand = [pid] if c["named"] else [e["player"] for e in entries]
        for i in cand:
            src = next((s for s in (house.p.get(i) or {}).get("source_list") or [] if str(s.get("id")).lower() == "tv"), None)
            if src:
                await go("players/cmd/select_source", player_id=i, source=src["id"])
                return {**out, "ok": True, "player": house.name(i)}
        return {**out, "code": "no_tv"}
    if do == "dissolve":
        for i in house.members(pid):
            if i != lead:
                await go("players/cmd/ungroup", player_id=i)
        return {**out, "ok": True}
    if do == "leave":
        if len(house.members(pid)) < 2:
            return {**out, "code": "not_grouped"}
        await go("players/cmd/ungroup", player_id=pid)
        return {**out, "ok": True}
    if do in ("pair", "split"):
        two = c["other"]["player"]
        out["player"] = house.name(pid) + " + " + house.name(two)
        same = two in house.members(pid)
        if do == "split":
            if not same:
                return {**out, "code": "not_grouped"}
            await go("players/cmd/ungroup", player_id=two if lead == pid else pid)   # wer die Gruppe anführt, behält die Musik
            return {**out, "ok": True}
        if same:
            return {**out, "ok": True}
        # Wo schon Musik läuft, bleibt sie; läuft überall oder nirgends etwas, gilt der zuletzt genannte Raum
        first, extra = (lead, two) if house.music(pid) and not house.music(two) else (house.lead(two), pid)
        can = (house.p.get(first) or {}).get("can_group_with")
        if isinstance(can, list) and extra not in can:
            return {**out, "code": "no_group"}
        await go("players/cmd/group", player_id=extra, target_player=first)
        return {**out, "ok": True}
    # ab hier geht es um zwei Lautsprecher: woher kommt die Musik?
    src = base["player"] if base and house.music(base["player"]) else next((e["player"] for e in entries if house.music(e["player"]) and house.lead(e["player"]) != pid), None)
    # Kinder-Lautsprecher und laufende Geschichten in Ruhe lassen: weder Quelle sein noch bei „Musik überall“ mitmachen
    kids = {house.lead(e["player"]) for e in entries if e.get("story")}
    mine = src if base and src == base["player"] else None
    calm = lambda p: house.lead(p) not in kids and (not house.story(p) or bool(mine) and house.lead(p) == house.lead(mine))
    told = [e["player"] for e in entries if house.lead(e["player"]) not in kids | {pid} and house.music(e["player"]) and house.story(e["player"])]
    entries, rooms = [e for e in entries if calm(e["player"])], [r for r in rooms if calm(r)]
    if c.get("other"):                                       # „… vom Wohnzimmer ins Bad“: Quelle ausdrücklich genannt
        src = c["other"]["player"]
        if not house.music(src):
            return {**out, "code": "nothing_there"}
    elif do == "transfer" and c.get("tale"):                 # „Übertrage den Podcast …“: dort holen, wo einer läuft – nicht dort, wo Musik läuft
        if not (base and house.music(base["player"]) and house.story(base["player"])):
            tales = list(dict.fromkeys(house.lead(p) for p in told))
            if len(tales) > 1 and free:
                return {**out, "code": "which", "choice": [house.name(p) for p in tales], "tale": True}
            if not tales:
                return {**out, "code": "no_story"}
            src = tales[0]
        else:
            src = base["player"]
    elif not mine:
        src = src if any(e["player"] == src for e in entries) else next((e["player"] for e in entries if house.music(e["player"]) and house.lead(e["player"]) != pid), None)
    if free and not base and not c.get("other") and do in ("join", "transfer"):    # verschiedene Musik in mehreren Räumen: welche ist gemeint?
        if len({house.lead(e["player"]) for e in entries if house.music(e["player"])} - {lead}) > 1:
            return {**out, "code": "no_mic"}
    if do == "everywhere":
        first = house.lead(src or pid)
        can = (house.p.get(first) or {}).get("can_group_with")
        ids = [e["player"] for e in entries if not e.get("auto") and not e.get("story")] + list(rooms)
        ids = [i for i in dict.fromkeys(ids) if i in house.p and house.p[i].get("available", True) and i not in house.members(first) and (not isinstance(can, list) or i in can)]
        for i in ids:
            await go("players/cmd/group", player_id=i, target_player=first)
        return {**out, "ok": True, "player": ", ".join(house.name(i) for i in ids) or house.name(first), "count": len(ids)}
    if not src or do == "transfer" and house.lead(src) == pid:
        return {**out, "code": "nothing_playing"}
    first = house.lead(src)
    if do == "transfer":
        if lead == first:
            await go("players/cmd/ungroup", player_id=pid)
        await go("player_queues/transfer", source_queue_id=first, target_queue_id=pid, auto_play=True)
        return {**out, "ok": True, **({"tale": True} if c.get("tale") else {})}
    if pid in house.members(first):
        return {**out, "ok": True}
    can = (house.p.get(first) or {}).get("can_group_with")
    if isinstance(can, list) and pid not in can:
        return {**out, "code": "no_group"}
    await go("players/cmd/group", player_id=pid, target_player=first)
    return {**out, "ok": True}


SAY = {"up": ("Lauter", "Louder"), "down": ("Leiser", "Quieter"), "next": ("Nächster Titel.", "Next track."), "prev": ("Vorheriger Titel.", "Previous track."), "dissolve": ("Gruppe aufgelöst.", "Group dissolved."),
       "join": ("%s ist dabei.", "%s joined."), "leave": ("%s ist raus.", "%s left the group."), "pair": ("Verbunden: %s.", "Connected: %s."), "split": ("Getrennt: %s.", "Separated: %s."), "transfer": ("Die Musik läuft jetzt hier: %s.", "The music now plays on %s."),
       "tv": ("%s spielt jetzt den Fernsehton.", "%s now plays the TV sound."), "stop": ("Pausiert.", "Paused."), "resume": ("Es geht weiter.", "Resuming.")}


def speech(res, en=False):
    do, i = res["action"], 1 if en else 0
    if do in ("up", "down"):
        return SAY[do][i] + (", %d %s." % (res["level"], ("Prozent", "percent")[i]) if "level" in res else ".")
    if do == "set":
        return ("Lautstärke %d Prozent.", "Volume %d percent.")[i] % res["level"]
    if do == "everywhere":
        return (("Die Musik läuft jetzt überall.", "The music now plays everywhere.") if res.get("count") else ("Es gibt keinen weiteren Lautsprecher dafür.", "There is no other speaker for this."))[i]
    if do == "what":
        if res.get("tv"):
            return ("Es läuft der Fernsehton.", "The TV sound is on.")[i]
        if not res.get("title"):
            return ("Gerade läuft keine Musik.", "No music is playing right now.")[i]
        return ("Gerade läuft %s", "This is %s")[i] % res["title"] + ((" von ", " by ")[i] + res["artist"] if res.get("artist") else "") + "."
    s = ("Weiter geht es hier: %s.", "It continues on %s.")[i] if res.get("tale") else SAY[do][i]
    return s % res["player"] if "%s" in s else s
