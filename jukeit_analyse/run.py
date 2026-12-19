"""
JUKEIT Klang-Analyse – der kleine Helfer mit den großen Rechten.

Warum es ihn gibt: Music Assistant hat zu jedem Titel eine Klang-Analyse gespeichert (Schläge, Taktanfänge,
Gesangs-Kurve, Bass-/Mitten-/Höhen-Kurven, Stimmungs-Werte), gibt davon über seine Schnittstelle aber nur Tempo,
Tonart und Energie heraus. Die Feindaten liegen im privaten Ordner des Music-Assistant-Add-ons – andere Add-ons
kommen dort nicht hin.
Dieser Helfer darf über Docker in den Music-Assistant-Container hineinlesen. Das ist ein mächtiges Recht
(wer Docker steuert, steuert den Server). Darum ist er so gebaut:
  - kein Webserver, kein Port, nichts, was man von außen ansprechen könnte
  - läuft nur kurz: neue Analyse-Zeilen holen, verkleinert ablegen, beenden
  - liest in Music Assistant nur, schreibt dort nichts
  - schreibt nur in seinen Ausgabe-Ordner unter /share
JUKEIT liest später nur die abgelegte Datei und braucht selbst keine Sonderrechte.

Ablage: <out_dir>/analyse.db (SQLite)
  Tabelle tracks(provider, item_id, data, updated)  – data = JSON, alle Analyse-Bausteine eines Titels zusammengeführt
  Tabelle meta(key, value)                           – u. a. bis zu welcher Zeile schon geholt wurde
Kurven (wave, vocal, low, low_mid, mid, high): 1800 Punkte über die Titellänge, je Punkt 1 Byte (0..255), base64.
"""
import http.client
import json
import os
import socket
import sqlite3
import struct
import sys
import time

SOCK = "/run/docker.sock"
BATCH = 1500                      # so viele Analyse-Zeilen je Durchgang
OPT = {}
try:
    OPT = json.load(open("/data/options.json", encoding="utf-8"))
except (OSError, ValueError):
    pass
OUT = str(OPT.get("out_dir") or "/share/ma_analyse").rstrip("/")
WANT = str(OPT.get("ma_container") or "music_assistant").lower()
INNER = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "inner.py"), encoding="utf-8").read()


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class Docker(http.client.HTTPConnection):
    """HTTP über die Docker-Steckdose (Unix-Socket) statt über das Netz."""

    def __init__(self, timeout=600):
        super().__init__("localhost", timeout=timeout)

    def connect(self):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect(SOCK)
        self.sock = s


def call(method, path, body=None):
    c = Docker()
    c.request(method, path, body=None if body is None else json.dumps(body), headers={"Content-Type": "application/json", "Host": "docker"})
    r = c.getresponse()
    data = r.read()
    c.close()
    if r.status >= 400:
        raise RuntimeError("Docker %s %s → %s %s" % (method, path, r.status, data[:200].decode("utf-8", "replace")))
    return json.loads(data) if data else None


def run_inside(container, args):
    """Im Container ein kurzes Lese-Programm starten und dessen Ausgabe zeilenweise liefern."""
    last_err = None
    for py in ("python3", "python"):
        ex = call("POST", "/containers/%s/exec" % container, {"AttachStdout": True, "AttachStderr": True, "Tty": False, "Cmd": [py, "-c", INNER] + [str(a) for a in args]})
        c = Docker()
        c.request("POST", "/exec/%s/start" % ex["Id"], body=json.dumps({"Detach": False, "Tty": False}), headers={"Content-Type": "application/json", "Host": "docker"})
        r = c.getresponse()
        if r.status >= 400:
            last_err = "start → %s" % r.status
            c.close()
            continue
        buf, err, got = b"", b"", False
        # Docker mischt Ausgabe und Fehlerausgabe in einen Strom: je Stück 8 Byte Kopf (Kanal, Länge), dann die Daten
        while True:
            head = r.read(8)
            if len(head) < 8:
                break
            kind, size = head[0], struct.unpack(">I", head[4:])[0]
            chunk = r.read(size)
            if kind == 2:
                err += chunk
                continue
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                if line.strip():
                    got = True
                    yield line
        c.close()
        if got:
            return
        last_err = err[-300:].decode("utf-8", "replace")
    raise RuntimeError("Lese-Programm im Container lief nicht: %s" % last_err)


def main():
    if not os.path.exists(SOCK):
        log("Kein Zugriff auf Docker. Bitte in Home Assistant bei diesem Add-on den Schutzmodus ausschalten und neu starten.")
        return 1
    try:
        cons = call("GET", "/containers/json")
    except Exception as e:
        log("Docker antwortet nicht:", e)
        return 1
    ma = next((c for c in cons if any(WANT in n.lower() for n in c.get("Names") or [])), None)
    if not ma:
        log("Music-Assistant-Container nicht gefunden (gesucht: „%s“). Laufende Container: %s" % (WANT, ", ".join(sorted(n.strip("/") for c in cons for n in c.get("Names") or []))[:600]))
        return 1
    name = (ma.get("Names") or ["?"])[0].strip("/")
    os.makedirs(OUT, exist_ok=True)
    db = sqlite3.connect(os.path.join(OUT, "analyse.db"))
    db.execute("CREATE TABLE IF NOT EXISTS tracks(provider TEXT NOT NULL, item_id TEXT NOT NULL, data TEXT NOT NULL, updated INTEGER, PRIMARY KEY(provider, item_id))")
    db.execute("CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT)")
    get = lambda k, d=None: (db.execute("SELECT value FROM meta WHERE key=?", (k,)).fetchone() or [d])[0]
    put = lambda k, v: db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)", (k, str(v)))
    last = 0 if OPT.get("full") else int(get("last_id", 0) or 0)
    # einmal pro Woche alles neu holen: Music Assistant überschreibt Zeilen, wenn es einen Titel neu analysiert
    if time.time() - float(get("last_full", 0) or 0) > 7 * 86400:
        last = 0
    full = last == 0
    log("Lese aus %s ab Zeile %d%s → %s/analyse.db" % (name, last, " (alles)" if full else "", OUT))
    rows = tracks = 0
    t0 = time.time()
    while True:
        info = None
        for line in run_inside(ma["Id"], [last, BATCH, get("fmt", "") or ""]):
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if o.get("done"):
                info = o
                continue
            if o.get("t") not in (None, "track"):
                continue
            rows += 1
            old = db.execute("SELECT data FROM tracks WHERE provider=? AND item_id=?", (o["p"], o["i"])).fetchone()
            data = json.loads(old[0]) if old else {}
            data.update(o["d"])                                      # Bausteine zusammenführen (Smart Fades + Sonic Analysis + Loudness)
            data.setdefault("src", [])
            if o["a"] not in data["src"]:
                data["src"].append(o["a"])
            db.execute("INSERT OR REPLACE INTO tracks(provider, item_id, data, updated) VALUES(?, ?, ?, ?)",
                       (o["p"], o["i"], json.dumps(data, separators=(",", ":")), int(time.time())))
            tracks += 0 if old else 1
        db.commit()
        if not info:
            log("Keine Antwort aus dem Container – Abbruch.")
            return 1
        if info.get("error"):
            log("Music Assistant:", info["error"])
            return 1
        for note in info.get("notes") or []:
            log("Hinweis:", note)
        if info.get("reset"):
            log("Music Assistant speichert die Analyse in einem neuen Format – lese einmal alles neu.")
            full = True
        if info.get("fmt"):
            put("fmt", info["fmt"])
        last = int(info.get("last") or last)
        put("last_id", last)
        put("source_db", info.get("db") or "")
        db.commit()
        if not info.get("more"):
            break
    if full:
        put("last_full", time.time())
    put("last_run", int(time.time()))
    total = db.execute("SELECT count(*) FROM tracks").fetchone()[0]
    db.commit()
    db.close()
    log("Fertig in %.0f s: %d Analyse-Zeilen gelesen, %d neue Titel, %d Titel insgesamt (Quelle: %s)." % (time.time() - t0, rows, tracks, total, info.get("db")))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:                                           # nie hängen bleiben: Fehler melden und beenden
        log("Fehler:", e)
        sys.exit(1)
