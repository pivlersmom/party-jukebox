"""Philips Hue so schnell wie Govee: Farben direkt an einen Entertainment-Bereich der Hue Bridge streamen.

Lernkarte – wie das funktioniert
  Der normale Weg zu Hue-Lampen (über Home Assistant oder die Bridge-Schnittstelle) schafft nur ein paar Farbwechsel
  pro Sekunde. Für Filme und Musik hat die Bridge deshalb einen zweiten, schnellen Weg: „Entertainment“. Dabei schickt
  ein Gerät im Heimnetz 20–50 Bilder pro Sekunde an die Bridge, und die verteilt sie per Funk an die Lampen eines
  „Entertainment-Bereichs“ (den legt man in der Hue-App an – genau so macht es auch die Hue Sync Box).

  Ablauf:
   1. Einmalig koppeln: Knopf an der Bridge drücken, dann fragt das Add-on nach einem Schlüssel-Paar
      (Benutzername + geheimer Schlüssel). Beides liegt nur in /data/hue.json im Add-on, nie im Protokoll.
   2. Bereich suchen (nach Namen) und der Bridge sagen: „Ich fange an zu senden“ (start).
   3. Eine verschlüsselte Verbindung zu Port 2100 der Bridge aufbauen („DTLS“ – wie HTTPS, nur für einzelne Pakete).
      Python kann das nicht von Haus aus; darum startet das Add-on das Programm „openssl“ als Helfer und reicht ihm
      die Bilder durch.
   4. Jedes Bild ist ein kleines Paket: Kennung „HueStream“, die Nummer des Bereichs und je Lampen-Kanal drei Farbwerte.
   5. Am Ende „stop“ – die Lampen kehren zu ihrem Zustand von vorher zurück.

  Nur EINER kann in einen Bereich senden. Läuft gerade die Sync Box (Fernsehen), lässt das Add-on ihr den Vortritt und
  versucht es später wieder.
"""
import asyncio
import json
import logging
import re
import time
from pathlib import Path

log = logging.getLogger("jukebox")

CRED_FILE = Path("/data/hue.json")
PORT = 2100
RETRY_S = 15.0          # so oft wird nachgesehen, ob der Bereich frei geworden ist


def _creds():
    try:
        return json.loads(CRED_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def paired(host):
    c = _creds().get(host) or {}
    return bool(c.get("user") and c.get("key"))


async def pair(session, host):
    """Schlüssel bei der Bridge holen (vorher den Knopf an der Bridge drücken) → (geklappt?, Text für die Seite)."""
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,80}", host or ""):
        return False, "IP-Adresse der Bridge fehlt oder ist ungültig"
    try:
        async with session.post("https://%s/api" % host, json={"devicetype": "party_jukebox#addon", "generateclientkey": True},
                                ssl=False, timeout=6) as r:
            d = await r.json(content_type=None)
    except Exception as e:
        return False, "Bridge nicht erreichbar (%s)" % type(e).__name__
    one = d[0] if isinstance(d, list) and d else {}
    ok = one.get("success") or {}
    if ok.get("username") and ok.get("clientkey"):
        c = _creds()
        c[host] = {"user": ok["username"], "key": ok["clientkey"]}
        tmp = CRED_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(c), encoding="utf-8")
        tmp.replace(CRED_FILE)
        log.info("Hue: mit der Bridge %s gekoppelt", host)
        return True, "Gekoppelt"
    if (one.get("error") or {}).get("type") == 101:
        return False, "Bitte erst den runden Knopf an der Bridge drücken und dann innerhalb von 30 Sekunden noch einmal koppeln"
    return False, "Bridge hat abgelehnt: %s" % str((one.get("error") or {}).get("description") or "unbekannt")[:80]


def message(config_id, channels, colors, seq):
    """Ein Bild für die Bridge. channels = Kanal-Nummern in Reihenfolge, colors = gleich viele (r, g, b) mit 0..255."""
    out = bytearray(b"HueStream" + bytes([2, 0, seq & 255, 0, 0, 0, 0]) + config_id.encode("ascii"))
    for ch, (r, g, b) in zip(channels, colors):
        out.append(ch & 255)
        for v in (r, g, b):
            v = max(0, min(255, int(v)))
            out += bytes([v, v])                 # 8 Bit → 16 Bit (0xAB → 0xABAB)
    return bytes(out)


def stretch(colors, n):
    """Bild mit wenigen Segmenten weich auf n Kanäle verteilen (oder zusammenfassen)."""
    m = len(colors)
    if m == n:
        return list(colors)
    out = []
    for i in range(n):
        x = (i + 0.5) * m / n - 0.5
        a = max(0, min(m - 1, int(x // 1)))
        b = min(m - 1, a + 1)
        f = max(0.0, min(1.0, x - a))
        out.append(tuple(colors[a][k] + (colors[b][k] - colors[a][k]) * f for k in range(3)))
    return out


class HueStream:
    def __init__(self, session, host, area, tag="Hue", ha=None, pause_entity=""):
        self.session, self.host, self.area, self.tag = session, host, str(area or "").strip(), tag
        # Vorrang fürs Takt-Licht: Dieser Schalter in Home Assistant (z. B. „Licht-Sync“ der Sync Box) wird ausgeschaltet,
        # solange die Jukebox sendet, und danach wieder eingeschaltet – aber nur, wenn die Jukebox ihn selbst ausgeschaltet hat.
        self.ha, self.pause_entity, self.paused = ha, str(pause_entity or "").strip(), False
        self.proc, self.config_id, self.channels, self.seq = None, "", [], 0
        self.xy = []                                 # je Kanal die Position im Bereich: x −1 links … 1 rechts, y −1 hinten … 1 vorne (Fernseher)
        self.want, self.busy, self.tried, self.why = False, False, 0.0, ""

    # ------------------------------------------------------------------ Bridge-Schnittstelle
    async def _api(self, method, path, body=None):
        c = _creds().get(self.host) or {}
        async with self.session.request(method, "https://%s%s" % (self.host, path), json=body, ssl=False, timeout=6,
                                        headers={"hue-application-key": c.get("user", "")}) as r:
            return r.status, dict(r.headers), await r.json(content_type=None)

    def _note(self, why):
        if why != self.why:                          # jede Ursache nur einmal ins Protokoll
            self.why = why
            log.info("%s: %s", self.tag, why)

    async def start(self):
        """Senden beginnen. False = geht gerade nicht (Grund steht im Protokoll); es wird später von selbst wieder versucht."""
        self.want, self.tried = True, time.monotonic()
        if self.proc or self.busy:
            return bool(self.proc)
        self.busy = True
        try:
            c = _creds().get(self.host) or {}
            if not (c.get("user") and c.get("key")):
                self._note("noch nicht mit der Bridge %s gekoppelt (Licht-Seite → „Mit Hue Bridge koppeln“)" % self.host)
                return False
            st, hd, _ = await self._api("GET", "/auth/v1")
            app_id = hd.get("hue-application-id") or hd.get("Hue-Application-Id") or ""
            st, _, d = await self._api("GET", "/clip/v2/resource/entertainment_configuration")
            areas = (d or {}).get("data") or []
            hit = [a for a in areas if str((a.get("metadata") or {}).get("name") or a.get("name") or "").strip().lower() == self.area.lower()]
            if not hit and not self.area and len(areas) == 1:
                hit = areas
            if not hit or not app_id:
                self._note("Entertainment-Bereich „%s“ nicht gefunden (vorhanden: %s)" % (
                    self.area, ", ".join(str((a.get("metadata") or {}).get("name") or "?") for a in areas) or "keiner"))
                return False
            a = hit[0]
            if a.get("status") == "active" and self.pause_entity and self.ha:
                await self.ha("homeassistant", "turn_off", {"entity_id": self.pause_entity})
                self.paused = True
                log.info("%s: %s angehalten – das Takt-Licht hat Vorrang", self.tag, self.pause_entity)
                for _ in range(8):                   # warten, bis die Bridge den Bereich als frei meldet
                    await asyncio.sleep(0.7)
                    st, _, d = await self._api("GET", "/clip/v2/resource/entertainment_configuration/" + str(a.get("id")))
                    a = (((d or {}).get("data") or [a])[0])
                    if a.get("status") != "active":
                        break
            if a.get("status") == "active":
                self._note("Bereich „%s“ wird gerade von einem anderen Gerät benutzt (z. B. Sync Box) – warte, bis er frei ist" % self.area)
                return False
            # Kanäle von links nach rechts (dann von vorn nach hinten) – so läuft eine Welle auch im Raum von links nach rechts
            chans = sorted(a.get("channels") or [], key=lambda ch: ((ch.get("position") or {}).get("x", 0), (ch.get("position") or {}).get("y", 0)))
            self.channels = [int(ch.get("channel_id", i)) for i, ch in enumerate(chans)][:20]
            self.xy = [tuple(max(-1.0, min(1.0, float((ch.get("position") or {}).get(k) or 0))) for k in "xy") for ch in chans][:20]
            self.config_id = str(a.get("id") or "")
            if not self.channels or len(self.config_id) != 36:
                self._note("Bereich „%s“ hat keine Lampen" % self.area)
                return False
            st, _, d = await self._api("PUT", "/clip/v2/resource/entertainment_configuration/" + self.config_id, {"action": "start"})
            if st != 200:
                self._note("Bridge lässt das Senden nicht starten (Antwort %s)" % st)
                return False
            self.proc = await asyncio.create_subprocess_exec(
                "openssl", "s_client", "-dtls1_2", "-quiet", "-cipher", "PSK-AES128-GCM-SHA256", "-psk_identity", app_id,
                "-psk", c["key"], "-connect", "%s:%d" % (self.host, PORT),
                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
            await asyncio.sleep(0.8)                 # Zeit für den verschlüsselten Verbindungsaufbau
            if self.proc.returncode is not None:
                self.proc = None
                self._note("verschlüsselte Verbindung zur Bridge kam nicht zustande")
                await self._stop_api()
                return False
            self.why = ""
            log.info("%s: sende an Bereich „%s“ (%d Lampen-Kanäle)", self.tag, self.area or "?", len(self.channels))
            return True
        except FileNotFoundError:
            self._note("das Hilfsprogramm „openssl“ fehlt im Add-on")
            return False
        except Exception as e:
            self._note("Start fehlgeschlagen – %s" % type(e).__name__)
            return False
        finally:
            self.busy = False

    async def _stop_api(self):
        try:
            if self.config_id:
                await self._api("PUT", "/clip/v2/resource/entertainment_configuration/" + self.config_id, {"action": "stop"})
        except Exception:
            pass

    async def stop(self):
        self.want = False
        p, self.proc = self.proc, None
        if p:
            try:
                p.stdin.close()
                p.terminate()
            except Exception:
                pass
            await self._stop_api()
            log.info("%s: Senden beendet, Lampen wieder wie vorher", self.tag)
        if self.paused and self.ha:                  # was wir angehalten haben, läuft jetzt wieder
            self.paused = False
            try:
                await asyncio.sleep(0.5)
                await self.ha("homeassistant", "turn_on", {"entity_id": self.pause_entity})
                log.info("%s: %s läuft wieder", self.tag, self.pause_entity)
            except Exception as e:
                log.info("%s: %s nicht wieder eingeschaltet – %s", self.tag, self.pause_entity, e)

    def send(self, colors):
        """Ein Bild schicken (blockiert nie). Steht die Verbindung nicht, wird ab und zu ein neuer Versuch gestartet."""
        p = self.proc
        if p is None or p.returncode is not None:
            if p is not None:                        # Helfer ist ausgestiegen (z. B. hat ein anderes Gerät den Bereich übernommen)
                self.proc = None
                self._note("Verbindung zur Bridge beendet – neuer Versuch folgt")
            if self.want and not self.busy and time.monotonic() - self.tried > RETRY_S:
                asyncio.ensure_future(self.start())
            return
        try:
            if p.stdin.transport.get_write_buffer_size() > 4096:     # Helfer kommt nicht nach → Bild auslassen statt stauen
                return
            self.seq += 1
            p.stdin.write(message(self.config_id, self.channels, stretch(colors, len(self.channels)), self.seq))
        except Exception:
            self.proc = None
