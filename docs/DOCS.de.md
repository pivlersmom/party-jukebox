# JUKEIT – Anleitung

🇬🇧 [English version](../party_jukebox/DOCS.md)

## 1. Music Assistant vorbereiten
1. Music Assistant (ab Version 2.x) muss laufen und deine Lautsprecher kennen.
2. Plugin **Party**: am einfachsten später in der Jukebox unter ⚙ → **Party-Plugin → Installieren** (dort auch ein/aus).
   Alternativ in Music Assistant unter **Einstellungen → Plugins** hinzufügen. Darüber melden sich die Gäste an (QR-Code mit Join-Code).
3. Den Token (Schlüssel) für JUKEIT erstellst du gleich bei der Einrichtung – die Seite zeigt dir, wo.
4. Optional für Songtexte auf dem TV: unter **Einstellungen → Anbieter** die Metadaten-Anbieter **LRCLIB** und/oder **Genius Lyrics** hinzufügen.
   Ohne sie sucht die TV-Anzeige selbst bei lrclib.net (der Fernseher braucht dafür Internet).

## 2. Add-on einrichten
1. Add-on starten und **Jukebox** in der Seitenleiste öffnen. Die Einrichtung führt dich in vier Schritten:
   Music Assistant finden, Token einfügen (wird sofort geprüft), Lautsprecher und Party-Name wählen, Gastgeber-PIN festlegen. Kein Neustart nötig.
   Wer mag, kann den Token stattdessen wie bisher im Reiter **Konfiguration** eintragen – das hat dann Vorrang.
2. Optional:
   - **Party-Name** – erscheint auf TV und Party-Seite.
   - **Party-Player** – der Lautsprecher bzw. die Gruppe für die Party (Name wie in Music Assistant). Leer = der gerade spielende.
   - **Benachrichtigung für Nachschub** – z. B. `notify.mobile_app_mein_handy`, dann kommt jede Getränkebestellung aufs Handy oder die Uhr.
   - **Skripte** – eigene HA-Skripte für Lichteffekte bei Wunsch, Vordrängeln oder Nachschub.
     Fertige Blueprints: in der Jukebox unter ⚙ → Einrichtung neben dem Skript-Feld auf **Vorlage ↗** tippen, in Home Assistant importieren und die Lampen auswählen
   - **Getränke** – eigene Getränkeliste (`Name|Emoji|Satz`).
3. Speichern, Add-on **starten**, **Benutzeroberfläche öffnen**.

Die Startseite ist im Heimnetz unter `http://<IP-von-Home-Assistant>:8099` erreichbar.

### Wofür wird Home Assistant gebraucht?
JUKEIT läuft als Add-on in Home Assistant, die Musik selbst kommt aus Music Assistant. Alles in der linken Spalte
funktioniert ohne weitere Einrichtung. Für die rechte Spalte brauchst du Geräte, Dienste oder Skripte in Home Assistant.

| Geht sofort (nur Music Assistant) | Braucht etwas aus Home Assistant |
|---|---|
| Jukebox: suchen, Warteschlange, Lautstärke, Lautsprecher | **Benachrichtigungen** aufs Handy oder die Uhr (Nachschub, „möchte mitsteuern“): ein `notify`-Dienst der Home-Assistant-App |
| Party-Seite: wünschen, vordrängeln, abstimmen, Nachschub | **Lichteffekte per Skript** bei Wunsch, Vordrängler, Getränk: eigene Skripte (`script.…`) |
| TV-Anzeige mit QR-Code, Songtext, Ranking | **Schalter** in der Jukebox und im Auto: `switch`- oder `input_boolean`-Entitäten |
| Song überspringen bei Mehrheit „Daumen runter“ | **Räume automatisch zuschalten** und **Personen mit Bild**: Bewegungsmelder bzw. Personen aus Home Assistant |
| Licht im Takt direkt im Heimnetz: Govee, WLED, DMX (Art-Net), Hue Bridge | **Licht im Takt über Home Assistant** (`ha_lights`) für Lampen, die nur dort eingebunden sind |
| Gastgeber-PIN, Mitsteuern (Anfrage erscheint in der Jukebox) | **TV-Ton anzeigen** (Sender, App): Media-Player des Fernsehers oder der TV-Box |
| Apps für Android, Android TV und Fire TV | **Hue Sync Box pausieren**, solange JUKEIT die Hue-Lampen steuert: der Schalter der Sync Box |
| | **Party an → TV-App starten** und Skripte bei „Party an/aus“: die TV-Box und der Fernseher als Entitäten |
| | **Von unterwegs** bedienen: Fernzugriff von Home Assistant |

#### Party an → TV-App starten
Schaltest du in der Jukebox unter ⚙ das **Party-Plugin** von aus auf an, kann JUKEIT die TV-App auf deiner TV-Box öffnen.
1. Die TV-App auf der Box installieren (Startseite → TV-App) und die Box in Home Assistant einbinden
   (Integration **Android TV Remote** oder **Android Debug Bridge**, bei Fire TV die zweite).
2. In der Jukebox unter **⚙ → Einrichtung → Party an → TV-App starten** die Box auswählen.
3. Optional darunter den Fernseher auswählen. Ist er aus, passiert nichts.
4. Optional eigene Skripte bei **„Party an“** und **„Party aus“** auswählen, z. B. um den Eingang am Fernseher zu wählen.
   Fertige Blueprints dafür: ⚙ → Einrichtung → **Vorlage ↗** neben dem Feld

Die App startet nur beim Umschalten, nicht wenn Fernseher, Box oder Add-on neu starten.

#### Was die Klang-Analyse zusätzlich bringt
Music Assistant gibt je Titel Tempo, Tonart, Energie-Stufe und die Wellenform heraus. Damit arbeiten Licht und
Übergangs-Automatik bei jedem. Die Feindaten (einzelne Schläge, Gesangs-Kurve, Bass-Kurve) gibt Music Assistant nicht
heraus. Wer sie nutzen möchte, installiert zusätzlich das Add-on **JUKEIT Klang-Analyse** aus demselben Repository.
Es ist freiwillig und braucht Docker-Zugriff (Schutzmodus aus) – bitte vorher dessen Dokumentation lesen und selbst
entscheiden. JUKEIT bleibt in jedem Fall geschützt und liest nur die Datei, die das Zusatz-Add-on ablegt.
Ohne die Feindaten fehlt:

| Funktion | Ohne Feindaten |
|---|---|
| Übergangs-Automatik: nur ein kurzer Übergang (3 s), wenn der nächste Titel sofort mit Gesang beginnt | Regel entfällt, es wird normal überblendet |
| Übergangs-Automatik: Tempo-Vergleich | nimmt das Tempo von Music Assistant |
| Licht taktgenau auf die Schläge des Titels | Licht hört mit und schätzt den Takt |
| Strobe genau bis zum Bass-Einsatz | Strobe nach der Wellenform |

### Wer darf was?
| Rolle | Wie | Darf |
|---|---|---|
| **Gastgeber** | Gastgeber-PIN (⚙ → Gastgeber-PIN) oder Aufruf über Home Assistant | alles, auch Einstellungen, Licht, Lautsprecher |
| **Mitsteuerer** | fragt auf der PIN-Seite an, der Gastgeber erlaubt es (Benachrichtigung oder Jukebox), gilt 24 Stunden | Musik suchen und einreihen, Play/Stopp, vor/zurück, Lautstärke, freigegebene Schalter |
| **Gast** | Party-Seite (QR-Code) | Songs wünschen, vordrängeln, abstimmen, Nachschub |

Zur PIN gehört ein **Gastgeber-Schlüssel** (12 Zeichen). Er wird beim Festlegen der PIN einmal angezeigt – bitte
notieren. Mit ihm kommst du immer hinein, auch wenn die PIN nach zu vielen Fehlversuchen kurz gesperrt ist
(PIN-Seite → „Mit Gastgeber-Schlüssel anmelden“). Einen neuen erzeugst du unter ⚙ → Gastgeber-PIN.

Ohne Gastgeber-PIN gilt jedes Gerät im WLAN als Gastgeber. Ist ein **Party-Player** eingestellt, wirken Mitsteuerer nur auf
diesen Lautsprecher und seine Gruppe. Für die Benachrichtigung aufs Handy muss **Benachrichtigung für Nachschub** eingetragen sein.

## 3. Geräte

### Fernseher (TV-Anzeige)
- **Android-TV-Box / Fire TV:** die **TV-App** aus den Releases auf GitHub installieren, beim ersten Start die Adresse
  `http://<IP>:8099` eingeben, *Testen*, *Speichern*.
- **Samsung (Tizen):** eigene App im GitHub-Repo, Ordner `tizen-tv` (Installation über den Entwicklermodus, Anleitung dort).
- **Ohne App (LG, Samsung, PC …):** im Browser des Fernsehers `http://<IP>:8099/tv.html` öffnen und **OK / Enter** drücken → Vollbild.
- Tipp: die **IP-Adresse** verwenden, nicht `homeassistant.local` – sonst können manche Handys den QR-Code nicht öffnen.

### Jukebox (für dich)
- **iPhone/iPad:** in Safari `http://<IP>:8099/jukebox.html` öffnen → Teilen → **Zum Home-Bildschirm**.
- **Android:** in Chrome öffnen → ⋮ → **App installieren**, oder die Jukebox-App aus den Releases.

### Gäste (Party-Seite)
- Gäste scannen den **QR-Code auf dem Fernseher** und landen auf der Party-Seite.
- Dort können sie Songs wünschen (mit Widmung), sich vordrängeln, über den laufenden Song abstimmen und Nachschub bestellen.
- Die Gäste müssen im **gleichen WLAN** sein wie Home Assistant.

## 4. Jukebox-Einstellungen (⚙ oben links)
- **Lichteffekte, Abstimmung, Gast-Limits** – gelten sofort.
- **TV-Anzeige** – Songtext-Versatz (+ = Text früher) und Darstellung (Spar-Modus für langsame TV-Boxen) und **TV-Helligkeit** (Normal · Gedimmt · Nacht für dunkle Räume).
- **Räume · Auto-Beitritt** – je Raum Lautsprecher und Bewegungsmelder wählen:
  - Bewegung im Raum → die Box spielt die gerade laufende Musik mit.
  - Keine Bewegung für die eingestellte Zeit → die Box verlässt die Gruppe wieder (0 = nie).
  - Schloss-Knopf sperrt den Raum für die eingestellte Zeit. Optional ein eigener HA-Schalter als Sperre (z. B. damit Alexa sperren kann).
  - „Nur wenn“ (optional): zusätzliche Bedingung, z. B. `sensor.ladestation=charging`.
  - Läuft an der Soundbar gerade TV-Ton, wird nichts verbunden oder getrennt.
- **Party-Plugin** – in Music Assistant installieren, ein-/ausschalten, Link zu allen Plugin-Einstellungen.
- **Startseite** – pro Person: Reihenfolge der Reihen (Zuletzt gespielt, Favoriten, Empfehlungen, Meine Playlists, Neue Podcast-Folgen) mit ▲▼ ändern, einzelne Reihen ausblenden. Ohne eigene Wahl stehen die Podcast-Folgen oben, wenn jemand mind. 3 Lieblings-Podcasts hat.
- **Push bei neuen Podcast-Folgen** – Einstellungen → Persönlich, für die oben gewählte Person:
  - **Benachrichtigung an**: die HA-App des Handys (`notify.mobile_app_…`).
  - **Auslöser**: ein Sensor der Home-Assistant-App auf dem Handy:
    - Android: *Android Auto* (`binary_sensor.<handy>_android_auto`). In der HA-App unter *Einstellungen → Companion-App → Sensoren verwalten → Android Auto* einschalten.
    - Android ohne diesen Sensor: *Bluetooth-Verbindung* (`sensor.<handy>_bluetooth_connection`) und als Suchtext den Namen des Autos, z. B. `Mein Auto` (mehrere mit `|` trennen).
    - iPhone: *Audio-Ausgabe* (`sensor.<iphone>_audio_output`) mit Suchtext `CarPlay`.
  - **„Jetzt abspielen“ auf**: Player, auf dem die Folge startet (z. B. der Handy-Player der Android-App). Leer = Benachrichtigung ohne Knopf.
  - Geprüft wird **beim Einsteigen** (wenn der Auslöser aktiv wird) und danach **jede Stunde, solange er aktiv bleibt** – sonst nie. Gepusht werden neue, ungehörte Folgen der ♥-Podcasts aus den letzten 7 Tagen – jede Folge nur einmal.
  - „Jetzt prüfen“ schickt die neueste ungehörte Folge sofort als Test.
  - Android Auto zeigt Benachrichtigungen meist nur mit Text und einem Knopf; das Cover erscheint am Handy und auf der Uhr.
- **Schalter** – ausgewählte Home-Assistant-Schalter direkt in der Jukebox ein-/ausschalten:
  - „Schalter auswählen“ zeigt zuerst die **Helfer** (`input_boolean`). Einen Helfer legst du in HA unter *Einstellungen → Geräte & Dienste → Helfer → Helfer erstellen → Schalter* an und fragst ihn in deiner Automation als Bedingung ab (z. B. „Musik beim Heimkommen nur wenn Helfer an“).
  - Über das **Suchfeld** findest du auch alle anderen Schalter (`switch.*`, z. B. Steckdosen).
  - Nur ausgewählte Schalter erscheinen – nichts ausgewählt = der Bereich bleibt leer. Max. 20.
  - Nur für den Gastgeber; Gäste sehen und schalten nichts.
- **TV-Ton** – bei Lautsprechern mit TV-Eingang (z. B. Sonos Beam): Player öffnen, unter der Lautstärke auf „Gruppe“ oder „Ton“ tippen und Musik oder Fernseher wählen.
- **Licht-Menü** – gleich daneben unter der Lautstärke öffnet „Licht“: Aus/Party/Lounge, ein Schalter je Lampe, Lampen von anderen Lautsprechern („Holen“ ordnet sie diesem zu), Strobe-Test und der Weg zu den Lichteinstellungen.
- **Licht im Raum** – Lichteinstellungen → bei jeder Lampe unter „Lampe“ den Platz wählen (vom Fernseher aus gesehen), dann oben das „Raumbild“: automatisch, Seitenwechsel, Welle, Frage und Antwort oder Rollen. Braucht mindestens zwei Lampen mit Platz am selben Lautsprecher. DMX-Geräte bekommen ihren Platz als fünftes Feld der Geräteliste: `Spot | beat | r=1,g=2,b=3 | | links vorne`.
- **Favoriten pro Person** – ♥ bei Playlist/Album/Künstler oder Cover lange drücken. Die Jukebox merkt sich, wer was markiert hat (Music Assistant selbst kennt Favoriten nur für alle). „Neue Podcast-Folgen“ lässt sich pro Person mit „↑ Ganz oben“ an den Anfang der Startseite holen.
- **Favoriten** – im Reiter „Läuft“ das Cover lange drücken.
- **Songtext** – im Reiter „Läuft“ das Cover kurz antippen.

## 5. Sicherheit
- **Gastgeber-PIN** in der Jukebox unter ⚙ → Gastgeber-PIN festlegen: Danach sind Jukebox, Einstellungen und Vollzugriff auf Music Assistant nur nach PIN erreichbar (jedes Gerät einmal, bleibt angemeldet). Gäste-Seite und TV-Anzeige bleiben frei. Auf der Gäste-Seite: Logo lange drücken → PIN → Jukebox. Ohne PIN kann jeder im WLAN die Jukebox öffnen.
- Auf Home Assistant haben die Seiten **keinen allgemeinen Zugriff** – nur die Schalter, die du unter ⚙ → Schalter selbst ausgewählt hast, und nur aus der Jukebox (Gastgeber). Gäste-Seite und TV-Anzeige können nichts schalten.
- Port 8099 **nicht** im Router ins Internet freigeben.

## 6. Probleme
| Problem | Lösung |
|---|---|
| „Music Assistant ist noch nicht eingerichtet“ | Jukebox in der Seitenleiste öffnen und der Einrichtung folgen |
| TV zeigt keinen QR-Code bzw. Gäste kommen nicht rein | Jukebox ⚙ → Party-Plugin installieren bzw. einschalten |
| Handy öffnet den QR-Code nicht | TV-Seite über die IP-Adresse statt `homeassistant.local` öffnen |
| Falscher Lautsprecher | **Party-Lautsprecher** unter ⚙ → Einrichtung setzen bzw. in der Jukebox oben wechseln |
| Songtext läuft zu früh/zu spät | Jukebox ⚙ → **Songtext-Versatz** anpassen (+ = Text früher) |
| TV ruckelt | Jukebox ⚙ → Darstellung **Spar-Modus** |
| TV zu hell im dunklen Raum | Jukebox ⚙ → TV-Helligkeit **Gedimmt** oder **Nacht** (zum Testen: `tv.html?dim=night`) |
| Song wird trotz 👎 nicht übersprungen | Schalter **Abstimmung überspringt Songs** unter ⚙ → Party prüfen; nötig ist die Mehrheit der Gäste (mindestens 2) |

Logs: Reiter **Protokoll** des Add-ons.

## Mehrere Musik-Konten (Profile)

Hat Music Assistant mehrere Benutzer (Einstellungen → Benutzerverwaltung), zeigt die Jukebox unter **Suche** oben „Musik von …“.
Jedes Gerät merkt sich sein Profil. Suche, Playlists, Lieblingssongs und Abspielen laufen dann nur über die Musikquellen,
die in Music Assistant für diesen Benutzer freigegeben sind – z. B. ein zweites Spotify-Konto als eigene Musikquelle.

## Sprachbefehle (noch in Entwicklung)

Unter **⚙ → Einrichtung → Sprachbefehle einrichten** trägst du Lautsprecher und Personen ein. Danach sprichst du über Assist oder Alexa, z. B. „Spiele die neueste Folge von … für Max“.
Jeder behält seine eigene Hörstelle. Beispielsätze, Einrichtung und Hilfe: [Anleitung Sprachbefehle](sprachbefehle.de.md).

## TV-Ton anzeigen (optional)

Spielt eine Soundbar (z. B. Sonos Beam) den Ton vom Fernseher, kann die Jukebox statt „TV Audio“ zeigen, was läuft:
- **TV-Ton – Cast-Player:** Cast-Player des TV-Geräts (z. B. einer TV-Box). Liefert Sender und Sendung bzw. App und Titel.
- **TV-Ton – weitere Player:** z. B. Android-TV- oder Fire-TV-Player, mit Komma getrennt – für den App-Namen.
- **Senderlogos (optional):** eine JS-Datei unter /local mit `{"sendername": "datei.png"}` und der Ordner der Logos.
- **Laufzeit, Restzeit, Bild, Play/Pause, Spulen:** TV-App auf der TV-Box installieren und einmalig per ADB freigeben:
  `adb shell cmd notification allow_listener de.partyjukebox.tv/de.partyjukebox.tv.MediaListener`
  Play/Pause geht an den ersten Player unter „TV-Ton – weitere Player“.
- Umschalten Musik ↔ TV: im Player unter der Lautstärke, bei „Gruppe“ oder „Ton“.

## DMX-Licht: Ereignisse und Sensoren in Home Assistant

**Ohne DMX/WLED:** Farb-Lampen aus Home Assistant (Shelly RGBW, Govee, Hue …) steuert das Add-on auch direkt – Option „Lampen aus Home Assistant – Liste“ (`ha_lights`), z. B. `light.stehleuchte, light.sofa`. Farbe wechselt im Takt, Helligkeit folgt der Lautstärke; der Zustand vorher wird wiederhergestellt. Kein Blitzen auf jeden Schlag (WLAN/Cloud-Lampen vertragen nur wenige Befehle pro Sekunde).

Läuft DMX-Licht (eingerichtet unter ⚙ → Party → „Lampen einstellen“ → Weitere Licht-Geräte), meldet das Add-on seine Musik-Analyse an Home Assistant. So ziehen Lampen ohne DMX/WLED (Hue, Zigbee, Govee, Loxone …) per Automation mit. Nichts einzurichten – es braucht nur den Supervisor-Zugang, den das Add-on ohnehin hat.

**Ereignisse** (Auslöser „Ereignis“ in einer Automation):

| Ereignis | Wann | Daten |
|---|---|---|
| `party_jukebox_drop` | bei jedem Drop – im selben Moment wie Strobe und Drop-Geräte, auch beim Drop-Test (Licht-Menü → „Strobe testen“) | `confidence` (0–1, länger Aufbau und größerer Bass-Sprung = sicherer), `build_seconds`, `bass_before`, `bass_after`, `player`, `manual` (true = von Hand) |
| `party_jukebox_color` | bei einem Farbwechsel, höchstens 1× pro Sekunde | `rgb_color`, `hs_color`, `hex`, `beat_count` |

**Sensoren** (werden nur bei Änderung gesendet; nach einem Neustart von Home Assistant erst wieder beim nächsten Wert):

- `sensor.party_jukebox_farbe` – aktuelle Farbe als Hex, Attribute `rgb_color`, `hs_color`, `beat_count`
- `sensor.party_jukebox_energie` – 0–100 %, über ca. 1 s geglättet, höchstens 2× pro Sekunde
- `sensor.party_jukebox_bpm` – Tempo; `unknown`, solange Music Assistant kein Takt-Raster liefert
- `binary_sensor.party_jukebox_licht_aktiv` – an, solange das Add-on DMX sendet (Musik läuft oder Drop läuft)

Tipp: Energie und Farbe ändern sich laufend. Damit die Datenbank nicht wächst, beide im `recorder` ausschließen.

Beispiel – Lampe übernimmt die Spot-Farbe:

```yaml
triggers:
  - trigger: event
    event_type: party_jukebox_color
actions:
  - action: light.turn_on
    target:
      entity_id: light.bar_stripe
    data:
      rgb_color: "{{ trigger.event.data.rgb_color }}"
      transition: 0.3
```
