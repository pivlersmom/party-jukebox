/* JUKEIT – ein Symbol-Stil für die Web-App (Jukebox, Einstellungen, Licht-, Sprach- und Einrichtungsseite)
   Lernkarte: Warum diese Datei?
   - Im Code stehen vor vielen Texten Emojis („💡 Lampen einstellen“). Das ist gut lesbar, sieht aber auf jedem Gerät anders aus
     und passt nicht zu den gezeichneten Linien-Symbolen (SVG) der Knöpfe.
   - Statt jede Stelle einzeln umzubauen, schaut diese Datei – wie die Übersetzung in i18n.js – auf jeden Text, der auf der Seite
     erscheint, und setzt an die Stelle des Emojis das passende Linien-Symbol. Neue Texte werden dadurch von selbst einheitlich.
   - Sie muss NACH i18n.js geladen werden: Die Wörterliste kennt die Texte mit Emoji, also erst übersetzen, dann ersetzen.
   - Namen von Titeln, Künstlern und Playlists bleiben unberührt (SKIP) – steht dort ein Emoji, gehört es zum Namen.
   Gäste-Seite und TV-Anzeige laden diese Datei nicht: Dort dürfen die Emojis bunt sein. */
(function (w, d) {
'use strict';
var P = {
  gear: '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.8v2.6M12 18.6v2.6M2.8 12h2.6M18.6 12h2.6M5.5 5.5l1.8 1.8M16.7 16.7l1.8 1.8M5.5 18.5l1.8-1.8M16.7 7.3l1.8-1.8"/><circle cx="12" cy="12" r="6.6"/>',
  bolt: '<path d="M13 2.5 5 13.5h6l-1 8 8-11h-6z"/>',
  warn: '<path d="M12 3.5 2.5 20h19z"/><path d="M12 10v4.5M12 17.3v.2"/>',
  ban: '<circle cx="12" cy="12" r="9"/><path d="M5.8 5.8l12.4 12.4"/>',
  ok: '<circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.8 2.8L16 9.5"/>',
  err: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  up: '<path d="M7 11v9H4v-9zM7 11l4-8a2.4 2.4 0 0 1 2.4 2.4V9H19a2 2 0 0 1 2 2.3l-1.2 7A2 2 0 0 1 17.8 20H7"/>',
  down: '<path d="M7 13V4H4v9zM7 13l4 8a2.4 2.4 0 0 0 2.4-2.4V15H19a2 2 0 0 0 2-2.3l-1.2-7A2 2 0 0 0 17.8 4H7"/>',
  swap: '<path d="M4 8h15M15.5 4.5 19 8l-3.5 3.5M20 16H5M8.5 12.5 5 16l3.5 3.5"/>',
  into: '<path d="M3 12h12M11 8l4 4-4 4M20 5v14"/>',
  lamp: '<path d="M9 3h6l2 6H7z"/><path d="M12 12v2M7.5 12.5l-1.5 2M16.5 12.5l1.5 2M5 20h14"/>',
  beer: '<path d="M6 8h10v12H6zM16 10.5h2.5a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 1-1.5 1.5H16"/><path d="M6 8a2.5 2.5 0 0 1 1.5-4.5 3.5 3.5 0 0 1 6 0A2.5 2.5 0 0 1 16 8M9.5 12v4.5M12.5 12v4.5"/>',
  note: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  list: '<path d="M4 6h11M4 11h11M4 16h6"/><path d="M19 7v9.5"/><circle cx="16.5" cy="17.5" r="2.5"/>',
  disc: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/>',
  radio: '<path d="M4 9h16v11H4zM7 9l10-5.5"/><circle cx="9" cy="14.5" r="2.3"/><path d="M14.5 13H17M14.5 16H17"/>',
  mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
  book: '<path d="M12 6.5C10 5 7 4.5 3.5 5v13.5C7 18 10 18.5 12 20c2-1.5 5-2 8.5-1.5V5C17 4.5 14 5 12 6.5zM12 6.5V20"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  unlock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 7.7-1.5"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/>',
  cup: '<path d="M4 9h12v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM16 10.5h2a2.5 2.5 0 0 1 0 5h-2M8 3v2.5M12 3v2.5"/>',
  bug: '<rect x="8" y="8" width="8" height="12" rx="4"/><path d="M9.5 8a2.5 2.5 0 0 1 5 0M8 12H4M20 12h-4M8 16l-3.5 2M16 16l3.5 2M8.5 9 5.5 6.5M15.5 9l3-2.5M12 12v8"/>',
  dl: '<path d="M12 4v11M7.5 11 12 15.5 16.5 11M5 20h14"/>',
  pulse: '<path d="M3 12h4l2.5-6.5 5 13L17 12h4"/>',
  spk: '<path d="M4 9v6h4l5 4V5L8 9z"/><path d="M16.5 9a4 4 0 0 1 0 6"/>',
  img: '<rect x="3.5" y="4.5" width="17" height="15" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="m4 17 5-4 3.5 3 3-2.5 4.5 4"/>',
  sliders: '<path d="M6 4v7M6 15v5M12 4v3M12 11v9M18 4v9M18 17v3"/><circle cx="6" cy="13" r="2"/><circle cx="12" cy="9" r="2"/><circle cx="18" cy="15" r="2"/>',
  share: '<path d="M12 15V4M8 7.5 12 3.5l4 4M5 12v7a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19v-7"/>',
  phone: '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
  tv: '<rect x="3" y="5" width="18" height="12" rx="2"/><path d="M8 21h8M12 17v4"/>',
  party: '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8zM5 3l.6 1.6L7.2 5.2l-1.6.6L5 7.4l-.6-1.6L2.8 5.2l1.6-.6z"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.3l3.5 2"/>',
  talk: '<path d="M4 5h16v11H11l-4.5 4v-4H4z"/><path d="M8 9h8M8 12h5"/>',
  ext: '<path d="M8 16 17 7M9.5 7H17v7.5"/>',
  play: '<path d="M8 5.5v13l11-6.5z"/>',
  tri: '<path d="m6 15 6-6 6 6"/>',
  trid: '<path d="m6 9 6 6 6-6"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  heart: '<path d="M12 20.5S3 15 3 8.8A4.8 4.8 0 0 1 12 6.5a4.8 4.8 0 0 1 9 2.3C21 15 12 20.5 12 20.5z"/>'
};
var M = { '⚙': 'gear', '⚡': 'bolt', '⚠': 'warn', '⛔': 'ban', '✅': 'ok', '❌': 'err', '✓': 'check', '✕': 'x', '👍': 'up', '👎': 'down', '⇄': 'swap', '⇥': 'into',
  '💡': 'lamp', '🍺': 'beer', '🎵': 'note', '♪': 'note', '🎶': 'list', '💿': 'disc', '📻': 'radio', '🎤': 'mic', '🎙': 'mic', '📖': 'book', '🔒': 'lock', '🔓': 'unlock',
  '🔑': 'key', '☕': 'cup', '🐞': 'bug', '⬇': 'dl', '🩺': 'pulse', '🔈': 'spk', '🖼': 'img', '🎛': 'sliders', '📤': 'share', '📲': 'phone', '📱': 'phone', '📺': 'tv',
  '🎉': 'party', '⏳': 'clock', '🗣': 'talk', '↗': 'ext', '▶': 'play', '▲': 'tri', '▼': 'trid', '＋': 'plus', '♥': 'heart', '❤': 'heart' };
var FILLED = { heart: 1, play: 1 };
var RX = new RegExp('(' + Object.keys(M).join('|') + ')\ufe0f?', 'g');
/* Hier stehen fremde Namen (Titel, Künstler, Playlists, Liedtext) oder Eingaben: nichts anfassen */
var ROW = '.row:not(.lrow):not(.prow):not(.grow)', SKIP = 'script,style,textarea,input,select,pre,code,svg,[data-noicon],' + ROW + ' .r1,' + ROW + ' .r2,.fn,#npTitle,#npArtist,#miniT,#miniA,#qSrc b,.l,.pt';
function skipped(el) { return !el || !el.closest || (!el.closest('.favh') && !!el.closest(SKIP)); }
function svg(name) { return '<svg class="ji ji-' + name + (FILLED[name] ? ' jf' : '') + '" viewBox="0 0 24 24" aria-hidden="true">' + P[name] + '</svg>'; }
function text(n) {
  var v = n.nodeValue, p = n.parentNode;
  if (!v || !p) return;
  if (v === '\ufe0f') { n.nodeValue = ''; return; }                  /* unsichtbarer Rest eines Emojis (die Hinweise zeigen Zeichen für Zeichen) */
  RX.lastIndex = 0;
  if (!RX.test(v) || skipped(p)) return;
  var f = d.createDocumentFragment(), last = 0, m;
  RX.lastIndex = 0;
  while ((m = RX.exec(v))) {
    if (m.index > last) f.appendChild(d.createTextNode(v.slice(last, m.index)));
    var s = d.createElement('span'); s.innerHTML = svg(M[m[1]]); f.appendChild(s.firstChild);
    last = m.index + m[0].length;
  }
  if (last < v.length) f.appendChild(d.createTextNode(v.slice(last)));
  p.replaceChild(f, n);
}
function walk(n) {
  if (n.nodeType === 3) { text(n); return; }
  if (n.nodeType !== 1) return;
  var t = d.createTreeWalker(n, 4, null, false), l = [], x;
  while ((x = t.nextNode())) l.push(x);
  l.forEach(text);
}
function start() {
  var st = d.createElement('style');
  st.textContent = 'svg.ji{display:inline-block!important;width:1.15em!important;height:1.15em!important;vertical-align:-.22em;fill:none!important;stroke:currentColor!important;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none;margin:0!important}' +
    'svg.ji.jf{fill:currentColor!important}.ji-warn{color:#ffb74d}.ji-ok{color:#34d399}.ji-err,.ji-ban{color:#ff6b7a}.ji-heart{color:#ff5fa2}';
  d.head.appendChild(st);
  walk(d.body);
  if (!w.MutationObserver) return;
  new w.MutationObserver(function (list) {
    list.forEach(function (m) {
      if (m.type === 'characterData') text(m.target);
      else for (var k = 0; k < m.addedNodes.length; k++) if (m.addedNodes[k].isConnected !== false) walk(m.addedNodes[k]);
    });
  }).observe(d.body, { childList: true, subtree: true, characterData: true });
}
if (d.body && d.readyState !== 'loading') start(); else d.addEventListener('DOMContentLoaded', start);
})(window, document);
