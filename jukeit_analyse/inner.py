# Läuft IM Music-Assistant-Container (wird vom Helfer dort gestartet). Liest nur – schreibt nichts.
# Aufruf: python3 -c <dieser Text> <ab welcher Zeilen-ID> <höchstens so viele Zeilen>
# Gibt je Analyse-Zeile eine verkleinerte JSON-Zeile aus, am Ende eine Zeile {"done": …}.
import base64, json, os, sqlite3, sys

last, limit = int(sys.argv[1]), int(sys.argv[2])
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
    if not notes:
        notes.append("keine Datenbank-Datei gefunden in /data: %s" % ", ".join(sorted(os.listdir("/data"))[:30]) if os.path.isdir("/data") else "/data fehlt")
    return None, None, notes


path, con, notes = find_db()
if con is None:
    print(json.dumps({"done": True, "error": "keine lesbare Analyse-Tabelle – " + " | ".join(notes), "last": last, "more": False}))
    sys.exit(0)
n = 0
start = last


def rows():
    """Zeilen liefern; schreibt Music Assistant gerade dazwischen, kann eine Seite unlesbar sein – dann hier aufhören,
    der Helfer macht ab der letzten guten Zeile weiter."""
    cur = con.execute("SELECT id, media_type, item_id, provider, aa_provider_domain, CAST(analysis_data AS BLOB) FROM %s "
                      "WHERE id > ? ORDER BY id LIMIT ?" % TABLE, (last, limit))
    while True:
        try:
            row = cur.fetchone()
        except sqlite3.Error as e:
            notes.append("Lesefehler nach Zeile %d: %s" % (last, e))
            return
        if row is None:
            return
        yield row


for rid, media_type, item_id, provider, aa, raw in rows():
    last, n = rid, n + 1
    try:
        d = json.loads(raw)
    except (TypeError, ValueError):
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
out = {"done": True, "last": last, "more": last < total and (n >= limit or (broken and last > start)), "db": path, "max": total, "notes": notes}
if broken and last == start:
    out["error"] = "Datenbank gerade nicht lesbar – " + " | ".join(notes)
print(json.dumps(out))
