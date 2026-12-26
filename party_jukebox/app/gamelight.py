"""Spiel-Licht: Ein Spiel-Add-on (Jukester) lässt die Lampen von JUKEIT mitlaufen.

Lernkarte
  Normalerweise bekommen die Lampen ihre Daten von Music Assistant, weil sie an einem Lautsprecher hängen. Beim Musikquiz kommt
  der Ton aber oft vom Fernseher, vom Tablet oder vom Handy – davon weiß Music Assistant nichts. Darum schickt das Spiel zu jedem
  Ausschnitt eine fertige „Lichtspur“ (Lautstärke, Klangbänder, Schläge) und den Startzeitpunkt. Hier werden daraus genau die
  Datenpakete, die sonst Music Assistant schickt. Alle Effekte, Party und Lounge funktionieren dadurch wie immer.
  Spielt das Spiel auf dem Lautsprecher, dem die Lampen ohnehin folgen, wird nur Licht und Stimmung eingeschaltet.
  Der Licht-Schalter der Jukebox bleibt unberührt: Nach dem Spiel (oder wenn sich das Spiel nicht mehr meldet) gilt wieder, was vorher galt.
"""
import asyncio
import base64
import logging
import math
import struct
import time

from dmxlight import T_BEAT, T_LOUD, T_PEAK, T_SPEC, us

log = logging.getLogger("jukebox")
STEP = 0.05                 # alle 50 ms ein Datenpaket
AHEAD = 0.4                 # so weit im Voraus (die Drop-Erkennung braucht Vorlauf)
EXPIRE = 60                 # so lange ohne Lebenszeichen, dann ist Schluss
GAME = {}                   # Lautsprecher-Schlüssel → Game


def active(key):
    """Läuft hier gerade ein Spiel mit Licht? (None = nein)"""
    g = GAME.get(key)
    return g if g and not g.mute and time.monotonic() < g.till else None


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Song:
    """Lichtspur eines Ausschnitts. Läuft der Ton in Schleife, läuft sie mit."""

    def __init__(self, d):
        self.m = int(_clamp(int(d.get("bands_n") or 0), 1, 64))
        self.loud = base64.b64decode(str(d.get("loud") or ""))[:4000]
        self.bands = base64.b64decode(str(d.get("bands") or ""))[:4000 * self.m]
        self.n = min(len(self.loud), len(self.bands) // self.m)
        if self.n < 20:
            raise ValueError("Lichtspur zu kurz")
        self.len = _clamp(float(d.get("len_ms") or 0) / 1000.0, 1.0, 200.0)
        self.start = time.monotonic() + _clamp(float(d.get("in_ms") or 0) / 1000.0, -200.0, 30.0)
        pair = lambda k: sorted((float(a) / 1000.0, float(b)) for a, b in (d.get(k) or [])[:2000])
        self.marks = sorted([(t, T_BEAT, 1 if v else 0) for t, v in pair("beats")] + [(t, T_PEAK, _clamp(v, 0, 1)) for t, v in pair("peaks")])
        self.cache = {}

    def spec(self, i, n):
        """Klangbänder zum Zeitpunkt i, umgerechnet auf n Bänder (so viele will die Lampe)."""
        hit = self.cache.get((i, n))
        if hit is None:
            row, m = self.bands[i * self.m:(i + 1) * self.m], self.m
            vals = []
            for k in range(n):
                a, b = k * m / n, (k + 1) * m / n
                part = row[int(a):max(int(a) + 1, int(math.ceil(b)))]
                vals.append(int(max(part) * 257))
            hit = self.cache[(i, n)] = struct.pack(">%dH" % n, *vals)
        return hit


class Game:
    def __init__(self, key, lamps):
        self.key, self.lamps, self.mood, self.mute = key, lamps, "party", False
        self.till, self.song, self.native = 0.0, None, False
        self.pos = 0.0                      # bis hierhin (Uhr des Add-ons) sind Daten verschickt
        self.mine, self.task = {}, None

    def touch(self, mood):
        self.till = time.monotonic() + EXPIRE
        if mood in ("party", "lounge"):
            self.mood = mood
        if self.task is None or self.task.done():
            self.task = asyncio.ensure_future(self.run())

    # ---------------------------------------------------------------- Lampen übernehmen und zurückgeben
    def hold(self, lamp):
        """Lampe hört jetzt auf das Spiel statt auf Music Assistant."""
        if id(lamp) in self.mine:
            return
        self.mine[id(lamp)] = (lamp, getattr(lamp, "cues", None))
        lamp.game = True
        if hasattr(lamp, "cues"):
            lamp.cues = None                # Wellenform gehört zum Titel des Lautsprechers, nicht zum Spiel
        lamp.events.clear()

    def free(self):
        for lamp, cues in self.mine.values():
            lamp.game = False
            if hasattr(lamp, "cues"):
                lamp.cues = cues
            lamp.events.clear()
            lamp.playing = getattr(lamp, "ma_playing", False)
            if hasattr(lamp, "hold_till"):
                lamp.hold_till = 0.0
        self.mine = {}

    def feed(self, lamp, at, kind, raw):
        """Ein Paket so einreihen, dass es zur Uhrzeit `at` sichtbar wird."""
        if lamp.offset is None:
            lamp.offset = 0
        base = lamp.common_us() if hasattr(lamp, "common_us") else lamp.delay_us
        val = lamp.parse(kind, raw)
        if val is None:
            return
        ts = int(us() + (at - time.monotonic()) * 1e6) + lamp.offset - base
        if not lamp.arrived(ts, kind, val):
            lamp.events.append((ts, kind, val))

    def step(self, a, b):
        """Alles zwischen den Uhrzeiten a und b an die Lampen."""
        s = self.song
        for lamp in self.lamps():
            self.hold(lamp)
            lamp.playing, lamp.last_frame = True, time.monotonic()
            if hasattr(lamp, "hold_till"):
                lamp.hold_till = time.monotonic() + 8
            n = int(((getattr(lamp, "viz", None) or {}).get("spectrum") or {}).get("n_disp_bins") or 0)
            if not s or a < s.start:        # zwischen zwei Songs: ruhiges Glimmen
                self.feed(lamp, a, T_LOUD, struct.pack(">H", 14000))
                if n:
                    self.feed(lamp, a, T_SPEC, struct.pack(">%dH" % n, *([7000] * n)))
                continue
            t = (a - s.start) % s.len
            i = min(s.n - 1, int(t / STEP))
            self.feed(lamp, a, T_LOUD, struct.pack(">H", s.loud[i] * 257))
            if n:
                self.feed(lamp, a, T_SPEC, s.spec(i, n))
            for mt, kind, v in s.marks:
                if t <= mt < t + (b - a):
                    self.feed(lamp, a + mt - t, kind, bytes((int(v) if kind == T_BEAT else int(v * 255),)))

    async def run(self):
        log.info("Spiel-Licht: an bei „%s“ (%s)", self.key, self.mood)
        self.pos = time.monotonic()
        try:
            while time.monotonic() < self.till:
                await asyncio.sleep(STEP)
                if self.native or self.mute:
                    if self.mine:
                        self.free()
                    self.pos = time.monotonic()
                    continue
                now = time.monotonic()
                self.pos = max(self.pos, now - 0.2)
                while self.pos < now + AHEAD:
                    self.step(self.pos, self.pos + STEP)
                    self.pos += STEP
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Spiel-Licht")
        finally:
            self.free()
            if GAME.get(self.key) is self:
                GAME.pop(self.key)
            log.info("Spiel-Licht: aus bei „%s“", self.key)

    def play(self, d):
        self.native = bool(d.get("native"))
        self.song = None if self.native else Song(d)
        # schon vorausgeschickte Pakete gelten für den alten Song
        for lamp, _ in self.mine.values():
            lamp.events.clear()
        self.pos = time.monotonic()

    def pause(self):
        self.song = None

    # ---------------------------------------------------------------- Richtig oder falsch
    async def flash(self, lamp, good):
        if getattr(lamp, "testing", False) or not lamp.enabled():
            return
        lamp.testing = True                 # solange malt das Takt-Licht nicht dazwischen
        try:
            if not lamp.taken:
                await lamp.take()
            calm = self.mood == "lounge"
            dur, top = (2.0, 0.5) if calm else (1.4, 1.0)
            t0 = time.monotonic()
            while (t := time.monotonic() - t0) < dur:
                q = t / dur
                # richtig: zweimal grün aufleuchten (Lounge einmal), falsch: rot, das langsam verlöscht
                v = math.sin(math.pi * q * (1 if calm else 2)) ** 2 if good else (1 - q) ** 1.5 * min(1.0, t / 0.08)
                v = 0.06 + 0.94 * v * top
                lamp.show([(0, int(255 * v), int(90 * v)) if good else (int(255 * v), int(10 * v), 0)] * lamp.n)
                await lamp.tick(STEP)
        finally:
            lamp.testing = False

    def result(self, good):
        for lamp in self.lamps():
            if hasattr(lamp, "testing"):
                asyncio.ensure_future(self.flash(lamp, good))

    def stop(self):
        self.till = 0.0
