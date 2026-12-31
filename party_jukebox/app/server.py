"""JUKEIT – Webserver für das Home-Assistant-Add-on.

Liefert Jukebox, Party-Seite und TV-Anzeige aus (Port 8099) und vermittelt zu
Home Assistant und Music Assistant, damit im Browser keine Tokens nötig sind:

  /api/websocket, /api/*  -> Home Assistant Core (Supervisor-Token wird hier eingesetzt)
  /ma/ws                  -> Music Assistant (Token aus den Add-on-Optionen, wenn der Browser "addon" schickt;
                             Gäste der Party-Seite melden sich weiter mit Join-Code + Gast-Token an)
  /ma/imageproxy          -> Bilder aus Music Assistant
  /party/*                -> Party-Logik (Teilnehmer, Wünsche, Vordrängeln, Abstimmung, Nachschub)
  /config.js              -> Einstellungen für die Seiten
"""
import asyncio
import datetime
import hashlib
import ipaddress
import hmac
import json
import secrets
import socket
from urllib.parse import parse_qs, quote, unquote_plus, urlparse
import logging
import os
import re
import time
from pathlib import Path

import aiohttp
from aiohttp import web, WSMsgType

import gamelight

log = logging.getLogger("party-jukebox")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

OPTIONS_FILE = Path("/data/options.json")
STATE_FILE = Path("/data/party.json")
WWW = Path(__file__).parent / "www"
def _sup_token():
    """Supervisor-Token: Umgebung, sonst s6-Container-Umgebung (CMD läuft unter s6 ohne with-contenv)."""
    t = os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HASSIO_TOKEN") or ""
    if not t:
        for f in ("/run/s6/container_environment/SUPERVISOR_TOKEN", "/var/run/s6/container_environment/SUPERVISOR_TOKEN"):
            try:
                t = Path(f).read_text().strip()
                if t:
                    break
            except Exception:
                pass
    return t


SUP_TOKEN = _sup_token()
HA_HTTP = "http://supervisor/core/api"
PORT = 8099

DEFAULT_DRINKS = ["Bier|🍺|ein Bier", "Weizen|🌾|ein Weizen", "Radler|🍋|ein Radler", "Wein|🍷|einen Wein", "Sekt|🥂|einen Sekt",
                  "Cocktail|🍹|einen Cocktail", "Schnaps|🥃|einen Schnaps", "Cola|🥤|eine Cola", "Wasser|💧|ein Wasser", "Kaffee|☕|einen Kaffee"]


def load_options():
    try:
        return json.loads(OPTIONS_FILE.read_text())
    except Exception:  # lokal ohne Supervisor testen
        return {}


OPT = load_options()

# Lernkarte: Geführter erster Start
# Wer das Add-on neu installiert, muss nichts in der Konfiguration eintragen: die Seite setup.html fragt Token,
# Lautsprecher und Namen ab. Das landet in /data/setup.json und füllt hier nur die Optionen, die in der
# Add-on-Konfiguration LEER sind. Was dort eingetragen ist, gilt weiter und wird nie überschrieben.
SETUP_FILE = STATE_FILE.with_name("setup.json")
SETUP_KEYS = ("ma_url", "ma_token", "party_player")


def load_setup():
    try:
        d = json.loads(SETUP_FILE.read_text())
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


SETUP = load_setup()
SETUP_LOCKED = [k for k in SETUP_KEYS if str(OPT.get(k) or "").strip()]   # steht in der Add-on-Konfiguration
for _k in SETUP_KEYS:
    if _k not in SETUP_LOCKED and str(SETUP.get(_k) or "").strip():
        OPT[_k] = SETUP[_k]


def save_setup():
    try:
        SETUP_FILE.write_text(json.dumps(SETUP))
        os.chmod(SETUP_FILE, 0o600)   # enthält den Token: nur das Add-on selbst darf lesen
    except Exception as e:
        log.warning("Einrichtung nicht gespeichert: %s", e)

# Einstellungen, die in der Jukebox geändert werden (überschreiben die Add-on-Optionen)
SETTINGS_FILE = STATE_FILE.with_name("settings.json")


def load_settings():
    try:
        d = json.loads(SETTINGS_FILE.read_text())
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


SETTINGS = load_settings()

# ---------------------------------------------------------------- Einrichtung in der Jukebox
# Lernkarte: Früher standen diese Dinge nur in der Add-on-Konfiguration von Home Assistant (Namen von Hand eintippen).
# Jetzt stellt man sie in der Jukebox unter ⚙ → Einrichtung ein, mit Auswahl-Listen. Regel: Was in der Jukebox
# gespeichert ist, gilt. Die Add-on-Konfiguration ist nur noch der Startwert, solange dort nichts gespeichert wurde.
# Gespeichert wird in SETTINGS["opt"]; beim Start und beim Speichern landen die Werte in OPT – der Rest des Programms
# liest wie bisher aus OPT und merkt von der Umstellung nichts.
UI_OPT = {"party_player": "text", "notify_service": "notify", "drinks": "lines", "tv_app_package": "link",
          "tv_start_entity": ("remote", "media_player"), "tv_power_entity": ("media_player",),
          "script_wish": ("script",), "script_boost": ("script",), "script_drink": ("script",),
          "script_party_on": ("script",), "script_party_off": ("script",),
          # Licht (Seite „Lampen einstellen“ → „Weitere Licht-Geräte“). Die Gruppe hinter dem „@“ sagt, was nach dem
          # Speichern neu gestartet wird, damit die Änderung ohne Add-on-Neustart gilt.
          "dmx_host": "host@dmx", "dmx_universe": "int:0:32767@dmx", "dmx_channels": "free@dmx", "dmx_player": "text@dmx",
          "dmx_effect": "choice:beat|smooth|color@dmx", "dmx_delay_ms": "int:-2000:5000@dmx", "dmx_fixtures": "lines@dmx",
          "dmx_drop_seconds": "int:1:60@dmx", "dmx_drop_build": "int:2:60@dmx", "dmx_drop_sensitivity": "int:1:10@dmx",
          "dmx_drop_cooldown": "int:5:900@dmx", "dmx_strobe_value": "int:0:255@dmx",
          "wled_host": "host@wled", "wled_port": "int:1:65535@wled", "wled_player": "text@wled",
          "wled_gain_db": "int:-20:30@wled", "wled_delay_ms": "int:-2000:5000@wled",
          "ha_lights": "free@hal", "ha_lights_player": "text@hal", "ha_lights_ms": "int:200:5000@hal",
          "light_switch": ("input_boolean", "switch", "light"),
          "govee_profile": "choice:auto|standard|elektro|party|pop|rock|hiphop|ruhig@govee",
          "govee_strobe_seconds": "int:1:30@govee", "govee_strobe_early_ms": "int:-5000:8000@govee"}
UI_OPT_LIGHT = [k for k in UI_OPT if k.startswith(("dmx_", "wled_", "ha_lights", "light_switch", "govee_"))]


def ui_opt_kind(key):
    """→ (Art, Neustart-Gruppe). Art ist ein Text wie „int:0:255“ oder ein Tupel erlaubter Entitäts-Arten."""
    k = UI_OPT[key]
    if isinstance(k, tuple):
        return k, ("switch" if key == "light_switch" else "")
    kind, _, group = k.partition("@")
    return kind, group


def ui_opt_clean(key, val):
    """Wert aus der Jukebox prüfen → bereinigter Wert; ValueError, wenn er nicht passt."""
    kind = ui_opt_kind(key)[0]
    if isinstance(kind, str) and kind.startswith("int:"):
        if val in (None, ""):
            return None                                # leer = Standardwert des Programms
        lo, hi = (int(x) for x in kind.split(":")[1:])
        try:
            n = int(float(val))
        except (TypeError, ValueError):
            raise ValueError(key)
        if not lo <= n <= hi:
            raise ValueError("%s (erlaubt %d bis %d)" % (key, lo, hi))
        return n
    if isinstance(kind, str) and kind.startswith("choice:"):
        val = str(val or "").strip()
        if val and val not in kind[7:].split("|"):
            raise ValueError(key)
        return val or None
    if kind == "host":
        val = str(val or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9.\-:, ]{0,200}", val):
            raise ValueError(key + " (nur Adressen, mit Komma getrennt)")
        return val
    if kind == "free":
        return re.sub(r"[\r\n]+", " ", str(val or "")).strip()[:600]
    if kind == "lines":
        if not isinstance(val, list):
            val = str(val or "").split("\n")
        return [re.sub(r"\s+", " ", str(x)).strip()[:80] for x in val if str(x).strip()][:30]
    if kind == "notify":
        items = val if isinstance(val, list) else str(val or "").split(",")
        out = [str(x).strip() for x in items if str(x).strip()][:8]
        if any(not re.fullmatch(r"notify\.[a-z0-9_]{1,80}", x) for x in out):
            raise ValueError("Benachrichtigung")
        return ", ".join(out)
    val = str(val or "").strip()
    if kind == "text":
        return val[:120]
    if kind == "link":
        if not re.fullmatch(r"[A-Za-z0-9._:/\-?=&#%]{0,200}", val):
            raise ValueError("App-Paket")
        return val
    if val and (not re.fullmatch(r"[a-z_]+\.[a-z0-9_]{1,120}", val) or val.split(".")[0] not in kind):
        raise ValueError(key)
    return val


for _k, _v in (SETTINGS.get("opt") or {}).items() if isinstance(SETTINGS.get("opt"), dict) else []:
    if _k in UI_OPT:
        OPT[_k] = _v


def config_take(src, why):
    """Umzug: Werte aus der Add-on-Konfiguration einmalig in die Einstellungen der Jukebox übernehmen.
    Nur was dort noch nicht steht – eine Einstellung aus der Jukebox wird nie überschrieben. → Anzahl übernommener Werte."""
    store = SETTINGS.get("opt")
    if not isinstance(store, dict):
        store = SETTINGS["opt"] = {}
    n = 0
    for k in UI_OPT:
        if k not in store and src.get(k) not in (None, "", []):
            store[k] = OPT[k] = src[k]
            n += 1
    if "party_name" not in SETTINGS and str(src.get("party_name") or "").strip() not in ("", "JUKEIT"):
        SETTINGS["party_name"] = str(src["party_name"]).strip()[:40]
        n += 1
    if "skip_votes" not in SETTINGS and src.get("skip_votes") is False:
        SETTINGS["skip_votes"] = False
        n += 1
    if n:
        save_settings()
        log.info("Umzug: %d Einstellung(en) aus der Add-on-Konfiguration übernommen (%s)", n, why)
    return n




def setting(key, default):
    return SETTINGS[key] if key in SETTINGS else default


def save_settings():
    try:
        SETTINGS_FILE.write_text(json.dumps(SETTINGS))
    except Exception as e:
        log.warning("Einstellungen nicht gespeichert: %s", e)


config_take(dict(OPT), "beim Start")   # erst hier: braucht save_settings


# ---------------------------------------------------------------- Favoriten pro Person
# Music Assistant kennt Favoriten nur für alle gemeinsam. Die Jukebox merkt sich zusätzlich,
# WER etwas mit ♥ markiert hat (pro MA-Benutzer), damit jede Person ihre eigene Startseite hat.
FAVS_FILE = STATE_FILE.with_name("favs.json")


def _load_favs():
    try:
        d = json.loads(FAVS_FILE.read_text())
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


FAVS = _load_favs()


def _save_favs():
    try:
        FAVS_FILE.write_text(json.dumps(FAVS))
    except Exception as e:
        log.warning("Favoriten nicht gespeichert: %s", e)


def _fav_keys(it):
    """Alle Adressen eines Eintrags: eigene URI + je Anbieter (Bibliothek und Spotify/Tidal sind derselbe Podcast)."""
    ks = {str(it.get("uri") or "")}
    mt = str(it.get("media_type") or "")
    for m in it.get("provider_mappings") or []:
        if isinstance(m, dict) and m.get("provider_instance") and m.get("item_id") is not None:
            ks.add(f"{m['provider_instance']}://{mt}/{m['item_id']}")
    # Lernkarte: Derselbe Spotify-Podcast kommt mal als „spotify://…“ (nur der Anbieter), mal als „spotify--abc123://…“
    # (ein bestimmtes Konto) vor. Darum zählt zusätzlich die Adresse ohne Konto – die Nummer eines Titels ist beim
    # Anbieter überall dieselbe. So landet ein Favorit nicht doppelt in der Liste.
    for k in list(ks):
        head, sep, rest = k.partition("://")
        if sep and "--" in head:
            ks.add(head.split("--")[0] + "://" + rest)
    ks.discard("")
    return ks


def _fav_dedupe(lst):
    """Doppelte Favoriten zusammenführen (gleiche Adresse nach _fav_keys). Es bleibt der Eintrag vom Anbieter
    (mit dessen Schild), nicht der aus der Bibliothek; die Reihenfolge bleibt erhalten."""
    out = []
    for it in lst:
        k = _fav_keys(it)
        hit = next((i for i, x in enumerate(out) if _fav_keys(x) & k), None)
        if hit is None:
            out.append(it)
        elif out[hit].get("provider") == "library" and it.get("provider") != "library":
            out[hit] = it
    return out


def _fav_clean(it):
    if not isinstance(it, dict) or not it.get("uri") or not it.get("name"):
        return None
    raw = json.dumps(it)
    return it if len(raw) <= 4000 else None


async def party_favs_get(request):
    if not is_co(request):
        return web.json_response({"ok": False}, status=403)
    uid = str(request.query.get("user") or "default")[:80]
    prefs = (FAVS.get("_prefs") or {}).get(uid, {})
    if isinstance(FAVS.get(uid), list):
        clean = _fav_dedupe(FAVS[uid])
        if len(clean) != len(FAVS[uid]):
            log.info("Favoriten von %s: %d doppelte Einträge zusammengeführt", uid, len(FAVS[uid]) - len(clean))
            FAVS[uid] = clean
            _save_favs()
    return web.json_response({"known": uid in FAVS, "items": FAVS.get(uid, []), "prefs": prefs}, headers={"Cache-Control": "no-store"})


async def party_favs_post(request):
    """{user, items:[…]} = Liste setzen (erstes Befüllen) · {user, item, on} = einen Favoriten an/aus."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    uid = str(data.get("user") or "default")[:80]
    if uid == "_prefs":
        return web.json_response({"ok": False}, status=400)
    if isinstance(data.get("prefs"), dict):   # z. B. {"podtop": true} = Podcasts auf der Startseite ganz oben
        p = FAVS.setdefault("_prefs", {}).setdefault(uid, {})
        for k, v in list(data["prefs"].items())[:20]:
            if isinstance(v, (bool, int, str)):
                p[str(k)[:40]] = v
            elif isinstance(v, list):   # z. B. Reihenfolge der Startseite
                p[str(k)[:40]] = [str(x)[:120] for x in v[:60]]   # auch lange Player-IDs
        _save_favs()
        return web.json_response({"ok": True, "prefs": p})
    if isinstance(data.get("items"), list):
        # erstes Befüllen – nie eine schon vorhandene Liste überschreiben (sonst gehen neue ♥ verloren)
        if uid in FAVS and FAVS[uid] and not data.get("force"):
            return web.json_response({"ok": True, "count": len(FAVS[uid]), "kept": True})
        FAVS[uid] = _fav_dedupe([x for x in (_fav_clean(i) for i in data["items"][:3000]) if x])
        _save_favs()
        log.info("Favoriten für %s angelegt: %d", uid, len(FAVS[uid]))
        return web.json_response({"ok": True, "count": len(FAVS[uid])})
    it = _fav_clean(data.get("item"))
    if not it:
        return web.json_response({"ok": False, "error": "kein Eintrag"}, status=400)
    k = _fav_keys(it)
    lst = [x for x in FAVS.get(uid, []) if not (_fav_keys(x) & k)]
    if data.get("on"):
        lst.insert(0, it)
    FAVS[uid] = lst[:3000]
    _save_favs()
    others = any(_fav_keys(x) & k for u, l in FAVS.items() if u != uid and not u.startswith("_") and isinstance(l, list) for x in l if isinstance(x, dict))
    log.info("Favorit %s für %s: %s", "an" if data.get("on") else "aus", uid, it.get("name"))
    return web.json_response({"ok": True, "others": others})


# ---------------------------------------------------------------- Push bei neuen Podcast-Folgen
# Pro Person: sobald Android Auto / CarPlay aktiv wird (HA-Sensor des Handys), einmal nachsehen, ob es von den
# eigenen ♥-Podcasts eine neue, ungehörte Folge gibt – dann eine Benachrichtigung über die HA-App
# (Handy, Uhr, Autodisplay) mit Cover und Knopf „Jetzt abspielen“.
#   SETTINGS["podpush"][uid] = {"notify": "notify.mobile_app_x", "entity": "binary_sensor.x_android_auto",
#                               "match": "", "player": "<MA-Player-ID>"}
POD_ACT = {}     # Aktions-Schlüssel → (Folge-URI, Player)
POD_STATE = {}   # uid → war zuletzt aktiv?
POD_LAST = {}    # uid → Zeit der letzten Prüfung
POD_ICON = "https://raw.githubusercontent.com/pivlersmom/party-jukebox/main/party_jukebox/www/icons/party-192.png"


def podpush_cfg():
    d = SETTINGS.get("podpush")
    return d if isinstance(d, dict) else {}


def _pod_active(st, match):
    """Aktiv = Schalter-Sensor 'on' bzw. der Suchtext steckt im Zustand/den Attributen (z. B. 'CarPlay', 'Mein Auto')."""
    if not st:
        return False
    state = str(st.get("state") or "")
    if match:
        # Bluetooth-Sensor der HA-App: "paired_devices" listet ALLE gekoppelten Geräte (auch das Auto, wenn es aus ist)
        # → nur verbundene zählen, sonst wäre der Auslöser dauerhaft aktiv
        attrs = {k: v for k, v in (st.get("attributes") or {}).items() if k != "paired_devices"}
        hay = (state + " " + json.dumps(attrs, ensure_ascii=False)).lower()
        return any(m.strip().lower() in hay for m in match.split("|") if m.strip())
    return state == "on"


def _ep_date(e):
    return str(((e.get("metadata") or {}).get("release_date")) or "")[:19]


def _ep_image(e, pod):
    for x in (e, pod or {}):
        im = x.get("image") or next(iter(((x.get("metadata") or {}).get("images")) or []), None)
        if isinstance(im, dict):
            p = im.get("path") or ""
            if p.startswith("https://"):
                return p
        elif isinstance(im, str) and im.startswith("https://"):
            return im
    return ""


async def pod_check(session, uid, force=False):
    """Neue ungehörte Folgen (letzte 7 Tage) der ♥-Podcasts dieser Person pushen. Gibt die Anzahl zurück."""
    cfg = podpush_cfg().get(uid) or {}
    svc = cfg.get("notify") or ""
    if not svc.startswith("notify.") or not OPT.get("ma_token"):
        return 0
    pods = [x for x in FAVS.get(uid, []) if x.get("media_type") == "podcast"][:12]
    pushed = FAVS.setdefault("_podpushed", {}).setdefault(uid, [])
    week = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - 7 * 86400))
    found = []
    for p in pods:
        try:
            eps = await MAC.cmd(session, "music/podcasts/podcast_episodes",
                                {"item_id": str(p.get("item_id")), "provider_instance_id_or_domain": p.get("provider") or "library"}) or []
        except Exception as e:
            log.info("Podcast %s: %s", p.get("name"), e)
            continue
        # neueste zuerst: nach Erscheinungsdatum, sonst nach Folgennummer (position)
        eps = sorted([e for e in eps if isinstance(e, dict) and e.get("uri")],
                     key=lambda e: (_ep_date(e), int(e.get("position") or 0)), reverse=True)
        if not eps:
            continue
        if force:   # „Jetzt prüfen“: immer die aktuellste Folge – auch wenn schon gehört
            found.append((p, eps[0]))
            continue
        new = eps[0]   # nur die wirklich neueste Folge zählt – und nur, wenn sie noch nicht gehört wurde
        if not new.get("fully_played") and _ep_date(new) >= week and new["uri"] not in pushed:
            found.append((p, new))
    n = 0
    for p, e in found[:3]:
        key = "PJPOD_" + hashlib.md5((uid + e["uri"]).encode()).hexdigest()[:10]
        POD_ACT[key] = (e["uri"], cfg.get("player") or "")
        img = _ep_image(e, p)
        data = {"tag": "pjpod_" + str(p.get("item_id")), "car_ui": True, "priority": "high", "importance": "high", "channel": "Podcasts",
                "push": {"interruption-level": "time-sensitive"},
                # Android: kleines Symbol (Statusleiste) + großes Symbol = JUKEIT-Logo
                "notification_icon": "mdi:equalizer", "color": "#E040FB", "icon_url": POD_ICON}
        if cfg.get("player"):
            data["actions"] = [{"action": key, "title": L("Jetzt abspielen")}]
        if img:
            data["image"] = img                    # Android
            data["attachment"] = {"url": img}      # iPhone
        await ha_call(session, "notify", svc.split(".", 1)[1], {
            "title": L("🎙️ Neue Folge: ") + str(p.get("name") or "Podcast"), "message": str(e.get("name") or ""), "data": data})
        if e["uri"] not in pushed:
            pushed.append(e["uri"])
        log.info("Podcast-Push: %s – %s (%s)", p.get("name"), e.get("name"), _ep_date(e)[:10])
        n += 1
    FAVS["_podpushed"][uid] = pushed[-200:]
    _save_favs()
    if n:
        log.info("Podcast-Push für %s: %d neue Folge(n)", uid, n)
    return n


async def podpush_loop(app):
    session = app["session"]
    while True:
        await asyncio.sleep(20)
        cfgs = podpush_cfg()
        if not cfgs or not SUP_TOKEN:
            continue
        for uid, cfg in list(cfgs.items()):
            if not cfg.get("entity"):
                continue
            try:
                on = _pod_active(await _ha_state(session, cfg["entity"]), cfg.get("match") or "")
                # beim Einsteigen sofort nachsehen, während der Fahrt (Auslöser bleibt aktiv) dann jede Stunde
                if on and (not POD_STATE.get(uid) or time.time() - POD_LAST.get(uid, 0) >= 3600):
                    POD_LAST[uid] = time.time()
                    await pod_check(session, uid)
                POD_STATE[uid] = on
            except Exception as e:
                log.info("Podcast-Push %s: %s", uid, e)


async def _pod_play(session, uri, player):
    """Folge starten – mit Wiederholung: der Handy-Lautsprecher kann gerade erst aus dem Leerlauf aufwachen."""
    for n in range(4):
        try:
            await MAC.cmd(session, "player_queues/play_media", {"queue_id": player, "media": uri, "option": "play"})
            log.info("Podcast-Folge gestartet auf %s", player)
            return
        except Exception as e:
            if n == 3:
                log.warning("Podcast-Folge starten: %s", e)
            else:
                await asyncio.sleep(5)


async def ha_events_loop(app):
    """Knopf „Jetzt abspielen“ in der Benachrichtigung: HA meldet das als Ereignis → Folge auf dem gewählten Player starten."""
    session = app["session"]
    while True:
        if not SUP_TOKEN:
            await asyncio.sleep(300)
            continue
        try:
            async with session.ws_connect("http://supervisor/core/websocket", heartbeat=55) as ws:
                await ws.receive_json(timeout=10)
                await ws.send_json({"type": "auth", "access_token": SUP_TOKEN})
                await ws.receive_json(timeout=10)
                await ws.send_json({"id": 1, "type": "subscribe_events", "event_type": "mobile_app_notification_action"})
                await ws.send_json({"id": 2, "type": "subscribe_events", "event_type": "jukeit_voice"})
                async for msg in ws:
                    if msg.type != WSMsgType.TEXT:
                        break
                    d = json.loads(msg.data)
                    if d.get("id") == 2 and d.get("type") == "event":
                        asyncio.ensure_future(voice_event(session, (d.get("event") or {}).get("data") or {}))
                        continue
                    act = (((d.get("event") or {}).get("data")) or {}).get("action") or ""
                    if act.startswith("JUKEIT_CO_"):
                        co_decide(act[13:], act.startswith("JUKEIT_CO_OK_"))
                    if act in POD_ACT:
                        uri, player = POD_ACT[act]
                        if player:
                            asyncio.ensure_future(_pod_play(session, uri, player))
        except Exception as e:
            log.info("HA-Ereignisse: %s", e)
        await asyncio.sleep(15)


# ---------------------------------------------------------------- App-Updates (Android-App)
# Die App fragt hier nach der neuesten Version (GitHub-Release) und lädt die APK über das Add-on.
# So braucht das Handy keinen GitHub-Zugang und nichts landet im Download-Ordner.
APPUPD = {"at": 0.0, "data": None}


async def _app_release(session):
    repo = str(OPT.get("app_update_repo") or "").strip().strip("/")
    tok = str(OPT.get("app_update_token") or "").strip()
    if not repo or "/" not in repo:
        return None
    if APPUPD["data"] and time.time() - APPUPD["at"] < 600:
        return APPUPD["data"]
    hdr = {"Accept": "application/vnd.github+json", "User-Agent": "party-jukebox"}
    if tok:
        hdr["Authorization"] = "Bearer " + tok
    async with session.get(f"https://api.github.com/repos/{repo}/releases/latest", headers=hdr, timeout=20) as r:
        if r.status != 200:
            log.info("App-Update: GitHub antwortet %s", r.status)
            return None
        j = await r.json()
    data = {"version": str(j.get("tag_name") or "").lstrip("v"),
            "assets": [{"name": a.get("name"), "id": a.get("id"), "size": a.get("size")} for a in (j.get("assets") or [])
                       if str(a.get("name") or "").endswith(".apk")]}
    APPUPD.update(at=time.time(), data=data)
    return data


async def appupdate_push_loop(app):
    """Neue App-Version → einmal pro Version eine Benachrichtigung über die HA-App (Handy, Uhr, Autodisplay).
    Empfänger: alle Handys, die für den Podcast-Push eingetragen sind. Installiert wird am Handy (Android verlangt das)."""
    session = app["session"]
    await asyncio.sleep(90)
    while True:
        try:
            d = await _app_release(session)
            ver = (d or {}).get("version") or ""
            svcs = sorted({str(c.get("notify") or "") for c in podpush_cfg().values() if str(c.get("notify") or "").startswith("notify.")})
            if ver and (d or {}).get("assets") and svcs and FAVS.get("_appupd_pushed") != ver:
                data = {"tag": "pj_appupdate", "car_ui": True, "channel": "App-Update",
                        "notification_icon": "mdi:cellphone-arrow-down", "color": "#E040FB", "icon_url": POD_ICON}
                pkg = str(OPT.get("app_update_package") or "").strip()
                if pkg:
                    data["clickAction"] = "app://" + pkg   # Antippen öffnet die App – dort erscheint das Update
                for svc in svcs:
                    await ha_call(session, "notify", svc.split(".", 1)[1], {
                        "title": L("Jukebox-Update ") + ver, "message": L("Neue Version verfügbar – App am Handy öffnen und installieren."), "data": data})
                FAVS["_appupd_pushed"] = ver
                _save_favs()
                log.info("App-Update %s: Benachrichtigung an %d Handy(s)", ver, len(svcs))
        except Exception as e:
            log.info("App-Update-Push: %s", e)
        await asyncio.sleep(900)


async def party_appupdate(request):
    """Neueste App-Version: {"ok", "version", "assets": [{name, size}]}"""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    try:
        d = await _app_release(request.app["session"])
    except Exception as e:
        log.info("App-Update: %s", e)
        d = None
    if not d:
        return web.json_response({"ok": False}, headers={"Cache-Control": "no-store"})
    return web.json_response({"ok": True, "version": d["version"],
                              "assets": [{"name": a["name"], "size": a["size"]} for a in d["assets"]]},
                             headers={"Cache-Control": "no-store"})


async def party_appupdate_apk(request):
    """APK des neuesten Releases durchreichen (?name=Datei.apk)."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    name = request.query.get("name") or ""
    d = await _app_release(request.app["session"])
    a = next((x for x in (d or {}).get("assets", []) if x["name"] == name), None)
    if not a:
        return web.json_response({"ok": False}, status=404)
    repo = str(OPT.get("app_update_repo") or "").strip().strip("/")
    hdr = {"Accept": "application/octet-stream", "User-Agent": "party-jukebox"}
    tok = str(OPT.get("app_update_token") or "").strip()
    if tok:
        hdr["Authorization"] = "Bearer " + tok
    sess = request.app["session"]
    url = f"https://api.github.com/repos/{repo}/releases/assets/{a['id']}"
    # GitHub leitet auf einen Download-Server um – dorthin OHNE Token (der lehnt doppelte Anmeldung ab)
    async with sess.get(url, headers=hdr, timeout=30, allow_redirects=False) as r0:
        loc = r0.headers.get("Location") if r0.status in (301, 302, 303, 307, 308) else None
    get = sess.get(loc, headers={"User-Agent": "party-jukebox"}, timeout=300) if loc else sess.get(url, headers=hdr, timeout=300)
    async with get as r:
        if r.status != 200:
            return web.json_response({"ok": False, "status": r.status}, status=502)
        resp = web.StreamResponse(headers={"Content-Type": "application/vnd.android.package-archive",
                                           **({"Content-Length": str(a["size"])} if a.get("size") else {}),
                                           "Cache-Control": "no-store"})
        await resp.prepare(request)
        async for chunk in r.content.iter_chunked(65536):
            await resp.write(chunk)
        await resp.write_eof()
        log.info("App-Update: %s ausgeliefert", name)
        return resp


async def party_applog_post(request):
    """Fern-Log der Jukebox-App (Handy-Player): Zeilen ins Add-on-Protokoll schreiben (Fehlersuche unterwegs)."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    try:
        d = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    dev = str(d.get("dev") or "?")[:60]
    for line in (d.get("lines") or [])[:1000]:
        log.info("APP %s | %s", dev, str(line)[:300])
    return web.json_response({"ok": True})


async def party_podpush_get(request):
    """Einstellungen + Auswahllisten (Benachrichtigungen, mögliche Auslöser-Sensoren) für die Jukebox."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    uid = str(request.query.get("user") or "default")[:80]
    notif, ents = [], []
    if SUP_TOKEN:
        hdr = {"Authorization": f"Bearer {SUP_TOKEN}"}
        try:
            async with request.app["session"].get(f"{HA_HTTP}/services", headers=hdr, timeout=15) as r:
                for d in await r.json():
                    if d.get("domain") == "notify":
                        notif = sorted("notify." + k for k in (d.get("services") or {}) if k.startswith("mobile_app_"))
            async with request.app["session"].get(f"{HA_HTTP}/states", headers=hdr, timeout=15) as r:
                for e in await r.json():
                    eid = e.get("entity_id", "")
                    if eid.endswith("_android_auto") or eid.endswith("_bluetooth_connection") or eid.endswith("_audio_output") or "carplay" in eid:
                        ents.append({"id": eid, "name": (e.get("attributes") or {}).get("friendly_name") or eid})
        except Exception as e:
            log.info("Podcast-Push-Auswahl: %s", e)
    ents.sort(key=lambda x: x["name"].lower())
    return web.json_response({"cfg": podpush_cfg().get(uid) or {}, "notify": notif, "entities": ents}, headers={"Cache-Control": "no-store"})


async def party_podpush_post(request):
    """{user, cfg:{notify, entity, match, player}} speichern · {user, test:true} = sofort prüfen und die neueste Folge pushen."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    uid = str(data.get("user") or "default")[:80]
    if data.get("test"):
        n = await pod_check(request.app["session"], uid, force=True)
        return web.json_response({"ok": True, "sent": n})
    c = data.get("cfg") if isinstance(data.get("cfg"), dict) else {}
    cfg = {k: str(c.get(k) or "")[:200] for k in ("notify", "entity", "match", "player")}
    allc = podpush_cfg()
    if cfg["notify"]:
        allc[uid] = cfg
    else:
        allc.pop(uid, None)
    SETTINGS["podpush"] = allc
    save_settings()
    return web.json_response({"ok": True, "cfg": cfg})


# ---------------------------------------------------------------- Gastgeber-PIN
# Ist eine PIN gesetzt, sind Jukebox, Einstellungen und Vollzugriff auf Music Assistant nur für
# angemeldete Geräte (Cookie) erlaubt. Gäste-Seite und TV-Anzeige bleiben frei.
HOST_COOKIE = "pj_host"
HOST_FAILS = {}  # IP -> [Anzahl, Sperre bis]


def _pin_hash(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(salt), 120000).hex()


def host_pin_set():
    hp = SETTINGS.get("host_pin")
    return isinstance(hp, dict) and bool(hp.get("hash"))


def via_ingress(request):
    """Aufruf über Home Assistant (Ingress, z. B. Seitenleiste oder Nabu Casa): HA hat den Benutzer schon angemeldet."""
    return bool(request.headers.get("X-Ingress-Path")) and (request.remote or "") == "172.30.32.2"


def ingress_prefix(request):
    return (request.headers.get("X-Ingress-Path") or "").rstrip("/") if via_ingress(request) else ""


def is_host(request):
    if not host_pin_set() or via_ingress(request):
        return True
    tok = request.cookies.get(HOST_COOKIE) or ""
    return bool(tok) and any(hmac.compare_digest(tok, t) for t in SETTINGS.get("host_tokens") or [])


# Lernkarte: Drei Rollen
# Gastgeber  – hat die PIN (oder kommt über Home Assistant): darf alles, auch die Einstellungen.
# Mitsteuerer – vom Gastgeber erlaubt (Anfrage → Push/Jukebox → Erlauben), gilt 24 Stunden: Musik suchen und einreihen,
#               Play/Stopp, vor/zurück, Lautstärke, freigegebene Schalter. Keine Einstellungen, kein Lautsprecherwechsel.
# Gast        – Party-Seite und TV-Anzeige.
# Ohne PIN gibt es keinen Gastgeber-Schutz: dann gilt jeder im WLAN als Gastgeber (wie bisher).
CO_HOURS = 24
CO_REQ = {}      # Anfrage-ID → {"tok", "n", "ip", "t", "state"}  (nur im Speicher, 5 Minuten gültig)
CO_ASKS = {}     # IP → [Zeitpunkte] gegen Anfragen in Dauerschleife
CO_WS = {}       # Token → offene Verbindungen dieses Mitsteuerers (damit „Entfernen“ sofort wirkt)


def co_kick(tokens=None):
    """Offene Verbindungen von Mitsteuerern schließen: die genannten Token, oder alle, die nicht mehr gültig sind."""
    valid = co_tokens()
    for tok in list(CO_WS):
        if (tokens is None and tok not in valid) or (tokens is not None and tok in tokens):
            for ws in CO_WS.pop(tok, set()):
                asyncio.ensure_future(ws.close(code=4403, message=b"Mitsteuern beendet"))


def co_tokens():
    """gültige Mitsteuerer: Token → {"n": Name, "t": seit, "id": Kurz-ID}; abgelaufene fliegen raus"""
    d = SETTINGS.get("co_tokens")
    if not isinstance(d, dict):
        return {}
    old = [k for k, v in d.items() if time.time() - float((v or {}).get("t", 0)) > CO_HOURS * 3600]
    for k in old:
        d.pop(k, None)
    return d


def role_of(request):
    if is_host(request):
        return "host"
    tok = request.cookies.get(HOST_COOKIE) or ""
    if tok and any(hmac.compare_digest(tok, t) for t in co_tokens()):
        return "co"
    return "guest"


def is_co(request):
    """Gastgeber oder vom Gastgeber erlaubter Mitsteuerer"""
    return role_of(request) != "guest"


def _host_cookie(resp, tok):
    resp.set_cookie(HOST_COOKIE, tok, max_age=2 * 365 * 86400, httponly=True, samesite="Lax", path="/")


def _new_host_token():
    tok = secrets.token_urlsafe(24)
    SETTINGS["host_tokens"] = ((SETTINGS.get("host_tokens") or []) + [tok])[-30:]
    return tok


CO_SEEN = {}   # Kurz-ID → wann zuletzt als Teilnehmer gemeldet


def co_present(request):
    """Mitsteuerer zählen als Teilnehmer der Party: Ihr Gerät fragt alle paar Sekunden nach seiner Rolle – daraus
    machen wir höchstens alle 30 s einen „Herzschlag“, wie ihn die Gäste-Seite schickt. So erscheinen sie am Fernseher."""
    tok = request.cookies.get(HOST_COOKIE) or ""
    e = co_tokens().get(tok)
    if not e or time.time() - CO_SEEN.get(e.get("id"), 0) < 30:
        return
    CO_SEEN[e.get("id")] = time.time()
    PARTY.heartbeat({"id": "co" + str(e.get("id")), "name": e.get("n")})
    PARTY.save()


async def host_get(request):
    r = role_of(request)
    if r == "co":
        co_present(request)
    return web.json_response({"pin": host_pin_set(), "host": r == "host", "role": r}, headers={"Cache-Control": "no-store"})


# Lernkarte: Welche Adresse gibt man einem Gast?
# Der Gastgeber öffnet die Jukebox oft über Home Assistant – diese Adresse nützt einem Gast nichts. Gebraucht wird
# die Adresse im Heimnetz (http://192.168.x.y:8099). Woher wir sie kennen, der Reihe nach:
#   1. aus dem Aufruf selbst, wenn er direkt aus dem Heimnetz kommt,
#   2. gemerkt vom letzten Gerät, das direkt aus dem Heimnetz kam (z. B. der Fernseher),
#   3. vom Supervisor erfragt (Netzwerk-Adresse des Home-Assistant-Rechners).
LAN_ASK = {"asked": False, "host": ""}   # nicht „_lan“ nennen: so heißt weiter unten eine Funktion


def lan_host_of(request):
    """Adresse samt Port aus einem Aufruf, wenn er direkt aus dem Heimnetz kommt (sonst "")"""
    if via_ingress(request):
        return ""
    host = str(request.headers.get("Host") or "").strip().lower()
    name = _host_only(host)
    if not name or not _is_local_name(name) or name in ("localhost", "127.0.0.1") or name.startswith("172.30."):
        return ""
    return host if re.fullmatch(r"[a-z0-9.\-]+(:\d+)?", host) else ""


async def lan_base(request, ip_only=False):
    host = lan_host_of(request) or str(SETTINGS.get("lan_host") or "")
    if ip_only and not re.fullmatch(r"[\d.]+(:\d+)?", host):
        host = LAN_ASK["host"]                       # Namen wie homeassistant.local kennt mancher Fernseher nicht
    if not host and SUP_TOKEN and not LAN_ASK["asked"]:
        LAN_ASK["asked"] = True
        try:
            async with request.app["session"].get("http://supervisor/network/info",
                                                  headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=6) as r:
                d = (await r.json(content_type=None)).get("data") or {}
            for i in sorted(d.get("interfaces") or [], key=lambda x: not x.get("primary")):
                ad = ((i.get("ipv4") or {}).get("address") or [""])[0].split("/")[0]
                if ad and _is_local_name(ad):
                    LAN_ASK["host"] = "%s:%d" % (ad, PORT)
                    break
        except Exception as e:
            log.info("Heimnetz-Adresse nicht vom Supervisor lesbar: %s", e)
    host = host or LAN_ASK["host"]
    return "http://" + host if host else ""


async def co_push(session, rid, name):
    """Push an den Gastgeber mit den Knöpfen Erlauben/Ablehnen (dieselben notify-Dienste wie beim Nachschub)"""
    for svc in [v.strip() for v in (OPT.get("notify_service") or "").split(",")]:
        if not svc.startswith("notify."):
            continue
        await ha_call(session, "notify", svc.split(".", 1)[1], {
            "title": "🎛️ " + party_name(),
            "message": f"{name} {L('möchte die Musik mitsteuern')}",
            "data": {"tag": "jukeit_co_" + rid, "channel": "Party",
                     "actions": [{"action": "JUKEIT_CO_OK_" + rid, "title": L("Erlauben")},
                                 {"action": "JUKEIT_CO_NO_" + rid, "title": L("Ablehnen")}],
                     "push": {"sound": "default"}},
        })


def co_decide(rid, allow):
    """Anfrage erlauben oder ablehnen (aus der Jukebox oder per Knopf in der Benachrichtigung)"""
    q = CO_REQ.get(rid)
    if not q or q["state"] != "pending" or time.time() - q["t"] > 300:
        return False
    q["state"] = "ok" if allow else "denied"
    if allow:
        d = co_tokens()
        d[q["tok"]] = {"n": q["n"], "t": time.time(), "id": rid}
        SETTINGS["co_tokens"] = dict(list(d.items())[-20:])
        save_settings()
    log.info("Mitsteuern %s: %s (%s)", "erlaubt" if allow else "abgelehnt", q["n"], q["ip"])
    return True


async def co_request(request):
    """Ein Gast bittet darum, die Musik mitsteuern zu dürfen."""
    hdr = {"Cache-Control": "no-store"}
    if not host_pin_set() or is_co(request):
        return web.json_response({"ok": True, "state": "ok"}, headers=hdr)
    ip, t = request.remote or "?", time.time()
    asks = [x for x in CO_ASKS.get(ip, []) if t - x < 600]
    for k in [k for k, q in CO_REQ.items() if t - q["t"] > 300]:
        CO_REQ.pop(k, None)
    if len(asks) >= 3 or sum(1 for q in CO_REQ.values() if q["state"] == "pending") >= 5:
        return web.json_response({"ok": False, "error": "Zu viele Anfragen – bitte später noch einmal"}, status=429, headers=hdr)
    try:
        d = await request.json()
    except Exception:
        d = {}
    name = clean_name((d or {}).get("name") if isinstance(d, dict) else "") or "Ein Gast"
    for k in [k for k, q in CO_REQ.items() if q["ip"] == ip and q["state"] == "pending"]:
        CO_REQ.pop(k, None)   # je Gerät nur eine offene Anfrage
    rid, tok = secrets.token_hex(4), secrets.token_urlsafe(24)
    CO_REQ[rid] = {"tok": tok, "n": name, "ip": ip, "t": t, "state": "pending"}
    CO_ASKS[ip] = asks + [t]
    log.info("Mitsteuern angefragt: %s (%s)", name, ip)
    asyncio.ensure_future(co_push(request.app["session"], rid, name))
    resp = web.json_response({"ok": True, "state": "pending"}, headers=hdr)
    resp.set_cookie(HOST_COOKIE, tok, max_age=CO_HOURS * 3600, httponly=True, samesite="Lax", path="/")
    return resp


async def co_status(request):
    """Für das wartende Gerät: wurde schon entschieden?"""
    state = "ok" if is_co(request) else "none"
    if state == "none":
        tok = request.cookies.get(HOST_COOKIE) or ""
        for q in CO_REQ.values():
            if tok and hmac.compare_digest(tok, q["tok"]):
                state = "denied" if q["state"] == "denied" else ("pending" if time.time() - q["t"] <= 300 else "none")
    return web.json_response({"state": state, "pin": host_pin_set()}, headers={"Cache-Control": "no-store"})


async def co_admin(request):
    """Nur Gastgeber: offene Anfragen und aktive Mitsteuerer sehen, erlauben, ablehnen, entfernen."""
    hdr = {"Cache-Control": "no-store"}
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Nur für den Gastgeber"}, status=403, headers=hdr)
    if request.method == "POST":
        try:
            d = await request.json()
        except Exception:
            d = {}
        d = d if isinstance(d, dict) else {}
        if "allow" in d:
            co_decide(str(d.get("id") or ""), bool(d.get("allow")))
        if d.get("revoke"):
            cur = co_tokens()
            for v in cur.values():                 # entfernte Mitsteuerer auch am Fernseher abmelden
                if d["revoke"] == "all" or v.get("id") == d["revoke"]:
                    PARTY.heartbeat({"id": "co" + str(v.get("id")), "leave": True})
                    CO_SEEN.pop(v.get("id"), None)
            PARTY.save()
            SETTINGS["co_tokens"] = {} if d["revoke"] == "all" else {k: v for k, v in cur.items() if v.get("id") != d["revoke"]}
            save_settings()
            co_kick()                              # sofort: laufende Verbindungen der Entfernten trennen
            log.info("Mitsteuerer entfernt: %s", d["revoke"])
    t = time.time()
    base = await lan_base(request)
    return web.json_response({
        "ok": True, "pin": host_pin_set(), "url": base + "/jukebox.html" if base else "", "push": any(v.strip().startswith("notify.") for v in (OPT.get("notify_service") or "").split(",")),
        "pending": [{"id": k, "n": q["n"]} for k, q in CO_REQ.items() if q["state"] == "pending" and t - q["t"] <= 300],
        "active": [{"id": v.get("id"), "n": v.get("n"), "h": round((t - v.get("t", t)) / 3600, 1)} for v in co_tokens().values()],
    }, headers=hdr)


PIN_FAILS = []   # Zeitpunkte falscher PINs, egal von welchem Gerät (gegen Durchprobieren mit wechselnden Adressen)

# Lernkarte: Gastgeber-Schlüssel
# Die PIN ist kurz, darum gibt es Sperren gegen Durchprobieren – und die können im dümmsten Moment auch den Gastgeber
# treffen. Der Gastgeber-Schlüssel ist die zweite, lange Kennung (12 Zeichen): Mit ihm kommst du IMMER hinein, auch
# während einer Sperre. Er ist so lang, dass Durchprobieren aussichtslos ist – deshalb braucht er selbst keine Sperre.
# Gespeichert wird nur sein Prüfwert, nicht der Schlüssel. Er wird beim Festlegen der PIN angezeigt und lässt sich
# unter ⚙ → Gastgeber-PIN jederzeit neu erzeugen.
CODE_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # ohne 0/O und 1/I – die verwechselt man beim Abtippen
CODE_TRIES = {}   # Adresse → [Zeitpunkte]: nur gegen Rechenlast, sperrt nie den richtigen Schlüssel aus


def code_clean(v):
    return re.sub(r"[^A-Z0-9]", "", str(v or "").upper())


def new_host_code():
    """Neuen Gastgeber-Schlüssel erzeugen, Prüfwert speichern, Schlüssel einmal im Klartext zurückgeben."""
    raw = "".join(secrets.choice(CODE_CHARS) for _ in range(12))
    salt = secrets.token_hex(16)
    SETTINGS["host_code"] = {"salt": salt, "hash": _pin_hash(raw, salt)}
    return "-".join(raw[i:i + 4] for i in range(0, 12, 4))


def host_code_ok(request, code):
    hc, code = SETTINGS.get("host_code"), code_clean(code)
    if not isinstance(hc, dict) or len(code) != 12:
        return False
    ip, t = request.remote or "?", time.time()
    tries = [x for x in CODE_TRIES.get(ip, []) if t - x < 60]
    if len(tries) >= 20:          # je Gerät höchstens 20 Prüfungen pro Minute (jede kostet Rechenzeit)
        return False
    CODE_TRIES[ip] = tries + [t]
    return hmac.compare_digest(_pin_hash(code, hc["salt"]), hc["hash"])


async def host_code_post(request):
    """Nur Gastgeber: neuen Gastgeber-Schlüssel erzeugen (der alte gilt dann nicht mehr)."""
    if not is_host(request) or not host_pin_set():
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig"}, status=403)
    code = new_host_code()
    save_settings()
    log.info("Gastgeber-Schlüssel neu erzeugt")
    return web.json_response({"ok": True, "code": code}, headers={"Cache-Control": "no-store"})


async def host_login(request):
    ip = request.remote or "?"
    try:
        body = await request.json()
    except Exception:
        body = {}
    body = body if isinstance(body, dict) else {}
    if body.get("code") and host_pin_set():
        # der Gastgeber-Schlüssel wird VOR allen Sperren geprüft: mit ihm kommt der Gastgeber immer hinein
        if host_code_ok(request, body.get("code")):
            HOST_FAILS.pop(ip, None)
            tok = _new_host_token()
            save_settings()
            resp = web.json_response({"ok": True})
            _host_cookie(resp, tok)
            log.info("Gastgeber angemeldet mit Gastgeber-Schlüssel (%s)", ip)
            return resp
        return web.json_response({"ok": False, "error": "Gastgeber-Schlüssel stimmt nicht"}, status=403)
    n, until = HOST_FAILS.get(ip, [0, 0])
    PIN_FAILS[:] = [x for x in PIN_FAILS if time.time() - x < 600]
    if len(PIN_FAILS) >= 15 and not via_ingress(request):
        until = max(until, PIN_FAILS[-1] + 300)   # 15 Fehlversuche in 10 Minuten → 5 Minuten Pause für alle
    if until > time.time():
        return web.json_response({"ok": False, "locked": True,
                                  "error": f"Zu viele Versuche – in {int(until - time.time()) + 1} s nochmal, oder mit dem Gastgeber-Schlüssel"}, status=429)
    pin = str(body.get("pin") or "").strip()
    if not host_pin_set():
        return web.json_response({"ok": True, "pin": False})
    hp = SETTINGS["host_pin"]
    if not pin or not hmac.compare_digest(_pin_hash(pin, hp["salt"]), hp["hash"]):
        n += 1
        PIN_FAILS.append(time.time())
        HOST_FAILS[ip] = [n, time.time() + (60 if n >= 5 else 0)]
        log.info("Gastgeber-PIN falsch (%s, %d. Versuch)", ip, n)
        return web.json_response({"ok": False, "error": "Falsche PIN"}, status=403)
    HOST_FAILS.pop(ip, None)
    tok = _new_host_token()
    save_settings()
    resp = web.json_response({"ok": True})
    _host_cookie(resp, tok)
    log.info("Gastgeber angemeldet (%s)", ip)
    return resp


async def host_pin_post(request):
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig"}, status=403)
    try:
        pin = str((await request.json()).get("pin") or "").strip()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    if not pin:
        SETTINGS.pop("host_pin", None)
        SETTINGS.pop("host_tokens", None)
        SETTINGS.pop("co_tokens", None)
        SETTINGS.pop("host_code", None)
        co_kick()
        save_settings()
        log.info("Gastgeber-PIN entfernt")
        return web.json_response({"ok": True, "pin": False})
    if not re.fullmatch(r"\d{4,8}", pin):
        return web.json_response({"ok": False, "error": "PIN: 4 bis 8 Ziffern"}, status=400)
    salt = secrets.token_hex(16)
    SETTINGS["host_pin"] = {"salt": salt, "hash": _pin_hash(pin, salt)}
    SETTINGS["host_tokens"] = []  # alle anderen Geräte abmelden
    SETTINGS.pop("co_tokens", None)
    co_kick()
    tok = _new_host_token()
    code = None if isinstance(SETTINGS.get("host_code"), dict) else new_host_code()   # beim ersten Mal gleich mit anlegen
    save_settings()
    resp = web.json_response({"ok": True, "pin": True, "code": code})
    _host_cookie(resp, tok)
    log.info("Gastgeber-PIN gesetzt")
    return resp


# Ohne Gastgeber-Anmeldung erlaubte MA-Befehle mit Token "addon" (TV-Anzeige: nur lesen)
GUEST_MA_CMDS = {"auth", "players/all", "players/get", "player_queues/all", "player_queues/get", "player_queues/get_active_queue",
                 "player_queues/items", "metadata/get_track_lyrics", "music/item_by_uri", "party/url", "party/config",
                 "providers/icon", "subscribe_events", "info"}


# Mitsteuerer: lesen, suchen, einreihen, Play/Stopp, vor/zurück, Lautstärke – sonst nichts
CO_MA_CMDS = GUEST_MA_CMDS | {
    "auth/me", "auth/users", "providers", "music/search", "music/get_library_item", "music/recently_played_items",
    "player_queues/play_media", "player_queues/play", "player_queues/pause", "player_queues/play_pause", "player_queues/stop",
    "player_queues/resume", "player_queues/next", "player_queues/previous", "player_queues/seek", "player_queues/skip",
    "player_queues/play_index", "player_queues/move_item", "player_queues/delete_item", "player_queues/clear",
    "player_queues/shuffle", "player_queues/repeat",
    "players/cmd/volume_set", "players/cmd/volume_up", "players/cmd/volume_down", "players/cmd/volume_mute",
    "players/cmd/group_volume", "players/cmd/group_volume_up", "players/cmd/group_volume_down",
    "players/cmd/play", "players/cmd/pause", "players/cmd/play_pause", "players/cmd/stop",
    "players/cmd/next", "players/cmd/previous", "players/cmd/seek"}
CO_MA_READ = re.compile(r"music/[a-z_]+/(library_items|get|get_library_[a-z_]+|[a-z_]+_(tracks|albums|episodes|versions|chapters))")
CO_TARGET_KEYS = ("player_id", "queue_id", "source_queue_id", "target_queue_id", "target_player")
_co_scope = {"t": 0.0, "ids": set()}


async def co_scope(session):
    """Auf welche Lautsprecher ein Mitsteuerer wirken darf: der Party-Player samt seiner Gruppe.
    Leere Menge = kein Party-Player eingestellt → keine Einschränkung."""
    if time.time() - _co_scope["t"] < 10:
        return _co_scope["ids"]
    ids = set()
    try:
        pid = await resolve_player(session)
        if pid:
            ids.add(pid)
            for p in await MAC.cmd(session, "players/all") or []:
                grp = [p.get("player_id")] + list(p.get("group_members") or []) + list(p.get("group_childs") or [])
                if pid in grp or p.get("synced_to") == pid or p.get("active_group") == pid:
                    ids.update(x for x in grp + [p.get("synced_to"), p.get("active_group")] if x)
    except Exception as e:
        log.info("Lautsprecher für Mitsteuerer nicht lesbar: %s", e)
    _co_scope.update(t=time.time(), ids=ids)
    return ids


def co_cmd_ok(d, scope):
    c = str(d.get("command") or "")
    if c not in CO_MA_CMDS and not CO_MA_READ.fullmatch(c):
        return False
    if scope and not c.startswith("music/"):
        args = d.get("args") if isinstance(d.get("args"), dict) else {}
        if any(args.get(k) and args.get(k) not in scope for k in CO_TARGET_KEYS):
            return False
    return True


def drinks():
    out = []
    for i, line in enumerate(OPT.get("drinks") or DEFAULT_DRINKS):
        parts = [p.strip() for p in str(line).split("|")]
        name = parts[0] if parts and parts[0] else f"Getränk {i + 1}"
        emoji = parts[1] if len(parts) > 1 and parts[1] else "🍺"
        phrase = parts[2] if len(parts) > 2 and parts[2] else f"ein {name}"
        key = re.sub(r"[^a-z0-9]", "", name.lower()) or f"d{i}"
        out.append({"k": key, "n": name, "e": emoji, "p": phrase})
    return out


# ---------------------------------------------------------------- Hilfen
def clean(v, n):
    s = "" if v is None else str(v)
    s = s.replace("'", "’")
    s = re.sub(r"[\x00-\x1f<>\\]", "", s).strip()
    return s[:n].strip()


def clean_name(v, n=18):
    s = re.sub(r"[^0-9A-Za-zÄÖÜäöüß .-]", "", str(v or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n].strip()


def gid_of(v):
    return re.sub(r"[^A-Za-z0-9]", "", str(v or ""))[:20]


def now():
    return int(time.time())


# ---------------------------------------------------------------- Party-Zustand
PARTY_WINDOW = 2 * 3600   # so lange gilt ein Gast nach seiner letzten Aktivität als "dabei"


class Party:
    """Party-Zustand: Gäste, Wünsche, Vordrängler, Abstimmung, Getränke."""

    def __init__(self):
        self.guests = {}   # gid -> {n, t}   (gerade online: Seite offen, Meldung < 3 min)
        self.seen = {}     # gid -> t        (dabei: zuletzt aktiv < 2 h – zählt für Mehrheit und "Party läuft")
        self.w = []        # Wünsche
        self.bo = []       # Vordrängler
        self.bi = []       # Nachschub-Meldungen
        self.bc = {}       # Getränke-Zähler je Gast
        self.vu = ""       # Song der Abstimmung
        self.vq = ""       # Queue der Abstimmung
        self.up = []
        self.down = []
        self._dirty = False
        self.load()

    # --- speichern/laden
    def load(self):
        try:
            d = json.loads(STATE_FILE.read_text())
            for k in ("w", "bo", "bi", "up", "down"):
                setattr(self, k, list(d.get(k) or []))
            self.bc = dict(d.get("bc") or {})
            self.guests = dict(d.get("guests") or {})
            self.seen = dict(d.get("seen") or {})
            self.vu = d.get("vu") or ""
            self.vq = d.get("vq") or ""
        except Exception:
            pass

    def save(self):
        try:
            STATE_FILE.write_text(json.dumps({
                "guests": self.guests, "seen": self.seen, "w": self.w, "bo": self.bo, "bi": self.bi, "bc": self.bc,
                "vu": self.vu, "vq": self.vq, "up": self.up, "down": self.down,
            }, ensure_ascii=False))
        except Exception as e:
            log.warning("Speichern fehlgeschlagen: %s", e)

    # --- Teilnehmer
    def expire(self):
        t = now()
        before = len(self.guests)
        self.guests = {k: v for k, v in self.guests.items() if t - int(v.get("t", 0)) < 180}
        self.seen = {k: v for k, v in self.seen.items() if t - int(v or 0) < PARTY_WINDOW}
        return len(self.guests) != before

    def present(self):
        """Gäste, die in den letzten 2 Stunden dabei waren (auch wenn die Seite gerade zu ist)."""
        self.expire()
        return max(len(self.seen), len(self.guests))

    def heartbeat(self, data):
        gid = gid_of(data.get("id"))
        if not gid:
            return
        self.expire()
        leave = str(data.get("leave", "")).lower() in ("true", "1")
        if leave:
            self.guests.pop(gid, None)
            return
        name = clean_name(data.get("name")) or "Gast"
        if len(self.guests) < 60 or gid in self.guests:
            self.guests[gid] = {"n": name, "t": now()}
        if len(self.seen) < 200 or gid in self.seen:
            self.seen[gid] = now()

    def guest_names(self):
        return [v["n"] for v in sorted(self.guests.values(), key=lambda x: x.get("t", 0))]

    # --- Ereignisse
    def event(self, data):
        """Gibt den Typ des verarbeiteten Ereignisses zurück (oder None)."""
        gid = gid_of(data.get("id"))
        typ = data.get("type") or ""
        if not gid:
            return None
        t = now()
        if len(self.seen) < 200 or gid in self.seen:
            self.seen[gid] = t
        if typ == "wish" and data.get("u"):
            self.w = (self.w + [{
                "u": clean(data.get("u"), 160), "s": clean(data.get("s"), 70), "a": clean(data.get("a"), 50),
                "n": clean(data.get("name"), 18) or "Gast", "d": clean(data.get("d"), 50),
                "b": bool(data.get("b")), "t": t, "g": gid}])[-60:]
            return "wish"
        if typ == "boost" and data.get("u"):
            self.bo = (self.bo + [{
                "u": clean(data.get("u"), 160), "s": clean(data.get("s"), 70), "a": clean(data.get("a"), 50),
                "n": clean(data.get("name"), 18) or "Gast", "t": t, "g": gid}])[-30:]
            return "boost"
        if typ == "beer":
            newest = max([x.get("t", 0) for x in self.bi] + [0])
            if t - newest > 43200:
                self.bc = {}
            last = max([x.get("t", 0) for x in self.bi if x.get("g") == gid] + [0])
            if t - last < 90:
                return None
            nm = clean(data.get("name"), 18) or "Gast"
            dr = clean(data.get("d"), 20) or "Bier"
            em = clean(data.get("e"), 8) or "🍺"
            ph = clean(data.get("p"), 30) or ("ein " + dr)
            self.bi = (self.bi + [{"n": nm, "t": t, "g": gid, "d": dr, "e": em, "p": ph}])[-30:]
            prev = self.bc.get(gid, {})
            self.bc[gid] = {"n": nm, "c": int(prev.get("c", 0)) + 1, "t": t, "e": em}
            return "beer"
        if typ == "vote" and data.get("u"):
            u = clean(data.get("u"), 160)
            if u != self.vu:
                self.vu, self.up, self.down = u, [], []
            self.vq = clean(data.get("q"), 60)
            self.up = [x for x in self.up if x != gid]
            self.down = [x for x in self.down if x != gid]
            if data.get("v") == "up":
                self.up.append(gid)
            elif data.get("v") == "down":
                self.down.append(gid)
            return "vote"
        return None

    def need(self):
        # Mehrheit aller Gäste der letzten 2 Stunden – nicht nur derer, die gerade die Seite offen haben
        return max(2, -(-self.present() // 2))

    def drinks_stale(self):
        """Letzte Bestellung länger als 12 h her → Ranking gilt als neue Party (leer)."""
        newest = max([x.get("t", 0) for x in self.bi] + [0])
        return bool(self.bi) and now() - newest > 43200

    def reset(self, what):
        if what == "drinks":
            self.bi, self.bc = [], {}
        elif what == "wishes":
            self.w, self.bo, self.vu, self.vq, self.up, self.down = [], [], "", "", [], []

    def wishes_json(self):
        if self.drinks_stale():
            self.reset("drinks")
        bc = sorted(self.bc.values(), key=lambda x: x.get("c", 0), reverse=True)
        return {
            "w": self.w[-30:], "bo": self.bo[-15:], "bi": self.bi[-10:],
            "bc": bc[:8], "bt": sum(int(x.get("c", 0)) for x in bc),
            "vote": {"u": self.vu, "up": len(self.up), "down": len(self.down), "need": self.need()},
        }

    def guests_json(self):
        n = self.guest_names()
        return {"c": len(n), "n": n}


PARTY = Party()


# ---------------------------------------------------------------- Home Assistant
async def ha_call(session, domain, service, data):
    if not SUP_TOKEN:
        log.warning("Kein Supervisor-Token – %s.%s nicht möglich", domain, service)
        return
    try:
        async with session.post(f"{HA_HTTP}/services/{domain}/{service}", json=data,
                                headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=15) as r:
            if r.status >= 400:
                log.warning("HA %s.%s -> %s %s", domain, service, r.status, await r.text())
            else:
                log.info("HA %s.%s ausgeführt", domain, service)
    except Exception as e:
        log.warning("HA %s.%s fehlgeschlagen: %s", domain, service, e)


async def run_script(session, entity):
    if not setting("effects", True):
        return
    entity = (entity or "").strip()
    if entity.startswith("script."):
        await ha_call(session, "script", "turn_on", {"entity_id": entity})


# Lernkarte: Sprache der Benachrichtigungen
# Die Seiten übersetzen sich selbst (i18n.js). Benachrichtigungen aufs Handy verschickt aber das Add-on – es muss also
# wissen, welche Sprache der Gastgeber nutzt. Die Jukebox meldet sie (Einstellung "lang"); ohne Meldung bleibt es Deutsch.
EN_TEXT = {
    "Nachschub": "Refill", "möchte": "would like", "möchte die Musik mitsteuern": "wants to co-control the music",
    "Erlauben": "Allow", "Ablehnen": "Decline", "Jetzt abspielen": "Play now", "🎙️ Neue Folge: ": "🎙️ New episode: ",
    "Jukebox-Update ": "Jukebox update ", "Neue Version verfügbar – App am Handy öffnen und installieren.": "New version available – open the app on your phone and install it.",
    "ein Bier": "a beer", "ein Weizen": "a wheat beer", "ein Radler": "a shandy", "einen Wein": "a glass of wine",
    "einen Sekt": "a glass of sparkling wine", "einen Cocktail": "a cocktail", "einen Schnaps": "a shot", "eine Cola": "a cola",
    "ein Wasser": "a water", "einen Kaffee": "a coffee",
}


def L(text):
    """Text in der Sprache des Gastgebers (Deutsch, oder Englisch wenn so eingestellt und bekannt)."""
    return EN_TEXT.get(text, text) if SETTINGS.get("lang") == "en" else text


async def notify_drink(session, x):
    """Nachschub-Meldung an einen oder mehrere notify-Dienste (durch Komma getrennt), Android und iPhone."""
    for svc in [v.strip() for v in (OPT.get("notify_service") or "").split(",")]:
        if not svc.startswith("notify."):
            continue
        await ha_call(session, "notify", svc.split(".", 1)[1], {
            "title": f"{x.get('e', '🍺')} {L('Nachschub')}",
            "message": f"{x.get('n')} {L('möchte')} {L(str(x.get('p') or ''))}",
            "data": {
                "tag": f"party_nachschub_{x.get('g')}",          # Android + iPhone: ersetzt die vorige Meldung desselben Gastes
                "channel": "Party", "color": "#ffb020",          # nur Android
                "push": {"sound": "default", "interruption-level": "time-sensitive"},  # nur iPhone/Apple Watch
            },
        })


# ---------------------------------------------------------------- Räume: Auto-Beitritt per Bewegungsmelder
NON_MUSIC = ("tv", "hdmi", "line_in", "linein", "line-in", "optical", "spdif", "aux", "toslink")
ROOM_RT = {}  # Laufzeit je Raum: last, on_since, off_since, joined, left, lock_set


def rooms():
    return [r for r in (SETTINGS.get("rooms") or []) if isinstance(r, dict) and r.get("id")]


def clean_room(r):
    try:
        return {
            "id": str(r.get("id") or "r%d" % int(time.time() * 1000))[:40],
            "name": str(r.get("name") or "Raum")[:40],
            "player": str(r.get("player") or "")[:120],
            "sensor": str(r.get("sensor") or "")[:120],
            "lock_entity": str(r.get("lock_entity") or "")[:120],
            "cond": str(r.get("cond") or "")[:160],
            "leave_min": max(0, min(240, int(r.get("leave_min", 5)))),
            "lock_min": max(5, min(1440, int(r.get("lock_min", 60)))),
            "enabled": r.get("enabled", True) is not False,
        }
    except Exception:
        return None


async def ha_states(session, ids):
    out = {}
    if not SUP_TOKEN:
        return out

    async def one(eid):
        try:
            async with session.get(f"{HA_HTTP}/states/{eid}", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=8) as r:
                if r.status == 200:
                    out[eid] = await r.json()
        except Exception:
            pass
    await asyncio.gather(*[one(e) for e in set(ids) if e])
    return out


def cond_ok(cond, st):
    """'sensor.x=wert' bzw. 'sensor.x!=wert' – leer = immer erfüllt."""
    c = (cond or "").strip()
    if not c:
        return True
    neg = "!=" in c
    ent, _, val = c.partition("!=" if neg else "=")
    cur = (st.get(ent.strip()) or {}).get("state")
    if cur is None:
        return False
    hit = str(cur).lower() in [v.strip().lower() for v in val.split(",")]
    return not hit if neg else hit


def room_forever(r):
    """Dauerhaft aus: Der Raum tritt nie von selbst bei, bis die Sperre von Hand aufgehoben wird (gilt auch bei Sperre über Home Assistant)."""
    return r["id"] in (SETTINGS.get("room_locks_forever") or [])


def room_locked(r, st):
    if room_forever(r):
        return True
    if r.get("lock_entity"):
        return (st.get(r["lock_entity"]) or {}).get("state") == "on"
    return (SETTINGS.get("room_locks") or {}).get(r["id"], 0) > time.time()


def lock_left(r, st):
    if room_forever(r):
        return None
    if r.get("lock_entity"):
        a = (st.get(r["lock_entity"]) or {})
        if a.get("state") != "on":
            return None
        tm = "timer." + r["lock_entity"].split(".", 1)[1]
        t = st.get(tm) or {}
        fa = (t.get("attributes") or {}).get("finishes_at")
        if fa:
            try:
                from datetime import datetime
                return max(0, int((datetime.fromisoformat(fa).timestamp() - time.time()) / 60 + 0.5))
            except Exception:
                return None
        return None
    u = (SETTINGS.get("room_locks") or {}).get(r["id"], 0)
    return max(0, int((u - time.time()) / 60 + 0.5)) if u > time.time() else None


def is_music(p):
    src = str(p.get("active_source") or "")
    return not src or src == p.get("player_id") or not any(x in src.lower() for x in NON_MUSIC)


def pstate(p):
    return (p or {}).get("playback_state") or (p or {}).get("state") or "idle"


async def pick_leader(session, players, room_pid):
    want = await resolve_player(session)
    cand = [p for p in players if p.get("player_id") != room_pid and not p.get("synced_to")
            and p.get("available", True) and pstate(p) == "playing" and is_music(p)]
    for p in cand:
        if want and p.get("player_id") == want:
            return p
    cand.sort(key=lambda p: -len(p.get("group_members") or []))
    return cand[0] if cand else None


async def room_join(session, r):
    players = await MAC.cmd(session, "players/all") or []
    by = {p.get("player_id"): p for p in players}
    me = by.get(r["player"])
    if not me or me.get("available") is False:
        return
    if me.get("synced_to"):
        return  # schon in einer Gruppe
    if pstate(me) in ("playing", "paused") and is_music(me) and len(me.get("group_members") or []) <= 1:
        return  # im Raum läuft eigene Musik
    lead = await pick_leader(session, players, r["player"])
    if not lead:
        return
    await MAC.cmd(session, "players/cmd/group", {"player_id": r["player"], "target_player": lead["player_id"]})
    ROOM_RT.setdefault(r["id"], {})["joined"] = time.time()
    log.info("Auto-Beitritt: %s → %s", r["name"], lead.get("display_name") or lead.get("name") or lead["player_id"])


async def room_leave(session, r, why):
    players = await MAC.cmd(session, "players/all") or []
    by = {p.get("player_id"): p for p in players}
    me = by.get(r["player"])
    if not me or not me.get("synced_to"):
        return
    lead = by.get(me["synced_to"]) or {}
    if lead and not is_music(lead):
        return  # z. B. TV-Ton an der Soundbar – nicht anfassen
    await MAC.cmd(session, "players/cmd/ungroup", {"player_id": r["player"]})
    log.info("Auto-Beitritt: %s verlässt die Gruppe (%s)", r["name"], why)


async def set_room_lock(session, r, on, forever=False):
    rt = ROOM_RT.setdefault(r["id"], {})
    rt["lock_set"] = time.time()
    fl = SETTINGS.setdefault("room_locks_forever", [])
    if on and forever:
        if r["id"] not in fl:
            fl.append(r["id"])
        save_settings()
        try:
            await room_leave(session, r, "dauerhaft aus")
        except Exception as e:
            log.info("Raum %s trennen: %s", r["name"], e)
        return
    if r["id"] in fl:                                                # Sperre aufheben (oder zeitlich sperren) beendet „dauerhaft aus“
        fl.remove(r["id"])
        save_settings()
    if r.get("lock_entity"):
        dom = r["lock_entity"].split(".", 1)[0]
        await ha_call(session, dom if dom in ("switch", "input_boolean") else "homeassistant",
                      "turn_on" if on else "turn_off", {"entity_id": r["lock_entity"]})
    else:
        locks = SETTINGS.setdefault("room_locks", {})
        locks[r["id"]] = time.time() + r["lock_min"] * 60 if on else 0
        save_settings()
    if on:
        try:
            await room_leave(session, r, "gesperrt")
        except Exception as e:
            log.info("Raum %s trennen: %s", r["name"], e)


async def party_keep_loop(app):
    """Party: Musik geht nie aus. Läuft der vorletzte Song (nur noch einer danach), ohne Endlosschleife
    und ohne Autoplay, schaltet das Add-on Autoplay ein – Music Assistant hängt dann ähnliche Songs an.
    Nur während einer Party (Gäste online oder TV-Anzeige aktiv), abschaltbar ("keep_music")."""
    session = app["session"]
    while True:
        await asyncio.sleep(15)
        try:
            PARTY.expire()
            tv = TV_PLAYER["pid"] if now() - TV_PLAYER["t"] < 180 else ""
            if not (PARTY.present() or tv) or not setting("keep_music", True) or not OPT.get("ma_token"):
                continue
            pid = tv or await resolve_player(session) or PARTY.vq
            if not pid:
                continue
            q = await MAC.cmd(session, "player_queues/get_active_queue", {"player_id": pid}) or {}
            if q.get("state") != "playing" or not q.get("queue_id"):
                continue
            left = int(q.get("items") or 0) - int(q.get("current_index") or 0) - 1
            if left <= 1 and str(q.get("repeat_mode") or "off") == "off" and \
                    not (q.get("autoplay_enabled") or q.get("dont_stop_the_music_enabled")):
                await MAC.cmd(session, "player_queues/autoplay", {"queue_id": q["queue_id"], "autoplay_enabled": True})
                log.info("Party: nur noch %d Song(s) in %s – Autoplay eingeschaltet", left + 1, q["queue_id"])
        except Exception as e:
            log.info("Party-Musik-Wächter: %s", e)


async def rooms_loop(app):
    session = app["session"]
    n = 0
    while True:
        await asyncio.sleep(2)
        rs = [r for r in rooms() if r.get("enabled") and r.get("player") and r.get("sensor")]
        if not rs or not SUP_TOKEN or not OPT.get("ma_token"):
            continue
        n += 1
        ids = []
        for r in rs:
            ids += [r["sensor"], r.get("lock_entity"), (r.get("cond") or "").split("!=")[0].split("=")[0].strip()]
        try:
            st = await ha_states(session, ids)
        except Exception:
            continue
        now = time.time()
        for r in rs:
            rt = ROOM_RT.setdefault(r["id"], {})
            s_on = (st.get(r["sensor"]) or {}).get("state") == "on"
            if rt.get("last") is None:  # erster Blick nach dem Start: nur merken, nichts auslösen
                rt["last"], rt["handled"], rt["left"] = s_on, True, True
            elif s_on != rt.get("last"):
                rt["last"] = s_on
                if s_on:
                    rt["on_since"], rt["handled"] = now, False
                else:
                    rt["off_since"], rt["left"] = now, False
            lk = room_locked(r, st)
            lk_edge = lk and rt.get("locked_last") is False  # None beim Start → kein Auslösen
            rt["locked_last"] = lk
            try:
                if lk_edge and r.get("lock_entity"):  # Sperre kam von außen (z. B. Alexa, Taster) → Box trennen
                    rt["lock_set"] = now
                    await room_leave(session, r, "gesperrt")
                if s_on and not rt.get("handled") and now - rt.get("on_since", now) >= 2:
                    rt["handled"] = True
                    if not lk and cond_ok(r.get("cond"), st):
                        await room_join(session, r)
                if not s_on and r["leave_min"] > 0 and not rt.get("left") and rt.get("off_since") \
                        and now - rt["off_since"] >= r["leave_min"] * 60:
                    rt["left"] = True
                    await room_leave(session, r, "keine Bewegung")
                # von Hand dazugeholt, obwohl gesperrt → Sperre aufheben (nur eigene Sperre)
                if not r.get("lock_entity") and n % 5 == 0 and lk and now - rt.get("lock_set", 0) > 20:
                    by = {p.get("player_id"): p for p in (await MAC.cmd(session, "players/all") or [])}
                    if (by.get(r["player"]) or {}).get("synced_to") and now - rt.get("joined", 0) > 20:
                        SETTINGS.setdefault("room_locks", {})[r["id"]] = 0
                        save_settings()
                        log.info("Raum %s von Hand verbunden – Sperre aufgehoben", r["name"])
            except Exception as e:
                log.info("Auto-Beitritt %s: %s", r["name"], e)


async def rooms_info(session):
    rs = rooms()
    ids = []
    for r in rs:
        ids += [r.get("sensor"), r.get("lock_entity")]
        if r.get("lock_entity"):
            ids.append("timer." + r["lock_entity"].split(".", 1)[1])
    st = await ha_states(session, ids) if rs else {}
    out = []
    for r in rs:
        x = dict(r)
        x["locked"] = room_locked(r, st)
        x["left_min"] = lock_left(r, st)
        x["forever"] = room_forever(r)
        x["motion"] = (st.get(r.get("sensor")) or {}).get("state") == "on"
        out.append(x)
    return out


TAG_ASK = {"t": 0.0}
TAG_CACHE = {}   # (Anbieter, Nummer) → {"bpm", "key"} – nur Treffer; ein fehlender Titel kann später noch analysiert werden


def _tags_lookup(items):
    import wavecue
    out = {}
    for cid, keys in items.items():
        for k in keys:
            hit = TAG_CACHE.get(k)
            if hit is None:
                hit = wavecue.load_tags(k[0], k[1])
                if hit:
                    if len(TAG_CACHE) > 4000:
                        TAG_CACHE.clear()
                    TAG_CACHE[k] = hit
            if hit:
                out[cid] = hit
                break
    return out


async def party_tags(request):
    """Tempo und Tonart (Camelot, z. B. „9A“) für Titel der Warteschlange – aus der Klang-Analyse, wo Music Assistant sie
    dem Titel nicht selbst mitgibt. POST {"items": {"<eigene Kennung>": [["anbieter", "nummer"], …]}} → {"tags": {Kennung: {bpm, key}}}"""
    try:
        body = await request.json()
        raw = body.get("items")
    except Exception:
        body, raw = {}, None
    if not isinstance(raw, dict):
        return web.json_response({"ok": False}, status=400)
    items = {}
    for cid, keys in list(raw.items())[:150]:
        ks = [(str(k[0])[:80], str(k[1])[:120]) for k in (keys if isinstance(keys, list) else [])[:8]
              if isinstance(k, list) and len(k) == 2 and k[0] and k[1] is not None]
        if ks:
            items[str(cid)[:200]] = ks
    tags = await asyncio.get_running_loop().run_in_executor(None, _tags_lookup, items)
    # Fehlt etwas, den Helfer anfragen (höchstens alle 5 Minuten): Music Assistant hat den Titel vielleicht gerade erst
    # analysiert, die Daten liegen dann schon dort, aber noch nicht bei uns.
    if not body.get("quiet") and len(tags) < len(items) and time.monotonic() - TAG_ASK["t"] > 300:
        TAG_ASK["t"] = time.monotonic()
        asyncio.create_task(ha_event(request.app["session"], "party_jukebox_analyse_fehlt", {"grund": "Warteschlange", "fehlt": len(items) - len(tags)}))
    return web.json_response({"ok": True, "tags": tags}, headers={"Cache-Control": "no-store"})


async def party_options(request):
    """Einrichtung in der Jukebox (nur Gastgeber): GET = Werte + Auswahl-Listen · POST {values:{…}} = prüfen und speichern."""
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig"}, status=403)
    session, hdr = request.app["session"], {"Cache-Control": "no-store"}
    if request.method == "POST":
        try:
            vals = (await request.json()).get("values")
        except Exception:
            vals = None
        if not isinstance(vals, dict):
            return web.json_response({"ok": False, "error": "values fehlt"}, status=400, headers=hdr)
        store = SETTINGS.setdefault("opt", {})
        clean = {}
        for k, v in vals.items():                      # erst alles prüfen, dann speichern – nie halb
            if k not in UI_OPT:
                continue
            try:
                clean[k] = ui_opt_clean(k, v)
            except ValueError as e:
                return web.json_response({"ok": False, "error": "Ungültiger Wert: %s" % e}, status=400, headers=hdr)
        groups = set()
        for k, v in clean.items():
            if (OPT.get(k) or None) != (v or None) and not (OPT.get(k) == 0 and v == 0):
                groups.add(ui_opt_kind(k)[1])
                log.info("Einrichtung: %s geändert (Jukebox)", k)
            store[k] = OPT[k] = v
        save_settings()
        await light_restart(request.app, groups - {""})
    choices = {"players": [], "notify": [], "boxes": [], "tvs": [], "scripts": [], "switches": []}
    try:
        choices["players"] = sorted(({"id": p.get("player_id"), "name": p.get("display_name") or p.get("name") or p.get("player_id")}
                                     for p in (await MAC.cmd(session, "players/all") or []) if p.get("player_id") and p.get("available", True)),
                                    key=lambda x: str(x["name"]).lower())
    except Exception:
        pass
    if SUP_TOKEN:
        auth = {"Authorization": f"Bearer {SUP_TOKEN}"}
        try:
            async with session.get(f"{HA_HTTP}/services", headers=auth, timeout=15) as r:
                for d in await r.json():
                    if d.get("domain") == "notify":
                        names = sorted(d.get("services") or {})
                        # Handys zuerst – das ist, was fast jeder will; „notify.notify“ und „persistent_notification“ danach
                        choices["notify"] = ["notify." + k for k in names if k.startswith("mobile_app_")] + \
                                            ["notify." + k for k in names if not k.startswith("mobile_app_")]
            async with session.get(f"{HA_HTTP}/states", headers=auth, timeout=15) as r:
                for e in await r.json():
                    eid = e.get("entity_id", "")
                    row = {"id": eid, "name": (e.get("attributes") or {}).get("friendly_name") or eid}
                    dom = eid.split(".")[0]
                    if dom == "script":
                        choices["scripts"].append(row)
                    elif dom in ("input_boolean", "switch"):
                        choices["switches"].append(row)
                    elif dom == "remote":
                        choices["boxes"].append(row)
                    elif dom == "media_player":
                        choices["boxes"].append(row)
                        choices["tvs"].append(row)
        except Exception as e:
            log.info("Einrichtung: Listen aus Home Assistant nicht lesbar (%s)", e)
        # Lesbare Namen der Handys: Der Dienst heißt „notify.mobile_app_max_pixel_7“, das Gerät in Home Assistant
        # „Max Pixel 7“. Die Zuordnung kennt nur Home Assistant selbst – darum einmal per Vorlage erfragen.
        try:
            raw = await ha_template(session, "{% set ns = namespace(d={}) %}{% for e in integration_entities('mobile_app') %}{% set id = device_id(e) %}"
                                    "{% if id %}{% set ns.d = dict(ns.d, **{(device_attr(id,'name')|slugify): (device_attr(id,'name_by_user') or device_attr(id,'name'))}) %}"
                                    "{% endif %}{% endfor %}{{ ns.d|tojson }}")
            names = json.loads(raw) if raw.startswith("{") else {}
            choices["notify_names"] = {"notify.mobile_app_" + k: re.sub(r"\s+", " ", str(v)).strip()[:60] for k, v in names.items() if v}
        except Exception:
            pass
        for k in ("boxes", "tvs", "scripts", "switches"):
            choices[k].sort(key=lambda x: (x["id"].split(".")[0] != "remote", str(x["name"]).lower()))
    vals = {}
    for k in UI_OPT:
        v = OPT.get(k)
        vals[k] = list(v or []) if ui_opt_kind(k)[0] == "lines" else ("" if v is None else v)
    return web.json_response({"ok": True, "values": vals, "choices": choices, "ha": bool(SUP_TOKEN),
                              "default_drinks": list(DEFAULT_DRINKS)}, headers=hdr)


async def party_ha_entities(request):
    """Auswahl-Listen für die Raum-Einstellungen: Bewegungsmelder und Schalter (nur Namen, keine Steuerung)."""
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig"}, status=403)
    if not SUP_TOKEN:
        return web.json_response({"sensors": [], "switches": []})
    try:
        async with request.app["session"].get(f"{HA_HTTP}/states", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=15) as r:
            allst = await r.json()
    except Exception as e:
        return web.json_response({"error": str(e)}, status=502)
    sens, sw = [], []
    for e in allst:
        eid = e.get("entity_id", "")
        a = e.get("attributes") or {}
        nm = a.get("friendly_name") or eid
        if eid.startswith("binary_sensor."):
            dc = a.get("device_class") or ""
            if dc in ("motion", "occupancy", "presence"):
                sens.append({"id": eid, "name": nm, "dc": dc})
        elif eid.startswith(("switch.", "input_boolean.")):
            sw.append({"id": eid, "name": nm})
    sens.sort(key=lambda x: x["name"].lower())
    sw.sort(key=lambda x: x["name"].lower())
    return web.json_response({"sensors": sens, "switches": sw}, headers={"Cache-Control": "no-store"})


# ---------------------------------------------------------------- TV-Ton: Sender / App / Sendung
# Optional (Add-on-Optionen): tv_cast_entity = Cast-Player des TV-Geräts (app_name, media_artist = Sender,
# media_title = Sendung), tv_box_entities = weitere Player (z. B. Android-TV-Box) für den App-Namen,
# tv_logo_index = /local/...js mit {name: datei} und tv_logo_dir = /local/... für Senderlogos.
HA_LOCAL = "http://homeassistant:8123"
TV_LOGOS = {"t": 0, "map": {}}


def _tvnorm(x):
    return re.sub(r"[^a-z0-9äöüß]+", "", (x or "").lower())


def _tvbase(name):
    n = (name or "").strip()
    for rx, fam in ((r"^sky\s*sport\s*bundesliga", "Sky Sport Bundesliga"), (r"^sky\s*sport", "Sky Sport"),
                    (r"^sky\s*cinema", "Sky Cinema"), (r"^dazn", "DAZN"), (r"^magenta\s*sport", "MagentaSport"),
                    (r"^eurosport", "Eurosport")):
        if re.match(rx, n, re.I):
            return fam
    n = re.sub(r"\s+(u?hd|4k)$", "", n, flags=re.I)
    return re.sub(r"\s+\d+$", "", n).strip()


async def _tv_logo(session, channel):
    idx = (OPT.get("tv_logo_index") or "").strip()
    if not idx or not channel:
        return ""
    if time.time() - TV_LOGOS["t"] > 3600:
        TV_LOGOS["t"] = time.time()
        try:
            async with session.get(HA_LOCAL + idx, timeout=10) as r:
                txt = await r.text()
            m = re.search(r"\{.*\}", txt, re.S)
            TV_LOGOS["map"] = json.loads(m.group(0)) if m else {}
        except Exception as e:
            log.info("Senderlogos nicht lesbar: %s", e)
    mp = TV_LOGOS["map"]
    for k in (channel, re.sub(r"\s+(u?hd|4k)$", "", channel, flags=re.I), _tvbase(channel)):
        f = mp.get(_tvnorm(k))
        if f:
            return "party/tvimg?l=" + quote(f)
    # unscharf: Füllwörter weg, dann gleich bzw. längster enthaltener Name ("MDR-Fernsehen Thüringen" → "MDR Thüringen")
    fill = re.compile(r"(fernsehen|television|channel|deutschland|germany|international|uhd|hd|tv)")
    key = fill.sub("", _tvnorm(channel))
    best = None
    if len(key) >= 2:
        for k, f in mp.items():
            ks = fill.sub("", k)
            if ks == key:
                best = (99, f); break
            if len(ks) >= 4 and (ks in key or key in ks) and (not best or len(ks) > best[0]):
                best = (len(ks), f)
    return "party/tvimg?l=" + quote(best[1]) if best else ""


TV_APPS = {"com.netflix.ninja": "Netflix", "com.wbd.stream": "HBO Max", "com.google.android.youtube.tv": "YouTube",
           "com.disney.disneyplus": "Disney+", "com.amazon.amazonvideo.livingroom": "Prime Video", "com.dazn": "DAZN",
           "de.sky.online": "WOW", "com.spotify.tv.android": "Spotify", "com.aspiro.tidal": "TIDAL",
           "de.swr.avp.ard.tv": "ARD Mediathek", "com.zdf.android.mediathek": "ZDF", "com.apple.atve.androidtv.appletv": "Apple TV",
           "de.rtli.tvnow": "RTL+", "de.prosiebensat1digital.seventv": "Joyn", "tv.arte.plus7": "arte", "tv.pluto.android": "Pluto TV",
           "com.telekom.androidtv.sport": "MagentaSport", "com.cbs.ca": "Paramount+", "com.amazon.music.tv": "Amazon Music",
           "de.telekom.magentatv.atv": "MagentaTV", "com.google.android.apps.tv.launcherx": "Startseite",
           "com.plexapp.android": "Plex", "org.xbmc.kodi": "Kodi"}


# App-Logos (Simple Icons, im Browser geladen); fehlt eins, bleibt das Bild leer
TV_ICONS = {"Netflix": "netflix", "YouTube": "youtube", "DAZN": "dazn", "Spotify": "spotify", "TIDAL": "tidal",
            "Prime Video": "primevideo", "Apple TV": "appletv", "HBO Max": "hbo", "Paramount+": "paramountplus",
            "Plex": "plex", "Kodi": "kodi", "ZDF": "zdf", "arte": "arte", "Amazon Music": "amazonmusic", "WOW": "sky",
            "MagentaSport": "telekom", "MagentaTV": "telekom", "Pluto TV": "plutotv", "Joyn": "joyn", "RTL+": "rtl"}


def _applogo(name):
    slug = TV_ICONS.get(name)
    return f"https://cdn.simpleicons.org/{slug}/white" if slug else ""  # weiß auf dunkler Fläche (DAZN & Co. sind hell)


def _appname(x):
    x = (x or "").strip()
    if x in TV_APPS:
        return TV_APPS[x]
    if re.match(r"^[a-z0-9_]+(\.[a-z0-9_]+)+$", x):  # Paketname → letzter sinnvoller Teil
        parts = [p for p in x.split(".") if p not in ("com", "de", "tv", "android", "atv", "app", "mobile")]
        return (parts[-1] if parts else x).capitalize()
    return x


async def _ha_state(session, eid):
    if not eid or not SUP_TOKEN:
        return None
    try:
        async with session.get(f"{HA_HTTP}/states/{eid}", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=8) as r:
            return await r.json() if r.status == 200 else None
    except Exception:
        return None


SWITCH_RE = re.compile(r"^(switch|input_boolean)\.[a-z0-9_]+$")

# ---------------------------------------------------------------- Party an → TV-App starten
# Lernkarte: Was passiert beim Einschalten des Party-Plugins?
# Nur beim Wechsel von AUS auf AN (nicht bei einem Neustart von Fernseher, Box oder Add-on):
# 1. Ist ein Fernseher eingetragen (tv_power_entity) und der ist aus → nichts tun.
# 2. Die TV-App auf der Box starten (tv_start_entity). Je nach Einbindung der Box in Home Assistant:
#    - remote.…                      → remote.turn_on mit activity = App-Paket          (Android TV Remote)
#    - media_player.… (Android TV Remote) → media_player.play_media, Art "app"
#    - media_player.… (ADB / Fire TV)     → media_player.select_source, Quelle = App-Paket
# 3. Zusätzlich ein eigenes Skript (script_party_on), z. B. für Eingang oder Licht. Beim Ausschalten: script_party_off.
# Alles davon braucht Home Assistant – ohne Einträge in der Add-on-Konfiguration passiert nichts.
TV_OFF_STATES = ("off", "unavailable", "unknown", "standby")
ENTITY_RE = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")


async def ha_template(session, tpl):
    if not SUP_TOKEN:
        return ""
    try:
        async with session.post(f"{HA_HTTP}/template", json={"template": tpl},
                                headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=8) as r:
            return (await r.text()).strip() if r.status == 200 else ""
    except Exception:
        return ""


async def party_switched(session, on):
    """Party-Plugin wurde in der Jukebox umgeschaltet (nur echte Wechsel landen hier)."""
    PLUGIN_ON.update(t=time.monotonic(), on=on)
    if not on:
        await light_pause(session, "Party-Plugin ausgeschaltet")
    script = str(OPT.get("script_party_on" if on else "script_party_off") or "").strip()
    if script.startswith("script."):
        await ha_call(session, "script", "turn_on", {"entity_id": script})
    box = str(OPT.get("tv_start_entity") or "").strip()
    if not on or not box:
        return
    if not ENTITY_RE.match(box) or box.split(".")[0] not in ("remote", "media_player"):
        log.warning("TV-App starten: '%s' ist keine remote.- oder media_player.-Entität", box)
        return
    tv = str(OPT.get("tv_power_entity") or "").strip()
    if tv:
        st = await _ha_state(session, tv)
        state = (st or {}).get("state")
        if state is None or state in TV_OFF_STATES:
            log.info("TV-App nicht gestartet: Fernseher %s ist %s", tv, state or "nicht lesbar")
            return
    # Die TV-App kommt nicht aus dem Play Store – solche Apps startet die Android-TV-Fernbedienung nicht über den
    # Paketnamen, sondern nur über einen Link, den die App kennt (jukeit://tv, ab TV-App 0.1.16).
    if await tv_launch(session, box, str(OPT.get("tv_app_package") or "").strip() or "jukeit://tv"):
        log.info("Party an: TV-App auf %s gestartet", box)


async def tv_launch(session, box, pkg):
    """App auf der TV-Box öffnen (Link oder Paketname), je nach Einbindung der Box. False = diese Box kann das nicht."""
    link = "://" in pkg
    if box.startswith("remote."):
        await ha_call(session, "remote", "turn_on", {"entity_id": box, "activity": pkg})
    elif (await ha_template(session, "{{ '%s' in integration_entities('androidtv_remote') }}" % box)).lower() == "true":
        await ha_call(session, "media_player", "play_media", {"entity_id": box, "media_content_type": "url" if link else "app", "media_content_id": pkg})
    elif link:
        log.info("TV-App nicht gestartet: %s kann keine Links öffnen – bitte unter „Party an – App-Paket“ den Paketnamen eintragen", box)
        return False
    else:
        await ha_call(session, "media_player", "select_source", {"entity_id": box, "source": pkg})
    return True


async def party_switches(request):
    """Ausgewählte HA-Schalter mit Zustand (nur Gastgeber) – Jukebox-Einstellungen und Android Auto."""
    if not is_co(request):
        return web.json_response({"ok": False}, status=403)
    out = []
    for eid in SETTINGS.get("switches") or []:
        st = await _ha_state(request.app["session"], eid)
        out.append({"id": eid, "name": ((st or {}).get("attributes") or {}).get("friendly_name") or eid,
                    "state": (st or {}).get("state") or "unavailable"})
    return web.json_response({"switches": out}, headers={"Cache-Control": "no-store"})


async def party_switch(request):
    """Einen der ausgewählten Schalter ein-/ausschalten (nur Gastgeber, nur Schalter aus der Liste)."""
    if not is_co(request):
        return web.json_response({"ok": False}, status=403)
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    eid = str(data.get("entity_id") or "")
    if eid not in (SETTINGS.get("switches") or []) or not SUP_TOKEN:
        return web.json_response({"ok": False, "error": "unbekannter Schalter"}, status=404)
    svc = "turn_on" if data.get("on") else "turn_off"
    try:
        async with request.app["session"].post(f"{HA_HTTP}/services/homeassistant/{svc}", json={"entity_id": eid},
                                               headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=10) as r:
            ok = r.status < 300
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=502)
    log.info("Schalter %s: %s", eid, "an" if data.get("on") else "aus")
    return web.json_response({"ok": ok})


async def party_presence(request):
    """Wer ist zuhause? Personen aus Home Assistant (nur Gastgeber) – z. B. für die Android-App."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    if not SUP_TOKEN:
        return web.json_response({"persons": []})
    try:
        async with request.app["session"].get(f"{HA_HTTP}/states", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=10) as r:
            allst = await r.json()
    except Exception as e:
        return web.json_response({"error": str(e)}, status=502)
    out = [{"id": e["entity_id"], "name": (e.get("attributes") or {}).get("friendly_name") or e["entity_id"], "state": e.get("state")}
           for e in allst if e.get("entity_id", "").startswith("person.") and e.get("state") not in ("unavailable", "unknown")]
    return web.json_response({"persons": out}, headers={"Cache-Control": "no-store"})


# Lernkarte: Die TV-App auf der Box meldet, was dort läuft (Titel, Position, Gesamtlänge) –
# aus Androids Mediensitzungen. So kennt die Jukebox im TV-Modus Laufzeit und Restzeit.
TVMEDIA = {}   # letzte Meldung + Empfangszeit
TVART = {"key": "", "type": "", "data": b""}   # Bild der laufenden Sendung (Poster/Cover), von der TV-App
TVMEDIA_LOG = {}
TVCMD = []                                     # Befehle an die TV-App (Spulen …), abgeholt per Long-Poll
TVCMD_EV = asyncio.Event()


def _lan(request):
    ip = (request.remote or "").strip()
    return bool(re.match(r"(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|127\.)", ip))


async def party_tvmedia(request):
    if not (_lan(request) or is_host(request)):
        return web.json_response({"ok": False}, status=403)
    try:
        j = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    TVMEDIA.clear()
    if isinstance(j, dict) and j.get("pkg"):
        TVMEDIA.update({k: j.get(k) for k in ("pkg", "state", "pos", "dur", "speed", "title", "sub", "meta")})
        sig = f'{j.get("pkg")}|{j.get("title")}'
        if sig != TVMEDIA_LOG.get("sig"):
            TVMEDIA_LOG["sig"] = sig
            log.info("TV-App meldet %s: %s", j.get("pkg"), json.dumps(j.get("meta") or {}, ensure_ascii=False)[:600])
        TVMEDIA["at"] = time.time()
    need = bool(TVMEDIA) and TVART.get("key") != (TVMEDIA.get("title") or "")
    return web.json_response({"ok": True, "needArt": need})


def _tvmedia_now():
    """Letzte Meldung der TV-App, Position auf jetzt hochgerechnet (nur wenn frisch)."""
    m = TVMEDIA
    if not m or time.time() - m.get("at", 0) > 45:
        return None
    pos = float(m.get("pos") or 0) / 1000
    if m.get("state") == "playing":
        pos += (time.time() - m["at"]) * float(m.get("speed") or 1)
    dur = float(m.get("dur") or 0) / 1000
    if dur > 0:
        pos = min(pos, dur)
    return {"pos": round(pos, 1), "dur": round(dur, 1), "state": m.get("state"), "title": m.get("title") or "",
            "sub": m.get("sub") or "", "pkg": m.get("pkg") or "", "meta": m.get("meta") or {}}


async def party_tvart_post(request):
    """TV-App schickt das Bild der laufenden Sendung (JPEG/PNG), Kopfzeile X-Key = Titel."""
    if not (_lan(request) or is_host(request)):
        return web.json_response({"ok": False}, status=403)
    data = await request.read()
    if not data or len(data) > 2 * 1024 * 1024:
        return web.json_response({"ok": False}, status=400)
    TVART.update({"key": unquote_plus(request.headers.get("X-Key", "")), "type": request.content_type or "image/jpeg", "data": data,
                  "icon": request.headers.get("X-Kind") == "icon"})
    return web.json_response({"ok": True})


async def party_tvart_get(request):
    if not is_host(request):
        raise web.HTTPForbidden()
    if not TVART["data"]:
        raise web.HTTPNotFound()
    return web.Response(body=TVART["data"], content_type=TVART["type"], headers={"Cache-Control": "max-age=3600"})


async def party_tvcmd(request):
    """Long-Poll der TV-App: wartet bis zu 25 s auf einen Befehl (z. B. Spulen)."""
    if not (_lan(request) or is_host(request)):
        return web.json_response({"ok": False}, status=403)
    if not TVCMD:
        TVCMD_EV.clear()
        try:
            await asyncio.wait_for(TVCMD_EV.wait(), 25)
        except asyncio.TimeoutError:
            pass
    cmds = TVCMD[:]
    TVCMD.clear()
    return web.json_response({"cmds": cmds})


async def party_tvctl(request):
    """TV-Modus: Play/Pause an der TV-Box (erste Box aus tv_box_entities, z. B. Magenta-Box), Spulen über die TV-App."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if isinstance(body, dict) and body.get("a") == "seek":
        try:
            pos = max(0.0, float(body.get("pos")))
        except (TypeError, ValueError):
            return web.json_response({"ok": False}, status=400)
        TVCMD.append({"a": "seek", "pos": int(pos * 1000)})
        TVCMD_EV.set()
        if TVMEDIA:
            TVMEDIA.update({"pos": pos * 1000, "at": time.time()})
        return web.json_response({"ok": True})
    boxes = [x.strip() for x in str(OPT.get("tv_box_entities") or "").split(",") if x.strip()]
    if not boxes:
        return web.json_response({"ok": False, "error": "keine TV-Box eingestellt"}, status=400)
    await ha_call(request.app["session"], "media_player", "media_play_pause", {"entity_id": boxes[0]})
    m = TVMEDIA
    if m:   # sofort umdrehen, die TV-App bestätigt ein paar Sekunden später
        cur = _tvmedia_now()
        if cur:
            m.update({"pos": cur["pos"] * 1000, "at": time.time(), "state": "paused" if m.get("state") == "playing" else "playing"})
    return web.json_response({"ok": True})


async def party_tvnow(request):
    if not is_co(request):
        return web.json_response({"ok": False}, status=403)
    session = request.app["session"]
    out = {}
    cast = (OPT.get("tv_cast_entity") or "").strip()
    st = await _ha_state(session, cast)
    if st and st.get("state") in ("playing", "paused", "idle", "buffering", "on"):
        a = st.get("attributes") or {}
        app, artist, title = _appname(a.get("app_name") or ""), a.get("media_artist") or "", a.get("media_title") or ""
        if app and re.search(r"magenta", app, re.I) and artist:
            out = {"title": title or artist, "sub": artist, "app": "MagentaTV", "channel": artist}
        elif app and (title or artist):
            out = {"title": title or artist, "sub": artist if title else "", "app": app}
        elif app:
            out = {"title": app, "sub": "", "app": app}
        if out and a.get("entity_picture"):
            out["img"] = "party/tvimg?e=" + quote(cast)
    if not out:
        for eid in [x.strip() for x in str(OPT.get("tv_box_entities") or "").split(",") if x.strip()]:
            b = await _ha_state(session, eid)
            if not b or b.get("state") in ("off", "unavailable", "standby"):
                continue
            a = b.get("attributes") or {}
            app = _appname(a.get("app_name") or a.get("app_id") or a.get("source") or "")
            if app:
                out = {"title": a.get("media_title") or app, "sub": app if a.get("media_title") else (a.get("friendly_name") or ""), "app": app}
                break
    tm = _tvmedia_now()
    if tm and tm["state"] in ("playing", "paused"):
        # Manche Apps melden statt der Sendung nur ihren Namen (Prime Video: "PrimeVideo") → kein echter Titel
        norm = lambda x: re.sub(r"[^a-z0-9]", "", (x or "").lower())
        raw = tm["title"] or ""   # Schlüssel des Bildes von der TV-App
        if norm(tm["title"]) and norm(tm["title"]) in (norm(_appname(tm["pkg"])), norm(out.get("app"))):
            tm["title"], tm["sub"] = "", ""
        if not out:
            app = _appname(tm["pkg"])
            out = {"title": tm["title"] or app, "sub": tm["sub"] if tm["title"] else "", "app": app}
        elif tm["title"] and out.get("title") == out.get("app"):
            out.update({"title": tm["title"], "sub": tm["sub"]})
        out.update({"pos": tm["pos"], "dur": tm["dur"], "pstate": tm["state"]})
        if request.query.get("meta"):
            out["meta"] = tm["meta"]
        if TVART["data"] and TVART["key"] == raw:
            u = "party/tvart?k=" + hashlib.md5(TVART["data"]).hexdigest()[:10]
            if TVART.get("icon"):   # Banner/Symbol der App von der Box: zuverlässiger als das Logo aus dem Netz
                if not out.get("img") and not out.get("channel"):
                    out["logo"], out["dark"] = u, True
                    out["applogo"] = True
            else:
                out["art"] = u
    if out.get("channel"):
        out["logo"] = await _tv_logo(session, out["channel"])
    if out and not out.get("logo") and not out.get("img"):
        out["logo"] = _applogo(out.get("app", ""))
        out["dark"] = True
    return web.json_response(out, headers={"Cache-Control": "no-store"})


# Lernkarte: Spielt die Sonos gerade den Fernseher?
# MA meldet den TV-Eingang nicht immer. Die Sonos selbst weiß es: über ihre lokale UPnP-Schnittstelle
# (Port 1400) liefert GetMediaInfo die aktuelle Quelle – "x-sonos-htastream:…" = TV-Eingang (HDMI/optisch).
SONOS_TV = {}   # ip → (Zeit, Ergebnis) – 4 s merken, damit mehrere Handys die Box nicht dauernd fragen


async def party_sonostv(request):
    if not is_co(request):                    # fragt ein Gerät im Heimnetz ab – nur für Gastgeber und Mitsteuerer
        return web.json_response({"tv": None}, status=403)
    ip = (request.query.get("ip") or "").strip()
    if not re.fullmatch(r"(10|192\.168|172\.(1[6-9]|2\d|3[01]))(\.\d{1,3}){2,3}", ip):
        return web.json_response({"tv": None}, status=400)
    hit = SONOS_TV.get(ip)
    if hit and now() - hit[0] < 4:
        return web.json_response({"tv": hit[1]})
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            '<u:GetMediaInfo xmlns:u="urn:schemas-upnp-org:service:AVTransport:1"><InstanceID>0</InstanceID>'
            '</u:GetMediaInfo></s:Body></s:Envelope>')
    tv = None
    try:
        async with request.app["session"].post(
                f"http://{ip}:1400/MediaRenderer/AVTransport/Control", data=body, timeout=aiohttp.ClientTimeout(total=3),
                headers={"Content-Type": 'text/xml; charset="utf-8"',
                         "SOAPACTION": '"urn:schemas-upnp-org:service:AVTransport:1#GetMediaInfo"'}) as r:
            t = await r.text()
        m = re.search(r"<CurrentURI>([^<]*)</CurrentURI>", t)
        tv = bool(m and m.group(1).startswith("x-sonos-htastream:"))
    except Exception as e:
        log.debug("Sonos %s: %s", ip, e)
    SONOS_TV[ip] = (now(), tv)
    return web.json_response({"tv": tv}, headers={"Cache-Control": "no-store"})


async def party_tvimg(request):
    """Bilder für die TV-Anzeige: Senderlogo aus /local oder Bild des Cast-Players (über HA, mit Token)."""
    if not is_host(request):
        raise web.HTTPForbidden()
    session = request.app["session"]
    url, headers = None, {}
    lf = request.query.get("l")
    if lf and "/" not in lf and ".." not in lf:
        d = (OPT.get("tv_logo_dir") or "").strip().rstrip("/")
        if d:
            url = HA_LOCAL + d + "/" + quote(lf)
    e = request.query.get("e")
    if e and e == (OPT.get("tv_cast_entity") or "").strip():
        st = await _ha_state(session, e)
        pic = ((st or {}).get("attributes") or {}).get("entity_picture") or ""
        if pic.startswith("/"):
            url, headers = HA_LOCAL + pic, {"Authorization": f"Bearer {SUP_TOKEN}"}
        elif pic.startswith("http"):
            url = pic
    if not url:
        raise web.HTTPNotFound()
    try:
        async with session.get(url, headers=headers, timeout=10) as r:
            body = await r.read()
            return web.Response(body=body, status=r.status, content_type=r.content_type or "image/png",
                                headers={"Cache-Control": "max-age=300"})
    except Exception:
        raise web.HTTPNotFound()


# ---------------------------------------------------------------- Music Assistant
async def discover_ma(session):
    """MA-Adresse: Option, sonst MA-Add-on über den Supervisor finden, sonst Host:8095."""
    u = (OPT.get("ma_url") or "").strip().rstrip("/")
    if u and not re.fullmatch(r"(https?://)?[A-Za-z0-9.\-]+(:\d+)?", u):
        # z. B. vom Browser automatisch eingetragener Benutzername ("Admin")
        log.warning("Music-Assistant-Adresse '%s' ist keine gültige Adresse – wird ignoriert, suche automatisch", u)
        u = ""
    if u and "." not in u and "://" not in u and u.lower() not in ("localhost",):
        log.warning("Music-Assistant-Adresse '%s' sieht nicht nach Host/IP aus – wird ignoriert, suche automatisch", u)
        u = ""
    if u:
        # Nachsichtig: "192.168.1.10" → "http://192.168.1.10:8095"
        if "://" not in u:
            u = "http://" + u
        if not re.search(r":\d+$", u.split("://", 1)[1]):
            u += ":8095"
        return u
    if SUP_TOKEN:
        try:
            async with session.get("http://supervisor/addons", headers={"Authorization": f"Bearer {SUP_TOKEN}"},
                                   timeout=10) as r:
                d = await r.json()
                for a in (d.get("data") or {}).get("addons", []):
                    if a.get("slug", "").endswith("music_assistant") and a.get("state") == "started":
                        return "http://172.30.32.1:8095"  # MA läuft im Host-Netz
        except Exception as e:
            log.info("Supervisor-Abfrage der Add-ons nicht möglich: %s", e)
    return "http://172.30.32.1:8095"


class MA:
    """Kleiner MA-Client für serverseitige Befehle (z. B. Song überspringen)."""

    def __init__(self):
        self.base = None

    async def cmd(self, session, command, args=None):
        token = OPT.get("ma_token") or ""
        if not token:
            raise RuntimeError("kein MA-Token")
        ws_url = self.base.replace("http", "ws", 1) + "/ws"
        async with session.ws_connect(ws_url, timeout=15) as ws:
            await ws.receive_json(timeout=10)  # server_info
            await ws.send_json({"message_id": "a", "command": "auth", "args": {"token": token}})
            await ws.send_json({"message_id": "c", "command": command, "args": args or {}})
            acc = None
            while True:
                m = await ws.receive_json(timeout=15)
                if m.get("message_id") == "a" and m.get("error_code"):
                    raise RuntimeError("MA-Anmeldung fehlgeschlagen")
                if m.get("message_id") == "c":
                    if m.get("error_code"):
                        raise RuntimeError(m.get("details") or m.get("error_code"))
                    if m.get("partial"):   # lange Listen kommen in Teilen
                        acc = (acc or []) + (m.get("result") or [])
                        continue
                    res = m.get("result")
                    return (acc + (res or [])) if acc is not None else res


MAC = MA()


async def ma_cmds(session, calls):
    """Mehrere MA-Befehle nacheinander über EINE Verbindung (z. B. viele Verschiebungen). Fehler je Befehl → None."""
    token = OPT.get("ma_token") or ""
    if not token:
        raise RuntimeError("kein MA-Token")
    out = []
    async with session.ws_connect(MAC.base.replace("http", "ws", 1) + "/ws", timeout=15) as ws:
        await ws.receive_json(timeout=10)
        await ws.send_json({"message_id": "a", "command": "auth", "args": {"token": token}})
        for i, (command, args) in enumerate(calls):
            mid = "c%d" % i
            await ws.send_json({"message_id": mid, "command": command, "args": args or {}})
            res = None
            while True:
                m = await ws.receive_json(timeout=15)
                if m.get("message_id") == "a" and m.get("error_code"):
                    raise RuntimeError("MA-Anmeldung fehlgeschlagen")
                if m.get("message_id") == mid:
                    if m.get("partial"):
                        res = (res or []) + (m.get("result") or [])
                        continue
                    if m.get("error_code"):
                        log.info("MA %s: %s", command, m.get("details") or m.get("error_code"))
                    else:
                        r = m.get("result")
                        res = (res + (r or [])) if isinstance(res, list) else r
                    break
            out.append(res)
    return out


# ---------------------------------------------------------------- Geführter erster Start
async def ma_probe(session, token=None):
    """Music Assistant prüfen. Ohne Token: erreichbar? Mit Token: passt er? → (Zustand, Info)
    Zustand: "found" (erreichbar), "ok" (Token passt, Info enthält die Lautsprecher), "auth" (Token falsch), "offline"."""
    info, sent = {}, False
    try:
        async with session.ws_connect(MAC.base.replace("http", "ws", 1) + "/ws", timeout=8) as ws:
            hello = await ws.receive_json(timeout=8)
            info = {"version": str(hello.get("server_version") or "")}
            if token is None:
                return "found", info
            await ws.send_json({"message_id": "a", "command": "auth", "args": {"token": token}})
            await ws.send_json({"message_id": "p", "command": "players/all", "args": {}})
            sent, acc = True, []
            while True:
                m = await ws.receive_json(timeout=10)
                if m.get("message_id") in ("a", "p") and m.get("error_code"):
                    return "auth", info
                if m.get("message_id") == "p":
                    acc += m.get("result") or []
                    if m.get("partial"):
                        continue
                    info["players"] = sorted(
                        ({"id": str(x.get("player_id") or ""), "name": str(x.get("display_name") or x.get("name") or "")}
                         for x in acc if x.get("player_id") and x.get("available", True) and x.get("enabled", True)),
                        key=lambda x: x["name"].lower())
                    return "ok", info
    except Exception as e:
        # trennt Music Assistant nach dem Token die Verbindung, war der Token falsch – nicht der Server weg
        return ("auth" if sent else "offline"), info or {"error": type(e).__name__}


SETUP_TICKET = {"id": "", "until": 0.0}   # wer gerade den Token eingetragen hat, darf Schritt 3 noch abschließen


def setup_may(request, ticket=""):
    """Einrichten darf jeder, solange noch kein Token da ist. Danach nur noch über Home Assistant (angemeldet)
    oder – 30 Minuten lang – das Gerät, das den Token gerade eingetragen hat."""
    if not OPT.get("ma_token") or via_ingress(request):
        return True
    return bool(ticket) and time.time() < SETUP_TICKET["until"] and secrets.compare_digest(str(ticket), SETUP_TICKET["id"])


async def party_setup(request):
    session = request.app["session"]
    hdr = {"Cache-Control": "no-store"}
    if request.method == "GET":
        done = bool(OPT.get("ma_token"))
        may = setup_may(request)
        state, info = await ma_probe(session, OPT.get("ma_token") if (done and may) else None)
        return web.json_response({
            "done": done, "may": may, "found": state in ("found", "ok"), "token_ok": state == "ok" if (done and may) else None,
            "version": info.get("version") or "", "players": info.get("players") or [],
            "name": party_name(), "player": OPT.get("party_player") or "", "locked": SETUP_LOCKED, "ma_web": ma_web(),
            "ma_at": str(OPT.get("ma_url") or "").strip(),   # leer = auf diesem Home Assistant gefunden
        }, headers=hdr)
    try:
        d = await request.json()
    except Exception:
        d = {}
    if not isinstance(d, dict) or not setup_may(request, d.get("ticket") or ""):
        return web.json_response({"ok": False, "error": "locked"}, status=403, headers=hdr)
    if "url" in d:   # Music Assistant läuft woanders: Adresse von Hand
        if "ma_url" in SETUP_LOCKED:
            return web.json_response({"ok": False, "error": "config"}, status=409, headers=hdr)
        u = str(d.get("url") or "").strip().rstrip("/")[:200]
        if u and not re.fullmatch(r"(https?://)?[A-Za-z0-9.\-]+(:\d+)?", u):
            return web.json_response({"ok": False, "error": "url"}, status=400, headers=hdr)
        old, OPT["ma_url"] = OPT.get("ma_url"), u
        MAC.base = await discover_ma(session)
        state, info = await ma_probe(session)
        if state != "found":
            OPT["ma_url"] = old
            MAC.base = await discover_ma(session)
            return web.json_response({"ok": False, "error": "offline"}, headers=hdr)
        SETUP["ma_url"] = u
        save_setup()
        return web.json_response({"ok": True, "version": info.get("version") or ""}, headers=hdr)
    if "token" in d:
        if "ma_token" in SETUP_LOCKED:
            return web.json_response({"ok": False, "error": "config"}, status=409, headers=hdr)
        token = "".join(str(d.get("token") or "").split())
        if not 8 <= len(token) <= 4096:
            return web.json_response({"ok": False, "error": "auth"}, headers=hdr)
        state, info = await ma_probe(session, token)
        if state != "ok":
            return web.json_response({"ok": False, "error": state}, headers=hdr)
        OPT["ma_token"] = SETUP["ma_token"] = token
        save_setup()
        log.info("Einrichtung: Token geprüft und gespeichert (%d Lautsprecher gefunden)", len(info.get("players") or []))
        SETUP_TICKET.update(id=secrets.token_urlsafe(24), until=time.time() + 1800)
        return web.json_response({"ok": True, "players": info.get("players") or [], "ticket": SETUP_TICKET["id"]}, headers=hdr)
    if "name" in d:
        name = str(d.get("name") or "").strip()[:40]
        if name:
            SETTINGS["party_name"] = name
            save_settings()
    if "player" in d and "party_player" not in SETUP_LOCKED:
        OPT["party_player"] = SETUP["party_player"] = str(d.get("player") or "").strip()[:120]
        save_setup()
        SETTINGS.setdefault("opt", {})["party_player"] = OPT["party_player"]   # dieselbe Stelle wie ⚙ → Einrichtung
        save_settings()
    return web.json_response({"ok": True, "name": party_name(), "player": OPT.get("party_player") or ""}, headers=hdr)


# ---------------------------------------------------------------- Autoplay merken & "hinten anstellen"
# Lernkarte: Autoplay-Titel erkennen
# MA markiert Autoplay-Titel nicht. Es hängt sie aber immer gleich an: kurz nach einem Titelwechsel, wenn
# weniger als 5 Titel übrig sind (und Autoplay an ist). Genau das beobachtet das Add-on alle 5 s und merkt
# sich die Queue-IDs dieser Titel. "Hinten anstellen" kommt dann VOR die Autoplay-Titel – hinter die eigenen Songs.
AUTOQ = {}       # queue_id → {"n": Anzahl, "cur": Index, "ids": [queue_item_id …]}
USER_ADD = {}    # queue_id → Zeitpunkt des letzten eigenen Hinzufügens (zählt dann nicht als Autoplay)
USERQ = {}       # queue_id → [queue_item_id …] per "Hinten anstellen" hinzugefügt (Reihenfolge der Wünsche)


class MAConn:
    """Dauerhafte MA-Verbindung für Hintergrund-Abfragen (sonst alle 5 s eine neue Anmeldung im MA-Log)."""

    def __init__(self, session):
        self.session, self.ws, self.n = session, None, 0

    async def cmd(self, command, args=None):
        if self.ws is None or self.ws.closed:
            self.ws = await self.session.ws_connect(MAC.base.replace("http", "ws", 1) + "/ws", timeout=15, heartbeat=30)
            await self.ws.receive_json(timeout=10)
            await self.ws.send_json({"message_id": "auth", "command": "auth", "args": {"token": OPT.get("ma_token") or ""}})
        self.n += 1
        mid = "w%d" % self.n
        await self.ws.send_json({"message_id": mid, "command": command, "args": args or {}})
        acc = None
        while True:
            m = await self.ws.receive_json(timeout=15)
            if m.get("message_id") == "auth" and m.get("error_code"):
                raise RuntimeError("MA-Anmeldung fehlgeschlagen")
            if m.get("message_id") != mid:
                continue   # Ereignisse und Antworten auf andere Befehle überspringen
            if m.get("error_code"):
                raise RuntimeError(m.get("details") or m.get("error_code"))
            if m.get("partial"):
                acc = (acc or []) + (m.get("result") or [])
                continue
            res = m.get("result")
            return (acc + (res or [])) if acc is not None else res

    async def close(self):
        try:
            if self.ws is not None:
                await self.ws.close()
        except Exception:
            pass
        self.ws = None


# ---------------------------------------------------------------- Hörfortschritt (Podcasts, Hörbücher)
# Lernkarte: MA speichert den Fortschritt pro Benutzer – die Jukebox fragt aber mit dem Add-on-Benutzer
# und sähe so nie, wie weit die einzelnen Personen gehört haben. Darum merkt sich das Add-on selbst:
# läuft irgendwo eine Folge, wird alle 5 s die Position gespeichert (pro Folge, egal auf welchem Lautsprecher).
PROG_FILE = "/data/progress.json"
try:
    PROG = json.load(open(PROG_FILE))
except Exception:
    PROG = {}
PROG_DIRTY = {"t": 0, "dirty": False}


def prog_note(q):
    ci = q.get("current_item") or {}
    mi = ci.get("media_item") or {}
    if mi.get("media_type") not in ("podcast_episode", "audiobook") or not mi.get("uri"):
        return
    dur = float(ci.get("duration") or mi.get("duration") or 0)
    pos = float(q.get("elapsed_time") or 0)
    if dur <= 0 or pos < 5:
        return
    old = PROG.get(mi["uri"]) or [0, 0, False]
    done = bool(old[2]) or pos >= dur - 30
    PROG[mi["uri"]] = [round(pos), round(dur), done, int(now())]
    PROG_DIRTY["dirty"] = True


def prog_save(force=False):
    if not PROG_DIRTY["dirty"] or (not force and now() - PROG_DIRTY["t"] < 60):
        return
    if len(PROG) > 3000:   # die ältesten weg
        for k in sorted(PROG, key=lambda k: PROG[k][3] if len(PROG[k]) > 3 else 0)[:len(PROG) - 3000]:
            PROG.pop(k, None)
    try:
        tmp = PROG_FILE + ".tmp"
        json.dump(PROG, open(tmp, "w")); os.replace(tmp, PROG_FILE)
        PROG_DIRTY.update(t=now(), dirty=False)
    except Exception as e:
        log.info("Fortschritt speichern: %s", e)


async def party_progress(request):
    """{uri: [Position s, Dauer s, fertig, Zeitpunkt]} – für die Fortschrittsbalken in der Jukebox."""
    return web.json_response(PROG, headers={"Cache-Control": "no-cache"})


WAVES = {}   # (Anbieter, Titel-ID) → (Zeitpunkt, Antwort) – Wellenform für den Fortschrittsbalken


async def wave_strobe_ok(session, prov, item, ci=None, d=None):
    """Strobt das Licht bei diesem Titel überhaupt? (Nur bei Elektro und Schlager-Remixen – siehe PROFILES in wavecue.py.)
    Dann zeigt die Wellenform die gelben Marken, sonst nicht. Im Zweifel (Titel-Daten nicht abrufbar): zeigen."""
    import wavecue
    try:
        mi = (ci or {}).get("media_item") or {}
        name = str((ci or {}).get("name") or "")
        if not (mi.get("metadata") or {}).get("genres"):
            full = (await ma_cmds(session, [("music/item_by_uri", {"uri": "%s://track/%s" % (prov, item)})]))[0] or {}
            if full:
                mi = full
                name = name or " ".join(str(x) for x in (full.get("name"), full.get("version")) if x)
        key = wavecue.judge(mi, name or " ".join(str(x) for x in (mi.get("name"), mi.get("version")) if x), d)[0]     # dieselbe Wahl wie beim Licht
        return bool(wavecue.PROFILES[key]["strobe"])
    except Exception as e:
        log.info("Wellenform: Licht-Profil nicht bestimmbar – %s", e)
        return True


GENRE_DE = {"holiday": "Weihnachten", "christmas": "Weihnachten", "electronic": "Elektro", "german pop": "Deutschpop", "classical": "Klassik", "children": "Kinder", "soundtrack": "Filmmusik"}


GENRE_MI = {}   # (Anbieter, Titel-ID) → vollständige Angaben des Titels; die Warteschlange fragt oft nach denselben


async def genre_items(session, pairs):
    """Vollständige Titel-Angaben holen (die Warteschlange kennt oft nur eine Kurzfassung ohne Musikrichtung), höchstens vier Abfragen zugleich."""
    gate = asyncio.Semaphore(4)

    async def one(prov, item):
        async with gate:
            try:
                mi = (await ma_cmds(session, [("music/item_by_uri", {"uri": "%s://track/%s" % (prov, item)})]))[0] or {}
            except Exception as e:
                log.info("Musikrichtung: %s", e)
                return
            if mi.get("name"):
                GENRE_MI[(prov, item)] = {k: mi.get(k) for k in ("name", "version", "artists", "audio_metadata", "provider_mappings")} | {"metadata": {"genres": list((mi.get("metadata") or {}).get("genres") or [])}}
    if len(GENRE_MI) > 3000:
        GENRE_MI.clear()
    await asyncio.gather(*(one(*p) for p in dict.fromkeys(pairs) if p not in GENRE_MI))


def genre_info(prov, item, host):
    """Zeile „Richtung + Licht-Profil“ für einen Titel, der in GENRE_MI steht."""
    import wavecue
    mi = GENRE_MI.get((prov, item))
    if not mi:
        return None
    title, d = " ".join(str(x) for x in (mi.get("name"), mi.get("version")) if x), None
    for pr, it in [(prov, item)] + [(m.get("provider_instance"), m.get("item_id")) for m in mi.get("provider_mappings") or [] if isinstance(m, dict)][:6]:
        d = d or wavecue.load_analysis(pr, it)
    keys, picks = wavecue.song_keys(mi), SETTINGS.setdefault("picks", {})
    wavecue.PICKS = picks
    key = wavecue.judge(mi, title, d)[0]
    en, seen = SETTINGS.get("lang") == "en", []
    for g in mi["metadata"]["genres"]:
        g = str(g).strip().lower()
        g = g if en else GENRE_DE.get(g, g)
        g = {"r&b": "R&B", "edm": "EDM", "r&b/soul": "R&B/Soul", "hip-hop": "Hip-Hop"}.get(g, g[:1].upper() + g[1:])
        if g and g.lower() not in ("unknown", "other", "music", "musik") and g not in seen:
            seen.append(g)
    return {"genres": seen[:12], "profile": key, "picked": any(k in picks for k in keys), "can": host and bool(keys)}


async def party_genre(request):
    """Musikrichtung und Licht-Profil von Titeln – für den Player und die Warteschlange.
    POST {"items": [[Anbieter, Nummer], …]} fragt ab · POST {"item", "prov", "profile"} legt das Profil für einen Titel fest ("" = Automatik)."""
    import wavecue
    if not is_co(request):
        return web.json_response({"ok": False}, status=403)
    session, host = request.app["session"], is_host(request)
    try:
        q = await request.json()
    except Exception:
        q = None
    if not isinstance(q, dict):
        return web.json_response({"ok": False}, status=400)
    if "profile" in q:
        if not host:
            return web.json_response({"ok": False}, status=403)
        pairs = [(str(q.get("prov") or "")[:100], str(q.get("item") or "")[:200])]
    else:
        raw = q.get("items")
        pairs = [(str(x[0])[:100], str(x[1])[:200]) for x in (raw if isinstance(raw, list) else [])[:25] if isinstance(x, list) and len(x) == 2 and x[0] and x[1] is not None]
    if not pairs or not all(pairs[0]):
        return web.json_response({"ok": False}, status=400)
    await genre_items(session, pairs)
    if "profile" in q:
        mi, want = GENRE_MI.get(pairs[0]) or {}, str(q.get("profile") or "")
        keys, picks = wavecue.song_keys(mi), SETTINGS.setdefault("picks", {})
        if not keys:
            return web.json_response({"ok": False})
        for k in keys:
            picks.pop(k, None)
        if want in wavecue.PROFILES:
            picks[keys[0]] = want                            # zuletzt Geändertes steht hinten
            for k in list(picks)[:-1000]:
                picks.pop(k)
        save_settings()
        WAVES.pop(pairs[0], None)                            # die Strobe-Marken in der Wellenform hängen am Profil
        for c in wavecue.WaveCues.all.values():
            c.hurry = True
        log.info("Licht-Profil „%s“ für „%s“ von Hand gewählt", want or "Automatik", str(mi.get("name"))[:80])
    info = await asyncio.get_running_loop().run_in_executor(None, lambda: {"|".join(p): genre_info(*p, host) for p in pairs})
    return web.json_response({"ok": True, "info": info, "light": bool(LIGHT["has"]),
                              "all": [{"id": k, "name": p["name"], "strobe": bool(p["strobe"]), "swell": bool(p.get("swell"))} for k, p in wavecue.PROFILES.items()]}, headers={"Cache-Control": "no-store"})


async def party_wave(request):
    """Wellenform eines Titels (240 Balken, 0–100) plus die Stellen, an denen das Licht strobt – für die Jukebox."""
    import wavecue
    item, prov = request.query.get("item") or "", request.query.get("prov") or ""
    try:
        dur = float(request.query.get("dur") or 0)
    except ValueError:
        dur = 0.0
    out = {"wave": [], "strobe": [], "dur": dur, "analyse": False}
    src = (request.query.get("src") or "jukebox")[:12]
    cors = {"Cache-Control": "no-cache", "Access-Control-Allow-Origin": "*"}   # die TV-Seite von Home Assistant fragt von Port 8123 aus
    who = (request.query.get("player") or "").strip().lower()
    cur_item = None
    if who and OPT.get("ma_token"):
        # Lernkarte: Die TV-Seite in Home Assistant kennt nur den Namen des Lautsprechers. Darum sucht das Add-on hier selbst
        # heraus, welcher Titel dort gerade läuft – "key" sagt der Seite, wann ein neuer Titel begonnen hat.
        try:
            session = request.app["session"]
            ps = [x for x in await MAC.cmd(session, "players/all") or [] if x.get("available", True)]
            name = lambda x: str(x.get("display_name") or x.get("name") or "").lower()
            hit_p = [x for x in ps if who in (str(x.get("player_id")).lower(), name(x))] or \
                    sorted([x for x in ps if name(x) and name(x) in who], key=lambda x: -len(name(x)))
            pid = hit_p[0].get("player_id") if hit_p else await resolve_player(session)
            q = (await MAC.cmd(session, "player_queues/get_active_queue", {"player_id": pid}) or {}) if pid else {}
            ci = q.get("current_item") or {}
            mi, sd = ci.get("media_item") or {}, ci.get("streamdetails") or {}
            cur_item = ci
            if (mi.get("media_type") or "track") == "track":
                item, prov = str(sd.get("item_id") or mi.get("item_id") or ""), str(sd.get("provider") or mi.get("provider") or "")
                dur = float(ci.get("duration") or mi.get("duration") or 0)
            out["dur"] = dur
            out["key"] = (prov + "|" + item) if item and prov and dur >= 30 else ""
        except Exception as e:
            log.info("Wellenform (%s): Titel von „%s“ nicht ermittelbar – %s", src, who[:40], e)
            return web.json_response(dict(out, key=""), headers=cors)
        if not out.get("key"):
            return web.json_response(out, headers=cors)
    if not item or not prov or dur < 30 or not OPT.get("ma_token"):
        log.info("Wellenform-Abruf (%s): unvollständig – Titel „%s“, Anbieter „%s“, Länge %s s", src, item[:40], prov[:40], dur)
        return web.json_response(out, headers=cors)
    key = (prov, item)
    hit = WAVES.get(key)
    if hit and now() - hit[0] < (6 * 3600 if hit[1]["analyse"] else 300):   # ohne Analyse bald neu fragen (Helfer liefert nach)
        return web.json_response(dict(hit[1], key=out.get("key", "")), headers=cors)
    try:
        wave = (await ma_cmds(request.app["session"], [("audio_analysis/wave_form", {"item_id": item, "provider_instance_id_or_domain": prov})]))[0]
        wave = [float(x) for x in wave or [] if isinstance(x, (int, float))]
        if len(wave) >= 50:
            d = await asyncio.get_running_loop().run_in_executor(None, wavecue.load_analysis, prov, item)
            if d and d.get("duration"):
                dur = float(d["duration"])
            spans = wavecue.merge_spans(wavecue.find_builds(wave, dur) + (wavecue.find_drops(d, dur) if d else []))
            if spans and not await wave_strobe_ok(request.app["session"], prov, item, cur_item, d):
                spans = []                                           # hier strobt das Licht nicht → auch keine gelben Marken
            n = 240                                                  # auf 240 Balken verdichten (je Balken der lauteste Wert)
            bars = [max(wave[i * len(wave) // n:max(i * len(wave) // n + 1, (i + 1) * len(wave) // n)]) for i in range(n)]
            out = {"wave": [int(round(min(1.0, max(0.0, x)) * 100)) for x in bars],
                   "strobe": [[round(a, 1), round(b, 1)] for a, b in spans], "dur": dur, "analyse": bool(d)}
            if len(WAVES) > 60:
                WAVES.clear()
            WAVES[key] = (now(), dict(out))
            out["key"] = prov + "|" + item
        log.info("Wellenform-Abruf (%s): %s|%s → %d Punkte, %d Strobe-Stellen, Analyse %s", src, prov[:30], item[:30], len(out["wave"]),
                 len(out["strobe"]), "da" if out["analyse"] else "fehlt")
    except Exception as e:
        log.info("Wellenform für die Jukebox: %s", e)
    out.setdefault("key", (prov + "|" + item) if who else "")
    return web.json_response(out, headers=cors)


# ---------------------------------------------------------------- Übergangs-Automatik: Smart oder Standard je Titelpaar
# Lernkarte: Music Assistant liest die Übergangs-Art in dem Moment, in dem es den NÄCHSTEN Titel zu laden beginnt
# (grob ab der Mitte des laufenden Liedes). Wer den Übergang A → B bestimmen will, muss die Art also setzen, solange
# B noch nicht vorbereitet ist. Genau das macht diese Schleife: Sie schaut auf das Paar „läuft gerade → kommt danach“,
# vergleicht das Tempo aus der Klang-Analyse und stellt Smart (Tempo passt) oder Standard (passt nicht / unbekannt) ein.
# Der Schalter „Übergänge an/aus“ bleibt Chef: Ist er aus, fasst die Automatik nichts an.
XF_FILE = Path("/data/xfade_auto.json")
XF = {}             # queue_id → {"pair": Paar-Kennung, "mode": zuletzt gesetzte Art, "info": Text für die App}
XF_TOL = 0.06       # so weit darf das Tempo auseinanderliegen (6 %), auch bei halbem/doppeltem Tempo
XF_VOC_S = 3.0      # Gesang gleich am Anfang? Geprüft werden die ersten 3 Sekunden …
XF_VOC_MIN = 0.4    # … und in mindestens 40 % davon muss deutlich gesungen werden (Gesangs-Kurve ab 0,3)
XF_DUR = {"user": None, "set": None}   # "user": deine eigene Standard-Dauer · "set": Dauer, die gerade von UNS in Music Assistant steht
XF_LONG = 8         # so lang darf die Blende höchstens werden, wenn Ausklang und Intro ohne Gesang sind (Standard-Blende)
XF_WIN = 2.0        # Gesang wird in 2-Sekunden-Fenstern gesucht (ein einzelner Ausreißer zählt nicht)


def xf_load():
    try:
        d = json.loads(XF_FILE.read_text(encoding="utf-8"))
        XF_DUR["user"] = d.get("dur")
        XF_DUR["set"] = d.get("set") if isinstance(d.get("set"), int) else (3 if d.get("short") else None)
        for q in d.get("queues") or []:
            XF[str(q)] = {}
    except FileNotFoundError:
        pass
    except Exception as e:
        log.info("Übergangs-Automatik: Einstellungen nicht lesbar – %s", e)


def xf_save():
    try:
        XF_FILE.write_text(json.dumps({"queues": sorted(XF), "dur": XF_DUR["user"], "set": XF_DUR["set"]}), encoding="utf-8")
    except Exception as e:
        log.info("Übergangs-Automatik: nicht gespeichert – %s", e)


XF_SHORT = 3   # kürzeste Blende, die Music Assistant macht (MIN_CROSSFADE_DURATION)


def xf_edges(curve, dur):
    """Wie viele Sekunden am Anfang (Intro) und am Ende (Ausklang) eines Titels wird NICHT gesungen? → (Intro, Ausklang)
    Die Gesangs-Kurve wird in 2-Sekunden-Fenstern abgetastet; „Gesang“ heißt: in mindestens 40 % des Fensters deutlich
    gesungen (Kurve ab 0,3). Gesucht wird höchstens 30 s weit – mehr braucht keine Blende."""
    n = len(curve)
    per = n / dur                                   # Kurvenpunkte je Sekunde
    w = max(2, int(per * XF_WIN))

    def sung(i):
        part = curve[max(0, i):max(0, i) + w]
        return bool(part) and sum(1 for v in part if v / 255.0 >= 0.3) / len(part) >= XF_VOC_MIN
    intro = outro = 30.0
    for sec in range(0, 30):
        if sung(int(sec * per)):
            intro = float(sec)
            break
    for sec in range(0, 30):
        if sung(n - w - int(sec * per)):
            outro = float(sec)
            break
    return intro, outro


def xf_len(outro, intro, user):
    """Länge der Blende: so lang, wie der alte Titel ohne Gesang ausklingt UND der neue ohne Gesang beginnt –
    mindestens deine Standard-Dauer, höchstens XF_LONG. Fehlt die Analyse eines der beiden: deine Standard-Dauer."""
    if outro is None or intro is None:
        return user
    return max(user, min(XF_LONG, int(min(outro, intro))))


XF_BEATS = {}   # Warteschlangen-Eintrag → liegen die einzelnen Taktschläge vor? (die braucht Music Assistant für „Smart“)


def xf_facts(item):
    """Aus der Klang-Analyse eines Warteschlangen-Eintrags → (BPM, Gesangs-Anteil der ersten 3 s, Intro ohne Gesang in s,
    Ausklang ohne Gesang in s) – jeder Wert None, wenn er nicht bekannt ist."""
    import wavecue
    mi, sd = item.get("media_item") or {}, item.get("streamdetails") or {}
    keys = [(sd.get("provider"), sd.get("item_id")), (mi.get("provider"), mi.get("item_id"))]
    keys += [(m.get("provider_instance"), m.get("item_id")) for m in mi.get("provider_mappings") or [] if isinstance(m, dict)]
    bpm = voc = intro = outro = None
    if item.get("queue_item_id"):
        XF_BEATS[item["queue_item_id"]] = False
    for prov, iid in dict.fromkeys(k for k in keys if k[0] and k[1] is not None):
        d = wavecue.load_analysis(prov, iid)
        if not d:
            continue
        beats = d.get("beats") or []
        if item.get("queue_item_id"):
            XF_BEATS[item["queue_item_id"]] = len(beats) >= 16
            for old in list(XF_BEATS)[:-200]:
                XF_BEATS.pop(old, None)
        if len(beats) >= 16:
            gaps = sorted(b - a for a, b in zip(beats, beats[1:]) if b > a)
            mid = gaps[len(gaps) // 2] if gaps else 0
            bpm = 60.0 / mid if mid > 0 else None
        if bpm is None and isinstance(d.get("bpm"), (int, float)) and d["bpm"] > 0:
            bpm = float(d["bpm"])                  # Analyse ohne Schlag-Liste, aber mit Tempo (so zeigt es auch das Schild in der Warteschlange)
        curve, dur = d.get("vocal"), float(d.get("duration") or item.get("duration") or 0)
        if isinstance(curve, (bytes, bytearray)) and len(curve) >= 100 and dur >= 30:
            head = curve[:max(4, int(len(curve) * XF_VOC_S / dur))]   # die Kurve hat 1800 Punkte über die ganze Länge
            voc = sum(1 for v in head if v / 255.0 >= 0.3) / len(head)
            intro, outro = xf_edges(curve, dur)
        break
    if bpm is None:
        b2 = (mi.get("audio_metadata") or {}).get("bpm")
        bpm = float(b2) if isinstance(b2, (int, float)) and b2 > 0 else None
    return bpm, voc, intro, outro


def camelot_fit(a, b):
    """Passen zwei Tonarten nach dem Camelot-Rad zusammen? (gleiches Feld, Nachbarfeld, oder gleiche Zahl mit anderem Buchstaben)
    → True/False, None wenn eine Tonart fehlt. Beispiel: 8A passt zu 8A, 7A, 9A und 8B."""
    m1, m2 = re.fullmatch(r"(\d{1,2})([AB])", str(a or "").upper()), re.fullmatch(r"(\d{1,2})([AB])", str(b or "").upper())
    if not m1 or not m2:
        return None
    n1, n2 = int(m1.group(1)), int(m2.group(1))
    if m1.group(2) == m2.group(2):
        return (n1 - n2) % 12 in (0, 1, 11)
    return n1 == n2


def xf_keys(ci, ni):
    """Hinweis für das Protokoll: Tonarten der beiden Titel (Music Assistant ab 2.11) – ändert die Entscheidung nicht."""
    ka = ((ci.get("media_item") or {}).get("audio_metadata") or {}).get("camelot_key")
    kb = ((ni.get("media_item") or {}).get("audio_metadata") or {}).get("camelot_key")
    fit = camelot_fit(ka, kb)
    return "" if fit is None else " · Tonarten %s → %s %s" % (ka, kb, "passen" if fit else "passen nicht")


def xf_pick(a, b, voc=None):
    """Zwei Tempi + Gesangs-Anteil am Anfang des neuen Titels → ("none" | "smart_crossfade" | "standard_crossfade", Begründung)."""
    if voc is not None and voc >= XF_VOC_MIN:
        return "none", "neuer Titel beginnt sofort mit Gesang (%d %% der ersten %d s)" % (round(voc * 100), XF_VOC_S)
    if not a or not b:
        # Lernkarte: Früher stand hier „Standard“. Das war zu vorsichtig: JUKEIT kennt das Tempo eines Titels oft später als
        # Music Assistant, das den laufenden Titel selbst mithört. Mit „Smart“ darf Music Assistant seine eigene Analyse
        # nutzen; fehlt sie auch dort, blendet es von sich aus normal über (mit der Dauer, die wir unten einstellen).
        return "smart_crossfade", "Tempo hier unbekannt – Music Assistant entscheidet selbst"
    r = max(a, b) / min(a, b)
    off = min(abs(r - 1), abs(r - 2) / 2)
    txt = "%d und %d BPM" % (round(a), round(b))
    return ("smart_crossfade", txt + " passen") if off <= XF_TOL else ("standard_crossfade", txt + " passen nicht")


async def xf_step(session, qid, st):
    q = (await ma_cmds(session, [("player_queues/get", {"queue_id": qid})]))[0] or {}
    if q.get("state") != "playing" or not q.get("crossfade_enabled"):
        return
    ci, ni = q.get("current_item") or {}, q.get("next_item") or {}
    typ = lambda it: (it.get("media_item") or {}).get("media_type") or it.get("media_type") or "track"
    # Titelwechsel: Hatte der eben gespielte Titel keine Analyse, ist sie bei Music Assistant JETZT fertig (sie entsteht beim
    # Abspielen). Genau dann den Helfer anfragen – während der Titel noch läuft, wäre es zu früh.
    if ci.get("queue_item_id") and st.get("cur") != ci["queue_item_id"]:
        if st.get("cur_miss"):
            log.info("Analyse: „%s“ lief ohne Analyse – Helfer wird angefragt", st.get("cur_name") or "?")
            asyncio.create_task(ha_event(session, "party_jukebox_analyse_fehlt", {"grund": "Titel zu Ende", "name": st.get("cur_name") or ""}))
        st["cur"], st["cur_miss"], st["cur_name"] = ci["queue_item_id"], False, ci.get("name") or ""
    if not ci.get("queue_item_id") or not ni.get("queue_item_id") or typ(ci) != "track" or typ(ni) != "track":
        return
    try:
        if int(q.get("index_in_buffer") or 0) > int(q.get("current_index") or 0):
            return                                                   # der nächste Titel wird schon geladen – zu spät für dieses Paar
    except (TypeError, ValueError):
        pass
    pair = "%s|%s" % (ci["queue_item_id"], ni["queue_item_id"])
    if st.get("pair") == pair:
        return
    loop = asyncio.get_running_loop()
    (a, _, _, out_a), (b, voc, in_b, out_b) = await loop.run_in_executor(None, xf_facts, ci), await loop.run_in_executor(None, xf_facts, ni)
    st["cur_miss"] = a is None and out_a is None and typ(ci) == "track"   # laufender Titel ohne Analyse → beim Wechsel nachholen
    # der übernächste Titel: Music Assistant liest die Dauer beim Start jedes Titels einmal – sie bestimmt dann auch,
    # wie viel Ausklang dieser Titel für SEINEN Übergang zurückhält. Darum schon jetzt einen Titel weiter schauen.
    voc_c = in_c = None
    try:
        nxt = await ma_cmds(session, [("player_queues/items", {"queue_id": qid, "limit": 1, "offset": int(q.get("current_index") or 0) + 2})])
        c_item = ((nxt[0] or [None])[0]) if nxt else None
        if isinstance(c_item, dict) and typ(c_item) == "track":
            _, voc_c, in_c, _ = await loop.run_in_executor(None, xf_facts, c_item)
    except Exception:
        pass
    # Lernkarte: Music Assistant liefert das Tempo oft nur beim NÄCHSTEN Titel mit, beim laufenden fehlt es dann.
    # Darum merken wir uns das Tempo jedes Titels, solange er „der nächste“ ist, und holen es hier wieder hervor.
    seen = st.setdefault("bpm", {})
    if b:
        seen[ni["queue_item_id"]] = b
        for old in list(seen)[:-50]:
            seen.pop(old, None)
    a = a or seen.get(ci["queue_item_id"])
    mode, why = xf_pick(a, b, voc)
    # Lernkarte: „Smart“ braucht Taktschläge
    # Music Assistant mischt nur dann im Takt, wenn es von BEIDEN Titeln die einzelnen Taktschläge kennt – das Tempo
    # allein reicht nicht. Sonst blendet es stillschweigend normal über. Der NÄCHSTE Titel bekommt seine Taktschläge
    # erst beim Abspielen: fehlen sie jetzt, wird es sicher keine Smart-Blende → gleich bewusst „Standard“ wählen und
    # das auch so ins Protokoll schreiben. Fehlen sie nur beim LAUFENDEN Titel, kann Music Assistant sie bis zum
    # Übergang noch fertig haben → bei „Smart“ bleiben, aber dazusagen.
    if mode == "smart_crossfade" and a and b:
        ba, bb = XF_BEATS.get(ci["queue_item_id"]), XF_BEATS.get(ni["queue_item_id"])
        if not bb:
            mode, why = "standard_crossfade", why + ", aber Smart nicht möglich: beim neuen Titel fehlen die Taktschläge (läuft zum ersten Mal)"
        elif not ba:
            why += " – Smart nur, wenn Music Assistant die Taktschläge des laufenden Titels bis dahin fertig hat"
    # Lernkarte: Speichert man die Art am Lautsprecher selbst, startet Music Assistant die Wiedergabe neu (ca. 5 s Stille).
    # Die ALLGEMEINE Einstellung dagegen wirkt ohne Neustart beim nächsten Übergang. Darum steht der Lautsprecher in der
    # Automatik auf „wie allgemein“ (einmaliges Umstellen), und umgeschaltet wird danach nur noch die allgemeine Art.
    # Lernkarte: Warum „kurz“ 3 Sekunden sind und nicht „gar kein Übergang“
    # Music Assistant liest die Dauer beim Start jedes Titels EINMAL und nutzt sie für zwei Dinge: für die Blende in
    # diesen Titel hinein UND dafür, wie viel Rest der Titel für seinen eigenen Ausklang zurückhält. Unter 3 s hält er
    # nichts zurück – dann wäre auch der übernächste Übergang ein harter Schnitt. 3 s ist die kürzeste Dauer, die geht.
    cmode = "standard_crossfade" if mode == "none" else mode
    if not st.get("glob"):
        own, cur, dur = await ma_cmds(session, [("config/player_queues/get_value", {"queue_id": qid, "key": "crossfade_mode"}),
                                                ("config/core/get_value", {"domain": "player_queues", "key": "crossfade_mode"}),
                                                ("config/core/get_value", {"domain": "player_queues", "key": "crossfade_duration"})])
        ours = XF_DUR["set"] is not None and dur == XF_DUR["set"]   # nach einem Neustart: diese Dauer stammt von uns, nicht von dir
        if XF_DUR["user"] is None or (isinstance(dur, int) and dur >= 3 and dur != XF_DUR["user"] and not ours):
            XF_DUR["user"] = dur if isinstance(dur, int) and dur >= 3 else 4
            xf_save()
        if own not in (None, "global"):
            if cur != cmode:                                         # erst die allgemeine Art, dann der eine Neustart
                await ma_cmds(session, [("config/core/save", {"domain": "player_queues", "values": {"crossfade_mode": cmode}})])
            await ma_cmds(session, [("config/player_queues/save", {"queue_id": qid, "values": {"crossfade_mode": "global"}})])
            log.info("Übergangs-Automatik (%s): Lautsprecher folgt jetzt der allgemeinen Einstellung (einmaliger Neustart der Wiedergabe)",
                     q.get("display_name") or qid)
            cur = cmode
        st["glob"], st["mode"], st["dur"] = True, cur, dur
    user = XF_DUR["user"] or 4
    # Lernkarte: Intro und Ausklang ausnutzen
    # Klingt der alte Titel ohne Gesang aus und beginnt der neue ohne Gesang, darf die Blende länger sein (bis XF_LONG).
    # Beginnt der neue sofort mit Gesang, bleibt es bei 3 s. Sonst: die längere aus „dieser Übergang“ und „der danach“ –
    # denn der neue Titel hält nur so viel Ausklang zurück, wie JETZT eingestellt ist.
    this_len = xf_len(out_a, in_b, user)
    next_len = user if (voc_c is not None and voc_c >= XF_VOC_MIN) else xf_len(out_b, in_c, user)
    want_dur = XF_SHORT if mode == "none" else max(this_len, next_len)
    if st.get("mode") != cmode or st.get("dur") != want_dur:
        await ma_cmds(session, [("config/core/save", {"domain": "player_queues", "values": {"crossfade_mode": cmode, "crossfade_duration": want_dur}})])
        st["dur"] = want_dur
        ours_now = want_dur if want_dur != user else None
        if XF_DUR["set"] != ours_now:
            XF_DUR["set"] = ours_now
            xf_save()
    fmt = lambda v: "?" if v is None else "%d s" % v
    if mode == "standard_crossfade" or not a or not b:
        why += " · Ausklang %s, Intro %s → Blende %d s%s" % (fmt(out_a), fmt(in_b), want_dur, "" if mode == "standard_crossfade" else " (falls nicht Smart)")
    art = {"smart_crossfade": "Smart", "standard_crossfade": "Standard", "none": "kurzer Übergang (%d s)" % XF_SHORT}[mode]
    st.update(pair=pair, mode=cmode, info="%s → %s: %s (%s)" % (str(ci.get("name") or "?")[:40], str(ni.get("name") or "?")[:40], art, why))
    log.info("Übergangs-Automatik (%s): %s · Gesang am Anfang: %s%s", q.get("display_name") or qid, st["info"],
             "unbekannt" if voc is None else "%d %%" % round(voc * 100), xf_keys(ci, ni))
    # Verlauf für die App: die letzten Entscheidungen mit Uhrzeit (zum Nachlesen und für Rückmeldungen per Bildschirmfoto).
    # Ändert sich nur der nächste Titel (Warteschlange umsortiert), ersetzt der neue Eintrag den alten desselben Titels.
    hist = st.setdefault("hist", [])
    if hist and hist[-1].get("cur") == ci["queue_item_id"]:
        hist.pop()
    hist.append({"cur": ci["queue_item_id"], "t": time.strftime("%H:%M"), "text": st["info"] + xf_keys(ci, ni)})
    del hist[:-6]


async def xfade_auto_loop(app):
    while True:
        await asyncio.sleep(6)
        for qid, st in list(XF.items()):
            try:
                await xf_step(app["session"], qid, st)
            except Exception as e:
                log.info("Übergangs-Automatik (%s): %s", qid, e)


async def party_xfauto(request):
    """GET ?queue=ID → läuft die Automatik dort? · POST {queue, on} → ein-/ausschalten (nur Gastgeber)."""
    if request.method == "POST":
        if not is_host(request):
            return web.json_response({"ok": False, "error": "nur für den Gastgeber"}, status=403)
        try:
            d = await request.json()
        except Exception:
            d = {}
        qid = str(d.get("queue") or "").strip()[:80]
        if not qid:
            return web.json_response({"ok": False, "error": "Lautsprecher fehlt"}, status=400)
        if d.get("on"):
            XF.setdefault(qid, {})
        else:
            XF.pop(qid, None)
            if XF_DUR["user"]:                                       # deine Standard-Dauer wiederherstellen
                try:
                    await ma_cmds(request.app["session"], [("config/core/save", {"domain": "player_queues", "values": {"crossfade_duration": XF_DUR["user"]}})])
                except Exception as e:
                    log.info("Übergangs-Automatik: Dauer nicht zurückgestellt – %s", e)
        xf_save()
        log.info("Übergangs-Automatik für %s: %s", qid, "an" if d.get("on") else "aus")
    else:
        qid = str(request.query.get("queue") or "")
    st = XF.get(qid)
    return web.json_response({"ok": True, "auto": st is not None, "info": (st or {}).get("info", ""),
                              "hist": [{"t": h["t"], "text": h["text"]} for h in (st or {}).get("hist", [])][::-1]}, headers={"Cache-Control": "no-cache"})


# ---------------------------------------------------------------- Licht-Seite (licht.html): Govee-Lampen selbst einstellen
LICHT_FILE = Path("/data/licht.json")
GOV = {}            # Nummer der Lampe → laufendes GoveeSync-Objekt
GOV_PAGE = {}       # Nummer der Lampe → Einstellungen, mit denen sie gerade läuft (wie die Seite sie kennt)


def licht_load():
    """Beim Start: Hat die Licht-Seite schon einmal gespeichert? Dann gilt das statt der Add-on-Konfiguration."""
    import goveesync
    try:
        d = json.loads(LICHT_FILE.read_text(encoding="utf-8"))
        goveesync.OVERRIDE = [x for x in d.get("lamps") or [] if isinstance(x, dict)]
        if d.get("bild") in goveesync.PICTURES:
            goveesync.PICTURE["now"] = d["bild"]
        log.info("Licht-Seite: %d Lampe(n) aus den eigenen Einstellungen", len(goveesync.OVERRIDE))
    except FileNotFoundError:
        goveesync.OVERRIDE = None
    except Exception as e:
        goveesync.OVERRIDE = None
        log.info("Licht-Seite: eigene Einstellungen nicht lesbar (%s) – Add-on-Konfiguration gilt", e)


def govee_start(app, i, o, quick=False):
    from goveesync import GoveeSync, lamp_page
    ma_host = (urlparse(MAC.base).hostname or "172.30.32.1") if MAC.base else "172.30.32.1"
    gov = GoveeSync(app["session"], o, ma_cmds, ma_host, i)
    light_bind(gov, light_lamp_key(lamp_page(o)))
    gov.token = SUP_TOKEN
    gov.quick = quick
    if i == 1:
        app["govee_obj"] = gov                                        # Drop-Test und Drop-Ereignis: nur die erste Lampe
        gov.on_drop = lambda hit: asyncio.create_task(ha_event(app["session"], "party_jukebox_drop", hit))
    LIGHT["has"] = True
    GOV[i], GOV_PAGE[i] = gov, lamp_page(o)
    app["govee%d" % i] = asyncio.create_task(gov.run())
    if quick and "light" not in app:                                  # erste Lampe überhaupt: der Licht-Schalter muss mitlaufen
        app["light"] = asyncio.create_task(light_loop(app))


async def govee_stop(app, i):
    from goveesync import GoveeSync, Room
    task, gov = app.pop("govee%d" % i, None), GOV.pop(i, None)
    GOV_PAGE.pop(i, None)
    if task:
        task.cancel()
        try:
            await task
        except BaseException:
            pass
    if gov:
        try:
            if gov.taken:
                await gov.give_back("Einstellung geändert")
            await ma_cmds(app["session"], [("players/cmd/ungroup", {"player_id": gov.client_id})])
        except Exception as e:
            log.info("%s: Anhalten: %s", gov.tag, e)
        if gov in GoveeSync.all:
            GoveeSync.all.remove(gov)
        for r in Room.all.values():
            if r.leader is gov:
                r.leader = None
        if app.get("govee_obj") is gov:
            app.pop("govee_obj", None)


def licht_clean(d):
    """Einen Eintrag von der Seite prüfen und in Form bringen (nichts Ungeprüftes übernehmen)."""
    from goveesync import lamp_page, page_opt
    if not isinstance(d, dict):
        raise ValueError("Eintrag ist keine Lampe")
    ip = str(d.get("ip") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,80}", ip):
        raise ValueError("IP-Adresse fehlt oder ist ungültig")
    ent = ",".join(e.strip().lower() for e in str(d.get("entity") or "").replace(";", ",").split(",") if e.strip())
    if ent and not all(re.fullmatch(r"light\.[a-z0-9_]+", e) for e in ent.split(",")):
        raise ValueError("„Lampe in Home Assistant“ muss mit light. beginnen")
    for k in ("floor", "punch", "slen"):
        v = d.get(k)
        if v not in (None, ""):
            d[k] = max(0, min(100, int(float(v))))
        else:
            d[k] = None
    d["decay"] = None if d.get("decay") in (None, "") else max(60, min(800, int(float(d["decay"]))))
    pause = str(d.get("pause") or "").strip().lower()
    if pause and not re.fullmatch(r"(switch|input_boolean)\.[a-z0-9_]+", pause):
        raise ValueError("„Währenddessen ausschalten“ muss mit switch. oder input_boolean. beginnen")
    d["pause"], d["area"] = pause, str(d.get("area") or "").strip()[:60]
    d = dict(d, ip=ip, entity=ent)
    return lamp_page(page_opt({}, d))                                 # einmal hin und zurück: begrenzt alle Werte


def dmx_places():
    """Plätze der DMX-Geräte, damit die Licht-Seite sagen kann, ob ein Raumbild wirken kann."""
    if not str(OPT.get("dmx_host") or "").strip():
        return []
    from dmxlight import parse_fixtures
    pl = str(OPT.get("dmx_player") or OPT.get("party_player") or "")
    return [{"player": pl, "place": f["place"]} for f in parse_fixtures(OPT) if f["place"]]


async def licht_state(app):
    from goveesync import EFFECTS, PROTOS
    import goveesync
    lamps = []
    for i in sorted(GOV_PAGE):
        st = GOV[i].status() if i in GOV else {}
        if GOV_PAGE[i].get("proto") == "hue":
            import huestream
            st = dict(st, gekoppelt=huestream.paired(GOV_PAGE[i].get("ip") or ""))
        lamps.append(dict(GOV_PAGE[i], nr=i, status=st))
    players, lights = [], []
    try:
        pl = (await ma_cmds(app["session"], [("players/all", {})]))[0] or []
        players = sorted({str(x.get("name") or "") for x in pl if x.get("name") and not str(x.get("player_id") or "").startswith("pj-")
                          and x.get("enabled", True)}, key=str.lower)
    except Exception as e:
        log.info("Licht-Seite: Lautsprecher-Liste: %s", e)
    if SUP_TOKEN:
        try:
            async with app["session"].get(f"{HA_HTTP}/states", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=15) as r:
                for e in await r.json():
                    eid = e.get("entity_id", "")
                    if eid.startswith("light.") and "_segment_" not in eid:
                        lights.append({"id": eid, "name": (e.get("attributes") or {}).get("friendly_name") or eid})
            lights.sort(key=lambda x: x["name"].lower())
        except Exception as e:
            log.info("Licht-Seite: Lampen-Liste aus Home Assistant: %s", e)
    return {"ok": True, "lamps": lamps, "players": players, "lights": lights, "effects": list(EFFECTS), "protos": list(PROTOS), "bild": goveesync.PICTURE["now"], "dmx": dmx_places(),
            "on": LIGHT["on"], "standard_player": str(OPT.get("govee_player") or OPT.get("wled_player") or OPT.get("dmx_player") or OPT.get("party_player") or ""),
            "quelle": "seite" if goveesync.OVERRIDE is not None else "konfiguration"}


# ---------------------------------------------------------------- Sprach-Seite (sprache.html)
# Lernkarte: Hier trägt der Gastgeber ein, welcher Lautsprecher wie heißt („Küche, unten“) und wem er gehört. Verstanden wird
# der Satz in voice.py. Gestartet wird in Music Assistant IM NAMEN der gemeinten Person – so behält jeder seine Hörstelle.
def clean_voice(e):
    """Einen Eintrag der Sprach-Seite prüfen und kürzen."""
    if not isinstance(e, dict) or not e.get("player"):
        return None
    try:
        vol = max(0, min(100, int(e.get("vol") or 0)))
    except (TypeError, ValueError):
        vol = 0
    return {"player": str(e["player"])[:120], "desc": str(e.get("desc") or "")[:160].strip(), "user": str(e.get("user") or "")[:64],
            "story": bool(e.get("story")), "vol": vol,
            "mics": [str(m)[:160] for m in (e.get("mics") if isinstance(e.get("mics"), list) else [])[:12] if isinstance(m, str) and m]}


# Mikrofone aus Home Assistant: Echos („Alexa Media Player“) und Assist-Geräte, mit Raum. off = gerade nicht erreichbar.
MIC_TPL = """{% set ns = namespace(l=[]) %}{% for x in (integration_entities('alexa_media') | select('search', '^media_player')) | list
 + states.assist_satellite | map(attribute='entity_id') | list %}{% set d = device_id(x) %}{% set ns.l = ns.l + [{'id': x,
 'name': ((device_attr(d, 'name_by_user') or device_attr(d, 'name')) if d else '') or state_attr(x, 'friendly_name') or x,
 'area': area_name(x) or '', 'off': states(x) == 'unavailable'}] %}{% endfor %}{{ ns.l | to_json }}"""


async def voice_mics(session):
    try:
        out = json.loads(await ha_template(session, MIC_TPL) or "[]")
    except ValueError:
        out = []
    known = {m["id"] for m in out}
    for i, d in (SETTINGS.get("alexa") or {}).get("devs", {}).items():       # Echos, die schon mit dem Skill gesprochen haben
        if d.get("entity") not in known:
            t = time.strftime("%d.%m. %H:%M", time.localtime(d.get("seen") or 0))
            out.append({"id": "alexa:" + i, "name": "Echo %s" % i[:4].upper(), "area": "%s – „%s“" % (t, d.get("last") or "…"), "off": False})
    return sorted(out, key=lambda x: str(x.get("name")).lower())


async def voice_base(session):
    """Lautsprecher und Benutzer aus Music Assistant → (Lautsprecher, Benutzer, Einträge mit aktuellem Namen)."""
    pl, us = await ma_cmds(session, [("players/all", {}), ("auth/users", {})])
    players = sorted(({"id": str(x.get("player_id")), "name": str(x.get("name") or x.get("player_id"))} for x in pl or []
                      if x.get("player_id") and x.get("type") != "visualizer" and not str(x.get("player_id")).startswith("pj-") and x.get("enabled", True)),
                     key=lambda x: x["name"].lower())
    users = []
    for x in us or []:
        if x.get("enabled", True) and x.get("role") in ("admin", "user"):
            names = [n for n in dict.fromkeys([str(x.get("display_name") or "").strip(), str(x.get("username") or "").strip()]) if n]
            first = names[0].split(" ")[0] if names else ""
            users.append({"id": str(x.get("user_id")), "names": names + ([first] if first and first not in names else [])})
    byid = {x["id"]: x["name"] for x in players}
    entries = [dict(e, name=byid.get(e["player"], ""), missing=e["player"] not in byid) for e in SETTINGS.get("voice") or []]
    return players, users, entries, pl or []


async def voice_run(session, text, source="", dry=False, who=None, strict=False, only=False, roam="", at="", here=""):
    """Einen Satz ausführen (oder mit dry=True nur auswerten)."""
    import voice
    _, users, entries, states = await voice_base(session)
    if source and any(e.get("mics") for e in entries):       # gespeichert ist die Kennung, gemeldet wird der Name des Geräts
        names = {m["id"]: m["name"] for m in await voice_mics(session)}
        for e in entries:
            e["mics"] = [x for m in e.get("mics") or [] for x in (m, names.get(m, "")) if x]

    choice = []
    if roam:                                                 # Handy mit der Alexa-App: gehört zu dem Lautsprecher, auf dem gerade Musik läuft
        choice = voice.roam(entries, states, roam, at, here, text)
        fixed = any(roam in (e.get("mics") or []) for e in entries)

    async def cmd(command, args):
        return await MAC.cmd(session, command, args)
    try:
        res = await voice.run(str(text)[:200], [e for e in entries if not e["missing"]], users, cmd, source, dry, who, strict, states,
                              [r["player"] for r in SETTINGS.get("rooms") or [] if isinstance(r, dict) and r.get("player")], only, free=bool(roam) and not fixed, here=here if roam and not at else "")
        if roam and res.get("code") == "no_mic":
            res.update({"code": "which", "choice": choice} if choice else {"code": "no_room" if at else "where"})
    except Exception as e:
        log.warning("Sprachbefehl nicht ausführbar: %s", e)
        if "unavailable" in str(e):
            return {"ok": False, "code": "player_off"}
        return {"ok": False, "code": "ma_error", "error": str(e)[:200]}
    log.info("Sprachbefehl%s: %s → %s", " (Probe)" if dry else "", str(text)[:80],
             "%s auf %s%s" % (" – ".join(x for x in (res.get("found"), res.get("episode")) if x) or res.get("label") or res["action"], res["player"], " für " + res["user"] if res["user"] else "") if res["ok"] else res.get("code"))
    return res


VOICE_LAST = {}                                              # letzter Satz über Assist, für die Anzeige auf der Sprach-Seite


async def voice_event(session, d):
    """Satz aus Assist (Ereignis „jukeit_voice“ der Vorlage) ausführen und die Antwort zum Vorlesen zurückschicken."""
    import voice
    t0, text = time.time(), str(d.get("text") or "")
    src = [str(d.get(k) or "")[:80] for k in ("area", "device")]
    try:
        kw = {"only": str(d.get("nur_steuern")).lower() == "true"}
        if str(d.get("handy")).lower() == "true" and where_cfg()["on"]:      # Assist auf dem Handy: Raum der Person statt eines festen Raums
            src, (_, users, entries, states) = ["handy"], await voice_base(session)
            n = voice.norm(d.get("person"))
            who = next((u["id"] for u in users if n and n in [voice.norm(x) for x in u["names"]]), "") or \
                next((u["id"] for u in users if n and u["names"] and voice.norm(u["names"][0]).split(" ")[0] == n.split(" ")[0]), "")
            try:
                here = (await asyncio.wait_for(where_now(session, who, entries, states), 2))["player"] if who else ""
            except Exception as e:
                here = ""
                log.info("Raum-Erkennung: %s", e or "keine Antwort")
            kw.update(strict=True, roam="handy", here=here, who=who or None)
        res = await voice_run(session, text, src, **kw)
        if res.get("code") == "which":                       # Assist kann nicht nachfragen: gleich sagen, was fehlt
            res["assist"] = True
    except Exception as e:
        log.warning("Sprachbefehl über Assist: %s", e)
        res = {"ok": False, "code": "ma_error"}
    say = voice.speech(res, SETTINGS.get("lang") == "en")
    VOICE_LAST.clear()
    VOICE_LAST.update(at=int(t0), text=text[:200], source=src[0] or src[1], answer=say, ok=bool(res.get("ok")))
    await asyncio.sleep(max(0, 0.5 - (time.time() - t0)))    # die Automation muss erst auf die Antwort warten können
    await ha_event(session, "jukeit_voice_result", {"id": d.get("id"), "speech": say, "ok": bool(res.get("ok"))})


# ---------------------------------------------------------------- Alexa-Skill (alexa.py)
# Lernkarte: Die Erweiterung „JUKEIT Alexa“ in Home Assistant nimmt die Anfrage von Amazon entgegen und reicht sie unverändert an
# /party/alexa weiter. Hier wird geprüft, ob sie echt ist. Amazon wartet höchstens 8 Sekunden auf eine Antwort.
ALEXA_WAIT = 6.0


def alexa_cfg():
    a = SETTINGS.setdefault("alexa", {})
    for k in ("devs", "persons"):
        a.setdefault(k, {})
    return a


# ---------------------------------------------------------------- Raum-Erkennung (where.py)
WHERE_SEEN = {"t": 0.0, "for": (), "rooms": []}
WHERE_TPL = """{% set ids = (states.sensor | map(attribute='entity_id') | select('search', '_(raum|room|area|bereich|zimmer)$|^sensor[.]esp_room_') | list
 + (integration_entities('mqtt_room') + integration_entities('bermuda')) | select('match', 'sensor[.]') | list) | unique | list %}{% set ns = namespace(l=[]) %}
{% for x in ids if not state_attr(x, 'unit_of_measurement') and not state_attr(x, 'device_class') and states(x) != 'unavailable' and not states(x) | is_number %}
{% set ns.l = ns.l + [{'id': x, 'name': state_attr(x, 'friendly_name') or x, 'state': states(x)}] %}{% endfor %}{{ ns.l | to_json }}"""


def where_cfg():
    w = SETTINGS.setdefault("where", {})
    w.setdefault("on", False)
    for k in ("sensors", "rooms"):
        if not isinstance(w.get(k), dict):
            w[k] = {}
    return w


async def where_history(session, entity, seconds):
    """Zustände eines Sensors in den letzten Sekunden, aus dem Verlauf von Home Assistant."""
    import where
    now = datetime.datetime.now(datetime.timezone.utc)
    t = (now - datetime.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
    async with session.get("%s/history/period/%s" % (HA_HTTP, t), headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=10,
                           params={"filter_entity_id": entity, "end_time": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "minimal_response": "1", "no_attributes": "1", "significant_changes_only": "0"}) as r:
        return where.rows_of(await r.json()) if r.status == 200 else []


async def where_now(session, user, entries, states):
    """Lautsprecher in dem Raum, in dem die Person gerade ist → {room, player}. Ausgeschaltet oder unbekannt: beides leer."""
    import voice
    import where
    w = where_cfg()
    sensor = w["sensors"].get(user or "") or ("" if user or len(set(filter(None, w["sensors"].values()))) != 1 else next(filter(None, w["sensors"].values())))
    if not (w["on"] and SUP_TOKEN and sensor):
        return {"room": "", "player": ""}
    rows = await where_history(session, sensor, where.WINDOW)
    if not rows:                                             # Sensor steht nicht im Verlauf: aktueller Zustand
        rows = [(0, await ha_template(session, "{{ states('%s') }}" % sensor))]
    pool = [e for e in entries if not e.get("missing")] + voice.others(entries, states)
    names = {}

    def key(state):                                          # nach Lautsprecher zählen: Esszimmer und Wohnzimmer sind dann ein Raum
        room = where.clean(state)
        p = where.speaker(room, pool, w["rooms"])
        names.setdefault(p or room, room)
        return p or room
    best = where.longest(rows, time.time(), key)
    ids = {str(p.get("player_id")): p for p in states or []}
    ok = best in ids and ids[best].get("available", True) and not any(e["player"] == best and e.get("story") for e in entries)
    return {"room": names.get(best, ""), "player": best if ok else ""}


async def party_where(request):
    """Seite „Sprachbefehle“ → Raum-Erkennung: Stand lesen (GET), ändern (POST)."""
    import voice
    import where
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig", "host": False}, status=403)
    session, w = request.app["session"], where_cfg()
    if not SUP_TOKEN:
        return web.json_response({"ok": True, "ha": False})
    try:
        sensors = json.loads(await ha_template(session, WHERE_TPL) or "[]")
        _, users, entries, states = await voice_base(session)
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)[:200]}, status=502)
    if request.method == "POST":
        try:
            b = await request.json()
        except Exception:
            b = {}
        if isinstance(b.get("on"), bool):
            w["on"] = b["on"]
            if b["on"]:                                      # beim Einschalten passende Sensoren vorschlagen
                for u in users:
                    if u["id"] not in w["sensors"] and u["names"]:
                        w["sensors"][u["id"]] = where.guess(u["names"][0], sensors)
            log.info("Raum-Erkennung für Sprachbefehle: %s", "an" if w["on"] else "aus")
        if isinstance(b.get("user"), str) and isinstance(b.get("sensor"), str) and (not b["sensor"] or re.fullmatch(r"sensor\.[a-z0-9_]{1,200}", b["sensor"])):
            w["sensors"][b["user"][:64]] = b["sensor"]
            WHERE_SEEN["t"] = 0.0
        if isinstance(b.get("room"), str) and isinstance(b.get("player"), str) and b["room"].strip():
            w["rooms"].pop(b["room"][:80], None)
            if b["player"]:
                w["rooms"][b["room"][:80]] = b["player"][:120]
        save_settings()
    out = {"ok": True, "ha": True, "on": w["on"], "found": bool(sensors)}
    if w["on"]:
        used = tuple(sorted({s for s in w["sensors"].values() if s}))
        if time.monotonic() - WHERE_SEEN["t"] > 600 or WHERE_SEEN["for"] != used or not WHERE_SEEN["t"]:
            seen = set()
            for s in used:                                   # welche Räume kamen in den letzten zwei Tagen vor?
                try:
                    seen |= {where.clean(x) for _, x in await where_history(session, s, 172800)}
                except Exception:
                    pass
            WHERE_SEEN.update(t=time.monotonic(), rooms=sorted(seen - {""}))
            WHERE_SEEN["for"] = used
        pool = [e for e in entries if not e.get("missing")] + voice.others(entries, states)
        now = []
        for u in users:
            try:
                x = await where_now(session, u["id"], entries, states) if w["sensors"].get(u["id"]) else {"room": "", "player": ""}
            except Exception:
                x = {"room": "", "player": ""}
            now.append({"id": u["id"], "name": u["names"][0] if u["names"] else "", "sensor": w["sensors"].get(u["id"]) or "", "room": x["room"], "player": x["player"]})
        out.update(sensors=sensors, users=now, rooms=[{"room": r, "set": w["rooms"].get(r) or "", "auto": where.speaker(r, pool)} for r in sorted(set(WHERE_SEEN["rooms"]) | set(w["rooms"]))])
    return web.json_response(out, headers={"Cache-Control": "no-store"})


async def alexa_names(session):
    """Eigene Titel, Personen und Lautsprecher für das Sprachmodell."""
    async def get(cmd, args):
        try:
            return await MAC.cmd(session, cmd, args) or []
        except Exception:
            return []
    import voice
    _, users, entries, states = await voice_base(session)
    lists = await asyncio.gather(
        *[get("music/%s/library_items" % k, {"limit": 300}) for k in ("podcasts", "audiobooks", "playlists", "radios")],
        *[get("music/recently_played_items", {"limit": 60, "media_types": ["podcast", "audiobook", "album", "artist"], "fully_played_only": False, "userid": u["id"]}) for u in users[:10]],
        get("music/artists/library_items", {"limit": 200, "favorite": True}))
    order = lists[:2] + lists[4:-1] + lists[2:4] + lists[-1:]
    titles = list(dict.fromkeys(str(x.get("name") or "") for part in order for x in part if x.get("name")))
    places = list(dict.fromkeys(w.strip() for e in entries for w in re.split(r"[,;/]", e.get("desc") or "") + [e.get("name") or ""] if w.strip()))
    # nicht eingetragene Lautsprecher auch ansprechbar machen („Verbinde Küche mit Wohnzimmer“)
    places = list(dict.fromkeys(places + [e["name"].strip() for e in voice.others(entries, states) if e["name"].strip()]))
    return titles, [u["names"][0].split(" ")[0] for u in users if u["names"]], places


async def alexa_link(session, dev):
    """Welcher Echo war das? „Alexa Media Player“ (falls vorhanden) weiß, welcher zuletzt gefragt wurde – einmal nachsehen und merken."""
    t0 = time.time()
    if not SUP_TOKEN or await ha_template(session, "{{ integration_entities('alexa_media') | count }}") in ("", "0"):
        return
    tpl = ("{% for x in integration_entities('alexa_media') if x.startswith('media_player') and state_attr(x, 'last_called') == True %}"
           "{{ x }}|{{ state_attr(x, 'last_called_timestamp') }}{% break %}{% endfor %}")
    for _ in range(4):
        await asyncio.sleep(3)
        await ha_call(session, "alexa_media", "update_last_called", {})
        await asyncio.sleep(2)
        ent, _, ts = (await ha_template(session, tpl)).partition("|")
        try:
            near = abs(float(ts) / 1000 - t0) < 12
        except ValueError:
            near = False
        d = alexa_cfg()["devs"].get(dev)
        if ent and near and d is not None:
            d["entity"] = ent
            for e in SETTINGS.get("voice") or []:            # schon von Hand zugeordnet? Dann auf die lesbare Kennung umstellen
                e["mics"] = [ent if m == "alexa:" + dev else m for m in e.get("mics") or []]
            save_settings()
            log.info("Alexa: Echo erkannt → %s", ent)
            return


async def party_alexa(request):
    """Anfrage des Alexa-Skills."""
    import alexa
    import voice
    session, raw = request.app["session"], await request.read()
    try:
        d = json.loads(raw)
        rq, sysd = d["request"], d["context"]["System"]
        app_id, dev_id = str(sysd["application"]["applicationId"]), str((sysd.get("device") or {}).get("deviceId") or "")
    except (ValueError, KeyError, TypeError):
        return web.json_response({"error": "keine Alexa-Anfrage"}, status=400)
    sig = request.headers.get("Signature-256") or ""
    try:
        ok = await alexa.verify_signature(session, request.headers.get("SignatureCertChainUrl") or "", sig, raw)
    except Exception as e:
        log.warning("Alexa: Prüfung der Unterschrift nicht möglich: %s", e)
        ok = False
    if not ok or not alexa.fresh(rq.get("timestamp")):
        log.warning("Alexa: Anfrage abgelehnt (%s)", "zu alt" if ok else "Unterschrift fehlt" if not sig else "Unterschrift ungültig")
        return web.json_response({"error": "Unterschrift ungültig"}, status=400)
    cfg = alexa_cfg()
    if not cfg.get("skill"):                                 # der erste Skill, der sich meldet, wird gemerkt
        cfg["skill"] = app_id
        save_settings()
        log.info("Alexa: Skill verbunden")
    elif not hmac.compare_digest(cfg["skill"], app_id):
        log.warning("Alexa: Anfrage von einem anderen Skill abgelehnt")
        return web.json_response({"error": "anderer Skill"}, status=403)
    en, typ, intent = str(rq.get("locale") or "").startswith("en"), rq.get("type"), rq.get("intent") or {}
    ask = "What would you like to hear?" if en else "Was möchtest du hören?"
    if typ == "SessionEndedRequest":
        if rq.get("error"):
            log.warning("Alexa meldet einen Fehler: %s", str(rq["error"])[:300])
        return web.json_response({"version": "1.0", "response": {}})
    if typ == "LaunchRequest":
        try:
            dyn = alexa.dynamic(*await asyncio.wait_for(alexa_names(session), 3))
        except Exception:
            dyn = None
        cfg["last"] = {"at": int(time.time()), "text": "Open Jukebox" if en else "Öffne Jukebox", "answer": ask}
        save_settings()
        return web.json_response(alexa.answer(ask, False, ask, dyn))
    name = intent.get("name") or ""
    text = alexa.sentence(intent) if typ == "IntentRequest" else None
    if name in ("AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
        return web.json_response(alexa.answer(""))
    if not text:
        hilfe = ('Say for example: play the latest episode of, and then the name of the podcast.' if en
                 else "Sag zum Beispiel: Spiele die neueste Folge von, und dann den Namen des Podcasts.")
        return web.json_response(alexa.answer(hilfe if name == "AMAZON.HelpIntent" else ("Sorry, I did not get that. " if en else "Das habe ich nicht verstanden. ") + ask, False, ask))
    dev = hashlib.sha256(dev_id.encode()).hexdigest()[:12] if dev_id else ""
    # Rückfrage „Welcher Raum?“: Der Satz von eben steht in der laufenden Unterhaltung, jetzt kommt nur noch der Raum
    before, at = str(((d.get("session") or {}).get("attributes") or {}).get("satz") or "")[:200], ""
    if name == "OrtIntent":
        if not before:
            return web.json_response(alexa.answer(ask, False, ask))
        room = alexa.slot(intent, "ort")
        text, at = (before.replace("{}", room), "") if "{}" in before else (before, room)
    elif before and name in ("AMAZON.StopIntent", "AMAZON.PauseIntent"):
        return web.json_response(alexa.answer(""))           # „Stopp“ auf die Rückfrage heißt: doch nicht
    src = []
    if dev:
        known = cfg["devs"].setdefault(dev, {})
        known.update(seen=int(time.time()), last=text.replace(" auf {}", "")[:80])
        src = [x for x in (known.get("entity"), "alexa:" + dev) if x]
        if not known.get("entity") and time.time() - known.get("tried", 0) > 600:
            known["tried"] = int(time.time())
            asyncio.ensure_future(alexa_link(session, dev))
    who, person = None, str((sysd.get("person") or {}).get("personId") or "")
    if person:                                               # Alexa hat die Stimme erkannt
        pid = hashlib.sha256(person.encode()).hexdigest()[:12]
        p = cfg["persons"].setdefault(pid, {"user": ""})
        p.update(seen=int(time.time()), last=text[:80])
        who = p.get("user") or None
    here, phone = "", bool(dev and cfg["devs"][dev].get("roam"))
    if phone and where_cfg()["on"] and not at:               # In welchem Raum ist die Person? Klappt das nicht schnell genug, geht es ohne weiter
        try:
            _, _, entries, states = await asyncio.wait_for(voice_base(session), 1.5)
            here = (await asyncio.wait_for(where_now(session, who or cfg["devs"][dev].get("user"), entries, states), 1.5))["player"]
        except Exception as e:
            log.info("Raum-Erkennung: %s", e or "keine Antwort")
        if here and "{}" in text:                            # „Übertrage die Musik“: hierher – außer sie läuft hier schon
            import voice_ctl
            if not voice_ctl.House(states).music(here):
                text = text.replace("{}", next((str(x.get("name")) for x in states if str(x.get("player_id")) == here), "{}"))
    if "{}" in text:                                         # „Übertrage die Musik“ ohne Ziel
        wohin = "To which room?" if en else "In welchen Raum?"
        return web.json_response(alexa.answer(wohin, False, wohin, keep={"satz": text}))
    job = asyncio.ensure_future(voice_run(session, text, src, False, who, True, only=name in ("VorIntent", "ZurueckIntent", "WeiterspielenIntent", "MitnehmenIntent", "UmzugIntent", "LauterIntent", "LeiserIntent", "PauseIntent", "WasIntent"), roam="alexa:" + dev if phone else "", at=at, here=here))
    done, _ = await asyncio.wait({job}, timeout=ALEXA_WAIT)
    if done and job.result().get("code") == "which":
        say = voice.speech(job.result(), en)
        cfg["last"] = {"at": int(time.time()), "text": text, "answer": say}
        save_settings()
        return web.json_response(alexa.answer(say, False, say, keep={"satz": text}))
    say = voice.speech(job.result(), en) if done else ("One moment, I am starting it." if en else "Einen Moment, ich starte es.")
    cfg["last"] = {"at": int(time.time()), "text": text, "answer": say}
    save_settings()
    return web.json_response(alexa.answer(say))


async def party_alexa_hello(request):
    """Die Erweiterung in Home Assistant meldet ihre Adresse. Nur aus dem internen Netz des Supervisors, nicht aus dem WLAN."""
    try:
        ip = ipaddress.ip_address(request.remote or "")
        intern = ip.is_loopback or ip in ipaddress.ip_network("172.30.32.0/23")
    except ValueError:
        intern = False
    if not intern:
        return web.json_response({"ok": False}, status=403)
    if request.method == "POST":
        try:
            url = str((await request.json()).get("url") or "")
        except Exception:
            url = ""
        if url.startswith("https://") and len(url) < 400:
            alexa_cfg()["url"] = url
            save_settings()
            log.info("Alexa: Erweiterung in Home Assistant verbunden")
    return web.json_response({"ok": True, "app": "jukeit"})


async def party_alexa_setup(request):
    """Einrichtung auf der Sprach-Seite: Stand (GET), Sprachmodell (GET ?model=de-DE), Stimmen zuordnen und Skill vergessen (POST)."""
    import alexa
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig", "host": False}, status=403)
    cfg = alexa_cfg()
    loc = request.query.get("model") or ""
    if loc:
        if loc not in ("de-DE", "en-US", "en-GB"):
            return web.json_response({"ok": False}, status=400)
        try:
            return web.json_response(alexa.model(loc, *await alexa_names(request.app["session"]), name=cfg.get("name") or ""), dumps=lambda x: json.dumps(x, ensure_ascii=False, indent=1))
        except Exception as e:
            return web.json_response({"ok": False, "error": str(e)[:200]}, status=502)
    if request.method == "POST":
        try:
            b = await request.json()
        except Exception:
            b = {}
        if isinstance(b.get("name"), str):
            cfg["name"] = alexa.call_name(b["name"], b.get("en") is True)
        if b.get("forget") is True:
            cfg.pop("skill", None)
        if isinstance(b.get("person"), str) and b["person"] in cfg["persons"]:
            cfg["persons"][b["person"]]["user"] = str(b.get("user") or "")[:64]
        if isinstance(b.get("roam"), str) and b["roam"] in cfg["devs"]:
            if isinstance(b.get("on"), bool):
                cfg["devs"][b["roam"]]["roam"] = b["on"]
            if isinstance(b.get("user"), str):               # wem gehört das Handy? (für die Raum-Erkennung)
                cfg["devs"][b["roam"]]["user"] = b["user"][:64]
        save_settings()
    return web.json_response({"ok": True, "url": cfg.get("url") or "", "skill": bool(cfg.get("skill")), "name": cfg.get("name") or "", "last": cfg.get("last") or {},
                              "devs": [{"id": k, "seen": v.get("seen") or 0, "last": v.get("last") or "", "roam": bool(v.get("roam")), "user": v.get("user") or ""}
                                       for k, v in sorted(cfg["devs"].items(), key=lambda x: -(x[1].get("seen") or 0)) if v.get("roam") or not v.get("entity")][:8],
                              "persons": [dict(v, id=k) for k, v in cfg["persons"].items()]}, headers={"Cache-Control": "no-store"})


async def party_voice(request):
    """Sprach-Seite: Einträge lesen (GET) · speichern oder einen Satz ausprobieren (POST)."""
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig", "host": False}, status=403)
    session = request.app["session"]
    if request.method == "POST":
        try:
            body = await request.json()
        except Exception:
            body = {}
        if not isinstance(body, dict):
            body = {}
        if isinstance(body.get("text"), str):
            if not body["text"].strip():
                return web.json_response({"ok": False, "code": "no_query"})
            return web.json_response(await voice_run(session, body["text"], str(body.get("source") or "")[:80], bool(body.get("dry"))))
        if isinstance(body.get("entries"), list):
            SETTINGS["voice"] = [c for c in (clean_voice(e) for e in body["entries"][:40]) if c]
            save_settings()
            log.info("Sprach-Seite: %d Lautsprecher gespeichert", len(SETTINGS["voice"]))
    try:
        players, users, entries, _ = await voice_base(session)
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)[:200]}, status=502)
    return web.json_response({"ok": True, "players": players, "users": [{"id": u["id"], "name": u["names"][0]} for u in users if u["names"]], "entries": entries, "mics": await voice_mics(session), "last": VOICE_LAST, "ha": bool(SUP_TOKEN)},
                             headers={"Cache-Control": "no-store"})


async def rename_check(app):
    """Lampen und Einrichtung merken sich ihren Lautsprecher am Namen. Wird er in Music Assistant umbenannt, ziehen wir den neuen Namen hier nach.
    Lernkarte: Die Kennung (player_id) bleibt beim Umbenennen gleich. Wir merken uns „Kennung → Name“ und sehen so, wer jetzt anders heißt."""
    import goveesync
    pl = await MAC.cmd(app["session"], "players/all") or []
    now = {str(p["player_id"]): str(p.get("name") or "").strip() for p in pl
           if p.get("player_id") and str(p.get("name") or "").strip() and not str(p["player_id"]).startswith("pj-")}
    known = SETTINGS.get("player_names") if isinstance(SETTINGS.get("player_names"), dict) else {}
    used = {n.lower() for n in now.values()}
    new = {known[i].lower(): n for i, n in now.items() if known.get(i) and known[i] != n and known[i].lower() not in used}
    if {**known, **now} != known:
        SETTINGS["player_names"] = {**known, **now}
        save_settings()
    if not new:
        return
    fix = lambda v: new.get(str(v or "").strip().lower())
    opts = [k for k in ("party_player", "dmx_player", "wled_player", "ha_lights_player") if fix(OPT.get(k))]
    for k in opts:
        log.info("Lautsprecher umbenannt: „%s“ → „%s“ (%s)", OPT[k], fix(OPT[k]), k)
        SETTINGS.setdefault("opt", {})[k] = OPT[k] = fix(OPT[k])
    if opts:
        save_settings()
        await light_restart(app, {ui_opt_kind(k)[1] for k in opts} - {""})
    lamps = goveesync.OVERRIDE
    if lamps and any(fix(x.get("player")) for x in lamps):
        log.info("Lautsprecher umbenannt: %d Lampe(n) folgen jetzt dem neuen Namen", sum(1 for x in lamps if fix(x.get("player"))))
        await licht_save(app, [dict(x, player=fix(x.get("player")) or x.get("player") or "") for x in lamps])


async def rename_loop(app):
    while True:
        try:
            await rename_check(app)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.debug("Namen der Lautsprecher: %s", e)
        await asyncio.sleep(60)


def licht_write(lamps):
    """Lampen und Raumbild in die Datei der Licht-Seite schreiben."""
    import goveesync
    tmp = LICHT_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"lamps": lamps, "bild": goveesync.PICTURE["now"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(LICHT_FILE)


async def licht_save(app, new):
    """Lampen speichern (ab dann gelten sie statt der Add-on-Konfiguration) und sofort anwenden."""
    import goveesync
    licht_write(new)
    goveesync.OVERRIDE = new
    wh = str(OPT.get("wled_host") or "").strip()
    if wh and app.get("wled") and any(x.get("proto") == "wled" and x.get("ip") == wh for x in new):
        app.pop("wled").cancel()                                     # die Jukebox steuert den Streifen jetzt selbst → Audio Sync dorthin beenden
        LIGHT_FIX.pop("wled", None)
        log.info("WLED %s wird ab jetzt von der Jukebox selbst gesteuert – Audio Sync dorthin beendet", wh)
    await licht_apply(app)


async def licht_apply(app):
    """Nur die Lampen neu starten, an denen sich etwas geändert hat (dauert je Lampe ein, zwei Sekunden)."""
    import goveesync
    want = {i: o for i, o in enumerate(goveesync.lamp_options(OPT), 1)} if OPT.get("ma_token") else {}
    changed = 0
    for i in sorted(set(GOV_PAGE) | set(want)):
        page = goveesync.lamp_page(want[i]) if i in want else None
        if page == GOV_PAGE.get(i):
            continue
        changed += 1
        await govee_stop(app, i)
        if i in want:
            govee_start(app, i, want[i], quick=True)
    log.info("Licht-Seite: gespeichert – %d Lampe(n) neu gestartet", changed)


# ---------------------------------------------------------------- Klang-Analyse jetzt holen (Knopf in ⚙)
# Lernkarte: Die Feindaten holt die Zusatz-App „JUKEIT Klang-Analyse“ (Ordner jukeit_analyse). JUKEIT darf sie nicht selbst starten, bittet aber
# Home Assistant darum (Aktion hassio.app_start). Beide Apps kommen aus demselben Repo, darum hat ihr Name denselben Anfang wie unserer.
# Ob es geklappt hat, steht in ihrer Datei: Am Ende jedes gelungenen Laufs trägt sie dort die Uhrzeit ein (meta: last_run).
ANALYSE = {"at": 0.0, "slug": ""}


async def sup_info(session, slug):
    """Auskunft des Supervisors über eine App – None, wenn es sie hier nicht gibt."""
    try:
        async with session.get(f"http://supervisor/addons/{slug}/info", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=8) as r:
            return ((await r.json()).get("data") or None) if r.status == 200 else None
    except Exception as e:
        log.info("Klang-Analyse: Supervisor antwortet nicht – %s", e)
        return None


def analyse_stand():
    """Wie viele Titel liegen in der Ablage, und wann lief der Helfer zuletzt durch?"""
    import sqlite3
    from wavecue import ANALYSIS_DB
    try:
        con = sqlite3.connect(f"file:{ANALYSIS_DB}?mode=ro", uri=True, timeout=3)
        try:
            n = con.execute("SELECT count(*) FROM tracks").fetchone()[0]
            last = con.execute("SELECT value FROM meta WHERE key='last_run'").fetchone()
        finally:
            con.close()
        return {"titel": n, "zuletzt": int(float(last[0])) if last else 0}
    except (sqlite3.Error, ValueError, OSError):
        return {"titel": 0, "zuletzt": 0}


async def analyse_state(app):
    if not SUP_TOKEN:
        return {"ok": True, "da": False, "ha": False}
    if not ANALYSE["slug"]:
        me = str((await sup_info(app["session"], "self") or {}).get("slug") or "")
        if me.endswith("_party_jukebox"):
            ANALYSE["slug"] = me[:-len("party_jukebox")] + "jukeit_analyse"
    a = await sup_info(app["session"], ANALYSE["slug"]) if ANALYSE["slug"] else None
    st = await asyncio.get_running_loop().run_in_executor(None, analyse_stand)
    return {"ok": True, "ha": True, "da": bool(a and a.get("version")), "laeuft": bool(a) and a.get("state") in ("started", "startup"),
            "schutz": bool(a) and a.get("protected") is True, "slug": ANALYSE["slug"], "gestartet": int(ANALYSE["at"]), **st}


async def party_analyse(request):
    """Klang-Analyse: Stand lesen (GET) · Zusatz-App einmal starten (POST)."""
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig", "host": False}, status=403)
    app = request.app
    st = await analyse_state(app)
    if request.method == "POST":
        err = ("Die App „JUKEIT Klang-Analyse“ ist nicht installiert" if not st["da"] else
               "Bei „JUKEIT Klang-Analyse“ ist der Schutzmodus noch an – bitte dort ausschalten" if st["schutz"] else "")
        if err:
            return web.json_response(dict(st, ok=False, error=err), status=409)
        if not st["laeuft"]:
            ok = False
            for svc, key in (("app_start", "app"), ("addon_start", "addon")):     # vor Home Assistant 2026.2 hieß es „addon“
                try:
                    async with app["session"].post(f"{HA_HTTP}/services/hassio/{svc}", json={key: st["slug"]},
                                                   headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=60) as r:
                        ok = r.status < 300
                except asyncio.TimeoutError:
                    ok = True                                        # Home Assistant wartet auf den Start – der läuft weiter
                except Exception as e:
                    log.info("Klang-Analyse: %s – %s", svc, e)
                if ok:
                    break
            if not ok:
                return web.json_response(dict(st, ok=False, error="Home Assistant konnte die App nicht starten"), status=502)
            ANALYSE["at"] = time.time()
            log.info("Klang-Analyse: von Hand gestartet (%s)", st["slug"])
            st.update(laeuft=True, gestartet=int(ANALYSE["at"]))
    return web.json_response(st, headers={"Cache-Control": "no-store"})


async def party_licht(request):
    """Licht-Seite: Lampen lesen (GET) · speichern und sofort anwenden, Testmuster, zurücksetzen (POST)."""
    if not is_host(request):
        return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig", "host": False}, status=403)
    import goveesync
    app = request.app
    if request.method == "POST":
        try:
            body = await request.json()
        except Exception:
            body = {}
        if not isinstance(body, dict):
            body = {}
        if body.get("test"):
            gov = GOV.get(int(body["test"]))
            if not gov:
                return web.json_response({"ok": False, "error": "Diese Lampe läuft gerade nicht"}, status=404)
            if not gov.testing:
                asyncio.create_task(gov.test_pattern())
            return web.json_response({"ok": True})
        if body.get("blink"):                                        # Lampe zeigen: Welche ist das, und steht sie auf der richtigen Seite?
            gov = GOV.get(int(body["blink"]))
            if not gov:
                return web.json_response({"ok": False, "error": "Diese Lampe läuft gerade nicht"}, status=404)
            asyncio.create_task(gov.blink())
            return web.json_response({"ok": True})
        if body.get("bild"):                                         # Raumbild: gilt sofort, keine Lampe startet neu
            if body["bild"] not in goveesync.PICTURES:
                return web.json_response({"ok": False, "error": "Dieses Raumbild gibt es nicht"}, status=400)
            goveesync.PICTURE["now"] = body["bild"]
            licht_write(goveesync.OVERRIDE if goveesync.OVERRIDE is not None else [GOV_PAGE[i] for i in sorted(GOV_PAGE)])
            if goveesync.OVERRIDE is None:
                goveesync.OVERRIDE = [GOV_PAGE[i] for i in sorted(GOV_PAGE)]
            log.info("Licht-Seite: Raumbild jetzt „%s“", body["bild"])
            return web.json_response({"ok": True, "bild": body["bild"]})
        if body.get("hue_pair"):                                     # einmalig: Schlüssel bei der Hue Bridge holen (Knopf vorher drücken)
            import huestream
            ok, msg = await huestream.pair(request.app["session"], str(body["hue_pair"]).strip())
            return web.json_response({"ok": ok, "error": None if ok else msg, "message": msg}, status=200 if ok else 409)
        if body.get("reset"):
            try:
                LICHT_FILE.unlink()
            except FileNotFoundError:
                pass
            goveesync.OVERRIDE = None
            log.info("Licht-Seite: zurückgesetzt – es gilt wieder die Add-on-Konfiguration")
        elif isinstance(body.get("lamps"), list):
            try:
                new = [licht_clean(x) for x in body["lamps"][:12]]
            except Exception as e:
                return web.json_response({"ok": False, "error": str(e)}, status=400)
            await licht_save(app, new)
            return web.json_response(await licht_state(app), headers={"Cache-Control": "no-cache"})
        else:
            return web.json_response({"ok": False, "error": "Nichts zu tun"}, status=400)
        await licht_apply(app)
    return web.json_response(await licht_state(app), headers={"Cache-Control": "no-cache"})


async def party_goveeproto(request):
    """Paket-Form einer Govee-Lampe im laufenden Betrieb umschalten (zum Ausprobieren, gilt bis zum Neustart).
    ?ip=192.168.x.y&proto=standard|razer|dreams|v2|app|ganz  – ohne Angaben: Liste der Lampen."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    from goveesync import GoveeSync, PROTOS
    ip, proto = request.query.get("ip") or "", (request.query.get("proto") or "").lower()
    seg = request.query.get("n") or ""
    hit = [g for g in GoveeSync.all if ip in g.hosts]
    for g in hit:
        if proto in PROTOS:
            g.proto = proto
            g.taken = False                                           # neu „übernehmen“ (Echtzeit-Modus an bzw. weglassen)
        if seg.isdigit() and 1 <= int(seg) <= 60 and int(seg) != g.n:
            return web.json_response({"ok": False, "msg": "Segmente nur über die Konfiguration"})
        log.info("%s: Paket-Form jetzt %s", g.tag, g.proto)
    return web.json_response({"ok": bool(hit) or not ip, "lampen": [{"ip": ",".join(g.hosts), "form": g.proto, "segmente": g.n, "effekt": g.effect,
                                                                     "bilder": g.sent} for g in GoveeSync.all]})


async def autoplay_watch_loop(app):
    conn = MAConn(app["session"])
    while True:
        await asyncio.sleep(5)
        if not OPT.get("ma_token"):
            continue
        try:
            qs = await conn.cmd("player_queues/all") or []
            for q in qs:
                if q.get("state") == "playing":
                    prog_note(q)
                qid = q.get("queue_id")
                n, cur = int(q.get("items") or 0), q.get("current_index")
                if not qid or cur is None:
                    continue
                st = AUTOQ.setdefault(qid, {"n": n, "cur": cur, "ids": []})
                n0 = st["n"]
                # Lernkarte: Ab Music Assistant 2.11 sagt jeder Eintrag selbst, ob Autoplay ihn angehängt hat
                # (added_by_autoplay). Dann brauchen wir das Beobachten und Schätzen darunter nicht mehr.
                if n != n0 or "native" not in st:
                    tail = await conn.cmd("player_queues/items", {"queue_id": qid, "limit": 200, "offset": max(0, int(cur))}) or []
                    st["native"] = bool(tail) and "added_by_autoplay" in tail[0]
                    if st["native"]:
                        seen = {x.get("queue_item_id") for x in tail}
                        auto = [x["queue_item_id"] for x in tail if x.get("added_by_autoplay") and x.get("queue_item_id")]
                        st["ids"] = ([i for i in st["ids"] if i not in seen] + auto)[-300:]   # schon gespielte bleiben markiert
                if st.get("native"):
                    pass
                elif n < n0 - 2 or (cur < st["cur"] - 3 and n != n0):
                    st["ids"] = []          # neue Liste geladen → alte Markierungen weg
                elif n > n0 and (n0 - cur) < 6 and (q.get("autoplay_enabled") or q.get("dont_stop_the_music_enabled")
                                                     or q.get("is_dynamic")) \
                        and now() - USER_ADD.get(qid, 0) > 20:
                    items = await conn.cmd("player_queues/items", {"queue_id": qid, "limit": n - n0, "offset": n0}) or []
                    new = [x.get("queue_item_id") for x in items if x.get("queue_item_id")]
                    st["ids"] = (st["ids"] + new)[-300:]
                    log.info("Autoplay in %s: %d Titel angehängt", q.get("display_name") or qid, len(new))
                st["n"], st["cur"] = n, cur
            prog_save()
        except Exception as e:
            log.debug("Autoplay-Wächter: %s", e)
            await conn.close()


async def queue_add_behind(request):
    """Jukebox "Hinten anstellen": Titel kommen hinter die eigenen Songs, Autoplay-Titel bleiben hinten.
    Auch bei Zufallswiedergabe bleibt die Reihenfolge der kommenden Titel, wie sie war (MA würde neu mischen)."""
    if not is_co(request):
        return web.json_response({"error": "Gastgeber-PIN nötig"}, status=403)
    b = await request.json()
    qid, media = str(b.get("queue_id") or ""), b.get("media")
    if not qid or not media:
        return web.json_response({"error": "queue_id/media fehlt"}, status=400)
    session = request.app["session"]
    USER_ADD[qid] = now()
    # Lernkarte: Endless Mix (dynamische Warteschlange)
    # Läuft ein Endless Mix, baut MA bei "add" die GANZE restliche Liste neu als Mix – hinzugefügte Songs
    # werden nur "Zutat" und können verschwinden. Bei "next" bleibt ein einzelner Titel aber wörtlich drin.
    # Darum: Titel mit "next" einfügen und dann hinter die bisher gewünschten Songs schieben.
    try:
        q = await MAC.cmd(session, "player_queues/get", {"queue_id": qid}) or {}
        dyn = bool(q.get("is_dynamic"))
        track = isinstance(media, str) and "://track/" in media
        args = {"queue_id": qid, "media": media, "option": "next" if (dyn and track) else "add"}
        if b.get("user"):
            args["user"] = b["user"]
        cur, buf = q.get("current_index"), q.get("index_in_buffer")
        start = max(x for x in (cur, buf, -1) if x is not None) + 1
        before = []
        if cur is not None:
            before = [x.get("queue_item_id") for x in
                      (await MAC.cmd(session, "player_queues/items", {"queue_id": qid, "limit": 500, "offset": start}) or [])]
        try:
            await MAC.cmd(session, "player_queues/play_media", args)
        except Exception:
            if "user" not in args:
                raise
            args.pop("user")
            await MAC.cmd(session, "player_queues/play_media", args)
        USER_ADD[qid] = now()
        if cur is None or (dyn and not track):   # Album/Playlist im Endless Mix: MA mischt selbst
            return web.json_response({"ok": True, "moved": 0})
        after = []
        for wait in (0.4, 1.0, 2.0):   # MA braucht manchmal einen Moment, bis der neue Titel in der Liste steht
            await asyncio.sleep(wait)
            after = [x.get("queue_item_id") for x in
                     (await MAC.cmd(session, "player_queues/items", {"queue_id": qid, "limit": 500, "offset": start}) or [])]
            if any(i not in set(before) for i in after):
                break
        auto = set((AUTOQ.get(qid) or {}).get("ids") or [])
        bset, aset = set(before), set(after)
        new = [i for i in after if i not in bset]
        keep = [i for i in before if i in aset]
        ul = USERQ.setdefault(qid, [])
        # Lernkarte: Reihenfolge herstellen
        # Gewünschter Anfang P der kommenden Titel; der Rest bleibt, wie MA ihn hat.
        # "move_item" mit pos_shift 0 setzt einen Titel direkt hinter den laufenden/gepufferten –
        # P rückwärts so verschoben ergibt genau P vorne. Das hängt nicht von Positionen ab,
        # die sich zwischendurch ändern könnten (MA mischt bei Zufall/Endless Mix selbst um).
        if dyn:
            # Endless Mix: Wünsche vorne in Wunsch-Reihenfolge, danach der Mix
            P = [i for i in ul if i in aset and i not in new] + new
        elif any(i in auto for i in after) or after != keep + new:
            # normale Liste: eigene Songs (alte Reihenfolge) + neuer Titel, Autoplay-Titel danach
            P = [i for i in keep if i not in auto] + new
        else:
            P = []
        USERQ[qid] = ([i for i in ul if i in aset] + new)[-200:]
        if not P or after[:len(P)] == P:
            log.info("Hinten angestellt in %s (%s): %d neue Titel, nichts zu verschieben",
                     qid, "Endless Mix" if dyn else "Liste", len(new))
            return web.json_response({"ok": True, "moved": 0})
        calls = [("player_queues/move_item", {"queue_id": qid, "queue_item_id": iid, "pos_shift": 0}) for iid in reversed(P)]
        await ma_cmds(session, calls)
        log.info("Hinten angestellt in %s (%s): %d neue Titel hinter %d eigene, %d Autoplay-Titel dahinter",
                 qid, "Endless Mix" if dyn else "Liste", len(new), len(P) - len(new), len([i for i in after if i in auto]))
        return web.json_response({"ok": True, "moved": len(calls)})
    except Exception as e:
        log.info("Hinten anstellen: %s", e)
        return web.json_response({"error": str(e)}, status=500)


# ---------------------------------------------------------------- Party-HTTP
async def party_hb(request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    PARTY.heartbeat(data if isinstance(data, dict) else {})
    PARTY.save()
    return web.json_response({"ok": True, "c": len(PARTY.guests)})


_last_skip = {"u": "", "t": 0}


# Lernkarte: Limit je Gerät
# Die Sperren der Party-Seite (z. B. 90 s zwischen zwei Getränken) hängen an einer Kennung, die das Handy selbst
# mitschickt – wer tricksen will, schickt einfach jedes Mal eine neue. Darum zählt hier zusätzlich die Adresse des
# Geräts im Heimnetz: so viele Ereignisse je Minute sind für einen Gast reichlich, für Dauerfeuer zu wenig.
EV_LIMITS = {"beer": (2, 60), "wish": (10, 60), "boost": (6, 60), "vote": (30, 60)}   # Art → (Anzahl, Sekunden)
EV_SEEN = {}   # (Adresse, Art) → [Zeitpunkte]


def ev_allowed(request, typ):
    lim = EV_LIMITS.get(typ)
    if not lim or via_ingress(request):      # über Home Assistant teilen sich alle dieselbe Adresse
        return True
    t, key = time.time(), (request.remote or "?", typ)
    seen = [x for x in EV_SEEN.get(key, []) if t - x < lim[1]]
    if len(seen) >= lim[0]:
        EV_SEEN[key] = seen
        return False
    EV_SEEN[key] = seen + [t]
    if len(EV_SEEN) > 2000:                   # nicht endlos wachsen
        for k in [k for k, v in EV_SEEN.items() if not v or t - v[-1] > 120]:
            EV_SEEN.pop(k, None)
    return True


async def party_ev(request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    if not isinstance(data, dict):
        return web.json_response({"ok": False}, status=400)
    if not ev_allowed(request, str(data.get("type") or "")):
        return web.json_response({"ok": False, "error": "Zu viele Anfragen – bitte kurz warten"}, status=429)
    if data.get("type") == "beer" and not setting("drinks_on", True):
        return web.json_response({"ok": False}, status=403)
    typ = PARTY.event(data)
    PARTY.save()
    session = request.app["session"]
    qid = str(data.get("q") or "")[:60]
    if typ == "wish":
        asyncio.create_task(run_script(session, OPT.get("script_wish")))
        if data.get("b"):   # normaler Wunsch: kein Ton auf der Box, nur beim Vordrängeln
            asyncio.create_task(box_sound(session, "boost", qid, data.get("name")))
    elif typ == "boost":
        asyncio.create_task(run_script(session, OPT.get("script_boost")))
        asyncio.create_task(box_sound(session, "boost", qid, data.get("name")))   # Vordrängeln aus der Warteschlange (nach Wunsch: schon gelaufen, 4-s-Sperre)
    elif typ == "beer":
        x = PARTY.bi[-1]
        asyncio.create_task(run_script(session, OPT.get("script_drink")))
        asyncio.create_task(box_sound(session, "beer", qid))
        asyncio.create_task(notify_drink(session, x))
    elif typ == "vote" and setting("skip_votes", OPT.get("skip_votes", True)):
        down, up, need = len(PARTY.down), len(PARTY.up), PARTY.need()
        if down >= need and down > up and PARTY.vq and _last_skip["u"] != PARTY.vu:
            _last_skip.update(u=PARTY.vu, t=now())
            asyncio.create_task(skip(session, PARTY.vq, PARTY.vu))
    return web.json_response({"ok": typ is not None, "type": typ})


_sfx_last = {"t": 0.0}


def _own_addr():
    """Adresse dieses Add-ons im internen Netz – darüber holt Music Assistant die Ton-Datei."""
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return socket.gethostname()


TV_PLAYER = {"pid": "", "t": 0.0}   # Player, den die TV-Anzeige gerade zeigt (meldet sie jede Minute)


def _song_key(name, artist=""):
    """Titel/Interpret vergleichbar machen: Klammern (Remastered, Radio Edit, feat. …) und Satzzeichen weg."""
    n = re.sub(r"\s*[\(\[].*?[\)\]]", "", str(name or "").lower())
    n = re.sub(r"\s+-\s+.*$", "", n)                   # "Titel - Remastered 2011"
    n = re.sub(r"\bfeat\.?.*$|\bft\..*$", "", n)
    n = re.sub(r"[^\w]+", " ", n).strip()
    a = re.sub(r"[^\w]+", " ", str(artist or "").lower().split(",")[0].split("&")[0].split(" feat")[0]).strip()
    return n + "|" + a


async def party_dupe(request):
    """Ist der Wunsch schon in der Warteschlange oder lief er in den letzten 3 Stunden? (Schalter "no_dupes")"""
    if not setting("no_dupes", True):
        return web.json_response({"dupe": False})
    q = str(request.query.get("q") or "")[:60] or PARTY.vq
    uri = str(request.query.get("uri") or "")
    key = _song_key(request.query.get("name"), request.query.get("artist"))
    if not q or (not uri and key.startswith("|")):
        return web.json_response({"dupe": False})
    session = request.app["session"]
    try:
        qu = await MAC.cmd(session, "player_queues/get", {"queue_id": q}) or {}
        cur = int(qu.get("current_index") or 0)
        start = max(0, cur - 60)   # zuletzt gespielte + alles was noch kommt (max. 300)
        items = await MAC.cmd(session, "player_queues/items", {"queue_id": q, "limit": 300, "offset": start}) or []
        cutoff = now() - 3 * 3600
        for i, it in enumerate(items):
            idx = start + i
            mi = it.get("media_item") or {}
            played = idx < cur
            if played and (mi.get("last_played") or 0) and mi.get("last_played") < cutoff:
                continue
            arts = ", ".join(a.get("name", "") for a in (mi.get("artists") or []) if isinstance(a, dict))
            same = (uri and mi.get("uri") == uri) or (not key.startswith("|") and _song_key(mi.get("name") or it.get("name"), arts) == key)
            if same:
                where = "läuft gerade" if idx == cur else ("lief schon" if played else "ist schon gewünscht")
                return web.json_response({"dupe": True, "where": where})
    except Exception as e:
        log.info("Doppel-Prüfung: %s", e)
    return web.json_response({"dupe": False})


_players = {"t": 0.0, "ids": set()}


async def known_players(session):
    """Kennungen aller Lautsprecher aus Music Assistant, 30 s gemerkt"""
    if time.time() - _players["t"] > 30:
        try:
            _players.update(t=time.time(), ids={p.get("player_id") for p in await MAC.cmd(session, "players/all") or []})
        except Exception as e:
            log.info("Lautsprecher-Liste nicht lesbar: %s", e)
            _players["t"] = time.time() - 20
    return _players["ids"]


async def party_tvplayer(request):
    try:
        d = await request.json()
    except Exception:
        d = {}
    pid = str((d or {}).get("pid") or "")[:120] if isinstance(d, dict) else ""
    if pid and pid != TV_PLAYER["pid"] and pid not in await known_players(request.app["session"]):
        return web.json_response({"ok": False}, status=404)   # nur Lautsprecher, die Music Assistant wirklich kennt
    if pid:
        if pid != TV_PLAYER["pid"]:
            log.info("TV zeigt Player %s", pid)
        TV_PLAYER.update(pid=pid, t=now())
    return web.json_response({"ok": bool(pid)})


async def box_sound(session, kind, qid="", name=""):
    """Wunsch-Klimpern, Buh beim Vordrängeln, Einschenken beim Bier – zusätzlich auf dem Lautsprecher, den der Fernseher zeigt.
    Music Assistant spielt die Datei als Durchsage (Musik wird kurz leiser bzw. unterbrochen). Höchstens alle 4 s."""
    if not setting("box_sounds", True) or now() - _sfx_last["t"] < 4:
        return
    _sfx_last["t"] = now()
    try:
        # 1. der Player, den der Fernseher zeigt (gemeldet in den letzten 3 min), 2. Party-Player-Option,
        # 3. Queue des Gastes, 4. der gerade spielende Player
        tv = TV_PLAYER["pid"] if now() - TV_PLAYER["t"] < 180 else ""
        pid = tv or await resolve_player(session) or qid or PARTY.vq
        if not pid:   # sonst: der Player, der gerade spielt
            for p in await MAC.cmd(session, "players/all") or []:
                if p.get("playback_state") == "playing" or p.get("state") == "playing":
                    pid = p.get("player_id"); break
        if not pid:
            return
        url = "http://%s:%d/sfx/%s.mp3" % (_own_addr(), PORT, kind)
        # Lief Musik? Dann prüfen wir danach, ob sie wieder läuft (manche Boxen setzen nach Durchsagen nicht fort)
        q = {}
        try:
            q = await MAC.cmd(session, "player_queues/get_active_queue", {"player_id": pid}) or {}
        except Exception:
            pass
        was_playing = q.get("state") == "playing"
        await MAC.cmd(session, "players/cmd/play_announcement", {"player_id": pid, "url": url, "pre_announce": False})
        log.info("Party-Ton %s auf %s", kind, pid)
        if was_playing and q.get("queue_id"):
            await asyncio.sleep(12)
            q2 = await MAC.cmd(session, "player_queues/get", {"queue_id": q["queue_id"]}) or {}
            if q2.get("state") != "playing":
                log.info("Nach Party-Ton läuft %s nicht weiter – setze fort", q["queue_id"])
                await MAC.cmd(session, "player_queues/resume", {"queue_id": q["queue_id"]})
    except Exception as e:
        log.info("Party-Ton %s: %s", kind, e)


async def resolve_player(session):
    """Option party_player (ID oder Anzeigename) → MA-Player-ID; None, wenn leer oder nicht gefunden."""
    want = (OPT.get("party_player") or "").strip()
    if not want:
        return None
    try:
        for p in await MAC.cmd(session, "players/all") or []:
            if want in (p.get("player_id"), p.get("display_name"), p.get("name")) or \
                    want.lower() == str(p.get("display_name") or p.get("name") or "").lower():
                return p.get("player_id")
        log.warning("Party-Player '%s' nicht in Music Assistant gefunden – nehme den Player der Abstimmung", want)
    except Exception as e:
        log.info("Player-Liste nicht abrufbar: %s", e)
    return None


async def skip(session, queue_id, uri):
    """Überspringt nur, wenn in der Queue wirklich noch der abgestimmte Song läuft (Gäste geben die Queue-ID vor)."""
    try:
        qid = await resolve_player(session) or queue_id
        q = await MAC.cmd(session, "player_queues/get", {"queue_id": qid}) or {}
        cur = ((q.get("current_item") or {}).get("media_item") or {}).get("uri") or ""
        if not cur or cur != uri:
            log.info("Kein Skip: laufender Song (%s) ist nicht der abgestimmte (%s)", cur, uri)
            return
        await MAC.cmd(session, "player_queues/next", {"queue_id": qid})
        log.info("Song übersprungen (Mehrheit 👎) in %s", qid)
    except Exception as e:
        log.warning("Überspringen fehlgeschlagen: %s", e)


_join = {"code": None, "url": None, "t": 0}


async def party_join(request):
    """Liefert den aktuellen MA-Party-Join-Code (für Gäste ohne QR-Parameter), 60 s zwischengespeichert."""
    if not _join["code"] or now() - _join["t"] > 60:
        try:
            url = await MAC.cmd(request.app["session"], "party/url")
            url = url if isinstance(url, str) else (url or {}).get("url", "")
            code = parse_qs(urlparse(url).query).get("join", [None])[0]
            _join.update(code=code, url=url, t=now())
        except Exception as e:
            log.info("Join-Code nicht abrufbar: %s", e)
            return web.json_response({"code": None}, status=503, headers={"Cache-Control": "no-store"})
    if not _join["code"]:
        return web.json_response({"code": None}, status=503, headers={"Cache-Control": "no-store"})
    return web.json_response({"code": _join["code"], "url": _join["url"]}, headers={"Cache-Control": "no-store"})


async def party_wishes(request):
    return web.json_response(PARTY.wishes_json(), headers={"Cache-Control": "no-store"})


async def party_guests(request):
    if PARTY.expire():
        PARTY.save()
    return web.json_response(PARTY.guests_json(), headers={"Cache-Control": "no-store"})


ADDON_VERSION = ""


async def _addon_version(session):
    """eigene Add-on-Version vom Supervisor (einmal holen, dann merken)"""
    global ADDON_VERSION
    if ADDON_VERSION or not SUP_TOKEN:
        return ADDON_VERSION
    try:
        async with session.get("http://supervisor/addons/self/info", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=5) as r:
            ADDON_VERSION = ((await r.json()).get("data") or {}).get("version") or ""
    except Exception:
        pass
    return ADDON_VERSION


GAMES = {}      # Spiel-Add-ons, die sich gemeldet haben: Name → (Port, Adresse von außen, Uhrzeit)


def game_links(request):
    """Adressen der Spiele: im Heimnetz derselbe Rechner mit eigenem Port, von außen nur, wenn das Spiel eine Adresse hat."""
    out, outside = [], not (via_ingress(request) or lan_host_of(request))
    lan = _host_only(lan_host_of(request) or str(SETTINGS.get("lan_host") or ""))
    for name, (port, url, t) in list(GAMES.items()):
        if time.monotonic() - t > 900:
            GAMES.pop(name, None)
        elif outside and url:
            out.append({"name": name, "url": url + "/"})
        elif not outside and lan:
            out.append({"name": name, "url": f"http://{lan}:{port}/"})
    return out


async def config_js(request):
    cfg = {
        "version": await _addon_version(request.app["session"]),
        "name": party_name(),
        "player": OPT.get("party_player") or "",
        "drinks": drinks() if setting("drinks_on", True) else [],      # leer = keine Bestellungen, TV und Gäste-Seite blenden alles dazu aus
        "lan": await lan_base(request, ip_only=True),                  # Heimnetz-Adresse für den QR-Code, falls die TV-Seite über Home Assistant läuft
        "maToken": bool(OPT.get("ma_token")),
        "games": game_links(request),         # Spiel-Add-ons (Jukester) für die Startseite
        "profiles": SETTINGS.get("profiles"),  # in der Jukebox angezeigte MA-Benutzer (None = alle)
    }
    body = "window.PJ=" + json.dumps(cfg, ensure_ascii=False) + ";"
    return web.Response(text=body, content_type="application/javascript", headers={"Cache-Control": "no-store"})


# ---------------------------------------------------------------- Einstellungen (Jukebox)
LIMIT_KEYS = {  # Gast-Limits im Party-Plugin von Music Assistant
    "enable_rate_limiting": bool, "enable_add_queue": bool, "add_queue_limit": int, "add_queue_refill_minutes": int,
    "enable_boost": bool, "boost_limit": int, "boost_refill_minutes": int,
    "enable_skip_song": bool, "skip_song_limit": int, "skip_song_refill_minutes": int,
}


async def party_provider_conf(session):
    lst = await MAC.cmd(session, "config/providers", {"provider_domain": "party"}) or []
    for p in lst:
        if (p.get("domain") or p.get("provider_domain")) == "party" or str(p.get("instance_id", "")).startswith("party"):
            return p
    return None


async def party_provider(session):
    p = await party_provider_conf(session)
    return p.get("instance_id") if p else None


def ma_web():
    """MA-Adresse für den Browser – None, wenn nur intern erreichbar (dann nimmt die Jukebox <Host>:8095)."""
    b = getattr(MAC, "base", None) or ""
    return None if (not b or "172.30." in b or "localhost" in b or "127.0.0.1" in b) else b


def _values(cfg):
    v = (cfg or {}).get("values") or {}
    if isinstance(v, list):
        return {e.get("key"): e.get("value") for e in v if isinstance(e, dict)}
    return {k: (e.get("value") if isinstance(e, dict) else e) for k, e in v.items()}


def party_name():
    return (setting("party_name", "") or OPT.get("party_name") or "JUKEIT").strip()[:40]


def tv_settings():
    return {"lyr_offset": float(setting("lyr_offset", 0.5)), "tv_lite": setting("tv_lite", "auto"),
            "tv_dim": setting("tv_dim", "off"), "name": party_name()}


async def party_cast(request):
    """Für die Handy-App: Was soll ein Google-Cast-Fernseher öffnen? Nur die Adresse im Heimnetz, von außen geht das nicht."""
    if not is_co(request):
        return web.json_response({"ok": False}, status=403)
    base, cid = await lan_base(request, ip_only=True), str(SETTINGS.get("cast_id") or CAST_STD)
    return web.json_response({"ok": bool(base and cid), "id": cid, "url": base + "/tv.html" if base else "",
                              "ton": is_host(request), "stufe": CAST["stufe"], "tv": CAST_ID}, headers={"Cache-Control": "no-store"})


# Lernkarte: Bild UND Ton auf den Fernseher
# Der Fernseher zeigt nur eine Webseite. Damit dort auch Musik läuft, meldet sich die TV-Anzeige als Lautsprecher bei
# Music Assistant an (www/tv-ton.js) und wir schieben die Warteschlange vom Handy dorthin. Ablauf (CAST["stufe"]):
#   warten → Handy hat „Bild und Ton“ gewählt · da → TV-Seite ist offen · an → Musik läuft am Fernseher · fehler → kein Ton möglich
# Am Ende kommt die Musik zurück, aber angehalten: Geht der Fernseher aus, soll nicht plötzlich das Handy losspielen.
# Mitgelieferte Google-Cast-App. Kein Geheimnis: Jedes Handy und jeder Fernseher sieht die Kennung beim Senden. Eine eigene geht vor.
CAST_STD = "B52EEFEE"
CAST_ID, CAST_NAME = "jukeit_fernseher", "JUKEIT Fernseher"
CAST = {"stufe": "", "von": "", "t": 0.0}
CAST_TASK = {}


async def cast_player(session, pid):
    return next((p for p in await MAC.cmd(session, "players/all") or [] if p.get("player_id") == pid and p.get("available")), None)


async def cast_transfer(session, von, nach, play):
    args = {"source_queue_id": von, "target_queue_id": nach}
    if play is not None:
        args["auto_play"] = play
    await MAC.cmd(session, "player_queues/transfer", args)


async def cast_hin(app):
    s = app["session"]
    try:
        for _ in range(20):
            if await cast_player(s, CAST_ID):
                break
            await asyncio.sleep(1)
        else:
            raise RuntimeError("Music Assistant kennt den Fernseher nicht")
        await cast_transfer(s, CAST["von"], CAST_ID, None)
        CAST["stufe"] = "an"
        log.info("Google Cast: Musik läuft jetzt am Fernseher")
        if CAST_TASK.get("wache"):
            CAST_TASK["wache"].cancel()
        CAST_TASK["wache"] = asyncio.create_task(cast_wache(app))
    except Exception as e:
        CAST["stufe"] = "fehler"
        log.info("Google Cast: Musik ließ sich nicht übergeben: %s", e)


async def cast_wache(app):
    """Fernseher aus oder Cast beendet: Musik nach rund 12 s zurückgeben. Ein kurzes Neuladen der Seite stört nicht."""
    weg = 0
    while CAST["stufe"] == "an" and weg < 4:
        await asyncio.sleep(3)
        try:
            weg = 0 if await cast_player(app["session"], CAST_ID) else weg + 1
        except Exception:
            pass                                     # Music Assistant startet gerade neu
    if CAST["stufe"] == "an":
        await cast_zurueck(app)


async def cast_zurueck(app):
    s, von = app["session"], CAST["von"]
    CAST["stufe"] = ""
    try:
        q = await MAC.cmd(s, "player_queues/get", {"queue_id": von}) or {}
        if q.get("state") == "playing":
            return                                   # dort läuft schon wieder etwas anderes
        try:
            await cast_transfer(s, CAST_ID, von, False)
        except Exception:
            await cast_vertretung(s, von)
        log.info("Google Cast: Warteschlange ist zurück")
    except Exception as e:
        log.info("Google Cast: Warteschlange kam nicht zurück: %s", e)


async def cast_vertretung(session, von):
    """Der Fernseher ist schon weg und Music Assistant rückt seine Warteschlange nicht heraus. Darum melden wir uns
    kurz unter seinem Namen an, holen sie ab und legen wieder auf."""
    host = (urlparse(MAC.base).hostname or "172.30.32.1") if MAC.base else "172.30.32.1"
    async with session.ws_connect(f"ws://{host}:8927/sendspin", max_msg_size=0, heartbeat=30) as ws:
        await ws.send_json({"type": "client/hello", "payload": {
            "client_id": CAST_ID, "name": CAST_NAME, "version": 1, "supported_roles": ["player@v1"],
            "device_info": {"product_name": "JUKEIT TV", "manufacturer": "JUKEIT", "software_version": "Vertretung"},
            "player@v1_support": {"supported_formats": [{"codec": "pcm", "channels": 2, "sample_rate": 48000, "bit_depth": 16}],
                                  "buffer_capacity": 192000, "supported_commands": ["volume", "mute"]}}})
        await ws.send_json({"type": "client/state", "payload": {"state": "synchronized", "player": {"state": "synchronized", "volume": 100, "muted": False}}})

        async def lesen():
            async for m in ws:
                if m.type == WSMsgType.TEXT:
                    d = json.loads(m.data)
                    if d.get("type") == "server/time":
                        continue
        lt = asyncio.create_task(lesen())
        try:
            for _ in range(12):
                await asyncio.sleep(1)
                if await cast_player(session, CAST_ID):
                    break
            await asyncio.sleep(1)                   # die gespeicherte Warteschlange braucht einen Moment
            await cast_transfer(session, CAST_ID, von, False)
        finally:
            lt.cancel()


async def party_cast_post(request):
    """Handy: {a:"ton", von:<Lautsprecher>} vor dem Casten, {a:"bild"}, {a:"ende"} · TV-Seite: {a:"da"|"bereit"|"stumm"}"""
    try:
        d = await request.json()
        a = str(d.get("a") or "")
    except Exception:
        return web.json_response({"ok": False}, status=400)
    app = request.app
    if a in ("ton", "bild", "ende", "kennung"):
        if not is_host(request):
            return web.json_response({"ok": False}, status=403)
        if a == "kennung":                           # in der Jukebox eingetragen: gilt vor der aus Jukester; leer = wieder die aus Jukester
            cid = str(d.get("id") or "").strip().upper()
            if cid and not re.fullmatch(r"[0-9A-F]{8}", cid):
                return web.json_response({"ok": False}, status=400)
            SETTINGS["cast_id"], SETTINGS["cast_hand"] = cid, bool(cid)
            save_settings()
            return web.json_response({"ok": True})
        if a == "ton":
            von = str(d.get("von") or "")[:120]
            if von == CAST_ID or von not in await known_players(app["session"]):
                return web.json_response({"ok": False}, status=404)
            CAST.update(stufe="warten", von=von, t=time.monotonic())
        elif a == "ende" and CAST["stufe"] == "an":
            await cast_zurueck(app)
        elif CAST["stufe"] != "an":
            CAST["stufe"] = ""
        return web.json_response({"ok": True, "von": CAST["von"]})
    if a == "da":
        neu = CAST["stufe"] == "warten" and time.monotonic() - CAST["t"] < 120
        if not (neu or (d.get("alt") and CAST["stufe"] == "an")):
            return web.json_response({"ok": True, "ton": False})
        if neu:
            CAST["stufe"] = "da"
        log.info("Google Cast: TV-Anzeige offen (%s)", re.sub(r"[^\w ./;()-]", "", str(request.headers.get("User-Agent") or ""))[:160])
        ma = ma_web()
        return web.json_response({"ok": True, "ton": True, "id": CAST_ID, "name": CAST_NAME, "ma": _host_only(ma) if ma else ""})
    if a == "bereit" and CAST["stufe"] == "da":
        CAST_TASK["hin"] = asyncio.create_task(cast_hin(app))
    elif a == "stumm" and CAST["stufe"] == "da":
        CAST["stufe"] = "fehler"
        log.info("Google Cast: kein Ton am Fernseher: %s", re.sub(r"[\r\n]", " ", str(d.get("grund") or ""))[:120])
    return web.json_response({"ok": True})


CD_TEST = {"t": 0}


async def party_tv_get(request):
    # Silvester-Countdown: „now“ stellt die Uhr des Fernsehers nach, „cd_test“ ist die Probe aus der Jukebox
    return web.json_response({**tv_settings(), "countdown": bool(setting("countdown", True)), "cd_test": CD_TEST["t"], "now": time.time()},
                             headers={"Cache-Control": "no-store"})


async def party_settings_get(request):
    out = {"effects": bool(setting("effects", True)),
           **tv_settings(),
           "skip_votes": bool(setting("skip_votes", OPT.get("skip_votes", True))),
           "drinks_on": bool(setting("drinks_on", True)),
           "countdown": bool(setting("countdown", True)),
           "box_sounds": bool(setting("box_sounds", True)),
           "no_dupes": bool(setting("no_dupes", True)),
           "keep_music": bool(setting("keep_music", True)),
           "scripts": any((OPT.get(k) or "").startswith("script.") for k in ("script_wish", "script_boost", "script_drink")),
           "limits": None, "plugin": None, "ma_web": ma_web(), "rooms": [], "rooms_ok": bool(SUP_TOKEN),
           "host_pin": host_pin_set(), "host_code": isinstance(SETTINGS.get("host_code"), dict), "profiles": SETTINGS.get("profiles"),
           "lang": SETTINGS.get("lang")}
    if not is_host(request):
        return web.json_response({**out, "host": False, "co": is_co(request)}, status=200 if is_co(request) else 403,
                                 headers={"Cache-Control": "no-store"})
    try:
        out["rooms"] = await rooms_info(request.app["session"])
    except Exception as e:
        log.info("Räume nicht lesbar: %s", e)
    try:
        pc = await party_provider_conf(request.app["session"])
        iid = pc.get("instance_id") if pc else None
        out["plugin"] = {"installed": bool(iid), "enabled": bool(pc.get("enabled", True)) if pc else False, "instance_id": iid}
        if iid:
            vals = _values(await MAC.cmd(request.app["session"], "config/providers/get", {"instance_id": iid}))
            out["limits"] = {k: vals.get(k) for k in LIMIT_KEYS if k in vals}
    except Exception as e:
        log.info("Party-Plugin-Einstellungen nicht lesbar: %s", e)
    return web.json_response(out, headers={"Cache-Control": "no-store"})


async def party_settings_post(request):
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"ok": False}, status=400)
    if not is_host(request):
        # Ohne Gastgeber-Anmeldung darf nur die TV-Anzeige den Songtext-Versatz melden
        if set(data) - {"lyr_offset", "tv_only"}:
            return web.json_response({"ok": False, "error": "Gastgeber-PIN nötig"}, status=403)
    for k in ("effects", "skip_votes", "drinks_on", "countdown", "box_sounds", "no_dupes", "keep_music"):
        if isinstance(data.get(k), bool):
            SETTINGS[k] = data[k]
    if isinstance(data.get("lyr_offset"), (int, float)) and not isinstance(data.get("lyr_offset"), bool):
        SETTINGS["lyr_offset"] = round(max(-8.0, min(8.0, float(data["lyr_offset"]))), 1)
    if data.get("countdown_test") is True:             # Probe: in 25 Sekunden ist „Mitternacht“
        CD_TEST["t"] = time.time() + 25
    if data.get("tv_lite") in ("auto", "on", "off"):
        SETTINGS["tv_lite"] = data["tv_lite"]
    if data.get("tv_dim") in ("off", "dim", "night"):
        SETTINGS["tv_dim"] = data["tv_dim"]
    if data.get("lang") in ("de", "en"):          # Sprache des Gastgebers → Sprache der Benachrichtigungen
        SETTINGS["lang"] = data["lang"]
    if isinstance(data.get("profiles"), list):
        SETTINGS["profiles"] = [str(x)[:64] for x in data["profiles"][:30] if x]
    if isinstance(data.get("switches"), list):  # Schalter aus HA für Jukebox und Android Auto
        SETTINGS["switches"] = [str(x)[:120] for x in data["switches"][:20] if SWITCH_RE.match(str(x))]
    if isinstance(data.get("rooms"), list):
        SETTINGS["rooms"] = [c for c in (clean_room(r) for r in data["rooms"][:20] if isinstance(r, dict)) if c]
        log.info("Räume gespeichert: %s", ", ".join(r["name"] for r in SETTINGS["rooms"]) or "keine")
    save_settings()
    if data.get("reset") in ("drinks", "wishes"):
        PARTY.reset(data["reset"])
        PARTY.save()
        log.info("Zurückgesetzt: %s", "Getränke-Ranking" if data["reset"] == "drinks" else "Wünsche und Vordrängler")
    rl = data.get("room_lock")
    if isinstance(rl, dict):
        r = next((x for x in rooms() if x["id"] == rl.get("id")), None)
        if r:
            await set_room_lock(request.app["session"], r, bool(rl.get("on")), bool(rl.get("forever")))
            await asyncio.sleep(0.8)
    pl = data.get("plugin")
    if pl in ("install", "on", "off"):
        try:
            iid = await party_provider(request.app["session"])
            if pl == "install" and not iid:
                vals = {"party_name": OPT["party_name"]} if OPT.get("party_name") else {}
                await MAC.cmd(request.app["session"], "config/providers/save", {"provider_domain": "party", "values": vals})
                log.info("Party-Plugin in Music Assistant installiert")
                await asyncio.sleep(2)
            elif iid and pl in ("on", "off"):
                before = await party_provider_conf(request.app["session"])
                was_on = bool((before or {}).get("enabled", True))
                await MAC.cmd(request.app["session"], "config/providers/save",
                              {"provider_domain": "party", "instance_id": iid, "values": {"enabled": pl == "on"}})
                log.info("Party-Plugin %s", "eingeschaltet" if pl == "on" else "ausgeschaltet")
                if was_on != (pl == "on"):   # nur ein echter Wechsel startet die TV-App bzw. die Skripte
                    asyncio.ensure_future(party_switched(request.app["session"], pl == "on"))
                await asyncio.sleep(1.5)
            elif not iid:
                return web.json_response({"ok": False, "error": "Party-Plugin ist nicht installiert"}, status=404)
        except Exception as e:
            return web.json_response({"ok": False, "error": str(e)}, status=502)
    if isinstance(data.get("party_name"), str):
        nm = re.sub(r"\s+", " ", data["party_name"]).strip()[:40]
        SETTINGS["party_name"] = nm
        save_settings()
        try:  # Party-Plugin von MA bekommt den gleichen Namen (Gäste-Seite / QR-Text)
            iid = await party_provider(request.app["session"])
            if iid and nm:
                await MAC.cmd(request.app["session"], "config/providers/save",
                              {"provider_domain": "party", "instance_id": iid, "values": {"party_name": nm}})
        except Exception as e:
            log.info("Party-Name im Party-Plugin nicht gesetzt: %s", e)
        log.info("Party-Name: %s", party_name())
    if data.get("tv_only"):
        return web.json_response({"ok": True, **tv_settings()}, headers={"Cache-Control": "no-store"})
    lim = data.get("limits")
    if isinstance(lim, dict):
        vals = {}
        for k, t in LIMIT_KEYS.items():
            if k in lim:
                try:
                    vals[k] = bool(lim[k]) if t is bool else max(0, min(999, int(lim[k])))
                except Exception:
                    pass
        if vals:
            try:
                iid = await party_provider(request.app["session"])
                if not iid:
                    return web.json_response({"ok": False, "error": "Party-Plugin in Music Assistant nicht gefunden"}, status=404)
                await MAC.cmd(request.app["session"], "config/providers/save",
                              {"provider_domain": "party", "instance_id": iid, "values": vals})
                log.info("Gast-Limits gespeichert: %s", vals)
            except Exception as e:
                return web.json_response({"ok": False, "error": str(e)}, status=502)
    return await party_settings_get(request)


# ---------------------------------------------------------------- Proxys
async def pump(src, dst, transform=None, text_only=False):
    async for msg in src:
        if msg.type == WSMsgType.TEXT:
            data = msg.data
            if transform:
                data = transform(data)
                if data is None:
                    continue
            await dst.send_str(data)
        elif msg.type == WSMsgType.BINARY:
            if text_only:
                continue   # ungeprüfte Nachrichten von Gästen/Mitsteuerern nicht durchreichen
            await dst.send_bytes(msg.data)
        elif msg.type in (WSMsgType.CLOSE, WSMsgType.CLOSING, WSMsgType.CLOSED, WSMsgType.ERROR):
            break


# ---------------------------------------------------------------- Schalter „Licht im Takt“
# Ein/Aus für DMX- und WLED-Licht zur Laufzeit. Der Zustand liegt in einem Helfer in Home Assistant, den das Add-on
# selbst anlegt (input_boolean „Party-Jukebox Licht“) – so lässt er sich auch in HA-Automationen und Dashboards
# nutzen. Ist HA nicht erreichbar, merkt sich das Add-on den Zustand selbst.
LIGHT = {"on": bool(FAVS.get("_light_on", True)), "entity": str(FAVS.get("_light_entity") or ""), "has": False,
         "mood": "lounge" if FAVS.get("_light_mood") == "lounge" else "party"}   # Stimmung: volles Programm oder sanft (Lounge)


def light_mood_apply():
    import goveesync
    goveesync.MOOD["lounge"] = LIGHT["mood"] == "lounge"


light_mood_apply()


# Lernkarte: ein Schalter je Lautsprecher
# Lampen folgen einem Lautsprecher (Wohnzimmer, Fitness …). Jeder davon hat in der Lautsprecherliste seinen eigenen
# Licht-Knopf mit eigener Stimmung. LIGHT["on"] bleibt der Hauptschalter (Helfer in Home Assistant, Party-Plugin):
# ist er aus, ist alles aus. LIGHT["p"] merkt je Lautsprecher „an/aus“, LIGHT["moods"] die Stimmung.
LIGHT["p"] = {str(k): bool(v) for k, v in (FAVS.get("_light_p") or {}).items()} if isinstance(FAVS.get("_light_p"), dict) else {}
LIGHT["moods"] = {str(k): v for k, v in (FAVS.get("_light_moods") or {}).items() if v in ("party", "lounge")} if isinstance(FAVS.get("_light_moods"), dict) else {}


# Lernkarte: einzelne Lampen aus- und einschalten
# Im Licht-Menü der Jukebox lässt sich jede Lampe einzeln abschalten. Gemerkt wird nicht ihre Nummer (die verschiebt sich, wenn
# auf der Licht-Seite eine Lampe gelöscht wird), sondern ihre Kennung: Adresse und Abschnitt (light_lamp_key).
LIGHT["off"] = [str(x) for x in FAVS.get("_light_off") or []] if isinstance(FAVS.get("_light_off"), list) else []
LIGHT_FIX = {}      # Lichter ohne eigene Zuordnung auf der Licht-Seite (DMX, WLED-Audio, HA-Lampen): Kennung → (Name, Objekt)


def light_lamp_key(page):
    return "|".join(str(page.get(k) or "") for k in ("ip", "lfrom", "lcount", "area"))


def light_on():
    return LIGHT["on"]


def light_key(player):
    return str(player or "").strip().lower()


def light_on_for(player):
    if gamelight.active(light_key(player)):
        return True                                                      # Spiel mit Licht: gilt nur, solange gespielt wird
    return LIGHT["on"] and LIGHT["p"].get(light_key(player), True)


def light_mood_for(player):
    g = gamelight.active(light_key(player))
    if g:
        return g.mood
    return LIGHT["moods"].get(light_key(player), LIGHT["mood"])


def light_bind(obj, key="", name=""):
    """Ein Licht-Gerät an den Schalter SEINES Lautsprechers hängen (obj.player = dem es folgt). key: Kennung für den Einzel-Schalter."""
    if name:
        LIGHT_FIX[key] = (name, obj)
    obj.enabled = lambda: light_on_for(getattr(obj, "player", "")) and key not in LIGHT["off"]
    if hasattr(obj, "lounge"):
        obj.lounge = lambda: light_mood_for(getattr(obj, "player", "")) == "lounge"


def light_follow():
    """Welchen Lautsprechern folgt Licht? (Die Jukebox zeigt den Knopf in der Lautsprecherliste genau dort.)"""
    follow = set()
    if str(OPT.get("dmx_host") or "").strip():
        follow.add(light_key(OPT.get("dmx_player") or OPT.get("party_player")))
    if str(OPT.get("wled_host") or "").strip():
        follow.add(light_key(OPT.get("wled_player") or OPT.get("dmx_player") or OPT.get("party_player")))
    from goveesync import lamp_options
    for o in lamp_options(OPT):                                      # jede Lampe kann einem eigenen Lautsprecher folgen
        follow.add(light_key(o.get("govee_player") or o.get("wled_player") or o.get("dmx_player") or o.get("party_player")))
    if str(OPT.get("ha_lights") or "").strip():
        follow.add(light_key(OPT.get("ha_lights_player") or OPT.get("wled_player") or OPT.get("dmx_player") or OPT.get("party_player")))
    return sorted(x for x in follow if x)


def light_lamps():
    """Alle Lampen für das Licht-Menü der Jukebox: Name, welchem Lautsprecher sie folgt, einzeln an oder aus."""
    out = []
    for i in sorted(GOV_PAGE):
        pg = GOV_PAGE[i]
        out.append({"nr": i, "name": pg.get("name") or str(pg.get("entity") or "").split(",")[0].replace("light.", "").replace("_", " ").strip().capitalize() or pg.get("ip") or "Lampe %d" % i,
                    "player": light_key(getattr(GOV.get(i), "player", "") or pg.get("player")), "on": light_lamp_key(pg) not in LIGHT["off"], "fix": False})
    for k, (name, obj) in LIGHT_FIX.items():
        out.append({"nr": k, "name": name, "player": light_key(getattr(obj, "player", "")), "on": k not in LIGHT["off"], "fix": True})
    return out


async def light_lamp_set(app, body):
    """Licht-Menü: eine Lampe einzeln schalten ({lamp, on}) oder einem anderen Lautsprecher zuordnen ({lamp, to}). → Fehlertext oder None"""
    nr = body.get("lamp")
    nr = int(nr) if str(nr).isdigit() else str(nr)
    if nr not in GOV_PAGE and nr not in LIGHT_FIX:
        return "Diese Lampe gibt es nicht mehr"
    key = light_lamp_key(GOV_PAGE[nr]) if nr in GOV_PAGE else nr
    if "to" in body:
        if nr not in GOV_PAGE:
            return "Dieses Licht lässt sich nur in den Add-on-Einstellungen zuordnen"
        pl = (await ma_cmds(app["session"], [("players/all", {})]))[0] or []
        hit = next((x for x in pl if str(x.get("player_id")) == str(body["to"])), None)
        if not hit or not hit.get("name"):
            return "Lautsprecher nicht gefunden"
        await licht_save(app, [dict(GOV_PAGE[i], player=str(hit["name"])) if i == nr else GOV_PAGE[i] for i in sorted(GOV_PAGE)])
        LIGHT["off"] = [k for k in LIGHT["off"] if k != key]             # wer sie herholt, will sie auch sehen
        log.info("Licht-Menü: Lampe %s folgt jetzt „%s“", nr, hit["name"])
    else:
        on = bool(body.get("on"))
        LIGHT["off"] = [k for k in LIGHT["off"] if k != key] + ([] if on else [key])
        log.info("Licht-Menü: Lampe %s einzeln %s", nr, "an" if on else "aus")
    light_save()
    return None


def light_save():
    FAVS["_light_off"] = LIGHT["off"]
    FAVS["_light_on"], FAVS["_light_p"], FAVS["_light_moods"], FAVS["_light_mood"] = LIGHT["on"], LIGHT["p"], LIGHT["moods"], LIGHT["mood"]
    _save_favs()


async def _light_helper_create(session):
    """Helfer über die WebSocket-Schnittstelle von Home Assistant anlegen (dafür gibt es keinen REST-Befehl)."""
    async with session.ws_connect("ws://supervisor/core/websocket", heartbeat=20) as ws:
        await ws.receive_json(timeout=10)                                   # auth_required
        await ws.send_json({"type": "auth", "access_token": SUP_TOKEN})
        if (await ws.receive_json(timeout=10)).get("type") != "auth_ok":
            raise RuntimeError("Anmeldung abgelehnt")
        await ws.send_json({"id": 1, "type": "input_boolean/create", "name": "Party-Jukebox Licht", "icon": "mdi:spotlight-beam"})
        r = await ws.receive_json(timeout=10)
        if not r.get("success"):
            raise RuntimeError(str(r.get("error")))
        return "input_boolean." + str((r.get("result") or {}).get("id") or "party_jukebox_licht")


async def ha_event(session, name, data):
    """Ein Ereignis in Home Assistant auslösen (für Automationen: Auslöser „Ereignis“, Typ = name)."""
    if not SUP_TOKEN:
        return
    try:
        async with session.post(f"{HA_HTTP}/events/{name}", json=data, headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=5) as r:
            if r.status >= 400:
                log.info("HA-Ereignis %s -> %s", name, r.status)
    except Exception as e:
        log.info("HA-Ereignis %s fehlgeschlagen: %s", name, e)


async def ha_set_state(session, entity, state, attrs):
    """Einen Wert als Entität in Home Assistant setzen (erscheint dort als Sensor; nach einem HA-Neustart erst wieder beim nächsten Wert)."""
    if not SUP_TOKEN:
        return
    try:
        async with session.post(f"{HA_HTTP}/states/{entity}", json={"state": state, "attributes": attrs},
                                headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=5) as r:
            if r.status >= 400 and not LIGHT.get("state_err"):
                LIGHT["state_err"] = True
                log.info("HA-Sensor %s -> %s", entity, r.status)
    except Exception:
        pass


HA_SENT = {}   # zuletzt an HA gemeldete Werte je Entität: (Wert, Zeit) – Gleiches nicht dauernd neu schicken


async def ha_put(session, entity, state, attrs, every=300):
    """Zustand nur senden, wenn er sich geändert hat (oder alle `every` Sekunden, damit er einen HA-Neustart übersteht)."""
    now = time.monotonic()
    last = HA_SENT.get(entity)
    if last and last[0] == (state, attrs.get("rgb_color")) and now - last[1] < every:
        return
    HA_SENT[entity] = ((state, attrs.get("rgb_color")), now)
    await ha_set_state(session, entity, state, attrs)


async def light_report(session, d):
    """Farbe, Tempo, Energie und „sendet gerade“ des DMX-Lichts nach Home Assistant: Sensoren + Ereignis „party_jukebox_color“.
    Damit können andere Lampen (Hue, Govee, Loxone …) per Automation mitziehen. Die Bremse (Farbe ≤ 1/s, Energie ≤ 2/s) sitzt in dmxlight.py."""
    jobs = []
    if "rgb" in d:
        r, g, b = d["rgb"]
        hexv = "#%02x%02x%02x" % (r, g, b)
        hs = [d.get("hue", 0), 100]
        attrs = {"rgb_color": [r, g, b], "hs_color": hs, "beat_count": d.get("beat_count", 0),
                 "friendly_name": "Party-Jukebox Farbe", "icon": "mdi:palette"}
        jobs += [ha_put(session, "sensor.party_jukebox_farbe", hexv, attrs),
                 ha_event(session, "party_jukebox_color", {"rgb_color": [r, g, b], "hs_color": hs, "hex": hexv,
                                                           "beat_count": d.get("beat_count", 0)})]
    if "energy" in d:
        jobs.append(ha_put(session, "sensor.party_jukebox_energie", d["energy"],
                           {"unit_of_measurement": "%", "friendly_name": "Party-Jukebox Energie", "icon": "mdi:waveform", "state_class": "measurement"}))
    if "bpm" in d:
        jobs.append(ha_put(session, "sensor.party_jukebox_bpm", d["bpm"] if d["bpm"] else "unknown",
                           {"unit_of_measurement": "BPM", "friendly_name": "Party-Jukebox Tempo", "icon": "mdi:metronome", "state_class": "measurement"}))
    if "active" in d:
        jobs.append(ha_put(session, "binary_sensor.party_jukebox_licht_aktiv", "on" if d["active"] else "off",
                           {"friendly_name": "Party-Jukebox Licht aktiv", "icon": "mdi:spotlight-beam", "device_class": "running"}))
    if jobs:
        await asyncio.gather(*jobs)


async def light_loop(app):
    session = app["session"]
    await asyncio.sleep(6)
    own = str(OPT.get("light_switch") or "").strip()                    # eigener Schalter/Helfer aus den Einstellungen
    if own:
        LIGHT["entity"] = own
        log.info("Licht-Schalter: folgt %s", own)
    elif SUP_TOKEN:
        try:
            cand = [e for e in (LIGHT["entity"], "input_boolean.party_jukebox_licht") if e]
            st = await ha_states(session, cand)
            ent = next((e for e in cand if e in st), "")
            if not ent:
                ent = await _light_helper_create(session)
                await ha_call(session, "input_boolean", "turn_on" if LIGHT["on"] else "turn_off", {"entity_id": ent})
                log.info("Licht-Schalter: Helfer %s in Home Assistant angelegt", ent)
            LIGHT["entity"] = ent
            FAVS["_light_entity"] = ent
            _save_favs()
        except Exception as e:
            log.info("Licht-Schalter: Helfer in Home Assistant nicht möglich (%s) – Schalter nur in der Jukebox", e)
    while True:
        try:
            ent = LIGHT["entity"]
            if ent:
                st = (await ha_states(session, [ent])).get(ent)
                # kurz nach dem Umschalten in der Jukebox hat HA den neuen Wert evtl. noch nicht – dann nicht zurückspringen
                if time.monotonic() > LIGHT.get("hold", 0) and st and st.get("state") in ("on", "off") and (st["state"] == "on") != LIGHT["on"]:
                    LIGHT["on"] = st["state"] == "on"
                    FAVS["_light_on"] = LIGHT["on"]
                    _save_favs()
                    log.info("Licht-Schalter: %s (Home Assistant)", "an" if LIGHT["on"] else "aus")
        except Exception:
            pass
        await asyncio.sleep(2)


PLUGIN_ON = {"t": 0.0, "on": True}   # gemerkter Zustand des Party-Plugins (höchstens alle 20 s neu gefragt)


async def light_pause(session, why):
    """Licht im Takt ausschalten, weil das Party-Plugin aus ist – ohne Plugin ist das Licht in der Jukebox ausgeblendet,
    es darf dann nicht unsichtbar weiterlaufen."""
    if not LIGHT["on"]:
        return
    LIGHT["on"] = False
    LIGHT["hold"] = time.monotonic() + 6
    light_save()
    log.info("Licht-Schalter: aus (%s)", why)
    if LIGHT["entity"]:
        await ha_call(session, "homeassistant", "turn_off", {"entity_id": LIGHT["entity"]})


async def plugin_on(session):
    """Ist das Party-Plugin eingeschaltet? Nicht installiert zählt als „an“ – dann gibt es nichts auszublenden."""
    if time.monotonic() - PLUGIN_ON["t"] > 20:
        PLUGIN_ON["t"] = time.monotonic()
        try:
            c = await party_provider_conf(session)
            PLUGIN_ON["on"] = True if c is None else bool(c.get("enabled", True))
        except Exception:
            pass                                   # MA gerade nicht erreichbar: letzten Stand behalten
        if not PLUGIN_ON["on"]:
            await light_pause(session, "Party-Plugin ist aus")
    return PLUGIN_ON["on"]


async def party_light(request):
    """GET: Zustand · POST {on}: Licht im Takt ein/aus (nur Gastgeber)."""
    plug = await plugin_on(request.app["session"])
    if request.method == "POST":
        if not is_host(request):
            return web.json_response({"ok": False}, status=403)
        if not plug:
            return web.json_response({"ok": False, "msg": "Party-Plugin ist aus"}, status=409)
        try:
            body = await request.json()
        except Exception:
            body = {}
        if isinstance(body, dict) and body.get("drop"):
            # Drop-Test: Strobe/Nebel von Hand auslösen, ohne auf einen echten Drop zu warten
            dmx = request.app.get("dmx_obj") or request.app.get("govee_obj")
            return web.json_response({"ok": bool(dmx), "msg": dmx.test_drop() if dmx else "Kein DMX-Licht eingerichtet"})
        body = body if isinstance(body, dict) else {}
        if "lamp" in body:                                           # Licht-Menü: nur eine einzelne Lampe
            try:
                err = await light_lamp_set(request.app, body)
            except Exception as e:
                log.info("Licht-Menü: %s", e)
                err = "Hat nicht geklappt"
            if err:
                return web.json_response({"ok": False, "msg": err}, status=409)
            return web.json_response(light_state(request, plug))
        keys = light_follow()
        key = light_key(body.get("player"))
        mood = body.get("mood") if body.get("mood") in ("party", "lounge") else None
        if key and key in keys:
            # nur dieser Lautsprecher: die anderen behalten ihren Zustand
            on = bool(body.get("on")) if "on" in body else not light_on_for(key)
            if key in gamelight.GAME:                                    # Schalter in der Jukebox hat Vorrang vor dem Spiel
                gamelight.GAME[key].mute = not on
                if mood:
                    gamelight.GAME[key].mood = mood
            if mood:
                LIGHT["moods"][key] = mood
            if on and not LIGHT["on"]:
                LIGHT["p"] = {k: False for k in keys}   # Hauptschalter war aus: nur dieser eine geht an
            LIGHT["p"][key] = on
            if not any(LIGHT["p"].get(k, True) for k in keys):
                LIGHT["on"], LIGHT["p"] = False, {}     # der letzte ging aus → Hauptschalter aus
            else:
                LIGHT["on"] = True
            log.info("Licht-Schalter %s: %s%s (Jukebox)", key, "an" if on else "aus", (" · " + light_mood_for(key)) if on else "")
        else:
            # ohne Lautsprecher (Licht-Seite, ältere App): alle zusammen
            if mood:
                LIGHT["mood"], LIGHT["moods"] = mood, {}
                light_mood_apply()
            LIGHT["on"] = bool(body.get("on")) if "on" in body else not LIGHT["on"]
            for g in gamelight.GAME.values():
                g.mute = not LIGHT["on"]
            LIGHT["p"] = {}
            log.info("Licht-Schalter: %s (Jukebox, alle)", "an" if LIGHT["on"] else "aus")
        LIGHT["hold"] = time.monotonic() + 6
        light_save()
        if LIGHT["entity"]:
            # homeassistant.turn_on/off schaltet jeden Typ (input_boolean, switch, light …)
            await ha_call(request.app["session"], "homeassistant", "turn_on" if LIGHT["on"] else "turn_off", {"entity_id": LIGHT["entity"]})
    return web.json_response(light_state(request, plug))


def tv_box():
    """TV-Box aus den Einstellungen (Party an → TV-App), nur wenn der Eintrag brauchbar ist."""
    box = str(OPT.get("tv_start_entity") or "").strip()
    return box if ENTITY_RE.match(box) and box.split(".")[0] in ("remote", "media_player") else ""


def game_allowed(request):
    """Gastgeber – oder ein anderes Add-on auf demselben Home Assistant (internes Netz, nicht über einen Proxy von außen)."""
    if is_host(request):
        return True
    return str(request.remote or "").startswith("172.30.33.") and not any(request.headers.get(h) for h in ("X-Forwarded-For", "X-Real-IP", "Forwarded"))


def game_lamps(key):
    """Alle Licht-Geräte, die diesem Lautsprecher folgen."""
    return [x for x in list(GOV.values()) + [o for _, o in LIGHT_FIX.values()] if light_key(getattr(x, "player", "")) == key]


async def party_game(request):
    """Spiel-Add-ons (Jukester) lassen das Licht mitlaufen, siehe gamelight.py.
    {a: "info"} → Räume · {a: "song", room, mood, …Lichtspur} · {a: "pause" | "da" | "ergebnis" | "stop", room, mood}"""
    if not game_allowed(request):
        return web.json_response({"ok": False}, status=403)
    try:
        d = await request.json()
        a, key = str(d.get("a") or ""), light_key(d.get("room"))
    except Exception:
        return web.json_response({"ok": False}, status=400)
    keys = light_follow() if LIGHT["has"] else []
    names = {light_key(getattr(x, "player", "")): str(x.player) for x in list(GOV.values()) + [o for _, o in LIGHT_FIX.values()]}
    if a == "info":
        name, port, url = str(d.get("name") or "")[:30], d.get("port"), str(d.get("adresse") or "").rstrip("/")
        if name and isinstance(port, int) and 0 < port < 65536:
            GAMES[name] = (port, url if re.fullmatch(r"https?://[\w.\-]+(:\d+)?(/[\w.\-/]*)?", url) else "", time.monotonic())
        cid = str(d.get("cast") or "").upper()          # Kennung der eigenen Google-Cast-App, eingetragen in Jukester
        if re.fullmatch(r"[0-9A-F]{8}", cid) and cid != SETTINGS.get("cast_id") and not SETTINGS.get("cast_hand"):
            SETTINGS["cast_id"] = cid
            save_settings()
        main = light_key(OPT.get("party_player"))
        return web.json_response({"ok": True, "tv": bool(tv_box()), "default": main if main in keys else (keys[0] if keys else ""),
                                  "rooms": [{"id": k, "name": names.get(k, k)} for k in keys]})
    if a == "tv":
        box = tv_box()
        if not box:
            return web.json_response({"ok": False, "msg": "In JUKEIT ist keine TV-Box eingetragen"}, status=404)
        # Boxen über ADB kennen nur Paketnamen, die Android-TV-Fernbedienung nur Links
        s = request.app["session"]
        ok = await tv_launch(s, box, "jukeit://jukester") or await tv_launch(s, box, "de.partyjukebox.jukester")
        log.info("Jukester am Fernseher öffnen: %s", "ok" if ok else "ging nicht")
        return web.json_response({"ok": ok, "msg": "" if ok else "Die TV-Box kann das nicht"}, status=200 if ok else 502)
    if key not in keys:
        return web.json_response({"ok": False, "msg": "Diesem Lautsprecher folgt kein Licht"}, status=404)
    g = gamelight.GAME.get(key)
    if a == "stop":
        if g:
            g.stop()
        return web.json_response({"ok": True})
    if not g:
        g = gamelight.GAME[key] = gamelight.Game(key, lambda: game_lamps(key))
    try:
        if a == "song":
            # Kommt der Ton aus dem Lautsprecher, dem die Lampen folgen, liefert Music Assistant den Takt selbst
            d["native"] = key in (light_key(d.get("player")), light_key(d.get("player_name")))
            g.play(d)
        elif a == "pause":
            g.pause()
        elif a == "ergebnis":
            g.result(bool(d.get("gut")))
        elif a != "da":
            return web.json_response({"ok": False}, status=400)
    except (ValueError, TypeError) as e:
        return web.json_response({"ok": False, "msg": str(e)[:100]}, status=400)
    g.touch(d.get("mood"))
    return web.json_response({"ok": True, "native": g.native, "lamps": len(g.lamps())})


def light_state(request, plug):
    keys = light_follow()
    states = {k: {"on": bool(light_on_for(k)), "mood": light_mood_for(k)} for k in keys}
    for g in GOV.values():                       # Hinweis je Lautsprecher, falls Music Assistant das Licht dort nicht koppelt
        k = light_key(getattr(g, "player", ""))
        if k in states and getattr(g, "blocked", "") and states[k]["on"]:
            states[k]["warn"] = g.blocked
    return {"ok": True, "has": LIGHT["has"] and plug, "on": LIGHT["on"], "entity": LIGHT["entity"], "mood": LIGHT["mood"],
            "plugin": plug, "follow": keys, "states": states, "lamps": light_lamps() if is_host(request) else []}


async def vorab_probe(app, spec):
    """Versuch (Option viz_probe = "vorab" oder "vorab,<Lautsprecher>"): Kann man die NÄCHSTEN Titel einer laufenden
    Warteschlange schon vorab bei Music Assistant abrufen – und bleibt die Warteschlange dabei unberührt?
    Hintergrund: Die Handy-App bekommt höchstens 30 s Vorrat. Lägen die nächsten Titel schon auf dem Handy, könnte sie
    Funklöcher überbrücken. Der Versuch ruft zwei kommende Titel 45 s lang parallel ab, misst die Geschwindigkeit und
    vergleicht den Stand der Warteschlange vorher / währenddessen / nachher. Er verändert selbst nichts."""
    session = app["session"]
    parts = [x.strip() for x in str(spec).split(",")]
    want = (parts[1] if len(parts) > 1 and parts[1] else "mixstream").lower()

    def L(m, *a):
        log.info("Vorab-Versuch: " + m, *a)

    def snap(q):
        ci, ni = q.get("current_item") or {}, q.get("next_item") or {}
        return "Zustand %s · Titel-Nr. %s · im Puffer bis Nr. %s · Stelle %s s · läuft „%s“ · danach „%s“" % (
            q.get("state"), q.get("current_index"), q.get("index_in_buffer"), round(float(q.get("elapsed_time") or 0)),
            str(ci.get("name") or "–")[:50], str(ni.get("name") or "–")[:50])

    await asyncio.sleep(25)
    try:
        pl = (await ma_cmds(session, [("players/all", {})]))[0] or []
        p = next((x for x in pl if not str(x.get("player_id") or "").startswith("pj-")
                  and (want == str(x.get("player_id") or "").lower() or want in str(x.get("name") or "").lower())), None)
        if not p:
            L("kein Lautsprecher gefunden, der „%s“ heißt", want)
            return
        pid = p["player_id"]
        qid = str(p.get("active_source") or pid)
        q = (await ma_cmds(session, [("player_queues/get", {"queue_id": qid})]))[0]
        if not q:
            qid = pid
            q = (await ma_cmds(session, [("player_queues/get", {"queue_id": qid})]))[0]
        if not q or q.get("state") != "playing":
            L("„%s“ spielt gerade nicht (%s) – bitte eine Tidal-Warteschlange mit mindestens drei Titeln starten und das Add-on neu starten",
              p.get("name"), (q or {}).get("state"))
            return
        sd = (q.get("current_item") or {}).get("streamdetails") or {}
        nsd = (q.get("next_item") or {}).get("streamdetails") or {}
        sid = sd.get("queue_session_id") or nsd.get("queue_session_id")
        cm = p.get("current_media") or {}
        if not sid:                                                   # steckt die Kennung vielleicht in der Adresse, die der Player bekam?
            m = re.search(r"/(?:single|flow)/([^/]+)/", str(cm.get("uri") or ""))
            sid = m.group(1) if m else None
        L("Felder am laufenden Titel: %s", ", ".join(sorted(sd)) or "keine")
        L("Felder am nächsten Titel: %s", ", ".join(sorted(nsd)) or "keine")
        L("Player-Medium: Art %s, Adresse beginnt mit „%s“, Felder: %s", cm.get("media_type"), str(cm.get("uri") or "")[:40], ", ".join(sorted(cm)) or "keine")
        ci = q.get("current_index")
        L("Lautsprecher „%s“ (%s), Warteschlange %s, Sitzung %s, Flow-Modus %s", p.get("name"), pid, qid, "vorhanden" if sid else "FEHLT", q.get("flow_mode"))
        L("vorher:   %s", snap(q))
        if not sid or ci is None:
            L("ohne Sitzungs-Kennung kein Abruf möglich – Abbruch")
            return
        items = (await ma_cmds(session, [("player_queues/items", {"queue_id": qid, "limit": 4, "offset": int(ci)})]))[0] or []
        nxt = [it for it in items if it.get("queue_item_id") != (q.get("current_item") or {}).get("queue_item_id")][:2]
        if not nxt:
            L("keine weiteren Titel in der Warteschlange – Abbruch")
            return
        host = (urlparse(str(sd.get("path") or "")).netloc if str(sd.get("path") or "").startswith("http") else "") or \
               ((urlparse(MAC.base).hostname or "172.30.32.1") + ":8097")
        marks = (5, 10, 20, 40)

        async def pull(it):
            mi = it.get("media_item") or {}
            url = "http://%s/single/%s/%s/%s/%s.mp3" % (host, sid, qid, it.get("queue_item_id"), pid)
            name, t0, got, seen = str(it.get("name") or "?")[:50], time.monotonic(), 0, {}
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=60, sock_read=20)) as r:
                    head = "HTTP %s · %s" % (r.status, r.headers.get("Content-Type"))
                    if r.status != 200:
                        L("„%s“ (%s): %s – %s", name, mi.get("provider"), head, (r.reason or "")[:120])
                        return
                    async for chunk in r.content.iter_chunked(16384):
                        got += len(chunk)
                        el = time.monotonic() - t0
                        for m in marks:
                            if el >= m and m not in seen:
                                seen[m] = got
                        if el > 45:
                            break
                    el = time.monotonic() - t0
                    # 320 kbit/s MP3 = 40 000 Byte je Sekunde Musik → wie viele Sekunden Musik kamen in wie vielen Sekunden an?
                    L("„%s“ (%s, Länge %s s): %s · %d kB in %.0f s%s · %s",
                      name, mi.get("provider"), it.get("duration"), head, got // 1000, el,
                      " (Strom zu Ende – ganzer Titel da)" if el < 44 else "",
                      " · ".join("nach %d s: %d kB ≈ %d s Musik" % (m, seen[m] // 1000, seen[m] // 40000) for m in marks if m in seen))
            except Exception as e:
                L("„%s“: Abruf fehlgeschlagen nach %d kB: %s", name, got // 1000, e)

        async def watch():
            await asyncio.sleep(20)
            q2 = (await ma_cmds(session, [("player_queues/get", {"queue_id": qid})]))[0] or {}
            L("während:  %s", snap(q2))

        L("rufe %d kommende Titel gleichzeitig ab (je bis 45 s) …", len(nxt))
        await asyncio.gather(watch(), *[pull(it) for it in nxt])
        await asyncio.sleep(8)
        q3 = (await ma_cmds(session, [("player_queues/get", {"queue_id": qid})]))[0] or {}
        L("nachher:  %s", snap(q3))
        L("fertig – erwartet: gleiche Titel-Nr. (oder regulär eins weiter), Zustand playing, Stelle läuft normal weiter")
    except Exception as e:
        L("abgebrochen: %s", e)


async def wave_probe(app, spec):
    """Diagnose (Option viz_probe = "wave" oder "wave,<player_id>"): Was liefert Music Assistant als Wellenform des Titels?
    Probiert den Befehl audio_analysis/wave_form mit verschiedenen Angaben und schreibt Fehlertext bzw. Form des Ergebnisses ins Protokoll."""
    session = app["session"]
    parts = [x.strip() for x in str(spec).split(",")]
    await asyncio.sleep(20)
    try:
        q = parts[1] if len(parts) > 1 and parts[1] else None
        if not q:
            pl = await MAC.cmd(session, "players/all", {})
            want = str(OPT.get("party_player") or "").strip().lower()
            q = next((x["player_id"] for x in pl or [] if str(x.get("name", "")).lower() == want or x.get("player_id") == want), None)
        qu = await MAC.cmd(session, "player_queues/get", {"queue_id": q}) or {}
        ci = qu.get("current_item") or {}
        mi = ci.get("media_item") or {}
        sd = ci.get("streamdetails") or {}
        log.info("Wellen-Test: Queue %s · Titel %s · uri %s · item_id %s · provider %s · streamdetails %s/%s · Dauer %s · Position %s",
                 q, ci.get("name"), mi.get("uri"), mi.get("item_id"), mi.get("provider"), sd.get("provider"), sd.get("item_id"), ci.get("duration"), qu.get("elapsed_time"))
        log.info("Wellen-Test: Schlüssel streamdetails %s · media_item %s", sorted(sd.keys()), sorted(mi.keys()))
        tries = [{}, {"item_id": mi.get("item_id"), "provider_instance_id_or_domain": mi.get("provider")},
                 {"item_id": sd.get("item_id"), "provider_instance_id_or_domain": sd.get("provider")},
                 {"uri": mi.get("uri")}, {"queue_id": q}, {"queue_item_id": ci.get("queue_item_id")},
                 {"queue_id": q, "queue_item_id": ci.get("queue_item_id")}, {"media_item": mi.get("uri")}]
        for cmd in ("audio_analysis/wave_form", "audio_analysis/get", "audio_analysis/beats", "audio_analysis/sections"):
            for args in (tries if cmd.endswith("wave_form") else tries[:3]):
                try:
                    r = await MAC.cmd(session, cmd, args)
                except Exception as e:
                    log.info("Wellen-Test: %s %s → Fehler: %s", cmd, sorted(args.keys()), str(e)[:300])
                    continue
                if isinstance(r, list):
                    nums = [x for x in r if isinstance(x, (int, float))]
                    log.info("Wellen-Test: %s %s → Liste mit %d Einträgen%s · Anfang %s", cmd, sorted(args.keys()), len(r),
                             " (min %s, max %s)" % (min(nums), max(nums)) if nums else "", json.dumps(r[:24], ensure_ascii=False)[:400])
                elif isinstance(r, dict):
                    log.info("Wellen-Test: %s %s → Objekt %s", cmd, sorted(args.keys()),
                             json.dumps({k: (("Liste %d: " % len(v)) + json.dumps(v[:16])[:200] if isinstance(v, list) else v) for k, v in r.items()}, ensure_ascii=False)[:900])
                else:
                    log.info("Wellen-Test: %s %s → %s", cmd, sorted(args.keys()), str(r)[:300])
    except Exception as e:
        log.info("Wellen-Test fehlgeschlagen: %s", e)


async def ana_probe(app, spec):
    """Diagnose (Option viz_probe = "ana"): Welche Klang-Werte (Sonic Analysis, Smart Fades …) gibt Music Assistant je Titel heraus?
    Schreibt audio_metadata des laufenden Titels und alle Befehle, deren Name nach Analyse klingt, ins Protokoll."""
    import re
    session = app["session"]
    await asyncio.sleep(20)
    try:
        pl = await MAC.cmd(session, "players/all", {})
        want = str(OPT.get("party_player") or "").strip().lower()
        q = next((x["player_id"] for x in pl or [] if str(x.get("name", "")).lower() == want or x.get("player_id") == want), None)
        qu = await MAC.cmd(session, "player_queues/get", {"queue_id": q}) or {}
        ci = qu.get("current_item") or {}
        mi = ci.get("media_item") or {}
        log.info("Analyse-Test: Titel %s · uri %s", ci.get("name"), mi.get("uri"))
        log.info("Analyse-Test: audio_metadata (Queue) %s", json.dumps(mi.get("audio_metadata"), ensure_ascii=False)[:1500])
        log.info("Analyse-Test: metadata-Schlüssel %s · genres %s · mood %s · style %s", sorted((mi.get("metadata") or {}).keys()),
                 (mi.get("metadata") or {}).get("genres"), (mi.get("metadata") or {}).get("mood"), (mi.get("metadata") or {}).get("style"))
        try:
            full = await MAC.cmd(session, "music/item_by_uri", {"uri": mi.get("uri")}) or {}
            log.info("Analyse-Test: audio_metadata (voller Titel) %s", json.dumps(full.get("audio_metadata"), ensure_ascii=False)[:1500])
            log.info("Analyse-Test: genres (voller Titel) %s", json.dumps((full.get("metadata") or {}).get("genres"), ensure_ascii=False)[:300])
        except Exception as e:
            log.info("Analyse-Test: music/item_by_uri → %s", str(e)[:200])
        try:    # vollständige Befehlsliste: alle Namen, und zu allem, was nach Analyse klingt, die ganze Beschreibung
            async with session.get(MAC.base + "/api-docs/commands.json", timeout=20) as r:
                doc = await r.json(content_type=None)
            items = doc if isinstance(doc, list) else (doc.get("commands") or doc.get("paths") or doc)
            entries = items if isinstance(items, list) else [dict(v, command=k) if isinstance(v, dict) else {"command": k} for k, v in items.items()]
            names = sorted(str(e.get("command") or e.get("name") or "") for e in entries)
            groups = {}
            for nme in names:
                groups.setdefault(nme.split("/")[0], []).append(nme)
            log.info("Analyse-Test: %d Befehle in Gruppen: %s", len(names), ", ".join("%s (%d)" % (k, len(v)) for k, v in sorted(groups.items())))
            for e in entries:
                txt = json.dumps(e, ensure_ascii=False)
                nme = str(e.get("command") or e.get("name") or "")
                if re.search(r"audio_analysis|sonic|smart_fades|smart_playlist|danceab|valence|arousal|instrumental|acoustic|energy|feel|mood", txt, re.I):
                    log.info("Analyse-Test: Befehl %s → %s", nme, txt[:700])
        except Exception as e:
            log.info("Analyse-Test: Befehlsliste: %s", str(e)[:200])
        try:    # steckt es im Titel selbst? Alle Felder des vollen Titels, die nicht leer sind
            full = await MAC.cmd(session, "music/item_by_uri", {"uri": mi.get("uri")}) or {}
            flat = {k: v for k, v in full.items() if k not in ("metadata", "provider_mappings", "album", "artists") and v not in (None, "", [], {})}
            log.info("Analyse-Test: Titel-Felder %s", json.dumps(flat, ensure_ascii=False)[:900])
            pm = (full.get("provider_mappings") or [{}])[0]
            log.info("Analyse-Test: provider_mapping %s", json.dumps(pm, ensure_ascii=False)[:700])
        except Exception as e:
            log.info("Analyse-Test: Titel-Felder: %s", str(e)[:200])
        for path in ("/api-docs/commands.json", "/api-docs/openapi.json", "/api-docs/commands", "/api-docs"):
            try:
                async with session.get(MAC.base + path, timeout=15) as r:
                    txt = await r.text()
                names = sorted(set(re.findall(r"[a-z_]+/[a-z_/]*(?:analy|sonic|similar|fades|wave|beat|mood)[a-z_/]*", txt)))
                log.info("Analyse-Test: %s → %s, %d Zeichen, passende Befehle: %s", path, r.status, len(txt), names[:60])
                if names:
                    break
            except Exception as e:
                log.info("Analyse-Test: %s → %s", path, str(e)[:150])
        ids = {"item_id": str(mi.get("item_id")), "provider_instance_id_or_domain": mi.get("provider")}
        for cmd in ("audio_analysis/get_analysis", "audio_analysis/analysis", "audio_analysis/features", "audio_analysis/get_features", "audio_analysis/sonic",
                    "audio_analysis/beat_grid", "audio_analysis/beatgrid", "audio_analysis/status", "audio_analysis/stats", "audio_analysis/get_track_analysis"):
            try:
                r = await MAC.cmd(session, cmd, ids)
                log.info("Analyse-Test: %s → %s", cmd, json.dumps(r, ensure_ascii=False)[:1200])
            except Exception as e:
                if "unsupported command" not in str(e):
                    log.info("Analyse-Test: %s → Fehler: %s", cmd, str(e)[:250])
    except Exception as e:
        log.info("Analyse-Test fehlgeschlagen: %s", e)


async def viz_probe(app, spec):
    """Diagnose (Option `viz_probe`): Was liefert Music Assistant an Licht-/Beat-Daten?
    Meldet sich bei MA als reines "Licht-Gerät" an (Sendspin-Rolle visualizer@v1), hängt sich optional an einen
    spielenden Lautsprecher und schreibt 60 s lang mit, was ankommt – ohne Licht, ohne Ton.
    spec = "<player_id des spielenden Lautsprechers>[,Sekunden]" oder "-" (nur anmelden)."""
    import struct
    session = app["session"]
    parts = [x.strip() for x in str(spec).split(",")]
    leader = parts[0] if parts and parts[0] not in ("", "-") else ""
    secs = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 60
    name = "Jukebox Licht-Test"
    host = (urlparse(MAC.base).hostname or "172.30.32.1") if MAC.base else "172.30.32.1"
    names = {16: "loudness", 17: "beat", 18: "f_peak", 19: "spectrum", 20: "peak", 21: "pitch"}
    cnt, first, jtypes, offs = {}, {}, {}, []
    viz = {"types": ["loudness", "f_peak", "spectrum", "beat", "peak"], "rate_max": 20,
           "spectrum": {"n_disp_bins": 8, "scale": "mel", "f_min": 40, "f_max": 16000}}
    await asyncio.sleep(25)
    log.info("Licht-Test: Start (Lautsprecher=%s, %d s)", leader or "keiner", secs)
    try:
        async with session.ws_connect(f"ws://{host}:8927/sendspin", max_msg_size=0, heartbeat=30) as ws:
            sup = dict(viz); sup["buffer_capacity"] = 400      # ältere Server lesen die Wünsche aus dem Hallo, neuere aus client/state
            await ws.send_json({"type": "client/hello", "payload": {
                "client_id": "pj-lichttest", "name": name, "version": 1, "supported_roles": ["visualizer@v1"],
                "device_info": {"product_name": "JUKEIT", "manufacturer": "JUKEIT", "software_version": "Licht-Test"},
                "visualizer@v1_support": sup}})
            t0 = time.monotonic()
            us = lambda: int(time.monotonic() * 1e6)
            grouped = False; last_sync = 0.0; mine = None
            while time.monotonic() - t0 < secs + 8:
                now = time.monotonic()
                if now - last_sync > 2:
                    last_sync = now
                    await ws.send_json({"type": "client/time", "payload": {"client_transmitted": us()}})
                if not grouped and now - t0 > 4:
                    grouped = True
                    try:
                        pl = (await ma_cmds(session, [("players/all", {})]))[0] or []
                        mine = next((x for x in pl if x.get("name") == name or "lichttest" in str(x.get("player_id", "")).lower()), None)
                        log.info("Licht-Test: in MA als Player %s", json.dumps({k: (mine or {}).get(k) for k in ("player_id", "type", "provider", "available", "can_group_with", "supported_features")}, ensure_ascii=False)[:900] if mine else "NICHT gefunden")
                        if mine and leader:
                            ld = next((x for x in pl if x.get("player_id") == leader), None)
                            log.info("Licht-Test: Ziel %s", json.dumps({k: (ld or {}).get(k) for k in ("player_id", "name", "type", "provider", "state", "can_group_with", "active_group", "synced_to")}, ensure_ascii=False)[:900])
                            r = await ma_cmds(session, [("players/cmd/group", {"player_id": mine["player_id"], "target_player": leader})])
                            log.info("Licht-Test: Gruppieren mit %s → %s", leader, r)
                    except Exception as e:
                        log.info("Licht-Test: Gruppieren fehlgeschlagen: %s", e)
                try:
                    m = await ws.receive(timeout=1)
                except asyncio.TimeoutError:
                    continue
                if m.type == WSMsgType.TEXT:
                    try: o = json.loads(m.data)
                    except Exception: continue
                    t = o.get("type", "?"); pay = o.get("payload") or {}
                    if t == "server/time":
                        t4 = us(); offs.append(((pay.get("server_received", 0) - pay.get("client_transmitted", 0)) + (pay.get("server_transmitted", 0) - t4)) // 2)
                        continue
                    jtypes[t] = jtypes.get(t, 0) + 1
                    if jtypes[t] <= 3:
                        log.info("Licht-Test: %s %s", t, json.dumps(pay, ensure_ascii=False)[:700])
                    if t == "server/hello":
                        await ws.send_json({"type": "client/state", "payload": {"available": True, "visualizer": viz}})
                elif m.type == WSMsgType.BINARY:
                    b = m.data
                    if len(b) < 9: continue
                    k = names.get(b[0], str(b[0])); cnt[k] = cnt.get(k, 0) + 1
                    ts = struct.unpack(">q", b[1:9])[0]
                    lead = (ts - (us() + offs[-1])) / 1000 if offs else None
                    f = first.setdefault(k, [])
                    if len(f) < 6: f.append("%s(Vorlauf %s ms)" % (b[9:].hex(), "?" if lead is None else int(lead)))
                elif m.type in (WSMsgType.CLOSE, WSMsgType.CLOSED, WSMsgType.ERROR):
                    log.info("Licht-Test: Verbindung von MA beendet (%s %s)", m.type, m.data)
                    break
            if mine and leader:
                try: await ma_cmds(session, [("players/cmd/ungroup", {"player_id": mine["player_id"]})])
                except Exception: pass
        log.info("Licht-Test: ERGEBNIS Textnachrichten=%s · Datenpakete=%s", jtypes, cnt)
        for k, v in first.items():
            log.info("Licht-Test: Beispiele %s: %s", k, " ".join(v))
    except Exception as e:
        log.info("Licht-Test: Fehler %s: %s", type(e).__name__, e)


async def sendspin_proxy(request):
    """Sendspin-Weiterleitung für den Handy-Player unterwegs: Die Android-App erreicht MA (Port 8927) von außen nicht,
    das Add-on aber schon – über Home Assistant (Nabu Casa / Ingress) läuft die Verbindung dann durch das Add-on.
    Nur für den Gastgeber (Ingress zählt als Gastgeber)."""
    if not is_host(request):
        return web.json_response({"ok": False}, status=403)
    client = web.WebSocketResponse(heartbeat=30, max_msg_size=0)
    await client.prepare(request)
    host = (urlparse(MAC.base).hostname or "172.30.32.1") if MAC.base else "172.30.32.1"
    try:
        async with request.app["session"].ws_connect(f"ws://{host}:8927/sendspin", max_msg_size=0, heartbeat=30) as up:
            log.info("Sendspin-Weiterleitung geöffnet")
            await asyncio.wait([asyncio.create_task(pump(client, up)), asyncio.create_task(pump(up, client))],
                               return_when=asyncio.FIRST_COMPLETED)
    except Exception as e:
        log.info("Sendspin-Weiterleitung beendet: %s", e)
    await client.close()
    return client


# Kein HA-API-Proxy für den Browser: Gäste im Heimnetz dürfen Home Assistant nicht steuern.
# HA wird nur serverseitig genutzt (Skripte für Lichteffekte, Benachrichtigungen).


async def ma_websocket(request):
    """MA-WebSocket: schickt der Browser {"command":"auth","args":{"token":"addon"}}, setzt das Add-on den echten Token ein."""
    client = web.WebSocketResponse(heartbeat=30, max_msg_size=0)
    await client.prepare(request)
    session = request.app["session"]
    token = OPT.get("ma_token") or ""

    role = role_of(request)
    host = role == "host"
    st = {"addon": False, "scope": await co_scope(session) if role == "co" else set()}

    co_tok = (request.cookies.get(HOST_COOKIE) or "") if role == "co" else ""
    if co_tok:
        CO_WS.setdefault(co_tok, set()).add(client)

    async def keep_scope():   # Gruppe kann sich während der Party ändern
        while True:
            await asyncio.sleep(10)
            if co_tok not in co_tokens():          # Erlaubnis abgelaufen (24 Stunden) oder entfernt
                await client.close(code=4403, message=b"Mitsteuern beendet")
                return
            st["scope"] = await co_scope(session)

    def fix_auth(s):
        if '"auth"' in s and '"addon"' in s:
            try:
                d = json.loads(s)
                if d.get("command") == "auth" and (d.get("args") or {}).get("token") == "addon":
                    d["args"]["token"] = token
                    st["addon"] = True
                    return json.dumps(d)
            except Exception:
                pass
        if st["addon"] and not host:
            # Ohne Gastgeber-PIN: mit dem Add-on-Token nur lesen (TV-Anzeige)
            try:
                d = json.loads(s)
                c = d.get("command")
            except Exception:
                return None
            if not isinstance(d, dict):
                return None
            if role == "co" and co_tok not in co_tokens():     # inzwischen entfernt: nichts mehr annehmen
                asyncio.ensure_future(client.close(code=4403, message=b"Mitsteuern beendet"))
                return None
            if not (co_cmd_ok(d, st["scope"]) if role == "co" else c in GUEST_MA_CMDS):
                asyncio.ensure_future(client.send_str(json.dumps({"message_id": d.get("message_id"), "error_code": 403,
                                                                  "details": "Nur für den Gastgeber"})))
                return None
            return json.dumps(d)   # genau das weitergeben, was geprüft wurde
        return s

    try:
        async with session.ws_connect(MAC.base.replace("http", "ws", 1) + "/ws", max_msg_size=0, heartbeat=30) as up:
            ks = asyncio.create_task(keep_scope()) if role == "co" else None
            try:
                await asyncio.wait([asyncio.create_task(pump(client, up, fix_auth, text_only=not host)),
                                    asyncio.create_task(pump(up, client))], return_when=asyncio.FIRST_COMPLETED)
            finally:
                if ks:
                    ks.cancel()
                if co_tok:
                    CO_WS.get(co_tok, set()).discard(client)
                    if not CO_WS.get(co_tok):
                        CO_WS.pop(co_tok, None)
    except Exception as e:
        log.info("MA-WebSocket beendet: %s", e)
    await client.close()
    return client


async def ma_http(request):
    path = request.match_info["path"]
    if not path.startswith("imageproxy"):     # gebraucht werden nur Bilder – alles andere bleibt zu
        raise web.HTTPNotFound()
    session = request.app["session"]
    params = dict(request.query)
    params.pop("n", None)     # nur für den Browser: neue Adresse, damit alte gemerkte Fehler nicht mehr gelten
    if path.startswith("imageproxy") and params.get("size", "0").isdigit() and params.get("size") != "0":
        # MA akzeptiert nur 0/80/160/256/512/1024
        n = int(params["size"])
        params["size"] = str(next((x for x in (80, 160, 256, 512, 1024) if x >= n), 1024))
    async with session.get(f"{MAC.base}/{path}", params=params, timeout=30) as r:
        raw = await r.read()
        return web.Response(body=raw, status=r.status, content_type=(r.content_type or "application/octet-stream"),
                            # Fehler nicht merken: Sonst fehlt ein Cover einen ganzen Tag, obwohl nur kurz das Internet hakte
                            headers={"Cache-Control": "public, max-age=86400" if r.status == 200 else "no-store"})


# ---------------------------------------------------------------- Schutz vor fremden Webseiten
# Lernkarte: Herkunftsprüfung
# Öffnest du irgendeine Webseite im Internet, kann deren Code im Hintergrund Befehle an Geräte in deinem Heimnetz
# schicken – auch an JUKEIT. Der Browser hängt dabei immer mit an, von welcher Seite der Aufruf kommt ("Origin").
# Wir lassen Befehle (alles, was etwas ändert, und die Verbindung zu Music Assistant) nur durch, wenn sie
#   - von JUKEIT selbst kommen (gleiche Adresse),
#   - von einer Seite im Heimnetz kommen (z. B. ein eigenes Dashboard in Home Assistant), oder
#   - über Home Assistant laufen (dort ist der Benutzer angemeldet).
# Apps und Programme ohne Browser schicken keine Herkunft mit – die sind hier nicht die Gefahr und kommen durch.
LOCAL_ENDINGS = (".local", ".lan", ".home", ".fritz.box", ".internal", ".home.arpa", ".localdomain", ".localhost")


def _host_only(v):
    """„http://192.168.1.5:8123“ oder „192.168.1.5:8099“ → „192.168.1.5“"""
    v = str(v or "").strip().lower()
    if not v:
        return ""
    try:
        return (urlparse(v if "://" in v else "//" + v).hostname or "").strip(".")
    except ValueError:
        return ""


def _is_local_name(h):
    """Adresse im Heimnetz? (private IP-Adresse, Name ohne Punkt wie „homeassistant“, oder Endung wie .local)"""
    if not h:
        return False
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return "." not in h or h.endswith(LOCAL_ENDINGS)


def origin_ok(request):
    o = request.headers.get("Origin")
    if o is None or via_ingress(request):
        return True
    oh = _host_only(o) if o.strip().lower() != "null" else ""
    own = {_host_only(request.headers.get("Host")), _host_only(request.headers.get("X-Forwarded-Host"))} - {""}
    return bool(oh) and (oh in own or _is_local_name(oh))


@web.middleware
async def origin_guard(request, handler):
    if (request.method not in ("GET", "HEAD", "OPTIONS") or request.headers.get("Upgrade", "").lower() == "websocket") \
            and not origin_ok(request):
        log.info("Abgelehnt: Aufruf von fremder Seite %s an %s", str(request.headers.get("Origin"))[:80], request.path)
        return web.json_response({"ok": False, "error": "Aufruf von fremder Seite abgelehnt"}, status=403)
    return await handler(request)


# ---------------------------------------------------------------- Statische Seiten
@web.middleware
async def no_cache_html(request, handler):
    seen = lan_host_of(request)
    if seen and seen != SETTINGS.get("lan_host") and request.path.endswith(".html"):
        SETTINGS["lan_host"] = seen          # für „Einladung teilen“, wenn der Gastgeber über Home Assistant kommt
        save_settings()
    pre = ingress_prefix(request)
    if request.path == "/":
        raise web.HTTPFound(pre + "/start.html")   # Startseite mit Auswahl (auch über HA/Ingress)
    if request.path in ("/jukebox.html", "/jukebox") and not is_co(request):
        raise web.HTTPFound(pre + "/host.html?next=jukebox.html")
    resp = await handler(request)
    p = request.path
    if p.endswith((".html", ".js", ".css", ".json", ".svg", ".webmanifest")) or p == "/" or p.startswith("/icons/"):
        resp.headers["Cache-Control"] = "no-cache"
    if p.endswith(".apk"):
        resp.headers["Content-Type"] = "application/vnd.android.package-archive"
    return resp


async def index(request):
    pre = ingress_prefix(request)
    raise web.HTTPFound(pre + "/start.html")   # Startseite mit Auswahl (auch über HA/Ingress)


async def tick(app):
    while True:
        await asyncio.sleep(30)
        if PARTY.expire():
            PARTY.save()


async def config_rescue(session):
    """Umzug, zweiter Weg: Hat jemand eine Fassung übersprungen, kennt das Add-on die alten Optionen nicht mehr –
    der Supervisor hat die zuletzt gespeicherten Werte aber noch. Dort einmal nachsehen."""
    if not SUP_TOKEN or SETTINGS.get("opt_rescued"):
        return
    try:
        async with session.get("http://supervisor/addons/self/info", headers={"Authorization": f"Bearer {SUP_TOKEN}"}, timeout=10) as r:
            old = ((await r.json()).get("data") or {}).get("options") or {}
        if isinstance(old, dict):
            config_take(old, "aus dem Supervisor")
            for k, v in old.items():               # alte Lampen-Zeilen nur für den Umzug auf die Licht-Seite (licht_migrate)
                if k.startswith("govee_") and k not in OPT and v not in (None, "", []):
                    OPT[k] = v
        SETTINGS["opt_rescued"] = True
        save_settings()
    except Exception as e:
        log.info("Umzug: Supervisor nicht lesbar (%s)", e)


def licht_migrate():
    """Umzug der Govee-Lampen: Stehen sie nur in der Add-on-Konfiguration, einmalig in die Datei der Licht-Seite schreiben."""
    if LICHT_FILE.exists() or not str(OPT.get("govee_host") or "").strip():
        return
    try:
        from goveesync import lamp_options, lamp_page
        pages = [licht_clean(lamp_page(o)) for o in lamp_options(OPT)][:12]
        LICHT_FILE.write_text(json.dumps({"lamps": pages}, ensure_ascii=False, indent=1), encoding="utf-8")
        log.info("Umzug: %d Govee-Lampe(n) aus der Add-on-Konfiguration auf die Licht-Seite übernommen", len(pages))
    except Exception as e:
        log.info("Umzug der Govee-Lampen nicht möglich (%s) – Add-on-Konfiguration gilt weiter", e)


def _ma_host():
    return (urlparse(MAC.base).hostname or "172.30.32.1") if MAC.base else "172.30.32.1"


def dmx_start(app):
    """DMX-Licht im Takt (Art-Net) starten, wenn eine Adresse eingetragen ist – siehe dmxlight.py"""
    if not (str(OPT.get("dmx_host") or "").strip() and OPT.get("ma_token")):
        return
    from dmxlight import DmxLight
    dmx = DmxLight(app["session"], OPT, ma_cmds, _ma_host())
    light_bind(dmx, "dmx", "DMX-Licht")
    # Drop erkannt → Ereignis „party_jukebox_drop“ in Home Assistant (z. B. für Nebel, Strobe, andere Lampen)
    dmx.on_drop = lambda hit: asyncio.create_task(ha_event(app["session"], "party_jukebox_drop", hit))
    dmx.on_state = lambda d: asyncio.create_task(light_report(app["session"], d))
    app["dmx_obj"] = dmx
    LIGHT["has"] = True
    app["dmx"] = asyncio.create_task(dmx.run())


def wled_start(app):
    """WLED im Takt über WLEDs eigenes Audio Sync – siehe wledsync.py"""
    from goveesync import lamp_options as _lo
    # Steuert die Jukebox denselben WLED-Streifen schon selbst (Licht-Seite, Paket-Form „WLED“)? Dann kein Audio Sync dorthin –
    # sonst kämpfen zwei Steuerungen um den Streifen.
    wled_own = {str(o.get("govee_host") or "").strip() for o in _lo(OPT) if str(o.get("govee_proto") or "").lower() == "wled"}
    host = str(OPT.get("wled_host") or "").strip()
    if host and host in wled_own:
        log.info("WLED %s wird von der Jukebox selbst gesteuert (Licht-Seite) – Audio Sync dorthin bleibt aus", host)
    elif host and OPT.get("ma_token"):
        from wledsync import WledSync
        wled = WledSync(app["session"], OPT, ma_cmds, _ma_host())
        light_bind(wled, "wled", "WLED (Audio Sync)")
        LIGHT["has"] = True
        app["wled"] = asyncio.create_task(wled.run())


def hal_start(app):
    """Lampen aus Home Assistant (Shelly RGBW, Govee, Hue …) im Takt – siehe halight.py"""
    if not (str(OPT.get("ha_lights") or "").strip() and OPT.get("ma_token")):
        return
    from halight import HaLights
    hal = HaLights(app["session"], OPT, ma_cmds, _ma_host())
    light_bind(hal, "ha", "Lampen aus Home Assistant")
    hal.token = SUP_TOKEN
    LIGHT["has"] = True
    app["halight"] = asyncio.create_task(hal.run())


async def _task_stop(app, name):
    t = app.pop(name, None)
    if t:
        t.cancel()
        try:
            await t
        except BaseException:
            pass


async def light_restart(app, groups):
    """Nach einer Änderung in der Jukebox nur die betroffenen Licht-Geräte neu starten (statt das ganze Add-on)."""
    if "dmx" in groups:
        await _task_stop(app, "dmx")
        app.pop("dmx_obj", None)
        dmx_start(app)
        log.info("DMX-Licht: neu gestartet (Einstellung geändert)")
    if "wled" in groups:
        await _task_stop(app, "wled")
        wled_start(app)
        log.info("WLED-Licht: neu gestartet (Einstellung geändert)")
    if "hal" in groups:
        await _task_stop(app, "halight")
        hal_start(app)
        log.info("Lampen aus Home Assistant: neu gestartet (Einstellung geändert)")
    if "govee" in groups and OPT.get("ma_token"):
        from goveesync import lamp_options
        for i in sorted(GOV):
            await govee_stop(app, i)
        for i, o in enumerate(lamp_options(OPT), 1):
            govee_start(app, i, o, quick=True)
        log.info("Govee-Licht: alle Lampen neu gestartet (Einstellung geändert)")
    if groups and LIGHT["has"] and ("switch" in groups or "light" not in app):
        await _task_stop(app, "light")                 # der Schalter liest seinen Helfer nur beim Start
        app["light"] = asyncio.create_task(light_loop(app))


async def on_startup(app):
    app["session"] = aiohttp.ClientSession()
    MAC.base = await discover_ma(app["session"])
    log.info("Music Assistant: %s (Token %s)", MAC.base, "gesetzt" if OPT.get("ma_token") else "FEHLT")
    log.info("Home Assistant: %s", "verbunden (Skripte/Benachrichtigungen möglich)" if SUP_TOKEN else "KEIN Supervisor-Token")
    if OPT.get("ma_token") and OPT.get("party_player"):
        pid = await resolve_player(app["session"])
        if pid:
            log.info("Party-Player: %s → %s", OPT.get("party_player"), pid)
    app["tick"] = asyncio.create_task(tick(app))
    app["rooms"] = asyncio.create_task(rooms_loop(app))
    app["partykeep"] = asyncio.create_task(party_keep_loop(app))
    app["podpush"] = asyncio.create_task(podpush_loop(app))
    xf_load()
    app["xfauto"] = asyncio.create_task(xfade_auto_loop(app))
    app["appupd_push"] = asyncio.create_task(appupdate_push_loop(app))
    await config_rescue(app["session"])
    licht_migrate()
    dmx_start(app)
    licht_load()                                                     # erst die Licht-Seite lesen: sie sagt, ob WLED dort schon gesteuert wird
    wled_start(app)
    hal_start(app)
    licht_load()
    if OPT.get("ma_token"):
        # Govee-Lampen mit Segmenten, direkt im LAN – jede Lampe mit eigener Rolle (Effekt). Siehe goveesync.py
        from goveesync import lamp_options
        for i, o in enumerate(lamp_options(OPT), 1):
            govee_start(app, i, o)
        # fehlt für einen Titel die fertige Analyse, melden wir das an Home Assistant – eine Automation startet dann den Helfer
        from wavecue import WaveCues
        import wavecue
        wavecue.PICKS = SETTINGS.setdefault("picks", {})         # von Hand gewählte Licht-Profile
        WaveCues.on_missing = lambda info: asyncio.create_task(ha_event(app["session"], "party_jukebox_analyse_fehlt", info))
    if LIGHT["has"]:
        app["light"] = asyncio.create_task(light_loop(app))
    if str(OPT.get("viz_probe") or "").strip():
        vp = str(OPT.get("viz_probe")).strip()
        app["viz_probe"] = asyncio.create_task(vorab_probe(app, vp) if vp.lower().startswith("vorab") else wave_probe(app, vp) if vp.lower().startswith("wave") else ana_probe(app, vp) if vp.lower().startswith("ana") else viz_probe(app, vp))
    app["haev"] = asyncio.create_task(ha_events_loop(app))
    app["autowatch"] = asyncio.create_task(autoplay_watch_loop(app))
    app["renames"] = asyncio.create_task(rename_loop(app))


async def on_cleanup(app):
    app["tick"].cancel()
    app["rooms"].cancel()
    app["renames"].cancel()
    await app["session"].close()


def make_app():
    app = web.Application(middlewares=[origin_guard, no_cache_html], client_max_size=4 * 1024 * 1024)
    app.router.add_get("/", index)
    app.router.add_get("/config.js", config_js)
    app.router.add_post("/party/hb", party_hb)
    app.router.add_post("/party/ev", party_ev)
    app.router.add_post("/party/tvplayer", party_tvplayer)
    app.router.add_get("/party/wishes.json", party_wishes)
    app.router.add_get("/party/guests.json", party_guests)
    app.router.add_get("/party/join.json", party_join)
    app.router.add_get("/party/settings", party_settings_get)
    app.router.add_get("/party/setup", party_setup)
    app.router.add_post("/party/setup", party_setup)
    app.router.add_get("/party/tv.json", party_tv_get)
    app.router.add_get("/party/cast", party_cast)
    app.router.add_post("/party/cast", party_cast_post)
    app.router.add_get("/party/dupe", party_dupe)
    app.router.add_post("/party/queue/add", queue_add_behind)
    app.router.add_get("/party/progress", party_progress)
    app.router.add_get("/party/wave", party_wave)
    app.router.add_post("/party/genre", party_genre)
    app.router.add_get("/party/goveeproto", party_goveeproto)
    app.router.add_get("/party/xfauto", party_xfauto)
    app.router.add_post("/party/xfauto", party_xfauto)
    app.router.add_post("/party/alexa", party_alexa)
    app.router.add_get("/party/alexa/hello", party_alexa_hello)
    app.router.add_post("/party/alexa/hello", party_alexa_hello)
    app.router.add_get("/party/where", party_where)
    app.router.add_post("/party/where", party_where)
    app.router.add_get("/party/alexa/setup", party_alexa_setup)
    app.router.add_post("/party/alexa/setup", party_alexa_setup)
    app.router.add_get("/party/voice", party_voice)
    app.router.add_post("/party/voice", party_voice)
    app.router.add_get("/party/analyse", party_analyse)
    app.router.add_post("/party/analyse", party_analyse)
    app.router.add_get("/party/licht", party_licht)
    app.router.add_post("/party/licht", party_licht)
    app.router.add_get("/party/sonostv", party_sonostv)
    app.router.add_get("/party/ha/entities", party_ha_entities)
    app.router.add_post("/party/settings", party_settings_post)
    app.router.add_get("/party/host", host_get)
    app.router.add_get("/party/tvnow", party_tvnow)
    app.router.add_post("/party/tvmedia", party_tvmedia)
    app.router.add_post("/party/tvctl", party_tvctl)
    app.router.add_post("/party/tags", party_tags)
    app.router.add_get("/party/options", party_options)
    app.router.add_post("/party/options", party_options)
    app.router.add_post("/party/game", party_game)
    app.router.add_get("/party/light", party_light)
    app.router.add_post("/party/light", party_light)
    app.router.add_post("/party/tvart", party_tvart_post)
    app.router.add_get("/party/tvart", party_tvart_get)
    app.router.add_get("/party/tvcmd", party_tvcmd)
    app.router.add_get("/party/presence", party_presence)
    app.router.add_get("/party/switches", party_switches)
    app.router.add_post("/party/switch", party_switch)
    app.router.add_get("/party/favs", party_favs_get)
    app.router.add_get("/party/podpush", party_podpush_get)
    app.router.add_post("/party/podpush", party_podpush_post)
    app.router.add_post("/party/applog", party_applog_post)
    app.router.add_get("/party/appupdate", party_appupdate)
    app.router.add_get("/party/appupdate/apk", party_appupdate_apk)
    app.router.add_post("/party/favs", party_favs_post)
    app.router.add_get("/party/tvimg", party_tvimg)
    app.router.add_post("/party/host/login", host_login)
    app.router.add_post("/party/co/request", co_request)
    app.router.add_get("/party/co/status", co_status)
    app.router.add_get("/party/co", co_admin)
    app.router.add_post("/party/co", co_admin)
    app.router.add_post("/party/host/pin", host_pin_post)
    app.router.add_post("/party/host/code", host_code_post)
    app.router.add_get("/ma/ws", ma_websocket)
    app.router.add_get("/sendspin", sendspin_proxy)
    app.router.add_get("/ma/{path:.*}", ma_http)
    app.router.add_static("/", WWW, show_index=False)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app


if __name__ == "__main__":
    web.run_app(make_app(), host="0.0.0.0", port=PORT, access_log=None)
