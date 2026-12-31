/* JUKEIT · Handy-Fernbedienung für Music Assistant
   Läuft nur über den Add-on-Proxy: ma/ws (WebSocket, echten Token setzt der Server ein) und ma/imageproxy (Cover).
   Kein Zugriff auf Home Assistant. Befehle wie MA 2.x Server-API (music-assistant-client 1.7). */
(function () {
"use strict";

const PJ = window.PJ || {};
const BASE = new URL(".", location.href);
const WS_URL = BASE.href.replace(/^http/, "ws") + "ma/ws";
const MA_HTTP = BASE.href + "ma";
const LS_PLAYER = "pj_jukebox_player";
const HIDE_TYPES = ["protocol", "display", "visualizer", "light", "source"];

/* ---------- Hilfen ---------- */
const $ = s => document.querySelector(s);
const _t = typeof window._t === "function" ? window._t : s => s;   // Übersetzung (i18n.js); fehlt sie, bleibt alles deutsch
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const fmt = s => { s = Math.max(0, Math.floor(s || 0)); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
  return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };
const ls = {
  get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
};
const errText = e => String((e && (e.message || e)) || "Fehler");
function setText(el, v) { v = v == null ? "" : String(v); if (el.textContent !== v) el.textContent = v; }
const timers = {};
function later(fn, ms, key) { clearTimeout(timers[key]); timers[key] = setTimeout(fn, ms); }
let toastT = null;
/*
 * Lernkarte: Hinweis-Leiste (Toast) mit Animation
 * Die Leiste fliegt von oben federnd herein, die Buchstaben tauchen nacheinander in einer Welle auf
 * und schwingen aus. Beim Ausblenden fliegen sie in einer Welle nach oben weg.
 * Wörter bleiben zusammen (kein Umbruch mitten im Wort), Emojis zählen als ein Zeichen.
 */
function toast(msg) {
  msg = _t(msg);   // Hinweise werden Buchstabe für Buchstabe eingeblendet – darum hier übersetzen, nicht erst auf der Seite
  const t = $("#toast"), chars = Array.from(String(msg)), step = Math.min(22, 650 / Math.max(1, chars.length));
  let i = 0;
  t.innerHTML = String(msg).split(/(\s+)/).map(w => /^\s+$/.test(w) ? w :
    '<span class="tw">' + Array.from(w).map(c => '<span class="tl" style="--d:' + Math.round(i++ * step) + 'ms">' + esc(c) + "</span>").join("") + "</span>").join("");
  t.classList.remove("on", "out"); void t.offsetWidth;   // Animation neu starten
  t.classList.add("on");
  clearTimeout(toastT);
  toastT = setTimeout(() => { t.classList.add("out"); toastT = setTimeout(() => t.classList.remove("on", "out"), 700); }, 2600 + chars.length * step);
}

const ICON = {
  gear: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>',
  note: '<svg viewBox="0 0 24 24"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>',
  speaker: '<svg viewBox="0 0 24 24"><rect x="5" y="2.5" width="14" height="19" rx="3"/><circle cx="12" cy="14.5" r="3.5"/><circle cx="12" cy="7" r="1"/></svg>',
  chev: '<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>',
  shuffle: '<svg viewBox="0 0 24 24"><path d="M3 7h3.5c2.5 0 4 1.2 5.5 3.5l1 1.5c1.5 2.3 3 3.5 5.5 3.5H21"/><path d="M3 17h3.5c1.6 0 2.8-.5 3.8-1.5M14.2 8.5c1-1 2.2-1.5 3.8-1.5H21"/><path d="m18 4 3 3-3 3M18 14l3 3-3 3"/></svg>',
  prev: '<svg viewBox="0 0 24 24"><path d="M6 5v14"/><path d="M19 5 9 12l10 7z"/></svg>',
  next: '<svg viewBox="0 0 24 24"><path d="M18 5v14"/><path d="M5 5l10 7-10 7z"/></svg>',
  play: '<svg viewBox="0 0 24 24"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.2-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5z"/></svg>',
  pause: '<svg viewBox="0 0 24 24"><rect x="6" y="5" width="4" height="14" rx="1.2"/><rect x="14" y="5" width="4" height="14" rx="1.2"/></svg>',
  repeat: '<svg viewBox="0 0 24 24"><path d="M17 3l3 3-3 3"/><path d="M4 11V9a3 3 0 0 1 3-3h13"/><path d="M7 21l-3-3 3-3"/><path d="M20 13v2a3 3 0 0 1-3 3H4"/></svg>',
  vlo: '<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9z"/></svg>',
  vhi: '<svg viewBox="0 0 24 24"><path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/></svg>',
  search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>',
  list: '<svg viewBox="0 0 24 24"><path d="M4 6h12M4 12h12M4 18h8"/><path d="M16 15.5v5l4.5-2.5z"/></svg>',
  disc: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/></svg>',
  x: '<svg viewBox="0 0 24 24"><path d="M18 6 6 18M6 6l12 12"/></svg>',
  mic: '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
  grip: '<svg viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></svg>',
  up: '<svg viewBox="0 0 24 24"><path d="M12 19V5M5.5 11.5 12 5l6.5 6.5"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  home: '<svg viewBox="0 0 24 24"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/></svg>',
  heart: '<svg viewBox="0 0 24 24"><path d="M12 20s-7-4.4-9.2-8.6C1.3 8.4 3 5 6.4 5c2 0 3.3 1.1 4.1 2.3h3C14.3 6.1 15.6 5 17.6 5 21 5 22.7 8.4 21.2 11.4 19 15.6 12 20 12 20z"/></svg>',
  nextup: '<svg viewBox="0 0 24 24"><path d="M4 6h10M4 11h10M4 16h6"/><path d="M18 8v11M15 16l3 3 3-3"/></svg>',
  lock: '<svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>',
  back: '<svg viewBox="0 0 24 24"><path d="m15 6-6 6 6 6"/></svg>',
  dots: '<svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="19" cy="12" r="1.6"/></svg>',
  check: '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
  wifi: '<svg viewBox="0 0 24 24"><path d="M2 8.8a15 15 0 0 1 20 0M5.5 12.5a10 10 0 0 1 13 0M9 16.2a5 5 0 0 1 6 0"/><circle cx="12" cy="19.5" r="1"/><path d="M3 3l18 18"/></svg>',
  key: '<svg viewBox="0 0 24 24"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/></svg>'
};
document.querySelectorAll("[data-ic]").forEach(el => { el.innerHTML = ICON[el.dataset.ic] || ""; });
document.body.insertAdjacentHTML("afterbegin", '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><linearGradient id="pjGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#e040fb"/><stop offset="1" stop-color="#29b6f6"/></linearGradient></defs></svg>');
if (PJ.name) { setText($("#appName"), PJ.name); }

/* ---------- Bilder (MA-Imageproxy über das Add-on) ---------- */
function pickImg(x) {
  if (!x) return null;
  if (x.image) return x.image;
  const imgs = x.metadata && x.metadata.images;
  if (imgs && imgs.length) return imgs.find(i => i.type === "thumb") || imgs[0];
  return null;
}
/* MA-Imageproxy akzeptiert nur diese Größen */
const imgSize = n => [80, 160, 256, 512, 1024].find(x => x >= n) || 1024;
function imgUrl(item, size) {
  if (!item) return "";
  size = imgSize(size);
  const mi = item.media_item;
  const im = pickImg(item) || pickImg(mi) || pickImg(item.album) || pickImg(mi && mi.album);
  if (!im) return "";
  if (typeof im === "string") return /^(https?:|data:)/.test(im) ? im : "";
  if (im.proxy_id) return MA_HTTP + "/imageproxy/" + encodeURIComponent(im.proxy_id) + "?n=2&size=" + size;
  if (!im.path) return "";
  if (im.remotely_accessible && /^https?:/.test(im.path)) return im.path;
  /* altes Format: Pfad doppelt kodiert (wie im offiziellen MA-Client) */
  return MA_HTTP + "/imageproxy?path=" + encodeURIComponent(encodeURIComponent(im.path)) +
    "&provider=" + encodeURIComponent(im.provider || "") + "&n=2&size=" + size;
}
/* Bild-URL vom Player (zeigt auf MA im Heimnetz) → über das Add-on laden, damit es auch unterwegs geht */
function maImg(u) {
  if (!u) return "";
  const m = /^https?:\/\/[^/]+(\/imageproxy.*)$/.exec(u);
  if (m) return MA_HTTP + m[1];
  return /^https:|^data:/.test(u) || location.protocol === "http:" ? u : "";
}
const artistsOf = m => (m && ((m.artists || []).map(a => a && a.name).filter(Boolean).join(", ") || m.artist_str)) || "";

/* ---------- Zustand ---------- */
const S = {
  ws: null, ready: false, ever: false, id: 1, pend: {}, conn: "init", retry: 0, authFail: false,
  players: {}, pid: null, q: null, qid: null,
  tBase: 0, tAt: 0, seekHold: 0, ppHold: 0, ppWant: false, vHold: 0, lastRq: 0,
  items: [], itemsOk: false, iSeq: 0,
  tab: "home", favMode: true, filter: "all", sSeq: 0, sRes: null, sItems: []
};

/* ---------- MA-WebSocket ---------- */
function cmd(command, args, timeout) {
  return new Promise((res, rej) => {
    if (!S.ready || !S.ws) return rej(new Error("Nicht verbunden"));
    const id = String(S.id++);
    const ms = timeout || 15000, out = () => { if (S.pend[id]) { delete S.pend[id]; rej(new Error("Zeitüberschreitung")); } };
    const t = setTimeout(out, ms);
    S.pend[id] = { res, rej, t, acc: null, ms, out };
    try { S.ws.send(JSON.stringify({ message_id: id, command, args: args || {} })); }
    catch (e) { clearTimeout(t); delete S.pend[id]; rej(e); }
  });
}
function failAll() {
  Object.keys(S.pend).forEach(id => { const p = S.pend[id]; clearTimeout(p.t); p.rej(new Error("Verbindung getrennt")); });
  S.pend = {};
}

let retryT = null, openT = null;
function connect() {
  clearTimeout(retryT); clearTimeout(openT);
  if (PJ.maToken === false) { setConn("notoken"); return; }
  const old = S.ws; S.ws = null;
  if (old) { try { old.onclose = null; old.onmessage = null; old.close(); } catch (e) {} }
  S.ready = false; failAll();
  setConn("connecting");
  let ws;
  try { ws = new WebSocket(WS_URL); } catch (e) { retry(); return; }
  S.ws = ws;
  openT = setTimeout(() => { if (ws === S.ws && !S.ready) { try { ws.close(); } catch (e) {} } }, 12000);
  ws.onmessage = ev => {
    if (ws !== S.ws) return;
    let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
    /* 1. server_info → anmelden ("addon" ersetzt der Add-on-Server durch den echten Token) */
    if (m.message_id == null && m.server_version && !m.event) {
      if ((m.schema_version || 0) >= 28) ws.send(JSON.stringify({ message_id: "auth", command: "auth", args: { token: "addon" } }));
      else onReady();
      return;
    }
    if (m.message_id === "auth") {
      if (m.error_code || !m.result) { S.authFail = true; try { ws.close(); } catch (e) {} return; }
      S.authFail = false; onReady(); return;
    }
    /* 2. Antworten (auch in Teilen) */
    if (m.message_id != null && S.pend[m.message_id]) {
      const p = S.pend[m.message_id];
      if (m.error_code) { clearTimeout(p.t); delete S.pend[m.message_id]; p.rej(new Error(m.details || ("Fehler " + m.error_code))); return; }
      if (m.partial) {   // Teil-Antwort (z. B. große Playlist): sammeln und die Wartezeit neu starten
        p.acc = (p.acc || []).concat(m.result || []);
        if (p.out) { clearTimeout(p.t); p.t = setTimeout(p.out, p.ms); }
        return;
      }
      clearTimeout(p.t); delete S.pend[m.message_id];
      p.res(p.acc ? p.acc.concat(m.result || []) : m.result);
      return;
    }
    /* 3. Ereignisse (MA schickt sie nach der Anmeldung von selbst) */
    if (m.event) onEvent(m);
  };
  ws.onclose = () => {
    if (ws !== S.ws) return;
    clearTimeout(openT); S.ready = false; S.ws = null; failAll(); retry();
  };
}
function retry() {
  S.retry++;
  const wait = S.authFail ? 30000 : [1000, 2000, 4000, 8000, 15000][Math.min(S.retry - 1, 4)];
  setConn(S.authFail ? "auth" : "offline", wait);
  clearTimeout(retryT); retryT = setTimeout(connect, wait);
}
async function onReady() {
  clearTimeout(openT);
  S.ready = true; S.ever = true; S.retry = 0;
  setConn("ok");
  await loadPlayers();
  pickPlayer();
  await loadQueue();
  loadProfiles();
}
async function loadPlayers() {
  try {
    const list = await cmd("players/all");
    S.players = {};
    (list || []).forEach(p => { if (p && p.player_id) S.players[p.player_id] = p; });
  } catch (e) { toast("Lautsprecher konnten nicht geladen werden"); }
}

/* Health-Check nach Rückkehr in den Vordergrund (iOS lässt tote Sockets offen) */
function wake() {
  if (document.hidden) return;
  if (!S.ws) { if (S.conn !== "notoken") connect(); return; }
  if (!S.ready) return;
  cmd("players/all", {}, 5000).then(list => {
    (list || []).forEach(p => { if (p && p.player_id) S.players[p.player_id] = p; });
    refreshQueue(true); itemsDirty(); renderAll();
  }).catch(() => connect());
}
document.addEventListener("visibilitychange", wake);
window.addEventListener("pageshow", wake);
window.addEventListener("online", () => { if (!S.ready) connect(); });
setInterval(() => { if (!document.hidden && S.ready) refreshQueue(true); }, 15000);

/* ---------- Ereignisse ---------- */
function onEvent(m) {
  const id = m.object_id, d = m.data;
  switch (m.event) {
    case "player_added":
    case "player_updated": {
      if (!d || !d.player_id) return;
      const old = S.players[d.player_id];
      S.players[d.player_id] = d;
      if (!S.pid) { later(() => { pickPlayer(); loadQueue(); }, 300, "pick"); return; }
      if (d.player_id === S.pid) {
        if (d.synced_to && S.players[d.synced_to]) { selectPlayer(d.synced_to, true); return; }
        if (old && old.active_source !== d.active_source) later(loadQueue, 300, "lq");
      }
      later(renderAll, 80, "ra");
      if (sheetKind === "players") later(openPlayers, 150, "pl");
      return;
    }
    case "player_removed":
      delete S.players[id];
      if (id === S.pid) { S.pid = null; pickPlayer(); loadQueue(); }
      later(renderAll, 80, "ra");
      return;
    case "queue_updated":
      if (d) S.qs[id] = d;
      if (id === (S.qid || S.pid) && d) { if (!S.qid) S.qid = id; setQueue(d); }
      return;
    case "queue_items_updated":
      if (id === (S.qid || S.pid)) itemsDirty();
      return;
    case "queue_time_updated":
      if (id === (S.qid || S.pid)) timeUpdate(d);
      return;
  }
}

/* ---------- Lautsprecher ---------- */
const pname = p => (p && (p.display_name || p.name)) || "";
const pstate = p => (p ? (p.playback_state || p.state || "idle") : "idle");
/* Warteschlangen aller Lautsprecher (player_queues/all + queue_updated) – MA meldet pausierte Boxen oft als "idle" */
S.qs = {}; S.qsAt = 0;
function loadQs(after) {
  if (!S.ready || Date.now() - S.qsAt < 8000) return;
  S.qsAt = Date.now();
  cmd("player_queues/all").then(r => { (r || []).forEach(q => { if (q && q.queue_id) S.qs[q.queue_id] = q; }); if (after) after(); }).catch(() => {});
}
function lstate(p) {
  const st = pstate(p); if (st === "playing" || st === "paused") return st;
  const q = p && S.qs[p.player_id], qs = q && q.state;
  return (qs === "playing" || qs === "paused") && q.current_item ? qs : st;
}
/** im Profil ausgeblendete Lautsprecher (Einstellungen → Persönlich → Lautsprecher) */
function hiddenPlayers() { return (S.myFav && S.myFav.prefs && S.myFav.prefs.hidePlayers) || []; }
function usable(p, all) {
  // private Player (z. B. Handy mit der Music-Assistant-App) auch zeigen – sonst fehlt das eigene Handy
  return !!p && p.available !== false && p.enabled !== false && !p.hide_in_ui &&
    !HIDE_TYPES.includes(p.type) && !p.synced_to &&
    (all || p.player_id === S.pid || !hiddenPlayers().includes(p.player_id));   // gewählter bleibt immer sichtbar
}
function playerList() { return Object.values(S.players).filter(p => usable(p)).sort((a, b) => pname(a).localeCompare(pname(b), "de")); }
function leaderOf(id) { const p = S.players[id]; return p && p.synced_to && S.players[p.synced_to] ? p.synced_to : id; }
const slug = s => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ß/g, "ss").replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
/* ---------- Licht im Takt: Aufklapper „Licht“ unten im Lautstärke-Kasten (renderLight) ----------
   Das Add-on kennt den Zustand (und spiegelt ihn in einen HA-Helfer). Aus = es wird nichts mehr gesendet. */
const ICON_LIGHT = '<path d="M9 3h6l2 6H7z"/><path d="M12 12v2M7.5 12.5l-1.5 2M16.5 12.5l1.5 2M5 20h14"/>';
S.light = { has: false, on: false, follow: [], mood: "party", st: {}, lamps: [] };   /* st: je Lautsprecher { on, mood } */
let lightHold = 0;
function lightLoad() {
  return fetch("party/light").then(r => r.ok ? r.json() : null).then(d => {
    if (!d) return;
    const was = JSON.stringify(S.light);
    const hold = Date.now() < lightHold;
    S.light = { has: !!d.has, on: hold ? S.light.on : !!d.on, follow: d.follow || [], mood: hold ? S.light.mood : (d.mood === "lounge" ? "lounge" : "party"),
      st: hold ? S.light.st : (d.states || {}), lamps: hold ? S.light.lamps : (d.lamps || []) };
    if (was !== JSON.stringify(S.light)) { renderLight(); if (sheetKind === "players") openPlayers(); }
  }).catch(() => {});
}
/** Folgt das Licht diesem Lautsprecher? (Name oder ID, wie im Add-on eingetragen) */
function lightFor(p) {
  if (!S.light.has || !p) return false;
  return S.light.follow.includes(pname(p).toLowerCase()) || S.light.follow.includes(String(p.player_id).toLowerCase());
}
/* Unter welchem Namen kennt das Add-on diesen Lautsprecher, und wie steht SEIN Licht? (jeder Lautsprecher hat einen eigenen Schalter) */
function lightKey(p) {
  const n = pname(p).toLowerCase(), i = String(p.player_id).toLowerCase();
  return S.light.follow.includes(n) ? n : S.light.follow.includes(i) ? i : "";
}
function lightSt(p) { return S.light.st[lightKey(p)] || { on: S.light.on, mood: S.light.mood }; }
/* Lautsprecher der Gruppe, denen Licht folgt (als Namen, wie das Add-on sie kennt) */
function lightKeys(p) { return p ? [...new Set([p].concat(members(p).map(id => S.players[id]).filter(Boolean)).map(lightKey).filter(Boolean))] : []; }
function lightPost(body, ok) {
  lightHold = Date.now() + 5000;
  return fetch("party/light", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .then(async r => { const d = await r.json().catch(() => ({})); if (!r.ok) throw new Error(d.msg || ""); if (ok) toast(ok); return d; })
    .catch(e => { lightHold = 0; toast(e.message || "Licht-Schalter nicht erreichbar"); lightLoad(); throw e; });
}
/* Stimmung für die ganze Gruppe: "" = aus · "party" = volles Programm · "lounge" = sanft, ohne Strobe */
function lightMood(p, mood) {
  const keys = lightKeys(p), on = !!mood;
  keys.forEach(k => { const o = S.light.st[k] || {}; S.light.st[k] = Object.assign({}, o, { on, mood: mood || o.mood || "party" }); });
  if (on) S.light.on = true;
  renderLight();
  keys.reduce((q, k) => q.then(() => lightPost(Object.assign({ on, player: k }, mood ? { mood } : {}))), Promise.resolve())
    .then(() => toast(!on ? "Licht im Takt: aus – es wird nichts mehr gesendet" : mood === "lounge" ? "Licht im Takt: Lounge – sanft, ohne Strobe" : "Licht im Takt: Party")).catch(() => {});
}
/*
 * Lernkarte: Das Licht-Menü
 * Unten im Lautstärke-Kasten sitzt neben „Gruppe“ der Aufklapper „Licht“. Darin: die Stimmung (Aus/Party/Lounge), jede Lampe
 * dieses Lautsprechers mit eigenem Schalter und die Lampen, die gerade einem ANDEREN Lautsprecher folgen – „Holen“ ordnet sie
 * diesem hier zu. Gezeichnet wird nur, wenn sich wirklich etwas geändert hat (lgtKey), sonst verschluckt das Neuzeichnen Tipper.
 */
let lgtKey = "";
function renderLight() {
  const p = S.players[S.pid], btn = $("#vLgt"), box = $("#vLam");
  if (!btn || !box) return;
  const show = !!(p && S.light.has && (S.light.follow.length || S.light.lamps.length) && !document.body.classList.contains("co"));
  btn.hidden = !show; if (!show) { box.hidden = true; lgtKey = ""; return; }
  const keys = lightKeys(p), st = keys.length ? lightSt([p].concat(members(p).map(id => S.players[id])).find(x => x && lightKey(x))) : { on: false }, on = !!(keys.length && st.on);
  const mine = S.light.lamps.filter(l => keys.includes(l.player)), other = S.light.lamps.filter(l => !keys.includes(l.player) && !l.fix);
  const label = !keys.length || !on ? "Licht" : st.mood === "lounge" ? "Lounge" : "Party";
  const key = JSON.stringify([S.pid, S.lgtOpen, label, on, st.mood, st.warn, mine, other, S.lgtBusy]);
  if (key === lgtKey) return; lgtKey = key;
  btn.className = "vg tap lgt" + (on ? " on" : "") + (on ? (st.mood === "lounge" ? " lng" : " pty") : "") + (S.lgtOpen ? " open" : "");
  btn.innerHTML = '<svg viewBox="0 0 24 24">' + ICON_LIGHT + "</svg><span class=\"lt\">" + (st.warn && on ? "⚠ " : "") + label + '</span><span class="vgc">' + ICON.chev + "</span>";
  btn.setAttribute("aria-expanded", S.lgtOpen ? "true" : "false");
  box.hidden = !S.lgtOpen; if (!S.lgtOpen) return;
  const seg = (v, t) => '<button type="button" data-m="' + v + '" class="' + ((v ? on && st.mood === v : !on) ? "on" : "") + '">' + t + "</button>";
  const top = box.scrollTop;
  box.innerHTML = (keys.length ? '<div class="lseg">' + seg("", "Aus") + seg("party", "Party") + seg("lounge", "Lounge") + "</div>" : "") +
    (st.warn && on ? '<div class="lnote">⚠ ' + esc(st.warn) + "</div>" : "") +
    (mine.length ? mine.map(l => '<button type="button" class="lrow2' + (l.on ? " on" : "") + '" data-l="' + esc(l.nr) + '" role="switch" aria-checked="' + (l.on ? "true" : "false") + '"><span>' + esc(l.name) + '</span><i class="sw"></i></button>').join("")
      : keys.length ? "" : '<div class="lnote">Diesem Lautsprecher folgt noch keine Lampe.</div>') +
    (other.length ? '<div class="lhd">Folgen einem anderen Lautsprecher</div>' + other.map(l => '<div class="lrow2 far"><span>' + esc(l.name) + "<small>" + esc(lightWho(l.player)) + '</small></span><button type="button" class="lget" data-g="' + esc(l.nr) + '"' + (S.lgtBusy === String(l.nr) ? " disabled" : "") + ">" + (S.lgtBusy === String(l.nr) ? "…" : "Holen") + "</button></div>").join("") : "") +
    '<div class="lfoot">' + (on && st.mood !== "lounge" ? '<button type="button" data-x="drop">⚡ Strobe testen</button>' : "") + '<a href="licht.html">⚙ Zu den Lichteinstellungen</a></div>';
  box.scrollTop = top;
}
function lightWho(k) { const p = Object.values(S.players).find(x => pname(x).toLowerCase() === k || String(x.player_id).toLowerCase() === k); return p ? pname(p) : k || "keinem"; }
$("#vLgt").onclick = () => { S.lgtOpen = !S.lgtOpen; if (S.lgtOpen) { S.memOpen = false; lightLoad(); } renderVol(); };
$("#vLam").onclick = ev => {
  const p = S.players[S.pid], b = ev.target.closest("button"); if (!b || !p) return;
  if (b.dataset.m != null) return lightMood(p, b.dataset.m);
  if (b.dataset.x) return lightDropTest();
  if (b.dataset.l != null) {
    const l = S.light.lamps.find(x => String(x.nr) === b.dataset.l); if (!l) return;
    l.on = !l.on; renderLight(); lightPost({ lamp: l.nr, on: l.on }).catch(() => {});
  } else if (b.dataset.g != null) {
    const l = S.light.lamps.find(x => String(x.nr) === b.dataset.g); if (!l || S.lgtBusy) return;
    S.lgtBusy = b.dataset.g; renderLight();
    lightPost({ lamp: l.nr, to: p.player_id }, l.name + " → " + pname(p)).catch(() => {}).then(() => { S.lgtBusy = ""; lightHold = 0; lightLoad(); renderLight(); });
  }
};
/* Tipp daneben klappt beide Menüs wieder zu */
document.addEventListener("click", ev => {
  if ((S.lgtOpen || S.memOpen) && !(ev.composedPath ? ev.composedPath() : [ev.target]).some(x => x && x.id === "volBox")) { S.lgtOpen = S.memOpen = false; memKey = ""; renderVol(); }
});
function lightDropTest() {
  fetch("party/light", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ drop: true }) })
    .then(r => r.json()).then(d => toast("Drop-Test: " + ((d && d.msg) || "nicht möglich"))).catch(() => toast("Drop-Test nicht möglich"));
}
lightLoad(); setInterval(() => { if (document.visibilityState === "visible") lightLoad(); }, 8000);

/*
 * Licht-Geräte (Typ "visualizer": WLED-/DMX-Licht) hängen in der Gruppe eines Lautsprechers, sind aber keine
 * Lautsprecher: Sie haben keine Lautstärke. Rechnet man sie in die Gruppen-Lautstärke ein (als 0), springt der
 * echte Lautsprecher beim Regeln viel zu weit nach oben. Darum zählen sie hier nirgends als Gruppenmitglied.
 */
const isLight = id => { const x = S.players[id]; return !!x && x.type === "visualizer"; };
/** Echte Lautsprecher einer Gruppe außer dem Anführer selbst (ohne Licht-Geräte) */
function members(p) { return ((p && p.group_members) || []).filter(x => x !== p.player_id && !isLight(x)); }
function groupInfo(p) {
  if (!p) return { isGroup: false, n: 1 };
  const all = (p.group_members || []).filter(x => x !== p.player_id), others = all.filter(x => !isLight(x));
  const isGroup = others.length > 0 || p.type === "group";
  return { isGroup, n: p.type === "group" ? others.length : others.length + 1, lights: all.length - others.length };
}
/** Angezeigte Lautstärke: Gruppe = MA-Wert; hängt ein Licht dran, selbst über die echten Lautsprecher mitteln */
function shownVol(p) {
  const g = groupInfo(p);
  if (!g.isGroup) return p.volume_level;
  if (!g.lights) return p.group_volume != null ? p.group_volume : p.volume_level;
  const v = [p.player_id].concat(members(p)).map(id => S.players[id] && S.players[id].volume_level).filter(x => x != null);
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : p.volume_level;
}
/* Reihenfolge: eigene Wahl (localStorage) → PJ.player → spielender → erster */
function pickPlayer() {
  const list = playerList(), ok = id => !!id && list.some(p => p.player_id === id);
  let pick = null;
  for (const c of [S.pid, ls.get(LS_PLAYER)]) { if (c && ok(leaderOf(c))) { pick = leaderOf(c); break; } }
  if (!pick && PJ.player) {
    const w = String(PJ.player).trim().toLowerCase(), ws = slug(w.replace(/^media_player\./, ""));
    const m = list.find(p => p.player_id.toLowerCase() === w || pname(p).toLowerCase() === w || slug(pname(p)) === ws);
    if (m) pick = m.player_id;
  }
  if (!pick) { const pl = list.find(p => pstate(p) === "playing"); pick = pl ? pl.player_id : (list[0] ? list[0].player_id : null); }
  S.pid = pick;
  renderAll();
}
function selectPlayer(id, auto) {
  if (!id || id === S.pid) return;
  S.pid = id; if (!auto) ls.set(LS_PLAYER, id);
  S.q = null; S.qid = null; S.items = []; S.itemsOk = false; S.vHold = 0; S.ppHold = 0;
  renderAll(); renderItems(); loadQueue();
}

/* ---------- Warteschlange (Kopf) ---------- */
async function loadQueue() {
  const pid = S.pid;
  if (!S.ready || !pid) { S.q = null; S.qid = null; renderAll(); return; }
  let q = null;
  try { q = await cmd("player_queues/get_active_queue", { player_id: pid }); } catch (e) {}
  if (!q) { try { q = await cmd("player_queues/get", { queue_id: pid }); } catch (e) {} }
  if (pid !== S.pid) return;
  S.qid = (q && q.queue_id) || pid;
  S.q = null; setQueue(q);
}
async function refreshQueue(force) {
  if (!S.ready || !S.qid) return;
  if (!force && Date.now() - S.lastRq < 5000) return;
  S.lastRq = Date.now();
  const qid = S.qid;
  try { const q = await cmd("player_queues/get", { queue_id: qid }); if (q && qid === S.qid) setQueue(q); } catch (e) {}
}
function setQueue(q) {
  const prev = S.q;
  S.q = q || null;
  // Musik läuft wieder aus der Warteschlange → TV-Modus vorbei (kurze Schonfrist nach dem Umschalten)
  if (q && q.state === "playing" && q.current_item && S.pid && tvFlagAt(S.pid) && Date.now() - tvFlagAt(S.pid) > 15000) setTvFlag(S.pid, false);
  if (q && Date.now() > S.seekHold) {
    let t = +q.elapsed_time || 0;
    const skew = Date.now() / 1000 - (+q.elapsed_time_last_updated || 0);
    if (q.state === "playing" && skew > 0 && skew < 15) t += skew * (q.playback_speed || 1);
    S.tBase = t; S.tAt = performance.now();
  }
  const ci = q && q.current_item ? q.current_item.queue_item_id : "";
  const pci = prev && prev.current_item ? prev.current_item.queue_item_id : "";
  if (!prev || !q || ci !== pci || prev.items !== q.items || prev.current_index !== q.current_index) itemsDirty();
  if (ci !== pci) { skipFx(false); S.ppHold = 0; later(fitMarks, 200, "fitm"); }
  renderAll();
}
function curDur() { const n = nowInfo(); return n ? n.dur : 0; }
function elapsed() {
  { const tv = tvPos(); if (tv) return tv.t; }
  const q = S.q; if (!q) return 0;
  let t = S.tBase;
  if (q.state === "playing" && S.ready) t += (performance.now() - S.tAt) / 1000 * (q.playback_speed || 1);
  const d = curDur(); return d ? clamp(t, 0, d) : Math.max(0, t);
}
/* TV-Modus: Position/Länge meldet die TV-App auf der Box (party/tvnow → pos, dur) */
function tvPos() {
  const t = S.tv; if (!t || t.pos == null || !isTvSource(S.players[S.pid])) return null;
  let x = t.pos + (t.pstate === "playing" ? (Date.now() - S.tvAt) / 1000 : 0);
  if (t.dur) x = Math.min(x, t.dur);
  return { t: Math.max(0, x), d: t.dur || 0 };
}
/* queue_time_updated ist nicht immer plausibel → nur kleine Abweichungen übernehmen, sonst frisch holen */
function timeUpdate(v) {
  if (typeof v !== "number" || !S.q || Date.now() < S.seekHold) return;
  if (Math.abs(v - elapsed()) < 4) { S.tBase = v; S.tAt = performance.now(); }
  else refreshQueue(false);
}
function isPlaying() {
  if (Date.now() < S.ppHold) return S.ppWant;
  if (tvPos()) return S.tv.pstate === "playing";   // TV-Modus: Zustand der TV-Box
  return ((S.q && S.q.state) || pstate(S.players[S.pid])) === "playing";
}
/* TV-Ton (z. B. Soundbar am Fernseher): Sender, Sendung bzw. App vom Add-on (/party/tvnow) statt alter Warteschlange */
/*
 * Lernkarte: TV-Ton merken
 * Music Assistant meldet den TV-Eingang der Sonos nicht immer (Box spielt TV, MA sagt "idle").
 * Darum merkt sich die Jukebox selbst, wenn sie auf TV-Ton umgeschaltet hat (pro Box, 12 Stunden).
 * Startet danach wieder Musik aus der Warteschlange, ist der TV-Modus vorbei.
 */
function tvFlagAt(pid) { try { return +localStorage.getItem("pj_tv_" + pid) || 0; } catch (e) { return 0; } }
function setTvFlag(pid, on) { try { if (on) localStorage.setItem("pj_tv_" + pid, String(Date.now())); else localStorage.removeItem("pj_tv_" + pid); } catch (e) {} }
/* Läuft wirklich Musik? MA meldet bei TV-Eingang manchmal "playing" ohne Titel und mit leerer Warteschlange */
function musicPlaying(p) {
  return pstate(p) === "playing" && !!(p.current_media && (p.current_media.title || p.current_media.uri));
}
function isTvSource(p) {
  const cm = p && p.current_media;
  if (!p) return false;
  if (p.active_source === "tv" || (cm && (cm.source_id === "tv" || cm.uri === "homeTheater-input"))) return true;
  if (musicPlaying(p)) return false;
  const st = S.sonosTv[p.player_id];
  if (st && Date.now() - st.at < 20000) return st.tv;   // die Sonos selbst gefragt (genauer als das Merken)
  const t = tvFlagAt(p.player_id);
  return !!t && Date.now() - t < 12 * 3600e3;
}
/* Sonos mit TV-Eingang direkt fragen (über das Add-on), solange MA "nichts läuft" meldet */
S.sonosTv = {};
function sonosIp(p) { const d = p && p.device_info; return d && (d.ip_address || (d.identifiers && d.identifiers.ip_address)) || ""; }
function hasTvIn(p) { return !!(p && Array.isArray(p.source_list) && p.source_list.some(s => s && !s.passive && (s.id === "tv" || String(s.name).toLowerCase() === "tv"))); }
/* Box mit TV-Eingang: der gewählte Lautsprecher oder eine Box aus seiner Gruppe */
const ICON_TV = '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/>', ICON_NOTE = '<path d="M9 18V5l11-2v13"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>';
function tvBoxOf(p) {
  if (!p) return null;
  const ids = [p.player_id].concat(members(p));
  for (const id of ids) if (hasTvIn(S.players[id])) return S.players[id];
  return null;
}
function sonosTvPoll() {
  if (document.hidden) return;
  const sel = tvBoxOf(S.players[S.pid]);
  Object.values(S.players).forEach(p => {
    if (!p || !hasTvIn(p) || p.synced_to || musicPlaying(p)) return;
    if (p !== sel && sheetKind !== "players" && (S.tvPollN || 0) % 3) return;   // fremde Boxen seltener, außer die Liste ist offen
    const ip = sonosIp(p); if (!ip) return;
    fetch("party/sonostv?ip=" + encodeURIComponent(ip), { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(j => {
      if (!j || j.tv == null) return;
      const old = S.sonosTv[p.player_id];
      S.sonosTv[p.player_id] = { tv: !!j.tv, at: Date.now() };
      if (!j.tv && tvFlagAt(p.player_id)) setTvFlag(p.player_id, false);
      if (!old || old.tv !== !!j.tv) { later(renderAll, 50, "ra"); if (sheetKind === "players") later(openPlayers, 120, "pl"); }
    }).catch(() => {});
  });
  S.tvPollN = (S.tvPollN || 0) + 1;
}
setInterval(sonosTvPoll, 5000);
setTimeout(sonosTvPoll, 1500); setTimeout(sonosTvPoll, 3000);   // beim Öffnen gleich nachsehen, nicht erst nach 5 s
S.tv = null; S.tvAt = 0; S.tvBusy = false;
function tvFetch() {
  if (S.tvBusy || Date.now() - S.tvAt < 10000) return;
  S.tvBusy = true;
  fetch("party/tvnow", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null).then(j => {
    S.tvBusy = false; S.tvAt = Date.now();
    const k = JSON.stringify(j || {});
    if (k !== JSON.stringify(S.tv || {})) { S.tv = j && Object.keys(j).length ? j : null; renderNow(); }
  });
}
setInterval(() => { const p = S.players[S.pid]; if (isTvSource(p) && !document.hidden) tvFetch(); }, 3000);
function nowInfo() {
  const q = S.q, ci = q && q.current_item, mi = ci && ci.media_item, p = S.players[S.pid];
  if (isTvSource(p)) {
    tvFetch();
    const t = S.tv;
    if (t) return { title: t.title || t.app || "TV", artist: [t.sub && t.sub !== t.title ? t.sub : "", t.app && t.app !== t.title && t.app !== t.sub ? t.app : "", "TV-Ton"].filter(Boolean).join(" · "),
      img: t.art || t.logo || t.img || "", small: t.art || t.logo || t.img || "", dur: t.dur || 0, pos: t.pos, key: "tv|" + t.title, tv: true, logo: !t.art && !!t.logo, dark: !t.art && !!t.dark };
    return { title: "TV-Ton", artist: pname(p), img: "", small: "", dur: 0, key: "tv", tv: true };
  }
  if (ci) {
    /* Radio: laufender Song aus den Stream-Daten (Titel, Interpret, Cover), Sender darunter */
    const sd = ci.streamdetails, sm = sd && sd.stream_metadata;
    if ((mi && mi.media_type === "radio") || (sd && sd.media_type === "radio")) {
      let t = sm && sm.title, a = sm && sm.artist;
      if (!t && sd && sd.stream_title) { const m = String(sd.stream_title).split(" - "); if (m.length > 1) { a = m.shift(); t = m.join(" - "); } else t = sd.stream_title; }
      const station = (mi && mi.name) || ci.name || "";
      const cov = (sm && sm.image_url) || "";
      if (t) return { title: t, artist: [a, station].filter(Boolean).join(" · "), img: cov || imgUrl(ci, 600), small: cov || imgUrl(ci, 120),
        dur: 0, key: ci.queue_item_id + "|" + t, radio: true };
      return { title: station, artist: "Radio", img: imgUrl(ci, 600), small: imgUrl(ci, 120), dur: 0, key: ci.queue_item_id, radio: true };
    }
    return { title: (mi && mi.name) || ci.name || "", artist: artistsOf(mi) || (mi && ((mi.podcast && mi.podcast.name) || (mi.audiobook && mi.audiobook.name))) || "", img: imgUrl(ci, 600), small: imgUrl(ci, 120),
      dur: +ci.duration || +(mi && mi.duration) || 0, key: ci.queue_item_id };
  }
  const cm = p && p.current_media;
  if (cm && (cm.title || cm.uri)) { const u = maImg(cm.image_url);
    return { title: cm.title || cm.uri, artist: cm.artist || cm.album || "", img: u, small: u, dur: +cm.duration || 0, key: cm.uri }; }
  return null;
}

/* ---------- Anzeige ---------- */
function renderAll() { renderPlayer(); renderNow(); renderVol(); renderBadge(); renderMini(); }

function renderPlayer() {
  const p = S.players[S.pid];
  const btn = $("#plBtn");
  if (!S.ready && !S.ever) { setText($("#plName"), "Lautsprecher …"); return; }
  if (!p) { setText($("#plName"), "Lautsprecher wählen"); btn.classList.add("warn"); return; }
  setText($("#plName"), pname(p) + (usable(p) ? "" : " · offline"));
  btn.classList.toggle("warn", !usable(p));
}

let coverUrl = null;
function setCover(url) {
  if (url === coverUrl) return; coverUrl = url;
  const img = $("#coverImg"), box = $("#cover"), glow = $("#glow");
  box.classList.remove("ok");
  if (!url) { img.removeAttribute("src"); glow.style.backgroundImage = ""; return; }
  img.onload = () => { if (coverUrl !== url) return; box.classList.add("ok"); glow.style.backgroundImage = 'url("' + url.replace(/"/g, "%22") + '")'; };
  img.onerror = () => { if (coverUrl === url) { box.classList.remove("ok"); glow.style.backgroundImage = ""; } };
  img.src = url;
}
let skipT = null;
function skipFx(on) {
  if (on === undefined) on = true;
  $("#cover").classList.toggle("skip", on); clearTimeout(skipT);
  if (on) skipT = setTimeout(() => $("#cover").classList.remove("skip"), 6000);
}
function renderNow() {
  const n = nowInfo(), q = S.q;
  setText($("#npTitle"), n ? n.title : _t(S.pid ? "Gerade läuft nichts" : (S.ready ? "Kein Lautsprecher gefunden" : "")));
  setText($("#npArtist"), n ? n.artist : _t(S.pid ? "Über die Suche Musik auswählen" : ""));
  setCover(n ? n.img : "");
  $("#cover").classList.toggle("tvlogo", !!(n && n.logo));
  $("#cover").classList.toggle("tvdark", !!(n && n.logo && n.dark));
  const pl = isPlaying();
  $("#bPp").classList.toggle("playing", pl);
  $("#bPp").setAttribute("aria-label", pl ? "Pause" : "Abspielen");
  $("#bSh").classList.toggle("on", !!(q && q.shuffle_enabled));
  const rp = (q && q.repeat_mode) || "off";
  $("#bRp").classList.toggle("on", rp === "all" || rp === "one");
  $("#bRp").classList.toggle("one", rp === "one");
  $("#seek").classList.toggle("off", !(n && n.dur));
  tick();
}
function renderVol() {
  const p = S.players[S.pid], box = $("#volBox");
  if (!p) { box.classList.add("off"); setText($("#vVal"), "–"); setText($("#vGrp"), ""); volSl.set(0); return; }
  const g = groupInfo(p);
  const v = shownVol(p);
  const vg = $("#vGrp"), tvb = document.body.classList.contains("co") ? null : tvBoxOf(p), more = v != null && (g.isGroup || !!tvb);   // aufklappbar: Gruppe oder Box mit TV-Eingang
  renderLight();
  if (v == null) setText(vg, "Lautstärke nicht regelbar");
  else if (more) { const t = (g.isGroup ? "Gruppe · " + g.n : "Ton") + (tvb ? (isTvSource(tvb) ? " · TV" : " · Musik") : g.isGroup ? " Lautsprecher" : ""); if (vg.dataset.t !== t) { vg.dataset.t = t; vg.innerHTML = "<span>" + esc(t) + '</span><span class="vgc">' + ICON.chev + "</span>"; } }
  else setText(vg, "");
  if (!more) vg.dataset.t = "";
  vg.classList.toggle("open", !!S.memOpen);
  $("#vGrp").classList.toggle("tap", more);
  renderMembers(p, g, tvb);
  box.classList.toggle("off", v == null);
  if (v == null) { setText($("#vVal"), "–"); return; }
  if (!volSl.active && Date.now() > S.vHold) { volSl.set(v / 100); setText($("#vVal"), Math.round(v)); }
}
/* Gruppe aufklappen: jede Box einzeln regeln */
const memSl = {}, memPend = {}, memHold = {};
let memKey = "";
$("#vGrp").onclick = () => {
  const p = S.players[S.pid]; if (!p || !(groupInfo(p).isGroup || tvBoxOf(p))) return;
  S.memOpen = !S.memOpen; if (S.memOpen) S.lgtOpen = false; memKey = ""; renderVol();
};
function memSend(id) {
  const v = memPend[id]; if (v == null) return; memPend[id] = null;
  cmd("players/cmd/volume_set", { player_id: id, volume_level: Math.round(v) }).catch(e => toast("Music Assistant: " + errText(e)));
}
function renderMembers(p, g, tvb) {
  const box = $("#vMem");
  const ids = g.isGroup ? [p.player_id].concat(members(p)) : [];
  const open = S.memOpen && (ids.length > 1 || !!tvb), tvOn = !!(tvb && isTvSource(tvb));
  box.hidden = !open; $("#vGrp").setAttribute("aria-expanded", open ? "true" : "false");
  if (!open) { memKey = ""; return; }
  const key = ids.join("|") + (tvb ? "#" + tvb.player_id + tvOn : "");
  if (key !== memKey) {
    memKey = key;
    /* Box mit TV-Eingang (z. B. Sonos Beam): Musik oder Ton vom Fernseher */
    box.innerHTML = (tvb ? '<div class="lseg tvseg"><button type="button" class="' + (tvOn ? "" : "on") + '" data-tv="0"><svg viewBox="0 0 24 24">' + ICON_NOTE + '</svg>Musik</button><button type="button" class="' + (tvOn ? "on" : "") + '" data-tv="1"><svg viewBox="0 0 24 24">' + ICON_TV + "</svg>Fernseher</button></div>" : "") +
      ids.map(id => '<div class="vm" data-id="' + esc(id) + '"><span class="vmn">' + esc(pname(S.players[id]) || id) +
      '</span><div class="sl vms"><div class="tr"><div class="fill"></div></div><div class="knob"></div></div><b class="vmv">–</b>' + '</div>').join("");
    box.querySelectorAll("[data-tv]").forEach(b => { b.onclick = async () => {
      if (b.classList.contains("on") || !window.PJtv || !tvb) return;
      box.querySelectorAll("[data-tv]").forEach(x => { x.classList.toggle("on", x === b); x.disabled = true; });
      await PJtv.toggle(tvb.player_id); memKey = ""; later(renderVol, 300, "tvseg");
    }; });
    box.querySelectorAll(".vm").forEach(row => {
      const id = row.dataset.id, val = row.querySelector(".vmv");
      memSl[id] = slider(row.querySelector(".sl"), {
        input: f => { setText(val, Math.round(f * 100)); memPend[id] = f * 100; memHold[id] = Date.now() + 2500;
          later(() => memSend(id), 200, "mv" + id); },
        commit: f => { memPend[id] = f * 100; memHold[id] = Date.now() + 2500; memSend(id); },
        cancel: () => { memHold[id] = Date.now() + 2500; }
      });
    });
  }
  box.querySelectorAll(".vm").forEach(row => {
    const id = row.dataset.id, m = S.players[id], sl = memSl[id];
    const v = m ? m.volume_level : null;
    row.querySelector(".sl").classList.toggle("off", v == null);
    if (v == null) { setText(row.querySelector(".vmv"), "–"); return; }
    if (sl && !sl.active && Date.now() > (memHold[id] || 0)) { sl.set(v / 100); setText(row.querySelector(".vmv"), Math.round(v)); }
  });
}
function renderBadge() {
  const q = S.q, b = $("#qBadge");
  const n = q && typeof q.items === "number" ? Math.max(0, q.items - ((q.current_index == null ? -1 : q.current_index) + 1)) : 0;
  b.hidden = !n; setText(b, n > 99 ? "99+" : n);
  // "Liste leeren"-Knopf (enthält auch TV-Ton) auch bei leerer Warteschlange zeigen, wenn die Box einen TV-Eingang hat
}
let miniUrl = null;
function renderMini() {
  const n = nowInfo(), mini = $("#mini");
  mini.classList.toggle("empty", !n);
  if (!n) return;
  setText($("#miniT"), n.title); setText($("#miniA"), n.artist);
  if (n.small !== miniUrl) { miniUrl = n.small; const im = $("#miniImg"); if (n.small) im.src = n.small; else im.removeAttribute("src"); }
  $("#miniPp").classList.toggle("playing", isPlaying());
  { const lg = document.querySelector(".brand .logo"); if (lg) lg.classList.toggle("live", isPlaying()); }
}
function tick() {
  if (document.hidden) return;
  const n = nowInfo(), d = n ? n.dur : 0, t = elapsed();
  if (!seekSl.active) { setText($("#tCur"), n ? fmt(t) : "0:00"); seekSl.set(d ? t / d : 0); }
  /* TV-Modus: Restzeit statt Gesamtlänge; ohne Meldung der TV-App Balken ausblenden */
  setText($("#tDur"), d ? (n.tv ? "-" + fmt(Math.max(0, d - t)) : fmt(d)) : (n && !n.tv ? "Live" : ""));
  { const pg = document.querySelector("#v-now .prog"); if (pg) { pg.classList.toggle("tvm", !!(n && n.tv && n.pos == null)); pg.classList.toggle("tvl", !!(n && n.tv)); pg.classList.toggle("nodur", !!(n && n.tv && !d)); } }
  { const vn = $("#v-now"); if (vn) { vn.classList.toggle("tvmode", !!(n && n.tv)); vn.classList.toggle("tvseek", !!(n && n.tv && n.pos != null)); } }
  $("#mini").style.setProperty("--f", d ? (t / d).toFixed(4) : 0);
}
setInterval(tick, 500);

/* ---------- Regler (Pointer-Events, Antippen springt) ---------- */
function slider(el, o) {
  const api = { active: false, set(f) { el.style.setProperty("--f", clamp(f, 0, 1).toFixed(4)); } };
  const frac = x => { const r = el.getBoundingClientRect(); return r.width ? clamp((x - r.left) / r.width, 0, 1) : 0; };
  el.addEventListener("pointerdown", e => {
    if (el.classList.contains("off")) return;
    api.active = true; el.classList.add("drag");
    try { el.setPointerCapture(e.pointerId); } catch (x) {}
    const f = frac(e.clientX); api.set(f); o.input && o.input(f);
  });
  el.addEventListener("pointermove", e => { if (!api.active) return; const f = frac(e.clientX); api.set(f); o.input && o.input(f); });
  const end = (e, ok) => {
    if (!api.active) return;
    api.active = false; el.classList.remove("drag");
    const f = frac(e.clientX); if (ok) { api.set(f); o.commit && o.commit(f); } else if (o.cancel) o.cancel();
  };
  el.addEventListener("pointerup", e => end(e, true));
  el.addEventListener("pointercancel", e => end(e, false));
  return api;
}
const seekSl = slider($("#seek"), {
  input: f => { { const tv = tvPos(); if (tv) { if (tv.d) setText($("#tCur"), fmt(f * tv.d)); return; } } const d = curDur(); if (d) setText($("#tCur"), fmt(f * d)); },
  commit: f => {
    { const tv = tvPos(); if (tv) {   // TV-Ton: Spulen an der Box (die TV-App führt es aus)
      if (!tv.d) { tick(); return; }
      const pos = Math.round(f * tv.d); S.tv.pos = pos; S.tvAt = Date.now();
      fetch("party/tvctl", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ a: "seek", pos }) })
        .then(r => { if (!r.ok) toast("TV-Box nicht erreichbar"); }).catch(() => toast("TV-Box nicht erreichbar"));
      tick(); return; } }
    const d = curDur(); if (!d || !S.qid) return;
    const pos = Math.round(f * d);
    S.tBase = pos; S.tAt = performance.now(); S.seekHold = Date.now() + 2000;
    qc("seek", { position: pos });
  },
  cancel: () => tick()
});

/* Lautstärke: gedrosselt (~200 ms), Anzeige ruht während/kurz nach dem Ziehen */
let vPending = null, vTimer = null, vLast = 0;
function volFlush() {
  vTimer = null; if (vPending == null || !S.pid) return;
  const v = vPending; vPending = null; vLast = Date.now();
  const p = S.players[S.pid], g = groupInfo(p);
  if (g.isGroup && g.lights) {
    // Gruppe mit Licht-Gerät: nicht MAs Gruppen-Lautstärke nehmen (rechnet das Licht als 0 mit), sondern jeden
    // echten Lautsprecher um denselben Betrag verschieben
    const d = v - shownVol(p);
    [p.player_id].concat(members(p)).forEach(id => { const x = S.players[id];
      if (x && x.volume_level != null) cmd("players/cmd/volume_set", { player_id: id, volume_level: clamp(Math.round(x.volume_level + d), 0, 100) }).catch(() => {}); });
    return;
  }
  cmd(g.isGroup ? "players/cmd/group_volume" : "players/cmd/volume_set", { player_id: S.pid, volume_level: v })
    .catch(e => toast("Lautstärke: " + errText(e)));
}
function volSet(v) {
  v = clamp(Math.round(v), 0, 100);
  volSl.set(v / 100); setText($("#vVal"), v);
  S.vHold = Date.now() + 2500; vPending = v;
  if (!vTimer) vTimer = setTimeout(volFlush, Math.max(0, 200 - (Date.now() - vLast)));
}
const volSl = slider($("#vol"), {
  input: f => volSet(f * 100),
  commit: f => { volSet(f * 100); S.vHold = Date.now() + 2500; },
  cancel: () => { S.vHold = Date.now() + 2500; }
});
function volStep(d) { const cur = parseInt($("#vVal").textContent, 10); if (isNaN(cur)) return; volSet(cur + d); }
$("#vDn").onclick = () => volStep(-3);
$("#vUp").onclick = () => volStep(3);

/* ---------- Steuerung ---------- */
function qc(c, args) {
  // Queue noch nicht geladen (z. B. direkt nach dem Verbinden) → Player-ID als Queue-ID nehmen, Queue nachladen
  const qid = S.qid || S.pid;
  if (!qid) { toast("Erst einen Lautsprecher wählen"); return Promise.resolve(false); }
  if (!S.qid) later(loadQueue, 50, "lq");
  return cmd("player_queues/" + c, Object.assign({ queue_id: qid }, args || {}))
    .then(() => true, e => { toast("Music Assistant: " + errText(e)); return false; });
}
function togglePlay() {
  if (tvPos()) {   // TV-Modus: Film/Sendung an der Box anhalten bzw. weiter (nicht die Musik starten)
    const t = S.tv, x = tvPos();
    t.pos = x.t; S.tvAt = Date.now(); t.pstate = t.pstate === "playing" ? "paused" : "playing";
    renderNow(); renderMini();
    fetch("party/tvctl", { method: "POST" }).then(r => { if (!r.ok) toast("TV-Box nicht erreichbar"); }).catch(() => toast("TV-Box nicht erreichbar"));
    return;
  }
  S.ppWant = !isPlaying(); S.ppHold = Date.now() + 2500; renderNow(); renderMini();
  qc("play_pause").then(ok => { if (!ok) { S.ppHold = 0; renderNow(); renderMini(); } });
}
$("#bPp").onclick = togglePlay;
/* TV-Modus: Zurück/Weiter = 10 s zurück / 30 s vor (geht auch, wenn die App keine Länge meldet, z. B. Prime Video) */
function tvJump(sec) {
  const tv = tvPos(); if (!tv) return false;
  let pos = Math.max(0, tv.t + sec); if (tv.d) pos = Math.min(pos, tv.d - 1);
  S.tv.pos = pos; S.tvAt = Date.now(); tick();
  fetch("party/tvctl", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ a: "seek", pos }) })
    .then(r => { if (!r.ok) toast("TV-Box nicht erreichbar"); }).catch(() => toast("TV-Box nicht erreichbar"));
  return true;
}
/* Radio: Weiter/Zurück = nächster/voriger Lieblingssender (alphabetisch, im Kreis) */
function radioJump(dir) {
  const ci = S.q && S.q.current_item, mi = ci && ci.media_item;
  if (!mi || mi.media_type !== "radio") return false;
  cmd("music/radios/library_items", { favorite: true, limit: 100, order_by: "sort_name" }).then(r => {
    const f = (r || []).filter(x => x && x.uri);
    if (!f.length) return qc(dir > 0 ? "next" : "previous");
    let i = f.findIndex(x => x.uri === mi.uri);
    if (i < 0) i = f.findIndex(x => (x.name || "").toLowerCase() === (mi.name || "").toLowerCase());
    const n = f[((i < 0 ? (dir > 0 ? -1 : 0) : i) + dir + f.length) % f.length];
    toast("📻 " + n.name);
    return cmdP("player_queues/play_media", { queue_id: S.qid || S.pid, media: n.uri, option: "replace" });
  }).catch(e => toast("Nicht möglich: " + errText(e)));
  return true;
}
$("#bNext").onclick = () => { if (tvJump(30) || radioJump(1)) return; skipFx(); qc("next").then(ok => { if (!ok) skipFx(false); }); };
$("#bPrev").onclick = () => { if (tvJump(-10) || radioJump(-1)) return; skipFx(); qc("previous").then(ok => { if (!ok) skipFx(false); }); };
$("#bSh").onclick = () => {
  const q = S.q; if (!q) return;
  const on = !q.shuffle_enabled; q.shuffle_enabled = on; renderNow();
  qc("shuffle", { shuffle_enabled: on }).then(ok => { if (ok) toast(on ? "Zufall an" : "Zufall aus"); else { q.shuffle_enabled = !on; renderNow(); } });
};
$("#bRp").onclick = () => {
  const q = S.q; if (!q) return;
  const cur = q.repeat_mode || "off", nx = cur === "off" ? "all" : cur === "all" ? "one" : "off";
  q.repeat_mode = nx; renderNow();
  qc("repeat", { repeat_mode: nx }).then(ok => {
    if (ok) toast(nx === "all" ? "Wiederholen: alle" : nx === "one" ? "Wiederholen: dieser Titel" : "Wiederholen aus");
    else { q.repeat_mode = cur; renderNow(); }
  });
};
$("#mini").onclick = e => { if (e.target.closest("#miniPp")) { togglePlay(); return; } showTab("now"); };

/* ---------- Ansichten ---------- */
/*
 * Ansichten: Start · Suche · Warteschlange (untere Leiste).
 * „now“ ist der aufgeklappte Player – er legt sich über alles (Mini-Leiste antippen) und klappt wieder zu.
 * Start nutzt die Ansicht der Suche (gleiche Listen, Öffnen, Abspiel-Menü) – ohne Suchfeld.
 */
function showTab(t) {
  if (t === "now") { openPlayer(); return; }
  S.qFromPlayer = false;
  if (t !== S.tab) S.prevTab = S.tab;   // für den Zurück-Knopf in der Warteschlange
  if (S.playerOpen) closePlayer(true);
  const wasHome = S.favMode;
  S.tab = t; document.body.dataset.tab = t;
  S.favMode = t === "home";
  ["home", "search", "queue"].forEach(x => { const nb = document.querySelector('#nav [data-t="' + x + '"]'); if (nb) nb.classList.toggle("on", x === t); });
  $("#v-search").classList.toggle("on", t === "search" || t === "home");
  $("#v-queue").classList.toggle("on", t === "queue");
  if (S.favMode !== wasHome && S.nav && S.nav.length) { S.nav = []; S.navSeq = (S.navSeq || 0) + 1; }
  if (t === "home") { S.favCat = null; renderFav(); $("#v-search").scrollTop = 0; }
  if (t === "search" && wasHome) { if (S.sRes) renderResults(); else renderHome(); }
  if (t === "queue") { renderItems(); if (!S.itemsOk) loadItems(); }
  if (t === "search" && !$("#q").value) {
    if (!S.sRes && !(S.nav && S.nav.length)) renderHome();
    if (S.users.length < 2) setTimeout(() => $("#q").focus(), 60);
  }
}
/* Tablet im Querformat: Menü und Player stehen fest links, rechts die Listen (Aussehen: body.quer in jukebox.css).
   Nur Tablets: Touch-Bildschirm und auch die kurze Seite groß genug, Handys und PCs behalten die gewohnte Ansicht. Gemessen wird
   am ganzen Bildschirm, sonst spränge die Ansicht um, sobald die Tastatur aufgeht. */
const quer = () => document.body.classList.contains("quer");
(function () {
  const pruefe = () => {
    const an = Math.min(screen.width, screen.height) >= 600 && innerWidth >= 900 && innerWidth > innerHeight && matchMedia("(any-pointer:coarse)").matches;
    if (an === quer()) return;
    if (an && S.playerOpen) closePlayer();
    document.body.classList.toggle("quer", an);
  };
  addEventListener("resize", pruefe); pruefe();
})();
/* Player auf-/zuklappen. Zurück-Taste (Android) klappt zu.
   Der Player hängt direkt am <body>, damit er über Kopfzeile und unterer Leiste liegt. */
document.body.appendChild($("#v-now"));
/* Player auf-/zuklappen. Zurück-Taste (Android) klappt zu. */
function openPlayer() {
  if (S.playerOpen || quer()) return;   // Tablet quer: der Player steht ohnehin immer da
  S.playerOpen = true; document.body.classList.add("npopen");
  $("#v-now").classList.add("on"); $("#v-now").scrollTop = 0;
  try { history.pushState({ jbPlayer: 1 }, ""); } catch (e) {}
  tick();
}
function closePlayer(silent) {
  if (!S.playerOpen) return;
  S.playerOpen = false; document.body.classList.remove("npopen");
  const v = $("#v-now"); v.classList.remove("on"); v.style.transform = "";
  if (!silent && history.state && history.state.jbPlayer) { S.skipPop = true; history.back(); }
}
$("#npClose").onclick = () => closePlayer();
$("#npSpk").onclick = () => $("#plBtn").click();
$("#npAdd").onclick = () => plCurrent();   // laufenden Titel in eine Playlist
document.querySelector("#v-now .meta").onclick = () => { if (!$("#v-now").classList.contains("tvmode")) plCurrent(); };   // Titel antippen = dasselbe
$("#npQ").onclick = () => { closePlayer(); showTab("queue"); S.qFromPlayer = true; };   // Warteschlange direkt aus dem Player
/* Zurück aus der Warteschlange: dorthin, wo man vorher war (aufgeklappter Player, Start oder Suche) */
$("#qBack").onclick = () => {
  if (S.qFromPlayer) { showTab(S.prevTab && S.prevTab !== "queue" ? S.prevTab : "home"); openPlayer(); return; }
  showTab(S.prevTab && S.prevTab !== "queue" ? S.prevTab : "home");
};
(function () {   // Lautsprecher-Name auch im Player-Kopf
  const src = $("#plName"), dst = $("#npSpkN");
  const cp = () => { dst.textContent = src.textContent; };
  cp(); new MutationObserver(cp).observe(src, { childList: true, characterData: true, subtree: true });
})();
(function () {   // nach unten wischen = zuklappen (nur wenn ganz oben, nicht auf Reglern)
  const v = $("#v-now"); let y0 = null, dy = 0;
  v.addEventListener("touchstart", e => {
    if (quer() || v.scrollTop > 0 || e.target.closest(".sl,.vol,.modes,.ctl")) { y0 = null; return; }
    y0 = e.touches[0].clientY; dy = 0; v.style.transition = "none";
  }, { passive: true });
  v.addEventListener("touchmove", e => {
    if (y0 == null) return; dy = Math.max(0, e.touches[0].clientY - y0);
    v.style.transform = dy ? "translateY(" + dy + "px)" : "";
  }, { passive: true });
  v.addEventListener("touchend", () => {
    if (y0 == null) return; v.style.transition = "";
    if (dy > 110) closePlayer(); else v.style.transform = "";
    y0 = null;
  });
})();
document.querySelectorAll("#nav button").forEach(b => { b.onclick = () => showTab(b.dataset.t); });

/* ---------- Unteres Fenster ---------- */
let sheetKind = "";
/* ---------- Meldungen der App: Fern-Log des Handys, übersetzt ----------
   Jede Regel: Muster → [Stufe, Text]. Stufe: e = Fehler, w = Hinweis/Störung, o = gut, i = Info, null = ausblenden */
const secDE = ms => (ms / 1000).toFixed(1).replace(".", ",");
const LOG_RULES = [
  [/^⚠ ?Absturz/, () => ["e", "Die App ist abgestürzt und wurde neu gestartet"]],
  [/Keine Musik mehr angekommen/, () => ["e", "Es kam keine Musik mehr an – Verbindung wird neu aufgebaut"]],
  [/MA spielt, aber kein Stream/, () => ["w", "Music Assistant spielte, aber es kam kein Ton – Wiedergabe neu angestoßen"]],
  [/Nach Verbindungsabbruch: Wiedergabe neu anstoßen \(Versuch (\d+)/, m => ["w", "Nach dem Abbruch weitergespielt (Versuch " + m[1] + ")"]],
  [/Verbindung weg \((.*?)\)/, m => ["w", "Verbindung unterbrochen" + ({ stall: " (keine Daten mehr)", net: " (Netz weg)" }[m[1]] || "") + " – der Vorrat spielt weiter"]],
  [/Netz der Verbindung weg/, () => ["w", "Netz weg (z. B. Funkloch oder WLAN aus) – verbinde neu"]],
  [/Netz wieder da/, () => ["o", "Netz wieder da"]],
  [/WebRTC klappt nicht, nehme Nabu Casa/, () => ["w", "Direktverbindung ging nicht – nutze den Umweg über Nabu Casa"]],
  [/Verbinde direkt/, () => ["i", "Verbinde im Heimnetz"]],
  [/Verbinde (per WebRTC|über Nabu Casa)/, () => ["i", "Verbinde von unterwegs"]],
  [/angemeldet bei/, () => ["o", "Mit Music Assistant verbunden"]],
  [/Ausgabe hängt \(Verspätung (-?\d+)/, m => ["e", "Ton-Ausgabe hing (" + secDE(m[1]) + " s) – neu gestartet"]],
  [/AudioTrack neu|^⚠ Audio:/, () => ["e", "Ton-Ausgabe hatte einen Fehler – neu gestartet"]],
  [/FLAC-Decoder voll|Paket zu alt verworfen/, () => ["w", "Ein kleines Stück Musik ging verloren (kurzer Aussetzer)"]],
  [/FLAC-Decoder:|^⚠ FLAC:|Format nicht unterstützt/, () => ["e", "Musik konnte nicht entpackt werden"]],
  [/Sprung: zu (spät|früh) (\d+)/, m => ["w", "Ton war " + (m[1] === "spät" ? "zu spät" : "zu früh") + " (" + secDE(m[2]) + " s) – zurechtgerückt"]],
  [/Nachlauf \+(\d+)/, m => ["i", "Kurzen Hänger ohne Lücke ausgeglichen (+" + secDE(m[1]) + " s)"]],
  [/Uhr neu abgeglichen/, () => ["i", "Handy war im Tiefschlaf – Takt neu abgeglichen"]],
  [/Andere App hat den Ton übernommen \((.*)\)/, m => ["w", "Andere App hat den Ton übernommen (" + m[1] + ") – Musik pausiert"]],
  [/Pause vom Auto direkt nach dem Überspringen ignoriert/, () => ["i", "Pause vom Auto nach dem Überspringen ignoriert – spielt weiter"]],
  [/Stopp-Befehl von Android/, () => ["w", "Android hat „Stopp“ geschickt"]],
  [/Pause-Befehl von Android/, () => ["i", "Android hat „Pause“ geschickt"]],
  [/Takt nach Tiefschlaf neu ausgerichtet/, () => ["i", "Nach dem Tiefschlaf Musik neu im Takt ausgerichtet"]],
  [/Doppelte Pakete/, () => ["i", "Nach dem Neuverbinden doppelte Musik übersprungen"]],
  [/Ausgabe getrennt/, () => ["w", "Ausgabe getrennt (z. B. Kopfhörer/Auto weg) – pausiert"]],
  [/Ausgabeweg gewechselt/, () => ["i", "Ton läuft jetzt über ein anderes Gerät"]],
  [/Audio-Fokus selbst zurückgeholt/, () => ["w", "Eine andere App hat den Ton nicht zurückgegeben – selbst zurückgeholt"]],
  [/Audio-Fokus: (-?\d+)/, m => ({ "-1": ["w", "Eine andere App hat den Ton übernommen"], "-2": ["i", "Kurz unterbrochen (Navi, Anruf, Sprachassistent)"], "-3": ["i", "Leiser gestellt für eine Ansage"] }[m[1]] || [null])],
  [/Fortsetzen: (.*)/, m => ["e", "Weiterspielen ging nicht: " + m[1]]],
  [/Lautsprecher-Liste: (.*)/, () => ["e", "Lautsprecher-Liste konnte nicht geladen werden"]],
  [/Update laden: /, () => ["e", "App-Update konnte nicht geladen werden"]],
  [/Signaling|Remote-ID|Nachricht: |Netz beobachten|Wach-Sperre:/, () => ["e", "Interner Fehler beim Verbinden"]],
  [/Leerlauf 10 min/, () => ["i", "10 min keine Musik – Handy-Lautsprecher schläft (Akku)"]],
  [/Aufgeweckt: (.*)/, m => ["i", "Aufgewacht (" + m[1] + ")"]],
  [/Lange Pause/, () => ["i", "Lange Pause – Energiesparen an"]],
  [/Weiterspielen angefragt/, () => ["i", "Weiterspielen über Medientaste/Auto"]],
  [/Stream: (\w+) (\d+) Hz/, m => ["i", "Musik startet (" + m[1].toUpperCase() + " " + (m[2] / 1000).toString().replace(".", ",") + " kHz)"]],
  [/gestartet als/, () => ["i", "App gestartet"]],
  [/Status: (\S+).*?(?:Aussetzer: (\d+)[^·]*· )?Puffer (\d+) ms/, m => [m[1] === "verbunden" ? "i" : "w",
    (m[1] === "verbunden" ? "Läuft" : "Getrennt") + " · Vorrat " + secDE(m[3]) + " s" + (m[2] ? " · " + m[2] + " Aussetzer bisher" : "")]],
  [/Benachrichtigung:|Medienkarte:|MA-Player:|Zustand:|Datenkanal|ICE-Server|Medien-Dienst|Ende: |Pause – Ausgabe/, () => [null]],
  [/^⚠ (.*)/, m => ["w", m[1]]],
];
function logLine(raw) {
  const m0 = /^(\d{4}-\d\d-\d\d) (\d\d:\d\d):\d\d (.*)$/.exec(raw); if (!m0) return null;
  const msg = m0[3];
  for (const [re, f] of LOG_RULES) { const m = re.exec(msg); if (m) { const [lv, t] = f(m); return lv ? { d: m0[1], t: m0[2], lv, txt: t } : null; } }
  return { d: m0[1], t: m0[2], lv: "i", txt: msg };
}
function openAppLog(onlyProblems) {
  let lines = [];
  try { lines = JSON.parse(window.AndroidMediaSession.getAppLog() || "[]"); } catch (e) {}
  const all = lines.map(logLine).filter(Boolean).reverse();
  const shown = onlyProblems ? all.filter(x => x.lv === "e" || x.lv === "w") : all;
  const ico = { e: "⛔", w: "⚠️", o: "✅", i: "·" };
  const today = new Date().toISOString().slice(0, 10), yest = new Date(Date.now() - 864e5).toISOString().slice(0, 10);
  let html = '<div class="shh">Meldungen der App</div>' +
    '<div class="chips" style="margin:4px 0 10px"><button class="chip' + (onlyProblems ? " on" : "") + '" id="lgP">Nur Probleme</button>' +
    '<button class="chip' + (onlyProblems ? "" : " on") + '" id="lgA">Alles</button></div>';
  if (!shown.length) html += '<div class="rshint">' + (onlyProblems ? "Keine Probleme in letzter Zeit 👍" : "Noch keine Meldungen") + '</div>';
  let lastD = "";
  shown.slice(0, 250).forEach(x => {
    if (x.d !== lastD) { lastD = x.d; html += '<div class="shh gsh">' + (x.d === today ? "Heute" : x.d === yest ? "Gestern" : x.d.split("-").reverse().join(".")) + '</div>'; }
    html += '<div class="lgrow lg' + x.lv + '"><span class="lgt">' + x.t + '</span><span class="lgi">' + ico[x.lv] + '</span><span class="lgx">' + esc(x.txt) + '</span></div>';
  });
  openSheet("applog", html, c => {
    c.querySelector("#lgP").onclick = () => openAppLog(true);
    c.querySelector("#lgA").onclick = () => openAppLog(false);
  });
}

/* Lernkarte: seitlich schiebbare Leisten (Filter, Reiter, Personen, Lautsprecher) – was gewählt ist, rückt in die Mitte */
function toMiddle(bar, el, smooth) {
  if (!bar || !el) return;
  const a = bar.getBoundingClientRect(), b = el.getBoundingClientRect();
  bar.scrollTo({ left: bar.scrollLeft + b.left - a.left - (a.width - b.width) / 2, behavior: smooth ? "smooth" : "auto" });
}
/* Lernkarte: quer wischen wechselt den Reiter. Erst nach 12 px steht fest, ob quer oder hoch/runter gewischt wird. Ausgenommen sind Regler,
   Eingabefelder, alles, was selbst seitlich rutscht, und der Bildschirmrand (dort liegt die Zurück-Geste von Android).
   ok() = darf gerade gewischt werden · parts() = was sich mitbewegt · turn(1 | -1) = weiter / zurück */
function swipeTabs(box, ok, parts, turn) {
  let x0 = 0, y0 = 0, t0 = 0, mode = "", dx = 0;
  const calm = matchMedia("(prefers-reduced-motion:reduce)");
  const move = v => parts().forEach(x => { x.style.transform = v ? "translateX(" + v + "px)" : ""; });
  box.addEventListener("touchstart", e => {
    const p = e.touches[0]; dx = 0;
    mode = e.touches.length === 1 && p.clientX > 24 && p.clientX < innerWidth - 24 && !e.target.closest("input,select,textarea,.stabs,.chips,.profrow,.hs,.tr") && ok() ? "?" : "";
    x0 = p.clientX; y0 = p.clientY; t0 = e.timeStamp;
  }, { passive: true });
  box.addEventListener("touchmove", e => {
    if (!mode) return;
    dx = e.touches[0].clientX - x0; const dy = e.touches[0].clientY - y0;
    if (mode === "?" && Math.max(Math.abs(dx), Math.abs(dy)) > 12) mode = Math.abs(dx) > Math.abs(dy) * 1.4 ? "x" : "";
    if (mode === "x") { if (e.cancelable) e.preventDefault(); move(dx * .6); }
  }, { passive: false });
  const end = e => {
    const was = mode; mode = ""; if (was !== "x") return;
    move(0);
    if (e.type !== "touchend" || !(Math.abs(dx) > 70 || Math.abs(dx) > 30 && e.timeStamp - t0 < 250)) return;
    const dir = dx < 0 ? 1 : -1; turn(dir);
    if (!calm.matches) parts().forEach(x => x.animate && x.animate([{ transform: "translateX(" + dir * 70 + "px)", opacity: .2 }, { transform: "none", opacity: 1 }], { duration: 200, easing: "ease-out" }));
  };
  box.addEventListener("touchend", end); box.addEventListener("touchcancel", end);
}
/* Lernkarte: Knopfleiste als Rad. Vor und hinter die echten Knöpfe kommt je eine Kopie der ganzen Reihe. Beim Schieben landet man irgendwann in einer
   Kopie – dann springen wir unsichtbar um genau eine Reihe zurück, so nimmt das Rad kein Ende. Was in der Mitte stehen bleibt, ist gewählt.
   Passen alle Knöpfe nebeneinander (PC), bleibt es eine normale Leiste. pick(knopf) = wurde gewählt */
function wheel(bar, pick) {
  const orig = [...bar.children], real = b => b._o || b;
  let on = false, pre = [], post = [], timer = 0, down = false;
  const copy = () => orig.map(b => { const x = b.cloneNode(true); x._o = b; x.removeAttribute("id"); x.tabIndex = -1; x.setAttribute("aria-hidden", "true"); x.dataset.copy = "1"; return x; });
  const off = el => { const a = bar.getBoundingClientRect(), b = el.getBoundingClientRect(); return b.left + b.width / 2 - a.left - a.width / 2; };   // Abstand zur Mitte
  const mid = () => [...bar.children].reduce((m, x) => Math.abs(off(x)) < Math.abs(off(m)) ? x : m);
  const paint = () => pre.concat(post).forEach(x => x.classList.toggle("on", x._o.classList.contains("on")));
  const go = (b, smooth) => {                          // die nächstgelegene Kopie in die Mitte
    paint(); if (!bar.clientWidth) return;
    const i = orig.indexOf(real(b)), el = on ? [pre[i], orig[i], post[i]].reduce((m, x) => Math.abs(off(x)) < Math.abs(off(m)) ? x : m) : orig[i];
    bar.scrollTo({ left: bar.scrollLeft + off(el), behavior: smooth ? "smooth" : "auto" });
  };
  const home = () => {                                 // zurück in die echte Reihe
    const m = mid(), step = post[0].offsetLeft - orig[0].offsetLeft;
    if (pre.includes(m)) bar.scrollLeft += step; else if (post.includes(m)) bar.scrollLeft -= step;
  };
  const settle = () => {
    if (down || !on || !bar.isConnected || !bar.clientWidth) return;
    home(); const b = real(mid());
    if (!b.classList.contains("on")) { pick(b); paint(); }
  };
  const later = () => { clearTimeout(timer); timer = setTimeout(settle, 140); };
  const fit = () => {
    if (!bar.clientWidth) return;
    const l = orig[orig.length - 1], wide = l.offsetLeft + l.offsetWidth - orig[0].offsetLeft > bar.clientWidth;
    if (wide !== on) {
      on = wide; pre.concat(post).forEach(x => x.remove()); pre = on ? copy() : []; post = on ? copy() : [];
      bar.prepend(...pre); bar.append(...post); bar.classList.toggle("wheel", on);
    }
    paint(); bar.scrollLeft += off(orig.find(b => b.classList.contains("on")) || orig[0]);      // immer die echte Reihe: links von der ersten Kopie ist Schluss
  };
  bar.addEventListener("scroll", later, { passive: true });
  bar.addEventListener("touchstart", () => { down = true; }, { passive: true });
  ["touchend", "touchcancel"].forEach(k => bar.addEventListener(k, () => { down = false; later(); }, { passive: true }));
  bar.addEventListener("click", e => { if (Date.now() - (bar._drag || 0) < 60) { e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  bar.addEventListener("click", e => { const x = e.target.closest("[data-copy]"); if (x) { e.stopPropagation(); pick(x._o); go(x._o, true); } }, true);
  /* Maus (PC): Mausrad dreht um einen Knopf weiter, Ziehen mit gedrückter Taste schiebt die Leiste */
  let turned = 0, drag = null;
  bar.addEventListener("wheel", e => {
    if (!on || Math.abs(e.deltaY) <= Math.abs(e.deltaX)) return;                    // seitlich (Touchpad) kann der Browser selbst
    e.preventDefault(); if (Date.now() - turned < 160) return; turned = Date.now();
    const i = orig.findIndex(b => b.classList.contains("on")), b = orig[(i + (e.deltaY > 0 ? 1 : -1) + orig.length) % orig.length];
    pick(b); go(b, true);
  }, { passive: false });
  bar.addEventListener("dragstart", e => e.preventDefault());
  const slide = e => {
    const dx = e.clientX - drag.x; if (!drag.moved && Math.abs(dx) < 6) return;
    if (!drag.moved) { drag.moved = down = true; bar.style.scrollSnapType = "none"; }
    const step = post[0].offsetLeft - orig[0].offsetLeft; let l = drag.l - dx;
    if (l < 1) { drag.l += step; l += step; } else if (l > bar.scrollWidth - bar.clientWidth - 1) { drag.l -= step; l -= step; }
    bar.scrollLeft = l;
  };
  const drop = () => {
    const m = drag && drag.moved; drag = null; ["pointermove", "pointerup", "pointercancel"].forEach((k, i) => removeEventListener(k, i ? drop : slide)); if (!m) return;
    down = false; bar._drag = Date.now(); home(); bar.style.scrollSnapType = ""; go(mid(), true); later();
  };
  bar.addEventListener("pointerdown", e => {
    if (!on || e.pointerType !== "mouse" || e.button !== 0) return;
    drag = { x: e.clientX, l: bar.scrollLeft, moved: false }; ["pointermove", "pointerup", "pointercancel"].forEach((k, i) => addEventListener(k, i ? drop : slide));
  });
  new ResizeObserver(fit).observe(bar); fit();
  bar._go = go;
}
/* Nach einem Update lädt sich die offene Seite selbst neu – sonst läuft bis zum nächsten echten Start die alte Oberfläche weiter.
   Gestört wird dabei niemand: nur, wenn kein Fenster offen ist, nichts getippt wird und 20 s lang niemand den Bildschirm berührt hat. */
{
  let mine = null, touched = 0;
  ["pointerdown", "keydown", "scroll"].forEach(k => addEventListener(k, () => { touched = Date.now(); }, { passive: true, capture: true }));
  const look = async back => {
    if (document.hidden) return;
    try {
      const r = await fetch("jukebox.js", { method: "HEAD", cache: "no-store" }), tag = r.ok && (r.headers.get("ETag") || r.headers.get("Last-Modified"));
      if (!tag) return;
      if (mine === null) { mine = tag; return; }
      if (tag === mine || sheetKind || /^(INPUT|TEXTAREA|SELECT)$/.test((document.activeElement || {}).tagName || "")) return;
      if (back === true || Date.now() - touched > 20000) location.reload();
    } catch (e) {}
  };
  look(); setInterval(look, 60000);
  document.addEventListener("visibilitychange", () => look(true));
}
/* Nachbar im Kreis: nach dem letzten kommt wieder der erste */
const around = (list, cur, dir) => list[(Math.max(0, list.indexOf(cur)) + dir + list.length) % list.length];
/* Leisten, die neu gezeichnet werden (Favoriten-Filter, „Abspielen auf“, Personen): gleich an die richtige Stelle rücken */
[$("#sRes"), $("#sheetCard")].forEach(box => new MutationObserver(() => box.querySelectorAll(".chips,.profrow").forEach(bar => {
  if (bar._mid) return; bar._mid = 1;
  if (bar.classList.contains("ptarget")) { wheel(bar, pickTarget); return; }      // „Abspielen auf“ dreht sich wie Suche und Einstellungen
  const on = [...bar.querySelectorAll(".on")].filter(x => x.matches("button")); toMiddle(bar, on[on.length - 1]);
})).observe(box, { childList: true, subtree: true }));

function openSheet(kind, html, bind) {
  const sh = $("#sheet"), c = $("#sheetCard");
  sheetKind = kind; c.dataset.kind = kind; c.innerHTML = html;
  if (sh.hidden) { sh.hidden = false; void sh.offsetWidth; }
  sh.classList.add("on");
  if (bind) bind(c);
}
function closeSheet() {
  const sh = $("#sheet"); sheetKind = ""; sh.classList.remove("on");
  setTimeout(() => { if (!sh.classList.contains("on")) sh.hidden = true; }, 230);
}
$("#sheetBg").onclick = closeSheet;
document.addEventListener("keydown", e => { if (e.key === "Escape" && sheetKind) closeSheet(); });

function thumb(url, cls) {
  return '<span class="th' + (cls ? " " + cls : "") + '">' + ICON.note + (url ? '<img loading="lazy" alt="" src="' + esc(url) + '">' : "") + "</span>";
}
/* Favoriten-Kachel: Lädt ein Bild nicht, rückt das nächste nach. Gibt es keins mehr, verschwindet das kaputte. */
const favErsatz = {};
document.addEventListener("error", e => {
  const t = e.target, k = t && t.tagName === "IMG" && t.closest(".fcol"); if (!k) return;
  const n = (favErsatz[k.parentNode.dataset.c] || []).shift(); if (n) { t.src = n; return; }
  t.remove(); k.className = k.className.replace(/\bn\d\b/, "n" + k.querySelectorAll("img").length);
}, true);
/* kaputte Bilder ausblenden (Platzhalter bleibt) */
document.addEventListener("error", e => { const t = e.target; if (t && t.tagName === "IMG" && t.closest(".th, .prow .pic")) { const pc = t.closest(".pic"); if (pc) pc.classList.remove("art"); t.remove(); } }, true);

let castTv = null;
const castLaden = () => fetch("party/cast", { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(j => { castTv = j && Object.assign({}, castTv, j); }).catch(() => {});
if (window.AndroidMediaSession && window.AndroidMediaSession.tvCast) castLaden();
function castKennung() {
  openSheet("castid", '<div class="shh">Google Cast einrichten</div><label class="fl">Kennung der Google-Cast-App <small>(8 Zeichen)</small></label><input class="fi" id="castId" maxlength="8" autocapitalize="characters" autocomplete="off" spellcheck="false" value="' + esc(castTv.id || "") +
    '"><p class="r2" style="margin:8px 6px 14px;white-space:normal">Ist schon eingetragen. Nur ändern, wenn du eine eigene Google-Cast-App hast. Leer speichern stellt die mitgelieferte wieder her.</p><button class="act pri" id="castOk">Speichern</button>', c => {
    c.querySelector("#castOk").onclick = async () => {
      if (!await castPost({ a: "kennung", id: c.querySelector("#castId").value })) return toast("Die Kennung hat 8 Zeichen, nur Ziffern und A bis F");
      await castLaden(); closeSheet(); openPlayers();
    };
  });
}
const castPost = d => fetch("party/cast", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }).then(r => r.ok ? r.json() : null).catch(() => null);
window.castVomHandy = async (an, name) => {
  if (!castTv) return;
  const war = castTv.an; castTv.an = !!an; castTv.name = name || castTv.name || "";
  if (!an) {   /* Musik kommt angehalten auf den alten Lautsprecher zurück */
    const j = war && await castPost({ a: "ende" }); if (j && j.von && S.pid === castTv.tv) selectPlayer(j.von);
    return;
  }
  toast("TV-Anzeige öffnet sich auf „" + (name || "Fernseher") + "“");
  if (!castTv.mit) return;
  castTv.mit = false;
  for (let i = 0; i < 30 && castTv.an; i++) {
    await new Promise(r => setTimeout(r, 1500));
    const j = await fetch("party/cast", { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
    if (j && j.stufe === "an") { selectPlayer(j.tv); return toast("Bild und Ton laufen jetzt am Fernseher"); }
    if (j && j.stufe === "fehler") return toast("Der Fernseher spielt keinen Ton, die Musik bleibt hier");
  }
};
function openPlayers() {
  loadQs(() => { if (sheetKind === "players") openPlayers(); });
  const list = playerList();
  /* Läuft gerade etwas (auf dem gewählten oder einem anderen Lautsprecher)? Dann kann jede Zeile die Musik übernehmen */
  const srcP = [S.players[S.pid]].concat(list).find(p => p && ["playing", "paused"].includes(pstate(p)));
  const src = srcP ? srcP.player_id : null;
  let html = '<div class="shh">Lautsprecher</div>' +
    (src ? '<div class="rshint" style="margin:-4px 2px 8px">⇄ holt die Musik von ' + esc(pname(srcP)) + ' samt Warteschlange auf diesen Lautsprecher</div>' : "");
  if (!S.ready) html += '<div class="empty">Keine Verbindung zu Music Assistant</div>';
  else if (!list.length) html += '<div class="empty">Keine Lautsprecher verfügbar</div>';
  html += list.map(p => {
    const g = groupInfo(p), st = lstate(p), tvOn = !p.synced_to && isTvSource(p);
    const sub = [tvOn ? "TV-Ton" : st === "playing" ? "spielt" : st === "paused" ? "pausiert" : "bereit", g.isGroup ? g.n + " Lautsprecher" : ""].filter(Boolean).join(" · "),
      lit = lightFor(p) && lightSt(p).on ? ' <span class="nw lit ' + (lightSt(p).mood === "lounge" ? 'lng">💡<b>Lounge' : 'pty">💡<b>Party') + "</b></span>" : "";
    /* Artwork statt Lautsprecher-Symbol: nur Leader, auf denen gerade etwas läuft */
    /* TV-Ton: Sender- bzw. App-Logo (MA meldet die Box dann oft als "bereit") */
    let art = "", logo = false;
    if (!p.synced_to && isTvSource(p)) { tvFetch(); const t = S.tv; art = (t && (t.art || t.logo || t.img)) || ""; logo = !!(t && !t.art && t.logo); }
    else if ((st === "playing" || st === "paused") && !p.synced_to) {
      if (p.player_id === S.pid) { const n = nowInfo(); art = (n && n.small) || ""; logo = !!(n && n.logo); }
      else { const q = S.qs[p.player_id]; art = (q && q.current_item && imgUrl(q.current_item, 120)) || maImg(p.current_media && p.current_media.image_url); }
    }
    return '<button class="row prow' + (p.player_id === S.pid ? " on" : "") + '" data-id="' + esc(p.player_id) + '"><span class="pic' + (art ? " art" : "") + (logo ? " lg" : "") + '">' + ICON.speaker +
      (art ? '<img loading="lazy" alt="" src="' + esc(art) + '">' : "") + '</span><span class="rm"><span class="r1">' + esc(pname(p)) + '</span><span class="r2">' + esc(sub) + lit + '</span></span>' +
      (src && p.player_id !== src ? '<span class="xfer" data-id="' + esc(p.player_id) + '" title="Musik hierher übergeben">⇄</span>' : "") +
      '<span class="chk">' + ICON.check + "</span></button>";
  }).join("");
  /* Gruppieren: weitere Lautsprecher mit dem gewählten mitspielen lassen */
  const lead = S.players[S.pid];
  if (S.ready && lead) {
    const can = Array.isArray(lead.can_group_with) ? lead.can_group_with : null;
    const mem = lead.group_members || [];
    const cand = Object.values(S.players).filter(p => p.player_id !== S.pid && p.available !== false && p.enabled !== false &&
      !p.hide_in_ui && !HIDE_TYPES.includes(p.type) && p.type !== "group" &&
      (p.synced_to === S.pid || mem.includes(p.player_id) || !can || can.includes(p.player_id)))
      .sort((a, b) => pname(a).localeCompare(pname(b), "de"));
    if (cand.length) {
      html += '<div class="shh gsh">Mitspielen mit ' + esc(pname(lead)) + "</div>";
      html += cand.map(p => {
        const on = p.synced_to === S.pid || mem.includes(p.player_id);
        const busy = !on && p.synced_to ? "spielt mit " + pname(S.players[p.synced_to]) : (on ? "spielt mit" : "");
        return '<button class="row grow' + (on ? " on" : "") + '" data-id="' + esc(p.player_id) + '"><span class="pic">' + ICON.speaker +
          '</span><span class="rm"><span class="r1">' + esc(pname(p)) + '</span><span class="r2">' + esc(busy) + '</span></span><span class="gsw"><i></i></span></button>';
      }).join("");
    }
  }
  /* Google Cast: Die App bringt die TV-Anzeige auf den Fernseher, die Musik bleibt auf dem Lautsprecher */
  const app = window.AndroidMediaSession;
  if (app && app.tvCast && castTv && castTv.ok) {
    const zeile = (ton, t, u) => '<button class="row castTv" data-ton="' + ton + '"><span class="pic"><svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/></svg></span><span class="rm"><span class="r1">' + t + '</span><span class="r2">' + u + "</span></span></button>";
    html += '<div class="shh gsh">Fernseher</div>' + (castTv.an ? zeile("", "TV-Anzeige läuft", esc(castTv.name || "") + " · tippen zum Beenden")
      : (castTv.ton && src ? zeile("1", "Bild und Ton", esc(pname(srcP)) + " → Fernseher") : "") + zeile("0", "Nur Bild", "Cover, Songtext und Warteschlange, die Musik bleibt hier"));
  }
  if (app && app.tvCast && castTv && castTv.ton && !castTv.an) html += (castTv.ok ? "" : '<div class="shh gsh">Fernseher</div>') + '<button class="row" id="castEin"><span class="pic"><svg viewBox="0 0 24 24"><path d="M4 8h10M18 8h2M4 16h2M10 16h10"/><circle cx="16" cy="8" r="2"/><circle cx="8" cy="16" r="2"/></svg></span><span class="rm"><span class="r1">Google Cast einrichten</span><span class="r2">' + (castTv.id ? "Kennung ändern" : "Einmal die Kennung eintragen") + "</span></span></button>";
  openSheet("players", html, c => {
    const ce = c.querySelector("#castEin"); if (ce) ce.onclick = castKennung;
    c.querySelectorAll(".castTv").forEach(b => { b.onclick = async () => {
      closeSheet(); castTv.mit = b.dataset.ton === "1";
      if (castTv.mit && !await castPost({ a: "ton", von: src })) return toast("Der Ton lässt sich gerade nicht übergeben");
      if (b.dataset.ton === "0") await castPost({ a: "bild" });
      app.tvCast(castTv.id, castTv.url);
    }; });
    c.querySelectorAll(".prow").forEach(b => {
      b.onclick = () => { const id = b.dataset.id; closeSheet(); selectPlayer(id); toast("Lautsprecher: " + pname(S.players[id])); };
    });
    /* Musik samt Warteschlange übergeben (MA: player_queues/transfer), danach den neuen Lautsprecher wählen */
    c.querySelectorAll(".xfer").forEach(x => {
      x.onclick = async ev => {
        ev.stopPropagation();
        const to = x.dataset.id; closeSheet();
        try {
          await cmd("player_queues/transfer", { source_queue_id: src, target_queue_id: to, auto_play: true }, 20000);
          selectPlayer(to); toast("⇄ Musik läuft jetzt auf " + pname(S.players[to]));
        } catch (e) { toast("Übergeben: " + errText(e)); }
      };
    });
    c.querySelectorAll(".grow").forEach(b => {
      b.onclick = () => {
        const id = b.dataset.id, on = b.classList.contains("on"), lid = S.pid;
        b.classList.toggle("on", !on); b.disabled = true;
        const p = on ? cmd("players/cmd/ungroup", { player_id: id }) : cmd("players/cmd/group", { player_id: id, target_player: lid });
        p.then(() => toast(pname(S.players[id]) + (on ? " spielt nicht mehr mit" : " spielt jetzt mit")),
               e => { b.classList.toggle("on", on); toast("Music Assistant: " + errText(e)); })
         .finally(() => { b.disabled = false; later(() => { if (sheetKind === "players") openPlayers(); }, 1200, "pl"); });
      };
    });
  });
}
$("#plBtn").onclick = openPlayers;
/* In der Android-App kein Sprung zur Gäste-Seite (von dort führt kein Weg zurück); erreichbar bleibt sie
   über Einstellungen → Party → „Gäste-Seite öffnen“ */
if (window.AndroidMediaSession) {
  const g = $("#gstBtn"); if (g) g.remove();
  const sb = $("#setBtn"); if (sb) $("#top .hr").appendChild(sb);   // ⚙ wandert nach rechts, neben das Jukester-Symbol
}

/* ---------- Party-Einstellungen (Lichteffekte, Abstimmung, Gast-Limits) ---------- */
let setData = null;
async function setFetch(body) {
  const r = await fetch("party/settings", body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : { cache: "no-store" });
  const j = await r.json().catch(() => ({}));
  if (r.status === 403 && j.host === false || /Gastgeber-PIN/.test(j.error || "")) { location.href = "host.html?next=jukebox.html"; }
  if (!r.ok) throw new Error(j.error || ("HTTP " + r.status));
  return j;
}
/* ---------- Schalter aus Home Assistant (z. B. "Heimkommen Musik") – auch in Android Auto ---------- */
async function loadSwitches(c) {
  const box = c.querySelector("#qsBox"); if (!box) return;
  let list = [];
  try { const r = await fetch("party/switches", { cache: "no-store" }); if (r.ok) list = (await r.json()).switches || []; } catch (e) {}
  box.innerHTML = list.map(x => '<button class="row qsw' + (x.state === "on" ? " on" : "") + '" data-id="' + esc(x.id) + '"><span class="rm"><span class="r1">' +
      esc(x.name) + '</span><span class="r2">' + (x.state === "on" ? "an" : x.state === "off" ? "aus" : esc(x.state || "?")) + '</span></span><span class="gsw"><i></i></span></button>').join("") +
    '<button class="row lrow" id="qsEdit"><span class="rm"><span class="r1">Schalter auswählen</span><span class="r2">' +
    (list.length ? "welche hier und im Auto erscheinen" : "z. B. Heimkommen – erscheinen hier und im Auto") + '</span></span><span class="lic">›</span></button>';
  box.querySelectorAll(".qsw").forEach(b => b.onclick = async () => {
    const on = !b.classList.contains("on"); b.classList.toggle("on", on); b.querySelector(".r2").textContent = on ? "an" : "aus";
    try { const r = await fetch("party/switch", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ entity_id: b.dataset.id, on }) });
      if (!r.ok) throw new Error("HTTP " + r.status); } catch (e) { b.classList.toggle("on", !on); toast("Schalter: " + errText(e)); }
  });
  box.querySelector("#qsEdit").onclick = () => editQs(list.map(x => x.id));
  // Zustand frisch halten (z. B. im Auto umgeschaltet), solange die Einstellungen offen sind
  clearTimeout(loadSwitches.t);
  loadSwitches.t = setTimeout(() => { if (box.isConnected) loadSwitches(c); }, 5000);
}
document.addEventListener("visibilitychange", () => { if (!document.hidden && document.getElementById("qsBox")) loadSwitches(document); });
async function editQs(chosen) {
  let all = [];
  try { const r = await fetch("party/ha/entities", { cache: "no-store" }); if (r.ok) all = (await r.json()).switches || []; } catch (e) {}
  const sel = new Set(chosen);
  const rows = () => all.map(x => '<button class="row qsw' + (sel.has(x.id) ? " on" : "") + '" data-id="' + esc(x.id) + '"><span class="rm"><span class="r1">' + esc(x.name) +
    '</span><span class="r2">' + esc(x.id) + '</span></span><span class="gsw"><i></i></span></button>').join("");
  // Ohne Suche nur Helfer (input_boolean) + bereits gewählte; die Suche findet auch alle switch.*
  const helper = x => x.id.startsWith("input_boolean.") || sel.has(x.id);
  all.sort((a, b) => (helper(b) - helper(a)) || a.name.localeCompare(b.name));
  openSheet("qsedit", '<div class="shh">Schalter auswählen</div><input class="fi" id="qsF" placeholder="Suchen … (findet auch alle anderen Schalter)" style="margin:0 6px 10px;width:calc(100% - 12px)"><div id="qsL">' + rows() + "</div>", c => {
    const filter = q => c.querySelectorAll("#qsL .qsw").forEach(b => {
      const x = all.find(y => y.id === b.dataset.id);
      b.hidden = q ? !b.textContent.toLowerCase().includes(q) : !(x && (x.id.startsWith("input_boolean.") || sel.has(x.id)));
    });
    filter("");
    const bind = () => c.querySelectorAll("#qsL .qsw").forEach(b => b.onclick = () => {
      const id = b.dataset.id; if (sel.has(id)) sel.delete(id); else sel.add(id); b.classList.toggle("on", sel.has(id));
      setSave({ switches: [...sel] });
    });
    bind();
    c.querySelector("#qsF").oninput = e => filter(e.target.value.trim().toLowerCase());
  });
}
function swRow(key, title, sub, on, dis) {
  return '<button class="row srow' + (on ? " on" : "") + '" data-k="' + key + '"' + (dis ? " disabled" : "") + '><span class="rm"><span class="r1">' + esc(title) +
    '</span><span class="r2">' + esc(sub) + '</span></span><span class="gsw"><i></i></span></button>';
}
function numRow(key, title, val, unit, dis) {
  return '<div class="nrow' + (dis ? " dis" : "") + '" data-k="' + key + '"><span class="r1">' + esc(title) + '</span><span class="stp">' +
    '<button data-d="-1" aria-label="weniger">−</button><b>' + (val == null ? "–" : val) + '</b><button data-d="1" aria-label="mehr">+</button></span><span class="un">' + esc(unit) + "</span></div>";
}
/*
 * Einstellungen in Reitern: Persönlich · Party · TV & Räume · Info.
 * Die Abschnitte werden anhand ihrer Überschrift einem Reiter zugeordnet; der zuletzt gewählte Reiter bleibt.
 */
const SET_TABS = [["me", "Persönlich"], ["klang", "Klang"], ["party", "Party"], ["base", "Einrichtung"], ["tv", "TV & Räume"], ["info", "Info"]];
function setTabOf(head) {
  if (/^Klang-Analyse/.test(head)) return "base";
  if (/^Klang/.test(head)) return "klang";
  if (/^Einrichtung/.test(head)) return "base";
  if (/^(TV-Anzeige|Räume)/.test(head)) return "tv";
  if (/^(Darstellung|Profile|Handy|Startseite|Lautsprecher|Schalter|Push)/.test(head)) return "me";
  if (/^(Projekt|Sprache)/.test(head)) return "info";
  return "party";
}
function settingsTabs(html) {
  const HEAD = '<div class="shh">Party-Einstellungen</div>';
  html = html.replace(HEAD, "");
  /* Jedes Thema wird zu: Überschrift + Kasten. Reihenfolge innerhalb eines Reiters: siehe rank (kleinere Zahl = weiter oben) */
  const parts = ("Party</div>" + html).split(/<div class="shh gsh"(?: data-noi18n)?>/).map((p, i) => {
    const k = p.indexOf("</div>"), head = p.slice(0, k), txt = head.replace(/<[^>]*>/g, "").trim();
    return { t: i ? setTabOf(txt) : "party", head, body: p.slice(k + 6), txt, i, r: /^Party zurück/.test(txt) ? 900 : /^Gäste/.test(txt) ? 1 : i ? 100 + i : 0 };
  }).sort((a, b) => a.r - b.r);
  const has = {};
  let out = parts.map(p => { const f = !has[p.t]; has[p.t] = true;
    return '<div class="stb' + (f ? " fst" : "") + '" data-t="' + p.t + '"><div class="shh gsh"' + (/^Sprache/.test(p.txt) ? " data-noi18n" : "") + ">" + p.head + '</div><div class="setc">' + p.body + "</div></div>"; }).join("");
  let cur = ls.get("jb_settab") || (has.me ? "me" : "party"); if (!has[cur]) cur = "party";
  S.setTab = cur;
  return '<div class="shh">Einstellungen</div><div class="stabs">' + SET_TABS.filter(([t]) => has[t]).map(([t, n]) =>
    '<button data-t="' + t + '"' + (t === cur ? ' class="on"' : "") + ">" + n + "</button>").join("") + "</div>" + out;
}
function bindSettingsTabs(c) {
  const bar = c.querySelector(".stabs"), btns = [...bar.querySelectorAll("button")];
  const show = (t, smooth) => {
    S.setTab = t; ls.set("jb_settab", t);
    btns.forEach(b => b.classList.toggle("on", b.dataset.t === t));
    c.querySelectorAll(".stb").forEach(x => { x.hidden = x.dataset.t !== t; });
    const b = btns.find(x => x.dataset.t === t);       // der gewählte Reiter steht in der Mitte
    if (b && bar._go) bar._go(b, smooth);
  };
  /* dir: 1 = weiter, -1 = zurück. Im Kreis: nach dem letzten Reiter kommt wieder der erste */
  c._turn = dir => {
    const i = btns.findIndex(b => b.dataset.t === S.setTab);
    show(btns[(i + dir + btns.length) % btns.length].dataset.t, true); c.scrollTop = 0;
  };
  btns.forEach(b => b.onclick = () => { show(b.dataset.t, true); c.scrollTop = 0; });
  show(S.setTab || "party");
  wheel(bar, b => { show(b.dataset.t, true); c.scrollTop = 0; });
}
/* Einstellungen: quer wischen wechselt den Reiter */
swipeTabs($("#sheetCard"), () => sheetKind === "settings" && $("#sheetCard")._turn && $("#sheetCard .stabs"), () => document.querySelectorAll("#sheetCard .stb:not([hidden])"), dir => $("#sheetCard")._turn(dir));
/* Klang-Analyse: die Zusatz-App einmal von Hand starten. Solange sie läuft, wird alle 3 s nachgesehen; fertig ist sie, wenn sie
   gestoppt hat. Hat sie dabei keine neue Uhrzeit in ihre Ablage geschrieben, ging etwas schief (Näheres steht in ihrem Protokoll). */
async function loadAnalyse(c, run) {
  const box = c.querySelector("#kaBox"); if (!box) return;
  const hint = t => '<div class="rshint">' + esc(t) + "</div>";
  const ask = async post => { const r = await fetch("party/analyse", post ? { method: "POST" } : { cache: "no-store" }); return r.json(); };
  const when = t => new Date(t * 1000).toLocaleString([], { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const paint = (d, busy, note) => {
    if (!d.ha) { box.innerHTML = hint("Nur mit Home Assistant verfügbar"); return; }
    if (!d.da) { box.innerHTML = hint("Die Zusatz-App „JUKEIT Klang-Analyse“ ist nicht installiert. Sie liegt im selben App-Store-Eintrag wie JUKEIT und macht Licht und Übergänge genauer."); return; }
    box.innerHTML = '<button class="act" id="kaGo"' + (busy ? " disabled" : "") + ">" + (busy ? "Klang-Analyse wird geholt …" : "Klang-Analyse jetzt holen") + "</button>" +
      hint(note || (busy ? "Beim ersten Mal dauert es einige Minuten" : d.zuletzt ? "Titel mit Analyse: " + d.titel + " · zuletzt geholt: " + when(d.zuletzt) : "Noch nie geholt")) +
      (d.schutz && !(note && d.error === note) ? hint("Bei „JUKEIT Klang-Analyse“ ist der Schutzmodus noch an – bitte dort ausschalten") : "");
    box.querySelector("#kaGo").onclick = () => loadAnalyse(c, true);
  };
  try {
    let d = await ask(false);
    const before = d.titel || 0, last = d.zuletzt || 0;
    if (run) {
      paint(d, true);
      d = await ask(true);
      if (!d.ok) { paint(d, false, d.error); toast(d.error); return; }
    }
    if (!d.laeuft) { paint(d, false); return; }
    paint(d, true);
    for (let i = 0; i < 400 && box.isConnected; i++) {
      await new Promise(r => setTimeout(r, 3000));
      if (!box.isConnected) return;
      try { d = await ask(false); } catch (e) { continue; }
      if (d.da && !d.laeuft) break;
    }
    if (d.laeuft) { paint(d, false, "Läuft noch im Hintergrund weiter"); return; }
    const ok = d.zuletzt > last, t = ok ? "Fertig · neue Titel: " + Math.max(0, d.titel - before) + " · insgesamt: " + d.titel
      : "Hat nicht geklappt – der Grund steht im Protokoll der App „JUKEIT Klang-Analyse“";
    paint(d, false, t); toast(t);
  } catch (e) { box.innerHTML = hint("Konnte nicht laden."); }
}
function renderSettings() {
  const d = setData || {}, L = d.limits;
  /* Party-Plugin ganz oben: ohne das Plugin läuft der ganze Party-Bereich nicht (Gäste, Wünsche, Licht) */
  const P = d.plugin, maBase = d.ma_web || (location.protocol + "//" + location.hostname + ":8095");
  const maLink = maBase + "/#/settings/" + (P && P.installed ? "editprovider/" + encodeURIComponent(P.instance_id) : "providers");
  let html = '<div class="shh">Party-Einstellungen</div>';
  if (!P) html += '<div class="empty">Music Assistant nicht erreichbar</div>';
  else if (!P.installed) html += '<div class="prow"><span class="rm"><span class="r1">Nicht installiert</span><span class="r2">Nötig für QR-Code, Gäste-Anmeldung und Limits</span></span>' +
    '<button class="pbtn" id="plInst">Installieren</button></div>';
  else html += swRow("plugin", "Party-Plugin", P.enabled ? "Gäste können per QR-Code mitmachen" : "ausgeschaltet – keine Gäste, keine Wünsche, kein Licht", P.enabled);
  html += '<a class="row lrow" href="' + esc(maLink) + '" target="_blank" rel="noopener"><span class="rm"><span class="r1">In Music Assistant öffnen</span>' +
    '<span class="r2">alle Plugin-Einstellungen (Party-Name, Player, Farben …)</span></span><span class="lic">↗</span></a>';
  html += '<label class="fl">Party-Name <small>(TV, Party-Seite, QR-Code)</small></label><input class="fi" id="pnIn" maxlength="40" placeholder="z. B. Sommerfest" value="' + esc(d.name || "") + '">';
  const noLight = !!(d.plugin && d.plugin.installed && !d.plugin.enabled);   // Party-Plugin aus → alles rund ums Licht ausblenden
  if (!noLight) html += swRow("effects", "Lichteffekte", d.scripts ? "bei Wunsch, Vordrängeln und Nachschub" : "keine Skripte in den Add-on-Optionen eingetragen", !!d.effects);
  html += swRow("skip_votes", "Abstimmung überspringt Songs", "bei Mehrheit 👎 der Gäste", !!d.skip_votes);
  html += swRow("drinks_on", "Getränke bestellen", "Gäste melden ein leeres Glas, der Fernseher sagt Bescheid", d.drinks_on !== false);
  html += swRow("keep_music", "Musik geht nie aus", "läuft der vorletzte Song, schaltet sich Autoplay ein (wenn keine Endlosschleife an ist)", d.keep_music !== false);
  html += swRow("no_dupes", "Doppelte Songs verhindern", "Gäste können nichts wünschen, was schon in der Liste ist oder in den letzten 3 Stunden lief", d.no_dupes !== false);
  html += swRow("box_sounds", "Party-Töne auf dem Lautsprecher", "Bier und Buh beim Vordrängeln auch über die Box, die der Fernseher zeigt", d.box_sounds !== false);
  html += '<div class="shh gsh">TV-Anzeige</div>';
  const off = typeof d.lyr_offset === "number" ? d.lyr_offset : 0.5;
  html += '<div class="nrow" data-k="lyr_offset"><span class="r1">Songtext-Versatz<small>+ = Text früher, − = später</small></span><span class="stp">' +
    '<button data-d="-0.1" aria-label="später">−</button><b>' + (off > 0 ? "+" : "") + off.toFixed(1) + '</b><button data-d="0.1" aria-label="früher">+</button></span><span class="un">Sek.</span></div>';
  const lm = d.tv_lite || "auto";
  html += '<div class="segrow"><span class="r1">Darstellung</span><span class="seg" data-k="tv_lite">' +
    [["auto", "Automatisch"], ["off", "Volle Optik"], ["on", "Spar-Modus"]].map(([v, t]) => '<button data-v="' + v + '"' + (lm === v ? ' class="on"' : "") + ">" + t + "</button>").join("") +
    '</span><span class="r2">Spar-Modus: ohne unscharfes Cover und Animationen – für langsame Geräte (Automatisch = nur Raspberry Pi)</span></div>';
  const dm = d.tv_dim || "off";
  html += '<div class="segrow"><span class="r1">TV-Helligkeit</span><span class="seg" data-k="tv_dim">' +
    [["off", "Normal"], ["dim", "Gedimmt"], ["night", "Nacht"]].map(([v, t]) => '<button data-v="' + v + '"' + (dm === v ? ' class="on"' : "") + ">" + t + "</button>").join("") +
    '</span><span class="r2">Für dunkle Räume: Schrift, Cover und QR-Code leiser, keine Glow-Effekte. Gilt für alle TV-Anzeigen und bleibt gespeichert.</span></div>';
  html += swRow("countdown", "Silvester-Countdown", "31.12. ab 18 Uhr neben der Uhr, die letzte Minute groß, um Mitternacht Feuerwerk", d.countdown !== false) +
    '<button class="act" id="cdTest">🎆 Countdown am Fernseher ausprobieren</button>';
  html += '<div class="shh gsh">Party zurücksetzen</div>' +
    '<div class="rsrow"><button class="act rsb" data-r="drinks">🍺 Getränke-Ranking</button><button class="act rsb" data-r="wishes">🎵 Wünsche</button></div>' +
    '<div class="rshint">Das Getränke-Ranking leert sich sonst von selbst, wenn 12 Stunden nichts bestellt wurde.</div>';
  html += '<div class="shh gsh">Räume · Auto-Beitritt</div>';
  if (!d.rooms_ok) html += '<div class="empty sm">Nur mit Home Assistant (Add-on) möglich</div>';
  else {
    (d.rooms || []).forEach((r, i) => {
      const pl = S.players[r.player], sub = r.forever ? "🔒 dauerhaft aus" : r.locked ? "🔒 gesperrt" + (r.left_min != null ? " · noch " + (r.left_min >= 60 ? Math.floor(r.left_min / 60) + " h " + String(r.left_min % 60).padStart(2, "0") + " min" : r.left_min + " min") : "")
        : (r.motion ? "Bewegung · " : "") + (pl ? pname(pl) : "Lautsprecher fehlt") + (r.enabled === false ? " · aus" : "");
      html += '<div class="rmrow' + (r.locked ? " lk" : "") + '" data-i="' + i + '"><button class="rmed" data-i="' + i + '"><span class="r1">' + esc(r.name) +
        '</span><span class="r2">' + esc(sub) + '</span></button><button class="rmlk' + (r.locked ? " on" : "") + '" data-i="' + i + '" aria-label="Sperren">' + ICON.lock +
        "</button></div>";
    });
    html += '<button class="row addrow" id="rmAdd"><span class="lic">' + ICON.plus + '</span><span class="rm"><span class="r1">Raum hinzufügen</span>' +
      '<span class="r2">Bewegung im Raum → Box spielt die laufende Musik mit</span></span></button>';
  }
  if (window.JT) {  // Hell/Dunkel dieses Geräts (theme.js)
    const cur = JT.get();
    html += '<div class="shh gsh">Darstellung</div><div class="seg" id="thSeg">' + [["dark", "Dunkel"], ["light", "Hell"], ["auto", "Automatisch"]].map(([k, n]) =>
      '<button data-th="' + k + '"' + (k === cur ? ' class="on"' : "") + ">" + n + "</button>").join("") + '</div><div class="rshint">Gilt nur für dieses Gerät. Automatisch richtet sich nach Handy oder Computer.</div>';
  }
  if ((S.allUsers || []).length > 1) {
    const sel = Array.isArray(d.profiles) ? d.profiles : null;
    html += '<div class="shh gsh">Profile in der Suche</div>' + S.allUsers.map(u =>
      '<button class="row srow pfr' + ((sel ? sel.includes(u.user_id) : profDefault(u)) ? " on" : "") + '" data-u="' + esc(u.user_id) + '"><span class="rm"><span class="r1">' +
      esc(profName(u)) + '</span><span class="r2">' + esc(u.username + " · " + (u.role || "")) + '</span></span><span class="gsw"><i></i></span></button>').join("");
  }
  const AMS = window.AndroidMediaSession;
  if (AMS && typeof AMS.phonePlayerState === "function") {  // nur in der Android-App mit Handy-Player
    let ps = {}; try { ps = JSON.parse(AMS.phonePlayerState()); } catch (e) {}
    html += '<div class="shh gsh">Handy als Lautsprecher</div>' +
      '<button class="row srow php' + (ps.on ? " on" : "") + '"><span class="rm"><span class="r1">Dieses Handy als Player</span><span class="r2">' +
      (ps.on ? (ps.pid ? (ps.fmt ? "aktiv · " + esc(ps.fmt) : "aktiv – in Android Auto unter Lautsprecher") : "startet …") : "für Musik im Auto (Android Auto)") +
      '</span></span><span class="gsw"><i></i></span></button>' +
      '<button class="row lrow" id="phpSetup"><span class="rm"><span class="r1">Name des Players</span><span class="r2">so heißt das Handy in Music Assistant</span></span><span class="lic">›</span></button>';
  }
  if (AMS && typeof AMS.getCarPrefs === "function") {  // Auto-Einstellungen dieses Handys (nur Android-App)
    html += '<div class="shh gsh">Handy im Auto</div><div id="carBox"><div class="rshint">lädt …</div></div>';
  }
  html += '<div class="shh gsh">Startseite' + (prof() ? " von " + esc(profName(prof())) : "") + '</div><div id="hoBox"></div>';
  html += '<div class="shh gsh">Lautsprecher' + (prof() ? " von " + esc(profName(prof())) : "") + '</div>' +
    '<div class="rshint">ausgeschaltete erscheinen nicht mehr in der Auswahl</div><div id="hpBox"></div>';
  html += '<div class="shh gsh">Push bei neuen Podcast-Folgen' + (prof() ? " · " + esc(profName(prof())) : "") + '</div><div id="ppBox"><div class="rshint">lädt …</div></div>';
  html += '<div class="shh gsh">Schalter</div><div id="qsBox"><div class="rshint">lädt …</div></div>';
  html += '<div class="shh gsh">Einrichtung</div><div id="boBox"><div class="rshint">lädt …</div></div>';
  html += '<div class="shh gsh">Einrichtung für Sprachbefehle</div><a class="act" href="sprache.html" style="text-decoration:none;color:inherit">🎙️ Sprachbefehle einrichten</a>' +
    '<div class="rshint">Lautsprecher beschreiben und Personen zuordnen – jeder behält seine eigene Stelle im Podcast</div>';
  if (!noLight) html += '<div class="shh gsh">Licht</div><a class="act" href="licht.html" style="text-decoration:none;color:inherit">💡 Lampen einstellen</a>' +
    '<div class="rshint">Effekt, Farbe, Stärke und Feinabgleich je Lampe – auf einer eigenen Seite</div>';
  html += '<div class="shh gsh">Klang-Analyse</div><div id="kaBox"><div class="rshint">lädt …</div></div>';
  html += '<div class="shh gsh">Gastgeber-PIN</div>' +
    '<div class="pinrow"><input class="fi" id="pinIn" type="password" inputmode="numeric" pattern="[0-9]*" maxlength="8" autocomplete="new-password" placeholder="' +
    (d.host_pin ? "Neue PIN (4–8 Ziffern)" : "PIN festlegen (4–8 Ziffern)") + '"><button class="act" id="pinSave">Speichern</button></div>' +
    '<div class="rshint">' + (d.host_pin ? "🔒 Aktiv: Einstellungen nur mit PIN. Wer die Musik mitsteuern möchte, fragt an – du erlaubst es. Gäste-Seite → Logo lange drücken. "
      : "Ohne PIN kann jeder im WLAN die Jukebox öffnen. ") + "Gäste-Seite und TV-Anzeige bleiben frei.</div>" +
    (d.host_pin ? '<div class="rshint" id="codeBox">🔑 <b>Gastgeber-Schlüssel:</b> die lange Kennung, mit der du immer hineinkommst – auch wenn die PIN nach zu vielen Fehlversuchen gesperrt ist. ' +
      (d.host_code ? "Er ist angelegt, wird aber nur beim Erzeugen angezeigt." : "Noch keiner angelegt.") + '</div>' +
      '<button class="act rsb2" id="codeNew">' + (d.host_code ? "Neuen Gastgeber-Schlüssel erzeugen" : "Gastgeber-Schlüssel erzeugen") + '</button>' : "") +
    (d.host_pin ? '<button class="act rsb2" id="pinDel">PIN entfernen</button>' : "") +
    (d.host_pin ? '<div class="shh gsh">Mitsteuern</div><div id="coBox"><div class="rshint">lädt …</div></div>' : "");
  html += '<div class="shh gsh">Klang · ' + esc(pname(S.players[S.pid]) || "Lautsprecher") + '</div><div id="dspBox"><div class="rshint">lädt …</div></div>';
  html += '<div class="shh gsh">Gäste</div>';
  html += '<a class="row lrow" href="party.html"><span class="rm"><span class="r1">Gäste-Seite öffnen</span>' +
    '<span class="r2">zurück über das Jukebox-Logo oben rechts</span></span><span class="lic">›</span></a>';
  if (!L) html += '<div class="empty">' + (P && !P.installed ? "Erst das Party-Plugin installieren" : "Party-Plugin in Music Assistant nicht gefunden") + '</div>';
  else {
    const lim = L.enable_rate_limiting !== false;
    html += swRow("enable_rate_limiting", "Begrenzen", lim ? "jeder Gast hat ein Kontingent" : "unbegrenzt wünschen und vordrängeln", lim);
    html += swRow("enable_add_queue", "Songs wünschen", "Gäste dürfen Songs in die Warteschlange einfügen", L.enable_add_queue !== false);
    html += numRow("add_queue_limit", "Wünsche pro Gast", L.add_queue_limit, "Songs", !lim || L.enable_add_queue === false);
    html += numRow("add_queue_refill_minutes", "+1 Wunsch alle", L.add_queue_refill_minutes, "Min.", !lim || L.enable_add_queue === false);
    html += swRow("enable_boost", "Vordrängeln", "Song springt an den Anfang der Warteschlange", L.enable_boost !== false);
    html += numRow("boost_limit", "Vordrängeln pro Gast", L.boost_limit, "mal", !lim || L.enable_boost === false);
    html += numRow("boost_refill_minutes", "+1 Vordrängeln alle", L.boost_refill_minutes, "Min.", !lim || L.enable_boost === false);
  }
  {  // Sprache dieses Geräts (sonst richtet sie sich nach dem Handy bzw. Browser)
    const cur = (window.JL && JL.lang) || "de";
    html += '<div class="shh gsh" data-noi18n>Sprache · Language</div><div class="seg" data-noi18n style="grid-template-columns:repeat(2,1fr)">' +
      [["de", "Deutsch"], ["en", "English"]].map(([k, n]) => '<button data-setlang="' + k + '"' + (k === cur ? ' class="on"' : "") + ">" + n + "</button>").join("") + "</div>";
  }
  html += '<div class="shh gsh">Projekt</div>' +
    '<a class="row lrow" href="https://paypal.me/stephanstiefermann" target="_blank" rel="noopener"><span class="rm"><span class="r1">☕ Projekt unterstützen</span>' +
    '<span class="r2">freiwillig per PayPal – danke!</span></span><span class="lic">↗</span></a>' +
    // Rückweg für Tester: Meldungen landen als einzelne Einträge bei GitHub, die Anleitung liegt gleich daneben
    '<a class="row lrow" href="https://github.com/pivlersmom/party-jukebox/issues/new" target="_blank" rel="noopener"><span class="rm"><span class="r1">🐞 Fehler melden oder Idee vorschlagen</span>' +
    '<span class="r2">bei GitHub – am besten mit Bildschirmfoto und der Version von unten</span></span><span class="lic">↗</span></a>' +
    '<a class="row lrow" href="https://github.com/pivlersmom/party-jukebox#readme" target="_blank" rel="noopener"><span class="rm"><span class="r1">📖 Anleitung</span>' +
    '<span class="r2">Funktionen, Einrichtung, Geräte</span></span><span class="lic">↗</span></a>';
  {  // Versionen ganz unten: Android-App (falls vorhanden) und Add-on
    const AMS2 = window.AndroidMediaSession; let v = "";
    try { if (AMS2 && typeof AMS2.getAppVersion === "function") v = AMS2.getAppVersion(); } catch (e) {}
    const av = String((window.PJ || {}).version || "");
    if (AMS2 && typeof AMS2.checkUpdate === "function")
      html += '<a class="row lrow" id="appUpd"><span class="rm"><span class="r1">⬇ Nach App-Update suchen</span>' +
        '<span class="r2">lädt die neue Version direkt in die App (nichts in „Downloads“)</span></span></a>';
    if (AMS2 && typeof AMS2.getAppLog === "function")
      html += '<a class="row lrow" id="appLog"><span class="rm"><span class="r1">🩺 Meldungen der App</span>' +
        '<span class="r2">Abbrüche, Aussetzer und Fehler – verständlich erklärt</span></span><span class="lic">›</span></a>';
    if (v || av) html += '<div class="setver">' + [v ? "App " + esc(v) : "", av ? "Add-on " + esc(av) : ""].filter(Boolean).join(" · ") + '</div>';
  }
  html = settingsTabs(html);
  openSheet("settings", html, c => {
    bindSettingsTabs(c);
    c.querySelectorAll("#thSeg button").forEach(b => b.onclick = () => { JT.set(b.dataset.th); c.querySelectorAll("#thSeg button").forEach(x => x.classList.toggle("on", x === b)); });
    loadSwitches(c); paintHomeOrder(c); loadPodPush(c); loadBase(c); loadDsp(c); loadCarPrefs(c); paintHidePlayers(c); loadAnalyse(c);
    const upd = c.querySelector("#appUpd");
    if (upd) upd.onclick = () => { try { window.AndroidMediaSession.checkUpdate(); } catch (e) {} };
    const alog = c.querySelector("#appLog"); if (alog) alog.onclick = () => openAppLog(true);
    c.querySelectorAll(".srow.pfr").forEach(b => b.onclick = () => {
      b.classList.toggle("on");
      const ids = [...c.querySelectorAll(".srow.pfr.on")].map(x => x.dataset.u);
      PJ.profiles = ids; S.users = S.allUsers.filter(u => ids.includes(u.user_id));
      setSave({ profiles: ids });
    });
    const php = c.querySelector(".srow.php");
    if (php) php.onclick = () => { const on = !php.classList.contains("on"); php.classList.toggle("on", on);
      try { window.AndroidMediaSession.setPhonePlayer(on); } catch (e) {} toast(on ? "Handy-Player startet" : "Handy-Player aus"); };
    const phs = c.querySelector("#phpSetup");
    if (phs) phs.onclick = () => { try { window.AndroidMediaSession.openPhonePlayerSetup(); } catch (e) {} };
    c.querySelectorAll(".srow:not(.pfr):not(.php):not(.dspon):not(.carPod):not(.hpl)").forEach(b => b.onclick = () => {
      const k = b.dataset.k, on = !b.classList.contains("on");
      b.classList.toggle("on", on);
      if (k === "effects" || k === "skip_votes" || k === "drinks_on" || k === "countdown" || k === "box_sounds" || k === "no_dupes" || k === "keep_music") setSave({ [k]: on });
      else if (k === "plugin") { b.disabled = true; setSave({ plugin: on ? "on" : "off" }); }
      else setSave({ limits: { [k]: on } });
    });
    c.querySelectorAll(".rmlk").forEach(b => b.onclick = () => {
      const r = setData.rooms[+b.dataset.i]; if (!r) return;
      if (r.locked) { b.disabled = true; setSave({ room_lock: { id: r.id, on: false } }).then(() => toast(r.name + ": Sperre aufgehoben")); return; }
      /* noch offen → fragen: für eine Weile sperren oder dauerhaft aus */
      openSheet("rmlock", '<div class="shh">' + esc(r.name) + ' sperren</div>' +
        '<button class="row lrow act" data-f="0"><span class="rm"><span class="r1">' + (r.lock_entity ? "Sperren" : "Für " + (r.lock_min || 60) + " Min. sperren") +
        '</span><span class="r2">Danach tritt der Raum wieder von selbst bei</span></span></button>' +
        '<button class="row lrow act" data-f="1"><span class="rm"><span class="r1">Dauerhaft aus</span><span class="r2">Kein Auto-Beitritt, bis du die Sperre wieder aufhebst</span></span></button>',
        c2 => c2.querySelectorAll(".act").forEach(x => { x.onclick = () => {
          const f = x.dataset.f === "1"; sheetKind = "settings";   /* danach wieder die Einstellungen zeigen */
          setSave({ room_lock: { id: r.id, on: true, forever: f } }).then(() => toast(r.name + (f ? ": dauerhaft aus" : ": gesperrt")));
        }; }));
    });
    c.querySelectorAll(".rmed").forEach(b => b.onclick = () => openRoom(setData.rooms[+b.dataset.i]));
    const pn = c.querySelector("#pnIn");
    if (pn) {
      const savePn = () => { const v = pn.value.trim(); if (v && v !== (setData.name || "")) { setData.name = v; setFetch({ party_name: v }).then(j => { setData = j; toast("Party-Name gespeichert"); }).catch(e => toast("Nicht gespeichert: " + e.message)); } };
      pn.addEventListener("change", savePn);
      pn.addEventListener("keydown", e => { if (e.key === "Enter") { pn.blur(); } });
    }
    const ra = c.querySelector("#rmAdd"); if (ra) ra.onclick = () => openRoom(null);
    const pinIn = c.querySelector("#pinIn"), pinSave = c.querySelector("#pinSave"), pinDel = c.querySelector("#pinDel");
    const pinPost = (pin) => fetch("party/host/pin", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pin }) })
      .then(r => r.json().then(j => { if (!r.ok || !j.ok) throw new Error(j.error || ("HTTP " + r.status)); return j; }));
    if (pinSave) pinSave.onclick = () => {
      const v = pinIn.value.trim();
      if (!/^\d{4,8}$/.test(v)) { toast("PIN: 4 bis 8 Ziffern"); pinIn.focus(); return; }
      pinSave.disabled = true;
      pinPost(v).then(j => { setData.host_pin = true; if (j.code) setData.host_code = true; toast("🔒 Gastgeber-PIN gespeichert – andere Geräte sind abgemeldet"); renderSettings(); if (j.code) showCode(j.code); })
        .catch(e => toast("Nicht gespeichert: " + e.message)).finally(() => { pinSave.disabled = false; });
    };
    if (pinIn) pinIn.addEventListener("keydown", e => { if (e.key === "Enter") pinSave.click(); });
    /* Gastgeber-Schlüssel: wird nur einmal gezeigt (gespeichert ist nur sein Prüfwert) – darum groß und mit Hinweis */
    const showCode = code => { const b = document.querySelector("#codeBox"); if (!b) return;
      b.innerHTML = '🔑 <b>Dein Gastgeber-Schlüssel – jetzt notieren:</b><div style="font:700 22px/1.6 ui-monospace,monospace;letter-spacing:.08em;color:var(--txt,#fff);user-select:all">' + esc(code) +
        "</div>Er wird nur dieses eine Mal angezeigt. Mit ihm kommst du immer hinein, auch wenn die PIN gesperrt ist."; b.scrollIntoView({ block: "center" }); };
    const codeNew = c.querySelector("#codeNew");
    if (codeNew) codeNew.onclick = () => {
      if (setData.host_code && codeNew.dataset.ok !== "1") { codeNew.dataset.ok = "1"; codeNew.textContent = "Wirklich? Der alte gilt dann nicht mehr";
        setTimeout(() => { if (codeNew.isConnected) { codeNew.dataset.ok = ""; codeNew.textContent = "Neuen Gastgeber-Schlüssel erzeugen"; } }, 3000); return; }
      fetch("party/host/code", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).then(r => r.json())
        .then(j => { if (!j.ok) throw new Error(j.error || "Fehler"); setData.host_code = true; codeNew.dataset.ok = ""; codeNew.textContent = "Neuen Gastgeber-Schlüssel erzeugen"; showCode(j.code); })
        .catch(e => toast("Nicht erzeugt: " + e.message));
    };
    if (pinDel) pinDel.onclick = () => {
      if (pinDel.dataset.ok !== "1") { pinDel.dataset.ok = "1"; pinDel.textContent = "Wirklich entfernen?"; pinDel.classList.add("danger");
        setTimeout(() => { if (pinDel.isConnected) { pinDel.dataset.ok = ""; pinDel.textContent = "PIN entfernen"; pinDel.classList.remove("danger"); } }, 3000); return; }
      pinPost("").then(() => { setData.host_pin = false; toast("Gastgeber-PIN entfernt"); renderSettings(); }).catch(e => toast("Fehler: " + e.message));
    };
    const cdT = c.querySelector("#cdTest"); if (cdT) cdT.onclick = () => setSave({ countdown_test: true }).then(() => toast("Schau zum Fernseher, gleich geht es los"));
    c.querySelectorAll(".rsb").forEach(b => b.onclick = () => {
      const k = b.dataset.r;
      if (b.dataset.ok !== "1") { b.dataset.ok = "1"; const t0 = b.textContent; b.textContent = "Wirklich löschen?"; b.classList.add("danger");
        setTimeout(() => { if (b.isConnected) { b.dataset.ok = ""; b.textContent = t0; b.classList.remove("danger"); } }, 3000); return; }
      setSave({ reset: k }).then(() => toast(k === "drinks" ? "Getränke-Ranking zurückgesetzt" : "Wünsche zurückgesetzt"));
    });
    const inst = c.querySelector("#plInst");
    if (inst) inst.onclick = () => { inst.disabled = true; inst.textContent = "Installiere …"; setSave({ plugin: "install" }); };
    c.querySelectorAll(".seg[data-k] button").forEach(b => b.onclick = () => {
      const seg = b.closest(".seg"), k = seg.dataset.k;
      seg.querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b));
      setData[k] = b.dataset.v; setSave({ [k]: b.dataset.v });
    });
    c.querySelectorAll(".nrow:not(.dis) .stp button").forEach(b => b.onclick = () => {
      const row = b.closest(".nrow"), k = row.dataset.k, el = row.querySelector("b");
      if (k === "lyr_offset") {
        const v = Math.max(-8, Math.min(8, Math.round(((typeof setData.lyr_offset === "number" ? setData.lyr_offset : 0.5) + (+b.dataset.d)) * 10) / 10));
        setData.lyr_offset = v; el.textContent = (v > 0 ? "+" : "") + v.toFixed(1);
        later(() => setSave({ lyr_offset: v }), 700, "setlyr");
        return;
      }
      const v = Math.max(k.endsWith("minutes") ? 1 : 0, Math.min(999, (parseInt(el.textContent, 10) || 0) + (+b.dataset.d)));
      el.textContent = v;
      setData.limits[k] = v;
      later(() => setSave({ limits: { [k]: v } }), 700, "set" + k);
    });
  });
}
/* Raum bearbeiten */
let haEnt = null;
async function openRoom(r) {
  const isNew = !r;
  r = Object.assign({ id: "r" + Date.now(), name: "", player: "", sensor: "", lock_entity: "", cond: "", leave_min: 5, lock_min: 60, enabled: true }, r || {});
  if (!haEnt) { try { haEnt = await (await fetch("party/ha/entities", { cache: "no-store" })).json(); } catch (e) { haEnt = { sensors: [], switches: [] }; } }
  const opt = (list, cur, none) => (none ? '<option value="">' + esc(none) + "</option>" : "") +
    list.map(x => '<option value="' + esc(x.id) + '"' + (x.id === cur ? " selected" : "") + ">" + esc(x.name) + "</option>").join("") +
    (cur && !list.some(x => x.id === cur) ? '<option value="' + esc(cur) + '" selected>' + esc(cur) + "</option>" : "");
  const players = playerList().map(p => ({ id: p.player_id, name: pname(p) }));
  const html = '<div class="shh">' + (isNew ? "Raum hinzufügen" : "Raum bearbeiten") + "</div>" +
    '<label class="fl">Name</label><input class="fi" id="rName" maxlength="40" placeholder="z. B. Küche" value="' + esc(r.name) + '">' +
    '<label class="fl">Lautsprecher</label><select class="fi" id="rPl">' + opt(players, r.player, "– wählen –") + "</select>" +
    '<label class="fl">Bewegungsmelder</label><select class="fi" id="rSe">' + opt(haEnt.sensors || [], r.sensor, (haEnt.sensors || []).length ? "– wählen –" : "keine gefunden") + "</select>" +
    numRow("leave_min", "Trennen nach … ohne Bewegung", r.leave_min, "Min.") +
    numRow("lock_min", "Sperre dauert", r.lock_min, "Min.", !!r.lock_entity) +
    '<label class="fl">Sperr-Schalter in Home Assistant <small>(optional, z. B. für Alexa)</small></label><select class="fi" id="rLk">' + opt(haEnt.switches || [], r.lock_entity, "– keiner (Sperre im Add-on) –") + "</select>" +
    '<label class="fl">Nur wenn <small>(optional, z. B. sensor.ladestation=charging)</small></label><input class="fi" id="rCo" placeholder="entity=zustand" value="' + esc(r.cond) + '">' +
    swRow("enabled", "Auto-Beitritt aktiv", "aus = Raum bleibt gespeichert, macht aber nichts", r.enabled !== false) +
    '<button class="act pri" id="rSave">Speichern</button>' + (isNew ? "" : '<button class="act danger" id="rDel">Raum löschen</button>') +
    '<button class="act ghost" id="rBack">Zurück</button>';
  openSheet("room", html, c => {
    c.querySelectorAll(".nrow .stp button").forEach(b => b.onclick = () => {
      const row = b.closest(".nrow"); if (row.classList.contains("dis")) return;
      const k = row.dataset.k, el = row.querySelector("b");
      const step = k === "lock_min" ? 15 : 1, min = k === "lock_min" ? 15 : 0;
      el.textContent = Math.max(min, Math.min(k === "lock_min" ? 1440 : 240, (parseInt(el.textContent, 10) || 0) + (+b.dataset.d) * step));
    });
    c.querySelector('.srow[data-k="enabled"]').onclick = e => e.currentTarget.classList.toggle("on");
    c.querySelector("#rLk").onchange = e => c.querySelector('.nrow[data-k="lock_min"]').classList.toggle("dis", !!e.target.value);
    c.querySelector("#rBack").onclick = () => renderSettings();
    const list = () => (setData.rooms || []).map(x => ({ id: x.id, name: x.name, player: x.player, sensor: x.sensor, lock_entity: x.lock_entity, cond: x.cond,
      leave_min: x.leave_min, lock_min: x.lock_min, enabled: x.enabled }));
    c.querySelector("#rSave").onclick = () => {
      const nr = { id: r.id, name: c.querySelector("#rName").value.trim() || "Raum", player: c.querySelector("#rPl").value, sensor: c.querySelector("#rSe").value,
        lock_entity: c.querySelector("#rLk").value, cond: c.querySelector("#rCo").value.trim(),
        leave_min: parseInt(c.querySelector('.nrow[data-k="leave_min"] b').textContent, 10) || 0,
        lock_min: parseInt(c.querySelector('.nrow[data-k="lock_min"] b').textContent, 10) || 60,
        enabled: c.querySelector('.srow[data-k="enabled"]').classList.contains("on") };
      if (!nr.player || !nr.sensor) { toast("Lautsprecher und Bewegungsmelder wählen"); return; }
      const l = list(), i = l.findIndex(x => x.id === nr.id);
      if (i >= 0) l[i] = nr; else l.push(nr);
      sheetKind = "settings"; setSave({ rooms: l });
    };
    const del = c.querySelector("#rDel");
    if (del) del.onclick = () => { sheetKind = "settings"; setSave({ rooms: list().filter(x => x.id !== r.id) }); };
  });
}
async function setSave(body) {
  try { setData = await setFetch(body); toast("Gespeichert"); }
  catch (e) { toast("Nicht gespeichert: " + e.message); try { setData = await setFetch(); } catch (x) {} }
  if (sheetKind === "settings") renderSettings();
}
$("#setBtn").onclick = async () => {
  try { setData = await setFetch(); } catch (e) { setData = null; toast("Einstellungen nicht erreichbar"); return; }
  renderSettings();
};

/* ---------- Suche ---------- */
const TYPES = { all: ["track", "artist", "album", "playlist"], track: ["track"], artist: ["artist"], album: ["album"], playlist: ["playlist"],
  radio: ["radio"], podcast: ["podcast"], audiobook: ["audiobook"] };
const LABEL = { track: "Titel", artist: "Künstler", album: "Alben", playlist: "Playlists", radio: "Radio", podcast: "Podcasts", audiobook: "Hörbücher" };
const RKEY = { track: "tracks", artist: "artists", album: "albums", playlist: "playlists", radio: "radio", podcast: "podcasts", audiobook: "audiobooks" };
/* Direkt abspielbar (Antippen = Abspiel-Menü); alles andere wird geöffnet */
const PLAYABLE = ["track", "radio", "audiobook", "podcast_episode"];
const dateOf = it => { const d = it && it.metadata && it.metadata.release_date; return d ? new Date(d) : null; };
/* Anbieter liefern manchmal "&amp;" statt "&" */
const unent = t => String(t == null ? "" : t).replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&#0?39;|&apos;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">");
/*
 * Quelle anzeigen (Tidal, Spotify [Konto], TuneIn, Radio Browser …): Namen der Anbieter einmal von MA holen.
 * Bibliotheks-Einträge zeigen, bei welchen Anbietern sie liegen.
 */
S.provName = {}; S.provDom = {};
function loadProviders() {
  cmd("providers", {}, 15000).then(l => {
    S.plProv = [];
    (l || []).forEach(p => { const id = p.instance_id || p.lookup_key; if (id) { S.provName[id] = p.name || p.domain || id; if (p.type === "music") S.provDom[id] = p.domain || id; }
      // Anbieter, bei denen man Playlists anlegen kann (Spotify, Tidal, MA-eigene Playlists …)
      if (id && p.type === "music" && (p.supported_features || []).some(f => String(f).indexOf("playlist_create") === 0)) S.plProv.push({ id, name: p.name || p.domain || id, domain: p.domain || "", builtin: /builtin/i.test((p.domain || "") + id) });
      // Radio-Anbieter merken: Radiosender sollen in „Zuletzt gespielt“ trotz Konto-Filter erscheinen
      if (id && /radio|tunein|builtin/i.test((p.domain || "") + " " + id)) { S.radioProv = S.radioProv || []; if (!S.radioProv.includes(id)) S.radioProv.push(id); } });
    if (S.home) loadRecent();
    if (S.items && S.items.length) renderItems();                    // Anbieter-Logos in der Warteschlange nachtragen
    if (S.favMode && !(S.nav && S.nav.length)) paintFav();
  }).catch(() => {});
}
function provIds(it) {
  return !it ? [] : it.provider && it.provider !== "library" ? [it.provider]
    : (it.provider_mappings || []).map(m => m && (m.provider_instance || m.provider_domain)).filter(Boolean);
}
function provOf(it) {
  if (!it) return "";
  const ids = provIds(it);
  const names = [...new Set(ids.map(id => S.provName[id] || (/^[a-z_]+$/.test(id) ? id.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()) : "")).filter(Boolean))];
  return names.slice(0, 2).join(" + ");
}
/*
 * Lernkarte: Anbieter als Logo statt als Text
 * Der Name mit Konto („Spotify [Konto]“) nahm in schmalen Zeilen dem Titel den Platz weg. Darum steht dort nur noch das Logo,
 * das Music Assistant selbst mitliefert (providers/icon). Gibt es bei einem Dienst mehrere Konten, sitzt an der Ecke ein kleines
 * Profilbild: Wem gehört das Konto? Das steht in Music Assistant beim Benutzer (freigegebene Musikquellen = provider_filter).
 * Der volle Name bleibt als Hinweis am Logo (Maus darüber, Vorlese-Funktion).
 */
const PICON = {}, PICON_WAIT = {}, PICON_FB = {
  spotify:'<svg viewBox="0 0 24 24" fill="#1db954"><path d="M12 0C5.4 0 0 5.4 0 12s5.4 12 12 12 12-5.4 12-12S18.66 0 12 0zm5.521 17.34c-.24.359-.66.48-1.021.24-2.82-1.74-6.36-2.101-10.561-1.141-.418.122-.779-.179-.899-.539-.12-.421.18-.78.54-.9 4.56-1.021 8.52-.6 11.64 1.32.42.18.479.659.301 1.02zm1.44-3.3c-.301.42-.841.6-1.262.3-3.239-1.98-8.159-2.58-11.939-1.38-.479.12-1.02-.12-1.14-.6-.12-.48.12-1.021.6-1.141C9.6 9.9 15 10.561 18.72 12.84c.361.181.54.78.241 1.2zm.12-3.36C15.24 8.4 8.82 8.16 5.16 9.301c-.6.179-1.2-.181-1.38-.721-.18-.601.18-1.2.72-1.381 4.26-1.26 11.28-1.02 15.721 1.621.539.3.719 1.02.419 1.56-.299.421-1.02.599-1.559.3z"/></svg>',
  tidal:'<svg viewBox="0 0 24 24" fill="#fff"><path d="M12.012 3.992L8.008 7.996 4.004 3.992 0 7.996l4.004 4.004 4.004-4.004 4.004 4.004 4.004-4.004zM8.008 16.004l-4.004-4.004L0 16.004 4.004 20l4.004-4.004L12.012 20l4.004-3.996-4.004-4.004z"/></svg>',
  youtube:'<svg viewBox="0 0 24 24" fill="#ff0000"><path d="M23.495 6.205a3.007 3.007 0 0 0-2.088-2.088c-1.87-.501-9.396-.501-9.396-.501s-7.507-.01-9.396.501A3.007 3.007 0 0 0 .527 6.205a31.247 31.247 0 0 0-.522 5.805 31.247 31.247 0 0 0 .522 5.783 3.007 3.007 0 0 0 2.088 2.088c1.868.502 9.396.502 9.396.502s7.506 0 9.396-.502a3.007 3.007 0 0 0 2.088-2.088 31.247 31.247 0 0 0 .5-5.783 31.247 31.247 0 0 0-.5-5.805zM9.609 15.601V8.408l6.264 3.602z"/></svg>'
};
PICON_FB.filesystem = '<svg viewBox="0 0 24 24" fill="#ffca45"><path d="M10 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-8z"/></svg>';
const isLightUi = () => !!(window.JT && JT.light());
/* Hell/Dunkel gewechselt: Logos in der passenden Farbe neu holen (Tidal ist im dunklen Modus weiß) */
window.addEventListener("jb-theme", () => { Object.keys(PICON).forEach(k => delete PICON[k]); renderItems(); });
const provDom = id => S.provDom[id] || String(id || "").split("--")[0];
function provImg(dom) {
  if (PICON[dom]) return '<img alt="" src="' + esc(PICON[dom]) + '">';
  const k = Object.keys(PICON_FB).find(x => dom.indexOf(x) >= 0);
  return k ? '<img alt="" src="data:image/svg+xml;charset=utf-8,' + encodeURIComponent(PICON_FB[k].replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace('fill="#fff"', isLightUi() ? 'fill="#111"' : 'fill="#fff"')) + '">' : "";   // als Bild: sonst färbt das Design der Seite das Logo um
}
function loadIcon(dom) {
  if (!dom || PICON[dom] !== undefined || PICON_WAIT[dom] || !S.ready) return;
  PICON_WAIT[dom] = 1;
  cmd("providers/icon", { provider: dom, variant: isLightUi() ? "default" : "dark" }, 15000).then(d => d || cmd("providers/icon", { provider: dom }, 15000)).then(d => {
    d = d ? String(d) : "";
    if (d.indexOf("<svg") >= 0 && d.indexOf("data:") !== 0) d = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(d);
    PICON[dom] = d.indexOf("data:image/") === 0 ? d : "";
  }, () => { PICON[dom] = ""; }).then(() => {
    delete PICON_WAIT[dom];
    if (PICON[dom]) document.querySelectorAll('.pvi[data-p="' + dom.replace(/[^\w-]/g, "") + '"] .pvl').forEach(e => { e.className = "pvl"; e.innerHTML = provImg(dom); });
  });
}
/* Wem gehört dieses Konto? Benutzer, der es als Einziger freigegeben hat; sonst der Name in Klammern; sonst der einzige ohne Einschränkung */
function provOwner(id) {
  const us = (S.allUsers || []).filter(profDefault), has = us.filter(u => (u.provider_filter || []).includes(id));
  if (has.length === 1) return has[0];
  const m = /\[(.+?)\]/.exec(S.provName[id] || ""), nm = m && m[1].trim().toLowerCase();
  const hit = nm && us.find(u => [u.username, u.display_name].some(x => x && String(x).toLowerCase() === nm));
  if (hit) return hit;
  const free = us.filter(u => !(u.provider_filter || []).length);
  return !has.length && free.length === 1 ? free[0] : null;
}
function provIcons(ids) {
  const seen = new Set(), out = [];
  ids.forEach(id => {
    const dom = provDom(id), many = Object.keys(S.provDom).filter(x => S.provDom[x] === dom).length > 1;
    const key = many ? id : dom; if (!dom || seen.has(key) || out.length >= 3) return;
    seen.add(key); loadIcon(dom);
    const name = S.provName[id] || dom.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()), img = provImg(dom);
    let who = "";
    if (many) {
      const u = provOwner(id), m = /\[(.+?)\]/.exec(name);
      who = u ? profAvatar(u, "pvu") : m ? '<span class="pav pvu">' + esc(m[1].trim().slice(0, 1).toUpperCase()) + "</span>" : "";
    }
    out.push('<span class="pvi' + (who ? " two" : "") + '" data-p="' + esc(dom.replace(/[^\w-]/g, "")) + '" role="img" title="' + esc(name) + '" aria-label="' + esc(name) + '"><span class="pvl' + (img ? "" : " txt") + '">' +
      (img || esc(name.replace(/\s*\[.*$/, ""))) + "</span>" + who + "</span>");
  });
  return out.length ? '<span class="pvs">' + out.join("") + "</span>" : "";
}
/* In der Warteschlange zählt, woher der Titel wirklich gespielt wird (streamdetails) – sonst, wo es ihn gibt */
function queueProv(q) { const sd = q && q.streamdetails; return provIcons(sd && sd.provider ? [sd.provider] : provIds(q && q.media_item)); }
/* Zweite Zeile als HTML: der Anbieter (Tidal, Spotify …) steht fest am Ende und wird nie abgeschnitten –
   bei langen Titeln kürzt nur der Text davor (…) */
function subSpan(it) {
  const base = subBase(it), pv = provIcons(provIds(it)), kt = ktSlot(it);
  if (!pv && !kt) return '<span class="r2">' + esc(base) + "</span>";
  return '<span class="r2 r2p">' + (base ? '<span class="r2t">' + esc(base) + "</span>" : "") + pv + kt + "</span>";
}
/* Tempo und Tonart auch in Suche, Alben und Playlists: jede Titel-Zeile bekommt einen Platz für das Schild.
   Bekannte Werte stehen sofort da, unbekannte werden kurz darauf gesammelt beim Add-on erfragt (ktFill). */
const KT_ASK = new Map();   // Titel-Adresse → Liste [Anbieter, Nummer]
let ktTimer = 0;
function ktSlot(it) {
  if (!it || it.media_type !== "track" || !it.uri) return "";
  const q = { media_item: it }, has = tagOf(q);
  if (!has) {
    const keys = [[it.provider, it.item_id]].concat((it.provider_mappings || []).map(x => [x.provider_instance, x.item_id]))
      .filter(k => k[0] && k[1] != null && k[0] !== "library");
    const old = TAGS.get(it.uri);
    if (keys.length && !(old && Date.now() - old.miss < 120000)) { KT_ASK.set(it.uri, keys.slice(0, 8)); clearTimeout(ktTimer); ktTimer = setTimeout(ktFill, 350); }
  }
  return '<span class="kts" data-kt="' + esc(it.uri) + '">' + (has ? tagHtml(q) : "") + "</span>";
}
function ktFill() {
  const ask = {}; let n = 0;
  KT_ASK.forEach((k, id) => { if (n++ < 150) { ask[id] = k; KT_ASK.delete(id); } });
  if (!n) return;
  if (KT_ASK.size) { clearTimeout(ktTimer); ktTimer = setTimeout(ktFill, 400); }   // lange Listen: der Rest kommt gleich danach
  fetch("party/tags", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ items: ask, quiet: true }) })   // quiet: Suchtreffer sollen den Analyse-Helfer nicht anstoßen
    .then(r => r.ok ? r.json() : null).then(d => {
      const got = (d && d.tags) || {};
      Object.keys(ask).forEach(id => TAGS.set(id, got[id] || { miss: Date.now() }));
      document.querySelectorAll(".kts[data-kt]").forEach(el => {
        const t = got[el.getAttribute("data-kt")];
        if (t && !el.firstChild) el.innerHTML = tagHtml({ media_item: { uri: el.getAttribute("data-kt") } });
      });
      fitMarks();
    }).catch(() => {});
}
function subOf(it) {
  const base = subBase(it), pv = provOf(it);
  return pv && !base.includes(pv) ? (base ? base + " · " + pv : pv) : base;
}
/*
 * Lernkarte: Hörfortschritt (Podcast-Folgen, Hörbücher)
 * MA merkt sich pro Folge, wie weit gehört wurde (resume_position_ms) und ob sie fertig ist (fully_played).
 * Angezeigt wird "noch 12 min" + ein dünner Fortschrittsbalken unter dem Titel, fertige Folgen mit "✓ gehört".
 */
/* Fortschritt, den das Add-on mitschreibt (MA zeigt ihn nur dem jeweiligen Benutzer) – party/progress */
let PROG = {};
async function loadProg() { try { const r = await fetch("party/progress", { cache: "no-store" }); if (r.ok) PROG = await r.json() || {}; } catch (e) {} }
loadProg();
function doneOf(it) { const p = it && PROG[it.uri]; return !!(it && (it.fully_played || (p && p[2]))); }
function durOf(it) { const p = it && PROG[it.uri]; return (it && it.duration) || (p && p[1]) || 0; }
function resumeOf(it) {
  if (!it || doneOf(it)) return 0;
  const p = PROG[it.uri], dur = durOf(it);
  const pos = Math.max((it.resume_position_ms || 0) / 1000, p ? p[0] : 0);
  return pos > 0 && dur && pos < dur - 5 ? pos : 0;
}
function prog(it) {
  if (!it || (it.media_type !== "podcast_episode" && it.media_type !== "audiobook")) return "";
  const r = resumeOf(it), done = doneOf(it), pct = done ? 100 : r ? Math.round(r / durOf(it) * 100) : 0;
  return pct ? '<span class="epbar' + (done ? " done" : "") + '"><i style="width:' + pct + '%"></i></span>' : "";
}
function subBase(it) {
  const t = it.media_type;
  if (t === "track") return [artistsOf(it), it.album && it.album.name].filter(Boolean).join(" · ");
  if (t === "album") return [artistsOf(it), it.year].filter(Boolean).join(" · ") || "Album";
  if (t === "artist") return "Künstler";
  if (t === "playlist") return it.owner ? "Playlist · " + it.owner : "Playlist";
  if (t === "radio") return "Radiosender";
  if (t === "podcast") return ["Podcast", unent(it.publisher)].filter(Boolean).join(" · ");
  if (t === "podcast_episode" || t === "audiobook") { const d = t === "podcast_episode" ? dateOf(it) : null, r = resumeOf(it);
    const head = t === "audiobook" ? ["Hörbuch", (it.authors || []).join(", ")].filter(Boolean).join(" · ") : "";
    return [head, d && !isNaN(d) ? d.toLocaleDateString("de-DE", { day: "numeric", month: "short", year: "numeric" }) : "",
      doneOf(it) ? "✓ gehört" : r ? "noch " + Math.max(1, Math.round((durOf(it) - r) / 60)) + " min" : (it.duration ? fmt(it.duration) : "")].filter(Boolean).join(" · "); }
  return "";
}
/*
 * Lernkarte: „Zuletzt gesucht“
 * Die letzten fünf Suchen stehen unter dem leeren Suchfeld, je Person und auf diesem Gerät. Gemerkt wird das Suchwort, nicht die Trefferliste –
 * beim Antippen wird frisch gesucht. Beim Tippen sucht JUKEIT schon mit halben Wörtern; damit „deut“ nicht im Verlauf landet, zählt eine Suche
 * erst mit Enter, Sprache, Antippen eines Treffers oder wenn die Treffer 4 Sekunden stehen.
 */
const HIST_MAX = 5, histKey = () => "jb_hist_" + favUid();
function histGet() { try { const l = JSON.parse(ls.get(histKey()) || "[]"); return Array.isArray(l) ? l.filter(x => x && x.q) : []; } catch (e) { return []; } }
function histAdd(q) {
  clearTimeout(timers.hist); q = String(q || "").trim(); if (q.length < 2) return;
  const low = q.toLowerCase(), now = Date.now();
  const l = histGet().filter(x => { const o = x.q.toLowerCase(); return o !== low && !(low.startsWith(o) && now - x.t < 60000); });   // gerade eben erst halb getippt: ersetzen
  ls.set(histKey(), JSON.stringify([{ q, t: now }].concat(l).slice(0, HIST_MAX)));
}
function histHtml() {
  const l = histGet(); if (!l.length) return "";
  return '<div class="sec hist"><div class="sech"><span>Zuletzt gesucht</span></div>' + l.map((x, i) =>
    '<div class="hrw"><button class="hq" data-h="' + i + '">' + HIST_ICO + "<span>" + esc(x.q) + '</span></button><button class="ib hx" data-h="' + i + '" aria-label="Aus dem Verlauf entfernen">' + ICON.x + "</button></div>").join("") + "</div>";
}
const HIST_ICO = '<svg viewBox="0 0 24 24"><path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1L3.5 8.4M3.5 4v4.4h4.4M12 7.5V12l3 2"/></svg>';
async function doSearch(now) {
  navReset(); clearTimeout(timers.hist);
  const term = $("#q").value.trim(), box = $("#sRes");
  $("#qClr").hidden = !term;
  const seq = ++S.sSeq;
  if (term.length < 2) { S.sRes = null; renderHome(); return; }
  if (!S.ready) { box.innerHTML = '<div class="empty">Keine Verbindung zu Music Assistant</div>'; return; }
  box.innerHTML = '<div class="spin"></div>';
  try {
    // Quellen des Profils + Bibliothek: was schon in der Bibliothek liegt, liefert MA nur als Bibliotheks-Eintrag
    const pv = profProv("providers"); if (pv.providers) pv.providers = pv.providers.concat("library");
    const r = await cmdP("music/search", Object.assign({ search_query: term, media_types: TYPES[S.filter], limit: S.filter === "all" ? 10 : 40 }, pv), 25000);
    if (seq !== S.sSeq) return;
    S.sRes = r || {}; renderResults();
    if (Object.values(S.sRes).some(a => Array.isArray(a) && a.length)) { if (now === true) histAdd(term); else later(() => histAdd(term), 4000, "hist"); }
  } catch (e) {
    if (seq !== S.sSeq) return;
    box.innerHTML = '<div class="empty">Suche fehlgeschlagen: ' + esc(errText(e)) + "</div>";
  }
}
function renderResults() {
  if (S.nav && S.nav.length) { renderNav(); return; }
  if (S.favMode) { renderFav(); return; }
  const r = S.sRes, box = $("#sRes"); S.sItems = [];
  if (!r) { renderHome(); return; }
  const all = S.filter === "all";
  let html = "";
  TYPES[S.filter].forEach(k => {
    const arr = (r[RKEY[k]] || []).filter(x => x && x.uri);
    if (!arr.length) return;
    const max = all ? (k === "track" ? 6 : 4) : arr.length;
    html += '<div class="sec"><div class="sech"><span>' + LABEL[k] + "</span>" +
      (all && arr.length > max ? '<button class="more" data-f="' + k + '">Alle anzeigen</button>' : "") + "</div>";
    arr.slice(0, max).forEach(it => {
      const i = S.sItems.push(it) - 1;
      html += '<button class="row" data-i="' + i + '">' + thumb(imgUrl(it, 120), it.media_type === "artist" ? "round" : "") +
        '<span class="rm"><span class="r1">' + favMark(it) + esc(it.name) + '</span>' + subSpan(it) + '' + prog(it) + '</span><span class="go">' + ICON.dots + "</span></button>";
    });
    html += "</div>";
  });
  box.innerHTML = html || '<div class="empty">Nichts gefunden</div>';
}
function setFilter(f) {
  S.filter = f;
  const own = document.querySelectorAll("#chips .chip:not([data-copy])");
  own.forEach(c => c.classList.toggle("on", c.dataset.f === f));
  own.forEach(c => { if (c.dataset.f === f && $("#chips")._go) $("#chips")._go(c, true); });
  doSearch();
  $("#v-search").scrollTop = 0;
}
/* Suchergebnisse: quer wischen wechselt den Filter (Alles, Titel, Künstler …) · Favoriten-Liste: den Musikdienst */
const favProvs = () => [...document.querySelectorAll(".favchips .chip[data-p]")].map(b => b.dataset.p);
const inSearch = () => !!S.sRes && !(S.nav && S.nav.length) && $("#q").value.trim().length > 1 && $("#chips").offsetHeight > 0;
swipeTabs($("#v-search"), () => inSearch() || favProvs().length > 1, () => [$("#sRes")], dir => {
  if (favProvs().length > 1) { S.favProv = around(favProvs(), S.favProv || "", dir); paintFav(); $("#v-search").scrollTop = 0; return; }
  setFilter(around([...document.querySelectorAll("#chips .chip:not([data-copy])")].map(c => c.dataset.f), S.filter, dir));
});
$("#q").addEventListener("input", () => later(doSearch, 800, "search"));
$("#q").addEventListener("keydown", e => { if (e.key === "Enter") { clearTimeout(timers.search); doSearch(true); $("#q").blur(); } });
$("#qClr").onclick = () => { $("#q").value = ""; doSearch(); $("#q").focus(); };
/*
 * Lernkarte: Sprachsuche (🎤 rechts im Suchfeld)
 * In der App: Android-Spracherkennung (Google) über die Brücke, das Ergebnis kommt per window.voiceResult zurück.
 * Im Browser (Chrome, Safari): eingebaute Web-Spracherkennung. Gibt es keins von beiden, bleibt der Knopf weg.
 */
(function () {
  const A = window.AndroidMediaSession, SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const app = !!(A && A.voiceSearch), b = $("#qMic");
  if (!b || (!app && !SR)) return;
  b.hidden = false; b.parentNode.classList.add("hasMic");
  b.onclick = () => {
    b.classList.add("on");
    if (app) { try { A.voiceSearch(); } catch (e) { b.classList.remove("on"); } return; }
    const r = new SR(); r.lang = (window.JL && JL.lang === "en") ? (navigator.language || "en-US") : "de-DE"; r.interimResults = false; r.maxAlternatives = 1;
    r.onresult = e => voiceResult(e.results[0][0].transcript);
    r.onerror = e => toast("🎤 " + (e.error === "not-allowed" ? "Mikrofon nicht erlaubt" : "Nichts verstanden"));
    r.onend = () => b.classList.remove("on");
    try { r.start(); } catch (e) { b.classList.remove("on"); }
  };
})();
function voiceResult(t) {
  $("#qMic").classList.remove("on");
  t = String(t || "").trim(); if (!t) return;
  $("#q").value = t; clearTimeout(timers.search); doSearch(true);
}
window.voiceResult = voiceResult;
$("#chips").onclick = e => { const c = e.target.closest(".chip"); if (c) setFilter(c.dataset.f); };
wheel($("#chips"), b => setFilter(b.dataset.f));
$("#sRes").onclick = e => {
  if (e.target.closest(".bback")) { history.back(); return; }
  if (e.target.closest(".bfav")) { const n = S.nav[S.nav.length - 1]; if (n) toggleFav(n.it); return; }
  const tch = e.target.closest(".ptarget .chip"); if (tch) { pickTarget(tch); return; }
  const ba = e.target.closest(".bact"); if (ba) { const n = S.nav[S.nav.length - 1]; if (n) enqueue(n.it, ba.dataset.o); return; }
  if (e.target.closest(".plnew")) { plNew([]); return; }
  const hb = e.target.closest(".hq,.hx");
  if (hb) {
    const l = histGet(), x = l[+hb.dataset.h]; if (!x) return;
    if (hb.classList.contains("hq")) { voiceResult(x.q); return; }
    l.splice(+hb.dataset.h, 1); ls.set(histKey(), JSON.stringify(l));
    const box = hb.closest(".hist"), h = histHtml(); if (h) box.outerHTML = h; else box.remove();
    return;
  }
  if (e.target.closest(".dupb")) { dupSheet(S.nav[S.nav.length - 1]); return; }
  const tg = e.target.closest(".bmore"); if (tg) { const n = S.nav[S.nav.length - 1]; if (n) { if (tg.dataset.al) n.allAl = !n.allAl; else n.all = !n.all; renderNav(); } return; }
  const more = e.target.closest(".more"); if (more) { setFilter(more.dataset.f); return; }
  const row = e.target.closest(".row"); if (!row) return;
  const it = S.sItems[+row.dataset.i]; if (!it) return;
  if (S.sRes && !S.favMode && !(S.nav && S.nav.length)) histAdd($("#q").value);      // Treffer angetippt = Suche war gut
  if (e.target.closest(".fitup")) { enqueue(it, "next"); return; }
  /* Künstler/Album/Playlist antippen = öffnen, ⋯ = Abspiel-Menü; Titel = Abspiel-Menü */
  if (PLAYABLE.includes(it.media_type) || e.target.closest(".go")) openItem(it); else navPush(it);
};

/* ---------- Favoriten ----------
   Reiter „Favoriten“: alle Favoriten aus Music Assistant, nach Art sortiert.
   Lange drücken (0,6 s) auf ein Cover in der Suche / auf das große Cover einer Playlist, eines Albums …
   = als Favorit speichern bzw. entfernen (♥ vor dem Namen). */
const FAVCATS = [["playlist", "Playlists"], ["album", "Alben"], ["artist", "Künstler"], ["track", "Titel"],
  ["podcast", "Podcasts"], ["audiobook", "Hörbücher"], ["radio", "Radio"]];
const favLocal = {};   // gerade umgeschaltet (bis MA es meldet)
/* Favoriten pro Person: das Add-on merkt sich, wer was markiert hat (Music Assistant kennt nur „für alle“) */
const favUid = () => (prof() || {}).user_id || S.me || "default";
/* alle Adressen eines Eintrags (eigene URI + je Anbieter) – so passt Bibliothek ↔ Spotify, gleichnamige Podcasts aber nicht */
const favKeys = it => {
  const ks = [it.uri];
  (it.provider_mappings || []).forEach(m => { if (m && m.provider_instance && m.item_id != null) ks.push(m.provider_instance + "://" + it.media_type + "/" + m.item_id); });
  /* dieselbe Adresse auch ohne Konto („spotify--abc://…“ → „spotify://…“) – sonst gilt derselbe Podcast als zwei */
  ks.slice().forEach(k => { const i = (k || "").indexOf("://"), h = i > 0 ? k.slice(0, i) : ""; if (h.includes("--")) ks.push(h.split("--")[0] + k.slice(i)); });
  return ks.filter(Boolean);
};
const favSet = items => { const set = new Set(); items.forEach(x => favKeys(x).forEach(k => set.add(k))); return set; };
const favHas = (set, it) => favKeys(it).some(k => set.has(k));
function favSlim(it) {   // nur was zum Anzeigen und Öffnen nötig ist
  const o = { uri: it.uri, media_type: it.media_type, name: unent(it.name), item_id: it.item_id, provider: it.provider, favorite: true };
  const im = pickImg(it); if (im) o.image = typeof im === "string" ? im : { path: im.path, provider: im.provider, remotely_accessible: im.remotely_accessible, proxy_id: im.proxy_id, type: im.type };
  if (it.artists) o.artists = (it.artists || []).map(a => ({ name: a && a.name })).slice(0, 4);
  ["owner", "publisher", "year", "artist_str"].forEach(k => { if (it[k]) o[k] = it[k]; });
  if (it.authors) o.authors = it.authors.slice(0, 4);
  if (it.album && it.album.name) o.album = { name: it.album.name };
  if (it.provider_mappings) o.provider_mappings = it.provider_mappings.map(m => ({ provider_instance: m.provider_instance, item_id: m.item_id })).slice(0, 6);
  return o;
}
async function loadMyFavs() {
  const uid = favUid();
  if (S.myFavLoading && S.myFavLoading.uid === uid) return S.myFavLoading.p;
  const p = loadMyFavs2(uid); S.myFavLoading = { uid, p };
  try { return await p; } finally { if (S.myFavLoading && S.myFavLoading.p === p) S.myFavLoading = null; }
}
async function loadMyFavs2(uid) {
  let j = null;
  try { const r = await fetch("party/favs?user=" + encodeURIComponent(uid), { cache: "no-store" }); if (r.ok) j = await r.json(); } catch (e) {}
  if (!j) return null;
  let items = j.items || [];
  if (!j.known) {
    // erstes Mal: mit den bisherigen Favoriten aus den Musikquellen dieser Person befüllen
    const pv = profProv("provider");
    const res = await Promise.all(FAVCATS.map(([t]) =>
      cmdP("music/" + (t === "radio" ? "radios" : t + "s") + "/library_items", Object.assign({ favorite: true, limit: 500, order_by: "sort_name" }, pv), 25000).catch(() => [])));
    items = [].concat(...res).filter(x => x && x.uri).map(favSlim);
    fetch("party/favs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user: uid, items }) }).catch(() => {});
  }
  S.myFav = { uid, items, keys: favSet(items), prefs: j.prefs || {} };
  return S.myFav;
}
function isFavIt(it) {
  if (!it) return false;
  if (favLocal[it.uri] != null) return favLocal[it.uri];
  return S.myFav && S.myFav.uid === favUid() ? favHas(S.myFav.keys, it) : !!it.favorite;
}
function favMark(it) { return isFavIt(it) ? '<span class="favh">♥</span> ' : ""; }
let favSeq = 0;
/*
 * Startseite: Zuletzt gespielt · Favoriten (Kacheln) · Empfehlungen · Meine Playlists · Neue Podcast-Folgen.
 * Alles wird parallel geladen; was schon da ist, wird sofort gezeigt (S.home), der Rest füllt sich nach.
 */
const REC_DE = { "custom mixes": "Deine Mixe", "new tracks": "Neue Titel", "new albums": "Neue Alben", "radio stations for you": "Radio für dich",
  "the hits": "Die Hits", "recent albums": "Zuletzt gehörte Alben", "top tracks": "Top-Titel", "featured playlists": "Empfohlene Playlists",
  "new german playlists": "Neue deutsche Playlists", "made for you": "Für dich gemacht" };
const recName = n => REC_DE[(n || "").toLowerCase()] || (/^because you listened to /i.test(n || "") ? "Weil du " + n.substring(24).trim() + " gehört hast" : n);
const OKTYPES = ["track", "album", "artist", "playlist", "radio", "podcast", "audiobook", "podcast_episode"];
async function renderFav() {
  const box = $("#sRes"); if (!box || !S.favMode || (S.nav && S.nav.length)) return;
  const seq = ++favSeq;
  if (!S.ready) { box.innerHTML = '<div class="empty">Keine Verbindung zu Music Assistant</div>'; return; }
  S.home = S.home || {};
  if (!S.favData) box.innerHTML = '<div class="spin"></div>'; else paintFav();
  const done = () => { if (seq === favSeq) paintFav(); };
  const pv = profProv("provider");
  loadRecent();   // „Zuletzt gespielt“ immer frisch (kommt aus der MA-Datenbank, belastet Spotify nicht)
  /* Nicht bei jedem Antippen von „Start“ alles neu holen – schont Spotify (sonst bremst Spotify alle Anfragen aus) */
  const age = Date.now() - (S.home.at || 0);
  if (S.favData && age < 10 * 60e3) return;
  S.home.at = Date.now();
  // Favoriten (pro Person)
  loadMyFavs().then(f => {
    S.favData = {}; FAVCATS.forEach(([t]) => { S.favData[t] = []; });
    ((f && f.items) || []).forEach((x, n) => { x._n = n; if (S.favData[x.media_type]) S.favData[x.media_type].push(x); });   /* _n: Platz in der gespeicherten Liste – neue Favoriten stehen dort vorn */
    FAVCATS.forEach(([t]) => S.favData[t].sort((a, b) => (a.name || "").localeCompare(b.name || "", "de")));
    done(); loadPods();
  });
  // Zuletzt gespielt
  // Meine Playlists
  // neueste zuerst: eine gerade angelegte Playlist steht vorn (bei Hunderten Playlists sonst unauffindbar)
  cmdP("music/playlists/library_items", Object.assign({ limit: 40, order_by: "timestamp_added_desc" }, plPv(pv)), 20000)
    .catch(() => cmdP("music/playlists/library_items", Object.assign({ limit: 40, order_by: "sort_name" }, plPv(pv)), 20000))
    .then(r => { S.home.pl = (r || []).filter(x => x && x.uri); done(); }).catch(() => {});
  // Empfehlungen (max. 4 Reihen)
  // Empfehlungen im Namen der gewählten Person (ihr Hörverhalten) und nur aus ihren Musikquellen
  cmdP("music/recommendations", {}, 30000).then(async rows => {
    const mine = pv.provider || null;
    const want = (rows || []).filter(f => f && !/^(recommendations|musicbrainz|tunein)/.test(f.provider || "") && f.enabled_by_default !== false &&
      (!mine || mine.includes(f.provider))).slice(0, 4);
    const out = await Promise.all(want.map(f => (f.items && f.items.length ? Promise.resolve(f.items) :
      cmdP("music/recommendations/items", { provider: f.provider, item_id: f.item_id }, 40000).catch(() => []))
      .then(it => ({ name: recName(f.name), items: (it || []).filter(x => x && x.uri && OKTYPES.includes(x.media_type)).slice(0, 20) }))));
    S.home.rec = out.filter(r => r.items.length); done();
  }).catch(() => {});
  // Neue Podcast-Folgen (Favoriten-Podcasts, letzte 7 Tage)
}
/* Neue Folgen der Podcasts, die DIESE Person als Favorit hat (letzte 7 Tage). Neu laden, wenn sich die Podcast-Favoriten ändern, sonst alle 30 Min. */
function loadPods(force) {
  const pods = ((S.myFav && S.myFav.items) || []).filter(x => x.media_type === "podcast").slice(0, 12);
  const sig = pods.map(p => p.uri).join("|");
  if (!force && sig === S.home.podsSig && Date.now() - (S.home.podsAt || 0) < 30 * 60e3) return;
  S.home.podsSig = sig; S.home.podsAt = Date.now();
  if (!pods.length) { S.home.pods = []; return; }
  // Folgenlisten belasten Spotify (Drosselung!) → 2 Stunden auf dem Gerät merken, auch über einen App-Neustart
  const pk = "jb_pods_" + favUid();
  if (!force) try { const c = JSON.parse(localStorage.getItem(pk) || "null"); if (c && c.sig === sig && Date.now() - c.t < 2 * 3600e3) { S.home.pods = c.l; loadPodRec(pods); return; } } catch (e) {}
  const week = Date.now() - 7 * 864e5;
  loadProg();
  Promise.all(pods.map(p => cmd("music/podcasts/podcast_episodes",
    { item_id: String(p.item_id), provider_instance_id_or_domain: p.provider || "library" }, 30000).then(ep => (ep || []).slice(0, 10)).catch(() => [])))
    .then(lists => {
      // schon gehörte Folgen gehören nicht zu „neu“
      const all = [].concat(...lists).filter(x => x && x.uri && !x.fully_played).sort((x, y) => (dateOf(y) || 0) - (dateOf(x) || 0));
      const fresh = all.filter(x => (dateOf(x) || 0) >= week);
      // keine Folge aus den letzten 7 Tagen: dann die neueste Folge je Podcast
      const seen = new Set();
      S.home.pods = (fresh.length ? fresh : all.filter(x => { const k = (x.podcast && x.podcast.name) || ""; return !seen.has(k) && seen.add(k); })).slice(0, 20);
      if (S.home.pods.length) try { localStorage.setItem(pk, JSON.stringify({ sig, t: Date.now(), l: S.home.pods })); } catch (e) {}
      if (S.favMode && !S.favCat && !(S.nav && S.nav.length)) paintFav();
    });
  loadPodRec(pods);
}
/* Podcast-Empfehlungen: Podcasts derselben Macher/ähnlicher Namen wie die eigenen Lieblinge (ohne die, die man schon hat) */
function loadPodRec(pods) {
  if (!pods.length) { S.home.podrec = []; return; }
  // Suchen belasten Spotify (Drosselung!) → Ergebnis 12 Stunden auf dem Gerät merken
  const ck = "jb_podrec_" + favUid() + "_" + pods.map(p => p.uri).join("|").length;
  try { const c = JSON.parse(localStorage.getItem(ck) || "null"); if (c && Date.now() - c.t < 12 * 3600e3) { S.home.podrec = c.l; return; } } catch (e) {}
  const have = new Set(pods.map(p => unent(p.name).toLowerCase()));
  const terms = [...new Set(pods.slice(0, 4).map(p => unent(p.publisher || p.name)).filter(Boolean))];
  const pv = profProv("providers");
  Promise.all(terms.map(t => cmdP("music/search", Object.assign({ search_query: t, media_types: ["podcast"], limit: 10 }, pv), 25000)
    .then(r => (r && r.podcasts) || []).catch(() => []))).then(lists => {
    const seen = new Set();
    S.home.podrec = [].concat(...lists).filter(x => {
      const k = unent(x && x.name).toLowerCase(); if (!x || !x.uri || !k || have.has(k) || seen.has(k)) return false; seen.add(k); return true;
    }).slice(0, 20);
    try { localStorage.setItem(ck, JSON.stringify({ t: Date.now(), l: S.home.podrec })); } catch (e) {}
    if (S.favMode && !S.favCat && !(S.nav && S.nav.length)) paintFav();
  });
}
/* Zuletzt gespielt: nur was DIESE Person gestartet hat (Playlist/Album statt jedes einzelnen Titels) */
function loadRecent() {
  const pv = profProv("provider"), uid = (prof() || {}).user_id || S.me;
  const rp = Object.assign({ limit: 30, user_initiated_only: true, fully_played_only: false, always_include_media_types: ["podcast", "podcast_episode", "audiobook", "radio"] },
    uid ? { userid: uid } : {}, pv.provider ? { providers: pv.provider.concat(S.radioProv || []) } : {});
  cmd("music/recently_played_items", rp, 20000).catch(() => cmdP("music/recently_played_items", { limit: 20 }, 20000))
    .then(r => { const seen = new Set(), old = (S.home.recent || []).map(x => x.uri).join();
      S.home.recent = (r || []).filter(x => x && x.uri && !seen.has(x.uri) && seen.add(x.uri)).slice(0, 20);
      if (S.home.recent.map(x => x.uri).join() !== old && S.favMode && !(S.nav && S.nav.length)) paintFav(); }).catch(() => {});
}
/* Startseite offen: jede Minute nachsehen, ob etwas Neues gespielt wurde */
setInterval(() => { if (S.favMode && !S.favCat && !(S.nav && S.nav.length) && !document.hidden && S.ready && S.home) loadRecent(); }, 60000);
/*
 * Reihenfolge der Startseite pro Person (Einstellungen → Startseite): ▲▼ verschieben, Schalter = ein/aus.
 * Ohne eigene Wahl: Podcast-Folgen oben, wenn jemand mind. 3 Lieblings-Podcasts hat.
 */
const HOME_SECS = [["recent", "Zuletzt gespielt"], ["fav", "Favoriten"], ["rec", "Empfehlungen"], ["pl", "Meine Playlists"], ["pods", "Neue Podcast-Folgen"], ["podrec", "Podcasts für dich"]];
function homeOrder() {
  const pr = (S.myFav && S.myFav.prefs) || {}, ids = HOME_SECS.map(x => x[0]);
  let order = Array.isArray(pr.order) ? pr.order.filter(x => ids.includes(x)) : null;
  if (!order) {
    order = ids.slice();
    const podTop = pr.podtop != null ? !!pr.podtop : ((S.favData || {}).podcast || []).length >= 3;
    if (podTop) order = ["pods", "podrec"].concat(order.filter(x => x !== "pods" && x !== "podrec"));
  }
  ids.forEach(x => { if (!order.includes(x)) order.push(x); });
  return { order, hidden: Array.isArray(pr.hidden) ? pr.hidden : [] };
}
function saveHomePrefs(p) {
  if (S.myFav) S.myFav.prefs = Object.assign(S.myFav.prefs || {}, p);
  fetch("party/favs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user: favUid(), prefs: p }) }).catch(() => {});
  if (S.favMode && !S.favCat && !(S.nav && S.nav.length)) paintFav();
}
/* Lautsprecher ein-/ausblenden (pro Profil gespeichert) */
async function paintHidePlayers(c) {
  const box = c.querySelector("#hpBox"); if (!box) return;
  if (!S.myFav || S.myFav.uid !== favUid()) { box.innerHTML = '<div class="rshint">lädt …</div>'; await loadMyFavs(); }
  const hid = hiddenPlayers();
  const all = Object.values(S.players).filter(p => usable(p, true)).sort((a, b) => pname(a).localeCompare(pname(b), "de"));
  box.innerHTML = all.map(p => '<button class="row srow hpl' + (hid.includes(p.player_id) ? "" : " on") + '" data-id="' + esc(p.player_id) + '">' +
    '<span class="rm"><span class="r1">' + esc(pname(p)) + '</span></span><span class="gsw"><i></i></span></button>').join("") ||
    '<div class="rshint">keine Lautsprecher</div>';
  box.querySelectorAll(".hpl").forEach(b => b.onclick = () => {
    const on = !b.classList.contains("on"), id = b.dataset.id;
    b.classList.toggle("on", on);
    const h = hiddenPlayers().filter(x => x !== id); if (!on) h.push(id);
    saveHomePrefs({ hidePlayers: h });
    toast(pname(S.players[id]) + (on ? " wird angezeigt" : " ausgeblendet"));
  });
}
async function paintHomeOrder(c) {
  const box = c.querySelector("#hoBox"); if (!box) return;
  if (!S.myFav || S.myFav.uid !== favUid()) { box.innerHTML = '<div class="rshint">lädt …</div>'; await loadMyFavs(); }
  const { order, hidden } = homeOrder(), name = id => (HOME_SECS.find(x => x[0] === id) || [, id])[1];
  box.innerHTML = order.map((id, i) => '<div class="hord' + (hidden.includes(id) ? "" : " on") + '" data-id="' + id + '"><span class="r1">' + name(id) + "</span>" +
    '<button class="ho-up" aria-label="nach oben"' + (i ? "" : " disabled") + ">▲</button>" +
    '<button class="ho-dn" aria-label="nach unten"' + (i < order.length - 1 ? "" : " disabled") + ">▼</button>" +
    '<button class="ho-sw gsw" aria-label="ein/aus"><i></i></button></div>').join("") +
    '<div class="rshint">Gilt für die gewählte Person. Oben = zuerst.</div>';
  box.querySelectorAll(".hord").forEach(r => {
    const id = r.dataset.id;
    r.querySelector(".ho-up").onclick = () => { const o = order.slice(), i = o.indexOf(id); if (i > 0) { [o[i - 1], o[i]] = [o[i], o[i - 1]]; saveHomePrefs({ order: o }); paintHomeOrder(c); } };
    r.querySelector(".ho-dn").onclick = () => { const o = order.slice(), i = o.indexOf(id); if (i < o.length - 1) { [o[i + 1], o[i]] = [o[i], o[i + 1]]; saveHomePrefs({ order: o }); paintHomeOrder(c); } };
    r.querySelector(".ho-sw").onclick = () => { const h = hidden.includes(id) ? hidden.filter(x => x !== id) : hidden.concat(id); saveHomePrefs({ hidden: h, order }); paintHomeOrder(c); };
  });
}
/*
 * Einstellungen → Push bei neuen Podcast-Folgen (pro Person):
 * Sobald Android Auto / CarPlay aktiv wird, prüft das Add-on einmal die ♥-Podcasts dieser Person
 * und schickt bei einer neuen, ungehörten Folge eine Benachrichtigung (Cover + „Jetzt abspielen“).
 */
/*
 * Klang (DSP von Music Assistant) für den gerade gewählten Lautsprecher:
 * Bass / Mitten / Höhen und Balance. Andere Filter, die in MA eingestellt sind (z. B. Equalizer), bleiben erhalten.
 */
async function loadDsp(c) {
  const box = c.querySelector("#dspBox"); if (!box) return;
  const pid = S.pid;
  if (!pid) { box.innerHTML = '<div class="rshint">Erst oben einen Lautsprecher wählen</div>'; return; }
  let cfg, presets = [];
  try {
    [cfg, presets] = await Promise.all([cmd("config/players/dsp/get", { player_id: pid }), cmd("config/dsp_presets/get").catch(() => [])]);
  } catch (e) { box.innerHTML = '<div class="rshint">Klang nicht verfügbar: ' + esc(errText(e)) + "</div>"; return; }
  cfg = Object.assign({ enabled: false, input_gain: 0, output_gain: 0, filters: [] }, cfg || {});
  cfg.filters = cfg.filters || [];
  const flt = (type, def) => { let f = cfg.filters.find(x => x.type === type); if (!f && def) { f = Object.assign({ type, enabled: true }, def); cfg.filters.push(f); } return f; };
  const tone = flt("tone_control") || {}, bal = flt("balance") || {};
  const other = cfg.filters.filter(x => x.type !== "tone_control" && x.type !== "balance").length;
  const sl = (k, label, v, min, max, step, unit) =>
    '<div class="dsl"><span class="r1">' + label + '</span><input type="range" data-k="' + k + '" min="' + min + '" max="' + max + '" step="' + step + '" value="' + (+v || 0) + '">' +
    '<b data-v="' + k + '"></b></div>';
  box.innerHTML =
    '<button class="row srow dspon' + (cfg.enabled ? " on" : "") + '"><span class="rm"><span class="r1">Klangregelung</span><span class="r2">' +
      (cfg.enabled ? "an" : "aus – Lautsprecher spielt unverändert") + '</span></span><span class="gsw"><i></i></span></button>' +
    (presets && presets.length ? '<div class="dpre">' + presets.map(pr => '<button class="chip' + (cfg.preset_id === pr.preset_id ? " on" : "") + '" data-p="' + esc(pr.preset_id) + '">' + esc(pr.name) + "</button>").join("") + "</div>" : "") +
    sl("bass_level", "Bass", tone.bass_level, -12, 12, 1) + sl("mid_level", "Mitten", tone.mid_level, -12, 12, 1) +
    sl("treble_level", "Höhen", tone.treble_level, -12, 12, 1) + sl("balance", "Balance", bal.balance, -100, 100, 5) +
    '<button class="act rsb2" id="dspReset">Zurücksetzen</button>' +
    '<div class="rshint">Gilt für diesen Lautsprecher in Music Assistant' + (other ? " · " + other + " weitere Filter aus MA bleiben erhalten" : "") + ".</div>";
  const label = (k, v) => k === "balance" ? (v == 0 ? "Mitte" : (v < 0 ? "L " + -v : "R " + v)) : (v > 0 ? "+" : "") + v + " dB";
  const paint = () => box.querySelectorAll("input[type=range]").forEach(i => { box.querySelector('[data-v="' + i.dataset.k + '"]').textContent = label(i.dataset.k, +i.value); });
  paint();
  let t = 0;
  const save = () => { clearTimeout(t); t = setTimeout(() => {
    cmd("config/players/dsp/save", { player_id: pid, config: cfg }).then(n => { if (n) cfg.preset_id = n.preset_id; }).catch(e => toast("Klang nicht gespeichert: " + errText(e)));
  }, 400); };
  const on = box.querySelector(".dspon");
  const setOn = v => { cfg.enabled = v; on.classList.toggle("on", v); on.querySelector(".r2").textContent = v ? "an" : "aus – Lautsprecher spielt unverändert"; };
  on.onclick = () => { setOn(!cfg.enabled); save(); };
  box.querySelectorAll("input[type=range]").forEach(i => i.oninput = () => {
    const k = i.dataset.k, v = +i.value;
    if (k === "balance") flt("balance", { balance: 0 }).balance = v;
    else flt("tone_control", { bass_level: 0, mid_level: 0, treble_level: 0 })[k] = v;
    if (!cfg.enabled) setOn(true);   // Regler bewegt → Klangregelung einschalten
    box.querySelectorAll(".dpre .chip").forEach(b => b.classList.remove("on"));
    paint(); save();
  });
  box.querySelector("#dspReset").onclick = () => {
    cfg.filters = cfg.filters.filter(x => x.type !== "tone_control" && x.type !== "balance");
    box.querySelectorAll("input[type=range]").forEach(i => { i.value = 0; });
    paint(); save(); toast("Klang zurückgesetzt");
  };
  box.querySelectorAll(".dpre .chip").forEach(b => b.onclick = () => {
    cmd("config/players/dsp/apply_preset", { player_id: pid, preset_id: b.dataset.p }).then(() => { toast("Voreinstellung " + b.textContent); loadDsp(c); })
      .catch(e => toast("Nicht möglich: " + errText(e)));
  });
}
/* Handy im Auto: wer bin ich (für "Ist noch jemand zuhause?"), Podcast-Vorschlag, Adressen der App */
async function loadCarPrefs(c) {
  const box = c.querySelector("#carBox"), A = window.AndroidMediaSession; if (!box || !A) return;
  let cp = {}; try { cp = JSON.parse(A.getCarPrefs()); } catch (e) {}
  let persons = [];
  try { const r = await fetch("party/presence", { cache: "no-store" }); if (r.ok) persons = (await r.json()).persons || []; } catch (e) {}
  const opts = '<option value="">– nicht festgelegt –</option>' + persons.map(p =>
    '<option value="' + esc(p.id) + '"' + (p.id === cp.me ? " selected" : "") + ">" + esc(p.name || p.id) + "</option>").join("");
  box.innerHTML =
    '<label class="fl">Ich bin <small>(beim Aussteigen läuft die Musik zuhause weiter, wenn noch jemand anderes da ist)</small></label>' +
    '<select class="fi" id="carMe">' + opts + "</select>" +
    '<button class="row srow carPod' + (cp.podSuggest ? " on" : "") + '" style="margin-top:8px"><span class="rm"><span class="r1">Neue Podcast-Folge vorschlagen</span>' +
    '<span class="r2">im Auto, wenn gerade nichts läuft</span></span><span class="gsw"><i></i></span></button>' +
    (cp.rtc !== undefined ? '<button class="row srow carRtc' + (cp.rtc ? " on" : "") + '" style="margin-top:8px"><span class="rm"><span class="r1">Unterwegs per WebRTC verbinden</span>' +
    '<span class="r2">aus = über Nabu Casa (stabiler beim Wechsel WLAN ↔ Mobilfunk)</span></span><span class="gsw"><i></i></span></button>' : "") +
    (cp.vpn !== undefined ? '<button class="row srow carVpn' + (cp.vpn ? " on" : "") + '" style="margin-top:8px"><span class="rm"><span class="r1">Unterwegs VPN nach Hause (WireGuard)</span>' +
    '<span class="r2">' + (cp.vpnApp ? (cp.vpn && !cp.vpnAllowed ? "⚠ Berechtigung fehlt – nochmal antippen" : "schaltet den Tunnel automatisch ein und zuhause wieder aus") : "WireGuard-App nicht installiert") +
    '</span></span><span class="gsw"><i></i></span></button>' +
    '<div class="vpnRow"' + (cp.vpn ? "" : " hidden") + '><label class="fl">Name des Tunnels in der WireGuard-App</label>' +
    '<input class="fi" id="carVpnT" placeholder="z. B. Zuhause" value="' + esc(cp.vpnTunnel || "") + '">' +
    '<div class="rshint">In WireGuard: Einstellungen → „Fernsteuerung durch Apps erlauben“ einschalten.</div></div>' : "") +
    (cp.startSound !== undefined ? '<button class="row srow carSnd' + (cp.startSound ? " on" : "") + '" style="margin-top:8px"><span class="rm"><span class="r1">Start-Sound</span>' +
    '<span class="r2">Bass und Jubel beim Öffnen der App</span></span><span class="gsw"><i></i></span></button>' : "") +
    '<button class="row lrow" id="carSetup"><span class="rm"><span class="r1">Adressen der App</span><span class="r2">zuhause / unterwegs / Token</span></span><span class="lic">›</span></button>';
  const save = o => { try { A.setCarPrefs(JSON.stringify(o)); toast("Gespeichert"); } catch (e) {} };
  box.querySelector("#carMe").onchange = e => save({ me: e.target.value });
  const pod = box.querySelector(".carPod");
  pod.onclick = () => { const on = !pod.classList.contains("on"); pod.classList.toggle("on", on); save({ podSuggest: on }); };
  const rtc = box.querySelector(".carRtc");
  if (rtc) rtc.onclick = () => { const on = !rtc.classList.contains("on"); rtc.classList.toggle("on", on); save({ rtc: on }); };
  const vpn = box.querySelector(".carVpn");
  if (vpn) {
    vpn.onclick = () => { const on = !vpn.classList.contains("on") || !cp.vpnAllowed; vpn.classList.toggle("on", on); box.querySelector(".vpnRow").hidden = !on; save({ vpn: on }); setTimeout(() => loadCarPrefs(c), 4000); };
    box.querySelector("#carVpnT").onchange = e => save({ vpnTunnel: e.target.value.trim() });
  }
  const snd = box.querySelector(".carSnd");
  if (snd) snd.onclick = () => { const on = !snd.classList.contains("on"); snd.classList.toggle("on", on); save({ startSound: on }); };
  box.querySelector("#carSetup").onclick = () => { try { A.openSetup(); } catch (e) {} };
}

/*
 * Lernkarte: Reiter „Einrichtung“
 * Was früher in der Add-on-Konfiguration von Home Assistant einzutippen war (Lautsprecher, Benachrichtigung, TV-Box, Skripte,
 * Getränke), wird hier ausgewählt. Das Add-on liefert Werte und Auswahl-Listen (party/options), jede Änderung wird sofort
 * gespeichert. Was hier steht, gilt – die Add-on-Konfiguration ist nur noch der Startwert.
 */
/* Blueprints: Vorlagen für Home-Assistant-Skripte im GitHub-Projekt. Der Link öffnet die Import-Maske im eigenen Home Assistant
   (my.home-assistant.io leitet auf die Adresse um, die der Nutzer dort einmal hinterlegt hat). */
const BP_BASE = "https://github.com/pivlersmom/party-jukebox/blob/main/blueprints/script/jukeit/";
const BP_IMPORT = "https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=";
async function loadBase(c) {
  const box = c.querySelector("#boBox"); if (!box) return;
  let d = null;
  try { const r = await fetch("party/options", { cache: "no-store" }); if (r.ok) d = await r.json(); } catch (e) {}
  if (!d) { box.innerHTML = '<div class="rshint">Einrichtung nicht erreichbar (nur für den Gastgeber).</div>'; return; }
  const v = d.values || {}, ch = d.choices || {};
  /* Auswahl-Liste; ein gespeicherter Wert, den es (gerade) nicht in der Liste gibt, bleibt als eigener Eintrag erhalten */
  const sel = (id, list, cur, none) => {
    const has = !cur || list.some(x => x.id === cur);
    return '<select class="fi" data-k="' + id + '"><option value="">' + esc(none) + "</option>" +
      (has ? "" : '<option value="' + esc(cur) + '" selected>' + esc(cur) + " (nicht gefunden)</option>") +
      list.map(x => '<option value="' + esc(x.id) + '"' + (x.id === cur ? " selected" : "") + ">" + esc(x.name) + (x.name !== x.id && /\./.test(x.id) ? " · " + esc(x.id.split(".")[0]) : "") + "</option>").join("") + "</select>";
  };
  const players = (ch.players || []).map(p => ({ id: p.name, name: p.name, pid: p.id }));
  const curP = (players.find(p => p.id === v.party_player || p.pid === v.party_player) || {}).id || v.party_player || "";
  const noti = String(v.notify_service || "").split(",").map(x => x.trim()).filter(Boolean);
  /* Anzeigename aus Home Assistant („Max Pixel 7“); fehlt er, den technischen Namen lesbar machen. Eingeschaltete zuerst. */
  const nName = n => (ch.notify_names || {})[n] || n.replace("notify.mobile_app_", "").replace("notify.", "").replace(/_/g, " ").replace(/(^| )\S/g, m => m.toUpperCase());
  const notiAll = [...new Set((ch.notify || []).filter(n => /mobile_app_/.test(n)).concat(noti))]
    .sort((a, b) => (noti.includes(b) - noti.includes(a)) || nName(a).localeCompare(nName(b), "de"));
  const ha = d.ha ? "" : '<div class="rshint">Ohne Home Assistant sind Benachrichtigungen, TV-Start und Skripte nicht möglich.</div>';
  box.innerHTML =
    '<label class="fl">Party-Lautsprecher <small>(TV-Anzeige, Gäste, Mitsteuerer)</small></label>' + sel("party_player", players, curP, "– der gerade spielende –") +
    '<label class="fl">Benachrichtigungen aufs Handy <small>(Getränke, Anfragen zum Mitsteuern)</small></label>' +
    (notiAll.length ? notiAll.map(n => swRow("n:" + n, nName(n), n, noti.includes(n))).join("") : '<div class="rshint">Keine Handys in Home Assistant gefunden.</div>') +
    '<label class="fl">Getränke <small>(eine Zeile je Getränk: Name | Emoji | Satz)</small></label>' +
    '<textarea class="fi" data-k="drinks" rows="4" style="height:auto;padding:10px 12px;line-height:1.5" placeholder="' + esc((d.default_drinks || []).join("\n")) + '">' + esc((v.drinks || []).join("\n")) + "</textarea>" +
    '<div class="shh" style="margin-top:18px">Party an → TV-App starten</div>' + ha +
    '<label class="fl">TV-Box mit der JUKEIT-TV-App</label>' + sel("tv_start_entity", ch.boxes || [], v.tv_start_entity || "", "– nichts starten –") +
    '<label class="fl">Nur wenn dieser Fernseher an ist</label>' + sel("tv_power_entity", ch.tvs || [], v.tv_power_entity || "", "– immer starten –") +
    '<div class="shh" style="margin-top:18px">Skripte aus Home Assistant</div>' +
    '<div class="rshint">Noch kein Skript? „Vorlage“ öffnet Home Assistant mit einem fertigen Blueprint: importieren, Lampen oder Fernseher auswählen, speichern – danach hier auswählen.</div>' +
    [["script_party_on", "bei „Party an“", "party_an"], ["script_party_off", "bei „Party aus“", "party_aus"], ["script_wish", "bei einem Songwunsch", "licht_wunsch"],
     ["script_boost", "beim Vordrängeln", "licht_vordraengeln"], ["script_drink", "bei einer Getränkebestellung", "licht_getraenk"]]
      .map(([k, t, bp]) => '<label class="fl">' + t + ' <a class="bpl" target="_blank" rel="noopener" href="' + BP_IMPORT + encodeURIComponent(BP_BASE + bp + ".yaml") + '">Vorlage ↗</a></label>' +
        sel(k, ch.scripts || [], v[k] || "", "– keins –")).join("");
  const save = vals => fetch("party/options", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ values: vals }) })
    .then(r => r.json().then(j => { if (!r.ok || !j.ok) throw new Error(j.error || "Fehler"); toast("Gespeichert"); }))
    .catch(e => { toast("Nicht gespeichert: " + errText(e)); loadBase(c); });
  box.querySelectorAll("select[data-k]").forEach(s => s.onchange = () => save({ [s.dataset.k]: s.value }));
  const dr = box.querySelector('textarea[data-k="drinks"]');
  dr.onchange = () => save({ drinks: dr.value.split("\n").map(x => x.trim()).filter(Boolean) });
  box.querySelectorAll('.srow[data-k^="n:"]').forEach(b => b.onclick = ev => {
    ev.stopPropagation(); b.classList.toggle("on");
    save({ notify_service: [...box.querySelectorAll('.srow[data-k^="n:"].on')].map(x => x.dataset.k.slice(2)) });
  });
}

async function loadPodPush(c) {
  const box = c.querySelector("#ppBox"); if (!box) return;
  let d = null;
  try { const r = await fetch("party/podpush?user=" + encodeURIComponent(favUid()), { cache: "no-store" }); if (r.ok) d = await r.json(); } catch (e) {}
  if (!d) { box.innerHTML = '<div class="rshint">Nur mit Home Assistant (Add-on) möglich</div>'; return; }
  const cfg = d.cfg || {};
  const opt = (list, cur, empty) => '<option value="">' + empty + "</option>" + list.map(x => {
    const v = typeof x === "string" ? x : x.id, n = typeof x === "string" ? x.replace("notify.mobile_app_", "") : x.name;
    return '<option value="' + esc(v) + '"' + (v === cur ? " selected" : "") + ">" + esc(n) + "</option>"; }).join("");
  const players = playerList().map(p => ({ id: p.player_id, name: pname(p) }));
  box.innerHTML =
    '<label class="fl">Benachrichtigung an</label><select class="fi" id="ppN">' + opt(d.notify || [], cfg.notify || "", "– aus –") + "</select>" +
    '<label class="fl">Auslöser <small>(Android Auto / CarPlay / Bluetooth des Handys)</small></label><select class="fi" id="ppE">' +
      opt(d.entities || [], cfg.entity || "", "– wählen –") + "</select>" +
    '<label class="fl">Suchtext <small>(nur bei Bluetooth/Audio-Ausgabe, z. B. „Mein Auto“ oder „CarPlay“)</small></label>' +
      '<input class="fi" id="ppM" maxlength="80" placeholder="leer = Sensor ist „an“" value="' + esc(cfg.match || "") + '">' +
    '<label class="fl">„Jetzt abspielen“ auf</label><select class="fi" id="ppP">' + opt(players, cfg.player || "", "– kein Knopf –") + "</select>" +
    '<button class="act" id="ppT" style="margin-top:10px">Jetzt prüfen (neueste Folge testweise pushen)</button>' +
    '<div class="rshint">Geprüft wird beim Einsteigen (Auslöser wird aktiv) und während der Fahrt jede Stunde. Gepusht werden neue, noch nicht gehörte Folgen der ♥-Podcasts (letzte 7 Tage), jede nur einmal.</div>';
  const save = () => fetch("party/podpush", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user: favUid(), cfg: { notify: box.querySelector("#ppN").value, entity: box.querySelector("#ppE").value,
      match: box.querySelector("#ppM").value.trim(), player: box.querySelector("#ppP").value } }) })
    .then(() => toast("Podcast-Push gespeichert")).catch(e => toast("Fehler: " + errText(e)));
  ["#ppN", "#ppE", "#ppP"].forEach(k => box.querySelector(k).onchange = save);
  box.querySelector("#ppM").onchange = save;
  box.querySelector("#ppT").onclick = async () => {
    try { const r = await fetch("party/podpush", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user: favUid(), test: true }) });
      const j = await r.json(); toast(j.sent ? "📲 " + j.sent + " Benachrichtigung(en) gesendet" : "Keine ungehörte Folge gefunden (oder keine Benachrichtigung gewählt)"); }
    catch (e) { toast("Fehler: " + errText(e)); }
  };
}
/* waagerechte Reihe mit Covern */
function hrow(title, arr, opt) {
  if (!arr || !arr.length) return "";
  return '<div class="sec"><div class="sech"><span>' + esc(title) + "</span>" + (opt && opt.act || "") + '</div><div class="hs">' + arr.map(it => {
    const i = S.sItems.push(it) - 1, base = opt && opt.sub ? opt.sub(it) : subBase(it), pv = provIcons(provIds(it));   // Anbieter als Logo wie in Suche und Warteschlange
    return '<button class="row" data-i="' + i + '">' + thumb(imgUrl(it, 240), it.media_type === "artist" ? "round" : "") +
      '<span class="rm"><span class="r1">' + favMark(it) + esc(it.name) + '</span><span class="r2' + (pv ? " r2p" : "") + '">' + (pv ? (base ? '<span class="r2t">' + esc(base) + "</span>" : "") + pv : esc(base)) + "</span>" + prog(it) + "</span></button>";
  }).join("") + "</div></div>";
}
/* Übersicht = Kacheln je Art (kein langes Scrollen); Kachel antippen = Liste dieser Art mit Suchfeld */
function paintFav() {
  const box = $("#sRes"); if (!S.favMode || (S.nav && S.nav.length)) return;
  S.sItems = [];
  const cat = S.favCat && FAVCATS.find(c => c[0] === S.favCat);
  if (!cat) {
    const H = S.home || {}, u = prof();
    // Personen-Auswahl (wie in der Suche): Startseite zeigt Favoriten, Playlists, Podcasts dieser Person
    let html = S.users.length > 1 ? '<div class="profrow">' + S.users.map(x => '<button class="profb' + (u && x.user_id === u.user_id ? " on" : "") +
      '" data-u="' + esc(x.user_id) + '">' + profAvatar(x) + "<span>" + esc(profName(x)) + "</span></button>").join("") + "</div>" : "";
    // Reihen in der Reihenfolge der Person (Einstellungen → Startseite)
    const sec = {};
    sec.pods = hrow("Neue Podcast-Folgen", H.pods, { sub: it => [it.podcast && it.podcast.name, subBase(it)].filter(Boolean).join(" · ") });
    sec.recent = hrow("Zuletzt gespielt", H.recent);
    sec.podrec = hrow("Podcasts für dich", H.podrec);
    let n = 0, tiles = "";
    FAVCATS.forEach(([t, label]) => {
      const arr = (S.favData || {})[t] || []; if (!arr.length) return; n += arr.length;
      const alle = [...new Set(arr.map(x => imgUrl(x, 160)).filter(Boolean))], imgs = alle.slice(0, 4);
      favErsatz[t] = alle.slice(4, 20);   // rücken nach, wenn ein Bild nicht lädt
      tiles += '<button class="favtile" data-c="' + t + '"><span class="fcol n' + imgs.length + (t === "artist" ? " round" : "") + '">' +
        imgs.map(u => '<img loading="lazy" alt="" src="' + esc(u) + '">').join("") + '</span><span class="fl">' + label +
        '</span><span class="fn">' + arr.length + "</span></button>";
    });
    sec.fav = tiles ? '<div class="sec"><div class="sech"><span>Favoriten</span></div><div class="hs favrow">' + tiles + "</div></div>" : "";
    sec.rec = (H.rec || []).map(r => hrow(r.name, r.items)).join("");
    sec.pl = hrow("Meine Playlists", H.pl);
    const { order, hidden } = homeOrder();
    order.forEach(id => { if (!hidden.includes(id)) html += sec[id] || ""; });
    if (!html) html = S.favData ? '<div class="empty">Noch nichts da.<br>Tipp: In der Suche ein Cover lange drücken = Favorit.</div>' : '<div class="spin"></div>';
    box.innerHTML = html; return;
  }
  /* Sortierung (A–Z / zuletzt hinzugefügt) und Anbieter-Filter – gelten für alle Favoriten-Listen und zusammen mit der Suche.
     Die Wahl bleibt gespeichert (localStorage), der Anbieter-Filter gilt bis zum Verlassen der Liste. */
  const [t, label] = cat, all = S.favData[t] || [];
  let sort = "az"; try { sort = localStorage.getItem("jb_favsort") === "new" ? "new" : "az"; } catch (e) {}
  const provs = [...new Set(all.map(provOf).filter(Boolean))].sort((a, b) => a.localeCompare(b, "de"));
  if (S.favProv && !provs.includes(S.favProv)) S.favProv = "";
  const arr = (S.favProv ? all.filter(x => provOf(x) === S.favProv) : all.slice())
    .sort(sort === "new" ? (a, b) => (a._n == null ? 1e9 : a._n) - (b._n == null ? 1e9 : b._n) : (a, b) => (a.name || "").localeCompare(b.name || "", "de"));
  let html = '<div class="favhead"><button class="bback favback" aria-label="Zurück">' + ICON.back + '</button><h2>' + label +
    '</h2><span class="fn">' + arr.length + (arr.length !== all.length ? " von " + all.length : "") + '</span></div>' +
    (all.length > 8 ? '<input class="fi" id="favQ" type="search" placeholder="In ' + label + ' suchen …" autocomplete="off" value="' + esc(S.favQ || "") + '">' : "") +
    (all.length > 3 ? '<div class="chips favchips"><button class="chip' + (sort === "az" ? " on" : "") + '" data-s="az">A–Z</button><button class="chip' + (sort === "new" ? " on" : "") +
      '" data-s="new">Zuletzt hinzugefügt</button>' + (provs.length > 1 ? '<span class="chipsep"></span><button class="chip' + (!S.favProv ? " on" : "") + '" data-p="">Alle</button>' +
      provs.map(p => '<button class="chip' + (S.favProv === p ? " on" : "") + '" data-p="' + esc(p) + '">' + esc(p) + "</button>").join("") : "") + "</div>" : "") +
    '<div id="favL">';
  arr.forEach(it => {
    const i = S.sItems.push(it) - 1;
    html += '<button class="row" data-i="' + i + '" data-n="' + esc((it.name + " " + subOf(it)).toLowerCase()) + '">' + thumb(imgUrl(it, 120), t === "artist" ? "round" : "") +
      '<span class="rm"><span class="r1">' + esc(it.name) + '</span>' + subSpan(it) + '' + prog(it) + '</span><span class="go">' + ICON.dots + "</span></button>";
  });
  box.innerHTML = html + "</div>";
  const q = $("#favQ");
  const filt = () => { const v = (q.value || "").trim().toLowerCase(); S.favQ = q.value;
    box.querySelectorAll("#favL .row").forEach(r => { r.hidden = v && !r.dataset.n.includes(v); }); };
  if (q) { q.oninput = filt; filt(); }
  box.querySelectorAll(".favchips .chip").forEach(b => b.onclick = () => {
    if (b.dataset.s) { try { localStorage.setItem("jb_favsort", b.dataset.s); } catch (e) {} } else S.favProv = b.dataset.p || "";
    paintFav();
  });
}
function openFavCat(t) {
  S.favCat = t; S.favQ = ""; S.favProv = "";
  try { history.pushState({ jbFav: 1 }, ""); } catch (e) {}
  paintFav(); $("#v-search").scrollTop = 0;
}
async function toggleFav(it) {
  if (!it || !it.uri) return;
  const on = !isFavIt(it); favLocal[it.uri] = on;
  try { navigator.vibrate && navigator.vibrate(30); } catch (e) {}
  if (S.nav && S.nav.length) renderNav(); else renderResults();
  try {
    // persönliche Liste (Add-on) – „others“: hat noch jemand anderes diesen Favoriten?
    let others = false;
    try {
      const r = await fetch("party/favs", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user: favUid(), item: favSlim(it), on }) });
      if (r.ok) others = !!(await r.json()).others;
    } catch (e) {}
    if (S.myFav && S.myFav.uid === favUid()) {
      const ks = new Set(favKeys(it));
      S.myFav.items = S.myFav.items.filter(x => !favKeys(x).some(k => ks.has(k))); if (on) S.myFav.items.unshift(favSlim(it));
      S.myFav.keys = favSet(S.myFav.items);
    }
    if (on) { await cmd("music/favorites/add_item", { item: it.uri }).catch(() => {}); toast("❤️ " + unent(it.name) + " – Favorit"); }
    else if (others) toast(unent(it.name) + " – kein Favorit mehr (bei dir)");
    else {
      let l = it.provider === "library" ? it : null;
      if (!l) l = await cmd("music/get_library_item", { media_type: it.media_type, item_id: String(it.item_id), provider_instance_id_or_domain: it.provider }).catch(() => null);
      if (l && l.item_id != null) await cmd("music/favorites/remove_item", { media_type: l.media_type || it.media_type, library_item_id: l.item_id }).catch(() => {});
      toast(unent(it.name) + " – kein Favorit mehr");
    }
    it.favorite = on; S.favData = null;
    // MA legt den Eintrag erst kurz danach in der Bibliothek an → Startseite nach 4 s nochmal frisch laden
    setTimeout(() => { S.favData = null; if (S.favMode && !S.favCat && !(S.nav && S.nav.length)) renderFav(); }, 4000);
  } catch (e) { favLocal[it.uri] = !on; toast("Favorit ging nicht: " + errText(e)); }
  delete favLocal[it.uri];
  if (S.nav && S.nav.length) renderNav(); else renderResults();
}
/* Suchfeld in einer geöffneten Liste: filtert beim Tippen, Fokus bleibt im Feld */
$("#sRes").addEventListener("input", e => {
  const f = e.target.closest(".navq"); if (!f) return;
  const n = S.nav && S.nav[S.nav.length - 1]; if (!n) return;
  n.q = f.value;
  later(() => {
    renderNav();
    const g = document.querySelector("#sRes .navq");
    if (g) { g.focus(); const l = g.value.length; try { g.setSelectionRange(l, l); } catch (err) {} }
  }, 300, "navq");
});
/* Weitere Titel einer großen Playlist: Knopf oder automatisch kurz vor dem Ende */
function navMore() {
  const n = S.nav && S.nav[S.nav.length - 1]; if (!n || !n.data || !n.data.tracks || (n.q || "").trim()) return;
  const total = n.data.tracks.length, cur = n.shown || 200; if (cur >= total) return;
  const v = $("#v-search"), top = v.scrollTop;
  n.shown = cur + 200; renderNav(); v.scrollTop = top;
}
$("#sRes").addEventListener("click", e => { if (e.target.closest(".navmore")) { e.stopImmediatePropagation(); navMore(); } }, true);
$("#v-search").addEventListener("scroll", () => {
  const v = $("#v-search");
  if (S.nav && S.nav.length && v.scrollTop + v.clientHeight > v.scrollHeight - 600) later(navMore, 120, "navmore");
}, { passive: true });
/* Schwebender Zurück-Knopf (Playlist/Album/Künstler/Podcast geöffnet, Favoriten-Liste): bleibt beim Scrollen stehen */
(function () {
  const b = document.createElement("button"); b.id = "navBack"; b.className = "fback"; b.setAttribute("aria-label", "Zurück");
  b.innerHTML = ICON.back; b.hidden = true; document.querySelector("main").appendChild(b);
  b.onclick = () => history.back();
})();
function syncNavBack() {
  const b = $("#navBack"); if (!b) return;
  const on = !S.playerOpen && (S.tab === "search" || S.tab === "home") && ((S.nav && S.nav.length) || (S.favMode && S.favCat));
  b.hidden = !on;
  if (on) { const sb = document.querySelector("#v-search>.sbox"); b.style.top = ((sb && sb.offsetParent ? sb.offsetHeight : 0) + 8) + "px"; }
}
setInterval(syncNavBack, 400);
/*
 * Schnell-Scrollleiste rechts (Playlist, Album, Podcast-Folgen): erscheint nur beim Scrollen.
 * Ziehen springt durch die GANZE Liste – auch zu Titeln, die noch nicht nachgeladen sind; die Blase zeigt Nummer und Titel.
 */
(function () {
  const v = $("#v-search"), fs = document.createElement("div");
  fs.id = "fastScroll"; fs.innerHTML = '<div class="fs-th"></div><div class="fs-bub" hidden></div>';
  document.querySelector("main").appendChild(fs);
  const th = fs.querySelector(".fs-th"), bub = fs.querySelector(".fs-bub");
  let hideT = null, drag = false;
  const nav = () => { const n = S.nav && S.nav[S.nav.length - 1]; return n && n.data && n.data.tracks && n.it.media_type !== "artist" ? n : null; };
  const total = n => n.data.tracks.filter(x => x && x.uri).length;
  const usable = () => { const n = nav(); return n && !(n.q || "").trim() && total(n) > 40 && !S.playerOpen ? n : null; };
  function place() {
    const n = usable(); if (!n) { fs.classList.remove("on"); return; }
    const sb = document.querySelector("#v-search>.sbox"), top = (sb && sb.offsetParent ? sb.offsetHeight : 0) + 60;
    fs.style.top = top + "px";
    const H = fs.clientHeight - th.offsetHeight, max = v.scrollHeight - v.clientHeight;
    const shown = Math.min(n.shown || 200, total(n)), fr = max > 0 ? (v.scrollTop / max) * (shown / total(n)) : 0;
    th.style.transform = "translateY(" + Math.round(Math.max(0, Math.min(1, fr)) * H) + "px)";
  }
  function show() {
    if (!usable()) return;
    fs.classList.add("on"); place();
    clearTimeout(hideT); hideT = setTimeout(() => { if (!drag) { fs.classList.remove("on"); bub.hidden = true; } }, 1400);
  }
  v.addEventListener("scroll", show, { passive: true });
  function jump(y) {
    const n = usable(); if (!n) return;
    const r = fs.getBoundingClientRect(), H = r.height - th.offsetHeight;
    const fr = Math.max(0, Math.min(1, (y - r.top - th.offsetHeight / 2) / H)), tot = total(n), idx = Math.round(fr * (tot - 1));
    if (idx >= (n.shown || 200) - 20) { n.shown = Math.min(tot, idx + 120); renderNav(); }
    const row = document.querySelector('#sRes .row[data-i="' + idx + '"]');
    if (row) v.scrollTop = row.offsetTop - v.clientHeight / 3;
    th.style.transform = "translateY(" + Math.round(fr * H) + "px)";
    const t = n.data.tracks.filter(x => x && x.uri)[idx];
    bub.hidden = false; bub.style.top = Math.round(fr * H) + "px";
    bub.textContent = (idx + 1).toLocaleString("de-DE") + " / " + tot.toLocaleString("de-DE") + (t ? " · " + unent(t.name) : "");
  }
  fs.addEventListener("pointerdown", e => {
    if (!fs.classList.contains("on")) return;
    drag = true; fs.classList.add("drag"); fs.setPointerCapture(e.pointerId); jump(e.clientY); e.preventDefault();
  });
  fs.addEventListener("pointermove", e => { if (drag) jump(e.clientY); });
  const end = () => { if (!drag) return; drag = false; fs.classList.remove("drag"); bub.hidden = true; show(); };
  fs.addEventListener("pointerup", end); fs.addEventListener("pointercancel", end);
  setInterval(() => { if (!usable()) fs.classList.remove("on"); }, 500);
})();
/* Lange drücken auf ein Cover in der Liste oder auf das große Cover */
(function () {
  const box = $("#sRes"); let t = null, x0 = 0, y0 = 0, fired = false;
  const target = e => {
    const big = e.target.closest(".bhead .th"); if (big) { const n = S.nav[S.nav.length - 1]; return n && n.it; }
    const th = e.target.closest(".row .th"), row = th && th.closest(".row");
    return row ? S.sItems[+row.dataset.i] : null;
  };
  box.addEventListener("pointerdown", e => {
    const it = target(e); if (!it) return;
    fired = false; x0 = e.clientX; y0 = e.clientY; clearTimeout(t);
    const th = e.target.closest(".th"); if (th) th.classList.add("press");
    t = setTimeout(() => { fired = true; if (th) th.classList.remove("press"); toggleFav(it); }, 600);
  });
  const cancel = () => { clearTimeout(t); box.querySelectorAll(".th.press").forEach(x => x.classList.remove("press")); };
  box.addEventListener("pointermove", e => { if (Math.abs(e.clientX - x0) > 10 || Math.abs(e.clientY - y0) > 10) cancel(); });
  box.addEventListener("pointerup", cancel); box.addEventListener("pointercancel", cancel);
  box.addEventListener("contextmenu", e => { if (target(e)) e.preventDefault(); });
  // nach dem langen Drücken kein normales Antippen auslösen
  box.addEventListener("click", e => { if (fired) { fired = false; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  box.addEventListener("click", e => {
    const pt = e.target.closest(".podtop");
    if (pt) {
      e.stopImmediatePropagation();
      const v = !pt.textContent.includes("Nach unten");
      if (S.myFav) { S.myFav.prefs = S.myFav.prefs || {}; S.myFav.prefs.podtop = v; }
      fetch("party/favs", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ user: favUid(), prefs: { podtop: v } }) }).catch(() => {});
      paintFav(); return;
    }
    const tile = e.target.closest(".favtile"), back = e.target.closest(".favback");
    if (!tile && !back) return;
    e.stopImmediatePropagation();
    if (tile) openFavCat(tile.dataset.c); else history.back();
  }, true);
})();

/* ---------- Profile: Musik-Konten pro Person (Benutzer aus Music Assistant) ----------
   Jedes Gerät merkt sich sein Profil. Suche, „Meine Musik“ und Abspielen laufen über die Musikquellen,
   die in Music Assistant für diesen Benutzer freigegeben sind (z. B. eigenes Spotify-Konto). */
S.users = []; S.me = null; S.noImp = false;
async function loadProfiles() {
  try {
    const [me, list] = await Promise.all([cmd("auth/me").catch(() => null), cmd("auth/users")]);
    S.me = me && (me.user_id || me.id) || null;
    S.allUsers = (list || []).filter(u => u && u.enabled !== false && u.role !== "guest");
    const sel = Array.isArray(PJ.profiles) ? PJ.profiles : null;  // Auswahl in den Einstellungen (null = alle)
    S.users = S.allUsers.filter(u => sel ? sel.includes(u.user_id) : profDefault(u));
  } catch (e) { S.users = []; }
  if (S.tab === "search" && !S.sRes && !(S.nav && S.nav.length)) renderHome();
  if (S.tab === "home") renderFav(); else loadMyFavs();
  loadProviders();
}
/* Ohne Auswahl: echte Personen, keine Technik-Konten (Dashboard-Anzeige, Gast, Kiosk …) */
function profDefault(u) {
  return (u.role === "admin" || u.role === "user") && !/dashboard|viewer|kiosk|gast|guest|homeassistant|service/i.test((u.display_name || "") + " " + (u.username || ""));
}
function prof() {
  if (S.users.length < 2) return null;
  const id = ls.get("jb_prof") || S.me;
  return S.users.find(u => u.user_id === id) || S.users.find(u => u.user_id === S.me) || null;
}
function profName(u) { return (u && (u.display_name || u.username)) || ""; }
/* Quellen-Filter des Profils (leer = alle) */
function profProv(key) {
  const u = prof(), f = u && Array.isArray(u.provider_filter) ? u.provider_filter : [];
  return f.length ? { [key]: f } : {};
}
/* Abspielen im Namen des Profils (Statistik/Konto), nur wenn es nicht der eigene Benutzer ist */
function profUser() { const u = prof(); return u && u.user_id !== S.me && !S.noImp ? { user: u.username } : {}; }
function cmdP(command, args, timeout) {
  const extra = profUser();
  if (!extra.user) return cmd(command, args, timeout);
  return cmd(command, Object.assign({}, args, extra), timeout).catch(e => {
    if (/scope|permission|impersonat|not allowed|unauthori|forbidden/i.test(errText(e))) { S.noImp = true; return cmd(command, args, timeout); }
    throw e;
  });
}
function profAvatar(u, cls) {
  const n = profName(u), url = u && u.avatar_url;
  return '<span class="pav' + (cls ? " " + cls : "") + '">' + (url ? '<img alt="" src="' + esc(url) + '">' : esc(n.slice(0, 1).toUpperCase())) + "</span>";
}
let homeSeq = 0;
async function renderHome() {
  if (S.favMode) { renderFav(); return; }
  const box = $("#sRes"); if (!box) return;
  const u = prof(), seq = ++homeSeq;
  let head = "";
  if (S.users.length > 1) {
    head = '<div class="profrow">' + S.users.map(x => '<button class="profb' + (u && x.user_id === u.user_id ? " on" : "") + '" data-u="' + esc(x.user_id) + '">' +
      profAvatar(x) + "<span>" + esc(profName(x)) + "</span></button>").join("") + "</div>";
  }
  head += histHtml();
  if (!S.ready) { box.innerHTML = head + '<div class="empty">Wonach suchst du?</div>'; return; }
  box.innerHTML = head + '<div class="spin"></div>';
  const pv = profProv("provider");
  const [pl, fav] = await Promise.all([
    cmdP("music/playlists/library_items", Object.assign({ limit: 60, order_by: "timestamp_added_desc" }, plPv(pv)), 20000)
      .catch(() => cmdP("music/playlists/library_items", Object.assign({ limit: 60, order_by: "sort_name" }, plPv(pv)), 20000)).catch(() => []),
    cmdP("music/tracks/library_items", Object.assign({ favorite: true, limit: 40, order_by: "timestamp_added_desc" }, pv), 20000)
      .catch(() => cmdP("music/tracks/library_items", Object.assign({ favorite: true, limit: 40 }, pv), 20000)).catch(() => [])
  ]);
  if (seq !== homeSeq || S.sRes || (S.nav && S.nav.length)) return;
  S.sItems = [];
  const row = it => { const i = S.sItems.push(it) - 1;
    return '<button class="row" data-i="' + i + '">' + thumb(imgUrl(it, 120)) + '<span class="rm"><span class="r1">' + esc(it.name) +
      '</span>' + subSpan(it) + '' + prog(it) + '</span><span class="go">' + ICON.dots + "</span></button>"; };
  let html = head;
  const p = (pl || []).filter(x => x && x.uri), f = (fav || []).filter(x => x && x.uri);
  if (p.length) html += '<div class="sec"><div class="sech"><span>' + (u ? "Playlists von " + esc(profName(u)) : "Playlists") + '</span><button class="bmore plnew">＋ Neue Playlist</button></div>' + p.map(row).join("") + "</div>";
  else html += '<div class="sec"><div class="sech"><span>Playlists</span><button class="bmore plnew">＋ Neue Playlist</button></div></div>';
  if (f.length) html += '<div class="sec"><div class="sech"><span>Lieblingssongs</span></div>' + f.map(row).join("") + "</div>";
  if (!p.length && !f.length) html += '<div class="empty">Wonach suchst du?</div>';
  box.innerHTML = html;
}
document.addEventListener("click", e => {
  const b = e.target.closest(".profb"); if (!b) return;
  ls.set("jb_prof", b.dataset.u); S.sRes = null; S.favData = null; S.home = {}; S.myFav = null;
  const u = prof(); toast("Musik von " + profName(u));
  if (S.favMode) renderFav(); else if ($("#q").value.trim().length >= 2) doSearch(); else renderHome();
});

/* ---------- Durchklicken: Künstler → Titel/Alben, Album/Playlist → Titel ---------- */
S.nav = [];
function navReset() { if (!S.nav.length) return; S.nav = []; S.navSeq = (S.navSeq || 0) + 1; }
function navPush(it) {
  S.nav.push({ it, data: null, all: false });
  try { history.pushState({ jbNav: S.nav.length }, ""); } catch (e) {}
  renderNav(); loadNav(S.nav[S.nav.length - 1]);
  $("#v-search").scrollTop = 0;
}
window.addEventListener("popstate", () => {
  if (S.skipPop) { S.skipPop = false; return; }
  if (S.playerOpen) { closePlayer(true); return; }
  if (!S.nav.length) { if (S.favMode && S.favCat) { S.favCat = null; paintFav(); $("#v-search").scrollTop = 0; } return; }
  S.nav.pop(); S.navSeq = (S.navSeq || 0) + 1;
  if (S.nav.length) renderNav(); else renderResults();
  $("#v-search").scrollTop = 0;
});
async function loadNav(n) {
  const it = n.it, a = { item_id: String(it.item_id), provider_instance_id_or_domain: it.provider }, seq = S.navSeq = (S.navSeq || 0) + 1;
  try {
    let d;
    if (it.media_type === "artist") {
      d = await artistData(it, a, x => { if (seq === S.navSeq && S.nav[S.nav.length - 1] === n) { n.data = x; renderNav(); } });
    } else if (it.media_type === "album") d = { tracks: await cmd("music/albums/album_tracks", a, 25000) || [] };
    else if (it.media_type === "podcast") {
      // Folgen: neueste zuerst
      const [ep] = await Promise.all([cmd("music/podcasts/podcast_episodes", a, 40000).then(x => x || []), loadProg()]);
      ep.sort((x, y) => ((dateOf(y) || 0) - (dateOf(x) || 0)) || ((y.position || 0) - (x.position || 0)));
      d = { tracks: ep };
    }
    else d = { tracks: await plTracks(a) };
    n.data = d;
  } catch (e) { n.data = { err: errText(e) }; }
  if (seq === S.navSeq && S.nav[S.nav.length - 1] === n) renderNav();
}
/*
 * Lernkarte: Künstler aus der Bibliothek
 * Steht ein Künstler in der Bibliothek, liefert Music Assistant auf „seine Titel“ nur die gespeicherten – hat man ein einziges Album
 * gespeichert, sieht es aus, als gäbe es nur dieses. Darum fragen wir zusätzlich seine Musikdienste: die beliebtesten Titel und alle Alben.
 * Das Gespeicherte erscheint sofort, der Rest wird nachgetragen. Doppeltes (gleicher Name, gleiche Fassung) kommt nur einmal vor.
 */
async function artistData(it, a, early) {
  const ask = (what, arg) => cmd("music/artists/" + what, arg, 25000).then(x => (x || []).filter(y => y && y.uri)).catch(() => []);
  const plain = x => String(x || "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  const join = (lists, key) => { const seen = new Set(), out = []; lists.forEach(l => l.forEach(x => { const k = key(x); if (!seen.has(k)) { seen.add(k); out.push(x); } })); return out; };
  const tKey = x => plain(x.name) + "|" + plain(x.version), aKey = x => tKey(x) + "|" + (x.album_type === "single" || x.album_type === "ep" ? x.album_type : "");
  const [tr, al] = await Promise.all([ask("artist_tracks", a), ask("artist_albums", a)]);
  if (it.provider !== "library") { const top = await ask("top_tracks", a); return { tracks: join([top, tr], tKey), albums: al }; }
  if (tr.length || al.length) early({ tracks: tr, albums: al, more: true });
  /* Dienste des Künstlers: Tidal zuerst, je Dienst alle seine Einträge (manchmal führt ein Dienst denselben Künstler doppelt) */
  const by = new Map();
  (it.provider_mappings || []).forEach(m => { if (!m || !m.provider_instance || m.item_id == null || m.available === false) return;
    const k = m.provider_domain || provDom(m.provider_instance); if (!by.has(k)) by.set(k, []); by.get(k).push({ item_id: String(m.item_id), provider_instance_id_or_domain: m.provider_instance }); });
  const doms = [...by.keys()].sort((x, y) => (y === "tidal") - (x === "tidal"));
  const first = async what => { for (const k of doms) { const ls = join(await Promise.all(by.get(k).slice(0, 3).map(m => ask(what, m))), what === "artist_albums" ? aKey : tKey); if (ls.length) return ls; } return []; };
  const [top, more, all] = await Promise.all([ask("top_tracks", a), first("artist_tracks"), first("artist_albums")]);
  return { tracks: join([top, tr, more], tKey), albums: join([al, all], aKey) };
}
function renderNav() {
  const n = S.nav[S.nav.length - 1], box = $("#sRes"); if (!n) return;
  const it = n.it, d = n.data, art = it.media_type === "artist";
  S.sItems = [];
  let html = '<div class="bhead"><button class="bback" aria-label="Zurück">' + ICON.back + '</button>' +
    '<button class="bfav' + (isFavIt(it) ? " on" : "") + '" aria-label="Favorit">' + ICON.heart + "</button>" + thumb(imgUrl(it, 480), "lg favable" + (art ? " round" : "")) +
    '<span class="rm"><span class="r1">' + favMark(it) + esc(it.name) + '</span>' + subSpan(it) + '' + prog(it) + '</span></div>' +
    '<div class="bacts"><button class="bact pri" data-o="play">' + ICON.play + 'Abspielen</button><button class="bact" data-o="next">' + ICON.nextup +
    'Als Nächstes</button><button class="bact" data-o="add">' + ICON.plus + 'Anstellen</button></div>' + targetRow();
  if (!d) html += '<div class="spin"></div>';
  else if (d.err) html += '<div class="empty">Nicht ladbar: ' + esc(d.err) + "</div>";
  else {
    // große Playlists: erst 200 Titel, beim Runterscrollen je 200 weitere
    const all = (d.tracks || []).filter(x => x && x.uri), q = (n.q || "").trim().toLowerCase();
    // Suchfeld in langen Listen: findet z. B. „Folge 12“ in einer Playlist mit allen Folgen
    if (!art && all.length > 40) html += '<input class="fi navq" type="search" placeholder="In der Liste suchen … (z. B. Folge 12)" autocomplete="off" value="' + esc(n.q || "") + '">';
    const tr = q ? all.filter(t => (unent(t.name) + " " + artistsOf(t)).toLowerCase().includes(q)) : all;
    const max = art && !n.all ? 10 : (q ? 300 : (n.shown || 200));
    if (q && !tr.length) html += '<div class="empty">Nichts gefunden</div>';
    const dup = it.media_type === "playlist" && !q ? plDups(all).length : 0;
    if (dup) html += '<button class="dupb">' + ICON.list + "<span>" + (dup === 1 ? "1 Titel ist doppelt" : dup + " Titel sind doppelt") + "</span><b>Anzeigen</b></button>";
    if (tr.length) {
      html += '<div class="sec"><div class="sech"><span>' + (art ? "Titel" : tr.length + (it.media_type === "podcast" ? " Folgen" : " Titel")) + "</span>" +
        (art && tr.length > 10 ? '<button class="bmore">' + (n.all ? "Weniger" : "Alle " + tr.length) + "</button>" : "") + "</div>";
      tr.slice(0, max).forEach((t, k) => {
        const i = S.sItems.push(t) - 1, no = it.media_type === "album" ? (t.track_number || k + 1) : null;
        html += '<button class="row" data-i="' + i + '">' + (no != null ? '<span class="tno">' + no + "</span>" : thumb(imgUrl(t, 120))) +
          '<span class="rm"><span class="r1">' + esc(t.name) + '</span>' + (it.media_type === "album" ? '<span class="r2">' + esc(artistsOf(t) || fmt(t.duration)) + "</span>" : subSpan(t)) +
          '</span><span class="go">' + ICON.dots + "</span></button>";
      });
      if (!art && tr.length > max) html += '<button class="more navmore">Weitere laden (' + max + " von " + tr.length + ")</button>";
      html += "</div>";
    }
    const al = (d.albums || []).filter(x => x && x.uri);
    if (al.length) {
      const cap = n.allAl ? al.length : 12;
      html += '<div class="sec"><div class="sech"><span>Alben</span>' + (al.length > 12 ? '<button class="bmore" data-al="1">' + (n.allAl ? "Weniger" : "Alle " + al.length) + "</button>" : "") + "</div>";
      al.sort((x, y) => (+y.year || 0) - (+x.year || 0)).slice(0, cap).forEach(x => {
        const i = S.sItems.push(x) - 1;
        html += '<button class="row" data-i="' + i + '">' + thumb(imgUrl(x, 120)) + '<span class="rm"><span class="r1">' + esc(x.name) +
          '</span><span class="r2">' + esc([x.year, x.album_type && x.album_type !== "unknown" ? ({ album: "Album", single: "Single", ep: "EP", compilation: "Sampler" }[x.album_type] || "") : ""].filter(Boolean).join(" · ") || "Album") +
          '</span></span><span class="go">' + ICON.dots + "</span></button>";
      });
      html += "</div>";
    }
    if (d.more) html += '<div class="spin"></div>';
    if (!tr.length && !al.length) html += '<div class="empty">Keine Titel gefunden</div>';
  }
  box.innerHTML = html;
  fillArt(n);
  fitMarks();
}
/* Playlist-Titel kommen von MA oft ohne Cover → einzeln nachschlagen (music/item_by_uri), gemerkt pro URI */
const artCache = {};
async function fillArt(n) {
  const box = $("#sRes"), seq = S.navSeq, todo = [];
  box.querySelectorAll(".row[data-i]").forEach(row => {
    const it = S.sItems[+row.dataset.i];
    if (!it || it.media_type !== "track" || imgUrl(it, 120) || row.querySelector(".tno")) return;
    todo.push([row, it]);
  });
  const head = box.querySelector(".bhead .th");
  let headDone = !!(head && head.querySelector("img"));
  const put = (row, it, url) => {
    const th = row.querySelector(".th"); if (!th || !url) return;
    if (!th.querySelector("img")) th.insertAdjacentHTML("beforeend", '<img loading="lazy" alt="" src="' + esc(url) + '">');
    if (!headDone && head) { head.insertAdjacentHTML("beforeend", '<img alt="" src="' + esc(url.replace(/size=\d+/, "size=256")) + '">'); headDone = true; }
  };
  // Kopf ohne Bild: erstes Titel-Cover nehmen, das schon da ist
  if (!headDone) { const r = box.querySelector(".row[data-i] .th img"); if (r && head) { head.insertAdjacentHTML("beforeend", '<img alt="" src="' + esc(r.getAttribute("src").replace(/size=\d+/, "size=256")) + '">'); headDone = true; } }
  let i = 0;
  const worker = async () => {
    while (i < todo.length) {
      if (seq !== S.navSeq || S.nav[S.nav.length - 1] !== n) return;
      const [row, it] = todo[i++];
      let url = artCache[it.uri];
      if (url === undefined) {
        try { const full = await cmd("music/item_by_uri", { uri: it.uri }, 15000); url = imgUrl(full, 120) || ""; if (full && url) it.image = pickImg(full) || pickImg(full.album); }
        catch (e) { url = ""; }
        artCache[it.uri] = url;
      }
      if (row.isConnected) put(row, it, url);
    }
  };
  await Promise.all([worker(), worker(), worker(), worker()]);
}
/* Wo soll es laufen? Gewählter Lautsprecher hervorgehoben in der Mitte, zuerst die spielenden, dann alle anderen –
   antippen wechselt das Ziel direkt (nicht mehr aus Versehen auf dem falschen Gerät starten) */
function targetRow() {
  const cur = S.pid, pl = playerList();
  const ids = pl.map(p => p.player_id), run = pl.filter(p => pstate(p) === "playing").map(p => p.player_id);
  /* feste Reihenfolge (der Gewählte steht im Rad ohnehin in der Mitte) – sonst würfelt jeder Wechsel die Nachbarn durcheinander */
  const order = [...new Set((ids.includes(cur) ? [] : [cur]).concat(run, ids))].filter(Boolean);
  return '<div class="ptl">Abspielen auf</div><div class="chips ptarget">' + order.map(id => {
    const p = S.players[id]; if (!p) return "";
    return '<button class="chip' + (id === cur ? " on" : "") + '" data-p="' + esc(id) + '">' + (pstate(p) === "playing" ? '<span class="eq on"><i></i><i></i><i></i></span>' : "") + esc(pname(p)) + "</button>";
  }).join("") + "</div>";
}
/** Klick auf einen Ziel-Knopf (in Menü oder Detailseite) */
function pickTarget(ch) {
  ch.parentNode.querySelectorAll(".chip").forEach(x => x.classList.toggle("on", x === ch));
  if (ch.parentNode._go) ch.parentNode._go(ch, true); else toMiddle(ch.parentNode, ch, true);
  selectPlayer(ch.dataset.p);
}
function openItem(it) {
  // Titel aus einer geöffneten Playlist/Album/Podcast: ganze Liste ab diesem Titel abspielen
  const n = S.nav && S.nav[S.nav.length - 1], box = n && ["playlist", "album", "podcast"].includes(n.it.media_type) &&
    n.data && (n.data.tracks || []).some(x => x && x.uri === it.uri) ? n.it : null;
  const target = targetRow();
  const html = '<div class="ihead">' + thumb(imgUrl(it, 240), "lg" + (it.media_type === "artist" ? " round" : "")) +
    '<span class="rm"><span class="r1">' + esc(it.name) + '</span>' + subSpan(it) + "" + prog(it) + "</span></div>" + target +
    (box ? '<button class="act pri" data-o="from">' + ICON.play + (box.media_type === "podcast" ? "Podcast ab dieser Folge" : box.media_type === "album" ? "Album ab hier" : "Playlist ab hier") + "</button>" : "") +
    '<button class="act' + (box ? "" : " pri") + '" data-o="play">' + ICON.play + (box ? "Nur diesen Titel spielen" : "Jetzt spielen") + "</button>" +
    '<button class="act" data-o="next">' + ICON.nextup + "Als Nächstes</button>" +
    (it.media_type === "track" ? '<button class="act" data-o="place">' + PLACE_ICO + "In Warteschlange platzieren</button>" : "") +
    '<button class="act" data-o="add">' + ICON.plus + "Hinten anstellen</button>" +
    (it.media_type === "track" ? '<button class="act" data-o="pl">' + ICON.list + "Zur Playlist hinzufügen</button>" : "") +
    (box && box.media_type === "playlist" && box.is_editable !== false && box.provider === "library" ? '<button class="act" data-o="plrm">Aus dieser Playlist entfernen</button>' : "") +
    '<button class="act ghost" data-o="">Abbrechen</button>';
  openSheet("item", html, c => {
    c.querySelectorAll(".ptarget .chip").forEach(ch => ch.onclick = () => pickTarget(ch));
    c.querySelectorAll(".act").forEach(b => {
      b.onclick = () => { closeSheet(); const o = b.dataset.o;
        if (o === "from") playFrom(box, it); else if (o === "pl") later(() => plPick([it.uri], unent(it.name), it), 260, "pl");
        else if (o === "place") later(() => placeItem(it), 260, "pl");
        else if (o === "plrm") plRemove(n, it); else if (o) enqueue(it, o); };
    });
  });
}
/* ---------- Eigene Playlists: anlegen, Titel hinzufügen/entfernen ----------
   MA kennt dafür drei Befehle: create_playlist (Name + Anbieter), add_playlist_tracks und remove_playlist_tracks
   (jeweils mit der Bibliotheks-Nummer der Playlist). Eine Playlist bei Spotify/Tidal erscheint auch in deren App,
   nimmt aber nur Titel dieses Anbieters. */
/* Anbieter, bei denen dieses Profil Playlists anlegen kann – die MA-eigene Ablage ("Jukebox") ist immer dabei */
function plProviders() {
  const u = prof(), f = u && Array.isArray(u.provider_filter) ? u.provider_filter : [];
  const l = (S.plProv || []).filter(p => p.builtin || !f.length || f.includes(p.id));
  return l.sort((a, b) => (a.builtin ? 1 : 0) - (b.builtin ? 1 : 0));   // Konto des Profils zuerst
}
/* Konto-Filter des Profils um die MA-eigene Ablage ergänzen: Jukebox-Playlists sollen in den Listen auftauchen */
function plPv(pv) {
  if (!pv || !pv.provider) return pv || {};
  const b = (S.plProv || []).filter(p => p.builtin).map(p => p.id).filter(id => !pv.provider.includes(id));
  return b.length ? { provider: pv.provider.concat(b) } : pv;
}
const plShort = p => p.builtin ? "Music Assistant" : provOwner(p.id) ? p.name.replace(/\s*\[.*\]$/, "") : p.name;   // wem das Konto gehört, zeigt das Profilbild am Logo
const plProvLabel = p => p.builtin ? "Jukebox (Music Assistant)" : p.name;
/* Bei welchen Musikdiensten gibt es diesen Titel? (Tidal, Spotify …) – steht in provider_mappings */
async function plDomains(it) {
  let m = it && it.provider_mappings;
  if ((!m || !m.length) && it && it.uri) { try { const full = await cmd("music/item_by_uri", { uri: it.uri }, 15000); m = full && full.provider_mappings; } catch (e) {} }
  const d = new Set();
  (m || []).forEach(x => { if (x && x.provider_domain) d.add(x.provider_domain); if (x && x.provider_instance) d.add(x.provider_instance); });
  if (it && it.provider && it.provider !== "library") d.add(it.provider);
  return d;
}
/*
 * Lernkarte: Wann ist ein Titel doppelt?
 * Derselbe Song hat bei Tidal und Spotify verschiedene Adressen. Darum vergleichen wir Name + Fassung + Künstler. Die Fassung gehört dazu:
 * „Radio Edit“ und „Extended Mix“ sind für ein Set zwei verschiedene Titel.
 */
const dupKey = t => [unent(t.name || ""), t.version || "", artistsOf(t)].join("|").toLowerCase().replace(/\s+/g, " ").trim();
function plDups(tr) {
  const seen = new Map(), out = [];
  (tr || []).forEach((t, i) => {
    if (!t || !t.uri || t.media_type !== "track") return;
    const k = dupKey(t), pos = t.position != null ? +t.position : i + 1;
    if (seen.has(k)) out.push({ t, k, pos, first: seen.get(k) }); else seen.set(k, pos);
  });
  return out;
}
/* Alle Titel einer Playlist. Ohne Angabe hört Music Assistant nach 500 auf; ältere Versionen kennen „limit“ nicht */
async function plTracks(a, fresh) {
  try { return await cmd("music/playlists/playlist_tracks", Object.assign({ limit: 0 }, a, fresh ? { force_refresh: true } : {}), 60000) || []; }
  catch (e) { return await cmd("music/playlists/playlist_tracks", a, 40000) || []; }
}
/* Doppelte Titel einer Playlist zeigen und (wenn man sie bearbeiten darf) entfernen – der erste bleibt immer stehen */
function dupSheet(n) {
  if (!n || !n.data) return;
  const l = plDups(n.data.tracks), it = n.it, can = it.is_editable !== false && it.provider === "library";
  if (!l.length) return;
  openSheet("dups", '<div class="shh">' + (l.length === 1 ? "1 Titel ist doppelt" : l.length + " Titel sind doppelt") + '</div><div class="rshint" style="margin:0 6px 8px">' +
    (can ? "Der erste bleibt in der Playlist, entfernt wird nur der zweite." : "Diese Playlist lässt sich hier nicht bearbeiten.") + '</div><div class="plist duplist">' +
    l.map((d, i) => '<div class="dupr">' + thumb(imgUrl(d.t, 120)) + '<span class="rm"><span class="r1">' + esc(d.t.name + (d.t.version ? " (" + d.t.version + ")" : "")) + "</span>" + subSpan(d.t) +
      '<span class="r2">Platz ' + d.first + " und " + d.pos + "</span></span>" + (can ? '<button class="ib" data-d="' + i + '" aria-label="Entfernen">' + ICON.x + "</button>" : "") + "</div>").join("") + "</div>" +
    (can && l.length > 1 ? '<button class="act" data-o="all">Alle ' + l.length + " doppelten entfernen</button>" : "") + '<button class="act ghost" data-o="">Schließen</button>',
    c => {
      c.querySelectorAll("[data-d]").forEach(b => b.onclick = () => { closeSheet(); dupRemove(n, [l[+b.dataset.d]]); });
      c.querySelectorAll(".act").forEach(b => b.onclick = () => { closeSheet(); if (b.dataset.o) dupRemove(n, l); });
    });
}
async function dupRemove(n, want) {
  try {
    /* Plätze frisch holen: hat jemand die Playlist inzwischen geändert, darf nicht der falsche Titel verschwinden */
    const now = plDups(await plTracks({ item_id: String(n.it.item_id), provider_instance_id_or_domain: n.it.provider }, true));
    const hit = want.map(w => now.find(d => d.pos === w.pos && d.t.uri === w.t.uri)).filter(Boolean);
    if (hit.length !== want.length) { toast("Die Playlist hat sich geändert – bitte noch einmal ansehen"); n.data = null; renderNav(); loadNav(n); return; }
    await cmdP("music/playlists/remove_playlist_tracks", { db_playlist_id: n.it.item_id, positions_to_remove: hit.map(d => d.pos), uris: hit.map(d => d.t.uri) }, 30000);
    toast(hit.length === 1 ? "Entfernt: " + unent(hit[0].t.name) : hit.length + " doppelte Titel entfernt");
    n.data = null; renderNav(); later(() => loadNav(n), 2000, "plrm");
  } catch (e) { toast("Entfernen: " + errText(e)); }
}
/* MA überspringt Titel, die schon in der Playlist sind, stillschweigend – darum vorher nachsehen und es sagen */
async function plAdd(pl, uris, its) {
  try {
    let have = [];
    try { have = await plTracks({ item_id: String(pl.item_id), provider_instance_id_or_domain: pl.provider || "library" }); } catch (e) {}
    const hu = new Set(have.map(t => t && t.uri).filter(Boolean)), hk = new Set(have.filter(Boolean).map(dupKey));
    const of = new Map((its || []).filter(Boolean).map(t => [t.uri, t]));
    const total = uris.length;
    uris = uris.filter(u => {
      if (hu.has(u)) return false;
      const t = of.get(u), k = t && dupKey(t);
      if (k && hk.has(k)) return false;
      hu.add(u); if (k) hk.add(k);          // auch innerhalb der neuen Titel nichts doppelt
      return true;
    });
    const dup = total - uris.length;
    if (!uris.length) { toast(total === 1 ? "Schon in „" + unent(pl.name) + "“ – nicht doppelt hinzugefügt" : "Alle " + total + " Titel sind schon in „" + unent(pl.name) + "“"); return true; }
    await cmdP("music/playlists/add_playlist_tracks", { db_playlist_id: pl.item_id, uris }, 120000);
    toast((total === 1 ? "Hinzugefügt zu „" : uris.length + " Titel in „") + unent(pl.name) + "“" + (dup ? " · " + dup + " doppelte ausgelassen" : ""));
    S.home = {}; S.favData = null;
    return true;
  } catch (e) { toast("Playlist: " + errText(e)); return false; }
}
/*
 * Auswahl: in welche Playlist? Gruppiert nach Speicherort.
 * Ein Tidal-Titel kann in Tidal-Playlists oder in die Jukebox (MA, mischt alle Quellen) – aber nicht in eine
 * Spotify-Playlist. Darum zeigt die Auswahl bei einem einzelnen Titel nur die passenden Dienste.
 */
async function plPick(uris, label, item, its) {
  uris = (uris || []).filter(Boolean);
  if (!uris.length) { toast("Kein Titel zum Hinzufügen"); return; }
  openSheet("plpick", '<div class="shh">Zur Playlist hinzufügen</div><div class="spin"></div>');
  const doms = item ? await plDomains(item) : null;
  let groups = plProviders();
  if (doms && doms.size) groups = groups.filter(p => p.builtin || doms.has(p.id) || doms.has(p.domain));
  let l = [];
  /* Seitenweise ALLE holen: Mit einer festen Grenze von 300 fehlten bei großen Bibliotheken die Listen am Ende des Alphabets */
  try {
    for (let off = 0; off < 6000; off += 300) {
      const part = await cmdP("music/playlists/library_items", Object.assign({ limit: 300, offset: off, order_by: "sort_name" }, groups.length ? { provider: groups.map(p => p.id) } : {}), 20000) || [];
      l = l.concat(part); if (part.length < 300) break;
    }
  } catch (e) { if (!l.length) toast("Playlists konnten nicht geladen werden"); }
  if (sheetKind !== "plpick") return;
  l = l.filter(x => x && x.uri && x.is_editable !== false);
  const instOf = x => (x.provider_mappings || []).map(m => m && m.provider_instance).filter(Boolean);
  const rowOf = x => { const i = l.indexOf(x); return '<button class="row lrow" data-i="' + i + '">' + thumb(imgUrl(x, 120)) + '<span class="rm"><span class="r1">' + esc(x.name) + "</span></span></button>"; };
  let body = "", top = "";
  /* Oben umschalten, wohin: Musikdienst oder Music Assistant. Darunter nur dessen Playlists – vorher stand alles untereinander
     und „in Music Assistant anlegen“ erst am Ende der langen Liste. Umschalten geht auch durch Wischen über die Liste. */
  let tab = groups.length ? (groups.find(p => p.id === ls.get("jb_pltab")) || groups[0]).id : "";
  if (groups.length) {
    if (groups.length > 1) top = '<div class="plmk">' + groups.map(p => '<button type="button" class="plnewb plt' + (p.id === tab ? " on" : "") + '" data-g="' + esc(p.id) + '">' + provIcons([p.id]) + '<span class="pln">' + esc(plShort(p)) + "</span></button>").join("") + "</div>";
    groups.forEach(p => {
      const mine = l.filter(x => instOf(x).includes(p.id));
      body += '<div class="plg" data-g="' + esc(p.id) + '"' + (p.id === tab ? "" : " hidden") + '><button class="act plnewb" data-n="' + esc(p.id) + '">' + ICON.plus + '<span class="pln">Neue Playlist</span>' + provIcons([p.id]) + "</button>" +
        (p.builtin ? '<div class="rshint" style="margin:0 6px 6px">Hier dürfen Titel aus allen Musikdiensten gemischt werden.</div>' : "") + (mine.map(rowOf).join("") || '<div class="empty">Noch keine Playlist vorhanden</div>') + "</div>";
    });
  }
  else body = '<button class="act plnewb" data-n="-">' + ICON.plus + "Neue Playlist</button>" + l.map(rowOf).join("");
  const html = '<div class="shh">' + (uris.length === 1 ? "„" + esc(label || "Titel") + "“" : uris.length + " Titel") + " zur Playlist</div>" + top +
    '<div class="plist">' + body + '</div><button class="act ghost" data-n="">Abbrechen</button>';
  openSheet("plpick", html, c => {
    const go = id => { if (!id) return; tab = id; ls.set("jb_pltab", id);
      c.querySelectorAll(".plt").forEach(b => b.classList.toggle("on", b.dataset.g === id)); c.querySelectorAll(".plg").forEach(g => { g.hidden = g.dataset.g !== id; }); c.querySelector(".plist").scrollTop = 0; };
    c.querySelectorAll(".plt").forEach(b => b.onclick = () => go(b.dataset.g));
    if (groups.length > 1) swipeTabs(c.querySelector(".plist"), () => true, () => [...c.querySelectorAll(".plg:not([hidden])")], dir => go(around(groups.map(p => p.id), tab, dir)));
    c.querySelectorAll(".row[data-i]").forEach(b => b.onclick = () => { closeSheet(); plAdd(l[+b.dataset.i], uris, its || [item]); });
    c.querySelectorAll(".act").forEach(b => b.onclick = () => { const n = b.dataset.n; closeSheet(); if (n) later(() => plNew(uris, n === "-" ? "" : n, its || [item]), 260, "pl"); });
  });
}
/* Neue Playlist: Name + wo sie gespeichert wird (provId fest vorgegeben oder Auswahl); uris kommen gleich hinein */
function plNew(uris, provId, its) {
  uris = (uris || []).filter(Boolean);
  const pv = plProviders(), fix = provId && pv.find(p => p.id === provId);
  const html = '<div class="shh">Neue Playlist' + (fix ? " · " + esc(plShort(fix)) : "") + '</div><input class="fi" id="plName" type="text" maxlength="80" placeholder="Name der Playlist" autocomplete="off">' +
    (!fix && pv.length > 1 ? '<div class="ptl">Speichern bei</div><div class="plmk">' + pv.map((p, i) => '<button type="button" class="plnewb plw' + (i ? "" : " on") + '" data-w="' + esc(p.id) + '">' + provIcons([p.id]) + '<span class="pln">' + esc(plShort(p)) + "</span></button>").join("") +
      '</div><div class="rshint" style="margin:2px 4px 8px">In Music Assistant dürfen Titel aus allen Musikdiensten hinein, sonst nur die des gewählten Dienstes.</div>' : "") +
    '<button class="act pri" data-o="ok">' + (uris.length ? "Anlegen und " + (uris.length === 1 ? "Titel" : uris.length + " Titel") + " hinzufügen" : "Anlegen") + "</button>" +
    '<button class="act ghost" data-o="">Abbrechen</button>';
  openSheet("plnew", html, c => {
    const inp = c.querySelector("#plName"); setTimeout(() => { try { inp.focus(); } catch (e) {} }, 300);
    const go = async () => {
      const name = inp.value.trim(); if (!name) { toast("Bitte einen Namen eingeben"); return; }
      const sel = c.querySelector(".plw.on"), prov = fix ? fix.id : sel ? sel.dataset.w : (pv[0] && pv[0].id);
      closeSheet();
      try {
        const pl = await cmdP("music/playlists/create_playlist", Object.assign({ name }, prov ? { provider_instance_or_domain: prov } : {}), 30000);
        if (!pl || pl.item_id == null) throw new Error("keine Antwort");
        S.home = {}; S.favData = null;
        // gleich als Favorit merken → steht unter Start → Favoriten → Playlists (mit Suchfeld)
        try { await toggleFav(pl); } catch (e) {}
        if (uris.length) await plAdd(pl, uris, its); else toast("Playlist „" + name + "“ angelegt (❤️ Favorit)");
        if (!$("#q").value.trim() && !(S.nav && S.nav.length) && !S.favMode) renderHome();
      } catch (e) { toast("Playlist anlegen: " + errText(e)); }
    };
    c.querySelectorAll(".plw").forEach(b => b.onclick = () => c.querySelectorAll(".plw").forEach(x => x.classList.toggle("on", x === b)));
    c.querySelectorAll(".act").forEach(b => b.onclick = () => { if (b.dataset.o) go(); else closeSheet(); });
    inp.onkeydown = e => { if (e.key === "Enter") go(); };
  });
}
/* Titel aus der geöffneten Playlist entfernen (MA zählt die Plätze ab 1 und liefert sie als "position") */
async function plRemove(n, it) {
  const tr = (n.data && n.data.tracks) || [], idx = tr.indexOf(it);
  const pos = it.position != null ? +it.position : idx + 1;
  if (pos < 1) return;
  try {
    await cmdP("music/playlists/remove_playlist_tracks", { db_playlist_id: n.it.item_id, positions_to_remove: [pos] }, 30000);
    toast("Entfernt: " + unent(it.name));
    n.data = null; renderNav(); later(() => loadNav(n), 1500, "plrm");   // MA entfernt im Hintergrund – kurz warten
  } catch (e) { toast("Entfernen: " + errText(e)); }
}
/* Laufenden Titel / ganze Warteschlange in eine Playlist */
function plCurrent() {
  const ci = S.q && S.q.current_item, mi = ci && ci.media_item;
  if (!mi || mi.media_type !== "track" || !mi.uri) { toast("Nur Musiktitel lassen sich in Playlists speichern"); return; }
  plPick([mi.uri], unent(mi.name), mi);
}
async function plQueue() {
  try {
    const r = await cmd("player_queues/items", { queue_id: S.qid, limit: 500, offset: 0 }, 30000) || [];
    const uris = [], its = []; r.forEach(x => { const m = x && x.media_item; if (m && m.media_type === "track" && m.uri && !uris.includes(m.uri)) { uris.push(m.uri); its.push(m); } });
    if (!uris.length) { toast("Keine Musiktitel in der Warteschlange"); return; }
    plPick(uris, "", null, its);
  } catch (e) { toast("Warteschlange: " + errText(e)); }
}

/** Name des gewählten Lautsprechers (für die Bestätigung „… · Wohnzimmer“) */
function whereName() { const p = S.players[S.pid]; return p ? "🔈 " + pname(p) : ""; }
/* Playlist/Album/Podcast ab einem bestimmten Titel – der Rest der Liste folgt */
async function playFrom(list, it) {
  const ok = await qc("play_media", Object.assign({ media: list.uri, option: "replace", start_item: it.uri }, profUser()));
  if (!ok) return;
  toast("▶ " + unent(list.name) + " ab „" + unent(it.name) + "“ · " + whereName()); skipFx();
}
/* Ganze Listen (Playlist, Album, Künstler, Podcast, Hörbuch) ersetzen beim Abspielen die Warteschlange,
   einzelne Titel werden nur eingeschoben. Radio läuft endlos – was dahinter stünde, käme nie dran → auch ersetzen */
const LIST_TYPES = ["playlist", "album", "artist", "podcast", "audiobook", "radio"];
/* Hinten anstellen: übers Add-on – es setzt den Titel hinter die eigenen Songs, Autoplay-Titel bleiben dahinter.
   Klappt das nicht (z. B. altes Add-on), normal bei MA anhängen. */
async function addBehind(it) {
  const qid = S.qid || S.pid;
  if (!qid) { toast("Erst einen Lautsprecher wählen"); return false; }
  try {
    const r = await fetch("party/queue/add", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ queue_id: qid, media: it.uri }, profUser())) });
    if (r.ok) { later(loadQueue, 300, "lq"); return true; }
  } catch (e) {}
  return qc("play_media", Object.assign({ media: it.uri, option: "add" }, profUser()));
}
async function enqueue(it, opt) {
  const o = opt === "play" && LIST_TYPES.includes(it.media_type) ? "replace" : opt;
  /* Lernkarte: Music Assistant bereitet den nächsten Titel samt Übergang weit im Voraus vor (grob 1,5–2 Minuten vor dem Ende).
     Ab dann ist der Platz direkt hinter dem laufenden Titel vergeben – „Als Nächstes“ landet erst dahinter. Das sagen wir ehrlich an. */
  const q0 = S.q, late = opt === "next" && q0 && q0.state === "playing" && q0.index_in_buffer != null && q0.current_index != null && q0.index_in_buffer > q0.current_index;
  const ok = o === "add" ? await addBehind(it) : await qc("play_media", Object.assign({ media: it.uri, option: o }, profUser()));
  if (!ok) return;
  toast((opt === "play" ? "Spielt jetzt: " + it.name : opt === "next" ? (late ? "Kommt als Übernächstes (der nächste Titel ist schon vorbereitet): " : "Kommt als Nächstes: ") + it.name : "Hinten angestellt: " + it.name) + " · " + whereName());
  if (opt === "play") skipFx();
}

/* ---------- Warteschlange (Liste) ---------- */
function itemsDirty() { S.itemsOk = false; if (S.tab === "queue") later(loadItems, 250, "items"); }
async function loadItems() {
  const box = $("#qList");
  if (!S.ready || !S.qid) { S.items = []; renderItems(); return; }
  const q = S.q, ci = q && q.current_index != null ? q.current_index : -1;
  const cur = q && q.current_item ? q.current_item.queue_item_id : null;
  const seq = ++S.iSeq;
  if (!S.items.length && !box.children.length) box.innerHTML = '<div class="spin"></div>';
  try {
    /* ab dem aktuellen Titel holen und ihn herausfiltern – klappt, egal ob MA ihn mitliefert */
    const r = await cmd("player_queues/items", { queue_id: S.qid, limit: 100, offset: Math.max(0, ci) });
    if (seq !== S.iSeq) return;
    S.items = (r || []).filter(x => x && x.queue_item_id !== cur);
    S.itemsOk = true;
  } catch (e) {
    if (seq !== S.iSeq) return;
    toast("Warteschlange: " + errText(e));
  }
  renderItems();
}
/* Titel bis index_in_buffer sind schon geladen und lassen sich nicht mehr verschieben */
function canMoveUp(i) {
  const q = S.q; if (!q || i < 1) return false;
  const ci = q.current_index == null ? -1 : q.current_index;
  const buf = q.index_in_buffer == null ? ci : q.index_in_buffer;
  return ci + i > buf;
}
/* Von Autoplay ausgesucht (nicht von dir): ∞ hinter dem Titel */
const INF = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 12c-1.8-2.7-3.4-4-5.3-4a4 4 0 0 0 0 8c1.9 0 3.5-1.3 5.3-4s3.4-4 5.3-4a4 4 0 0 1 0 8c-1.9 0-3.5-1.3-5.3-4z"/></svg>';
const autoMark = it => it && it.added_by_autoplay ? '<span class="qauto" title="Von Autoplay ausgesucht" aria-label="Von Autoplay ausgesucht">' + INF + "</span>" : "";
/* Woher kommt die Musik? MA merkt sich die Quellen der Warteschlange (Playlist, Album, Endless Mix …) */
function paintSource(q) {
  const el = $("#qSrc"); if (!el) return;
  let src = ((q && q.sources) || []).filter(s => s && s.name && s.media_type !== "track");
  const cur = (q && q.current_item) || {}, box = cur.origin && cur.origin.container;
  /* Music Assistant vergisst die Quelle, sobald die Playlist durch ist und Autoplay übernimmt. Woher der laufende Titel kommt, steht aber an ihm selbst */
  if (cur.added_by_autoplay || !src.length && !box && S.items[0] && S.items[0].added_by_autoplay) {
    if (el.dataset.k !== "auto") { el.dataset.k = "auto"; el.classList.remove("cov"); el.innerHTML = INF + ' <b>Autoplay</b><span class="qsa">sucht passende Titel aus</span>'; }
    el.hidden = false; return;
  }
  if (!src.length && box && box.name) src = [box];
  if (!src.length) { el.hidden = true; el.dataset.k = ""; return; }
  const last = src[src.length - 1];
  const kind = /radio_playlist/.test(last.provider || last.uri || "") ? "📻 Endless Mix" :
    ({ playlist: "🎶 Playlist", album: "💿 Album", artist: "🎤 Künstler", radio: "📻 Radio", podcast: "🎙 Podcast", audiobook: "📖 Hörbuch" })[last.media_type] || "▶ Quelle";
  const name = String(last.name).replace(/ Endless Mix$/, ""), img = imgUrl(last, 512), more = src.length > 1 ? " + " + (src.length - 1) + " weitere" : "";
  /* Mit Cover (Playlist, Album, Sender …) als kleine Karte, ohne Cover als einfache Zeile. Nur bei Änderung neu zeichnen, sonst flackert das Bild */
  const key = [kind, name, img, more].join("|");
  if (el.dataset.k !== key) {
    el.dataset.k = key; el.classList.toggle("cov", !!img);
    el.innerHTML = img ? '<img alt="" src="' + esc(img) + '"><span class="qst"><span>' + kind + (more ? esc(more) : "") + "</span><b>" + esc(name) + "</b></span>"
      : kind + ": <b>" + esc(name) + "</b>" + esc(more);
    const im = el.querySelector("img"); if (im) im.onerror = () => { im.remove(); el.classList.remove("cov"); };
  }
  el.hidden = false;
}
/*
 * Lernkarte: Schild „128 · 9A“ an den Titeln der Warteschlange
 * Links das Tempo (Schläge pro Minute), rechts die Tonart im Camelot-Rad – dieselbe Schreibweise wie in DJ-Programmen (Engine DJ,
 * Rekordbox): Zahl 1–12, A = Moll, B = Dur. Harmonisch passen: gleiche Angabe, eine Zahl daneben (9A ↔ 8A, 10A) oder gleiche Zahl
 * mit anderem Buchstaben (9A ↔ 9B). Die Tonart ist eingefärbt wie auf dem Camelot-Rad. Grün unterlegt ist eine ganze Zeile, wenn
 * der Titel zum LAUFENDEN passt (Tonart und Tempo höchstens 4 BPM daneben).
 * Die Daten kommen aus der Klang-Analyse von Music Assistant; ein Titel, der noch nie ganz gelaufen ist, hat kein Schild.
 */
const TAGS = new Map();   // Titel-Adresse → { bpm, key } | { miss: Zeitpunkt } (gefragt, nichts bekannt)
let tagsBusy = false;
const tagId = it => { const m = (it && it.media_item) || {}; return m.uri || (it && it.queue_item_id) || ""; };
function tagOf(it) {
  const m = (it && it.media_item) || {}, a = m.audio_metadata || {};
  if (a.bpm || a.camelot_key) return { bpm: a.bpm || null, key: a.camelot_key || null };
  const t = TAGS.get(tagId(it));
  return t && !t.miss ? t : null;
}
function camFit(a, b) {
  const x = /^(\d{1,2})([AB])$/.exec(String(a || "").toUpperCase()), y = /^(\d{1,2})([AB])$/.exec(String(b || "").toUpperCase());
  if (!x || !y) return null;
  return x[2] === y[2] ? [0, 1, 11].includes((+x[1] - +y[1] + 12) % 12) : x[1] === y[1];
}
/* Passen zwei Titel zusammen? Eine Regel für Punkt und Hervorhebung: Tonart passt (Camelot) UND Tempo höchstens 4 BPM daneben.
   → true = passt · false = passt sicher nicht (Tonart oder Tempo) · null = es fehlt eine Angabe */
const FIT_BPM = 4;
function fitPair(x, y) {
  const a = tagOf(x), b = tagOf(y); if (!a || !b) return null;
  const key = camFit(a.key, b.key), bpm = a.bpm && b.bpm ? Math.abs(a.bpm - b.bpm) <= FIT_BPM : null;
  if (key === false || bpm === false) return false;
  return key === true && bpm === true ? true : null;
}
/* Farbe der Tonart wie auf dem Camelot-Rad: jede der 12 Zahlen hat ihren Farbton, Nachbarn im Rad sehen sich ähnlich.
   A (Moll) kräftig, B (Dur) heller – so erkennt man passende Titel schon an der Farbe. */
const CAM_HUE = [0, 170, 140, 95, 55, 35, 15, 350, 320, 285, 255, 220, 195];
function camColor(key) {
  const m = /^(\d{1,2})([AB])$/.exec(String(key || "").toUpperCase()); if (!m || !CAM_HUE[+m[1]]) return "";
  return m[2] === "A" ? "background:hsl(" + CAM_HUE[+m[1]] + ",70%,42%);color:#fff" : "background:hsl(" + CAM_HUE[+m[1]] + ",85%,72%);color:#111";
}
function tagHtml(it) {
  const t = tagOf(it); if (!t) return "";
  return '<span class="kt" title="Tempo · Tonart (Camelot)">' + (t.bpm ? Math.round(t.bpm) : "–") +
    (t.key ? '<b style="' + camColor(t.key) + '">' + esc(t.key) + "</b>" : "") + "</span>";
}
/* „Passt jetzt“: Tonart passt zum LAUFENDEN Titel (Camelot) und das Tempo liegt höchstens 4 Schläge pro Minute daneben.
   Solche Titel werden in der ganzen Warteschlange hervorgehoben und lassen sich mit einem Tipp als Nächstes einreihen. */
function fitsNow(it, cur) { return fitPair(cur, it) === true; }
/* Tempo und Tonart gezielt für eine Handvoll Titel holen (ohne den Analyse-Helfer anzustoßen) */
async function tagsFor(list) {
  const ask = {};
  list.forEach(it => {
    const id = tagId(it), m = (it && it.media_item) || {}, sd = (it && it.streamdetails) || {}, old = TAGS.get(id);
    if (!id || tagOf(it) || (old && Date.now() - old.miss < 120000)) return;
    const keys = [[sd.provider, sd.item_id], [m.provider, m.item_id]].concat((m.provider_mappings || []).map(x => [x.provider_instance, x.item_id])).filter(k => k[0] && k[1] != null && k[0] !== "library");
    if (keys.length) ask[id] = keys.slice(0, 8);
  });
  if (!Object.keys(ask).length) return false;
  try {
    const r = await fetch("party/tags", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ items: ask, quiet: true }) }), got = (r.ok && (await r.json()).tags) || {};
    Object.keys(ask).forEach(id => TAGS.set(id, got[id] || { miss: Date.now() }));
    return Object.keys(got).length > 0;
  } catch (e) { return false; }
}
/* In einer geöffneten Playlist: Titel, die zum LAUFENDEN passen, grün – der Pfeil spielt sie als Nächstes */
function fitMarks() {
  const n = S.nav && S.nav[S.nav.length - 1]; if (!n || n.it.media_type !== "playlist") return;
  const cur = S.q && S.q.current_item, cu = cur && cur.media_item && cur.media_item.uri;
  if (cur && !tagOf(cur)) tagsFor([cur]).then(ok => { if (ok) fitMarks(); });
  $("#sRes").querySelectorAll(".row[data-i]").forEach(r => {
    const t = S.sItems[+r.dataset.i], b = r.querySelector(".fitup"); if (!t || t.media_type !== "track") return;
    const ok = !!cur && t.uri !== cu && fitPair(cur, { media_item: t }) === true;
    r.classList.toggle("fitnow", ok);
    if (ok && !b) r.querySelector(".go").insertAdjacentHTML("beforebegin", '<span class="ib fitup" role="button" aria-label="Als Nächstes spielen" title="Passt zum laufenden Titel – als Nächstes spielen">' + ICON.up + "</span>");
    else if (!ok && b) b.remove();
  });
}
/*
 * Lernkarte: „In Warteschlange platzieren“
 * Zwischen den kommenden Titeln stehen Einfüge-Stellen. Grün ist eine Stelle, wenn der neue Titel zum Titel davor UND danach passt.
 * Eingereiht wird erst beim Tippen: Der Titel kommt ans Ende und rückt dann an seinen Platz. Der Platz wird an den Nachbarn festgemacht,
 * nicht an einer Nummer – läuft inzwischen ein Lied weiter, stimmt er trotzdem.
 */
const PLACE_ICO = '<svg viewBox="0 0 24 24"><path d="M10 5h10M10 19h10M10 12h10M3 8.5 6.5 12 3 15.5"/></svg>';
async function placeItem(it) {
  const pid = S.pid, neu = { media_item: it }; if (!pid) { toast("Erst einen Lautsprecher wählen"); return; }
  const where = whereName();
  const head = () => '<div class="ihead">' + thumb(imgUrl(it, 240), "lg") + '<span class="rm"><span class="r1">' + esc(it.name) + '</span><span class="r2 r2k"><span class="ra">' + esc(artistsOf(it)) + "</span>" + tagHtml(neu) + "</span></span></div>";
  openSheet("place", head() + '<div class="spin"></div>');
  let q = null, list = [];
  try {
    q = await cmd("player_queues/get_active_queue", { player_id: pid });
    if (q) list = await cmd("player_queues/items", { queue_id: q.queue_id, limit: 400, offset: Math.max(0, q.current_index == null ? 0 : q.current_index) }, 30000) || [];
  } catch (e) { closeSheet(); toast("Warteschlange: " + errText(e)); return; }
  if (sheetKind !== "place") return;
  const cur = q && q.current_item, ci = q && q.current_index != null ? q.current_index : -1;
  const up = list.filter(x => x && !(cur && x.queue_item_id === cur.queue_item_id));
  if (!cur || !up.length) {        // nichts zum Dazwischenschieben
    openSheet("place", head() + '<div class="empty">' + (cur ? "Nach dem laufenden Titel kommt noch nichts." : "Hier läuft gerade nichts.") + '</div><button class="act pri" data-o="' + (cur ? "add" : "play") + '">' + (cur ? "Als Nächstes spielen" : "Jetzt spielen") +
      '</button><button class="act ghost" data-o="">Abbrechen</button>', c => c.querySelectorAll(".act").forEach(b => b.onclick = () => { closeSheet(); if (b.dataset.o) enqueue(it, b.dataset.o); }));
    return;
  }
  const min = Math.max(0, (q.index_in_buffer == null ? ci : q.index_in_buffer) - ci), show = up.slice(0, 100);
  const row = (x, cls) => { const m = x.media_item || {};
    return '<div class="plr' + (cls || "") + '">' + thumb(imgUrl(x, 120)) + '<span class="rm"><span class="r1">' + esc(m.name || x.name) + autoMark(x) + '</span><span class="r2 r2k"><span class="ra">' + esc(artistsOf(m)) + "</span>" + tagHtml(x) + "</span></span></div>"; };
  const paint = first => {
    const slots = [];
    for (let i = min; i <= show.length; i++) {
      const pre = i ? show[i - 1] : cur, nxt = show[i], a = fitPair(pre, neu), b = nxt ? fitPair(neu, nxt) : null;
      const bp = x => { const t = x && tagOf(x), n = tagOf(neu); return t && n && t.bpm && n.bpm ? Math.abs(t.bpm - n.bpm) : 0; };
      slots.push({ i, full: a === true && (b === true || !nxt), half: a === true ? "Passt zum Titel davor" : b === true ? "Passt zum Titel danach" : "", d: bp(pre) + bp(nxt) });
    }
    const best = slots.filter(s => s.full).sort((x, y) => x.d - y.d || x.i - y.i)[0];
    const slot = i => { const s = slots[i - min]; if (!s) return "";
      return '<button class="plslot' + (s.full ? " fit" : s.half ? " half" : "") + '" data-s="' + i + '"><i></i><span>' + (s === best ? "Beste Stelle" : s.full ? "Passt hier" : s.half || "Hier einfügen") + "</span><i></i></button>"; };
    const hint = !tagOf(neu) ? "Tempo und Tonart dieses Titels sind noch nicht bekannt, darum gibt es keinen Vorschlag." : best ? "Grün: passt zum Titel davor und danach." : slots.some(s => s.half) ? "Keine Stelle passt zu beiden Nachbarn. Grüne Schrift: passt zu einem." : "Keine Stelle passt in Tempo und Tonart.";
    const old = $("#sheetCard .placel"), top = old ? old.scrollTop : 0;
    openSheet("place", head() + '<div class="rshint" style="margin:0 4px 6px">' + where + " · " + hint + '</div><div class="plist placel">' +
      '<div class="pllb">Läuft gerade</div>' + row(cur, " off") + (min === 0 ? slot(0) : "") + show.map((x, i) => row(x, i < min ? " off" : "") + (i + 1 >= min ? slot(i + 1) : "")).join("") +
      '</div><button class="act ghost" data-o="">Abbrechen</button>', c => {
      const l = c.querySelector(".placel"), g = first && l.querySelector('.plslot[data-s="' + (best ? best.i : -1) + '"]');
      l.scrollTop = g ? Math.max(0, g.offsetTop - l.offsetTop - l.clientHeight / 2) : top;
      c.querySelector(".act").onclick = closeSheet;
      l.querySelectorAll(".plslot").forEach(b => b.onclick = () => { closeSheet(); const i = +b.dataset.s; placeAt(it, q, i ? show[i - 1] : cur, show[i], where); });
    });
  };
  const miss = [neu, cur].concat(show);
  paint(true);
  if (await tagsFor(miss) && sheetKind === "place") paint(true);
}
async function placeAt(it, q, pre, nxt, where) {
  const qid = q.queue_id, name = unent(it.name), wait = ms => new Promise(r => setTimeout(r, ms));
  const read = () => cmd("player_queues/items", { queue_id: qid, limit: 600, offset: Math.max(0, q.current_index || 0) }, 30000).then(r => (r || []).filter(Boolean));
  try {
    const old = new Set((await read()).map(x => x.queue_item_id));
    /* sehr lange Warteschlange: das Ende läge außerhalb des gelesenen Stücks → dann vorn einreihen und nach hinten rücken */
    await cmd("player_queues/play_media", Object.assign({ queue_id: qid, media: it.uri, option: (q.items || 0) - (q.current_index || 0) > 550 ? "next" : "add" }, profUser()), 30000);
    let l = [], j = -1;
    for (let k = 0; k < 12 && j < 0; k++) { await wait(k ? 400 : 150); l = await read(); j = l.findIndex(x => !old.has(x.queue_item_id) && !x.added_by_autoplay); }
    if (j < 0) { toast("Eingereiht, aber nicht gefunden – bitte in der Warteschlange nachsehen"); return; }
    const at = x => x ? l.findIndex(y => y.queue_item_id === x.queue_item_id) : -1, n = at(nxt), p = at(pre);
    const to = n >= 0 ? (n > j ? n - 1 : n) : p >= 0 ? (p > j ? p : p + 1) : j;
    if (to !== j) await cmd("player_queues/move_item", { queue_id: qid, queue_item_id: l[j].queue_item_id, pos_shift: to - j });
    const r = to === j ? l : await read(), e = r.findIndex(x => x.queue_item_id === l[j].queue_item_id);
    toast(e === to ? "Platziert: " + name + " nach „" + unent((pre.media_item && pre.media_item.name) || pre.name) + "“ · " + where : "Die Stelle war gerade vergeben – „" + name + "“ steht weiter hinten");
  } catch (e) { toast("Platzieren: " + errText(e)); }
  itemsDirty(); later(loadQueue, 300, "lq");
}
/* fehlende Angaben einmal beim Add-on erfragen (das liest die Klang-Analyse), danach die Liste neu zeichnen */
function loadTags(list) {
  if (tagsBusy) return;
  const ask = {};
  list.forEach(it => {
    const id = tagId(it), m = (it && it.media_item) || {}, sd = (it && it.streamdetails) || {};
    const old = TAGS.get(id);
    if (!id || tagOf(it) || (old && Date.now() - old.miss < 120000)) return;   // nichts bekannt: nach 2 Minuten noch einmal fragen
    const keys = [[sd.provider, sd.item_id], [m.provider, m.item_id]].concat((m.provider_mappings || []).map(x => [x.provider_instance, x.item_id]))
      .filter(k => k[0] && k[1] != null && k[0] !== "library");
    if (keys.length) ask[id] = keys.slice(0, 8);
  });
  if (!Object.keys(ask).length) return;
  tagsBusy = true;
  fetch("party/tags", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ items: ask }) })
    .then(r => r.ok ? r.json() : null).then(d => {
      const got = (d && d.tags) || {};
      Object.keys(ask).forEach(id => TAGS.set(id, got[id] || { miss: Date.now() }));
      tagsBusy = false;
      if (Object.keys(got).length) renderItems();
    }).catch(() => { tagsBusy = false; });
  if (TAGS.size > 3000) TAGS.clear();
}
function renderItems() {
  if (drag) return;   // während des Ziehens nicht neu zeichnen
  const box = $("#qList"), n = nowInfo(), q = S.q;
  $("#qClear").hidden = true;
  const left = q && typeof q.items === "number" ? Math.max(0, q.items - ((q.current_index == null ? -1 : q.current_index) + 1)) : S.items.length;
  setText($("#qCount"), left ? left + " Titel danach" : "");
  paintSource(q);
  if (!S.ready) { box.innerHTML = '<div class="empty">Keine Verbindung zu Music Assistant</div>'; return; }
  if (!S.pid) { box.innerHTML = '<div class="empty">Kein Lautsprecher gewählt</div>'; return; }
  let html = "";
  const cur = q && q.current_item, gen = window.JB && window.JB.gen;      // Musikrichtung und Licht-Profil je Titel (jukebox-extra.js)
  loadTags((cur ? [cur] : []).concat(S.items));
  if (n) html += '<div class="qnow"><div class="lbl">Läuft gerade</div><div class="row" style="pointer-events:none">' + thumb(n.small) +
    '<span class="rm"><span class="r1">' + esc(n.title) + autoMark(cur) + '</span><span class="r2 r2k"><span class="ra">' + esc(n.artist) + "</span>" + queueProv(cur) + tagHtml(cur, null) + '</span></span><span class="eq' + (isPlaying() ? " on" : "") +
    '"><i></i><i></i><i></i></span></div></div>';
  if (!S.items.length) {
    html += S.itemsOk ? '<div class="empty">Keine weiteren Titel.<br>Über die Suche kannst du Songs anstellen.</div>' : '<div class="spin"></div>';
  }
  html += S.items.map((it, i) => {
    const m = it.media_item || {};
    const now = cur && fitsNow(it, cur), first = minDragIdx();
    return '<div class="qi' + (now ? " fitnow" : "") + '" data-i="' + i + '"><button class="row" data-a="play">' + thumb(imgUrl(it, 120)) +
      '<span class="rm"><span class="r1">' + esc(m.name || it.name) + autoMark(it) + '</span><span class="r2 r2k"><span class="ra">' + esc(artistsOf(m)) + "</span>" + queueProv(it) +
      tagHtml(it, i ? S.items[i - 1] : cur) + "</span>" + (gen ? gen.slot(it) : "") + "</span></button>" +   // Tempo und Tonart stehen unter dem Titel – so bleibt der Titel auf schmalen Handys lesbar
      (now && i > first ? '<button class="ib fitup" data-a="nextup" aria-label="Als Nächstes spielen" title="Passt zum laufenden Titel – als Nächstes spielen">' + ICON.up + "</button>" : "") +
      '<button class="ib" data-a="del" aria-label="Entfernen">' + ICON.x + "</button>" +
      '<span class="ib grip' + (i >= minDragIdx() ? "" : " off") + '" aria-label="Ziehen zum Verschieben">' + ICON.grip + "</span></div>";
  }).join("");
  box.innerHTML = html;
  if (gen) gen.fill();
  $("#qClear").hidden = !S.items.length;
}
/* Liste leeren: nur kommende Titel (laufender spielt weiter) oder alles (Musik stoppt) */
$("#qClear").onclick = () => {
  openSheet("qclear", '<div class="shh">Liste leeren</div>' +
    '<button class="row lrow act" data-o="next"><span class="rm"><span class="r1">Kommende Titel entfernen</span><span class="r2">Der laufende Titel spielt weiter</span></span></button>' +
    '<button class="row lrow act" data-o="all"><span class="rm"><span class="r1">Alles leeren</span><span class="r2">Warteschlange komplett leer, Musik stoppt</span></span></button>' +
    '<button class="row lrow act" data-o="save"><span class="rm"><span class="r1">Als Playlist speichern</span><span class="r2">Alle Titel der Warteschlange in eine Playlist</span></span></button>',
    c => c.querySelectorAll(".act").forEach(b => { b.onclick = () => { closeSheet(); if (b.dataset.o === "save") later(plQueue, 260, "pl"); else clearQueue(b.dataset.o === "all"); }; }));
};
async function clearQueue(all) {
  if (all) { if (await qc("clear")) { S.items = []; renderItems(); toast("Warteschlange geleert"); } return; }
  const q = S.q, ci = q && q.current_index != null ? q.current_index : -1;
  const buf = q && q.index_in_buffer != null ? q.index_in_buffer : ci;
  toast("Entferne kommende Titel …");
  try {
    const r = await cmd("player_queues/items", { queue_id: S.qid, limit: 2000, offset: Math.max(0, buf + 1) });
    const ids = (r || []).map(x => x && x.queue_item_id).filter(Boolean);
    S.items = S.items.filter((it, i) => ci + 1 + i <= buf); renderItems();
    for (const id of ids) await cmd("player_queues/delete_item", { queue_id: S.qid, item_id_or_index: id }).catch(() => {});
    toast(ids.length + " Titel entfernt");
  } catch (e) { toast("Warteschlange: " + errText(e)); }
  loadItems();
}
$("#qList").onclick = async e => {
  const b = e.target.closest("[data-a]"), row = e.target.closest(".qi");
  if (!b || !row || b.disabled) return;
  const i = +row.dataset.i, it = S.items[i]; if (!it) return;
  const name = (it.media_item && it.media_item.name) || it.name;
  if (b.dataset.a === "light") { window.JB.gen.open(it, name); return; }
  if (b.dataset.a === "play") {
    if (await qc("play_index", { index: it.queue_item_id })) { toast("Spielt jetzt: " + name); skipFx(); }
  } else if (b.dataset.a === "del") {
    S.items.splice(i, 1); renderItems();
    if (!(await qc("delete_item", { item_id_or_index: it.queue_item_id }))) loadItems();
  } else if (b.dataset.a === "up") {
    moveUp(i);
  } else if (b.dataset.a === "nextup") {
    // direkt hinter den laufenden Titel (bzw. hinter den, der schon geladen ist und sich nicht mehr verschieben lässt)
    const to = minDragIdx(), id = it.queue_item_id;
    if (i <= to) return;
    S.items.splice(i, 1); S.items.splice(to, 0, it); renderItems();
    const ok = await qc("move_item", { queue_item_id: id, pos_shift: to - i });
    await loadItems();
    if (ok && S.items.findIndex(x => x.queue_item_id === id) === i) toast("Verschieben nicht möglich (Titel schon geladen)");
    else toast("Als Nächstes: " + name);
  }
};
/* Lange drücken auf einen Titel der Warteschlange (oder auf „Läuft gerade“) → in eine Playlist */
(function () {
  const box = $("#qList"); let t = null, x0 = 0, y0 = 0, fired = false;
  const target = e => {
    if (e.target.closest(".ib")) return null;                       // ✕ und Griff ≡ bleiben, wie sie sind
    if (e.target.closest(".qnow")) { const ci = S.q && S.q.current_item; return ci && ci.media_item; }
    const row = e.target.closest(".qi"), it = row && S.items[+row.dataset.i];
    return it && it.media_item;
  };
  box.addEventListener("pointerdown", e => {
    const m = target(e); fired = false; clearTimeout(t); if (!m) return;
    x0 = e.clientX; y0 = e.clientY;
    t = setTimeout(() => {
      if (drag) return;
      fired = true;
      if (m.media_type !== "track" || !m.uri) { toast("Nur Musiktitel lassen sich in Playlists speichern"); return; }
      plPick([m.uri], unent(m.name), m);
    }, 600);
  });
  const cancel = () => clearTimeout(t);
  box.addEventListener("pointermove", e => { if (Math.abs(e.clientX - x0) > 10 || Math.abs(e.clientY - y0) > 10) cancel(); });
  box.addEventListener("pointerup", cancel); box.addEventListener("pointercancel", cancel);
  box.addEventListener("contextmenu", e => { if (target(e)) e.preventDefault(); });
  // nach dem langen Drücken nicht auch noch den Titel abspielen
  box.addEventListener("click", e => { if (fired) { fired = false; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
})();
/* ---------- Ziehen zum Verschieben (Griff ≡) ---------- */
/* Titel, die MA schon in den Puffer geladen hat, lassen sich nicht mehr verschieben */
function minDragIdx() {
  const q = S.q; if (!q) return 0;
  const ci = q.current_index == null ? -1 : q.current_index;
  const buf = q.index_in_buffer == null ? ci : q.index_in_buffer;
  return Math.max(0, buf - ci);
}
var drag = null;   // var: wird schon vor dieser Zeile von renderItems gelesen
$("#qList").addEventListener("pointerdown", e => {
  const g = e.target.closest(".grip"); if (!g || g.classList.contains("off")) return;
  const row = g.closest(".qi"), list = $("#qList"); if (!row) return;
  e.preventDefault();
  const rows = [...list.querySelectorAll(".qi")];
  const from = +row.dataset.i, h = row.getBoundingClientRect().height;
  drag = { row, rows, from, to: from, y0: e.clientY, h, view: list.closest(".view"), sy0: 0, id: e.pointerId, min: minDragIdx() };
  drag.sy0 = drag.view ? drag.view.scrollTop : 0;
  try { g.setPointerCapture(e.pointerId); } catch (x) {}
  row.classList.add("dragging"); document.body.classList.add("dragq");
});
function dragMove(e) {
  if (!drag || e.pointerId !== drag.id) return;
  const v = drag.view;
  if (v) {  // am Rand automatisch scrollen
    const r = v.getBoundingClientRect();
    if (e.clientY < r.top + 70) v.scrollTop -= 12; else if (e.clientY > r.bottom - 90) v.scrollTop += 12;
  }
  const dy = e.clientY - drag.y0 + (v ? v.scrollTop - drag.sy0 : 0);
  drag.row.style.transform = "translateY(" + dy + "px)";
  const n = drag.rows.length;
  const to = Math.max(drag.min, Math.min(n - 1, drag.from + Math.round(dy / drag.h)));
  if (to !== drag.to) {
    drag.to = to;
    drag.rows.forEach((r, k) => {
      if (r === drag.row) return;
      let sh = 0;
      if (to > drag.from && k > drag.from && k <= to) sh = -drag.h;
      else if (to < drag.from && k < drag.from && k >= to) sh = drag.h;
      r.style.transform = sh ? "translateY(" + sh + "px)" : "";
    });
  }
}
async function dragEnd(e) {
  if (!drag || e.pointerId !== drag.id) return;
  const d = drag; drag = null;
  document.body.classList.remove("dragq");
  d.rows.forEach(r => { r.style.transform = ""; r.classList.remove("dragging"); });
  const shift = d.to - d.from; if (!shift) { renderItems(); return; }
  const it = S.items[d.from]; if (!it) return;
  S.items.splice(d.from, 1); S.items.splice(d.to, 0, it); renderItems();   // sofort zeigen
  const ok = await qc("move_item", { queue_item_id: it.queue_item_id, pos_shift: shift });
  await loadItems();
  if (ok && S.items.findIndex(x => x.queue_item_id === it.queue_item_id) === d.from) toast("Verschieben nicht möglich (Titel schon geladen)");
}
document.addEventListener("pointermove", dragMove);
document.addEventListener("pointerup", dragEnd);
document.addEventListener("pointercancel", dragEnd);

async function moveUp(i) {
  const it = S.items[i]; if (!it || !canMoveUp(i)) return;
  const id = it.queue_item_id;
  S.items.splice(i, 1); S.items.splice(i - 1, 0, it); renderItems();   // sofort zeigen
  const ok = await qc("move_item", { queue_item_id: id, pos_shift: -1 });
  await loadItems();
  if (ok && S.items.findIndex(x => x.queue_item_id === id) === i) toast("Verschieben nicht möglich (Titel schon geladen)");
}

/* ---------- Verbindungsanzeige ---------- */
function setConn(c, wait) {
  S.conn = c;
  const box = $("#stateBox"), ban = $("#banner"), ok = c === "ok";
  document.body.classList.toggle("noconn", !ok);
  if (ok) { box.hidden = true; ban.hidden = true; document.body.classList.remove("blocked"); renderAll(); return; }
  const sec = Math.round((wait || 0) / 1000);
  /* nach erfolgreicher Verbindung nur ein Hinweisband, damit die Seite nicht springt */
  if (S.ever && (c === "connecting" || c === "offline")) {
    box.hidden = true; ban.hidden = false; document.body.classList.remove("blocked");
    setText(ban, c === "connecting" ? "Verbindung unterbrochen – verbinde neu …" : "Keine Verbindung zu Music Assistant – neuer Versuch in " + sec + " s");
    return;
  }
  const M = {
    connecting: ["", "Verbinde mit Music Assistant …", "", false],
    notoken: ["key", "Music Assistant ist noch nicht eingerichtet",
      "Das dauert nur eine Minute: <a href=\"setup.html\"><b>Einrichtung starten</b></a>", false],
    auth: ["key", "Anmeldung bei Music Assistant fehlgeschlagen",
      "Der Token in den Add-on-Optionen ist ungültig oder abgelaufen. Neuen Token in Music Assistant erstellen, im Add-on eintragen und das Add-on neu starten.", true],
    offline: ["wifi", "Keine Verbindung zu Music Assistant",
      "Läuft Music Assistant? Neuer Versuch in " + sec + " s …", true]
  }[c] || ["wifi", "Keine Verbindung", "", true];
  ban.hidden = true; box.hidden = false; document.body.classList.add("blocked");
  box.innerHTML = '<div class="stc">' + (M[0] ? '<div class="sti">' + ICON[M[0]] + "</div>" : '<div class="spin"></div>') +
    "<h2>" + esc(M[1]) + "</h2>" + (M[2] ? "<p>" + M[2] + "</p>" : "") +
    (M[3] ? '<button class="act pri" id="reconn" style="margin-top:16px">Jetzt neu verbinden</button>' : "") + "</div>";
  const rb = $("#reconn"); if (rb) rb.onclick = () => { S.authFail = false; S.retry = 0; connect(); };
  renderPlayer();
}

/* ---------- Start ---------- */
/* für jukebox-extra.js (Teilnehmer, Android-Medien) */
window.JB = { S, $, esc, groupInfo, nowInfo, isPlaying, togglePlay, volSet, elapsed, cmd, toast, openSheet, closeSheet,
  selectPlayer, profUser, profProv, favUid: () => favUid(), toggleFav, isFavIt, isTvSource, setTvFlag, renderVol, shownVol,
  pname, lstate, imgUrl, maImg, loadQs, playerList, errText, renderItems };
renderAll();
try { localStorage.setItem("pj_host", "1"); } catch (e) {}
connect();
})();

/* Logo oben links: in einer App, die ihr eigenes Symbol liefert, das App-Symbol zeigen */
(function () {
  const A = window.AndroidMediaSession, el = document.querySelector(".brand .logo");
  if (!el || !A || typeof A.appIcon !== "function") return;
  let u = ""; try { u = A.appIcon(); } catch (e) {}
  if (u && u.startsWith("data:image/")) { el.innerHTML = '<img alt="" src="' + u + '">'; el.classList.add("app"); }
})();
