# JUKEIT Klang-Analyse

🇬🇧 [English version](../jukeit_analyse/DOCS.md)

Ein **freiwilliger Zusatz** zu JUKEIT. JUKEIT läuft auch ohne ihn vollständig.

## Bitte zuerst lesen: Dieses Add-on braucht Docker-Zugriff

Music Assistant untersucht jeden Titel sehr genau, gibt über seine Schnittstelle aber nur Tempo, Tonart und
Energie heraus. Die Feindaten (einzelne Schläge, Taktanfänge, Gesangs-Kurve, Bass-Kurve) liegen im privaten Ordner
von Music Assistant. Um sie zu lesen, greift dieses Add-on über **Docker** in den Container von Music Assistant.

Das geht nur, wenn du bei diesem Add-on den **Schutzmodus ausschaltest**. Du solltest wissen, was das bedeutet:

- Ein Add-on mit Docker-Zugriff könnte technisch **alles** auf deinem Home-Assistant-Rechner tun.
  Home Assistant zeigt deshalb eine deutliche Warnung und stuft das Add-on als unsicher ein.
- Du vertraust damit dem Programm in diesem Ordner. Es ist kurz und offen einsehbar: `run.py` und `inner.py`
  im Ordner `jukeit_analyse` auf GitHub. Lies es oder lass es jemanden lesen, dem du vertraust.
- **Es ist deine Entscheidung.** Wenn du unsicher bist, installiere es nicht. JUKEIT funktioniert trotzdem.

So ist das Add-on gebaut, um das Risiko klein zu halten:

- kein Webserver, kein offener Port, nichts, was man von außen ansprechen könnte
- läuft nur wenige Sekunden (beim ersten Mal einige Minuten) und beendet sich selbst
- liest in Music Assistant nur, schreibt dort nichts
- schreibt nur eine Datei: `/share/ma_analyse/analyse.db`
- JUKEIT selbst bleibt geschützt und liest nur diese Datei

## Was bringt es?

| Funktion in JUKEIT | Ohne dieses Add-on | Mit diesem Add-on |
|---|---|---|
| Übergangs-Automatik bei Gesang am Anfang | normaler Übergang | nur ein kurzer Übergang (3 s) |
| Licht auf die Schläge des Titels | hört mit und schätzt den Takt | taktgenau aus der Analyse |
| Strobe bis zum Bass-Einsatz | nach der Wellenform | genau bis zum Einsatz |

Voraussetzung: In Music Assistant ist die Klang-Analyse eingeschaltet (Smart Fades). Sonst gibt es nichts zu holen.

## Einrichten

1. Add-on installieren.
2. Oben auf der Add-on-Seite den **Schutzmodus ausschalten**.
3. **Starten.** Im Reiter **Protokoll** steht nach kurzer Zeit „Fertig in … s: … Titel insgesamt“.
   Das Add-on stoppt danach von selbst, das ist richtig so.
4. Damit neue Titel dazukommen, das Add-on regelmäßig starten lassen: [Blueprint importieren](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fpivlersmom%2Fparty-jukebox%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fjukeit%2Fklang_analyse_holen.yaml),
   Automation erstellen, „JUKEIT Klang-Analyse“ aus der Liste wählen, speichern (ab Home Assistant 2026.2; für ältere
   liegt eine Automation zum Einfügen im Ordner `vorlagen`). Sie startet das Add-on jede Nacht und immer dann, wenn JUKEIT meldet,
   dass für einen Titel die Analyse fehlt.

Zwischendurch einmal von Hand holen: in JUKEIT ⚙ → Einrichtung → **Klang-Analyse jetzt holen** (ab JUKEIT 0.89.0).

## Einstellungen

Normalerweise musst du nichts ändern.

- **Music-Assistant-Container:** Namensteil des Containers von Music Assistant.
- **Ablage-Ordner:** JUKEIT liest `/share/ma_analyse`. Nur ändern, wenn du weißt, warum.
- **Einmal alles neu holen:** holt beim nächsten Lauf alles neu. Danach wieder ausschalten.

## Wenn es nicht klappt

| Meldung im Protokoll | Bedeutung |
|---|---|
| „Kein Zugriff auf Docker“ | Schutzmodus ist noch an. Ausschalten und neu starten. |
| „Music-Assistant-Container nicht gefunden“ | Music Assistant läuft nicht oder heißt anders. Die Liste der laufenden Container steht in der Meldung. |
| „keine lesbare Analyse-Tabelle“ | Music Assistant hat noch keine Titel analysiert, oder die Analyse ist dort ausgeschaltet. |

## Wieder loswerden

Add-on deinstallieren. Die Datei `/share/ma_analyse/analyse.db` kannst du danach löschen. JUKEIT arbeitet dann wieder
ohne Feindaten.
