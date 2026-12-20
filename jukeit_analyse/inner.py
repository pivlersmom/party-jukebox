# Läuft IM Music-Assistant-Container (wird vom Helfer dort gestartet). Liest nur – an den Daten von Music Assistant wird
# nichts geändert. Einzige Ausnahme: eine kurzlebige Kopie der Analyse-Datei unter /tmp (siehe wal_copy).
# Aufruf: python3 -c <dieser Text> <ab welcher Zeilen-ID> <höchstens so viele Zeilen> [zuletzt gesehenes Format]
# Gibt je Analyse-Zeile eine verkleinerte JSON-Zeile aus, am Ende eine Zeile {"done": …}.
import atexit, base64, json, os, shutil, sqlite3, struct, sys, tempfile

last, limit = int(sys.argv[1]), int(sys.argv[2])
seen_fmt = sys.argv[3] if len(sys.argv) > 3 else ""
TABLE = "audio_analysis"
SCALARS = ("duration", "bpm", "beats_per_bar", "key", "mode", "energy", "danceability", "valence", "arousal", "speechiness",
           "instrumentalness", "acousticness", "brightness", "harmonic_complexity", "roughness", "rhythmic_regularity",
           "loudness_integrated", "loudness_range", "true_peak")


def curve(v):
    """Kurve 0..1 (1800 Punkte) → 1 Byte je Punkt, als Text verpackt. Spart gut 90 % Platz."""
    if not isinstance(v, list) or not v:
        return None
    try:
        return base64.b64encode(bytes(max(0, min(255, int(float(x) * 255 + 0.5))) for x in v)).decode()
    except (TypeError, ValueError):
        return None


def times(v):
    if not isinstance(v, list) or not v:
        return None
    try:
        return [round(float(x), 3) for x in v]
    except (TypeError, ValueError):
        return None


SIG = "/tmp/jukeit_analyse_wal.sig"   # Merkzettel: welchen Stand des Zwischenspeichers haben wir schon gelesen?


def wal_copy(p, notes):
    """Lernkarte: Music Assistant schreibt neue Analysen zuerst in einen Zwischenspeicher (Datei „…db-wal“) und überträgt
    sie erst später in die Hauptdatei – bei wenigen neuen Titeln oft erst nach Stunden. Das „immutable“-Öffnen sieht den
    Zwischenspeicher nicht, also fehlen genau die Titel von eben. Darum: Hauptdatei und Zwischenspeicher nach /tmp
    kopieren und die KOPIE normal öffnen – SQLite fügt dort beides zusammen. Kopiert wird nur, wenn sich der
    Zwischenspeicher seit dem letzten Lauf geändert hat. Die Kopie wird am Ende wieder gelöscht."""
    wal = p + "-wal"
    try:
        st = os.stat(wal)
        if st.st_size <= 0:
            return None
        sig = "%d:%d" % (st.st_size, st.st_mtime_ns)
        try:
            if open(SIG).read().strip() == sig:
                return None   # nichts Neues im Zwischenspeicher
        except OSError:
            pass
        need = os.path.getsize(p) + st.st_size
        if shutil.disk_usage("/tmp").free < need * 2:
            notes.append("zu wenig Platz in /tmp für die Kopie (%d MB nötig)" % (need // 1048576))
            return None
        tmp = tempfile.mkdtemp(prefix="jukeit_analyse_")
        atexit.register(shutil.rmtree, tmp, True)
        q = os.path.join(tmp, "a.db")
        shutil.copyfile(wal, q + "-wal")   # Zwischenspeicher zuerst: was danach dazukommt, steht höchstens in der Hauptdatei doppelt
        shutil.copyfile(p, q)
        con = sqlite3.connect(q, timeout=5)
        rows = con.execute("SELECT count(*) FROM %s" % TABLE).fetchone()[0]
        if not rows:
            con.close()
            return None
        atexit.register(lambda: open(SIG, "w").write(sig))
        return "%s (Kopie mit Zwischenspeicher %d MB, %d Zeilen, %d MB)" % (p, st.st_size // 1048576, rows, os.path.getsize(p) // 1048576), con
    except (OSError, sqlite3.Error) as e:
        notes.append("%s (Kopie mit Zwischenspeicher): %s" % (p, e))
        return None


def find_db():
    """Neuere Versionen: eigene Datei audio_analysis.db – ältere: Tabelle in library.db.
    Lernkarte: Music Assistant sperrt seine Datenbank für alle anderen (locking_mode=exclusive). Ein normales Öffnen
    wartet dann nur und scheitert. Darum zuerst kurz normal versuchen und sonst „immutable“ öffnen: SQLite liest die
    Datei dann, ohne Sperren zu beachten. Dabei fehlen höchstens die allerneuesten Einträge, die Music Assistant noch
    nicht in die Hauptdatei übertragen hat – die kommen beim nächsten Lauf."""
    notes = []
    for name in ("audio_analysis.db", "library.db"):
        for base in ("/data", os.path.expanduser("~/.musicassistant")):
            p = os.path.join(base, name)
            if not os.path.exists(p):
                continue
            for how, uri, wait in (("normal", "file:%s?mode=ro", 1.5), ("ohne Sperre", "file:%s?mode=ro&immutable=1", 5)):
                try:
                    con = sqlite3.connect(uri % p, uri=True, timeout=wait)
                    if not con.execute("SELECT count(*) FROM sqlite_master WHERE type='table' AND name=?", (TABLE,)).fetchone()[0]:
                        notes.append("%s: keine Tabelle %s" % (p, TABLE))
                        con.close()
                        break
                    rows = con.execute("SELECT count(*) FROM %s" % TABLE).fetchone()[0]
                    if rows:
                        return "%s (%s, %d Zeilen, %d MB)" % (p, how, rows, os.path.getsize(p) // 1048576), con, notes
                    notes.append("%s: Tabelle leer" % p)
                    con.close()
                    break
                except sqlite3.Error as e:
                    notes.append("%s (%s): %s" % (p, how, e))
                    if how == "normal":
                        got = wal_copy(p, notes)
                        if got:
                            return got[0], got[1], notes
    if not notes:
        notes.append("keine Datenbank-Datei gefunden in /data: %s" % ", ".join(sorted(os.listdir("/data"))[:30]) if os.path.isdir("/data") else "/data fehlt")
    return None, None, notes


path, con, notes = find_db()
if con is None:
    print(json.dumps({"done": True, "error": "keine lesbare Analyse-Tabelle – " + " | ".join(notes), "last": last, "more": False}))
    sys.exit(0)
# Lernkarte: zwei Formate
# Bis Music Assistant 2.10 stand jede Analyse als ein JSON-Text in der Spalte analysis_data. Ab 2.11 ist sie „gepackt“:
# Spalte header = JSON mit den Einzelwerten und einem Verzeichnis der Kurven, Spalte payload = alle Kurven als rohe
# Zahlen hintereinander. Beim Umzug haben die Zeilen neue Nummern bekommen – darum einmal von vorn lesen.
cols = {r[1] for r in con.execute("PRAGMA table_info(%s)" % TABLE)}
fmt = "json" if "analysis_data" in cols else "packed" if {"header", "payload"} <= cols else ""
if not fmt:
    print(json.dumps({"done": True, "error": "unbekannter Aufbau der Analyse-Tabelle (Spalten: %s)" % ", ".join(sorted(cols)), "last": last, "more": False}))
    sys.exit(0)
reset = bool(seen_fmt != fmt and last > 0)
if reset:
    last = 0
n = 0
start = last


def unpack(header, payload):
    """Gepackte Zeile → dasselbe Wörterbuch wie früher das JSON. Kurven: „f16“ = halbe Genauigkeit (2 Bytes je Zahl),
    „f32“ = einfache (4 Bytes), beide Little-Endian."""
    d = json.loads(header)
    payload = bytes(payload or b"")
    for name, tag, off, size in d.pop("arrays", None) or []:
        width, code = (2, "e") if tag == "f16" else (4, "f")
        if not isinstance(off, int) or not isinstance(size, int) or off < 0 or size < 0 or off + size > len(payload):
            continue
        d[name] = list(struct.unpack("<%d%s" % (size // width, code), payload[off:off + size // width * width]))
    return d


def rows():
    """Zeilen liefern; schreibt Music Assistant gerade dazwischen, kann eine Seite unlesbar sein – dann hier aufhören,
    der Helfer macht ab der letzten guten Zeile weiter."""
    what = "CAST(analysis_data AS BLOB), NULL" if fmt == "json" else "header, payload"
    cur = con.execute("SELECT id, media_type, item_id, provider, aa_provider_domain, %s FROM %s "
                      "WHERE id > ? ORDER BY id LIMIT ?" % (what, TABLE), (last, limit))
    while True:
        try:
            row = cur.fetchone()
        except sqlite3.Error as e:
            notes.append("Lesefehler nach Zeile %d: %s" % (last, e))
            return
        if row is None:
            return
        yield row


for rid, media_type, item_id, provider, aa, raw, payload in rows():
    last, n = rid, n + 1
    try:
        d = json.loads(raw) if fmt == "json" else unpack(raw, payload)
    except (TypeError, ValueError, struct.error):
        continue
    if not isinstance(d, dict):
        continue
    x = d.get("extra_data") if isinstance(d.get("extra_data"), dict) else {}
    bands = x.get("band_rms") if isinstance(x.get("band_rms"), dict) else {}
    out = {k: d[k] for k in SCALARS if d.get(k) is not None}
    for k, v in (("beats", times(d.get("beats"))), ("downbeats", times(d.get("downbeats"))),
                 ("wave", curve(d.get("rms_energy"))),
                 ("vocal", curve(d.get("vocal_activity") or x.get("vocal_activity"))),
                 ("low", curve(d.get("band_rms_low") or bands.get("low"))),
                 ("low_mid", curve(d.get("band_rms_low_mid") or bands.get("low_mid"))),
                 ("mid", curve(d.get("band_rms_mid") or bands.get("mid"))),
                 ("high", curve(d.get("band_rms_high") or bands.get("high")))):
        if v:
            out[k] = v
    if out:
        print(json.dumps({"id": rid, "t": media_type, "i": item_id, "p": provider, "a": aa, "d": out}, separators=(",", ":")))
try:
    total = con.execute("SELECT max(id) FROM %s" % TABLE).fetchone()[0] or 0
except sqlite3.Error:
    total = last
broken = any(x.startswith("Lesefehler") for x in notes)
out = {"done": True, "last": last, "more": last < total and (n >= limit or (broken and last > start)), "db": path, "max": total, "notes": notes, "fmt": fmt, "reset": reset}
if broken and last == start:
    out["error"] = "Datenbank gerade nicht lesbar – " + " | ".join(notes)
print(json.dumps(out))
