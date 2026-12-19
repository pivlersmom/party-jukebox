# 🎉 JUKEIT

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
- In der Android-App: Player in der Benachrichtigung und auf dem Sperrbildschirm, Lautstärketasten regeln die Musik, Start-Sound, **Update direkt aus der App**

| Suche | Album geöffnet | Warteschlange |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-suche.jpg" width="240"> | <img src="docs/screenshots/jukebox-album.jpg" width="240"> | <img src="docs/screenshots/jukebox-warteschlange.jpg" width="240"> |

### 🥳 Party-Seite (für Gäste)
Gäste scannen den QR-Code auf dem Fernseher und können:
- Songs wünschen (mit Widmung „für …“), sich vordrängeln
- über den laufenden Song abstimmen (👎-Mehrheit überspringt)
- Getränke-Nachschub bestellen – auf Wunsch kommt eine Nachricht aufs Handy

### 📺 TV-Anzeige
Aktueller Song mit Songtext (zeitgenau), Warteschlange, „Als Nächstes“, QR-Code, neue Gäste, Getränke-Ranking und Nachschub-Hinweise.

### 🔈 TV-Ton (Soundbar mit TV-Eingang, z. B. Sonos Beam)
- In der **Lautsprecher-Liste** hat jede Box mit TV-Eingang einen Umschalter **♪ Music / 📺 TV**
- Die Jukebox erkennt den TV-Ton auch, wenn die Soundbar von selbst umschaltet (sie fragt die Sonos direkt)
- Im Player stehen dann Sender bzw. App, Sendung und Bild statt eines Songs; Musik-Knöpfe werden ausgeblendet
- **Mit der TV-App auf der TV-Box** (Android TV / Google TV): Bild der Sendung, Laufzeit und **Restzeit**, **Play/Pause** und **Spulen** am Balken. Dafür braucht die TV-App einmalig den Zugriff auf Mediensitzungen – per ADB:
  `adb shell cmd notification allow_listener de.partyjukebox.tv/de.partyjukebox.tv.MediaListener`
  Für Play/Pause die Box unter `tv_box_entities` eintragen (siehe Optionen).

### ⚙️ Einstellungen direkt in der Jukebox
Zahnrad oben links – in Reitern **Persönlich · Party · TV & Räume · Info**:
- **Lichteffekte** an/aus (eigene HA-Skripte bei Wunsch, Vordrängeln, Nachschub – [Vorlagen](lichteffekte/))
- **Abstimmung** an/aus, **Gast-Limits** (Wünsche und Vordrängeln pro Gast, Nachfüllzeit)
- **TV-Anzeige**: Songtext-Versatz, volle Optik oder Spar-Modus für langsame Geräte
- **Räume · Auto-Beitritt**: Lautsprecher + Bewegungsmelder je Raum – wer den Raum betritt, hört die laufende Musik mit, ohne Bewegung trennt sich die Box wieder. Sperre per Schloss (mit Restzeit), optional über einen eigenen HA-Schalter (z. B. für Alexa)
- **Party-Plugin** von Music Assistant installieren, ein- und ausschalten
- **Push bei neuen Podcast-Folgen** (pro Person): sobald **Android Auto oder CarPlay** aktiv wird, prüft das Add-on einmal die ♥-Podcasts – bei einer neuen, ungehörten Folge kommt eine Benachrichtigung über die Home-Assistant-App (Handy, Uhr, Autodisplay) mit Cover und Knopf **„Jetzt abspielen“**. Auslöser ist ein Sensor der HA-App: *Android Auto* (Android), *Bluetooth-Verbindung* mit Suchtext (z. B. Autoname) oder *Audio-Ausgabe* = „CarPlay“ (iPhone)
- **Startseite pro Person**: Reihenfolge der Reihen (Zuletzt gespielt, Favoriten, Empfehlungen, Meine Playlists, Neue Podcast-Folgen) mit ▲▼ festlegen, einzelne Reihen ausblenden
- **Schalter**: eigene Home-Assistant-Schalter direkt in der Jukebox schalten (z. B. „Musik beim Heimkommen“). Unter „Schalter auswählen“ stehen zuerst deine **Helfer** (`input_boolean`) – die legst du in HA unter *Einstellungen → Geräte & Dienste → Helfer → Schalter* an und nutzt sie in deinen Automationen als Bedingung. Über das **Suchfeld** findest du auch alle anderen Schalter (`switch.*`). Es erscheinen nur die Schalter, die du auswählst – ohne Auswahl bleibt der Bereich leer.

| Einstellungen (Reiter) | Räume · Auto-Beitritt |
|:---:|:---:|
| <img src="docs/screenshots/jukebox-einstellungen.jpg" width="260"> | <img src="docs/screenshots/jukebox-raeume.jpg" width="260"> |

---

## Voraussetzungen

- Home Assistant OS oder Supervised (Add-ons müssen möglich sein)
- [Music Assistant](https://www.music-assistant.io/) ab 2.x als Add-on
- Lautsprecher, die in Music Assistant eingebunden sind (Sonos, AirPlay, Chromecast …)

## Installation

1. In Home Assistant: **Einstellungen → Add-ons → Add-on Store → ⋮ → Repositories**
2. URL hinzufügen: `https://github.com/pivlersmom/party-jukebox`
3. **JUKEIT** installieren
4. Add-on starten → **Web-UI öffnen** (oder im Heimnetz `http://<HA-IP>:8099`)
5. Der Einrichtung folgen: drei Schritte, der Token aus Music Assistant wird sofort geprüft, kein Neustart nötig
6. In der Jukebox ⚙ → **Party-Plugin → Installieren** (für QR-Code und Gäste-Anmeldung)

<p align="center"><img src="docs/screenshots/start.jpg" width="260" alt="Startseite"></p>

## Zusatz-Add-on: JUKEIT Klang-Analyse (freiwillig)

Im selben Repository liegt ein zweites, kleines Add-on. Es holt die Feindaten der Klang-Analyse (einzelne Schläge,
Gesangs-Kurve, Bass-Kurve) aus Music Assistant, damit Licht und Übergänge noch genauer arbeiten.

**Es braucht Docker-Zugriff** (Schutzmodus aus) und wird von Home Assistant deshalb als unsicher eingestuft.
Ob du das möchtest, entscheidest du selbst – bitte vorher die [Dokumentation](jukeit_analyse/DOCS.md) lesen.
JUKEIT funktioniert vollständig ohne dieses Add-on und bleibt selbst geschützt.

## Was braucht Home Assistant, was nicht?

Suchen, Warteschlange, Party-Seite, TV-Anzeige, Abstimmung, Gastgeber-PIN und Licht im Takt für Govee, WLED, DMX und
Hue laufen allein mit Music Assistant. Benachrichtigungen, Lichteffekte per Skript, Schalter, Räume, Personen,
TV-Ton-Anzeige und der Zugriff von unterwegs brauchen Geräte, Dienste oder Skripte in Home Assistant.
Die genaue Tabelle steht in der [Anleitung](party_jukebox/DOCS.md).

## Optionen (Add-on-Konfiguration)

| Option | Bedeutung |
|---|---|
| `ma_url` | Leer lassen = Music-Assistant-Add-on wird automatisch gefunden |
| `ma_token` | Token aus Music Assistant. Leer lassen = wird bei der Einrichtung abgefragt |
| `party_name` | Titel auf TV und Party-Seite |
| `party_player` | MA-Player für die Party (leer = der gerade spielende) |
| `notify_service` | z. B. `notify.mobile_app_mein_iphone` – Nachschub-Bestellungen aufs Handy/die Uhr, Android und iPhone; mehrere mit Komma trennen (leer = aus) |
| `script_party_on` / `script_party_off` | Optionale HA-Skripte beim Ein- und Ausschalten des Party-Plugins – Vorlagen im Ordner [`vorlagen`](vorlagen/) |
| `tv_start_entity` / `tv_power_entity` | Optional: TV-Box, auf der beim Einschalten des Party-Plugins die TV-App startet, und der Fernseher, der dafür an sein muss |
| `script_wish` / `script_boost` / `script_drink` | Optionale HA-Skripte, z. B. Lichteffekte – fertige Vorlagen im Ordner [`lichteffekte`](lichteffekte/) |
| `skip_votes` | Song überspringen, wenn die Mehrheit der Gäste 👎 stimmt |
| `drinks` | Getränkeliste, je Zeile `Name|Emoji|Satz` (z. B. `Bier|🍺|ein Bier`) |
| `tv_cast_entity` | Optional: Cast-Player der TV-Box – liefert Sender und Sendung für den TV-Ton |
| `tv_box_entities` | Optional: weitere Player der TV-Box (Android TV, Fire TV …), mit Komma getrennt – App-Name; der erste wird für Play/Pause im TV-Modus genutzt |
| `tv_logo_index` / `tv_logo_dir` | Optional: Senderlogos unter `/local` (JS-Datei `{"sendername": "datei.png"}` und Ordner der Logos) |
| `app_update_repo` / `app_update_token` | Optional: eigene App-Builds aus einem GitHub-Repo anbieten (Token nur bei privatem Repo). Leer lassen = Apps aus diesem Add-on |
| `app_update_package` | Optional: App-Kennung (z. B. `de.partyjukebox.player`). Bei neuer App-Version kommt eine Benachrichtigung über die HA-App (Handys aus dem Podcast-Push); Antippen öffnet die App |
| `dmx_host` | Optional: Adresse eines Art-Net-Knotens (z. B. ESP32 mit [LuxDMX](https://github.com/tombueng/LuxDMX)). Dann läuft ein DMX-Licht im Takt der Musik – die Beat-Daten kommen direkt aus Music Assistant, ohne Mikrofon. Leer = aus |
| `dmx_universe` | Art-Net-Universum (Standard 0) |
| `dmx_channels` | Kanäle der Lampe, z. B. `dimmer=1,r=2,g=3,b=4,w=5`; feste Werte als `6=255` |
| `dmx_player` | Lautsprecher (Name oder ID), dem das Licht folgt (leer = Party-Player) |
| `dmx_effect` | `beat` (Puls auf jeden Schlag), `smooth` (folgt der Lautstärke) oder `color` (nur Farbwechsel) |
| `dmx_delay_ms` | Feinabgleich: positiv = Licht später, negativ = früher |
| `dmx_fixtures` | Mehrere Geräte, je Zeile `Name \| Art \| Kanäle \| Dauer`. Arten: `beat`/`smooth`/`color` (Licht), `drop` (nur beim Drop, z. B. Nebel), `music` (nur bei Musik, z. B. Laser). Beispiel: `Spot \| beat \| dimmer=1,r=2,g=3,b=4,strobe=5` |
| `dmx_drop_build`, `dmx_drop_sensitivity`, `dmx_drop_seconds`, `dmx_drop_cooldown`, `dmx_strobe_value` | Drop-Erkennung nachstellen (Aufbau-Dauer, Empfindlichkeit 1–10, Dauer, Pause, Strobe-Wert). Bei jedem Drop feuert das Ereignis `party_jukebox_drop` in Home Assistant |
| `light_switch` | Eigene HA-Entität als Ein/Aus-Schalter fürs Licht (leer = Helfer wird automatisch angelegt) |
| `wled_host` | Optional: IP-Adresse(n) von WLED-Geräten (Komma-getrennt). WLEDs Musik-Effekte bekommen ihre Daten dann aus Music Assistant statt von einem Mikrofon (WLED: Usermods → AudioReactive → Sync „Receive“). Leer = aus |
| `wled_port` | Port aus WLEDs Sync-Einstellung (Standard 11988) |
| `wled_player` | Lautsprecher (Name oder ID), dem das Licht folgt (leer = Party-Player) |
| `wled_gain_db` | Empfindlichkeit, Standard 6 |
| `wled_delay_ms` | Feinabgleich: positiv = Licht später, negativ = früher |

**Andere Lampen mitziehen:** Läuft das DMX-Licht, meldet das Add-on an Home Assistant die aktuelle Farbe (`sensor.party_jukebox_farbe`, Attribut `rgb_color`), das Tempo (`sensor.party_jukebox_bpm`) und die Energie (`sensor.party_jukebox_energie`, 0–100 %). Bei jedem Farbwechsel feuert das Ereignis `party_jukebox_color`, beim Drop `party_jukebox_drop`. Beispiel-Automation: Auslöser „Ereignis `party_jukebox_color`“, Aktion `light.turn_on` mit `rgb_color: "{{ trigger.event.data.rgb_color }}"`.

**Licht ein/aus:** Ist ein DMX- oder WLED-Licht eingerichtet, erscheint in der Jukebox unter dem Titel der Knopf „Licht“. Zusätzlich legt das Add-on in Home Assistant den Helfer `input_boolean.party_jukebox_licht` an – damit lässt sich das Licht auch aus Automationen und Dashboards schalten. Aus heißt: Das Add-on sendet nichts mehr, die Lampe gehört wieder Home Assistant.

Alles Weitere (Limits, Räume, TV-Darstellung) stellst du in der Jukebox unter ⚙ ein.

## Geräte

| | iPhone / iPad | Android | Fernseher |
|---|---|---|---|
| **Jukebox** | Safari → `…:8099/jukebox.html` → Teilen → *Zum Home-Bildschirm* | Jukebox-APK (aktualisiert sich selbst) oder Chrome → *App installieren* | – |
| **Party-Seite** | QR-Code vom TV scannen | QR-Code vom TV scannen | – |
| **TV-Anzeige** | – | – | Android-TV-Box / Fire TV mit TV-APK, oder Browser auf `…:8099/tv.html` |

**Fernseher im Detail**
- **Android TV / Google TV / Fire TV** (auch Sony, Philips, TCL …): TV-App (APK) installieren – startet automatisch, bleibt an, holt sich Updates selbst. Optional meldet sie, was auf der Box läuft (siehe TV-Ton).
- **Samsung (Tizen):** eigene App im Ordner [`tizen-tv`](tizen-tv/) – Installation über den Entwicklermodus, Anleitung dort. Oder einfach den Browser.
- **LG (webOS) und alle anderen:** im Browser des Fernsehers `http://<IP>:8099/tv.html` öffnen, **OK / Enter = Vollbild**.
- Günstige Alternative für jeden Fernseher: ein Streaming-Stick (Fire TV / Google TV) am HDMI-Anschluss mit der TV-App.

Die Apps gibt es unter [Releases](https://github.com/pivlersmom/party-jukebox/releases) und direkt auf der Startseite des Add-ons.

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
