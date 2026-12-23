/* JUKEIT – Dunkel, Hell oder automatisch (nach dem Gerät) für die Web-App
   Lernkarte: Alle Farben der Seiten stehen in Variablen (--bg = Hintergrund, --card = Kasten, --tx = Text …). Der helle Modus tauscht nur
   diese Werte aus; am Aufbau ändert sich nichts. Die Datei wird im Kopf der Seite geladen, damit die richtige Farbe vom ersten Moment
   an da ist (sonst blitzt es beim Öffnen dunkel auf). Die Wahl gilt je Gerät. Gäste-Seite, PIN-Seite und TV bleiben immer dunkel. */
(function (w, d) {
'use strict';
var KEY = 'jb_theme', root = d.documentElement, mq = w.matchMedia && w.matchMedia('(prefers-color-scheme: light)');
function get() { try { var v = w.localStorage.getItem(KEY); return v === 'light' || v === 'auto' ? v : 'dark'; } catch (e) { return 'dark'; } }
function apply() {
  var m = get(), light = m === 'light' || (m === 'auto' && mq && mq.matches), was = root.getAttribute('data-theme');
  root.setAttribute('data-theme', light ? 'light' : 'dark');
  if (w.AndroidMediaSession) root.setAttribute('data-app', '');
  var t = d.querySelector('meta[name="theme-color"]'); if (t) t.setAttribute('content', light ? '#eef1f7' : '#0b0d14');
  if (was && was !== root.getAttribute('data-theme')) try { w.dispatchEvent(new Event('jb-theme')); } catch (e) {}
}
var st = d.createElement('style');
st.textContent = 'html[data-theme=light]{--bg:#eef1f7;--card:#ffffff;--card2:#e6eaf3;--card3:#eef1f7;--sheet:#eef1f7;--box:#ffffff;--line2:#cfd6e4;--line:#cfd6e4;--tx:#151a28;--txt:#151a28;--dim:#535c73;--dim2:#6d768e;' +
  '--a1:#b01fd0;--a2:#0a76b8;--ok:#138a55;--warn:#b27700;--bad:#cc2f45;--glass:rgba(255,255,255,.9);--bar:rgba(255,255,255,.95);--veil:rgba(238,241,247,.86);' +
  '--pop:#ffffff;--np:linear-gradient(180deg,#dfe5f2 0%,#eef1f7 70%);--tint:rgba(20,30,60,.07);--shade:rgba(40,50,90,.22);color-scheme:light}' +
  /* Android-App: Uhr und Akku oben sind weiß – darum bleibt der schmale Streifen hinter ihnen dunkel */
  'html[data-theme=light][data-app] body::before{content:"";position:fixed;z-index:99;left:0;right:0;top:0;height:env(safe-area-inset-top,0px);background:#0b0d14;pointer-events:none}';
d.head.appendChild(st);
apply();
if (mq) { if (mq.addEventListener) mq.addEventListener('change', apply); else if (mq.addListener) mq.addListener(apply); }
w.addEventListener('storage', function (e) { if (e.key === KEY) apply(); });
w.JT = { get: get, set: function (v) { try { w.localStorage.setItem(KEY, v); } catch (e) {} apply(); }, light: function () { return root.getAttribute('data-theme') === 'light'; } };
})(window, document);
