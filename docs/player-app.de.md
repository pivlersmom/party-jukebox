# JUKEIT Player (Android) – in Entwicklung

🇬🇧 [English version](player-app.md)

> **Status: in Entwicklung.** Die Player-App wird laufend ausgebaut. Sie ist benutzbar, aber noch nicht fertig –
> vor allem im Auto treten noch Fehler auf. Add-on, TV-App und Jukebox-App sind davon unabhängig und stabil.

## Wofür ist sie gedacht?

Die Player-App macht das **Handy selbst zum Lautsprecher** von Music Assistant. Gedacht ist sie vor allem
**fürs Auto und für unterwegs**: dieselbe Musik, dieselben Playlists und Favoriten wie zuhause, bedient über
Android Auto oder am Handy.

Sie ist **genauso für die Party nutzbar**: Die App zeigt die normale Jukebox – suchen, Warteschlange, Lautsprecher
wählen, mitsteuern –, nur eben als App statt im Browser.

| | Jukebox-App | Player-App |
|---|---|---|
| Jukebox bedienen (Party, zuhause) | ✔ | ✔ |
| Musik auf dem Handy selbst hören | – | ✔ |
| Android Auto | – | ✔ |
| Unterwegs (über VPN oder Fernzugriff) | – | ✔ |
| Stand | stabil | in Entwicklung |

Wer nur zuhause und auf Partys die Musik steuern will, nimmt die **Jukebox-App**. Sie liegt dem Add-on bei.

## Was sie schon kann

- Handy als eigener Lautsprecher in Music Assistant
- Android Auto: Bibliothek, Playlists, Favoriten und Steuerung im Auto-Bildschirm
- Steuerung in der Benachrichtigung und auf dem Sperrbildschirm, Lautstärketasten regeln die Musik
- Unterwegs: zweite Adresse für den Fernzugriff, auf Wunsch automatisches VPN (WireGuard)
- Schalter aus Home Assistant, auch in Android Auto
- Update direkt aus der App

Dazu gehört auf der Seite des Add-ons die **Benachrichtigung bei neuen Podcast-Folgen**, sobald Android Auto
oder CarPlay aktiv wird (siehe Doku des Add-ons). Auch dieser Teil wird noch ausgebaut.

## Was noch offen ist

- **Beim Fahren** gibt es noch Fehler, besonders bei schwachem oder wechselndem Mobilfunk (Aussetzer, zu kleiner Vorrat).
- Die Podcast-Benachrichtigung und weitere Auto-Funktionen sind noch nicht fertig.
- Die App gibt es noch nicht im Play Store, nur als Datei (APK).

## Installieren

1. Unter [Releases](https://github.com/pivlersmom/party-jukebox/releases) die Datei `PartyJukeboxPlayer-….apk` auf das Handy laden und öffnen
   („Unbekannte Apps installieren“ erlauben).
2. Beim ersten Start die Adresse des Add-ons eingeben, z. B. `http://192.168.x.x:8099`, dann **Testen** und **Speichern**.
3. Optional: eine zweite Adresse für unterwegs eintragen.

## Rückmeldungen

Fehler und Wünsche zur Player-App bitte als [Issue](https://github.com/pivlersmom/party-jukebox/issues) melden und
im Titel **„Player:“** voranstellen. So bleiben sie von den Meldungen zum Add-on getrennt.
Hilfreich sind: Handy-Modell, Android-Version, ob im Auto oder zuhause, und was genau passiert ist.
