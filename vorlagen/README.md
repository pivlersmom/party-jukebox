# Vorlagen für „Party an“ und „Party aus“

Zwei fertige Home-Assistant-Skripte. JUKEIT startet sie, wenn du in der Jukebox unter ⚙ das **Party-Plugin**
ein- bzw. ausschaltest. Beide sind freiwillig.

| Datei | Wann | Was die Vorlage tut |
|---|---|---|
| `party_an.yaml` | Party-Plugin von aus auf an | Fernseher auf den Eingang der TV-Box stellen, optional eine Licht-Szene |
| `party_aus.yaml` | Party-Plugin von an auf aus | Fernseher zurück auf den normalen Eingang, optional Licht zurück |

## Einrichten
1. In Home Assistant: **Einstellungen → Automationen & Szenen → Skripte → Skript erstellen**.
2. Oben rechts **⋮ → In YAML bearbeiten**, den Inhalt einer Datei komplett einfügen.
3. Die GROSS geschriebenen Platzhalter ersetzen: `media_player.FERNSEHER` durch deinen Fernseher,
   `"HDMI 1"` bzw. `"Live TV"` durch den Namen des Eingangs (steht beim Fernseher unter **Quelle**).
4. Speichern, als Skript-ID am besten `jukeit_party_an` und `jukeit_party_aus`.
5. In der Jukebox unter **⚙ → Einrichtung → Skripte aus Home Assistant** auswählen:
   - Skript bei „Party an“: `script.jukeit_party_an`
   - Skript bei „Party aus“: `script.jukeit_party_aus`

## Zusammenspiel mit der TV-App
Die TV-App öffnet JUKEIT selbst, dafür brauchst du kein Skript: In der Jukebox unter
**⚙ → Einrichtung → Party an → TV-App starten** die TV-Box auswählen. Die Skripte hier sind für alles drumherum.

Die Lichteffekte bei Wunsch, Vordrängler und Nachschub findest du im Ordner [`lichteffekte`](../lichteffekte/).

## Klang-Analyse regelmäßig holen
`klang_analyse_holen.yaml` ist eine fertige **Automation** für das freiwillige Zusatz-Add-on „JUKEIT Klang-Analyse“:
Sie startet es jede Nacht und immer dann, wenn JUKEIT meldet, dass für einen Titel die Analyse fehlt.
Einrichten: **Einstellungen → Automationen & Szenen → Automation erstellen → ⋮ → In YAML bearbeiten**, einfügen, speichern.
