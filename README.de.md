# 🎉 JUKEIT

🇬🇧 [English version](README.md)

<sub>Früher „Party-Jukebox“. Die Adresse des Repositorys und die Kennung des Add-ons bleiben unverändert – bestehende Installationen laufen einfach weiter.</sub>

Home-Assistant-Add-on für Partys und den Alltag mit **Music Assistant**: eine Jukebox fürs Handy, eine Party-Seite für Gäste und eine Anzeige für den Fernseher – alles aus einem Add-on, ohne YAML.

<p align="center">
  <img src="docs/screenshots/tv.jpg" width="100%" alt="TV-Anzeige">
</p>

| Jukebox – Startseite | Player (aufgeklappt) | Party-Seite (Gäste) |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-start.jpg" width="260"> | <img src="docs/screenshots/jukebox-jetzt.jpg" width="260"> | <img src="docs/screenshots/party.jpg" width="260"> |

---

## Was kann es?

### 🎛️ Jukebox (für dich)
- Suchen nach Titeln, Künstlern, Alben, Playlists, Radio, Podcasts und Hörbüchern. Künstler, Alben, Playlists und Podcasts lassen sich öffnen (großes Cover) und durchklicken. Unter jedem Eintrag steht die Quelle (z. B. Tidal, Spotify, TuneIn).
- Warteschlange: Titel per Griff ≡ verschieben, entfernen, als Nächstes einreihen oder **hinten anstellen** (hinter die eigenen Wünsche, automatisch ergänzte Titel bleiben dahinter). Oben steht, aus welcher Playlist bzw. welchem Album die Musik gerade kommt. Die Warteschlange ist auch direkt aus dem Player erreichbar.
- **Sprachsuche**: 🎤 rechts im Suchfeld (auch auf der Party-Seite)
- Eine Playlist oder ein Album abspielen ersetzt die Warteschlange
- **Eigene Playlists**: neue Playlist anlegen (Suche → „＋ Neue Playlist“), Titel über das Titel-Menü oder den ＋-Knopf im Player hinzufügen, die Warteschlange als Playlist speichern, Titel wieder entfernen. Gespeichert wird beim Musikdienst des Profils (erscheint dann auch in dessen App) oder in Music Assistant.
- **Hörfortschritt** bei Podcast-Folgen und Hörbüchern („noch 12 min“, „✓ gehört“, Balken)
- Lautsprecher wählen und gruppieren; die Lautstärke regelst du für die ganze Gruppe oder für jede Box einzeln. In der Lautsprecher-Liste zeigt jede Box, auf der etwas läuft, das Cover (bzw. Sender-/App-Logo beim TV-Ton).
- **Cover antippen** → Songtext läuft mit · **Cover lange drücken** → laufender Titel zu den Favoriten (Rahmen im Farbverlauf)
- **Startseite** wie bei Spotify: Zuletzt gespielt, Favoriten (Kacheln je Art, antippen = Liste mit Suchfeld), Empfehlungen, Meine Playlists, neue Podcast-Folgen. Die Leiste unten hat Start · Suche · Warteschlange.
- **Player zum Aufklappen**: Mini-Leiste antippen → großes Cover mit Steuerung; ⌄, nach unten wischen oder Zurück klappt ihn zu
- **Favorit speichern**: ♥ oben rechts bei Playlist/Album/Künstler oder Cover lange drücken
- **Ab hier abspielen**: in einer Playlist (z. B. mit allen Hörspiel-Folgen) per Suchfeld die Folge finden, antippen → „Playlist ab hier“ – der Rest der Liste folgt
- Ein Podcast zeigt seine Folgen (neueste zuerst, mit Datum und „gehört“)
- **Mehrere Personen**: oben auf der Startseite die Person wählen – Favoriten, Zuletzt gespielt, Empfehlungen und Playlists gehören dann zu ihr (eigene Musikquellen in Music Assistant)
- Teilnehmer-Laufband: wer gerade auf der Party ist
- **Liste leeren**: schwebender Knopf in der Warteschlange – kommende Titel oder alles entfernen
- **Tempo und Tonart** an jedem Titel, zu dem Music Assistant eine Analyse hat – in Warteschlange, Suche, Alben und Playlists, z. B. „124 · 8A“ (Camelot-Schreibweise wie in DJ-Programmen, jede Tonart in eigener Farbe). Titel, die zum laufenden passen (Tonart passt, höchstens 4 BPM Abstand), sind in der Warteschlange grün markiert und lassen sich mit einem Tipp als Nächstes einreihen
- **Übergangs-Automatik** (je Lautsprecher einschaltbar): wählt für jeden Titelwechsel die passende Blende – im Takt gemischt, wenn Tempo und Taktschläge beider Titel bekannt sind, sonst normal; kurz, wenn der neue Titel sofort mit Gesang beginnt. Braucht das Zusatz-Add-on „Klang-Analyse“
- **Hierher ziehen**: Läuft auf einem anderen Lautsprecher Musik, bietet die Jukebox an, sie auf den gewählten Lautsprecher zu holen
- **Mitsteuern**: Als Gastgeber lädst du andere ein (Link per WhatsApp, Telegram, Signal oder QR-Code) und bestätigst jede Anfrage; Mitsteuernde dürfen Play/Stopp, vor/zurück, Lautstärke und Titel einreihen, aber nicht an die Einstellungen
- **Licht im Takt je Lautsprecher** ein- und ausschaltbar; kennt Music Assistant den Takt eines Titels noch nicht, schätzt JUKEIT ihn aus dem Bass
- In der Android-App: Player in der Benachrichtigung und auf dem Sperrbildschirm, Lautstärketasten regeln die Musik, Start-Sound, **Update direkt aus der App**

| Suche | Album geöffnet | Warteschlange |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-suche.jpg" width="240"> | <img src="docs/screenshots/jukebox-album.jpg" width="240"> | <img src="docs/screenshots/jukebox-warteschlange.jpg" width="240"> |

### 🎙️ Sprachbefehle – noch in Entwicklung

- Unter ⚙️ → *Einrichtung* → *Sprachbefehle einrichten* wählst du deine Lautsprecher, beschreibst sie kurz („Küche, unten“) und ordnest sie einer Person zu
- JUKEIT versteht Sätze wie „Spiele die neueste Folge von … für Max“ oder „Spiele meinen Podcast weiter“ (deutsch und englisch) und startet **im Namen dieser Person** – so können zwei Kinder denselben Podcast an verschiedenen Stellen hören
- Auf Wunsch je Lautsprecher: nur Podcasts und Hörbücher, höchste Lautstärke beim Start
- **Sprechen über Assist (Home Assistant):** die [Vorlage](blueprints/automation/jukeit/sprachbefehle.yaml) mit dem Knopf auf dieser Seite importieren. Der Raum, in dem du sprichst, wird mitgegeben: „Setze … fort“ in der Küche spielt in der Küche
- **Sprechen mit Alexa** („Alexa, öffne meine Jukebox“ – „Spiele …“): mit einem eigenen Skill und der kleinen Home-Assistant-Erweiterung [JUKEIT Alexa](https://github.com/pivlersmom/jukeit-alexa). Die Seite führt durch die Einrichtung
- **Musik steuern:** lauter, nächstes Lied, „Was läuft?“, Räume dazunehmen, Musik mitnehmen
- **Raum-Erkennung (freiwillig):** Beim Sprechen übers Handy nimmt JUKEIT den Lautsprecher in deinem Raum. Benötigt [ESPresense](https://espresense.com) (Bluetooth-Empfänger in den Räumen) und je Person einen Raum-Sensor in Home Assistant; jederzeit abschaltbar
- **Der Echo soll selbst spielen?** Auch das geht, über ein fremdes Add-on
- Zum Ausprobieren kannst du Sätze auch auf der Seite eintippen
- 📖 **[Ausführliche Anleitung](docs/sprachbefehle.de.md)** mit Beispielsätzen, Vergleich Assist/Alexa/Google und Hilfe bei Problemen

### 🥳 Party-Seite (für Gäste)
Gäste scannen den QR-Code auf dem Fernseher und können:
- Songs wünschen (mit Widmung „für …“), sich vordrängeln
- über den laufenden Song abstimmen (👎-Mehrheit überspringt)
- Getränke-Nachschub bestellen – auf Wunsch kommt eine Nachricht aufs Handy

### 📺 TV-Anzeige
Aktueller Song mit Songtext (zeitgenau), Warteschlange, „Als Nächstes“, QR-Code, neue Gäste, Getränke-Ranking und Nachschub-Hinweise.

### 💡 Licht im Takt – ohne Mikrofon

https://github.com/user-attachments/assets/4ff5819b-14bc-4ed9-925a-21361b57ccb3

| Lampen einstellen: Effekt, Farbe und Stärke je Lampe |
|:---:|
| <img src="docs/screenshots/licht.jpg" width="300"> |

Die Lampen hören nicht in den Raum. JUKEIT bekommt die Musikdaten direkt von Music Assistant (denselben Strom wie die Lautsprecher) und schickt das Bild übers Heimnetz an die Lampen – ohne Cloud, ohne Mikrofon, ohne Zusatzgerät. Darum passt das Licht auch bei leiser Musik und wenn sich Leute unterhalten.

- **Govee mit Segmenten in Echtzeit:** Stehleuchten, Streifen und Wandflächen zeigen jedes Segment einzeln, viele Male pro Sekunde. Dafür nutzt JUKEIT Govees Echtzeit-Modus im Heimnetz (der für PC-Sync gedacht ist); der übliche Weg über die Govee-Cloud lässt nur wenige Befehle pro Minute zu. Nötig ist nur: „LAN-Steuerung“ in der Govee-App einschalten.
- **Philips Hue** über einen Entertainment-Bereich der Hue Bridge – so schnell wie mit einer Hue Sync Box, aber ohne sie
- **WLED** – entweder rechnet JUKEIT die Effekte selbst, oder es füttert WLEDs eigene Musik-Effekte („Audio Sync“) anstelle eines Mikrofons
- **DMX** über Art-Net – Spots, Discokugel, Nebelmaschine auf den Drop
- **Jede Farb-Lampe aus Home Assistant** (Shelly, Zigbee …) folgt langsamer mit Farbe und Helligkeit
- **Effekte je Lampe:** Puls, Welle, Spektrum, Balken, Ampel – dazu ein eigener Effekt für Stellen ohne Bass
- **Strobe im Aufbau:** Kennt Music Assistant die Wellenform eines Titels, blitzen die Lampen, während sich der Titel aufbaut, und hören genau auf dem Einsatz auf
- **Licht-Profil nach Musikrichtung** (Elektro, Party, Pop, Rock, Hip-Hop, Ruhig) – es bestimmt Farben, wie oft sie wechseln und wie stark es blitzt
- **Räume:** Jede Lampe folgt dem Lautsprecher, den du wählst; Lampen am selben Lautsprecher wechseln die Farbe gemeinsam
- **Lounge-Modus** für den Anfang des Abends: weich, nie dunkel, kein Strobe, sanftes Schwellen auf den Beat (nur bei Elektro und Dance) und sechs bis sieben Farben je Musikstimmung, die ineinander fließen
- **Musikrichtung in Player und Warteschlange:** Unter dem Interpreten stehen die Richtung und das gewählte Licht-Profil. Antippen ändert das Profil für diesen Titel, JUKEIT merkt es sich
- **Helligkeit folgt der Wellenform:** ruhige Stellen gedimmt, laute hell – in Party kräftig, in Lounge sanft; Strobe immer mit voller Kraft
- Danach leuchtet jede Lampe wieder so wie vorher

Eingestellt wird alles auf einer Seite: **⚙ → Party → Lampen einstellen**, mit Testmuster und Feinabgleich je Lampe.

> 🚧 **Noch in Entwicklung.** Das Licht wird mit den Lampen gebaut und getestet, die ich selbst habe (Govee-Stehleuchte, Streifen und Flächen, Hue, ein DMX-Spot). Andere Modelle brauchen vielleicht eine andere Paket-Form oder gehen noch nicht. Bleibt eine Lampe dunkel oder leuchtet nur zum Teil, bitte [ein Issue öffnen](https://github.com/pivlersmom/party-jukebox/issues/new) und das Modell nennen – so wird es besser.

### 🔈 TV-Ton (Soundbar mit TV-Eingang, z. B. Sonos Beam)
- Im **Player unter der Lautstärke** haben Boxen mit TV-Eingang einen Umschalter **Musik / Fernseher**; daneben sitzt das **Licht-Menü** mit Party/Lounge und einem Schalter je Lampe
- Die Jukebox erkennt den TV-Ton auch, wenn die Soundbar von selbst umschaltet (sie fragt die Sonos direkt)
- Im Player stehen dann Sender bzw. App, Sendung und Bild statt eines Songs; Musik-Knöpfe werden ausgeblendet
- **Mit der TV-App auf der TV-Box** (Android TV / Google TV): Bild der Sendung, Laufzeit und **Restzeit**, **Play/Pause** und **Spulen** am Balken. Dafür braucht die TV-App einmalig den Zugriff auf Mediensitzungen – per ADB:
  `adb shell cmd notification allow_listener de.partyjukebox.tv/de.partyjukebox.tv.MediaListener`
  Für Play/Pause die Box unter `tv_box_entities` eintragen (siehe Optionen).

### ⚙️ Einstellungen direkt in der Jukebox
Zahnrad oben links – in Reitern **Persönlich · Klang · Party · Einrichtung · TV & Räume · Info**:
- **Lichteffekte** an/aus (eigene HA-Skripte bei Wunsch, Vordrängeln, Nachschub – [Blueprints](blueprints/))
- **Abstimmung** an/aus, **Gast-Limits** (Wünsche und Vordrängeln pro Gast, Nachfüllzeit)
- **TV-Anzeige**: Songtext-Versatz, volle Optik oder Spar-Modus für langsame Geräte
- **Räume · Auto-Beitritt**: Lautsprecher + Bewegungsmelder je Raum – wer den Raum betritt, hört die laufende Musik mit, ohne Bewegung trennt sich die Box wieder. Sperre per Schloss (mit Restzeit), optional über einen eigenen HA-Schalter (z. B. für Alexa)
- **Party-Plugin** von Music Assistant installieren, ein- und ausschalten
- **Push bei neuen Podcast-Folgen** (pro Person): sobald **Android Auto oder CarPlay** aktiv wird, prüft das Add-on einmal die ♥-Podcasts – bei einer neuen, ungehörten Folge kommt eine Benachrichtigung über die Home-Assistant-App (Handy, Uhr, Autodisplay) mit Cover und Knopf **„Jetzt abspielen“**. Auslöser ist ein Sensor der HA-App: *Android Auto* (Android), *Bluetooth-Verbindung* mit Suchtext (z. B. Autoname) oder *Audio-Ausgabe* = „CarPlay“ (iPhone)
- **Startseite pro Person**: Reihenfolge der Reihen (Zuletzt gespielt, Favoriten, Empfehlungen, Meine Playlists, Neue Podcast-Folgen) mit ▲▼ festlegen, einzelne Reihen ausblenden
- **Schalter**: eigene Home-Assistant-Schalter direkt in der Jukebox schalten (z. B. „Musik beim Heimkommen“). Unter „Schalter auswählen“ stehen zuerst deine **Helfer** (`input_boolean`) – die legst du in HA unter *Einstellungen → Geräte & Dienste → Helfer → Schalter* an und nutzt sie in deinen Automationen als Bedingung. Über das **Suchfeld** findest du auch alle anderen Schalter (`switch.*`). Es erscheinen nur die Schalter, die du auswählst – ohne Auswahl bleibt der Bereich leer.

| Einstellungen (Reiter) | Party-Einstellungen | Lautsprecher und Gruppen |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-einstellungen.jpg" width="240"> | <img src="docs/screenshots/jukebox-party.jpg" width="240"> | <img src="docs/screenshots/jukebox-lautsprecher.jpg" width="240"> |

---

## Voraussetzungen

- Home Assistant OS oder Supervised (Add-ons müssen möglich sein)
- [Music Assistant](https://www.music-assistant.io/) ab 2.x als Add-on. Fragt es bei der Ersteinrichtung „Wie möchtest du Music Assistant nutzen?“, wähle **„Das volle Music Assistant-Erlebnis“** – JUKEIT braucht die Musikdienste und die Bibliothek in Music Assistant
- Lautsprecher, die in Music Assistant eingebunden sind (Sonos, AirPlay, Chromecast …)

## Installation

**Schneller Weg:** Dieser Knopf öffnet die JUKEIT-Seite in deinem eigenen Home Assistant. Bestätigen, dass das Repository hinzugefügt werden darf, dann bei Schritt 3 weitermachen. (Ab Home Assistant 2026.2.)

[![JUKEIT in deinem Home Assistant öffnen](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=924d7a47_party_jukebox&repository_url=https%3A%2F%2Fgithub.com%2Fpivlersmom%2Fparty-jukebox)

**Von Hand:**

1. In Home Assistant: **Einstellungen → Apps → App installieren → ⋮ → Repositories** (in älteren Fassungen heißt es „Add-ons → Add-on Store“)
2. URL hinzufügen: `https://github.com/pivlersmom/party-jukebox`
3. **JUKEIT** installieren
4. Starten → **Benutzeroberfläche öffnen** (oder im Heimnetz `http://<HA-IP>:8099`). Tipp: auf derselben Seite **„In Seitenleiste anzeigen“** und **„Watchdog“** einschalten – dann ist JUKEIT immer einen Klick entfernt und startet nach einem Absturz von selbst neu. Ein Assistent führt in vier Schritten durch die Einrichtung: Er findet Music Assistant auf demselben Home Assistant von selbst, fragt nach einem Token, dem Lautsprecher und einer Gastgeber-PIN
5. Der Einrichtung folgen: Der Token aus Music Assistant wird sofort geprüft, ein Neustart ist nicht nötig
6. In der Jukebox ⚙ → **Party-Plugin → Installieren** (für QR-Code und Gäste-Anmeldung)

<p align="center"><img src="docs/screenshots/start.jpg" width="260" alt="Startseite"></p>

## Zusatz-Add-on: JUKEIT Klang-Analyse (freiwillig)

Im selben Repository liegt ein zweites, kleines Add-on. Es holt die Feindaten der Klang-Analyse (einzelne Schläge,
Gesangs-Kurve, Bass-Kurve) aus Music Assistant, damit Licht und Übergänge noch genauer arbeiten.

**Es braucht Docker-Zugriff** (Schutzmodus aus) und wird von Home Assistant deshalb als unsicher eingestuft.
Ob du das möchtest, entscheidest du selbst – bitte vorher die [Dokumentation](docs/klang-analyse.de.md) lesen.
JUKEIT funktioniert vollständig ohne dieses Add-on und bleibt selbst geschützt.

## Was braucht Home Assistant, was nicht?

Suchen, Warteschlange, Party-Seite, TV-Anzeige, Abstimmung, Gastgeber-PIN und Licht im Takt für Govee, WLED, DMX und
Hue laufen allein mit Music Assistant. Benachrichtigungen, Lichteffekte per Skript, Schalter, Räume, Personen,
TV-Ton-Anzeige und der Zugriff von unterwegs brauchen Geräte, Dienste oder Skripte in Home Assistant.
Die genaue Tabelle steht in der [Anleitung](docs/DOCS.de.md).

## Einstellungen

Eingestellt wird in der Jukebox, nicht mehr in der Add-on-Konfiguration:

| Wo | Was |
|---|---|
| **⚙ → Einrichtung** | Party-Lautsprecher, Benachrichtigungen aufs Handy, Getränke, „Party an → TV-App starten“, Skripte aus Home Assistant (fertige Blueprints in [`blueprints`](blueprints/), in der Jukebox über „Vorlage ↗“) |
| **⚙ → Party** | Party-Plugin, Party-Name, Limits, Abstimmung, Mitsteuern, Gastgeber-PIN |
| **⚙ → Party → Lampen einstellen** | Alle Lampen (Govee, WLED, Hue) und unter „Weitere Licht-Geräte“ DMX (Art-Net, z. B. ESP32 mit [LuxDMX](https://github.com/tombueng/LuxDMX)), WLED mit eigenem Audio Sync, Lampen aus Home Assistant, Hauptschalter, Licht-Profil, Strobe |
| **⚙ → TV & Räume** | TV-Darstellung, Räume, Schalter |

Wer von einer älteren Fassung kommt: Die bisherigen Werte aus der Add-on-Konfiguration werden beim Update automatisch übernommen.

In der **Add-on-Konfiguration** bleiben nur noch:

| Option | Bedeutung |
|---|---|
| `ma_url` / `ma_token` | Notausgang: Adresse und Token von Music Assistant. Leer lassen = wird automatisch gefunden bzw. bei der Einrichtung abgefragt |
| `tv_cast_entity` | Optional: Cast-Player der TV-Box – liefert Sender und Sendung für den TV-Ton |
| `tv_box_entities` | Optional: weitere Player der TV-Box (Android TV, Fire TV …), mit Komma getrennt |
| `tv_logo_index` / `tv_logo_dir` | Optional: Senderlogos unter `/local` |
| `app_update_repo` / `app_update_token` / `app_update_package` | Optional: eigene App-Builds aus einem GitHub-Repo anbieten |
| `viz_probe` | Diagnose |

**Andere Lampen mitziehen:** Läuft das DMX-Licht, meldet das Add-on an Home Assistant die aktuelle Farbe (`sensor.party_jukebox_farbe`, Attribut `rgb_color`), das Tempo (`sensor.party_jukebox_bpm`) und die Energie (`sensor.party_jukebox_energie`, 0–100 %). Bei jedem Farbwechsel feuert das Ereignis `party_jukebox_color`, beim Drop `party_jukebox_drop`. Beispiel-Automation: Auslöser „Ereignis `party_jukebox_color`“, Aktion `light.turn_on` mit `rgb_color: "{{ trigger.event.data.rgb_color }}"`.

**Licht springt nicht an?** Die Lampen hängen sich in Music Assistant über den AirPlay-Weg an einen Sonos-Lautsprecher. Meldet der Lautsprecher AirPlay nicht mehr (kommt nach langer Laufzeit vor), lehnt Music Assistant das Koppeln ab. Die Licht-Seite und der Licht-Knopf zeigen dann ein ⚠ mit dem Grund. Abhilfe: Lautsprecher kurz vom Strom nehmen.

**Licht ein/aus:** Ist ein DMX- oder WLED-Licht eingerichtet, erscheint in der Jukebox unter dem Titel der Knopf „Licht“. Zusätzlich legt das Add-on in Home Assistant den Helfer `input_boolean.party_jukebox_licht` an – damit lässt sich das Licht auch aus Automationen und Dashboards schalten. Aus heißt: Das Add-on sendet nichts mehr, die Lampe gehört wieder Home Assistant.

Alles Weitere (Limits, Räume, TV-Darstellung) stellst du in der Jukebox unter ⚙ ein.

## Geräte

| | iPhone / iPad | Android | Fernseher |
|---|---|---|---|
| **Jukebox** | Safari → `…:8099/jukebox.html` → Teilen → *Zum Home-Bildschirm* | Jukebox-APK (aktualisiert sich selbst) oder Chrome → *App installieren* | – |
| **Party-Seite** | QR-Code vom TV scannen | QR-Code vom TV scannen | – |
| **Player** 🚧 | – | Player-APK: Handy als Lautsprecher, Android Auto, unterwegs – **in Entwicklung**, siehe [Player-App](docs/player-app.de.md) | – |
| **TV-Anzeige** | – | – | Android-TV-Box / Fire TV mit TV-APK, oder Browser auf `…:8099/tv.html` |

**Fernseher im Detail**
- **Android TV / Google TV / Fire TV** (auch Sony, Philips, TCL …): TV-App (APK) installieren – startet automatisch, bleibt an, holt sich Updates selbst. Optional meldet sie, was auf der Box läuft (siehe TV-Ton).
- **Samsung (Tizen):** am einfachsten der Browser des Fernsehers (getestet auf einem Samsung-Beamer: Cover, Songtext, Wellenform, Ranking und QR-Code laufen). Eine eigene App liegt im Ordner [`tizen-tv`](tizen-tv/), muss aber über den Entwicklermodus installiert werden.
- **LG (webOS) und alle anderen:** im Browser des Fernsehers `http://<IP>:8099/tv.html` öffnen, **OK / Enter = Vollbild**.
- Günstige Alternative für jeden Fernseher: ein Streaming-Stick (Fire TV / Google TV) am HDMI-Anschluss mit der TV-App.

Die Apps gibt es unter [Releases](https://github.com/pivlersmom/party-jukebox/releases/latest) (dort bei „Assets“) und direkt auf der Startseite des Add-ons. `Jukester-TV` ist die Fernseh-App für das Musikquiz Jukester und nur mit dem Jukester-Add-on nützlich.

**Zwei Apps fürs Android-Handy**
- **Jukebox-App** – die Fernbedienung für zuhause und die Party. Stabil, liegt dem Add-on bei.
- **Player-App** 🚧 – macht das Handy selbst zum Lautsprecher, vor allem fürs Auto (Android Auto) und unterwegs; für die Party genauso nutzbar. **Noch in Entwicklung** und wird laufend ausgebaut. Alles dazu steht gesondert unter [docs/player-app.de.md](docs/player-app.de.md).

## Sicherheit

- Die Seiten sind im Heimnetz erreichbar (Port 8099). Port 8099 **nicht** ins Internet freigeben.
- **Drei Rollen:** Der **Gastgeber** (Gastgeber-PIN oder Aufruf über Home Assistant) darf alles, auch die Einstellungen.
  **Mitsteuerer** fragen an und werden vom Gastgeber erlaubt; sie dürfen Musik suchen und einreihen, Play/Stopp,
  vor/zurück und Lautstärke. **Gäste** nutzen Party-Seite und TV-Anzeige.
- **Ohne Gastgeber-PIN gilt jedes Gerät im WLAN als Gastgeber.** Die Einrichtung fragt deshalb nach einer PIN.
  Nach 15 falschen Versuchen in 10 Minuten pausiert die Anmeldung mit PIN für 5 Minuten.
- **Gastgeber-Schlüssel:** eine zweite, lange Kennung, mit der der Gastgeber immer hineinkommt – auch während einer
  PIN-Sperre. Er wird beim Festlegen der PIN einmal angezeigt und lässt sich unter ⚙ → Gastgeber-PIN neu erzeugen.
- **Fremde Webseiten** können JUKEIT keine Befehle schicken; angenommen werden nur Aufrufe von JUKEIT selbst,
  aus dem Heimnetz, von den Apps und über Home Assistant.
- Der Browser bekommt **keinen Zugriff auf Home Assistant**. Gäste können nichts im Haus steuern – HA nutzt nur das
  Add-on selbst (Skripte, Benachrichtigungen, Bewegungsmelder der eingetragenen Räume, die unter „Schalter“
  ausgewählten Schalter – nur für Gastgeber und Mitsteuerer).
- Gäste-Ereignisse (Wünsche, Getränke, Abstimmung) haben ein Limit je Gerät.
- Gäste in einem getrennten Gäste-WLAN erreichen die Seiten nicht.

## Unterstützen

Gefällt dir JUKEIT? Über eine freiwillige Unterstützung freue ich mich:

[![Unterstützen mit PayPal](https://img.shields.io/badge/☕_Unterstützen-PayPal-00457C?logo=paypal&logoColor=white)](https://paypal.me/stephanstiefermann)

<sub>Freiwillig und ohne Gegenleistung – JUKEIT bleibt kostenlos.</sub>

## Fair bleiben

- **Aufbau auf fremder Arbeit:** JUKEIT gäbe es nicht ohne [Home Assistant](https://www.home-assistant.io/) und
  [Music Assistant](https://www.music-assistant.io/). Danke an alle, die daran mitarbeiten. JUKEIT nutzt deren offene
  Schnittstellen, enthält aber keinen Code dieser Projekte.
- **Kein offizielles Projekt:** JUKEIT ist ein privates Hobby-Projekt und steht in keiner Verbindung zu Home Assistant,
  Music Assistant oder der Open Home Foundation.
- **Mit KI-Unterstützung entwickelt:** Ideen, Entscheidungen und das Testen im Alltag stammen von mir, der Code ist
  mit Hilfe einer KI (Claude) entstanden. Ich bin kein gelernter Programmierer.
- **Unterstütze zuerst die Basis:** Wer Geld geben möchte, sollte auch an die Projekte denken, auf denen alles aufbaut.
  Wie das geht, steht bei Music Assistant unter [„I want to help“](https://music-assistant.io/help/) und bei der
  [Open Home Foundation](https://www.openhomefoundation.org/).

## Rückmeldungen

Fehler gefunden oder eine Idee? Bitte ein [Issue](https://github.com/pivlersmom/party-jukebox/issues) anlegen, am besten mit
Bildschirmfoto und der Versionsnummer (Jukebox → ⚙ → Info). Deutsch und Englisch sind beide willkommen.

## Marken

WhatsApp, Telegram und Signal sind Marken ihrer jeweiligen Inhaber. Ihre Zeichen erscheinen in JUKEIT nur auf den
Knöpfen zum Teilen einer Einladung, unverändert aus den offiziellen Marken-Unterlagen der Anbieter. JUKEIT steht in
keiner Verbindung zu diesen Anbietern und wird von ihnen nicht unterstützt.

## Lizenz

© 2026 pivlersmom – **Alle Rechte vorbehalten.** Installation und private Nutzung sind erlaubt;
Änderungen, Weitergabe veränderter Fassungen und kommerzielle Nutzung nur mit Zustimmung.
Nutzung auf eigene Gefahr. Details: [LICENSE](LICENSE).

Verwendet den QR-Code-Generator von Kazuhiko Arase (MIT-Lizenz).

**Klänge** (`party_jukebox/www/sfx/`): `start.mp3`, `beer.mp3` und `boost.mp3` sind selbst erstellt und gehören zum Projekt.

**Logo und Symbole** sind ebenfalls selbst erstellt und gehören zum Projekt.

<sub>Screenshots mit Demo-Daten (erfundene Titel und Cover).</sub>
