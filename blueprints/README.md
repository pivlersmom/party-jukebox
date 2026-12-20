# Blueprints für JUKEIT

Vorlagen für Skripte in Home Assistant. Ein Blueprint fragt beim Anlegen nach deinen Lampen oder deinem Fernseher
und baut daraus ein fertiges Skript – ohne Text zu bearbeiten.

| Blueprint | Läuft, wenn … | Was passiert |
|---|---|---|
| `licht_wunsch.yaml` | ein Gast einen Song wünscht | Lampen blinken 2× pink → violett → türkis |
| `licht_vordraengeln.yaml` | sich jemand vordrängelt | Lampen blinken 3× rot/orange |
| `licht_getraenk.yaml` | ein Getränk bestellt wird | Lampen blitzen 2× gelb/orange |
| `party_an.yaml` | das Party-Plugin eingeschaltet wird | Fernseher auf den Eingang der TV-Box, dazu eigene Aktionen |
| `party_aus.yaml` | das Party-Plugin ausgeschaltet wird | Fernseher zurück, dazu eigene Aktionen |

Bei den Lichteffekten machen nur Lampen mit, die gerade an sind; danach ist alles wieder wie vorher.
Lampen im Hue-Sync bleiben unberührt.

## So geht es
1. In der Jukebox: **⚙ → Einrichtung → Skripte aus Home Assistant** und neben dem gewünschten Feld auf **Vorlage ↗** tippen.
   Home Assistant öffnet sich mit der Import-Maske. (Von Hand: Einstellungen → Automationen & Szenen → Blueprints →
   Blueprint importieren und die Adresse der Datei einfügen.)
2. **Importieren**, dann **Skript erstellen**, Lampen bzw. Fernseher auswählen, speichern.
3. Zurück in der Jukebox das neue Skript im selben Feld auswählen.

Ausprobieren: das Skript in Home Assistant öffnen und **Ausführen** wählen (vorher ein paar der Lampen einschalten).

Ohne Home Assistant gibt es diese Skripte nicht; alles andere in JUKEIT läuft auch ohne sie.
