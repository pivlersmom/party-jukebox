# Blueprints for JUKEIT

Templates for scripts in Home Assistant. A blueprint asks for your lamps or your TV when you create it
and builds a finished script from that, without editing any text.

| Blueprint | Runs when … | What happens |
|---|---|---|
| `licht_wunsch.yaml` | a guest requests a song | lamps blink twice pink → violet → turquoise |
| `licht_vordraengeln.yaml` | someone jumps the queue | lamps blink three times red/orange |
| `licht_getraenk.yaml` | a drink is ordered | lamps flash twice yellow/orange |
| `party_an.yaml` | the Party plugin is switched on | TV to the input of the TV box, plus your own actions |
| `party_aus.yaml` | the Party plugin is switched off | TV back, plus your own actions |

Only lamps that are currently on take part in the light effects; afterwards everything is as it was before.
Lamps in a Hue sync stay untouched. The texts inside the blueprints are currently German.

### Automation: voice commands
`automation/jukeit/sprachbefehle.yaml` passes sentences spoken to Assist on to JUKEIT (needs JUKEIT 0.59.0). Import it from
⚙ → Setup → *Set up voice commands*, create the automation and save. Speakers and people are entered in JUKEIT only.

### Automation: fetch the sound analysis
`automation/jukeit/klang_analyse_holen.yaml` starts the optional add-on **JUKEIT Klang-Analyse** every night and whenever a track has no
analysis yet. You choose the add-on from a list. [Import](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fpivlersmom%2Fparty-jukebox%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fjukeit%2Fklang_analyse_holen.yaml) (Home Assistant 2026.2 or newer).

## How to use them
1. In the jukebox: **⚙ → Setup (Einrichtung) → Scripts from Home Assistant** and tap **Vorlage ↗** next to the field you want.
   Home Assistant opens with the import dialog. (By hand: Settings → Automations & scenes → Blueprints →
   Import blueprint, and paste the address of the file.)
2. **Import**, then **Create script**, choose the lamps or the TV, save.
3. Back in the jukebox, select the new script in the same field.

To try it: open the script in Home Assistant and choose **Run** (switch on a few of the lamps first).

Without Home Assistant these scripts do not exist; everything else in JUKEIT works without them.

---

# Blueprints für JUKEIT (Deutsch)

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

### Automation: Klang-Analyse holen
`automation/jukeit/klang_analyse_holen.yaml` startet das Zusatz-Add-on **JUKEIT Klang-Analyse** jede Nacht und wenn für einen Titel die
Analyse fehlt. Das Add-on wählst du aus einer Liste. [Importieren](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fpivlersmom%2Fparty-jukebox%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fjukeit%2Fklang_analyse_holen.yaml) (ab Home Assistant 2026.2).

## So geht es
1. In der Jukebox: **⚙ → Einrichtung → Skripte aus Home Assistant** und neben dem gewünschten Feld auf **Vorlage ↗** tippen.
   Home Assistant öffnet sich mit der Import-Maske. (Von Hand: Einstellungen → Automationen & Szenen → Blueprints →
   Blueprint importieren und die Adresse der Datei einfügen.)
2. **Importieren**, dann **Skript erstellen**, Lampen bzw. Fernseher auswählen, speichern.
3. Zurück in der Jukebox das neue Skript im selben Feld auswählen.

Ausprobieren: das Skript in Home Assistant öffnen und **Ausführen** wählen (vorher ein paar der Lampen einschalten).

Ohne Home Assistant gibt es diese Skripte nicht; alles andere in JUKEIT läuft auch ohne sie.
