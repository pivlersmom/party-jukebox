/* ===================== Jukebox: Teilnehmer + Android-Medien-Anbindung =====================
   - Teilnehmer-Laufband unter der Kopfzeile: wer gerade auf der Party-Seite dabei ist (party/guests.json).
   - Android-App-Hülle mit Medien-Schnittstelle (window.AndroidMediaSession, z. B. eigene Jukebox-APK):
     Player-Benachrichtigung / Sperrbildschirm / Uhr (Titel, Cover, Play/Pause) und Lautstärketasten.
     Ohne diese Schnittstelle (Browser, iPhone) passiert hier nichts. */
(function () {
"use strict";
const JB = window.JB; if (!JB) return;
const { S, $, esc, groupInfo, nowInfo, isPlaying, togglePlay, volSet, elapsed, cmd, toast, isTvSource, setTvFlag } = JB;

/* ---------- Teilnehmer ---------- */
const bar = document.createElement("div");
bar.id = "guests"; bar.hidden = true;
bar.innerHTML = '<span class="gc"><svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/>' +
  '<path d="M16 4.5a3.5 3.5 0 0 1 0 7M18.5 14a6.5 6.5 0 0 1 3 6"/></svg><b id="gN">0</b></span><span class="vw"><span class="rn" id="gR"></span></span>';
const top = document.getElementById("top");
top.parentNode.insertBefore(bar, top.nextSibling);
let gSig = "";
function renderGuests(list) {
  bar.hidden = !list.length;
  document.getElementById("gN").textContent = list.length + " dabei";
  const sig = list.join("|"); if (sig === gSig) return; gSig = sig;
  const r = document.getElementById("gR");
  r.innerHTML = list.map(n => "<b>" + esc(n) + "</b>").join("<i>·</i>");
  r.style.setProperty("--d", Math.max(10, list.join("").length * 0.45 + list.length * 1.2) + "s");
}
function loadGuests() {
  fetch("party/guests.json?_=" + Date.now(), { cache: "no-store" }).then(r => r.ok ? r.json() : null)
    .then(j => renderGuests(j && Array.isArray(j.n) ? j.n : [])).catch(() => {});
}
loadGuests();
setInterval(() => { if (!document.hidden) loadGuests(); }, 10000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) loadGuests(); });

/* ---------- Favorit: Cover lange drücken (0,6 s) = zu Favoriten hinzufügen / entfernen (bei Radio: der laufende Song) ----------
   Favoriten haben einen Rahmen im Farbverlauf. Geprüft wird nur der laufende Titel (bei Wechsel + alle 20 s).
   Titel direkt von Tidal & Co. werden in der MA-Bibliothek nachgeschlagen (nur so lässt sich ein Favorit entfernen). */
(function () {
  const cv = $("#cover"); if (!cv) return;
  const fr = document.createElement("div"); fr.className = "favfr"; cv.appendChild(fr);
  let mi = null, lib = null, local = {}, busy = false, key = "";
  /* Radio: Favorit ist der laufende Song (über die Suche gefunden), nicht der Sender.
     Ohne Song-Infos im Stream bleibt es beim Sender. */
  const songs = {};   // "Interpret|Titel" → gefundener Titel (oder null = nicht gefunden)
  const norm = x => String(x || "").toLowerCase().replace(/\(.*?\)|\[.*?\]|feat\..*$/g, "").replace(/[^a-z0-9äöüß]+/g, " ").trim();
  function radioSong() {
    const ci = S.q && S.q.current_item, m = ci && ci.media_item;
    if (!m || m.media_type !== "radio") return null;
    const n = nowInfo(); if (!n || !n.radio || !n.title || n.title === m.name) return null;
    const a = String(n.artist || "").split(" · ")[0];
    return { k: a + "|" + n.title, a, t: n.title };
  }
  async function findSong(r) {
    if (r.k in songs) return songs[r.k];
    songs[r.k] = null;
    try {
      const pv = JB.profProv ? JB.profProv("providers") : {}; if (pv.providers) pv.providers = pv.providers.concat("library");
      const res = await cmd("music/search", Object.assign({ search_query: r.a + " " + r.t, media_types: ["track"], limit: 8 }, pv));
      const list = (res && res.tracks) || [], nt = norm(r.t), na = norm(r.a);
      const hit = list.find(x => norm(x.name) === nt && (!na || norm((x.artists || []).map(y => y.name).join(" ")).includes(na.split(" ")[0]))) ||
        list.find(x => norm(x.name).startsWith(nt));
      songs[r.k] = hit || null;
    } catch (e) { delete songs[r.k]; }   // Fehler → beim nächsten Mal neu suchen
    return songs[r.k];
  }
  const curMi = () => {
    const ci = S.q && S.q.current_item, m = (ci && ci.media_item) || null, r = radioSong();
    return r ? (songs[r.k] || null) : m;
  };
  const curKey = () => { const r = radioSong(); return r ? "r|" + r.k + "|" + (songs[r.k] ? 1 : 0) : ((curMi() || {}).uri || ""); };
  // ♥ wie überall in der Jukebox: persönliche Liste der gewählten Person (Add-on), sonst Music Assistant
  const isFav = () => !mi ? false : local[mi.uri] != null ? local[mi.uri] : JB.isFavIt ? JB.isFavIt(mi) || !!(lib && JB.isFavIt(lib)) : lib ? !!lib.favorite : !!mi.favorite;
  const paint = () => cv.classList.toggle("fav", isFav());
  async function libOf(m) {
    if (!m) return null;
    if (m.provider === "library") return m;
    try { return await cmd("music/get_library_item", { media_type: m.media_type || "track", item_id: String(m.item_id), provider_instance_id_or_domain: m.provider }); }
    catch (e) { return null; }
  }
  async function load() {
    if (busy || !S.ready) return; busy = true;
    try { const r = radioSong(); if (r) await findSong(r);
      const m = curMi(); if (!m) { mi = null; lib = null; } else { if (!mi || mi.uri !== m.uri) delete local[m.uri]; mi = m; lib = await libOf(m); } }
    catch (e) {}
    busy = false; paint();
  }
  async function toggle() {
    const r = radioSong(); if (r) await findSong(r);
    const m = curMi(); if (!m) { toast(r ? "„" + r.t + "“ nicht gefunden" : "Gerade läuft kein Titel"); return; }
    if (!mi || mi.uri !== m.uri) { mi = m; lib = null; }
    const on = !isFav(); local[m.uri] = on; paint();
    if (window.pjCoverHint) window.pjCoverHint(on ? "❤️ Favorit" : "Kein Favorit mehr");
    if (JB.toggleFav) {   // gleicher Weg wie das ♥ in Suche/Listen → landet unter „Favoriten“ der Person
      try { await JB.toggleFav(Object.assign({}, m, { favorite: !on })); } catch (e) {}
      setTimeout(() => { if (mi && mi.uri === m.uri) { delete local[m.uri]; lib = null; load(); } }, 2500);
      return;
    }
    try {
      if (on) { await cmd("music/favorites/add_item", { item: m.uri }); toast("❤️ Zu Favoriten hinzugefügt"); }
      else {
        const l = lib || await libOf(m);
        if (l && l.item_id != null) await cmd("music/favorites/remove_item", { media_type: l.media_type || m.media_type || "track", library_item_id: l.item_id });
        toast("Aus Favoriten entfernt");
      }
      setTimeout(() => { if (mi && mi.uri === m.uri) { delete local[m.uri]; lib = null; load(); } }, 2500);
    } catch (e) { local[m.uri] = !on; paint(); toast("Favorit ging nicht: " + ((e && e.message) || e)); }
  }
  let t = null, fired = false, x0 = 0, y0 = 0;
  const start = (x, y) => {
    fired = false; x0 = x; y0 = y; cv.classList.add("press"); clearTimeout(t);
    t = setTimeout(() => {
      fired = true; cv.classList.remove("press");
      try { navigator.vibrate && navigator.vibrate(30); } catch (e) {}
      toggle();
      cv.classList.remove("pop"); void cv.offsetWidth; cv.classList.add("pop");
      setTimeout(() => cv.classList.remove("pop"), 700);
    }, 600);
  };
  const stop = () => { clearTimeout(t); cv.classList.remove("press"); };
  cv.addEventListener("touchstart", e => start(e.touches[0].clientX, e.touches[0].clientY), { passive: true });
  cv.addEventListener("touchmove", e => { const p = e.touches[0]; if (Math.abs(p.clientX - x0) > 10 || Math.abs(p.clientY - y0) > 10) stop(); }, { passive: true });
  cv.addEventListener("touchend", stop); cv.addEventListener("touchcancel", stop);
  cv.addEventListener("mousedown", e => start(e.clientX, e.clientY));
  cv.addEventListener("mouseup", stop); cv.addEventListener("mouseleave", stop);
  cv.addEventListener("contextmenu", e => e.preventDefault());
  document.addEventListener("click", e => { if (fired && e.target.closest && e.target.closest("#cover")) { e.stopPropagation(); e.preventDefault(); fired = false; } }, true);
  let n = 0;
  setInterval(() => {
    const k = curKey();
    if (k !== key) { key = k; load(); } else if (++n % 20 === 0 && !document.hidden) load();
  }, 1000);
})();


/* ---------- Cover antippen: dreht sich einmal und zeigt den Songtext (wie auf dem TV) ----------
   Quellen: Music Assistant (LRC am Titel / Lyrics-Anbieter) → lrclib.net → normaler Text über die Songlänge verteilt.
   Versatz wie auf dem TV (Jukebox ⚙ → Songtext-Versatz). Nochmal antippen = zurück zum Cover. */
(function () {
  const cv = $("#cover"); if (!cv) return;
  const box = document.createElement("div"); box.className = "clyr";
  box.innerHTML = '<div class="cin"></div><div class="cmsg"></div>';
  cv.appendChild(box);
  const inner = box.querySelector(".cin"), msg = box.querySelector(".cmsg");
  let on = false, lines = null, key = "", act = -2, look = 0.5, gen = 0;
  const cache = {};
  const loadOff = () => fetch("party/tv.json?_=" + Date.now(), { cache: "no-store" }).then(r => r.ok ? r.json() : null)
    .then(j => { if (j && typeof j.lyr_offset === "number") look = j.lyr_offset; }).catch(() => {});
  loadOff();

  const isLrc = raw => /\[\d+:\d+(\.\d+)?\]/.test(String(raw || ""));
  function parseLrc(raw) {
    const out = [];
    String(raw || "").split(/\r?\n/).forEach(line => {
      const re = /\[(\d+):(\d+(?:\.\d+)?)\]/g; let m, last = 0; const ts = [];
      while ((m = re.exec(line)) && m.index === last) { ts.push(parseInt(m[1], 10) * 60 + parseFloat(m[2])); last = re.lastIndex; }
      if (!ts.length) return;
      const txt = line.slice(last).trim();
      ts.forEach(t => out.push({ t, text: txt }));
    });
    out.sort((a, b) => a.t - b.t);
    return out.length ? out : null;
  }
  const clean = t => String(t || "").replace(/\s*[\(\[][^\)\]]*(mix|remix|edit|version|remake|bootleg|extended|instrumental|live)[^\)\]]*[\)\]]/gi, "")
    .replace(/\s*-\s*(extended|radio|club|original)\s+(mix|edit|version).*$/gi, "").trim();
  const norm = x => String(x || "").toLowerCase().replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue").replace(/ß/g, "ss").replace(/[^a-z0-9]/g, "");
  function hitOk(h, a, t) {
    if (!h) return false;
    const ha = norm(h.artistName), aa = norm(a), ht = norm(h.trackName), tt = norm(clean(t));
    return !!(ha && aa && ht && tt) && (ha.includes(aa) || aa.includes(ha)) && (ht.includes(tt) || tt.includes(ht));
  }
  const md = o => { const m = o && o.metadata; return (m && (m.lrc_lyrics || m.lyrics)) || ""; };
  async function maRaw(mi) {
    let r = md(mi); if (r) return r;
    if (!mi || !mi.uri) return "";
    try {
      const t = await cmd("music/item_by_uri", { uri: mi.uri }); r = md(t); if (r) return r;
      if (!t || (t.media_type && t.media_type !== "track")) return "";
      const x = await cmd("metadata/get_track_lyrics", { track: t }, 20000);
      if (typeof x === "string") return x;
      if (Array.isArray(x)) return x[1] || x[0] || "";
      return (x && (x.lrc_lyrics || x.lyrics)) || "";
    } catch (e) { return ""; }
  }
  const LRCLIB = "https://lrclib.net/api/";
  const lrcGet = (a, t) => fetch(LRCLIB + "get?artist_name=" + encodeURIComponent(a) + "&track_name=" + encodeURIComponent(t)).then(r => r.ok ? r.json() : null).catch(() => null);
  const lrcSearch = (a, t) => fetch(LRCLIB + "search?artist_name=" + encodeURIComponent(a) + "&track_name=" + encodeURIComponent(t)).then(r => r.ok ? r.json() : []).then(l => Array.isArray(l) ? l : []).catch(() => []);
  async function find(mi, n) {
    let plain = "";
    const take = raw => { if (!raw) return null; if (isLrc(raw)) { const l = parseLrc(raw); if (l) return l; } if (!plain) plain = raw; return null; };
    const a1 = String(n.artist || "").split("/")[0].split(",")[0].trim(), t = n.title || "", t2 = clean(t);
    const lr = h => { if (!hitOk(h, a1, t)) return null; if (h.syncedLyrics) { const l = parseLrc(h.syncedLyrics); if (l) return l; } if (h.plainLyrics && !plain) plain = h.plainLyrics; return null; };
    let l = take(await maRaw(mi)); if (l) return { lines: l };
    if (a1 && t) {
      l = lr(await lrcGet(a1, t)); if (l) return { lines: l };
      if (t2 && t2 !== t) { l = lr(await lrcGet(a1, t2)); if (l) return { lines: l }; }
      for (const h of await lrcSearch(a1, t2 || t)) { l = lr(h); if (l) return { lines: l }; }
    }
    return plain ? { plain } : null;
  }
  function spread(raw, dur) {
    const ls = String(raw || "").split(/\r?\n/).map(x => x.trim()).filter(x => x && !/^[\[(].*[\])]$/.test(x));
    if (ls.length < 3 || !dur) return null;
    const st = Math.min(15, dur * 0.08), step = (dur * 0.93 - st) / ls.length;
    return ls.map((x, i) => ({ t: st + i * step, text: x }));
  }
  function show(l, note) {
    lines = l && l.length ? l : null; act = -2;
    inner.innerHTML = lines ? lines.map(x => '<div class="l"><span>' + esc(x.text || "♪") + "</span></div>").join("") : "";
    inner.style.transform = "translateY(0)";
    msg.textContent = lines ? "" : (note || "");
  }
  async function load() {
    const n = nowInfo(), ci = S.q && S.q.current_item, mi = ci && ci.media_item;
    const k = n ? (n.key || "") + "|" + n.title : "";
    if (k === key) return; key = k;
    if (!n) { show(null, "Gerade läuft nichts"); return; }
    if (cache[k]) { apply(cache[k], n); return; }
    show(null, "Songtext wird gesucht …");
    const g = ++gen, res = await find(mi, n);
    cache[k] = res || { none: true };
    if (g === gen) apply(cache[k], n);
  }
  function apply(res, n) {
    if (res.lines) show(res.lines);
    else if (res.plain) show(spread(res.plain, n.dur), "Kein Songtext gefunden");
    else show(null, "Kein Songtext gefunden");
  }
  function tickL() {
    if (!on || !lines) return;
    const pos = elapsed() + look;
    let i = -1;
    for (let k = 0; k < lines.length; k++) { if (lines[k].t <= pos) i = k; else break; }
    const kids = inner.children;
    if (i !== act) {
      act = i;
      for (let k = 0; k < kids.length; k++) { kids[k].classList.remove("cur", "nx", "past"); if (k < i) kids[k].classList.add("past"); }
      if (i >= 0 && kids[i]) kids[i].classList.add("cur");
      if (kids[i + 1]) kids[i + 1].classList.add("nx");
    }
    const t = kids[Math.max(i, 0)]; if (!t || !box.clientHeight) return;
    const tr = "translateY(" + Math.round(box.clientHeight * 0.42 - (t.offsetTop + t.offsetHeight / 2)) + "px)";
    if (inner.style.transform !== tr) inner.style.transform = tr;
  }
  /* kurzer Einblender unten im Cover */
  const hint = document.createElement("div"); hint.className = "chint"; cv.appendChild(hint);
  let hintT = null;
  function say(txt, ms) {
    hint.textContent = txt; hint.classList.add("on"); clearTimeout(hintT);
    hintT = setTimeout(() => hint.classList.remove("on"), ms || 1600);
  }
  window.pjCoverHint = say;
  /* die ersten paar Male beim Öffnen zeigen, was das Cover kann */
  try {
    const n = +(localStorage.getItem("pj_cover_hint") || 0);
    if (n < 3) { localStorage.setItem("pj_cover_hint", n + 1); setTimeout(() => say("Antippen: Songtext · Halten: Favorit", 3200), 1800); }
  } catch (e) {}
  function flip() {
    say(on ? "🖼️ Cover" : "🎤 Songtext");
    cv.classList.remove("spin"); void cv.offsetWidth; cv.classList.add("spin");
    setTimeout(() => {
      on = !on; cv.classList.toggle("lyr", on);
      if (on) { loadOff(); key = ""; load(); act = -2; tickL(); }
    }, 300);
    setTimeout(() => cv.classList.remove("spin"), 650);
  }
  cv.addEventListener("click", () => { if (cv.classList.contains("press")) return; flip(); });
  setInterval(() => { if (on) { load(); tickL(); } }, 250);
  window.addEventListener("resize", () => { act = -2; });
})();


/* ---------- Zeile unter dem Titel: Übergänge · Audioqualität · AI DJ ----------
   Übergänge = Crossfade der Warteschlange (an: Kreise laufen ineinander).
   Qualität = Format des laufenden Titels (HQ / Hi-Res / MP3 …), antippen = Details mit Übertragungsrate.
   AI DJ = Moderator vom Music-Assistant-Plugin „AI Radio“ (nur sichtbar, wenn das Plugin da ist). */
(function () {
  const meta = document.querySelector("#v-now .meta"); if (!meta) return;
  const row = document.createElement("div"); row.className = "modes";
  row.innerHTML = '<span class="mside l">' +
    '<span class="mw"><button class="mbtn radio" id="mRadio" aria-label="Song-Radio"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="2"/><path class="w1" d="M8.5 15.5a5 5 0 0 1 0-7M15.5 8.5a5 5 0 0 1 0 7"/><path class="w2" d="M5.6 18.4a9 9 0 0 1 0-12.8M18.4 5.6a9 9 0 0 1 0 12.8"/></svg></button><small>Song-Radio</small></span>' +
    '<span class="mw"><button class="mbtn fade" id="mFade" aria-label="Übergänge"><i></i><i></i></button><small>Übergang</small></span>' +
    '</span>' +
    '<span class="mmid"><span class="mw"><button class="aq" id="mAq" hidden></button><small>Qualität</small></span>' +
    '</span>' +
    '<span class="mside r"><span class="mw"><button class="mbtn dj" id="mDj" aria-label="AI DJ" hidden><b></b></button><small>AI DJ</small></span>' +
    '<span class="mw"><button class="mbtn auto" id="mAuto" aria-label="Autoplay"><svg viewBox="0 0 32 16"><path d="M16 8c-3-4-5.5-6-8.5-6a6 6 0 0 0 0 12c3 0 5.5-2 8.5-6s5.5-6 8.5-6a6 6 0 0 1 0 12c-3 0-5.5-2-8.5-6z"/></svg></button><small>Autoplay</small></span></span>';
  meta.after(row);
  const det = document.createElement("div"); det.className = "aqd"; row.after(det);
  const bF = row.querySelector("#mFade"), bQ = row.querySelector("#mAq"), bD = row.querySelector("#mDj"), bA = row.querySelector("#mAuto"), bR = row.querySelector("#mRadio");

  /* TV-Ton: Lautsprecher mit TV-Eingang (z. B. Sonos Beam) auf den Fernseher umschalten – nochmal tippen = zurück zur Musik */
  const tvSrc = p => p && Array.isArray(p.source_list) && p.source_list.find(s => s && !s.passive && (s.id === "tv" || String(s.name).toLowerCase() === "tv"));
  const onTv = p => isTvSource(p);   // inkl. "selbst umgeschaltet" (MA meldet TV nicht immer)
  /* TV-Ton: liegt im Menü des Mülleimers (Warteschlange) – jukebox.js fragt hier nach */
  /* TV-Ton pro Box (Knopf sitzt im Lautstärke-Bereich, jukebox.js) – nochmal tippen = zurück zur Musik */
  window.PJtv = { avail: id => !!tvSrc(S.players[id || S.pid]), on: id => onTv(S.players[id || S.pid]) };
  window.PJtv.toggle = async id => {
    id = id || S.pid;
    const p = S.players[id], src = tvSrc(p); if (!src) return;
    try {
      if (onTv(p)) { setTvFlag(id, false); await cmd("player_queues/play", { queue_id: id === S.pid ? qid() : id }); toast("🎵 Zurück zur Musik"); }
      else { await cmd("players/cmd/select_source", { player_id: id, source: src.id }); setTvFlag(id, true); toast("📺 Ton vom Fernseher"); }
    } catch (e) { toast("TV-Ton: " + ((e && e.message) || e)); }
    if (JB.renderVol) JB.renderVol();
  };

  /* Song-Radio: ab dem laufenden Titel endlos ähnliche Musik (ersetzt die kommenden Titel, 2× tippen) */
  const radioKey = id => "pj_radio_" + id;
  const radioOn = () => {
    const q = S.q, id = qid(); if (!q || !id) return false;
    if (Array.isArray(q.radio_source) && q.radio_source.length) return true;
    try { const t = +sessionStorage.getItem(radioKey(id)) || 0; return Date.now() - t < 3 * 3600e3; } catch (e) { return false; }
  };
  let radioArm = 0;
  bR.onclick = async () => {
    const id = qid(), ci = S.q && S.q.current_item, mi = ci && ci.media_item;
    if (!id || !S.ready) { toast("Music Assistant nicht verbunden"); return; }
    if (!mi || !mi.uri) { toast("Gerade läuft kein Titel"); return; }
    if (Date.now() > radioArm) { radioArm = Date.now() + 3500; toast("Nochmal tippen: Song-Radio zu „" + (mi.name || "diesem Titel") + "“ – ersetzt die kommenden Titel"); bR.classList.add("arm"); setTimeout(() => bR.classList.remove("arm"), 3500); return; }
    radioArm = 0; bR.classList.remove("arm");
    try {
      await cmd("player_queues/play_media", { queue_id: id, media: mi.uri, option: "replace_next", radio_mode: true }, 30000);
      try { sessionStorage.setItem(radioKey(id), String(Date.now())); } catch (e) {}
      toast("📻 Song-Radio läuft – ähnliche Titel folgen");
    } catch (e) { toast("Song-Radio: " + ((e && e.message) || e)); }
    paint();
  };
  const qid = () => S.qid || S.pid;

  /* Langes Drücken (0,55 s) → eigene Aktion; der folgende "click" wird dann geschluckt */
  function longPress(el, fn) {
    let t = null;
    const stop = () => { clearTimeout(t); t = null; };
    el.addEventListener("pointerdown", () => { stop(); t = setTimeout(() => { t = null; el._lp = Date.now(); try { navigator.vibrate && navigator.vibrate(15); } catch (e) {} fn(); }, 550); });
    ["pointerup", "pointerleave", "pointercancel"].forEach(ev => el.addEventListener(ev, stop));
    el.addEventListener("contextmenu", e => e.preventDefault());
  }
  const wasLong = el => Date.now() - (el._lp || 0) < 900;

  /* Übergänge: Tippen = an/aus, lange drücken = Art (Standard/Smart) und Dauer */
  let fadeHold = 0, fadeWant = false;
  const fadeOn = () => Date.now() < fadeHold ? fadeWant : !!(S.q && S.q.crossfade_enabled);
  const gv = (c, a) => cmd(c, a).catch(() => null);
  async function fadePick() {
    const id = qid(); if (!id || !S.ready) { toast("Music Assistant nicht verbunden"); return; }
    const [qm, gm, gd] = await Promise.all([
      gv("config/player_queues/get_value", { queue_id: id, key: "crossfade_mode" }),
      gv("config/core/get_value", { domain: "player_queues", key: "crossfade_mode" }),
      gv("config/core/get_value", { domain: "player_queues", key: "crossfade_duration" })]);
    /* Automatik: das Add-on wählt je Titelpaar Smart oder Standard (party/xfauto) – hier nur an-/abschalten */
    const xa = await fetch("party/xfauto?queue=" + encodeURIComponent(id), { cache: "no-store" }).then(r => r.ok ? r.json() : null).catch(() => null);
    const setAuto = on => fetch("party/xfauto", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ queue: id, on }) })
      .then(r => { if (!r.ok) throw new Error("Automatik nicht erreichbar"); return r.json(); });
    let auto = !!(xa && xa.auto);
    let mode = !fadeOn() ? "off" : auto ? "auto" : (qm && qm !== "global" ? qm : (gm || "smart_crossfade"));
    let dur = +gd || 8;
    const html = () => '<div class="shh">Übergänge</div>' +
      '<div class="seg" id="xfSeg" style="grid-template-columns:repeat(4,1fr)">' + [["off", "Aus"], ["standard_crossfade", "Standard"], ["smart_crossfade", "Smart"], ["auto", "Auto"]]
        .map(([k, n]) => '<button data-m="' + k + '"' + (k === mode ? ' class="on"' : "") + ">" + n + "</button>").join("") + "</div>" +
      '<div class="rshint" style="margin:10px 6px">' + (mode === "auto" ? "Auto: Die Jukebox wählt für jedes Titelpaar selbst – nur ein kurzer Übergang (3 s), wenn der neue Titel sofort mit Gesang beginnt; Smart, wenn das Tempo passt; sonst Standard." +
          (xa && xa.hist && xa.hist.length
            ? '<div class="xfh"><b>Nächster Übergang</b><div><i>' + JB.esc(xa.hist[0].t) + "</i>" + JB.esc(xa.hist[0].text) + "</div>" +
              (xa.hist.length > 1 ? "<b>Davor</b>" + xa.hist.slice(1).map(h => "<div><i>" + JB.esc(h.t) + "</i>" + JB.esc(h.text) + "</div>").join("") : "") + "</div>"
            : xa && xa.info ? "<br><b>Zuletzt:</b> " + JB.esc(xa.info) : "") + "<br>Umschalten wirkt erst ab dem übernächsten Übergang, weil der nächste Titel meist schon vorbereitet ist. Die Automatik stellt die allgemeine Übergangs-Art um – sie gilt damit für alle Lautsprecher ohne eigene Wahl."
        : mode === "smart_crossfade" ? "Smart: taktgenau gemischt – die Länge sucht Music Assistant passend zur Musik aus (oft 10–30 s)."
        : mode === "standard_crossfade" ? "Standard: der alte Titel wird ausgeblendet, der neue eingeblendet – feste Dauer:" : "Titel folgen direkt aufeinander.") + "</div>" +
      (mode === "standard_crossfade" ? '<div class="xfd"><input type="range" id="xfDur" min="1" max="15" step="1" value="' + dur + '"><b id="xfVal">' + dur + ' s</b></div>' +
        '<div class="rshint" style="margin:4px 6px 0;opacity:.75">Die Dauer gilt für alle Lautsprecher mit Standard-Übergang.</div>' : "");
    const bind = c => {
      c.querySelectorAll("#xfSeg button").forEach(b => b.onclick = async () => {
        const m = b.dataset.m; if (m === mode) return;
        mode = m; c.innerHTML = html(); bind(c);
        fadeWant = m !== "off"; fadeHold = Date.now() + 4000; paint();
        try {
          await cmd("player_queues/crossfade", { queue_id: id, crossfade_enabled: fadeWant });
          if (S.q) S.q.crossfade_enabled = fadeWant;
          if (m !== "off" && (m === "auto") !== auto) { await setAuto(m === "auto"); auto = m === "auto"; }   /* „Aus“ lässt die Wahl stehen: wieder an = wieder Auto */
          if (fadeWant && m !== "auto") await cmd("config/player_queues/save", { queue_id: id, values: { crossfade_mode: m } });
          toast(m === "auto" ? "Übergänge: Automatik" : m === "off" ? "Übergänge aus" : m === "smart_crossfade" ? "Smarter Übergang (taktgenau)" : "Standard-Übergang · " + dur + " s");
        } catch (e) { fadeHold = 0; toast("Übergänge: " + ((e && e.message) || e)); }
        paint();
      });
      const r = c.querySelector("#xfDur");
      if (r) {
        r.oninput = () => { c.querySelector("#xfVal").textContent = r.value + " s"; };
        r.onchange = async () => {
          dur = +r.value;
          try { await cmd("config/core/save", { domain: "player_queues", values: { crossfade_duration: dur } }); toast("Übergang: " + dur + " s"); }
          catch (e) { toast("Dauer: " + ((e && e.message) || e)); }
        };
      }
    };
    JB.openSheet("xfade", html(), c => bind(c));
  }
  longPress(bF, fadePick);
  bF.onclick = async () => {
    if (wasLong(bF)) return;
    const id = qid(); if (!id || !S.ready) { toast("Music Assistant nicht verbunden"); return; }
    fadeWant = !fadeOn(); fadeHold = Date.now() + 4000; paint();
    try { await cmd("player_queues/crossfade", { queue_id: id, crossfade_enabled: fadeWant }); if (S.q) S.q.crossfade_enabled = fadeWant; toast("Übergänge " + (fadeWant ? "an" : "aus")); }
    catch (e) { fadeHold = 0; toast("Übergänge: " + ((e && e.message) || e)); }
    paint();
  };

  /* Autoplay: ist die Warteschlange zu Ende, hängt Music Assistant ähnliche Titel an (eingebaut, kein Plugin) */
  let autoHold = 0, autoWant = false;
  const autoOn = () => Date.now() < autoHold ? autoWant : !!(S.q && (S.q.autoplay_enabled || S.q.dont_stop_the_music_enabled));
  bA.onclick = async () => {
    const id = qid(); if (!id || !S.ready) { toast("Music Assistant nicht verbunden"); return; }
    autoWant = !autoOn(); autoHold = Date.now() + 4000; paint();
    try { await cmd("player_queues/autoplay", { queue_id: id, autoplay_enabled: autoWant }); if (S.q) S.q.autoplay_enabled = autoWant;
      toast(autoWant ? "Autoplay an – am Ende der Warteschlange kommen ähnliche Titel" : "Autoplay aus"); }
    catch (e) { autoHold = 0; const m = String((e && e.message) || e); toast(/repeat/i.test(m) ? "Autoplay geht nicht, solange Wiederholen an ist" : "Autoplay: " + m); }
    paint();
  };

  /* Audioqualität */
  function aq() {
    const ci = S.q && S.q.current_item, sd = ci && ci.streamdetails, af = sd && sd.audio_format;
    if (!af || !af.content_type) return null;
    const ct = String(af.content_type).toLowerCase(), lossless = /flac|wav|alac|aif|pcm/.test(ct);
    const sr = +af.sample_rate || 0, bd = +af.bit_depth || 0, ch = +af.channels || 2;
    const hires = lossless && (bd > 16 || sr > 48000);
    let br = +af.bit_rate || 0;
    if (!br && lossless && sr && bd) br = Math.round(sr * bd * ch / 1000);
    const name = ct.replace(/^pcm_.*/, "PCM").toUpperCase();
    return { short: hires ? "Hi-Res" : lossless ? "HQ" : name, lossless, hires,
      long: [name + (sr ? " " + (bd && lossless ? bd + "/" : "") + (sr / 1000).toString().replace(".", ",") + (bd && lossless ? "" : " kHz") : ""),
        br ? br + " kbit/s" : ""].filter(Boolean).join(" · ") };
  }
  let aqOpen = false, aqT = null;
  bQ.onclick = () => { aqOpen = !aqOpen; clearTimeout(aqT); if (aqOpen) aqT = setTimeout(() => { aqOpen = false; paint(); }, 6000); paint(); };

  /* AI DJ */
  let djAvail = false, djStatus = {}, hosts = [["minimal_dj", "Minimal DJ"], ["morning_show", "Morning show"], ["music_nerd", "Music nerd"], ["party_host", "Party host"]];
  const hostName = id => { const h = hosts.find(x => x[0] === id); return h ? h[1] : id; };
  async function djLoad() {
    if (!S.ready) return;
    try { djStatus = (await cmd("ai_radio/queue_dj/status")) || {}; djAvail = true; }
    catch (e) { djAvail = false; }
    paint();
  }
  async function djHosts() {
    try { const r = await cmd("ai_radio/hosts/list"); const l = (Array.isArray(r) ? r : Object.values(r || {})).map(h => [h.id || h.host_id, h.name || h.id]).filter(h => h[0]); if (l.length) hosts = l; } catch (e) {}
  }
  /* AI DJ: Tippen = an/aus (zuletzt gewählter Moderator), lange drücken = Moderator auswählen */
  const djLast = () => { try { return localStorage.getItem("pj_djhost") || ""; } catch (e) { return ""; } };
  async function djSet(id, h) {
    if (h) djStatus[id] = h; else delete djStatus[id];
    if (h) { try { localStorage.setItem("pj_djhost", h); } catch (e) {} }
    paint();
    try { djStatus = (await cmd("ai_radio/queue_dj/set", { queue_id: id, host_id: h })) || djStatus; toast(h ? "AI DJ: " + hostName(h) : "AI DJ aus"); }
    catch (e) { toast("AI DJ: " + ((e && e.message) || e)); djLoad(); }
    paint();
  }
  longPress(bD, () => djPick());
  bD.onclick = async () => {
    if (wasLong(bD)) return;
    const id = qid(); if (!id) { toast("Erst einen Lautsprecher wählen"); return; }
    if (djStatus[id]) { djSet(id, null); return; }
    await djHosts();
    const h = hosts.find(x => x[0] === djLast()) ? djLast() : "";
    if (h) djSet(id, h); else djPick();   // noch nie gewählt → Auswahl zeigen
  };
  async function djPick() {
    const id = qid(); if (!id) { toast("Erst einen Lautsprecher wählen"); return; }
    await Promise.all([djHosts(), djLoad()]);
    const cur = djStatus[id] || null;
    const html = '<div class="shh">AI Radio DJ</div><div class="rshint" style="margin:0 6px 8px">Moderator zwischen den Titeln wählen.</div>' +
      hosts.map(([h, n]) => '<button class="act djh' + (h === cur ? " sel" : "") + '" data-h="' + esc(h) + '">' + esc(n) + (h === cur ? " ✓" : "") + "</button>").join("") +
      '<button class="act djh' + (!cur ? " sel" : "") + '" data-h="">Aus' + (!cur ? " ✓" : "") + '</button><button class="act ghost" data-x="1">Abbrechen</button>';
    JB.openSheet("dj", html, c => c.querySelectorAll(".act").forEach(b => b.onclick = async () => {
      JB.closeSheet(); if (b.dataset.x) return;
      djSet(id, b.dataset.h || null);
    }));
  }

  function paint() {
    bF.classList.toggle("on", fadeOn());
    bF.hidden = !S.q;
    bA.classList.toggle("on", autoOn()); bA.hidden = !S.q;
    bR.classList.toggle("on", radioOn()); bR.hidden = !S.q;
    const a = aq();
    bQ.hidden = !a;
    if (a) { bQ.textContent = a.short; bQ.classList.toggle("ll", a.lossless); bQ.classList.toggle("hr", a.hires); bQ.classList.toggle("open", aqOpen); }
    det.textContent = a && aqOpen ? a.long : ""; det.classList.toggle("on", !!(a && aqOpen));
    const id = qid(), dj = id && djStatus[id];
    bD.hidden = !djAvail; bD.classList.toggle("on", !!dj); bD.title = dj ? "AI DJ · " + hostName(dj) : "AI DJ";
    row.classList.toggle("empty", bF.hidden && bQ.hidden && bD.hidden && bA.hidden && bR.hidden);
  }
  let lastQ = "", n = 0;
  setInterval(() => {
    const id = qid();
    if (id !== lastQ && S.ready) { lastQ = id; djLoad(); }
    if (++n % 30 === 0 && !document.hidden) djLoad();
    paint();
  }, 1000);
})();

/* ---------- Android-Medien-Anbindung ---------- */
const A = window.AndroidMediaSession;
if (!A) return;
const call = (f, ...a) => { try { if (typeof A[f] === "function") A[f](...a); } catch (e) {} };
const abs = u => { try { return u ? new URL(u, location.href).href : ""; } catch (e) { return ""; } };

function curVol() {
  const p = S.players[S.pid]; if (!p) return null;
  const v = JB.shownVol ? JB.shownVol(p) : p.volume_level;
  return v == null ? null : Math.round(v);
}

/* Befehle von Benachrichtigung, Sperrbildschirm, Uhr, Bluetooth-Tasten */
window.playerCmd = c => {
  if (c === "next") $("#bNext").click();
  else if (c === "prev" || c === "previous") $("#bPrev").click();
  else if (c === "play") { if (!isPlaying()) togglePlay(); }
  else if (c === "pause") { if (isPlaying()) togglePlay(); }
  else if (c === "play_pause" || c === "toggle") togglePlay();
  else if (String(c).startsWith("select:")) { const id = String(c).slice(7); if (S.players[id] && JB.selectPlayer) JB.selectPlayer(id); }
  else if (String(c).startsWith("jump:")) {
    const it = qList[+String(c).slice(5)], qid = S.qid || S.pid;
    if (it && qid) cmd("player_queues/play_index", { queue_id: qid, index: it.queue_item_id }).catch(e => toast("Music Assistant: " + ((e && e.message) || e)));
  }
};

/* Warteschlange für Uhr / Sperrbildschirm (laufender Titel + die nächsten bis zu 30) */
let qList = [], qKey = "", qBusy = false;
async function syncQueue() {
  const q = S.q, qid = S.qid || S.pid;
  if (!q || !qid || qBusy || typeof A.updateQueue !== "function") return;
  const cur = q.current_item ? q.current_item.queue_item_id : "";
  const k = qid + "|" + cur + "|" + q.items + "|" + q.current_index;
  if (k === qKey) return;
  qBusy = true;
  try {
    const ci = q.current_index != null ? q.current_index : 0;
    const r = await cmd("player_queues/items", { queue_id: qid, limit: 31, offset: Math.max(0, ci) });
    let list = (r || []).filter(Boolean);
    if (cur && !(list[0] && list[0].queue_item_id === cur) && q.current_item) list = [q.current_item].concat(list.filter(x => x.queue_item_id !== cur));
    qList = list.slice(0, 31);
    const data = qList.map(x => { const m = x.media_item || {}; return { t: m.name || x.name || "", a: (m.artists || []).map(a => a && a.name).filter(Boolean).join(", ") }; });
    call("updateQueue", JSON.stringify(data), 0);
    qKey = k;
  } catch (e) {}
  qBusy = false;
}
Object.defineProperty(window, "ms", { configurable: true, get: () => ({ state: isPlaying() ? "playing" : "paused" }) });

/* Lautstärketasten des Handys bzw. Regler der Systemleiste/Uhr */
window.onVolumeKey = d => { const v = curVol(); if (v != null) volSet(v + (d > 0 ? 3 : -3)); };
window.onVolumeSet = v => { if (curVol() != null) volSet(+v); };

/* Android Auto: Lautsprecher und Profil an die App melden */
let aaKey = "";
function syncAa() {
  if (typeof A.setAaContext !== "function" || !S.pid) return;
  const u = JB.profUser ? JB.profUser() : {}, pv = JB.profProv ? JB.profProv("p") : {};
  // uid: MA-Benutzer der gewählten Person – die App holt damit die Startseiten-Reihenfolge fürs Auto
  const ctx = { pid: S.pid, user: u.user || "", providers: pv.p || [], uid: JB.favUid ? JB.favUid() : "" }, k = JSON.stringify(ctx);
  if (k !== aaKey) { aaKey = k; call("setAaContext", k); }
}

let mKey = null, pLast = null, vLast = null, vmLast = null, posT = 0;
function sync() {
  syncAa();
  const n = nowInfo(), pl = isPlaying();
  const key = n ? n.title + "|" + n.artist + "|" + n.img : "";
  if (key !== mKey) {
    mKey = key; pLast = pl;
    call("updateMetadata", n ? n.title : "Jukebox", n ? n.artist : "", "", n ? abs(n.img) : "", "", pl);
    posT = 0;
  } else if (pl !== pLast) { pLast = pl; call("setPlaybackState", pl); posT = 0; }
  const now = Date.now();
  if (n && now - posT > 5000) { posT = now; call("updatePosition", Math.round(elapsed() * 1000), Math.round((n.dur || 0) * 1000), pl); }
  const v = curVol(), vm = v != null;
  if (vm !== vmLast) { vmLast = vm; call("setVolumeMode", vm); }
  if (vm && v !== vLast) { vLast = v; call("setVolume", v); }
  syncQueue();
}
setInterval(sync, 1000);
setTimeout(sync, 1500);
})();

/* ---------- Echo Show (Silk-Browser): Vollbild erzwingen ----------
   Browser erlauben Vollbild nur nach einer Berührung. Darum: erster Tipp irgendwo → Vollbild
   (der Tipp wirkt trotzdem ganz normal). Verlässt man das Vollbild, schaltet der nächste Tipp wieder ein.
   Nur auf Amazon-Geräten (Silk), Handy und PC bleiben wie sie sind. */
(function () {
  if (!/Silk/i.test(navigator.userAgent || "") || window.top !== window) return;
  var d = document, el = d.documentElement;
  var req = el.requestFullscreen || el.webkitRequestFullscreen;
  if (!req) return;
  var isFs = function () { return !!(d.fullscreenElement || d.webkitFullscreenElement); };
  function go() {
    if (isFs()) return;
    try { var r = req.call(el); if (r && r.catch) r.catch(function () {}); } catch (e) {}
  }
  ["touchend", "click", "keydown"].forEach(function (n) { d.addEventListener(n, go, true); });
})();


/* ---------- Wellenform im Fortschrittsbalken (party/wave) – gelbe Striche darunter: dort strobt das Licht ---------- */
(function () {
  var seek = document.getElementById("seek"); if (!seek) return;
  var tr = seek.querySelector(".tr"), cues = document.createElement("div"), cur = "", busy = false, again = 0;
  cues.className = "cues"; seek.appendChild(cues);
  function clear() { seek.classList.remove("wave"); tr.style.webkitMaskImage = tr.style.maskImage = ""; cues.innerHTML = ""; }
  function draw(d) {
    var w = d.wave, n = w.length, top = Math.max.apply(null, w) || 1, r = "";
    for (var i = 0; i < n; i++) { var h = Math.max(3, w[i] / top * 100); r += '<rect x="' + (i + .15) + '" y="' + ((100 - h) / 2).toFixed(1) + '" width=".7" height="' + h.toFixed(1) + '"/>'; }
    var u = 'url("data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + n + ' 100" preserveAspectRatio="none">' + r + '</svg>') + '")';
    tr.style.webkitMaskImage = u; tr.style.maskImage = u;
    cues.innerHTML = (d.strobe || []).map(function (sp) {
      return '<i style="left:' + (sp[0] / d.dur * 100).toFixed(2) + '%;width:' + ((sp[1] - sp[0]) / d.dur * 100).toFixed(2) + '%"></i>'; }).join("");
    seek.classList.add("wave");
  }
  function look() {
    if (document.hidden || busy) return;
    var n = JB.nowInfo(), q = JB.S.q, ci = q && q.current_item, mi = ci && ci.media_item, sd = ci && ci.streamdetails;
    var typ = (mi && mi.media_type) || (sd && sd.media_type), id = (sd && sd.item_id) || (mi && mi.item_id), prov = (sd && sd.provider) || (mi && mi.provider);
    var key = n && !n.tv && !n.radio && n.dur >= 30 && id && prov && (!typ || typ === "track") ? prov + "|" + id : "";
    if (key === cur && !(again && Date.now() > again)) return;
    if (key !== cur) clear();
    cur = key; again = 0;
    if (!key) return;
    busy = true;
    fetch("party/wave?item=" + encodeURIComponent(id) + "&prov=" + encodeURIComponent(prov) + "&dur=" + Math.round(n.dur), { cache: "no-store" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (cur !== key) return;
        if (d && d.wave && d.wave.length) draw(d);
        /* Noch keine Wellenform (Music Assistant rechnet sie beim ersten Abspielen): alle 15 s nachfragen.
           Wellenform da, aber Takt-Analyse fehlt (Strobe-Striche): das holt der Helfer nach → alle 2 min reicht. */
        if (!d || !d.wave || !d.wave.length) again = Date.now() + 15000;
        else if (!d.analyse) again = Date.now() + 120000;
      })
      .catch(function () { again = Date.now() + 30000; })
      .then(function () { busy = false; });
  }
  window.addEventListener("jb-wave", function () { cur = ""; look(); });      /* Licht-Profil geändert: Strobe-Striche neu holen */
  setInterval(look, 1500); look();
})();

/* ---------- Musikrichtung unter dem Interpreten und in der Warteschlange (party/genre) ----------
   Vorn die Richtung vom Musikdienst, hinten das Licht-Profil, das JUKEIT daraus gewählt hat. Antippen ändert es für diesen Titel;
   die Wahl merkt sich das Add-on – in der Warteschlange also schon, bevor der Titel läuft. Mitsteuerer sehen die Zeile nur, Licht ist Sache des Gastgebers. */
(function () {
  const JB = window.JB, box = document.getElementById("npGen"); if (!JB || !box) return;
  const { esc, toast, openSheet, closeSheet } = JB;
  const INFO = new Map(), WAIT = new Set();       // "Anbieter|Nummer" → { genres, profile, picked, can }
  let light = false, all = [], cur = "", asking = false, timer = 0;
  const ask = body => fetch("party/genre", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .then(r => r.ok ? r.json() : null).then(d => { if (!d || !d.ok) throw 0; light = d.light; all = d.all; Object.keys(d.info).forEach(k => INFO.set(k, d.info[k] || { genres: [], none: true })); return d; });
  const free = d => d && light && d.can;
  function line(d) {
    if (!d || d.none || !(d.genres.length || light)) return "";
    const p = all.find(x => x.id === d.profile) || {};
    return (d.genres.length ? '<span class="gt" data-noi18n>' + esc(d.genres.slice(0, 2).join(" · ")) + "</span>" : "") +
      (light ? '<span class="gl' + (d.picked ? " own" : "") + '">💡<b>' + esc(p.name || "") + "</b>" + (d.picked ? "<i>gewählt</i>" : "") + "</span>" : "");
  }
  function draw() { const d = INFO.get(cur), h = line(d); box.hidden = !h; if (h) { box.disabled = !free(d); box.innerHTML = h; } }
  function fill() {
    document.querySelectorAll("#qList .gq[data-g]").forEach(el => { const d = INFO.get(el.dataset.g), h = line(d); if (el._h !== h) { el._h = h; el.innerHTML = h; }
      if (free(d)) el.dataset.a = "light"; else delete el.dataset.a; });
    draw();
  }
  /* Unbekannte Titel gesammelt nachfragen, je 25 auf einmal – die ersten der Warteschlange zuerst */
  function pump() {
    if (asking || !WAIT.size) return;
    const ks = [...WAIT].slice(0, 25); asking = true; let bad = false;
    ask({ items: ks.map(k => { const i = k.indexOf("|"); return [k.slice(0, i), k.slice(i + 1)]; }) }).then(fill).catch(() => { bad = true; })
      .then(() => { asking = false; if (!bad) ks.forEach(k => WAIT.delete(k)); if (WAIT.size) setTimeout(pump, bad ? 20000 : 100); });
  }
  const need = ks => { ks.forEach(k => { if (k && !INFO.has(k)) WAIT.add(k); }); clearTimeout(timer); timer = setTimeout(pump, 200); };
  function keyOf(q) {
    const mi = q && q.media_item, sd = q && q.streamdetails, typ = (mi && mi.media_type) || (sd && sd.media_type);
    const item = (sd && sd.item_id) || (mi && mi.item_id), prov = (sd && sd.provider) || (mi && mi.provider);
    return item && prov && (!typ || typ === "track") ? prov + "|" + item : "";
  }
  function look() {
    if (document.hidden) return;
    const n = JB.nowInfo(), k = n && !n.tv && !n.radio ? keyOf(JB.S.q && JB.S.q.current_item) : "";
    if (k !== cur) { cur = k; draw(); if (k) need([k]); }
  }
  function pick(key, id) {
    const i = key.indexOf("|"); closeSheet();
    ask({ prov: key.slice(0, i), item: key.slice(i + 1), profile: id }).then(() => {
      fill(); if (key === cur) window.dispatchEvent(new Event("jb-wave"));
      toast(id ? "Gemerkt für diesen Titel" : "Automatik für diesen Titel");
    }).catch(() => toast("Das hat nicht geklappt"));
  }
  function open(key, title) {
    const d = INFO.get(key); if (!free(d)) return;
    const row = (id, name, sub, on) => '<button class="row prow' + (on ? " on" : "") + '" data-p="' + id + '"><span class="rm"><span class="r1">' + esc(name) + '</span><span class="r2">' + sub + '</span></span><span class="chk">✓</span></button>';
    const auto = all.find(x => x.id === d.profile);
    openSheet("genre", '<div class="shh">Licht für diesen Titel</div>' + (title ? '<div class="rshint" style="margin:-4px 4px 2px" data-noi18n><b>' + esc(title) + "</b></div>" : "") +
      (d.genres.length ? '<div class="rshint" style="margin:' + (title ? 0 : -4) + 'px 4px 8px"><span>Musikrichtung:</span> <span data-noi18n>' + esc(d.genres.join(" · ")) + "</span></div>" : "") +
      row("", "Automatik", d.picked ? "nach Musikrichtung" : "nach Musikrichtung: " + esc(auto ? auto.name : ""), !d.picked) +
      all.map(p => row(p.id, p.name, [p.strobe ? "mit Strobe" : "ohne Strobe", p.swell ? "Lounge pulsiert" : "Lounge ruhig"].join(" · "), d.picked && p.id === d.profile)).join(""),
      c => c.querySelectorAll("[data-p]").forEach(b => { b.onclick = () => pick(key, b.dataset.p); }));
  }
  box.onclick = e => { e.stopPropagation(); if (!box.disabled) open(cur); };
  /* für die Warteschlange in jukebox.js: Platzhalter je Zeile, danach füllen */
  JB.gen = { slot: q => { const k = keyOf(q); return k ? '<span class="gq" data-g="' + esc(k) + '"></span>' : ""; }, open: (q, t) => open(keyOf(q), t),
    fill: () => { fill(); need([...document.querySelectorAll("#qList .gq[data-g]")].map(e => e.dataset.g)); } };
  setInterval(look, 1500); look(); if (JB.S.items && JB.S.items.length) JB.renderItems();
})();

/* ===================== Rollen: Gastgeber · Mitsteuerer =====================
   Lernkarte: Der Server entscheidet, wer was darf (party/host → role). Diese Datei blendet nur passend ein und aus:
   - Mitsteuerer: Einstellungen und Lautsprecherwahl verschwinden.
   - Gastgeber: Anfragen "… möchte mitsteuern" erscheinen oben, Liste der Mitsteuerer in den Einstellungen. */
(function () {
"use strict";
const JB = window.JB; if (!JB) return;
const { esc, toast } = JB;
const post = body => fetch("party/co", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then(r => r.json());
let role = "host", shown = "";

function ask(q) {
  if (shown === q.id) return;
  shown = q.id;
  let b = document.getElementById("coAsk"); if (b) b.remove();
  b = document.createElement("div"); b.id = "coAsk";
  b.innerHTML = "<b>🎛️ " + esc(q.n) + " möchte die Musik mitsteuern</b><div class='r'><button class='n'>Ablehnen</button><button class='y'>Erlauben</button></div>";
  const done = allow => post({ id: q.id, allow }).then(() => { b.remove(); toast(allow ? esc(q.n) + " darf mitsteuern (24 Stunden)" : "Abgelehnt"); fill(); }).catch(() => toast("Keine Verbindung"));
  b.querySelector(".y").onclick = () => done(true);
  b.querySelector(".n").onclick = () => done(false);
  document.body.append(b);
}
function look() {
  if (role !== "host" || document.hidden) return;
  fetch("party/co", { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(d => {
    if (!d || !d.pin) return;
    const p = d.pending || [];
    if (p.length) ask(p[0]); else { const b = document.getElementById("coAsk"); if (b) b.remove(); shown = ""; }
  }).catch(() => {});
}
/* Lernkarte: Einladung teilen
   Statt die Adresse vorzulesen: Teilen-Menü des Handys (WhatsApp, Nachricht …), wenn der Browser das kann – und
   immer zusätzlich ein QR-Code zum Abscannen und ein Knopf zum Kopieren. Geteilt wird nur die Adresse im Heimnetz.
   Wer sie öffnet, landet auf der Anmeldeseite und muss anfragen; hinein kommt nur, wem du es erlaubst. */
function invite(url, out) {
  const name = (window.PJ && PJ.name) || "JUKEIT", text = "Musik mitsteuern bei " + name + " (nur im WLAN hier): " + url;
  /* In der Android-App läuft die Seite in einer eingebetteten Ansicht. Die kann andere Apps erst ab App-Fassung 3.12
     öffnen (ältere zeigen „Webseite nicht verfügbar“). Darum dort die Knöpfe erst zeigen, wenn die App es kann. */
  const app = window.AndroidMediaSession || window.PartyJukeboxApp, appShare = app && typeof app.share === "function";
  const oldApp = !!window.AndroidMediaSession && !appShare;
  out.hidden = false;
  out.innerHTML = "<div id='coQr' style='background:#fff;padding:12px;border-radius:12px;width:max-content;margin:12px auto'></div>" +
    "<div class='rshint' style='text-align:center;word-break:break-all'>" + esc(url) + "</div>" +
    /* direkte Knöpfe: öffnen die jeweilige App mit fertigem Text, du wählst dort nur noch den Empfänger */
    (oldApp ? "<div class='rshint'>Zum direkten Teilen per WhatsApp, Telegram oder Signal bitte die App aktualisieren (ab 3.12). Bis dahin: QR-Code zeigen oder Adresse kopieren.</div>" : "") +
    "<div class='coapps'" + (oldApp ? " hidden" : "") + ">" +
    "<a class='act wa' target='_blank' rel='noopener' href='https://wa.me/?text=" + encodeURIComponent(text) + "'><img alt='' src='icons/share/whatsapp.svg'>WhatsApp</a>" +
    "<a class='act tg' target='_blank' rel='noopener' href='https://t.me/share/url?url=" + encodeURIComponent(url) + "&text=" + encodeURIComponent("Musik mitsteuern bei " + name + " (nur im WLAN hier)") + "'><img alt='' src='icons/share/telegram.svg'>Telegram</a>" +
    /* Signal kennt keinen Teilen-Link → geht nur über Androids „Senden“ (App) bzw. das Teilen-Menü des Browsers */
    (appShare || navigator.share ? "<button class='act sg' id='coSg'><img alt='' src='icons/share/signal.svg'>Signal</button>" : "") +
    "</div>" + (navigator.share || appShare ? "<button class='act rsb2' id='coMore'>Andere App …</button>" : "") +
    "<button class='act rsb2' id='coCopy'>Adresse kopieren</button>" +
    "<div class='rshint'>Der Gast muss in deinem WLAN sein. Er fragt auf der Seite an, du erlaubst es.</div>";
  /* dieselbe kleine QR-Bibliothek wie auf der TV-Seite (qrcode.min.js): Daten hinein, als Bild heraus */
  const draw = () => { try { const q = qrcode(0, "M"); q.addData(url); q.make();
    out.querySelector("#coQr").innerHTML = q.createSvgTag({ cellSize: 6, margin: 0, scalable: true }).replace("<svg", '<svg style="width:190px;height:190px;display:block"'); } catch (e) {} };
  if (window.qrcode) draw();
  else { const s = document.createElement("script"); s.src = "qrcode.min.js"; s.onload = draw; document.head.append(s); }
  const sg = out.querySelector("#coSg");
  if (sg) sg.onclick = () => {
    if (app && typeof app.shareSignal === "function") app.shareSignal(text);
    else if (appShare) { app.share(text); toast("Im Menü „Signal“ wählen (direkt ab App 3.12.1)"); }
    else navigator.share({ text: text }).catch(() => {});
  };
  out.querySelector("#coCopy").onclick = () => {
    const done = () => toast("Adresse kopiert");
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, () => toast(url));
    else { const t = document.createElement("textarea"); t.value = url; document.body.append(t); t.select(); try { document.execCommand("copy"); done(); } catch (e) { toast(url); } t.remove(); }
  };
  const more = out.querySelector("#coMore");
  if (more) more.onclick = () => { if (appShare) app.share(text); else navigator.share({ title: name, text }).catch(() => {}); };
  out.scrollIntoView({ block: "center" });
}
/* Liste in den Einstellungen (der Kasten #coBox entsteht in jukebox.js) */
function fill() {
  const box = document.getElementById("coBox"); if (!box) return;
  fetch("party/co", { cache: "no-store" }).then(r => r.json()).then(d => {
    const a = d.active || [];
    box.innerHTML = (a.length ? a.map(x => "<div class='corow'><span>" + esc(x.n) + "</span><button class='act' data-co='" + esc(x.id) + "'>Entfernen</button></div>").join("")
      : "<div class='rshint'>Gerade steuert niemand mit.</div>") +
      "<div class='rshint'>Mitsteuerer dürfen Musik suchen und einreihen, Play/Stopp, vor/zurück, Lautstärke und die freigegebenen Schalter – " +
      "keine Einstellungen. Die Erlaubnis gilt 24 Stunden. " +
      (d.push ? "Anfragen kommen als Benachrichtigung aufs Handy und hier in der Jukebox." : "Anfragen erscheinen hier in der Jukebox. Für eine Benachrichtigung aufs Handy: ⚙ → Einrichtung → Benachrichtigungen.") + "</div>" +
      (d.url ? "<button class='act rsb2' id='coShare'>📤 Einladung zum Mitsteuern teilen</button><div id='coInv' hidden></div>"
        : "<div class='rshint'>Zum Teilen einer Einladung muss JUKEIT einmal direkt im Heimnetz geöffnet worden sein (z. B. am Fernseher).</div>");
    box.querySelectorAll("[data-co]").forEach(b => b.onclick = () => post({ revoke: b.dataset.co }).then(fill));
    const sh = box.querySelector("#coShare"); if (sh) sh.onclick = () => invite(d.url, box.querySelector("#coInv"));
  }).catch(() => {});
}
new MutationObserver(() => { const b = document.getElementById("coBox"); if (b && !b.dataset.f) { b.dataset.f = "1"; fill(); } })
  .observe(document.body, { childList: true, subtree: true });

fetch("party/host", { cache: "no-store" }).then(r => r.json()).then(j => {
  role = j.role || (j.host ? "host" : "guest");
  document.body.classList.toggle("co", role === "co");
  if (role === "co") {
    /* Mitsteuerer: regelmäßig nachsehen, ob die Erlaubnis noch gilt. Hat der Gastgeber sie entfernt (oder sind die
       24 Stunden um), geht es zurück zur Anmeldeseite – sonst bliebe die Jukebox offen stehen. */
    setInterval(() => {
      fetch("party/host", { cache: "no-store" }).then(r => r.json()).then(h => {
        if (h.role === "guest") location.replace("host.html?next=jukebox.html");
      }).catch(() => {});
    }, 5000);
  }
  if (role !== "host") return;
  if (j.pin) { look(); setInterval(look, 4000); return; }
  /* noch keine PIN: einmal am Tag erinnern */
  try {
    const day = new Date().toDateString();
    if (localStorage.getItem("jb_pinhint") !== day) { localStorage.setItem("jb_pinhint", day); setTimeout(() => toast("🔓 Noch keine Gastgeber-PIN: jeder im WLAN kann alles steuern. ⚙ → Gastgeber-PIN"), 2500); }
  } catch (e) {}
}).catch(() => {});
})();

/* ===================== "Woanders läuft Musik" – Hierher ziehen =====================
   Lernkarte: Spielt der gewählte Lautsprecher nichts, aber ein anderer schon, erscheint über der Fußleiste ein Band:
   "Wohnzimmer spielt Titel · Interpret" mit dem Knopf "Hierher ziehen". Der Knopf übergibt Musik samt Warteschlange
   (Music Assistant: player_queues/transfer) – dasselbe wie ⇄ in der Lautsprecherliste, nur ohne Umweg.
   "Verbinden" lässt den gewählten Lautsprecher stattdessen MITSPIELEN (Gruppe) – die Musik läuft dann auf beiden.
   Der Knopf erscheint nur, wenn Music Assistant die beiden Lautsprecher zusammenschalten kann.
   Tippen auf den Text wechselt stattdessen zu dem Lautsprecher, der spielt. ✕ blendet das Band für diese Quelle aus. */
(function () {
"use strict";
const JB = window.JB; if (!JB || !JB.playerList) return;
const { S, esc, cmd, toast, selectPlayer, pname, lstate, imgUrl, maImg, loadQs, playerList, errText, isTvSource } = JB;
const mini = document.getElementById("mini"); if (!mini) return;
const bar = document.createElement("div"); bar.id = "pull"; bar.hidden = true;
mini.parentNode.insertBefore(bar, mini);
let shown = "", gone = "", busy = false;
try { gone = sessionStorage.getItem("jb_pull_gone") || ""; } catch (e) {}

/* Gehört der Lautsprecher zur selben Gruppe wie der gewählte? Dann läuft die Musik dort schon mit. */
function sameGroup(a, b) {
  if (!a || !b) return false;
  const ga = [a.player_id].concat(a.group_members || []), gb = [b.player_id].concat(b.group_members || []);
  return a.synced_to === b.player_id || b.synced_to === a.player_id || ga.includes(b.player_id) || gb.includes(a.player_id);
}
function source() {
  const cur = S.players[S.pid];
  // Läuft auf dem gewählten Lautsprecher nur der Fernseh-Ton, gilt das nicht als „spielt schon Musik“ –
  // gerade dann will man Musik von woanders hierher holen.
  if (!S.ready || !cur || document.body.classList.contains("co") || (lstate(cur) === "playing" && !isTvSource(cur))) return null;
  return playerList().find(p => p.player_id !== S.pid && !p.synced_to && lstate(p) === "playing" && !isTvSource(p) && !sameGroup(p, cur)) || null;
}
function paint() {
  const p = busy ? null : source();
  if (p && p.player_id !== gone && gone) { gone = ""; try { sessionStorage.removeItem("jb_pull_gone"); } catch (e) {} }   // andere Quelle → wieder zeigen
  if (!p || p.player_id === gone) { if (!bar.hidden) { bar.hidden = true; shown = ""; } return; }
  const q = S.qs[p.player_id], ci = q && q.current_item, mi = (ci && ci.media_item) || {}, cm = p.current_media || {};
  const title = mi.name || (ci && ci.name) || cm.title || "Musik";
  const artist = ((mi.artists || []).map(a => a.name).join("/")) || cm.artist || "";
  const art = (ci && imgUrl(ci, 80)) || maImg(cm.image_url) || "";
  const cur = S.players[S.pid], can = Array.isArray(p.can_group_with) ? p.can_group_with : null;
  const join = !!cur && cur.type !== "group" && (!can || can.includes(S.pid));          // können die beiden zusammen spielen?
  const more = (p.group_members || []).filter(x => x !== p.player_id).length;           // "Wohnzimmer +2"
  const key = [p.player_id, S.pid, title, artist, art, join, more].join("|");
  if (key === shown) return;
  shown = key; bar.hidden = false;
  bar.innerHTML = (art ? '<img alt="" src="' + esc(art) + '">' : '<span class="pi">♪</span>') +
    '<span class="pt"><span><b>' + esc(pname(p)) + (more ? " +" + more : "") + "</b> spielt</span><span><b>" + esc(title) + "</b>" + (artist ? " · " + esc(artist) : "") + "</span></span>" +
    '<span class="pa">' + (join ? '<button class="pj" type="button">＋ Verbinden</button>' : "") +
    '<button class="pb" type="button">⇥ Hierher ziehen</button></span><button class="px" type="button" aria-label="Ausblenden">✕</button>';
  const pj = bar.querySelector(".pj");
  if (pj) pj.onclick = async () => {
    const me = S.pid; busy = true; bar.hidden = true; shown = "";
    try {
      await cmd("players/cmd/group", { player_id: me, target_player: p.player_id }, 20000);
      toast("＋ " + pname(S.players[me]) + " spielt jetzt mit " + pname(p));
      selectPlayer(p.player_id);                                                         // bedient wird ab jetzt die Gruppe
    } catch (e) { toast("Verbinden: " + errText(e)); }
    setTimeout(() => { busy = false; loadQs(paint); }, 2500);
  };
  bar.querySelector(".pt").onclick = () => selectPlayer(p.player_id);
  bar.querySelector(".px").onclick = () => { gone = p.player_id; try { sessionStorage.setItem("jb_pull_gone", gone); } catch (e) {} paint(); };
  bar.querySelector(".pb").onclick = async () => {
    const to = S.pid; busy = true; bar.hidden = true; shown = "";
    try {
      await cmd("player_queues/transfer", { source_queue_id: p.player_id, target_queue_id: to, auto_play: true }, 20000);
      toast("⇥ Musik läuft jetzt auf " + pname(S.players[to]));
    } catch (e) { toast("Hierher ziehen: " + errText(e)); }
    setTimeout(() => { busy = false; loadQs(paint); }, 2500);
  };
}
loadQs(paint);
setInterval(paint, 2000);
setInterval(() => { if (!document.hidden) loadQs(); }, 20000);   // Titel der anderen Lautsprecher aktuell halten
})();

/* Läuft das Musikquiz Jukester, führt ein Knopf oben direkt dorthin */
{ const g = ((window.PJ || {}).games || []).find((x) => x.name === "Jukester"), b = document.getElementById("jksBtn"); if (g && b) { b.href = g.url; b.hidden = false; } }
