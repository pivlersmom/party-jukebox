/* JUKEIT – Sprachen (Deutsch / English)
   Lernkarte: So funktioniert die Übersetzung
   - Die deutschen Texte bleiben im Code, wie sie sind. Daneben liegt diese eine Wörterliste Deutsch → Englisch.
   - Feste Texte übersetzt die Seite selbst: Sie schaut sich jeden Text an, der erscheint, und tauscht ihn aus,
     wenn er in der Liste steht. Was nicht in der Liste steht, bleibt einfach deutsch – nichts geht kaputt.
   - Zusammengesetzte Texte („… von Max“) übersetzt der Code an Ort und Stelle mit _t('von ').
   - Sprache: zuerst die Wahl auf diesem Gerät (Schalter DE · EN oder ?lang=en in der Adresse), sonst die Sprache
     des Handys bzw. Browsers. Deutsch bleibt deutsch, alles andere bekommt Englisch.
   Bewusst in altem JavaScript geschrieben, damit es auch in den Browsern älterer Fernseher läuft. */
(function (w, d) {
'use strict';
var EN = {
  /* ---------- Party-Seite ---------- */
  'Wünscht euch euren Song': 'Request your song',
  'Zur Jukebox': 'To the jukebox',
  'Verbinde mit der Party …': 'Connecting to the party …',
  'Läuft gerade': 'Now playing',
  'Warteschlange': 'Queue',
  'Wünsche': 'Requests',
  'Wünsche frei': 'requests left',
  'Als Nächstes': 'Up next',
  'Als Nächstes frei': 'queue jumps left',
  'Song oder Interpret suchen': 'Search for a song or artist',
  'Leeren': 'Clear',
  'Fertig': 'Done',
  'Suchergebnisse': 'Search results',
  'Schließen': 'Close',
  '📡 Party nicht erreichbar': '📡 Party not reachable',
  'Bitte verbindet euch mit dem WLAN': 'Please connect to the Wi-Fi',
  'und scannt den QR-Code erneut.': 'and scan the QR code again.',
  '🎟️ Bitte QR-Code scannen': '🎟️ Please scan the QR code',
  'Der Party-Zugang ist abgelaufen oder ungültig.': 'The party access has expired or is invalid.',
  'Scannt den QR-Code auf dem Fernseher erneut.': 'Scan the QR code on the TV again.',
  'Gerade läuft keine Musik.': 'No music is playing right now.',
  'Gerade läuft nichts': 'Nothing is playing',
  'Noch nichts in der Warteschlange.': 'Nothing in the queue yet.',
  'Sucht euch oben einen Song aus!': 'Pick a song above!',
  'Wunsch': 'Request',
  'Vordrängeln': 'Jump the queue',
  'Wünschen': 'Request',
  'Tippe einen Song oder Interpreten ein …': 'Type a song or artist …',
  'Nichts gefunden.': 'Nothing found.',
  'Suche gerade nicht möglich.': 'Search is not possible right now.',
  'Vordrängeln gerade nicht möglich – gleich wieder!': 'No queue jump available right now – back soon!',
  'Kein Wunsch mehr frei – gleich wieder!': 'No requests left – back soon!',
  '⚡ Kommt als Nächstes!': '⚡ Coming up next!',
  'Der Song ist schon in der Warteschlange': 'That song is already in the queue',
  '🎶 Musik noch nicht eingerichtet': '🎶 Music not set up yet',
  'Die Party-Seite ist gleich startklar.': 'The party page will be ready in a moment.',
  'Der Gastgeber muss JUKEIT noch kurz einrichten.': 'The host still needs to set up JUKEIT.',
  'Titel': 'tracks',
  'von': 'by',
  '⚡ vorgedrängelt von': '⚡ queue jump by',
  '– vorgedrängelt!': '– jumped the queue!',
  'ist gewünscht!': 'has been requested!',
  'Hat nicht geklappt:': 'That did not work:',
  /* Getränke */
  'Getränk': 'Drink',
  'ein': 'a',
  'Bier': 'Beer',
  'ein Bier': 'a beer',
  /* die mitgelieferte Getränkeliste – eigene Einträge bleiben, wie sie eingetragen wurden */
  'Weizen': 'Wheat beer', 'ein Weizen': 'a wheat beer',
  'Radler': 'Shandy', 'ein Radler': 'a shandy',
  'Wein': 'Wine', 'einen Wein': 'a glass of wine',
  'Sekt': 'Sparkling wine', 'einen Sekt': 'a glass of sparkling wine',
  'einen Cocktail': 'a cocktail',
  'Schnaps': 'Shot', 'einen Schnaps': 'a shot',
  'eine Cola': 'a cola',
  'Wasser': 'Water', 'ein Wasser': 'a water',
  'Kaffee': 'Coffee', 'einen Kaffee': 'a coffee',
  'Getränk leer?': 'Drink empty?',
  'Nachschub bestellen – der Fernseher sagt Bescheid': 'Order a refill – the TV will announce it',
  'Nochmal': 'Another',
  'oder was anderes bestellen': 'or order something else',
  'bitte!': 'please!',
  'Nachschub?': 'Refill?',
  'Dein Name + Getränk erscheinen auf dem Fernseher –': 'Your name + drink appear on the TV –',
  'dann weiß jeder Bescheid!': 'then everyone knows!',
  'Doch nicht': 'Never mind',
  'Gast': 'Guest',
  'gemeldet! Der Fernseher sagt Bescheid.': 'ordered! The TV will announce it.',
  'Schon gemeldet – Nachschub kommt!': 'Already ordered – the refill is coming!',
  '🎵 Nur noch 2 Songs – jetzt wünschen!': '🎵 Only 2 songs left – request one now!',
  '🎵 Letzter Song – schnell was wünschen!': '🎵 Last song – quick, request something!',
  'Sprachsuche': 'Voice search',
  '🎤 Künstler': '🎤 Artist',
  '📖 Hörbuch': '📖 Audiobook',
  '▶ Quelle': '▶ Source',
  'weitere': 'more',
  /* Gäste, Abstimmung, Widmung */
  'Wie heißt du?': "What's your name?",
  'Damit die anderen sehen, wer mitfeiert.': 'So the others can see who is partying.',
  'Freiwillig – geht auch ohne.': 'Optional – it works without one too.',
  'Dein Name': 'Your name',
  'Los geht’s': "Let's go",
  'Ohne Namen': 'Without a name',
  'Austreten: einfach den Browser schließen.': 'To leave: just close the browser.',
  'ist dabei': 'is here',
  'sind dabei': 'are here',
  '🎵 gewünscht von': '🎵 requested by',
  '🎵 Gewünscht von': '🎵 Requested by',
  '🎵 von': '🎵 by',
  'Für': 'For',
  'Bei': 'At',
  '× 👎 (und mehr 👎 als 👍) wird übersprungen': '× 👎 (and more 👎 than 👍) the song is skipped',
  'Gefällt dir der Song?': 'Do you like the song?',
  'Wirklich vordrängeln?': 'Really jump the queue?',
  'Alle sehen auf dem Fernseher, dass du dich vorgedrängelt hast – inklusive Buh-Rufe. 👎': 'Everyone sees on the TV that you jumped the queue – boos included. 👎',
  '⚡ Trotzdem vordrängeln': '⚡ Jump anyway',
  '😇 Lieber brav anstellen': "😇 I'd rather queue up nicely",
  'Dieser Song': 'This song',
  'soll vor allen anderen Wünschen laufen?': 'should play before all other requests?',
  '😤 Vorgedrängelt! Der Fernseher verpetzt dich gerade …': '😤 Queue jumped! The TV is telling on you right now …',
  'drängelt sich vor! 👎': 'is jumping the queue! 👎',
  'Widmung?': 'Dedication?',
  '⚡ Du drängelst dich damit vor – alle sehen auf dem Fernseher, dass du es warst. 👎': '⚡ This jumps the queue – everyone sees on the TV that it was you. 👎',
  'Für … (z. B. das Geburtstagskind ❤️)': 'For … (e.g. the birthday child ❤️)',
  '🪙 Wünschen': '🪙 Request',
  'Ohne Widmung wünschen': 'Request without a dedication',
  '– such dir was anderes aus!': '– pick something else!',
  'Für jemanden? Die Widmung erscheint auf dem Fernseher, wenn der Song läuft.': 'For someone? The dedication appears on the TV when the song plays.',
  /* ---------- TV-Anzeige ---------- */
  'Bereit...': 'Ready...',
  'Songtext': 'Lyrics',
  'Zuletzt gespielt': 'Recently played',
  '🍻 Getränke-Ranking': '🍻 Drinks ranking',
  'Übergänge': 'Transitions',
  'Getränke auf der Party': 'Drinks at the party',
  'Hey Freunde!': 'Hey friends!',
  'Songs wünschen & Getränke bestellen': 'Request songs & order drinks',
  'SCANNEN & WÜNSCHEN': 'SCAN & REQUEST',
  'QR-Code scannen': 'Scan the QR code',
  'Song suchen & wünschen': 'Find & request a song',
  '🍺 Getränk leer? Bestellen!': '🍺 Drink empty? Order!',
  'Abstimmen 👍 👎': 'Vote 👍 👎',
  '💌 Widmung': '💌 Dedication',
  '⚠️ Vordrängler!': '⚠️ Queue jumper!',
  'drängelt sich vor 😤': 'is jumping the queue 😤',
  'BUUUH! 👎': 'BOOO! 👎',
  'NACHSCHUB!': 'REFILL!',
  'JUKEIT ist noch nicht eingerichtet': 'JUKEIT is not set up yet',
  'In Home Assistant in der Seitenleiste': 'In Home Assistant, open',
  'öffnen': 'from the sidebar',
  'und der Einrichtung folgen. Das dauert nur eine Minute.': 'and follow the setup. It only takes a minute.',
  'Music Assistant: Anmeldung fehlgeschlagen – Token im Add-on prüfen': 'Music Assistant: sign-in failed – check the token in the add-on',
  'Music Assistant nicht erreichbar – neuer Versuch …': 'Music Assistant not reachable – retrying …',
  'OK / Enter drücken = Vollbild': 'Press OK / Enter = full screen',
  'Warteschlange leer': 'Queue empty',
  'Scannt den QR-Code und wünscht euch was!': 'Scan the QR code and request something!',
  'gerade': 'just now',
  'gerade eben': 'just now',
  'zuletzt': 'latest',
  'möchte': 'would like',
  'braucht Nachschub 🍻': 'needs a refill 🍻',
  'ist jetzt dabei! 🎉': 'just joined! 🎉',
  'nimmt teil': 'is here',
  /* ---------- Gastgeber-Seite (PIN) ---------- */
  'Gastgeber': 'Host',
  'Die Jukebox ist mit einer PIN geschützt.': 'The jukebox is protected by a PIN.',
  'Dieses Gerät bleibt danach angemeldet.': 'This device stays signed in afterwards.',
  'Anmelden': 'Sign in',
  'Mit Gastgeber-Schlüssel anmelden': 'Sign in with the host key',
  'Mit PIN anmelden': 'Sign in with the PIN',
  'Gastgeber-Schlüssel': 'Host key',
  'Keine PIN?': 'No PIN?',
  'Frag den Gastgeber, ob du die Musik mitsteuern darfst.': 'Ask the host whether you may co-control the music.',
  'Mitsteuern anfragen': 'Ask to co-control',
  '‹ Zur Gäste-Seite': '‹ To the guest page',
  'Der Gastgeber hat abgelehnt.': 'The host declined.',
  'Keine Antwort. Du kannst noch einmal anfragen.': 'No answer. You can ask again.',
  '⏳ Anfrage gesendet – warte auf den Gastgeber …': '⏳ Request sent – waiting for the host …',
  'Das hat nicht geklappt.': 'That did not work.',
  'Keine Verbindung': 'No connection',
  'Gastgeber-Schlüssel stimmt nicht': 'The host key is not correct',
  'Falsche PIN': 'Wrong PIN',
  /* ---------- Startseite ---------- */
  'Musik, Wünsche und Party-Anzeige für Home Assistant + Music Assistant': 'Music, requests and party display for Home Assistant + Music Assistant',
  'Music Assistant ist noch nicht eingerichtet.': 'Music Assistant is not set up yet.',
  'Einrichtung starten': 'Start the setup',
  'Musik suchen, Warteschlange, Lautstärke – fürs Handy (zum Home-Bildschirm hinzufügen)': 'Search music, queue, volume – for your phone (add it to the home screen)',
  'Party-Seite': 'Party page',
  'Für Gäste: Songs wünschen, vordrängeln, abstimmen, Nachschub bestellen': 'For guests: request songs, jump the queue, vote, order refills',
  'TV-Anzeige': 'TV display',
  'Jukester-App (Android-Handy)': 'Jukester app (Android phone)',
  'Jukester-App (Android TV / Fire TV)': 'Jukester app (Android TV / Fire TV)',
  'Musikquiz: Song hören, Jahr treffen': 'Music quiz: hear the song, hit the year',
  'Für den Fernseher: Song, Warteschlange, QR-Code, Gäste, Getränke-Ranking': 'For the TV: song, queue, QR code, guests, drinks ranking',
  'TV-App (Android TV / Fire TV)': 'TV app (Android TV / Fire TV)',
  'Jukebox-App (Android)': 'Jukebox app (Android)',
  'APK herunterladen': 'Download APK',
  'Apps & Anleitung:': 'Apps & documentation:',
  'Baut auf': 'Builds on',
  'und': 'and',
  'auf, ist aber kein offizielles Projekt von ihnen. Mit KI-Unterstützung entwickelt.': 'but is not an official project of theirs. Developed with AI assistance.',
  /* ---------- Einrichtung ---------- */
  'JUKEIT einrichten': 'Set up JUKEIT',
  'Einrichtung in vier Schritten': 'Setup in four steps',
  'Suche Music Assistant …': 'Looking for Music Assistant …',
  'Läuft Music Assistant auf einem anderen Gerät? Dann trage hier dessen Adresse ein, sonst starte Music Assistant und prüfe erneut.': 'Is Music Assistant running on another device? Then enter its address here; otherwise start Music Assistant and check again.',
  'Adresse von Music Assistant (optional)': 'Address of Music Assistant (optional)',
  'z. B. 192.168.1.10': 'e.g. 192.168.1.10',
  'Erneut prüfen': 'Check again',
  'Weiter': 'Next',
  '2. Zugang erlauben': '2. Allow access',
  'JUKEIT braucht einmalig einen Schlüssel („Token“) aus Music Assistant:': 'JUKEIT needs a key ("token") from Music Assistant once:',
  'Music Assistant öffnen': 'Open Music Assistant',
  'Music Assistant öffnen (in Home Assistant in der Seitenleiste)': 'Open Music Assistant (in the Home Assistant sidebar)',
  'Einstellungen → Profil': 'Settings → Profile',
  'antippen': '– tap it',
  'Einen': 'Create a',
  'Token erstellen': 'token',
  '(Name z. B. „JUKEIT“) und kopieren': '(name it e.g. "JUKEIT") and copy it',
  'Hier einfügen': 'Paste it here',
  'Token hier einfügen': 'Paste the token here',
  'Prüfen und weiter': 'Check and continue',
  'Der Token bleibt auf deinem Home Assistant und wird nirgendwohin gesendet.': 'The token stays on your Home Assistant and is not sent anywhere.',
  '3. Lautsprecher und Name': '3. Speaker and name',
  'Auf welchem Lautsprecher läuft die Party?': 'Which speaker does the party play on?',
  'Name deiner Party (steht auf TV und Party-Seite)': 'Name of your party (shown on the TV and the party page)',
  '4. Gastgeber-PIN': '4. Host PIN',
  'Du bist der Gastgeber. Mit einer PIN stellst du sicher, dass': 'You are the host. A PIN makes sure that',
  'nur du': 'only you',
  'an die Einstellungen kommst.': 'can reach the settings.',
  'Gäste': 'Guests',
  'wünschen sich Songs über die Party-Seite – ohne PIN.': 'request songs through the party page – without a PIN.',
  'Mitsteuern': 'Co-control',
  '(Play/Stopp, vor/zurück, Lautstärke, Songs einreihen) darf nur, wem du es erlaubst: Die Person fragt an, du bestätigst.': '(play/stop, skip, volume, queueing songs) is only for people you allow: they ask, you approve.',
  'Einstellungen': 'Settings',
  'bleiben immer dir vorbehalten.': 'always stay reserved for you.',
  'PIN (4 bis 8 Ziffern)': 'PIN (4 to 8 digits)',
  'PIN speichern': 'Save PIN',
  'Ohne PIN weiter (jeder im WLAN kann dann alles steuern)': 'Continue without a PIN (everyone on the Wi-Fi can then control everything)',
  'Über Home Assistant geöffnet brauchst du die PIN nie. Ändern kannst du sie in der Jukebox unter ⚙.': 'Opened through Home Assistant you never need the PIN. You can change it in the jukebox under ⚙.',
  'Dein Gastgeber-Schlüssel für den Notfall – bitte jetzt notieren': 'Your host key for emergencies – please write it down now',
  'Im Alltag brauchst du ihn nicht': 'You do not need it in everyday use',
  '– da reicht die PIN. Der Schlüssel ist nur für den Notfall: Hast du die PIN vergessen oder ist sie nach zu vielen Fehlversuchen kurz gesperrt, kommst du damit trotzdem sofort hinein.': '– the PIN is enough. The key is for emergencies only: if you forgot the PIN, or it is locked for a short time after too many wrong attempts, the key still lets you in at once.',
  'Er wird nur dieses eine Mal angezeigt. Einen neuen erzeugst du in der Jukebox unter ⚙ → Gastgeber-PIN.': 'It is shown this one time only. You create a new one in the jukebox under ⚙ → Host PIN.',
  'Notiert, weiter': 'Noted, continue',
  '🎉 Fertig!': '🎉 Done!',
  'JUKEIT ist eingerichtet. Ein Neustart ist nicht nötig.': 'JUKEIT is set up. No restart is needed.',
  'Jukebox öffnen': 'Open the jukebox',
  'Zur Übersicht (Party-Seite, TV-Anzeige, Apps)': 'To the overview (party page, TV display, apps)',
  'Alles Weitere (Gäste-Limits, Licht, Getränke) stellst du später in der Jukebox unter ⚙ ein.': 'Everything else (guest limits, light, drinks) is set later in the jukebox under ⚙.',
  'Schon eingerichtet': 'Already set up',
  'JUKEIT ist bereits mit Music Assistant verbunden. Ändern lässt sich das nur aus Home Assistant heraus (Seitenleiste → Jukebox).': 'JUKEIT is already connected to Music Assistant. This can only be changed from within Home Assistant (sidebar → Jukebox).',
  'Zur Übersicht': 'To the overview',
  'Music Assistant gefunden': 'Music Assistant found',
  'auf diesem Home Assistant': 'on this Home Assistant',
  'Music Assistant nicht gefunden': 'Music Assistant not found',
  'Es ist nicht gestartet oder läuft auf einem anderen Gerät.': 'It is not started, or it runs on another device.',
  'JUKEIT antwortet nicht. Läuft das Add-on?': 'JUKEIT is not responding. Is the add-on running?',
  'Der Token in der Add-on-Konfiguration passt nicht. Bitte dort einen neuen eintragen.': 'The token in the add-on configuration does not match. Please enter a new one there.',
  'Der bisherige Token passt nicht mehr. Bitte einen neuen erstellen.': 'The previous token no longer works. Please create a new one.',
  'Prüfe …': 'Checking …',
  'Das ist keine gültige Adresse.': 'That is not a valid address.',
  'Unter dieser Adresse antwortet Music Assistant nicht.': 'Music Assistant does not respond at this address.',
  'Prüfung nicht möglich.': 'Could not check.',
  'Bitte den Token einfügen.': 'Please paste the token.',
  'Prüfe den Token …': 'Checking the token …',
  'Dieser Token passt nicht. Bitte vollständig kopieren und noch einmal einfügen.': 'This token does not match. Please copy it completely and paste it again.',
  'Music Assistant antwortet gerade nicht. Bitte gleich noch einmal versuchen.': 'Music Assistant is not responding right now. Please try again in a moment.',
  'In der Add-on-Konfiguration steht bereits ein Token. Bitte dort ändern.': 'The add-on configuration already contains a token. Please change it there.',
  'Die Einrichtung ist nur aus Home Assistant heraus möglich.': 'Setup is only possible from within Home Assistant.',
  'JUKEIT antwortet nicht.': 'JUKEIT is not responding.',
  'Immer der, der gerade spielt': 'Always the one that is playing',
  'Noch keine Lautsprecher in Music Assistant gefunden. Du kannst sie später hinzufügen.': 'No speakers found in Music Assistant yet. You can add them later.',
  'Speichern nicht möglich. Bitte die Seite aus Home Assistant heraus öffnen.': 'Could not save. Please open the page from within Home Assistant.',
  'Speichern nicht möglich.': 'Could not save.',
  'Bitte 4 bis 8 Ziffern eingeben.': 'Please enter 4 to 8 digits.',
  'läuft gerade': 'is playing right now',
  'lief schon': 'has already played',
  'ist schon gewünscht': 'has already been requested',
  'dabei': 'here',
  /* Meldungen des Add-ons, die auf den Seiten erscheinen */
  'Zu viele Anfragen – bitte später noch einmal': 'Too many requests – please try again later',
  'Zu viele Anfragen – bitte kurz warten': 'Too many requests – please wait a moment',
  'Nur für den Gastgeber': 'For the host only',
  'nur für den Gastgeber': 'for the host only',
  'Gastgeber-PIN nötig': 'Host PIN required',
  'PIN: 4 bis 8 Ziffern': 'PIN: 4 to 8 digits',
  'unbekannter Schalter': 'unknown switch',
  'keine TV-Box eingestellt': 'no TV box set',
  'Diese Lampe läuft gerade nicht': 'This lamp is not running right now',
  'Nichts zu tun': 'Nothing to do',
  'Party-Plugin ist nicht installiert': 'The Party plugin is not installed',
  'Party-Plugin in Music Assistant nicht gefunden': 'Party plugin not found in Music Assistant',
  'Aufruf von fremder Seite abgelehnt': 'Call from another site rejected',
  'Sprache': 'Language'
};

var lang = 'de';
function pick() {
  var nav = String(w.navigator.language || w.navigator.userLanguage || 'de');
  var auto = /^de\b/i.test(nav) ? 'de' : 'en';
  try {
    var q = /[?&]lang=(de|en)\b/.exec(w.location.search);
    if (q) { w.localStorage.setItem('jukeit_lang', q[1]); return q[1]; }
    var s = w.localStorage.getItem('jukeit_lang');
    if (s === 'de' || s === 'en') return s;
  } catch (e) {}
  return auto;
}
lang = pick();

function norm(s) { return String(s).replace(/\s+/g, ' ').replace(/^ | $/g, ''); }
/* Text übersetzen. Leerzeichen am Rand bleiben erhalten – so funktionieren auch Bausteine wie 'von ' */
/* Bausteine: Texte, die mit Namen oder Zahlen zusammengesetzt werden („⇄ Musik läuft jetzt auf Küche“). Sie werden auch
   mitten in einem Text ersetzt – aber nur diese ausdrücklich gemeldeten, damit kein Songtitel versehentlich übersetzt wird.
   Muster: Zahlen-Texte wie „12 Titel“ oder „noch 5 min“. */
var FR = [], PAT = [], frRe = null;
function esc(x) { return x.replace(/[.*+?^${}()|[\]\\\/]/g, '\\$&'); }
/* Lange feste Texte stehen oft mit weiterem Text im selben Absatz („… drücken. Gäste-Seite und TV-Anzeige bleiben frei.“).
   Dann passt der ganze Absatz auf keinen Eintrag – darum werden lange Einträge (ab 25 Zeichen) auch mitten im Text ersetzt. */
var LONG = null;
function longs(out) {
  var i, k;
  if (!LONG) {
    LONG = [];
    for (k in EN) if (EN.hasOwnProperty(k) && k.length >= 25) LONG.push(k);
    LONG.sort(function (a, b) { return b.length - a.length; });
  }
  if (out.length < 25) return out;
  for (i = 0; i < LONG.length; i++) if (LONG[i].length <= out.length && out.indexOf(LONG[i]) >= 0) out = out.split(LONG[i]).join(EN[LONG[i]]);
  return out;
}
function frag(core) {
  var i, out = longs(core);
  if (FR.length) {
    if (!frRe) {
      var keys = FR.slice().sort(function (a, b) { return b.length - a.length; });
      for (i = 0; i < keys.length; i++) keys[i] = esc(keys[i]);
      frRe = new RegExp('(^|[^A-Za-zÄÖÜäöüß])(' + keys.join('|') + ')(?![A-Za-zÄÖÜäöüß])', 'g');
    }
    out = out.replace(frRe, function (m0, pre, key) { return pre + EN[key]; });
  }
  for (i = 0; i < PAT.length; i++) out = out.replace(PAT[i][0], PAT[i][1]);
  return out;
}
function t(s) {
  if (lang !== 'en' || s == null) return s;
  s = String(s);
  var m = /^(\s*)([\s\S]*?)(\s*)$/.exec(s), core = norm(m[2]);
  if (!core) return s;
  if (EN.hasOwnProperty(core)) return m[1] + EN[core] + m[3];
  var x = frag(core);
  return x === core ? s : m[1] + x + m[3];
}
/* weitere Wörterlisten anhängen (z. B. die der Jukebox): add(feste Texte, Bausteine, Muster) */
function add(dict, fr, pat) {
  var k;
  for (k in dict) if (dict.hasOwnProperty(k)) EN[k] = dict[k];
  for (k in (fr || {})) if (fr.hasOwnProperty(k)) { EN[k] = fr[k]; FR.push(k); }
  if (pat) PAT = PAT.concat(pat);
  frRe = null; LONG = null;
}

/* Stellen, an denen fremder Text steht (Titel, Interpreten, Songtext) – dort wird nie übersetzt */
var SKIP_ID = { 'now-title': 1, 'now-artist': 1, 'now-album': 1, 'lyrIn': 1, 'unT': 1, 'unA': 1, 'npTitle': 1, 'npArtist': 1, 'miniT': 1, 'miniA': 1 };
var SKIP_CL = /(^|\s)(it1|ti|ar)(\s|$)/;
var ATTR = ['placeholder', 'title', 'aria-label', 'alt'];
function skip(el) { return !el || el.nodeName === 'SCRIPT' || el.nodeName === 'STYLE' || SKIP_ID[el.id] || SKIP_CL.test(el.className && el.className.baseVal === undefined ? el.className : '') || (el.getAttribute && el.getAttribute('data-noi18n') !== null); }
function textNode(n) {
  var v = n.nodeValue;
  if (!v || !/[A-Za-zÄÖÜäöü]/.test(v)) return;
  var p = n.parentNode, up = 0;                 /* auch Text tief in einem ausgenommenen Bereich bleibt, wie er ist (Songtext-Zeilen) */
  for (; p && p.nodeType === 1 && up < 4; p = p.parentNode, up++) if (skip(p)) return;
  var x = t(v);
  if (x !== v) n.nodeValue = x;
}
function attrs(el) {
  for (var i = 0; i < ATTR.length; i++) {
    var v = el.getAttribute(ATTR[i]);
    if (v) { var x = t(v); if (x !== v) el.setAttribute(ATTR[i], x); }
  }
}
function walk(n) {
  if (n.nodeType === 3) { textNode(n); return; }
  if (n.nodeType !== 1 || skip(n)) return;
  attrs(n);
  for (var c = n.firstChild; c; c = c.nextSibling) walk(c);
}
function start() {
  d.documentElement.setAttribute('lang', lang);
  sw();
  /* Knöpfe mit data-setlang="de|en" (z. B. in den Einstellungen der Jukebox) stellen die Sprache um */
  d.addEventListener('click', function (e) {
    for (var n = e.target; n && n !== d; n = n.parentNode) {
      var l = n.getAttribute && n.getAttribute('data-setlang');
      if (l) { if (l !== lang) setLang(l); return; }
    }
  });
  if (lang !== 'en') return;
  if (d.title) { var x = t(d.title); if (x !== d.title) d.title = x; }
  walk(d.body);
  if (!w.MutationObserver) return;
  new w.MutationObserver(function (list) {
    for (var i = 0; i < list.length; i++) {
      var m = list[i];
      if (m.type === 'characterData') textNode(m.target);
      else if (m.type === 'attributes') attrs(m.target);
      else for (var k = 0; k < m.addedNodes.length; k++) walk(m.addedNodes[k]);
    }
  }).observe(d.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTR });
}
/* Sprachumschalter: füllt jedes Element mit der Klasse „langsw“ mit „DE · EN“ */
/* dem Add-on die Sprache des Gastgebers melden (für Benachrichtigungen aufs Handy); bei Gästen lehnt es das einfach ab */
function tell(l, then) {
  var done = false, go = function () { if (!done) { done = true; if (then) then(); } };
  try {
    w.fetch('party/settings', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ lang: l }) }).then(go, go);
    w.setTimeout(go, 1200);
  } catch (e) { go(); }
}
function setLang(l) { try { w.localStorage.setItem('jukeit_lang', l); } catch (e) {} tell(l, function () { reload(); }); }
function reload() { w.location.href = w.location.href.replace(/([?&])lang=(de|en)(&|$)/, function (a, b, c, e) { return e ? b : ''; }); }
function sw() {
  var els = d.querySelectorAll ? d.querySelectorAll('.langsw') : [];
  for (var i = 0; i < els.length; i++) {
    els[i].setAttribute('data-noi18n', '');
    els[i].innerHTML = '<a href="#" data-l="de"' + (lang === 'de' ? ' class="on"' : '') + '>DE</a> · <a href="#" data-l="en"' + (lang === 'en' ? ' class="on"' : '') + '>EN</a>';
    els[i].onclick = function (e) { var a = e.target || e.srcElement, l = a && a.getAttribute && a.getAttribute('data-l'); if (l) { if (e.preventDefault) e.preventDefault(); if (l !== lang) setLang(l); return false; } };
  }
}
if (lang === 'en') {
  var names = ['confirm', 'alert', 'prompt'];
  for (var ni = 0; ni < names.length; ni++) (function (nm) {
    var orig = w[nm];
    if (typeof orig === 'function') w[nm] = function (msg, def) { return arguments.length > 1 ? orig.call(w, t(msg), def) : orig.call(w, t(msg)); };
  })(names[ni]);
}
w.JL = { lang: lang, t: t, set: setLang, en: EN, add: add, tell: tell };
w._t = t;
if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start); else start();
})(window, document);
