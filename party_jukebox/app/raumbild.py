"""Licht im Raum: Wo steht welche Lampe, und was macht sie gerade?

Lernkarte
  Alle Lampen an einem Lautsprecher teilen sich eine „Bühne“ (Stage). Sie zählt die Takte, wählt das Raumbild und sagt jeder
  Lampe in jedem Bild zwei Dinge: wie viel sie gerade mitmacht (0 = steht still … 1 = volles Programm) und ob sie dabei ihren
  eigenen Effekt zeigt oder nur ruhig in der Takt-Farbe leuchtet. Den Rest (Farbe, Effekt, Helligkeit) macht die Lampe selbst.

  Die Bilder
    seiten   Seitenwechsel: eine Seite läuft, die andere steht. Volle Stelle: Wechsel jeden Schlag, mittel: jeden Takt, ruhig: alle vier.
    welle    Licht läuft durch den Raum hin und zurück (links ↔ rechts oder vorne ↔ hinten).
    frage    Frage und Antwort: eine Seite auf Schlag 1 und 3, die andere auf 2 und 4. Ohne Bass-Beat wie „seiten“.
    rollen   Jede Lampe hat eine Aufgabe: Bass, Snare (Schlag 2 und 4), Gesang, ruhiges Grundlicht. Mit jedem neuen Bild wird getauscht.
    auto     wählt selbst nach der Stelle im Song und bleibt 8 bis 16 Takte dabei.

  Warum die Uhrzeit? Jede Lampe sieht denselben Schlag etwas früher oder später (Feinabgleich). Darum wird jeder Schlag mit seiner
  Uhrzeit notiert, und jede Lampe schlägt nach, was zu IHRER Zeit galt. So sind sich alle einig, wer dran ist.

  Plätze gelten vom Fernseher (DJ) aus in den Raum geschaut. Lampen ohne Platz machen nicht mit und laufen wie immer.
"""
import math
import time
import weakref
from collections import deque
from types import SimpleNamespace

# Platz → (links −1 … rechts 1, vorne 0 … hinten 1). „auto“ nur bei Hue: jede Lampe nach ihrer Position im Entertainment-Bereich,
# „autod“ = dasselbe mit vertauschten Seiten.
SPOTS = {a + b: (x, y) for a, x in (("l", -1.0), ("m", 0.0), ("r", 1.0)) for b, y in (("v", 0.0), ("m", 0.5), ("h", 1.0))}
PLACES = tuple(SPOTS) + ("auto", "autod")
PICTURES = ("auto", "seiten", "welle", "frage", "rollen", "aus")
PICTURE = {"now": "auto"}                   # auf der Licht-Seite gewählt
ROLES = ("bass", "snare", "gesang", "grund")

SAME_US = 150_000                           # näher beieinander = derselbe Schlag (bei 180 Schlägen/min liegen 333 ms dazwischen)
HIGH, MID = 0.80, 0.45                      # ab dieser Höhe der Welle gilt die Stelle als voll / mittel
HOLD = 4                                    # so viele Takte bleibt ein Tempo mindestens
PIC_MIN, PIC_MAX = 8, 16                    # so viele Takte bleibt ein Bild (auto)
AUTO = {4: ("welle", "seiten"), 2: ("rollen", "welle", "seiten"), 1: ("seiten", "frage", "welle", "rollen")}   # ruhig / mittel / voll
RUN = {1: 4, 2: 8, 4: 16}                   # Welle: so viele Schläge für einmal quer durch den Raum
WIDTH = 0.60                                # Welle: Breite des Lichts (1 = ganzer Raum)
FADE = {1: 0.05, 2: 0.18, 4: 0.6}           # so weich blendet eine Seite aus (Sekunden, je Tempo)
LOUNGE_FADE = 1.5
CALM_GLOW = 0.30                            # Rolle „Grundlicht“


def parse_place(text):
    """„links vorne“, „Mitte“, „rechts“ oder die Kurzform (lv, mm, rh …) → Kurzform, sonst leer."""
    t = str(text or "").strip().lower()
    if t in SPOTS:
        return t
    a = "l" if "links" in t or "left" in t else "r" if "rechts" in t or "right" in t else ""
    b = "v" if "vorn" in t or "front" in t else "h" if "hinten" in t or "back" in t else ""
    if not a and not b and "mitte" not in t and "cent" not in t:
        return ""
    return (a or "m") + (b or "m")


def axis_of(spots):
    """Entlang welcher Richtungen lässt sich der Raum teilen? → Liste aus 0 (links/rechts) und 1 (vorne/hinten)."""
    out = []
    if any(s[0] <= -0.1 for s in spots) and any(s[0] >= 0.1 for s in spots):
        out.append(0)
    if any(s[1] <= 0.3 for s in spots) and any(s[1] >= 0.7 for s in spots):
        out.append(1)
    return out


def side_of(spot, axis):
    """0 = links bzw. vorne, 1 = rechts bzw. hinten, None = Mitte."""
    if axis == 0:
        return 0 if spot[0] <= -0.1 else 1 if spot[0] >= 0.1 else None
    return 0 if spot[1] <= 0.3 else 1 if spot[1] >= 0.7 else None


class Stage:
    all = {}

    @classmethod
    def of(cls, player):
        return cls.all.setdefault(str(player or "").strip().lower(), cls())

    def __init__(self):
        self.marks = deque(maxlen=64)
        self.objs = weakref.WeakSet()
        self.pos, self.no, self.side, self.every, self.bars, self.since = -1, 0, 0, 4, 0, HOLD
        self.pic, self.pic_no, self.pic_bars, self.pic_every, self.wave = "", 0, PIC_MAX, 0, 0.0
        self.lead_at = -1e9

    # ---------------------------------------------------------------- Takt
    def beat(self, t, one, energy, calm, lead=True):
        """Schlag zur Uhrzeit t (µs, Uhr des Add-ons). energy 0..1, calm = kein Bass-Beat oder Lounge.
        lead=False (DMX): zählt nur, wenn keine andere Lampe mit genauerer Takt-Erkennung mitläuft."""
        now = time.monotonic()
        if lead:
            self.lead_at = now
        elif now - self.lead_at < 3:
            return
        last = self.marks[-1] if self.marks else None
        if last and t < last.t + SAME_US:                            # schon notiert (eine andere Lampe war schneller)
            return
        self.pos += 1
        self.no += 1
        one = bool(one) or self.pos >= 8                             # nie ganz ohne Taktanfang
        want = 4 if calm else 1 if energy >= HIGH else 2 if energy >= MID else 4
        if one:
            self.pos = 0
            self.bars += 1
            self.since += 1
            self.pic_bars += 1
        if want != self.every and (calm or (one and self.since >= HOLD)):
            self.every, self.since = want, 0
        if self.every == 1 or (one and (self.every == 2 or self.bars >= 4)):
            self.side, self.bars = 1 - self.side, 0
        if not self.pic or (one and (self.pic_bars >= PIC_MAX or (self.pic_bars >= PIC_MIN and self.every != self.pic_every))):
            self.next_picture()
        gap = (t - last.t) / 1e6 if last else 0.5
        self.wave += 1.0 / RUN[last.every] if last else 0.0
        self.marks.append(SimpleNamespace(t=t, pos=self.pos, side=self.side, every=self.every, pic=self.pic, no=self.pic_no, calm=bool(calm),
                                          wave=self.wave, gap=gap if 0.25 <= gap <= 1.5 else 0.5))

    def next_picture(self):
        """Automatik: das nächste Bild, das zur Stelle im Song passt (nie zweimal dasselbe hintereinander)."""
        picks = AUTO[self.every]
        k = picks.index(self.pic) + 1 if self.pic in picks else self.pic_no
        self.pic = picks[k % len(picks)]
        self.pic_no, self.pic_bars, self.pic_every = self.pic_no + 1, 0, self.every

    def at(self, t):
        """Was gilt zur Uhrzeit t? None = seit 5 s kein Schlag bekannt."""
        for m in reversed(self.marks):
            if m.t <= t:
                return m if t - m.t < 5_000_000 else None
        return None

    # ---------------------------------------------------------------- Bild
    def look(self, obj, spots, t, dt, voice=0.0, lounge=False):
        """Für jeden Platz dieses Geräts (Mitmachen 0..1, ruhig leuchten statt Effekt?). None = alles läuft wie ohne Raumbild.
        spots: je Ausgang (x, y) oder None. t: Uhrzeit, die das Gerät gerade zeigt. voice: wie präsent ist der Gesang (0..1)?"""
        now = time.monotonic()
        obj.stage_spots, obj.stage_seen = spots, now
        self.objs.add(obj)
        m = self.at(t)
        there = sorted((s[1], s[0], getattr(o, "tag", ""), i) for o in self.objs if now - o.stage_seen < 1.0
                       for i, s in enumerate(o.stage_spots) if s)
        axes = axis_of([(x, y) for y, x, _, _ in there])
        chosen = PICTURE["now"]
        pic = (m.pic if chosen == "auto" else chosen) if m and chosen != "aus" else ""
        if pic in ("seiten", "welle", "frage") and not axes:         # Raum lässt sich nicht teilen
            pic = "rollen" if chosen == "auto" else ""
        if pic == "rollen" and len(there) < 2:
            pic = ""
        out, act = [], obj.__dict__.setdefault("stage_act", {})
        for i, s in enumerate(spots):
            want, solid, up, down = 1.0, False, 0.6, 0.6
            if pic and s:
                if pic == "welle":
                    ax = axes[m.no % len(axes)]
                    p = s[1] if ax else (s[0] + 1) / 2
                    q = (m.wave + min(1.0, (t - m.t) / 1e6 / m.gap) / RUN[m.every]) % 2.0
                    head = -0.1 + 1.2 * (q if q < 1 else 2 - q)
                    x = max(0.0, 1 - abs(p - head) / WIDTH)
                    want, up, down = x * x * (3 - 2 * x), 0.06, 0.06
                elif pic == "rollen":
                    k = there.index((s[1], s[0], getattr(obj, "tag", ""), i))
                    role = ROLES[(k + m.no) % min(len(ROLES), max(2, len(there)))] if len(there) != 2 else ("bass", "gesang")[(k + m.no) % 2]
                    if role == "snare":                              # Schlag 2 und 4, klingt schnell ab
                        want, solid, up, down = (math.exp(-(t - m.t) / 1e6 / 0.18) if m.pos % 2 and not m.calm else 0.0), True, 0.0, 0.05
                    elif role == "gesang":
                        want, solid, up, down = max(0.0, min(1.0, voice)), True, 0.12, 0.4
                    elif role == "grund":
                        want, solid = CALM_GLOW, True
                    else:
                        up = 0.1
                else:
                    side = side_of(s, axes[0])
                    turn = m.pos % 2 if pic == "frage" and not m.calm else m.side
                    fast = pic == "frage" and not m.calm
                    if side is not None:
                        want = 1.0 if side == turn else 0.0
                        up = 0.0 if fast or m.every < 4 else 0.6     # Einsatz sofort, sonst ginge der Schlag unter
                        down = 0.05 if fast else FADE[m.every]
            if lounge:
                up = down = LOUNGE_FADE if pic != "welle" else 0.8
            have = act.get(i, 1.0)
            tau = up if want > have else down
            have = want if tau <= 0 else have + (want - have) * (1 - math.exp(-dt / tau))
            act[i] = have = want if abs(want - have) < 0.004 else have
            out.append((have, solid))
        return out if any(a < 1.0 for a, _ in out) else None
