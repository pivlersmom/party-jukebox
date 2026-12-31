# Änderungen

## 0.92.0

- Silvester-Countdown am Fernseher: am 31.12. ab 18 Uhr neben der Uhr, die letzte Minute groß über den ganzen Bildschirm, um Mitternacht Feuerwerk. Schalter und Probe unter ⚙ → TV & Räume

## 0.91.1

- Gäste-Seite: Die Suche gab nach 15 Sekunden auf. Mit Spotify dauert es manchmal länger, dann hieß es „Nichts gefunden“. Jetzt wartet sie bis zu 45 Sekunden
- Gäste-Seite: Beim Tippen gehen weniger Anfragen an den Musikdienst, dadurch staut sich die Suche nicht mehr so leicht

## 0.91.0

- QR-Code am Fernseher: Läuft die TV-Seite über Home Assistant, führte er Gäste zur Anmeldung von Home Assistant. Jetzt zeigt er auf die Adresse im Heimnetz. Das gilt auch für Namen wie homeassistant.local
- Getränke-Bestellungen lassen sich ausschalten: ⚙ → Party → „Getränke bestellen“. Karte, Hinweise und Ranking verschwinden dann bei Gästen und am Fernseher

## 0.90.1

- Google Cast geht ohne Einrichten: Die Kennung ist schon eingetragen, eine eigene geht weiterhin vor

## 0.90.0

- Neu: Querformat für Tablets. Menü und Player stehen fest links, rechts laufen Start, Suche und Warteschlange über die volle Breite. Fenster öffnen sich in der Mitte
- Handy, PC und Tablet im Hochformat sehen aus wie bisher

## 0.89.1

- Google Cast lässt sich jetzt direkt in der Jukebox einrichten: „Lautsprecher“ → „Fernseher“ → „Google Cast einrichten“. Jukester ist dafür nicht mehr nötig

## 0.89.0

- Neuer Knopf „Klang-Analyse jetzt holen“ unter ⚙ → Einrichtung: startet die Zusatz-App „JUKEIT Klang-Analyse“ einmal und zeigt, wie viele Titel dazugekommen sind
- Dazu ein Blueprint, der sie jede Nacht und bei fehlenden Titeln startet (Ordner blueprints)

## 0.88.0

- Licht im Raum: Jede Lampe (Govee, WLED, Hue) kann auf der Licht-Seite einen Platz bekommen, vom Fernseher aus gesehen. „Blinken lassen“ zeigt, welche Lampe gemeint ist
- Vier Raumbilder: Seitenwechsel, Welle, Frage und Antwort, Rollen (Bass, Snare, Gesang, Grundlicht). „Automatisch“ wechselt nach der Stelle im Song alle 8 bis 16 Takte
- DMX-Geräte machen mit: Platz als fünftes Feld in der Geräteliste, z. B. „Spot | beat | r=1,g=2,b=3 | | links vorne“
- Hue: Plätze auf Wunsch automatisch aus der Hue-App
- Braucht mindestens zwei Lampen mit Platz am selben Lautsprecher. Lampen ohne Platz laufen wie bisher, Strobe bleibt auf allen gleichzeitig
## 0.87.0

- Google Cast: „Bild und Ton“ bringt die laufende Musik samt Warteschlange auf den Fernseher, dazu die TV-Anzeige. „Nur Bild“ gibt es weiterhin
- Beim Beenden kommt die Warteschlange angehalten auf den alten Lautsprecher zurück
- In Music Assistant erscheint dafür der Lautsprecher „JUKEIT Fernseher“

## 0.86.0

- TV-Anzeige über Google Cast: In der Player-App (ab 3.13.0) unter „Lautsprecher“ → „Fernseher“ antippen und Gerät wählen. Die Musik bleibt auf dem Lautsprecher
- Braucht die eigene Google-Cast-Kennung, die in Jukester (ab 0.32.0) eingetragen ist

## 0.85.5

- Fehlende Cover: Hakt das Internet nur kurz, merkt sich die App das nicht mehr einen Tag lang
- Favoriten-Kacheln: Lädt ein Bild nicht, rückt das nächste nach

## 0.85.4

- Android-App: Das Zahnrad steht wieder oben rechts in der Kopfzeile, neben dem Jukester-Symbol
- Das Gäste-Symbol überdeckt die Lautsprecherauswahl nicht mehr

## 0.85.3

- Jukester-App 0.2.3: „Auf den Fernseher senden“ öffnet das laufende Spiel in Chrome

## 0.85.2

- Jukester-App 0.2.2: Der Fernseher bekommt auch dann die richtige Adresse, wenn am Handy ein VPN läuft

## 0.85.1

- Jukester-App 0.2.1: sagt unterwegs sofort, wenn die Internetadresse fehlt, statt dunkel zu bleiben

## 0.85.0

- Jukester-App 0.2.0 fürs Handy: bringt Jukester auf einen Fernseher im selben WLAN (Android TV, Google TV, Fire TV), am Fernseher muss nur das Debugging an sein
- Jukester-Apps gehen jetzt auch unterwegs über die Internetadresse

## 0.84.1

- Jukester-App 0.1.21: „Zur Jukebox“ öffnet die installierte Jukebox-App, sonst die Web-Jukebox

## 0.84.0

- Jukester als App fürs Handy: Download auf der Startseite, sobald Jukester läuft
- Jukester lässt sich vom Handy aus auf der TV-Box öffnen (nutzt die Box aus „Party an“)
- Knopf zum Musikquiz oben in der Jukebox

## 0.83.1

- Startseite: Jukester-App für den Fernseher zum Herunterladen, sobald Jukester läuft

## 0.83.0

- **Neu: Jukester für Android TV.** Läuft das Musikquiz Jukester bei dir, bietet die TV-App es als eigene App mit eigener Kachel an. Die Adresse wird übernommen
- **Neu: Licht im Takt beim Musikquiz.** Die Lampen eines Lautsprechers laufen beim Spielen mit, als Party oder Lounge, auch wenn der Ton vom Fernseher, Tablet oder Handy kommt. Danach gilt wieder, was vorher eingestellt war
- Die Startseite zeigt Jukester, sobald es läuft

## 0.82.0

- **Neu: „Zuletzt gesucht“.** Unter dem leeren Suchfeld stehen die letzten fünf Suchen, je Person. Antippen sucht noch einmal, ✕ entfernt den Eintrag. Halb getippte Wörter landen nicht im Verlauf

## 0.81.0

- **Neu im Titelmenü: „In Warteschlange platzieren“.** Zwischen den kommenden Titeln erscheinen Einfüge-Stellen, ein Tipp setzt den Titel genau dorthin. Grün sind die Stellen, an denen Tempo und Tonart zum Titel davor und danach passen, die beste ist markiert
- **Playlists:** Titel, die zum laufenden passen, sind jetzt auch in einer geöffneten Playlist grün. Der Pfeil spielt sie als Nächstes
- **Doppelte Titel:** Eine Playlist zeigt oben an, wie viele Titel doppelt sind. Dort lassen sie sich ansehen und entfernen, der erste bleibt stehen
- Beim Hinzufügen zählt jetzt die Fassung mit: „Radio Edit“ und „Extended Mix“ dürfen beide hinein. Bei mehreren Titeln auf einmal wird genauso gründlich geprüft wie bei einem, auch über Musikdienste hinweg
- Behoben: Playlists mit mehr als 500 Titeln wurden nur bis zum 500. Titel geladen
- Behoben: In langen Playlists fehlten Tempo und Tonart bei einem Teil der Titel

## 0.80.3

- Warteschlange: Titel, die Autoplay ausgesucht hat, tragen ein grünes ∞. Läuft Autoplay, steht das oben, wo sonst Playlist oder Album stehen
- Licht: Dance-Titel, die der Musikdienst zusätzlich als „R&B/Soul“ führt, bekamen das Profil „Ruhig“. Jetzt „Elektro“

## 0.80.2

- „Zur Playlist hinzufügen“: Bei mehr als 300 Playlists fehlten die am Ende des Alphabets. Jetzt werden alle geladen

## 0.80.1

- „Zur Playlist hinzufügen“: Oben schaltest du jetzt um, wohin – Musikdienst oder Music Assistant. Darunter stehen nur dessen Playlists und „Neue Playlist“. Umschalten geht auch durch Wischen, die letzte Wahl wird gemerkt
- Musikdienste stehen dort und beim Anlegen einer Playlist als Logo

## 0.80.0

- Warteschlange: Unter jedem Titel stehen Musikrichtung und Licht-Profil. Antippen ändert das Licht schon, bevor der Titel läuft
- „Abspielen auf“ dreht sich jetzt auch wie ein Rad: Der gewählte Lautsprecher steht in der Mitte, und was in der Mitte stehen bleibt, ist gewählt. Die Reihenfolge bleibt dabei gleich
- Startseite: Auf den Kacheln („Zuletzt gespielt“, Playlists, Podcasts …) steht der Musikdienst jetzt als Logo, bei mehreren Konten mit dem Profilbild daneben
- Am PC lassen sich alle Räder mit dem Mausrad drehen oder mit gedrückter Maustaste ziehen

## 0.79.0

- Player: Unter dem Interpreten stehen jetzt die Musikrichtung und das Licht-Profil, das JUKEIT daraus gewählt hat
- Künstler-Seite: Bei Künstlern aus der Bibliothek kamen nur die gespeicherten Titel und Alben, oft also nur ein einziges Album. Jetzt stehen dort die beliebtesten Titel und alle Alben vom Musikdienst
- Antippen ändert das Licht-Profil für diesen Titel (z. B. „Ruhig“ für ein Weihnachtslied, das als „Dance“ geführt wird). JUKEIT merkt sich die Wahl, auch wenn der Titel von einem anderen Musikdienst kommt

## 0.78.0

- Sprachbefehle ohne Raum: „Verbinde die Musik“ nimmt den Raum, in dem du sprichst, zur laufenden Musik dazu, „Trenne die Musik“ nimmt ihn wieder heraus. „Übertrage die Musik“ holt sie jetzt auch bei einem festen Sprachassistenten in dessen Raum. Läuft in mehreren Räumen verschiedene Musik, sagt JUKEIT, was fehlt

## 0.77.1

- Lounge-Modus: Das Licht schwillt nur noch bei Elektro, House, Techno und Dance-Pop auf den Beat. Alle andere Musik atmet nur langsam
- Lounge-Modus: Das Schwellen ist halb so schnell (nur Schlag 1 und 3, bei sehr schnellen Titeln nur die 1) und deutlich weicher

## 0.77.0

- Lounge-Modus: Das Licht schwillt jetzt mittelstark auf den Bass-Beat an und sinkt weich wieder ab (Schlag 1 und 3 kräftiger als 2 und 4). Ohne Bass bleibt es beim langsamen Atmen
- Lounge-Modus: Größeres Farbspektrum. Statt drei Farben gibt es je Musikstimmung eine Farbreise mit sechs bis sieben Farben, die ineinander fließen. Lange Lampen zeigen drei Farben gleichzeitig, und die nächste Farbe kommt etwa doppelt so oft

## 0.76.5

- Licht: In Stellen ohne Bass pulsiert nichts mehr, auch nicht am Anfang eines Titels. „Spektrum“ gleitet dort nur noch langsam mit
- Licht, Effekt „Welle“: Der Songtext wurde fast immer als „passt nicht“ verworfen, darum kam das weiße Lauflicht nur selten. Behoben. Außerdem läuft es etwas langsamer und länger, und die Farbe tritt dabei zurück, damit man es sieht

## 0.76.4

- Licht, Effekt „Puls“: Die Lampe bewegt sich nur noch auf den Schlag und zuckt nicht mehr mit der Lautstärke. Hell und dunkel macht allein die Wellenform des Titels, die Farbe wechselt im Takt

## 0.76.3

- Govee: Nach einem Neustart konnte eine Lampe in ihrem alten Weiß hängen bleiben, weil ein verspäteter Befehl sie aus dem Echtzeit-Modus warf. Der Neustart löst das nicht mehr aus, und JUKEIT holt eine umgeschaltete Lampe von selbst zurück
- Licht, Effekt „Welle“: Der Songtext passt jetzt auch zu Fassungen mit längerem oder kürzerem Vorspiel

## 0.76.2

- Licht: Liegt die Klang-Analyse beim Start eines Titels erst zum Teil vor, übernimmt JUKEIT nachgelieferte Schläge und die Gesangs-Kurve jetzt noch während des Titels

## 0.76.1

- Licht, Effekt „Welle“: Passt der Songtext nicht zur gespielten Fassung (z. B. Radio- statt Album-Version), sucht JUKEIT einen mit gleicher Länge
- Nach einem Update lädt sich die geöffnete Oberfläche von selbst neu, sobald sie gerade nicht benutzt wird

## 0.76.0

- Licht im Takt, Effekt „Welle“: Das weiße Lauflicht startet jetzt dort, wo eine gesungene Zeile beginnt. Quelle ist der zeitgenaue Songtext, geprüft an der Gesangs-Kurve der Klang-Analyse; ohne Songtext zählt nur die Kurve. Synthesizer und Gitarren lösen kein Weiß mehr aus
- Fehler behoben: Beim Setzen eines Favoriten konnte im Protokoll eine Fehlermeldung erscheinen

## 0.75.3

- Einstellungen und Suche: Die Knopfleiste dreht sich jetzt wie ein Rad ohne Ende. Was in der Mitte stehen bleibt, ist gewählt. Auch der erste und der letzte Knopf stehen damit in der Mitte
- Wischen über den Inhalt funktioniert auf dem Handy zuverlässiger

## 0.75.2

- Suche: Auf dem Handy quer über die Ergebnisse wischen wechselt den Filter (Alles, Titel, Künstler …), in der Favoriten-Liste den Musikdienst. Auch hier geht es im Kreis
- Alle seitlich schiebbaren Leisten (Filter, Favoriten, Personen, „Abspielen auf“) rücken das Gewählte in die Mitte. Der Favoriten-Filter springt nach dem Antippen nicht mehr an den Anfang

## 0.75.1

- Einstellungen: Der gewählte Reiter steht beim Öffnen in der Mitte
- Einstellungen: Auf dem Handy nach links oder rechts wischen wechselt den Reiter. Es geht im Kreis: nach „Info“ kommt wieder „Persönlich“

## 0.75.0

- Raum-Erkennung gilt jetzt auch für **Assist auf dem Handy** (Home-Assistant-App). Dafür die Assist-Vorlage einmal neu importieren
- „Übertrage die Musik“, „Übertrage die Warteschlange“ oder „Hol die Musik hierher“ ohne Raum: Mit Raum-Erkennung kommt sie zu dir, sonst fragt JUKEIT nach dem Raum
- Falsch verstandene Räume werden erkannt, wenn sie fast gleich klingen: „Trenne Bart“ trennt das Bad

## 0.74.0

- Neu, freiwillig und ab Werk aus: **Raum-Erkennung** für Sprachbefehle vom Handy. JUKEIT weiß, in welchem Raum du bist, und nimmt den Lautsprecher dort. Zu finden ganz unten auf der Seite „Sprachbefehle“
- Benötigt **ESPresense** (Bluetooth-Empfänger in den Räumen) und je Person einen Raum-Sensor in Home Assistant, siehe Anleitung
- Zählt, wo du in der letzten Minute am längsten warst. Räume mit demselben Lautsprecher zählen als ein Raum, zum Beispiel Esszimmer und Wohnzimmer

## 0.73.2

- Sprachbefehle → „Wird bedient über“: nicht erreichbare Geräte sind eingeklappt, mehrfach angehängte Gerätetypen im Namen werden gekürzt

## 0.73.1

- Lautsprecher in Music Assistant umbenannt? Lampen und Einrichtung übernehmen den neuen Namen jetzt innerhalb einer Minute von selbst (bisher standen sie danach auf „nicht gefunden“)

## 0.73.0

- Alexa-App auf dem Handy: Läuft in mehreren Räumen verschiedene Musik, fragt Alexa jetzt „Welcher Raum?“. Es genügt, mit „Bad“ zu antworten
- Raum gleich dazusagen: „Nächstes Lied im Bad“, „Lied zurück in der Küche“, „Musik weiter im Wohnzimmer“
- „Übertrage die Musik vom Wohnzimmer ins Bad“ nennt Quelle und Ziel; auf „Übertrage die Musik“ fragt Alexa „In welchen Raum?“
- „Übertrage den Podcast ins Bad“ holt den Podcast dort ab, wo er läuft, auch wenn woanders Musik läuft
- Kinder-Lautsprecher („nur Podcasts und Hörbücher“) bleiben bei allen Sätzen ohne Raum außen vor, auch bei „Musik überall“. Läuft irgendwo Musik, zählen laufende Podcasts und Hörbücher in anderen Räumen nicht mit
- Dafür das Sprachmodell einmal neu kopieren und bei Amazon bauen (Sprachbefehle → Alexa)

## 0.72.0

- Alexa-App auf dem Handy: Unter Sprachbefehle → Alexa lässt sich ein Gerät als Handy markieren. Es steuert dann immer den Lautsprecher, auf dem gerade Musik läuft. Läuft nichts, fragt Alexa nach dem Raum
- „Lied vor“, „Lied zurück“, „Musik lauter“, „Musik Pause“ und ähnliche kurze Sätze werden verstanden (bei Alexa nach erneutem Kopieren und Bauen des Sprachmodells)

## 0.71.0

- Alexa kann jetzt auch Räume verbinden: „Verbinde Küche mit Wohnzimmer“, „Trenne …“, „Nimm … dazu“, „Nimm … raus“, „Musik überall“, „Gruppe auflösen“ und „Übertrage die Musik ins …“. **Dafür das Sprachmodell einmal neu kopieren und bei Amazon bauen** (Sprachbefehle → Alexa)
- Im Sprachmodell stehen jetzt auch Lautsprecher, die unter „Sprachbefehle“ nicht eingetragen sind

## 0.70.2

- Sprachbefehle → Alexa: Knopf „Amazon-Konsole öffnen“ direkt neben „Sprachmodell kopieren“

## 0.70.1

- Sprachbefehle: „Verbinde Küche mit Wohnzimmer“ und „Trenne die Küche vom Wohnzimmer“ werden verstanden. Wo schon Musik läuft, bleibt sie, und der andere Raum kommt dazu
- Unbekannter Raum bei „Verbinde …“ oder „Trenne …“: JUKEIT sagt das jetzt und sucht nicht mehr nach einem Lied mit diesem Namen

## 0.70.0

- Einstellungen aufgeräumt: jedes Thema hat eine eigene Überschrift und einen klar abgegrenzten Kasten, Trennlinien zwischen den Punkten, mehr Abstand zwischen den Themen, größere und besser lesbare Hinweise, ausgeschaltete Schalter sind deutlich zu erkennen
- Neu: heller Modus. Unter Einstellungen → Persönlich → Darstellung: Dunkel, Hell oder Automatisch (richtet sich nach dem Gerät). Gilt je Gerät für Jukebox, Licht, Sprachbefehle, Startseite und Einrichtung; Gäste-Seite und TV bleiben dunkel

## 0.69.1
- **Zurück-Knopf auf „Licht einstellen“ und „Sprachbefehle“** führt jetzt in die Jukebox zurück und nicht mehr in das Auswahlmenü der Seiten.

## 0.69.0
- **Licht-Stimmung in Farbe:** „Lounge“ und „Party“ sind in der Lautsprecherliste und am Licht-Knopf im Player jetzt farbig animiert. Lounge gleitet ruhig durch Petrol, Blau und Violett, Party wechselt schnell durch kräftige Farben und das Lampen-Symbol pulsiert. Wer auf dem Gerät Animationen abgeschaltet hat, sieht die Farben ohne Bewegung.

## 0.68.0
- **Einheitliche Symbole in der Web-App:** Jukebox, Einstellungen, Licht-, Sprach-, Einrichtungs- und Startseite zeigen statt bunter Emojis jetzt überall dieselben Linien-Symbole. Gäste-Seite und TV-Anzeige bleiben wie sie sind, ebenso die Logos der Musikdienste.
- **Cover in der Warteschlange:** Läuft eine Playlist, ein Album oder ein Sender, steht oben das Cover mit dem Namen – am Handy als kleine Karte, am PC groß links neben der Liste.
- Lautsprecherliste: Der Licht-Hinweis bricht nicht mehr um, die Pfeile zum Übergeben der Musik sind wieder gut zu erkennen.

## 0.67.1
- **Effekt „Welle“: Weiß gehört jetzt der Stimme.** Bei jeder Hi-Hat blitzten bisher zufällige Segmente weiß auf. Das ist weg. Stattdessen läuft ein weißer Impuls durch, wenn eine Gesangszeile oder Silbe beginnt; Trommeln und Becken lösen ihn nicht mehr aus. Ohne Klang-Analyse lässt sich die Stimme nur schätzen, dann bleibt der Impuls in der Lampenfarbe.

## 0.67.0
- **Neues Licht-Menü im Player:** Unter der Lautstärke öffnet „Licht“ (bzw. „Party“/„Lounge“) ein Menü mit Aus/Party/Lounge und einem **Schalter für jede Lampe**. Lampen, die gerade einem anderen Lautsprecher folgen, lassen sich mit **„Holen“** hierher zuordnen. Dazu gibt es den Strobe-Test und einen Knopf zu den Lichteinstellungen.
- **Musik/TV sitzt jetzt im Aufklapper „Gruppe“** unter der Lautstärke, bei einer einzelnen Box mit TV-Eingang heißt er „Ton“.
- **Lautsprecherliste aufgeräumt:** Die gedrängten Knöpfe für Licht und TV sind weg; ob das Licht läuft, steht als Text beim Lautsprecher.
- Wird bei einem WLED-Streifen mit mehreren Abschnitten einer ausgeschaltet, laufen die übrigen weiter.

## 0.66.1
- **WLED: Strobe auf RGBW-Streifen nicht mehr orange.** Weiß aus Rot, Grün und Blau zugleich zog so viel Strom, dass auf langen Streifen die Spannung einbrach und nur Orange übrig blieb. Weiß kommt dort jetzt von der Weiß-LED mit etwas Blau, das braucht etwa die Hälfte. JUKEIT erkennt für jeden Abschnitt einzeln, ob er eine Weiß-LED hat.
- **Strobe endet auf dem Schlag.** Bei gleichmäßigem Beat konnte die berechnete Stelle im Titel um Schläge oder nach einem Übergang um Sekunden danebenliegen. JUKEIT vergleicht jetzt den gehörten Bass mit dem Bass-Verlauf aus der Klang-Analyse und findet so die richtige Stelle. Außerdem springt sie nicht mehr hin und her.

## 0.66.0
- **Musikdienst als Logo:** In der Warteschlange steht jetzt hinter jedem Titel, woher er kommt (Tidal, Spotify, eigene Dateien …). In Suche und Listen ersetzt das Logo den bisherigen Text und lässt dem Titel mehr Platz.
- Gibt es bei einem Dienst **mehrere Konten**, zeigt ein kleines Profilbild am Logo, wem das Konto gehört. Die Zuordnung kommt aus Music Assistant (freigegebene Musikquellen des Benutzers); ohne Zuordnung steht dort der Anfangsbuchstabe des Kontos.

## 0.65.4
- **Strobe setzt bei allen Lampen gleichzeitig ein und hört gleichzeitig auf.** Der Feinabgleich der einzelnen Lampen verschob bisher auch das Strobe, dadurch lagen bis zu 0,3 Sekunden dazwischen. Jetzt gilt fürs Strobe ein gemeinsamer Wert je Lautsprecher, und alle Lampen blitzen im selben Takt hell und dunkel. Der Feinabgleich wirkt weiter auf den Beat; eine einzelne Lampe lässt sich mit „Strobe verschieben“ nachstellen.

## 0.65.3
- **Lounge: Farbverlauf auf allen Lampen mit mehreren Segmenten.** Bisher zeigten ihn nur die Effekte „Welle“, „Spektrum“ und „Ampel“; Lampen mit „Puls“ (oft WLED-Streifen) hatten nur eine Farbe. Jetzt fließt auch dort die jetzige Farbe in die nächste über.

## 0.65.2
- **Strobe blieb manchmal bei einem Titel aus, der sonst strobt.** Music Assistant liefert das Tempo nicht immer mit; ohne Tempo und Musikrichtung galt der Titel als „Standard“, und dort ist Strobe aus. JUKEIT holt sich das Tempo jetzt selbst: aus den vollständigen Titeldaten oder aus der Klang-Analyse.
- **Nachgelieferte Daten zählen sofort:** Kommen Tempo, Klang-Analyse oder Wellenform erst während des Titels, werden sie gleich übernommen und nicht erst beim nächsten Abspielen.
- Ruhige Titel mit hohem Tempo werden nicht mehr für „Elektro“ gehalten, wenn die Klang-Analyse sie als ruhig einstuft.

## 0.65.1
- **WLED: weißes Strobe nicht mehr gelblich.** Streifen mit einer eigenen Weiß-LED (RGBW) mischten bei hellen Farben von selbst Warmweiß dazu und blitzten gelb bis orange, während normale RGB-Streifen daneben kühl weiß waren. Im Musik-Licht bleibt die Weiß-LED jetzt aus. JUKEIT erkennt solche Streifen von selbst; in WLED muss nichts umgestellt werden (dort muss „Auto-Weiß“ auf „Dual“ stehen, das ist die Voreinstellung, oder auf „None“).

## 0.65.0
- **Helligkeit folgt der Wellenform (Party und Lounge):** Ist die Welle des Titels flach, sind die Lampen gedimmt. Steigt sie an, werden sie mit ihr hell, und fällt sie ab, dimmen sie wieder herunter. In Party ist der Unterschied kräftig, in Lounge sanft und langsamer. Ohne Wellenform (Radio, neue Titel) zählt die gehörte Lautstärke.
- **Strobe** läuft immer mit voller Kraft, auch wenn die Welle dort flach ist.
- Das langsame Atmen im Lounge-Modus ist etwas schwächer, damit der Verlauf des Titels den Ton angibt.

## 0.64.1
- **Lounge-Modus atmet langsam:** Das Pulsieren auf jeden Schlag war zu hektisch. Jetzt werden alle Lampen gemeinsam in rund 7 Sekunden einmal sanft heller und wieder dunkler.

## 0.64.0
- **Lounge-Modus atmet im Takt:** Auf jeden Schlag werden die Lampen ganz leicht heller und gleiten wieder zurück, auf die „Eins“ etwas deutlicher. In Stellen ohne Bass bleibt nur ein Hauch davon. Farben und Grundhelligkeit bleiben so ruhig wie zuvor, der Party-Modus ist unverändert.

## 0.63.0
- **Eigene Farben für den Lounge-Modus:** Statt durch den Regenbogen zu wechseln, zeigt er je Musikstimmung nur noch drei Farben, die zusammenpassen:
  - Elektro/House: Petrol, Blau, Violett
  - Ruhig/Chillout: Warmweiß, Bernstein, Violett
  - Schlager/Party und unbekannte Richtung: Bernstein, Rosé, Violett
  - Pop: Rosé, Violett, Blau
  - Rock: Bernstein, Kupfer, Warmweiß
  - Hip-Hop: Violett, Blau, Magenta
- Lampen mit den Effekten „Welle“, „Spektrum“ und „Ampel“ zeigen dabei einen weichen Verlauf aus der jetzigen und der nächsten Farbe. Die nächste Farbe kommt frühestens nach 8 Takten. Der Party-Modus ist unverändert.

## 0.62.3
- **Lounge-Modus ohne Blitzen:** Farbe und Helligkeit werden jetzt doppelt geglättet. Einzelne Schläge sind nicht mehr als Aufblitzen zu sehen, die Helligkeit folgt nur noch der Stimmung des Titels, und ein Farbwechsel gleitet in 5 bis 6 Sekunden herüber. Der Party-Modus ist unverändert.

## 0.62.2
- **Lounge-Modus ruhiger:** kein Weiß mehr (die Funken der „Welle“ entfallen, blasse Farben werden kräftiger), das Lauflicht zieht in rund 3 Sekunden durch, Farben blenden gut eine Sekunde über und die Helligkeit schwankt weniger. Der Party-Modus ist unverändert.

## 0.62.1
- **Lounge-Modus repariert:** Das Licht blieb in „Lounge“ auf einer Farbe stehen, weil die Berechnung abstürzte (seit 0.44.5). Jetzt schwillt es wieder sanft mit der Musik an und ab.

## 0.62.0
- **Musik steuern per Sprache (neu):** lauter und leiser, Lautstärke in Prozent, nächstes und vorheriges Lied, „Was läuft?“, Pause, „Füge … zur Warteschlange hinzu“, „als nächstes …“, „Nimm die Küche dazu“, „Musik überall“, „Übertrage die Musik ins Bad“ und Fernsehton. Ohne Raum ist der Lautsprecher gemeint, auf dem gerade Musik läuft.
- **Assist:** Die Vorlage hat dafür den neuen Schalter „Musik steuern“. Bitte die Vorlage neu importieren.
- **Alexa:** Nächstes/vorheriges Lied, „Was läuft“, lauter und leiser. Dafür das Sprachmodell neu kopieren und bauen.
- **Jeder Lautsprecher ist unter seinem Namen ansprechbar**, auch wenn er nicht eingetragen ist („… im Wohnzimmer“). Der Gerätetyp geht ebenfalls („… auf der Move“). Eintragen musst du nur noch, was einer Person gehört oder besondere Regeln hat.
- Spielt der gemeinte Lautsprecher gerade in einer Gruppe mit, wird er für einen neuen Wunsch herausgelöst. Die Musik oder der Fernsehton in den anderen Räumen läuft weiter.

## 0.61.3
- **Sprachbefehle: Interpret und Titel in jeder Reihenfolge.** „Spiele … (Interpret) mit … (Titel)“, „… (Titel) von … (Interpret)“ und beides ohne Bindewort werden verstanden, auch bei Liedern mit mehreren Interpreten.
- Passt nur der Interpret, aber nicht der Titel, startet kein anderes Lied mehr.

## 0.61.2
- **Sprachbefehle: Podcast geht vor Playlist.** Heißen ein Podcast und eine fremde Playlist gleich, startete bisher die Playlist. Jetzt kommen Podcasts und Hörbücher zuerst, und was die Person schon gehört hat, zählt zusätzlich.
- Die Antwort sagt dazu, wenn eine Playlist, ein Album oder ein Sender läuft.

## 0.61.1
- **Alexa: Rufname einstellbar**, Voreinstellung „meine Jukebox“. „Alexa, öffne Jukebox“ öffnete auf dem Echo Show 15 eine App aus dem Store statt des Skills.

## 0.61.0
- **Sprachbefehle mit Alexa (neu, noch in Erprobung):** „Alexa, sage Jukebox, spiele die neueste Folge von …“. Ein eigener Skill im Amazon-Konto spricht direkt mit JUKEIT; Alexa spielt nichts Eigenes und antwortet mit dem, was JUKEIT startet. Einrichtung Schritt für Schritt auf der Seite „Sprachbefehle“.
- Das Sprachmodell für Alexa enthält eure eigenen Podcasts, Hörbücher, Playlists, Personen und Lautsprecher, damit Alexa die Namen besser versteht.
- Jeder Echo wird erkannt und einem Lautsprecher zugeordnet. Kennt Alexa die Stimme (Stimmprofil), kann JUKEIT sie einer Person zuordnen.
- Den Zugang von außen übernimmt die kleine Erweiterung [JUKEIT Alexa](https://github.com/pivlersmom/jukeit-alexa) für Home Assistant; Nabu Casa reicht. JUKEIT prüft bei jeder Anfrage die Unterschrift von Amazon.
- Einzeln gesprochene Buchstaben („Copa T. S.“) werden richtig zusammengesetzt.

## 0.60.1
- „Wird bedient über“ zeigt jetzt auch Geräte, die gerade nicht erreichbar sind (unten in der Liste, mit Hinweis).

## 0.60.0
- **Sprachbefehle: „Wird bedient über“.** Je Lautsprecher wählst du die Geräte aus, in die gesprochen wird: Assist-Geräte und Echos (aus „Alexa Media Player“). Gesprochene Sätze spielen dann auf diesem Lautsprecher und mit der Hörstelle der Person, der er gehört. Box und Mikrofon müssen nicht gekoppelt sein. Für Echos ist das die Vorbereitung, die Anbindung an Alexa folgt.
- Behoben: „im …“ vor einem Lautsprecher mit mehreren Wörtern wurde seit 0.59.2 manchmal verschluckt.

## 0.59.2
- **Sprachbefehle vergleichen jetzt nach Klang:** Die Spracherkennung schreibt Namen oft anders („Stefan“ statt „Stephan“, „Kopa“ statt „Copa“). Personen, Lautsprecher und Titel werden trotzdem erkannt.
- Findet die Suche nichts Gutes, vergleicht JUKEIT mit den Podcasts und Hörbüchern in deiner Mediathek.

## 0.59.1
- **Sprachbefehle raten nicht mehr so großzügig:** Bei einem unbekannten Namen startete manchmal etwas nur entfernt Ähnliches. Jetzt sagt JUKEIT, dass nichts gefunden wurde.
- „???“ wird als „Fragezeichen“ verstanden (Die drei ???), „&“ als „und“.

## 0.59.0
- **Sprachbefehle, Stufe 2 – sprechen mit Assist:** neue Vorlage (Blueprint) für Home Assistant, Knopf auf der Seite „Sprachbefehle“. Gesprochene Sätze gehen an JUKEIT, zusammen mit dem Raum: „Setze … fort“ in der Küche startet auf dem Lautsprecher, der dort beschrieben ist. JUKEIT antwortet mit einem gesprochenen Satz.
- Ohne Zusatz-Schalter übernimmt die Vorlage nur Podcasts, Hörbücher und „Setze … fort“; mit Schalter jeden Satz mit „Spiele …“.
- Die Seite zeigt den zuletzt über Assist gehörten Satz und die Antwort.

## 0.58.2
- **Sprachbefehle verstehen viel mehr Satzformen:** „Setze die Wiedergabe von … fort“ (auch „setzte“), „Führe … fort“, „Mach mit … weiter“, „Kannst du … fortsetzen“, „Ich möchte … hören“, „Spiel mir bitte … vor“, „Musik fortsetzen“.

## 0.58.1
- **Sprachbefehle setzen an der richtigen Folge fort:** Wer einen Podcast nur mit Namen startete, landete bei der ältesten offenen Folge (oft Folge 1). Jetzt sucht JUKEIT die zuletzt gehörte Folge der Person und spielt sie weiter; ist sie zu Ende, kommt die nächste. Folgen, die kürzer als 2 Minuten liefen, zählen dabei nicht. Wurde noch nichts gehört, startet die neueste Folge.
- Neu verstanden: „Setze … fort“, „Spiele … weiter“, „Weiter mit …“, „Spiele die erste Folge von …“.
- „Prüfen“ zeigt jetzt auch Folge und Stelle. Ist der Lautsprecher nicht erreichbar, steht das da.

## 0.58.0
- **Sprachbefehle, Stufe 1:** neue Seite unter ⚙️ → Einrichtung → „Sprachbefehle einrichten“. Lautsprecher auswählen, kurz beschreiben („Küche, unten“) und einer Person zuordnen, dazu auf Wunsch „nur Podcasts und Hörbücher“ und eine höchste Lautstärke beim Start. JUKEIT versteht Sätze wie „Spiele die neueste Folge von … für Max“ oder „Spiele meinen Podcast weiter“ und startet im Namen der Person – jeder behält seine eigene Stelle.
- Vorerst werden die Sätze auf der Seite eingetippt und ausprobiert. Die Anbindung an Assist und Alexa folgt.
- Englisch: „– keins –“ in den Auswahllisten übersetzt.

## 0.57.0
- **Warteschlange besser lesbar:** Tempo und Tonart stehen jetzt unter dem Titel neben dem Interpreten statt rechts daneben. Auf schmalen Handys wurden Titel vorher stark gekürzt („Hands …“), jetzt ist der Titel fast immer ganz zu lesen.

## 0.56.5
- **Englisch, Nachträge:** Die kurzen Hinweise, die in der Jukebox eingeblendet werden, erschienen im Englischen noch auf Deutsch – behoben. Ebenfalls übersetzt: Gäste-Laufband („7 dabei“), Lautsprecher-Zustände („spielt“, „bereit“, „Gruppe · 2 Lautsprecher“), Überschriften mit dem Namen des Profils, längere Erklärtexte in den Einstellungen und die Zustandszeile jeder Lampe auf der Licht-Seite.
- Neue englische Screenshots in der Anleitung (mit erfundener Musik), dazu ein Bild der Licht-Seite.

## 0.56.4
- **Strobe endet, wenn der Bass wirklich einsetzt:** Die Strobe-Stellen aus der Wellenform konnten um ein, zwei Schläge neben dem Ton liegen – der Strobe lief dann bis zu 1 Sekunde in den Einsatz hinein. Jetzt hören die Lampen mit: Kommt der Bass in den letzten 3 Sekunden eines Aufbaus zurück, endet der Strobe sofort, für alle Lampen am selben Lautsprecher.

## 0.56.3
- **Strobe endet auf dem Einsatz:** Meldeten Wellenform und Analyse denselben Aufbau mit leicht verschiedenem Ende, lief der Strobe bis zu 2 Sekunden über den Bass-Einsatz hinaus. Jetzt zählt das genaue Ende aus der Analyse.

## 0.56.2
- **Strobe: alle Lampen gemeinsam.** Bei Titeln ohne Wellenform entschied bisher jede Lampe für sich, ob ein Drop kommt – manchmal blitzten sechs und eine nicht. Jetzt gilt: Erkennt eine Lampe an einem Lautsprecher den Drop, blitzen alle Lampen dort gleichzeitig. Das Ereignis `party_jukebox_drop` kommt dadurch nur noch einmal je Drop statt einmal je Lampe.
- Im Protokoll stehen beim Start jeder Lampe jetzt auch Feinabgleich und Strobe-Einstellungen (zum Vergleichen, wenn eine Lampe aus der Reihe tanzt).

## 0.56.1
- **Licht springt nicht an – jetzt mit Begründung:** Koppelt Music Assistant das Licht nicht an den Lautsprecher (meist, weil der Lautsprecher AirPlay gerade nicht meldet), steht das auf der Licht-Seite und am Licht-Knopf (⚠, Antippen zeigt den Grund). Abhilfe: Lautsprecher kurz vom Strom nehmen.

## 0.56.0
- **Englisch, dritter Teil:** Die Seite „Lampen einstellen“ und die Benachrichtigungen aufs Handy (Nachschub, „möchte mitsteuern“, neue Podcast-Folge, App-Update) gibt es jetzt auf Englisch. Die Benachrichtigungen richten sich nach der Sprache, die der Gastgeber in der Jukebox nutzt.
- Rückfragen des Browsers („Wirklich entfernen?“) und Fehlermeldungen des Add-ons werden ebenfalls übersetzt.

## 0.55.2
- TV-Anzeige: Die Wellenform im Fortschrittsbalken wurde nie geladen – ein zweiter Skriptfehler an derselben Stelle wie in 0.52.3. Jetzt fragt der Fernseher sie wirklich ab.

## 0.55.1
- Die Sprachwahl „Sprache · Language“ steht jetzt wie vorgesehen unter ⚙ → Info (sie war im Reiter Party gelandet).

## 0.55.0
- **Englisch, zweiter Teil:** Die Jukebox selbst (Startseite, Suche, Warteschlange, Player, Lautsprecher-Liste, Einstellungen) gibt es jetzt auch auf Englisch. Umstellen unter ⚙ → Info → „Sprache · Language“; ohne eigene Wahl gilt die Sprache des Handys bzw. Browsers.
- Noch deutsch: die Seite „Lampen einstellen“ und die Meldungen, die das Add-on verschickt (z. B. Benachrichtigungen aufs Handy). Einzelne Texte können noch fehlen – sie erscheinen dann einfach deutsch.

## 0.54.1
- Englisch: Die mitgelieferten Getränke (Bier, Wein, Wasser …) erscheinen auf englischen Geräten jetzt übersetzt – auf der Party-Seite, in der Bestellung und im Ranking am Fernseher. Eigene Getränke bleiben, wie du sie eingetragen hast.

## 0.54.0
- **Englisch, erster Teil:** Party-Seite, TV-Anzeige, Einrichtung, Gastgeber-Anmeldung und Startseite gibt es jetzt auch auf Englisch. Die Sprache richtet sich nach dem Handy bzw. Browser (Deutsch bleibt Deutsch, alles andere wird Englisch) und lässt sich mit „DE · EN“ unten auf der Seite umstellen – oder mit `?lang=en` bzw. `?lang=de` in der Adresse, z. B. für den Fernseher.
- Die Jukebox selbst und die Einstellungen folgen in einem nächsten Schritt. Namen von Getränken und eigene Texte bleiben, wie du sie eingetragen hast.

## 0.53.3
- „Hierher ziehen“ erscheint jetzt auch, wenn auf dem gewählten Lautsprecher gerade nur der Fernseh-Ton läuft. Bisher galt das als „spielt schon“, und die Leiste blieb weg.

## 0.53.2
- Einstellungen → Info: neue Einträge „Fehler melden oder Idee vorschlagen“ und „Anleitung“ (führen zu GitHub).

## 0.53.1
Aus dem Test einer echten Neuinstallation:
- Einrichtung, Schritt 1: zeigt jetzt, wo Music Assistant gefunden wurde („auf diesem Home Assistant“ oder unter der eingetragenen Adresse).
- Einrichtung, Schritt 4: Der Text zum Gastgeber-Schlüssel sagt klarer, dass er nur für den Notfall gebraucht wird.
- Anleitung: Menüweg an die neuen Namen in Home Assistant angepasst („Apps“), Hinweis zur Ersteinrichtung von Music Assistant 2.11.

## 0.53.0
- Übergangs-Automatik: Im Lautsprecher-Menü unter „Übergänge“ steht jetzt, was für den nächsten Übergang gewählt wurde und warum, dazu die letzten fünf Entscheidungen mit Uhrzeit. Praktisch zum Nachvollziehen und für Rückmeldungen per Bildschirmfoto.

## 0.52.4
- Beispiele in Hilfetexten und Kommentaren neutral gefasst. Keine Änderung am Verhalten.

## 0.52.3
Drei Fehler, gefunden beim Test einer Neuinstallation:
- Mitsteuern: Die Verwaltung („Einladen“, Liste der Mitsteuernden) brach mit einem Serverfehler ab, solange das Add-on die Adresse im Heimnetz noch nicht kannte – also genau nach einer frischen Installation über Home Assistant.
- Jukebox: Die Abfrage „was läuft auf den anderen Lautsprechern“ lief ins Leere (zwei Funktionen trugen denselben Namen). Pausierte Lautsprecher und die Leiste „Hierher ziehen“ sind jetzt aktueller.
- TV-Anzeige: Die Wellenform im Fortschrittsbalken wurde wegen eines Skriptfehlers nicht gezeichnet.

## 0.52.2
- Übergangs-Automatik: „Smart“ wird nur noch gewählt, wenn vom neuen Titel auch die einzelnen Taktschläge vorliegen – die braucht Music Assistant dafür. Fehlen sie (Titel läuft zum ersten Mal), wählt JUKEIT bewusst die normale Blende mit passender Länge und schreibt den Grund ins Protokoll.

## 0.52.1
- Lief ein Titel ohne Analyse, wird das Zusatz-Add-on „Klang-Analyse“ jetzt direkt beim Titelwechsel angefragt – dann ist die Analyse bei Music Assistant fertig. Tempo und Tonart erscheinen so kurz nach dem ersten Abspielen.

## 0.52.0
- Tempo und Tonart stehen jetzt auch in der Suche, in Alben, Playlists und Favoriten direkt an jedem Titel, zu dem eine Analyse vorliegt. Die Analyse gilt je Musikdienst: Derselbe Titel kann bei Tidal ein Schild haben und bei Spotify noch nicht.

## 0.51.5
- Schilder in der Warteschlange: Fehlt zu einem Titel die Analyse, fragt die Jukebox alle 2 Minuten erneut und stößt das Zusatz-Add-on „Klang-Analyse“ an (höchstens alle 5 Minuten). So erscheint das Schild kurz nachdem Music Assistant den Titel analysiert hat, statt erst nach dem Neuladen.

## 0.51.4
- Behoben: Die Übergangs-Automatik meldete „Tempo unbekannt“, obwohl das Schild in der Warteschlange ein Tempo zeigte. Sie nutzt jetzt dieselbe Tempo-Angabe wie das Schild, auch wenn zu einem Titel keine Liste der einzelnen Schläge vorliegt.

## 0.51.3
- Schild in der Warteschlange: Die Tonart ist jetzt eingefärbt wie auf dem Camelot-Rad – jede Zahl hat ihren Farbton, Nachbarn sehen sich ähnlich. Der Punkt (Vergleich mit dem Titel davor) entfällt, weil er mit der grünen Hervorhebung (passt zum laufenden Titel) verwechselt wurde.

## 0.51.2
- Behoben: Der grüne Punkt am Schild beachtete nur die Tonart. Jetzt gilt dieselbe Regel wie bei der Hervorhebung: Tonart passt und Tempo höchstens 4 BPM daneben.

## 0.51.1
- Neu in der Warteschlange: Titel, die zum laufenden passen (Tonart nach Camelot, Tempo höchstens 4 BPM daneben), sind grün hervorgehoben – egal wo sie stehen. Der Pfeil daneben setzt so einen Titel mit einem Tipp als Nächstes.

## 0.51.0
- Neu: Schild mit Tempo und Tonart an den Titeln der Warteschlange, z. B. „128 · 9A“. Die Tonart steht im Camelot-Rad, wie in DJ-Programmen (Zahl 1–12, A = Moll, B = Dur). Ein grüner Punkt zeigt, dass ein Titel harmonisch zu dem davor passt, ein orangener, dass er nicht passt. Titel, die Music Assistant noch nicht analysiert hat, haben kein Schild.

## 0.50.1
- Übergangs-Automatik: Kennt JUKEIT das Tempo eines Titels noch nicht, entscheidet jetzt Music Assistant selbst („Smart“ mit eigenem Rückfall auf die normale Blende), statt dass JUKEIT die normale Blende erzwingt. Music Assistant hört den laufenden Titel mit und kennt ihn oft schon, bevor JUKEIT die Daten hat.

## 0.50.0
- Neu: Licht bei Titeln, die Music Assistant noch nicht kennt (erstes Hören). Aus den Bass-Spitzen wird ein Takt geschätzt – einer je Lautsprecher, für alle Lampen dort gemeinsam. Die Farben wechseln damit auf der geschätzten Eins und bei allen Lampen gleichzeitig, statt selten und auseinanderlaufend. Sobald Music Assistant echte Schläge liefert, gelten wieder die.

## 0.49.0
- Neu: Blueprints für die Skripte aus Home Assistant (Lichteffekt bei Songwunsch, Vordrängeln und Getränk, „Party an“, „Party aus“). Unter ⚙ → Einrichtung steht neben jedem Skript-Feld „Vorlage ↗“: Das öffnet Home Assistant mit der Import-Maske, dort wählst du Lampen oder Fernseher aus. Die alten Textvorlagen in `lichteffekte` und `vorlagen` entfallen dafür.

## 0.48.0
- Die Add-on-Konfiguration ist aufgeräumt: von 57 Optionen bleiben 10. Alles andere stellst du in der Jukebox ein (⚙ → Einrichtung, ⚙ → Party, „Lampen einstellen“). Die bisherigen Werte wurden mit 0.47 übernommen; wer 0.47 übersprungen hat, bekommt sie beim ersten Start aus dem Supervisor nachgereicht.
- Licht-Seite: Der Knopf „Auf Add-on-Konfiguration zurücksetzen“ entfällt, der Untertitel nennt jetzt Govee, WLED und Hue.

## 0.47.1
- Behoben: 0.47.0 startete nicht (Fehler im Umzug der Einstellungen).

## 0.47.0
- Umzug der Einstellungen: Werte aus der Add-on-Konfiguration werden einmalig in die Jukebox übernommen (Einrichtung, Licht, Party-Name). Vorbereitung dafür, dass die Add-on-Konfiguration in der nächsten Fassung fast leer wird. Bitte diese Fassung einmal starten, bevor du weiter aktualisierst.

## 0.46.1
- Einrichtung: Die Liste der Benachrichtigungen zeigt die Gerätenamen aus Home Assistant, eingeschaltete stehen oben.

## 0.46.0
- Neu: „Lampen einstellen“ hat den Abschnitt „Weitere Licht-Geräte“ – DMX, WLED mit Audio Sync, Lampen aus Home Assistant, Hauptschalter, Licht-Profil und Strobe-Zeiten. Damit steht alles zum Licht an einer Stelle. Nach dem Speichern startet nur das betroffene Gerät neu. Bestehende Werte aus der Add-on-Konfiguration bleiben erhalten.

## 0.45.0
- Neu: Reiter „Einrichtung“ in den Einstellungen der Jukebox. Party-Lautsprecher, Benachrichtigungen, Getränke, „Party an → TV-App starten“ und die Skripte werden dort aus Listen ausgewählt statt in der Add-on-Konfiguration eingetippt. Was in der Jukebox steht, gilt; die Add-on-Konfiguration ist dafür nur noch der Startwert. Bestehende Werte bleiben erhalten.

## 0.44.5
- Neu: „Licht im Takt“ hat je Lautsprecher einen eigenen Schalter mit eigener Stimmung (Party/Lounge). Bisher schaltete ein Knopf alle Lampen in allen Räumen zusammen.

## 0.44.4
- Behoben: Derselbe Favorit konnte doppelt in der Liste stehen (einmal vom Anbieter, einmal aus der Bibliothek). Vorhandene Doppelte werden beim nächsten Öffnen zusammengeführt.

## 0.44.3
- Add-on-Konfiguration: Bei jeder Option, die auch in der Jukebox eingestellt wird, steht jetzt dabei, welche Stelle gilt (Adresse, Token, Party-Player, Govee-Licht).

## 0.44.2
- Add-on-Konfiguration: „Party-Name“ und „Abstimmung überspringt Songs“ sind als Startwerte gekennzeichnet (geändert wird beides in der Jukebox); der Party-Name ist kein Pflichtfeld mehr.

## 0.44.1
- Texte der Add-on-Konfiguration aktualisiert: Benachrichtigungen (auch für Mitsteuer-Anfragen), Licht-Schalter (alle Lampen, hängt am Party-Plugin), Hinweis auf „Lampen einstellen“ in der Jukebox, Party-Player und Mitsteuerer.

## 0.44.0
- Neu: Die Übergangs-Automatik nutzt Intro und Ausklang. Klingt ein Titel ohne Gesang aus und beginnt der nächste ohne Gesang, wird die Blende länger (bis 8 s). Braucht die Klang-Analyse beider Titel; ohne sie bleibt es bei deiner Standard-Dauer. Bei passendem Tempo blendet weiterhin „Smart“ von Music Assistant.

## 0.43.9
- Der Schalter „Party-Plugin“ steht jetzt ganz oben im Reiter „Party“.

## 0.43.8
- Neu: Ist das Party-Plugin ausgeschaltet, ist alles rund ums Licht ausgeblendet (Licht-Knopf am Lautsprecher, „Lichteffekte“, „Lampen einstellen“) und „Licht im Takt“ wird ausgeschaltet.

## 0.43.7
- TV-App 0.1.17 liegt bei: startet über „Party an“, und ohne Startton (der Fernseher zog sonst den Ton von der Soundbar zu sich).

## 0.43.6
- Behoben: „Party an → TV-App starten“ öffnete die App auf Android-TV-Boxen nicht. Der Start läuft jetzt über den Link `jukeit://tv` (braucht TV-App 0.1.16).

## 0.43.5
- Behoben: Der Signal-Knopf in der Einladung übergibt den Text jetzt richtig (direkt ab App 3.12.1, davor über das Teilen-Menü).

## 0.43.4
- Neu: Mitsteuerer erscheinen auf der TV-Anzeige bei den Teilnehmern, solange ihre Jukebox offen ist.

## 0.43.3
- Behoben: In der Android-App führten die Knöpfe WhatsApp, Telegram und Signal zu „Webseite nicht verfügbar“.
  Ab App-Fassung 3.12 öffnen sie die jeweilige App; dazu gibt es dort „Andere App …“ mit dem Teilen-Menü von Android.
  Ältere App-Fassungen zeigen stattdessen einen Hinweis, QR-Code und „Adresse kopieren“.

## 0.43.2
- Einladung zum Mitsteuern: die drei Knöpfe zeigen die Zeichen von WhatsApp, Telegram und Signal.

## 0.43.1
- Einladung zum Mitsteuern: direkte Knöpfe für WhatsApp, Telegram und Signal. Das allgemeine Teilen-Menü liegt jetzt
  hinter „Andere App …“ und öffnet sich nicht mehr von selbst.

## 0.43.0
- Neu: „Einladung zum Mitsteuern teilen“ unter ⚙ → Mitsteuern. Öffnet das Teilen-Menü des Handys und zeigt die
  Adresse zusätzlich als QR-Code und zum Kopieren. Hinein kommt weiterhin nur, wem der Gastgeber es erlaubt.

## 0.42.1
- Behoben: „Entfernen“ unter ⚙ → Mitsteuern wirkt jetzt sofort. Bisher konnte ein entfernter Mitsteuerer weitersteuern,
  bis er die Seite neu lud. Die Verbindung wird jetzt getrennt und sein Gerät springt zurück zur Anmeldeseite.

## 0.42.0
- Neu: Das Band „… spielt …“ hat einen zweiten Knopf „Verbinden“. Er lässt den gewählten Lautsprecher mitspielen
  (Gruppe), statt die Musik herüberzuziehen. Er erscheint nur, wenn die beiden Lautsprecher zusammenspielen können.

## 0.41.0
Sicherheit:
- Befehle von fremden Webseiten werden abgelehnt. Bisher konnte eine Seite im Internet, die du im Browser öffnest,
  im Hintergrund Befehle an JUKEIT schicken (solange keine Gastgeber-PIN gesetzt war). Seiten aus dem Heimnetz,
  Apps und Home Assistant sind nicht betroffen.
- Gäste-Ereignisse haben ein Limit je Gerät (z. B. höchstens 2 Getränke und 10 Wünsche pro Minute).
- Der Fernseher kann nur noch Lautsprecher melden, die Music Assistant wirklich kennt.
- Die Weiterleitung zu Music Assistant liefert nur noch Bilder; die Sonos-Abfrage ist nur für Gastgeber und Mitsteuerer.
- Gastgeber-PIN: nach 15 falschen Versuchen in 10 Minuten (egal von welchem Gerät) 5 Minuten Pause.
- Neu: Gastgeber-Schlüssel. Eine zweite, lange Kennung (12 Zeichen), mit der der Gastgeber immer hineinkommt – auch
  während einer PIN-Sperre. Wird beim Festlegen der PIN einmal angezeigt; neu erzeugen unter ⚙ → Gastgeber-PIN.

## 0.40.1
- Übergangs-Automatik: Das Tempo des laufenden Titels fehlte oft („Tempo unbekannt“), weil Music Assistant es nur
  beim nächsten Titel mitliefert. Die Automatik merkt es sich jetzt, dadurch gibt es wieder mehr Smart-Übergänge.
- Übergangs-Automatik: Beginnt der nächste Titel sofort mit Gesang, gibt es statt „kein Übergang“ einen kurzen von
  3 Sekunden. Der harte Schnitt hatte in Music Assistant zur Folge, dass auch der Übergang danach ausfiel.

## 0.40.0
- Neu: nutzt die Werte, die Music Assistant ab 2.11 je Titel mitliefert. Die Energie-Stufe (1–10) bestimmt das
  Licht-Profil, wenn keine Musikrichtung bekannt ist. Autoplay-Titel werden über das Kennzeichen von Music Assistant
  erkannt statt durch Beobachten. Ältere Fassungen von Music Assistant arbeiten weiter wie bisher.
- Übergangs-Automatik: schreibt die Tonarten beider Titel (Camelot) ins Protokoll – noch ohne Einfluss auf die Wahl.

## 0.39.0
- Neu: Party an → TV-App starten. Wird das Party-Plugin in der Jukebox von aus auf an geschaltet und ist der Fernseher
  an, startet die JUKEIT-TV-App auf der eingetragenen TV-Box. Ein Neustart von Fernseher, Box oder Add-on löst nichts aus.
  Einrichtung in der Add-on-Konfiguration (TV-Box, Fernseher), braucht Home Assistant.
- Neu: eigene Skripte bei „Party an“ und „Party aus“.

## 0.38.0
- Neu: „Hierher ziehen“. Spielt der gewählte Lautsprecher nichts, aber ein anderer schon, zeigt die Jukebox über der
  Fußleiste, was dort läuft. Ein Knopf holt die Musik samt Warteschlange auf den gewählten Lautsprecher; Tippen auf
  den Text wechselt stattdessen zu dem Lautsprecher, der spielt.

## 0.37.0
- Neu: Drei Rollen. **Gastgeber** (PIN oder über Home Assistant) darf alles. **Mitsteuerer** dürfen Musik suchen und
  einreihen, Play/Stopp, vor/zurück, Lautstärke und die freigegebenen Schalter – keine Einstellungen, kein
  Lautsprecherwechsel. **Gäste** nutzen Party-Seite und TV-Anzeige.
- Neu: Mitsteuern anfragen. Wer die Jukebox ohne PIN öffnet, kann anfragen; der Gastgeber erlaubt oder lehnt ab –
  per Knopf in der Handy-Benachrichtigung oder oben in seiner Jukebox. Die Erlaubnis gilt 24 Stunden und lässt sich
  unter ⚙ → Mitsteuern wieder entfernen.
- Neu: Die Einrichtung fragt als vierten Schritt nach der Gastgeber-PIN (überspringbar). Ohne PIN erinnert die
  Jukebox einmal am Tag daran.
- Sicherheit: Befehle von Gästen und Mitsteuerern werden vor der Weitergabe an Music Assistant strenger geprüft.

## 0.36.0
- Neu: Geführter erster Start. Nach der Installation führt JUKEIT in drei Schritten durch die Einrichtung
  (Music Assistant finden, Token einfügen und sofort prüfen, Lautsprecher und Party-Name wählen).
  Kein Eintrag in der Add-on-Konfiguration und kein Neustart mehr nötig.
- Bestehende Installationen bleiben unverändert: Was in der Konfiguration steht, gilt weiter.
- Startseite: Hinweis auf Home Assistant und Music Assistant als Grundlage, kein offizielles Projekt, mit KI-Unterstützung entwickelt.

## 0.35.0
- **Neuer Name: JUKEIT** – das Projekt heißt jetzt JUKEIT (früher Party-Jukebox). Geändert sind nur die sichtbaren Namen in Add-on, Seiten, Apps und Anleitung. Kennung des Add-ons, Einstellungen, Schalter und Sensoren in Home Assistant bleiben wie sie sind.

## 0.34.2
- **Aufgeräumt** – Beispiele und Erklärtexte neutral gefasst (Beispiel-Adressen, Raum- und Gerätenamen); keine Änderung an der Bedienung. Herkunft der Klänge im README vermerkt.

## 0.34.1
- **„Nur Bass-Beat“ reagiert jetzt wirklich nur auf Bass-Schläge** – vorher blitzte der Effekt aufs Takt-Raster, das auch in leisen Stellen weiterzählt. Jetzt gibt es einen Impuls nur, wenn der Pegel der tiefsten Töne plötzlich hochspringt (Bassdrum) und laut genug ist.

## 0.34.0
- **Neuer Effekt „Nur Bass-Beat“** – die Lampe leuchtet ruhig in der Takt-Farbe und pulsiert ausschließlich auf die Schläge eines laufenden Bass-Beats. Lautstärke, Gesang, Höhen und einzelne Spitzen bewegen nichts; in ruhigen Stellen steht das Licht still.

## 0.33.0
- **Lounge-Modus fürs Takt-Licht** – der Licht-Knopf in der Lautsprecherliste hat jetzt drei Stufen: Aus → Party → Lounge. In „Lounge“ behalten alle Lampen ihren Effekt, aber weich: sanftes An- und Abschwellen im Takt statt harter Schläge, nie dunkel und nie grell, Farben blenden über und wechseln seltener, kein Strobe.

## 0.32.1
- **Takt-Licht lief nicht mehr** – Fehler aus 0.31.0 behoben: Die neue Hue-Anbindung benutzte intern denselben Namen wie der Farbton der Lampen, dadurch stürzte die Bild-Berechnung aller Lampen ab, sobald Musik lief.
- **Abstürze werden sichtbar** – stürzt die Bild-Berechnung einer Lampe ab, steht das jetzt im Protokoll und sie startet nach 5 s von selbst neu.

## 0.32.0
- **Favoriten-Listen sortieren und filtern** – in jeder Favoriten-Liste (Titel, Alben, Künstler, Playlists …) gibt es unter dem Suchfeld Knöpfe: „A–Z“, „Zuletzt hinzugefügt“ und je Anbieter (Tidal, Spotify …). Alles wirkt zusammen mit der Suche; die Sortierung bleibt gemerkt.

## 0.31.0
- **Philips Hue so schnell wie Govee** – auf der Licht-Seite gibt es die Paket-Form „Philips Hue – Entertainment-Bereich“. Die Jukebox sendet dann 20 Bilder pro Sekunde direkt an einen Entertainment-Bereich der Hue Bridge (alle Effekte inkl. Strobe). Einmalig koppeln: IP der Bridge eintragen, „Mit Hue Bridge koppeln“, Knopf an der Bridge drücken.
- **Vorrang fürs Takt-Licht** – Feld „Hue: währenddessen ausschalten“: Dieser Schalter aus Home Assistant (z. B. Licht-Sync der Sync Box) wird ausgeschaltet, solange das Takt-Licht läuft, und danach wieder eingeschaltet.

## 0.30.0
- **Räume: „Dauerhaft aus“** – Tippen auf das Schloss fragt jetzt: für die eingestellte Zeit sperren oder dauerhaft aus. Dauerhaft gesperrte Räume treten nie von selbst bei, bis du das Schloss wieder antippst.

## 0.29.1
- **WLED-Streifen in Teilen** – neue Felder „WLED: erste LED“ und „WLED: Anzahl LEDs“ auf der Licht-Seite. Damit wird jeder Abschnitt eines Streifens eine eigene Lampe (gleiche IP, anderer Bereich) mit eigenem Effekt und eigener Richtung.

## 0.29.0
- **WLED-Streifen mit den Effekten der Jukebox** – auf der Licht-Seite gibt es die neue Paket-Form „WLED-Streifen“. Die Jukebox rechnet dann das Bild selbst und schickt jeder LED ihre Farbe (Puls, Welle, Spektrum, Balken, Strobe, Raum-Farbe – alle Regler wie bei Govee). Die LED-Anzahl fragt das Add-on beim Streifen ab; „Segmente“ ist nur die Feinheit des Bildes. WLEDs eigenes Audio Sync zu diesem Streifen bleibt dann aus.

## 0.28.2
- **Strobe auch bei Schlager-Remixen** – Titel mit „Remix“, „Extended“ o. ä. und Schlager-/Party-Richtung stroben wieder (eigenes Profil „Schlager-Remix“).
- **Gelbe Strobe-Marken nur, wo wirklich gestrobt wird** – in der Wellenform (Jukebox und TV) erscheinen sie nur noch bei Titeln, bei denen das Licht strobt.

## 0.28.1
- **Strobe nur noch bei elektronischer Musik** – bei Schlager/Party, Pop, Rock und unbekannter Richtung strobt das Licht nicht mehr.

## 0.28.0
- **Übergangs-Automatik achtet auf Gesang** – beginnt der neue Titel sofort mit Gesang (ohne Intro), gibt es keinen Übergang: der alte Titel läuft aus, der neue setzt direkt ein. Erkannt wird das über die Gesangs-Kurve der Klang-Analyse (erste 3 Sekunden).

## 0.27.1
- **Übergangs-Automatik ohne Aussetzer** – die Automatik schaltet jetzt die allgemeine Übergangs-Art um (wirkt ohne Neustart beim nächsten Übergang) statt die des Lautsprechers (das startete die Wiedergabe jedes Mal neu, ca. 5 s Stille).

## 0.27.0
- **Übergänge: neue Wahl „Auto“** – lange auf den Übergangs-Knopf drücken → „Auto“. Die Jukebox wählt dann für jedes Titelpaar selbst: Smart, wenn das Tempo beider Titel passt (höchstens 6 % Abstand, auch halbes/doppeltes Tempo), sonst Standard. Aus, Standard und Smart bleiben wie bisher und schalten die Automatik ab; der An/Aus-Knopf behält die Wahl.

## 0.26.4
- **„Lampen einstellen“ sitzt richtig** – die Schaltfläche in den Einstellungen ist jetzt mittig beschriftet wie die anderen.

## 0.26.3
- **Wellenform auch auf der TV-Seite von Home Assistant** – die Wellenform-Abfrage findet den laufenden Titel jetzt selbst über den Namen des Lautsprechers und darf von der Home-Assistant-Seite aus gefragt werden.

## 0.26.2
- **„Als Nächstes“ sagt ehrlich, wo der Titel landet** – hat Music Assistant den nächsten Titel schon vorbereitet (grob ab der Mitte eines Liedes), meldet die Jukebox „Kommt als Übernächstes“.

## 0.26.1
- Diagnose: jeder Wellenform-Abruf (Jukebox und TV) steht mit Ergebnis im Protokoll.

## 0.26.0
- **Govee-Licht: deutlicheres Pulsieren** – das Spektrum pulsiert jetzt mit dem Schlag (vorher blieb es bei durchlaufender Musik dauernd hell); Grundleuchten bei Lampen mit Raumfarbe von 28 % auf 14 % gesenkt, Bänder klingen schneller ab.
- **Licht-Seite: „Abklingen“** – je Lampe einstellbar, wie schnell es nach dem Schlag wieder dunkel wird (60–600 ms).

## 0.25.1
- Diagnose: `viz_probe: vorab` – prüft einmalig, ob sich die nächsten Titel einer laufenden Warteschlange vorab bei Music Assistant abrufen lassen (Vorbereitung für einen größeren Vorrat in der Handy-App). Ergebnis steht im Protokoll.

## 0.25.0
- **TV-Anzeige: Wellenform im Fortschrittsbalken** – wie in der Jukebox, mit gelben Strichen an den Strobe-Stellen. Bei Radio, Podcast und TV-Ton bleibt der normale Strich.
- **Wellenform erscheint früher** – ist sie bei einem neuen Titel noch nicht berechnet, fragen Jukebox und TV alle 15 Sekunden nach (vorher alle 2 Minuten).

## 0.24.0
- **Licht-Seite: Strobe einstellbar** – je Lampe „Strobe-Länge“ (ganzer Aufbau oder nur die letzten 1–16 Sekunden vor dem Einsatz) und „Strobe verschieben“ (−2000 … +2000 ms, Minus = früher).

## 0.23.0
- **Licht-Seite** – Govee-Lampen selbst einstellen, ohne die Add-on-Konfiguration: Jukebox → ⚙ → „Lampen einstellen“ (oder `licht.html`). Je Lampe: Effekt, Effekt ohne Bass-Beat, Farbe (eigene / Raumfarbe / Gegenfarbe), Richtung (normal / umgedreht / gespiegelt), Grundleuchten, Schlag-Stärke, Feinabgleich, Strobe, Lautsprecher, IP, Segmente, Lampe in Home Assistant, Paket-Form, Auffrischen des Echtzeit-Modus. Dazu Testmuster, Lampe hinzufügen/entfernen und der Schalter „Licht im Takt“.
- Gespeichert wird sofort angewendet: nur die geänderte Lampe startet kurz neu (kein Add-on-Neustart, kein Testmuster).
- Mit dem ersten Speichern gelten die Einstellungen der Seite statt der Lampen-Zeilen in der Add-on-Konfiguration; „zurücksetzen“ macht das rückgängig.
- Neu einstellbar: **Grundleuchten** (wie hell die Lampe zwischen zwei Schlägen bleibt) und **Schlag-Stärke** je Lampe.

## 0.22.4
- **Govee-Licht, „welle“ mit Raumfarbe:** der Schlag hebt die Fläche jetzt bis zur vollen Helligkeit an (vorher nur bis 55 %), Grundleuchten etwas tiefer – das Pulsieren ist deutlich sichtbar, ohne dass die Lampe ausgeht.

## 0.22.3
- **Govee-Licht: `+halten20`** – hinter `+halten` kann eine Sekundenzahl stehen: der Echtzeit-Modus wird dann nur so selten aufgefrischt (z. B. alle 20 s statt alle 2 s).

## 0.22.2
- **Govee-Licht: kein Zucken alle 2 Sekunden mehr** – „Echtzeit-Modus an“ wird nur noch bei der ersten Lampe regelmäßig wiederholt. Weitere Lampen bekommen es nur beim Start; wer es braucht (Lampe fällt nach ein paar Sekunden aus dem Takt-Licht), hängt `+halten` an die Paket-Form, z. B. `standard+halten`.

## 0.22.1
- **Govee-Licht, Effekt „spektrum“ weicher** – Grundleuchten statt fast aus zwischen den Schlägen, Ausschläge klingen langsamer ab.
- **Govee-Licht, Effekt „welle“ mit Raumfarbe weicher** – die Fläche glimmt zwischen den Schlägen heller, statt fast auszugehen.

## 0.22.0
- **Govee-Licht: Raumfarbe** – Lampen am selben Lautsprecher können die Farbe gemeinsam wechseln (10. Feld „Farbe“: `raum`, oder `gegen` für die Gegenfarbe). Das Spektrum zeigt dann einen engen Farbverlauf um die Raumfarbe statt des Regenbogens.
- **Govee-Licht: spiegeln** – im Feld „umdrehen“ jetzt auch `spiegeln`: das Bild wird an der Mitte gespiegelt. Für Lampen, die als Rahmen oder Bogen hängen (beide Enden unten, Mitte oben).

## 0.21.0
- **Govee-Licht: Paket-Form je Lampe** – nicht jedes Modell versteht dieselbe Form des Echtzeit-Pakets. In „weitere Lampen“ ein 9. Feld „Paket-Form“: `standard` (wie bisher), `razer`, `dreams`, `v2`, sowie ohne Echtzeit-Modus `app` (Segment-Befehl der Govee-App, langsam) und `ganz` (ganze Lampe in einer Farbe). Zum Ausprobieren lässt sich die Form im laufenden Betrieb umschalten.

## 0.20.0
- **Wellenform im Fortschrittsbalken** – die Jukebox zeigt beim laufenden Titel die Wellenform statt des Strichs (antippen/ziehen spult wie bisher). Gelbe Striche darunter markieren die Stellen, an denen das Licht strobt. Bei Radio, Podcast und TV-Ton bleibt der normale Strich.

## 0.19.4
- Govee-Licht: Kein Strobe mehr vor Stellen, an denen der Bass nur dünner wird. Vor dem Einsatz muss er wirklich abgeschaltet sein (in den letzten 4 s einmal unter 18 %).

## 0.19.3
- Govee-Licht: Nach dem Spulen im Titel passten Strobe, Eins und Gesangs-Kurve nicht mehr – der Takt-Abgleich galt weiter für die alte Stelle. Er erkennt das Spulen jetzt und rastet neu ein (bis dahin gilt die ungefähre Stelle von Music Assistant).

## 0.19.2
- Govee-Licht: **Strobe auch vor einem Bass-Einsatz.** Mit der Analyse von Music Assistant erkennt das Add-on das typische Muster elektronischer Musik: Bass setzt mindestens 4 s aus, oben läuft es weiter, dann knallt der Bass wieder rein. Geblitzt wird die letzten 4 Takte davor, Ende genau auf dem Einsatz. (Bisher nur, wenn die Gesamt-Lautstärke gleichmäßig anstieg – das kam selten vor.) Das Protokoll nennt beide Arten von Stellen und zeigt die Bass-Kurve.

## 0.19.1
- Govee-Licht: Stand die Lampe vorher auf einem Weißton (Farbtemperatur), zeigte sie im Echtzeit-Modus nur zwei Weißtöne. Sie wird jetzt beim Start in den Farb-Modus geschaltet.
- Licht: Ist der Lautsprecher, dem ein Licht folgt, ausgeschaltet, wird nicht mehr jede Minute vergeblich gruppiert (Protokoll bleibt ruhig).

## 0.19.0
- **Govee-Licht nutzt die fertige Klang-Analyse von Music Assistant** – wenn sie als Datei unter `/share/ma_analyse/analyse.db` liegt (dort legt sie ein optionales Helfer-Add-on ab; ohne die Datei bleibt alles wie bisher):
  - **Echte Taktanfänge** statt geschätzter Eins. Dazu gleicht das Add-on die empfangenen Schläge mit der Analyse ab und kennt die Stelle im Titel auf Millisekunden genau.
  - **Echte Gesangs-Kurve** für das Lauflicht im Effekt `welle` – Gitarre oder Synth lösen es nicht mehr aus.
  - Strobe-Stellen aus der Wellenform sitzen mit dem Abgleich genau.
  - Sehr akustische, ruhige Titel bekommen das Profil „Ruhig“.
  - Fehlt die Analyse für einen Titel, geht das Ereignis `party_jukebox_analyse_fehlt` an Home Assistant.
- Das Add-on darf dafür den Ordner `share` lesen (nur lesen).

## 0.18.1
- Diagnose `viz_probe: ana` gründlicher: vollständige Befehlsliste von Music Assistant und alle Felder des Titels.

## 0.18.0
- **Govee-Licht: eigener Lautsprecher je Lampe** – in „weitere Lampen“ ein 8. Feld „Lautsprecher“. So folgt z. B. das Wohnzimmer dem einen und der Fitnessraum einem anderen Lautsprecher; Wellenform, Profil und Strobe gelten je Lautsprecher getrennt. Der Licht-Knopf erscheint in der Lautsprecherliste bei jedem dieser Lautsprecher.

## 0.17.1
- Licht-Profile: Kennt der Anbieter keine Musikrichtung, entscheidet notfalls der Titel (z. B. „Malle“, „Party“ → Schlager/Party).

## 0.17.0
- **Govee-Licht: Profile nach Musikrichtung.** Das Add-on liest je Titel die Richtung (vom Anbieter, z. B. „Schlager, Pop“) und das Tempo aus Music Assistant und wählt ein Licht-Profil: Elektro, Schlager/Party, Pop, Rock, Hip-Hop, Ruhig oder Standard. Das Profil bestimmt Farbfolge, Farbwechsel (jeder / jeder 2. / jeder 4. Takt), Blitz-Stärke, Nachklingen und ob Strobe erlaubt ist. Remix/Extended-Fassungen zählen als tanzbar. Neue Option „Profil“ (auto oder fest). Das Protokoll nennt je Titel das gewählte Profil und den Grund.

## 0.16.3
- Diagnose: `viz_probe: ana` schreibt ins Protokoll, welche Klang-Werte (Sonic Analysis u. a.) Music Assistant je Titel herausgibt (Vorbereitung: Licht-Profile nach Stil/Stimmung).

## 0.16.2
- Govee-Licht: **Takt-Erkennung (4/4) sicherer** – setzt der Bass nach einer Pause wieder ein, gilt dieser Schlag sofort als Eins (statt sie erst über viele Takte zu erraten). Farbwechsel liegt damit nach jedem Break wieder auf der Eins.
- Effekt `welle`: Ohne Bass-Beat glimmt die Fläche heller, damit der Farbwechsel im Takt sichtbar bleibt (Aufblitzen bleibt aus).

## 0.16.1
- Govee-Licht: Strobe aus der Wellenform endet einen Takt früher (um 2 s vorgezogen, neue Option „Strobe vorziehen“).
- Alle Govee-Lampen blitzen im Strobe jetzt **gleichzeitig** (vorher teils abwechselnd, weil jede für sich gezählt hat).
- Aufblitzen auf die Schläge (Effekte `puls` und `welle`) nur noch, solange wirklich ein Bass-Beat läuft – setzt er aus, hört das Pulsieren auf.

## 0.16.0
- **Govee-Licht: Strobe aus der Wellenform.** Music Assistant kennt die Wellenform jedes Titels (die Balken über der Zeitleiste). Das Add-on liest sie beim Titelstart, sucht die Aufbauten (Balken steigen über mehrere Sekunden gleichmäßig an) und blitzt **während des Aufbaus** – Schluss ist genau auf dem Einsatz. Ein bloßer Sprung (leise Strophe → voller Refrain) löst nichts aus. Alle Govee-Lampen blitzen gemeinsam. Gibt es für einen Titel keine Wellenform, gilt weiter das Mithören. Das Protokoll zeigt je Titel die gefundenen Stellen und die Wellenform als Ziffernzeile.

## 0.15.4
- Diagnose: `viz_probe: wave` schreibt ins Protokoll, was Music Assistant als Wellenform des laufenden Titels liefert (Vorbereitung: Strobe-Stellen im Voraus aus der Wellenform lesen).

## 0.15.3
- Effekt `welle`: Das **Lauflicht hängt jetzt am Gesang** statt an den Schlägen – jeder Einsatz der Stimme schickt einen Impuls los, kräftiger Gesang läuft schnell, leiser langsam, ohne Gesang kein Lauflicht. Das Pulsieren der Fläche bleibt auf den Schlägen, das Funkeln auf den Höhen.

## 0.15.2
- Effekt `welle`: Setzt der Ton fast ganz aus, läuft das Lauflicht langsamer (bis auf ein Fünftel), nur noch die Eins schickt einen Impuls los und die Fläche pulsiert kaum noch. Kommt die Musik zurück, startet das Lauflicht genau auf dem nächsten Schlag neu – mit vollem Tempo.

## 0.15.1
- Govee-Licht: Strobe läuft länger (Standard 8 s statt 4 s, neue Option „Strobe-Dauer“).
- Effekt `welle`: Die ganze Fläche pulsiert jetzt zusätzlich auf jeden Schlag.
- Bass-Beat-Erkennung: zwei Schwellen, damit sie an der Grenze nicht alle paar Sekunden hin- und herspringt.

## 0.15.0
- **Govee-Licht: mehrere Lampen, jede mit eigener Rolle.** Neue Option „weitere Lampen“ – je Zeile IP, Segmentzahl, Effekt, HA-Entität, Feinabgleich. Jede Lampe meldet sich als eigenes Licht-Gerät an und zeigt ihren eigenen Effekt.
- **Neuer Effekt `welle`** (Bass-Welle + Funkeln) für Flächen mit vielen Segmenten: Jeder Schlag schickt einen Lichtimpuls durch alle Segmente (die Eins kräftiger), bei Höhen blitzen einzelne Segmente weiß auf.

## 0.14.4
- Govee-Licht: **Bass-Beat-Erkennung neu**. Statt „Bass leiser als gewohnt“ zählt jetzt, ob die Bassdrum wirklich läuft (der Bass springt im Sekundentakt auf und ab). Läuft sie: Blitzen + Farbwechsel. Ruhige Stelle oder nur Gesang: der zweite Effekt (z. B. Ampel/Equalizer). Einsatz des Beats wird nach 0,25 s erkannt, Aussetzen nach ca. 2 s. Lange ruhige Stellen springen nicht mehr von selbst zurück aufs Blitzen.

## 0.14.3
- Govee-Licht: **Farbwechsel auf der Eins**. Music Assistant liefert nur die Schläge, nicht den Taktanfang – bisher wurde einfach jeder 4. Schlag genommen. Jetzt sucht das Add-on die Eins selbst: die Schlag-Position, auf der in der Musik am häufigsten etwas Neues einsetzt. Das Protokoll zeigt die vermutete Position.

## 0.14.2
- Govee-Licht: **Strobe nur noch nach einem echten Aufbau** – während der Bass-Pause müssen Lautstärke oder Höhen spürbar ansteigen (Trommelwirbel, Riser). Kommt der Bass nach einer ruhigen Stelle einfach zurück, bleibt das Strobe aus. Das Protokoll zeigt bei jeder Bass-Rückkehr, wie stark die Spannung stieg.

## 0.14.1
- Govee-Licht: Der zweite Effekt (z. B. `ampel`) setzt jetzt immer ein, wenn der **Bass aussetzt** – nicht nur bei reinem Gesang. Option heißt jetzt „Effekt, wenn der Bass aussetzt“.

## 0.14.0
- **Govee-Licht: eigener Effekt, solange nur Gesang läuft** (Option „Effekt bei nur Gesang“, z. B. `ampel`): Fallen Bass und Schlagzeug weg, schaltet die Lampe auf diesen Effekt – der Balken folgt dann der Stimme – und danach zurück. Das Protokoll zeigt jede Minute den Bass-Pegel und wie lange nur Gesang lief.

## 0.13.0
- **Govee-Licht wie das DMX-Licht**: neuer Effekt `puls` (ganze Lampe blitzt auf jeden Schlag, Farbe wechselt im Takt) und **Strobe beim Drop** für alle Effekte (Option „Strobe beim Drop“, Standard an; Erkennung wie beim DMX-Licht). Drop-Test: Licht-Knopf in der Lautsprecherliste lange drücken. Der Drop geht auch als Ereignis `party_jukebox_drop` an Home Assistant.

## 0.12.3
- Govee-Licht: Die Lampe fiel nach ein paar Sekunden von selbst aus dem Echtzeit-Modus zurück in ihr eigenes Programm (einfarbig). Der Modus wird jetzt alle 2 s neu angefordert.
- Govee-Licht: neue Option „Lampe in Home Assistant“ – Zustand vorher wird gemerkt und nach Musik-Ende/Licht-Schalter aus wiederhergestellt (war die Lampe aus, geht sie wieder aus).

## 0.12.2
- Govee-Licht: Protokoll zeigt jede Minute, wie viele Segmente im Schnitt leuchten und wie stark der Bass schwankt (Fehlersuche).

## 0.12.1
- Govee-Licht: Der Balken stand nach kurzer Zeit dauernd auf Anschlag (alle Segmente an, eine Farbe). Er folgt jetzt dem Bass statt der Gesamt-Lautstärke und gleicht sich über wenige Sekunden ab – jeder Bassschlag lässt ihn hochspringen.

## 0.12.0
- **Neu: Govee-Licht in Echtzeit** – Govee-Lampen mit Segmenten (z. B. Stehleuchte) als Pegel-Balken, Ampel-Balken oder Spektrum, direkt im Heimnetz (Govees Echtzeit-Modus, ohne Cloud, 20 Bilder pro Sekunde). Optionen „Govee-Licht – …“. In der Govee-App muss „LAN-Steuerung“ an sein.
- Hinweis: Der Balken über Home Assistant (`=balken` in der Lampen-Liste, 0.11.0) läuft bei Govee über die Cloud und bleibt nach wenigen Sekunden stehen – für Govee bitte das neue Govee-Licht nehmen.

## 0.11.0
- **Pegel-Balken für Lampen mit Segmenten** (z. B. Govee-Stehleuchte): in der Lampen-Liste `light.stehleuchte=balken` (Farbe im Takt) oder `=ampel` (unten grün, oben rot). Je lauter, desto mehr Segmente leuchten. Die Segmente werden in Home Assistant selbst gefunden (`light.<name>_segment_001` …); es werden nur die Segmente angesteuert, die sich ändern.

## 0.10.1
- Lampen aus Home Assistant: Zugriff auf Home Assistant klappte nicht („Supervisor-Token fehlt“) – behoben.

## 0.10.0
- **Neu: Lampen aus Home Assistant im Takt** (Shelly RGBW, Govee, Hue … – jede Farb-Lampe aus HA). Option „Lampen aus Home Assistant – Liste“, z. B. `light.stehleuchte, light.sofa`. Farbe wechselt im Takt (Lampen leicht versetzt im Farbkreis), Helligkeit folgt der Lautstärke. Je Lampe höchstens alle 500 ms ein Befehl (einstellbar, je Lampe mit `=1000`). Der Zustand vorher wird gemerkt und bei Musik-Ende oder Licht-Schalter „aus“ wiederhergestellt. Gleicher Licht-Schalter wie DMX/WLED.

## 0.9.0
- **Drop-Ereignis genauer**: `party_jukebox_drop` kommt jetzt im selben Moment wie Strobe und Drop-Geräte (vorher schon beim Eintreffen der Daten, also vor dem Ton) und auch beim Drop-Test von Hand. Neue Daten: `confidence` (0–1), `build_seconds`, `bass_before`, `bass_after`, `player`, `manual`. Die bisherigen Felder (`build_s`, `bass`, `level`, `loud`) bleiben.
- **Farbe/Energie an Home Assistant gebremst und vollständiger**: Farbe (Sensor + Ereignis `party_jukebox_color`, neu mit `beat_count`) höchstens 1× pro Sekunde; `sensor.party_jukebox_energie` über ca. 1 s geglättet, höchstens 2× pro Sekunde statt alle 5 s; Sensoren werden nur bei Änderung gesendet.
- **Neu: `binary_sensor.party_jukebox_licht_aktiv`** – an, solange das Add-on DMX sendet.
- Anleitung: Abschnitt „DMX-Licht: Ereignisse und Sensoren in Home Assistant“ mit Beispiel.

## 0.8.0
- **TV-Helligkeit** für dunkle Räume: Jukebox ⚙ → TV-Helligkeit **Normal · Gedimmt · Nacht**. Gedimmt nimmt Schrift, Cover und QR-Platte zurück und schaltet Glow und unscharfes Cover aus; Nacht dämpft zusätzlich Akzentfarben, Getränke-Ranking und Vollbild-Effekte (kein Farbblitz). Wird gespeichert und gilt für alle TV-Anzeigen (Browser, Samsung-App, Android-Kiosk) – ohne App-Update. Zum Testen `tv.html?dim=dim|night|off`.

## 0.7.1
- **Drop-Test**: Licht-Knopf in der Lautsprecherliste lange drücken löst einen Drop von Hand aus (Strobe, Nebel …) – auch ohne Musik. Im Protokoll steht bei jedem Drop, welche Kanäle geschaltet werden.
- Richtigstellung zu 0.4.1: Der Lautstärke-Sprung kam nicht vom Licht-Gerät (Music Assistant rechnet Mitglieder ohne Lautstärke nicht mit), sondern von einem Lautstärke-Befehl von außen an die Handy-App – behoben in der App 3.10.3.

## 0.7.0
- **DMX-Licht meldet an Home Assistant**: `sensor.party_jukebox_farbe` (aktuelle Farbe als Hex, Attribute `rgb_color`/`hs_color`), `sensor.party_jukebox_bpm`, `sensor.party_jukebox_energie` und bei jedem Farbwechsel das Ereignis `party_jukebox_color`. Damit ziehen andere Lampen (Hue, Govee, Loxone …) per Automation mit.

## 0.6.2
- Der Licht-Schalter sitzt jetzt in der Lautsprecherliste, direkt beim Lautsprecher, dem das Licht folgt (statt unter dem Titel).

## 0.6.1
- Licht ausgeschaltet: beim Start des Add-ons läuft auch kein Testmuster mehr.

## 0.6.0
- **DMX: mehrere Geräte** im selben Universum (`dmx_fixtures`): Licht im Takt, Geräte nur beim Drop (z. B. Nebel) und Geräte nur bei Musik (z. B. Laser).
- **Drop-Erkennung**: Bass einige Sekunden weg (Aufbau), dann schlagartig zurück. Beim Drop: Strobe-Kanal des Lichts für einige Sekunden, Drop-Geräte an und das Ereignis `party_jukebox_drop` in Home Assistant. Nachstellbar über `dmx_drop_build`, `dmx_drop_sensitivity`, `dmx_drop_seconds`, `dmx_drop_cooldown`, `dmx_strobe_value`; jeder Drop steht mit Messwerten im Protokoll.
- **Eigener Licht-Schalter** (`light_switch`): statt des automatisch angelegten Helfers eine eigene Entität verwenden.

## 0.5.0
- **Schalter „Licht im Takt“**: DMX- und WLED-Licht lassen sich im laufenden Betrieb ein- und ausschalten – in der Jukebox (Knopf „Licht“ unter dem Titel) und in Home Assistant über den Helfer `input_boolean.party_jukebox_licht`, den das Add-on selbst anlegt. Aus = es wird nichts mehr gesendet und das Licht-Gerät hängt nicht mehr am Lautsprecher.

## 0.4.1
- **Wichtig:** Hängt ein WLED-/DMX-Licht an einem Lautsprecher, sprang dessen Lautstärke beim Regeln viel zu weit hoch (bis 100 %), weil Music Assistant das Licht als Gruppenmitglied mit Lautstärke 0 mitrechnet. Jukebox und App (ab 3.10.2) regeln jetzt die echten Lautsprecher einzeln; das Licht zählt nicht mehr als Gruppenmitglied.

## 0.4.0
- **WLED im Takt ohne Mikrofon**: Das Add-on schickt WLEDs eigenes „Audio Sync“-Signal, gefüllt mit Lautstärke, Spektrum und Bassschlägen aus Music Assistant. Die eingebauten Musik-Effekte von WLED laufen damit passend zur Musik; An/Aus, Helligkeit und Effekt bleiben in WLED bzw. Home Assistant steuerbar. Einstellungen `wled_*`.

## 0.3.1
- DMX-Licht: Bei Musikpause sendet das Add-on nichts mehr – WLED & Co. lassen sich dann wieder normal (z. B. über Home Assistant) steuern.

## 0.3.0
- **DMX-Licht im Takt** (z. B. Spot auf eine Discokugel): Das Add-on holt Lautstärke, Bassschläge und Takt direkt aus Music Assistant und schickt sie per Art-Net an einen DMX-Knoten im Netz (z. B. ESP32 mit LuxDMX). Kein Mikrofon nötig. Einstellungen `dmx_*`, beim Start läuft ein Testmuster Rot/Grün/Blau/Weiß.

## 0.2.6
- Diagnose-Option `viz_probe`: schreibt mit, welche Licht-/Beat-Daten Music Assistant liefert (Vorarbeit für DMX-Licht).

## 0.2.5
- Neue Playlists werden automatisch Favorit (Start → Favoriten → Playlists). „Meine Playlists“ zeigt die neuesten zuerst.

## 0.2.4
- Listen und Titel-Menü: Der Anbieter (Tidal, Spotify …) steht als kleines Schild fest am Zeilenende und wird bei langen Titeln nicht mehr abgeschnitten.

## 0.2.3
- Playlist: Hinweis, wenn ein Titel schon in der Playlist ist (wird nicht doppelt hinzugefügt).

## 0.2.2
- Warteschlange: Titel (oder „Läuft gerade“) lange drücken → „Zur Playlist“.

## 0.2.1
- Player: Titel antippen öffnet „Zur Playlist“. Die Auswahl ist nach Speicherort gruppiert und zeigt nur passende Dienste (Tidal-Titel → Tidal-Playlists oder Jukebox/MA), je mit „Neue Playlist“.
- Jukebox-Playlists (Music Assistant) erscheinen in den Playlist-Listen aller Profile.

## 0.2.0
- Eigene Playlists: neue Playlist anlegen (Start → „＋ Neue Playlist“), Titel über das Titel-Menü oder den ＋-Knopf im Player hinzufügen, Warteschlange als Playlist speichern, Titel aus eigenen Playlists entfernen.
- Versionsnummern ab jetzt: neue Funktion = mittlere Stelle, Fehlerkorrektur = letzte Stelle.

## 0.1.181
- Radiosender starten ersetzt die Warteschlange (Radio läuft endlos, der Rest käme nie dran). Auch im Player 3.9.73.

## 0.1.180
- Neue App-Version: Benachrichtigung über die HA-App (auch im Autodisplay) an die Handys aus dem Podcast-Push. Option `app_update_package` = App-Kennung, damit Antippen die App öffnet.
- Player 3.9.69–3.9.72: VPN nur bei Nutzung, wartet auf den Tunnel, wechselt nachträglich auf direkt; über VPN im Mobilfunk großer Puffer; Wächter überlebt Neuverbinden; Cover-Download ohne Kollision.

## 0.1.179
- „Zuletzt gespielt“ zeigt auch Radiosender (Radio-Anbieter trotz Konto-Filter).
- Radio: Weiter/Zurück spielt den nächsten/vorigen Lieblingssender (Jukebox und Player 3.9.67 / Android Auto).

## 0.1.178
- Einstellungen → Auto: „Unterwegs VPN nach Hause (WireGuard)“ (Player 3.9.66).
- Player 3.9.66: unterwegs größerer Ausgabepuffer (1,5 s) und ruhigere Takt-Regelung.

## 0.1.177
- App-Meldung, wenn eine andere App den Ton übernimmt (Player 3.9.64: kein Fokus-Ping-Pong mehr).

## 0.1.176
- App-Meldungen für Pause/Stopp von Android (Player 3.9.63).

## 0.1.175
- App-Meldungen: Tiefschlaf ist nur noch ein Hinweis, kein Problem.
- Player 3.9.62: große „Verspätung“ direkt nach Tiefschlaf wird als Neuausrichtung gemeldet, nicht als Hänger.

## 0.1.174
- Fix: TV-Ton wird erkannt, auch wenn MA „spielt“ ohne Titel und mit leerer Warteschlange meldet (Mini-Player war weg).

## 0.1.173
- TV-Modus: Banner der App von der Box auch bei Prime Video; hat Vorrang vor Logos aus dem Netz.

## 0.1.172
- TV-Modus: meldet eine App nur ihren eigenen Namen als Titel (Prime Video), wird er nicht als Sendung gezeigt.

## 0.1.171
- party/tvnow?meta=1 zeigt die Metadaten der TV-App (Fehlersuche).

## 0.1.170
- TV-Modus: −10 s / +30 s (auch ohne Länge, z. B. Prime Video); ohne Länge nur die Laufzeit.
- TV-App meldet alle Metadaten (Protokoll), Apps 0.1.15.

## 0.1.169
- TV-Ton beim Öffnen der Jukebox schneller erkannt.

## 0.1.168
- TV-App 0.1.14: Banner der laufenden App wirklich lesbar; Bild wird nach Add-on-Neustart erneut geschickt.

## 0.1.167
- TV-Modus: liefert eine App kein Bild (z. B. Disney+), zeigt die Jukebox das Banner bzw. Symbol der App von der TV-Box.
- Apps 0.1.13.

## 0.1.166
- TV-Modus: Bild der Sendung (von der TV-App), Spulen am Balken.
- Apps 0.1.12.
- README/Anleitung aktualisiert.

## 0.1.165
- TV-Modus: Play/Pause steuert die TV-Box (party/tvctl) statt die Musik zu starten; Zustand von der TV-App; Musik-Knöpfe und Modi ausgeblendet.

## 0.1.164
- Lautsprecher-Liste: Symbol hinter Cover/Logo ausgeblendet.

## 0.1.163
- Lautsprecher-Liste: Status und Cover auch aus der Warteschlange (pausierte Boxen meldet MA als bereit); TV-Erkennung für alle Boxen mit TV-Eingang, Status „TV-Ton“.

## 0.1.162
- Lautsprecher-Liste: im TV-Modus Sender- bzw. App-Logo statt Symbol.

## 0.1.161
- Lautsprecher-Liste: Cover statt Lautsprecher-Symbol bei Leadern, auf denen etwas läuft.

## 0.1.160
- Musik/TV-Umschalter jetzt in der Lautsprecher-Liste vor dem Haken (nur Boxen mit TV-Eingang).
- TV-Modus: Laufzeit und Restzeit aus der TV-App (party/tvmedia), Balken nur ohne Meldung ausgeblendet, Spulen gesperrt.
- Apps 0.1.11 (TV-App meldet Titel/Position/Länge der laufenden Medien-App).

## 0.1.159
- Musik/TV-Umschalter klein und rund direkt hinter der Gruppe (Note ↔ Fernseher, darunter „Music“/„TV“).
- Fortschrittsbalken im TV-Modus ausgeblendet.

## 0.1.158
- TV-Ton-Knopf sitzt jetzt im Lautstärke-Bereich bei der Box mit TV-Eingang (auch in der aufgeklappten Gruppe); aus Modus-Zeile und „Liste leeren“ entfernt.

## 0.1.157
- Fix: TV-Ton-Knopf im Player wieder sichtbar, „Liste leeren“ funktioniert wieder.

## 0.1.156
- TV-Ton wird jetzt erkannt, auch wenn die Sonos von selbst auf den Fernseher umschaltet: das Add-on fragt die Box direkt (party/sonostv) – Mini-Player zeigt dann TV-Ton

## 0.1.155
- TV-Ton: eigener 📺-Knopf im aufgeklappten Player (bei Boxen mit TV-Eingang); „Liste leeren“ mit TV-Ton auch bei leerer Warteschlange sichtbar
- Jukebox merkt sich das Umschalten auf TV-Ton selbst (MA meldet den TV-Eingang der Sonos nicht immer) – Mini-Player zeigt dann TV-Ton mit „Zurück zur Musik“

## 0.1.154
- Start-Sound spielt auch, wenn das Handy auf lautlos/vibrieren steht (App 3.9.61, Jukebox-App 0.1.10); Grund für einen stillen Start steht in „Meldungen der App“

## 0.1.153
- Hinweis-Leiste („Spielt jetzt: …“) animiert: fliegt federnd herein, Buchstaben erscheinen in einer Welle und schwingen aus, Ausblenden als Welle nach oben; fettere Schrift

## 0.1.152
- TV-Anzeige: feste Lautsprecher (Sonos, Numark …) haben Vorrang; Handys werden nur gezeigt, wenn kein fester Lautsprecher spielt oder pausiert ist

## 0.1.151
- Jukebox: Hörfortschritt bei Podcast-Folgen und Hörbüchern („noch 12 min“ + Fortschrittsbalken, „✓ gehört“). Das Add-on schreibt die Position selbst mit (party/progress), weil MA den Fortschritt nur pro Benutzer liefert

## 0.1.150
- Apps 0.1.9: „created by pivlersmom“ am unteren Bildschirmrand des Startbilds

## 0.1.149
- Animiertes Logo (Jukebox-Bogen) oben links auf der Party-Seite und in der Jukebox
- Icons/Logos werden nicht mehr veraltet aus dem Zwischenspeicher gezeigt
- Apps 0.1.8: „created by pivlersmom“ mittig im Startbild

## 0.1.148
- Jukebox- und TV-App 0.1.7: Update direkt aus der App – die App fragt beim Start das Add-on (apk/versions.json) und installiert neue Versionen selbst
- Neues Logo „Jukebox-Bogen“ (Web-Icons, Jukebox-Seite, Jukebox-App, TV-App inkl. Banner)
- Jukebox-App 0.1.6 und TV-App 0.1.6: bewegtes Logo im Startbild (Balken hüpfen, Farben wandern im Bogen), „created by pivlersmom“, Start-Sound
- Party-Seite: zeigt die laufende Playlist/das Album, „created by pivlersmom“, Start-Sound nach dem ersten Antippen

## 0.1.147
- Neuer Start-Sound (Bass-Wumms + jubelndes Publikum) in App 3.9.60 und TV-App 0.1.5 (TV-App mit kurzem Startbild)
- „created by pivlersmom“ auf der Startseite und im Startbild der Apps
- Warteschlange zeigt, welche Playlist / welches Album / welcher Endless Mix gerade läuft

## 0.1.146
- Start-Sound „Created for you“: App (3.9.59, abschaltbar unter Persönlich → Auto) und TV-App 0.1.4
- TV- und Jukebox-App 0.1.4 zum Herunterladen auf der Startseite

## 0.1.145
- „Hinten anstellen“: Reihenfolge wird positionsunabhängig hergestellt – jeder neue Wunsch landet hinter dem vorherigen (auch im Endless Mix)
- Warteschlange: Zurück-Knopf zur vorher genutzten Seite (auch zurück in den aufgeklappten Player)

## 0.1.144
- Endless Mix: „Hinten anstellen“ hält Wünsche fest in der Liste (MA hat sonst die ganze Liste neu gemischt und Wünsche verworfen) – Wünsche kommen in Wunsch-Reihenfolge vor den Mix
- Autoplay-Wächter mit einer dauerhaften MA-Verbindung (keine Anmeldung alle 5 s im MA-Log)

## 0.1.143
- „Hinten anstellen“ setzt Titel hinter die eigenen Songs – Autoplay-Titel bleiben immer am Ende (auch bei Zufallswiedergabe)
- Add-on merkt sich, welche Titel Music Assistant per Autoplay angehängt hat

## 0.1.142
- Aufgeklappter Player: Knopf oben rechts öffnet direkt die Warteschlange

## 0.1.141
- 🎤 Sprachsuche rechts im Suchfeld – in der Jukebox und auf der Party-Seite (Browser: eingebaute Spracherkennung, App: Google-Spracheingabe)

## 0.1.140
- „Benutzeroberfläche öffnen“ in Home Assistant zeigt wieder die Startseite mit der Auswahl (Jukebox, Party, TV)

## 0.1.139
- Playlist, Album, Künstler, Podcast oder Hörbuch abspielen ersetzt jetzt die Warteschlange – alte Titel bleiben nicht mehr hinten dran

## 0.1.138
- ♥ per langem Druck aufs Cover landet jetzt auch in den persönlichen Favoriten der Person (Startseite → Favoriten)

## 0.1.137
- Radio: Cover lange drücken findet den laufenden Song wieder (Suche lief ins Leere)

## 0.1.136
- Party: Gäste zählen 2 Stunden nach ihrer letzten Aktivität als „dabei“ – für die Mehrheit beim Abwählen und für „Musik geht nie aus“ (auch wenn die Seite zu ist)

## 0.1.135
- Party: Läuft der vorletzte Song, kurzes Banner „Nur noch 2 Songs – jetzt wünschen!“ auf Fernseher und Party-Seite
- Party: „Musik geht nie aus“ – ohne Endlosschleife schaltet sich beim vorletzten Song Autoplay ein (Einstellungen → Party)

## 0.1.134
- Übergang lange drücken: Aus / Standard / Smart, bei Standard die Dauer (1–15 s)
- AI DJ: Tippen = an/aus mit zuletzt gewähltem Moderator, lange drücken = Moderator auswählen

## 0.1.133
- Jukebox: Beschriftung unter den Knöpfen im Player (Song-Radio, Übergang, Qualität, AI DJ, Autoplay)

## 0.1.132
- Party: doppelte Wünsche verhindern – auch gleiche Songs von anderem Dienst oder als Remaster, und was in den letzten 3 Stunden lief (Einstellungen → Party → „Doppelte Songs verhindern“)

## 0.1.131
- Kein Ton mehr auf der Box beim normalen Wunsch

## 0.1.130
- Vordrängeln: kurzes Scratchen, dann Buh einer ganzen Menge – Durchsage entfernt (Option tts_engine entfällt)

## 0.1.129
- Vordrängeln: Buh + Durchsage als eine Ansage (Musik lief danach nicht weiter); läuft sie nach einem Party-Ton nicht wieder, wird fortgesetzt

## 0.1.128
- Vordrängeln: Buh-Konzert und Durchsage „Achtung, Achtung! <Name> hat sich vorgedrängelt!“ auf dem Lautsprecher (TTS aus Home Assistant, neue Option tts_engine)

## 0.1.127
- Party-Töne laufen auf dem Player, den die TV-Anzeige gerade zeigt

## 0.1.126
- Party: Wunsch-Klimpern, Bier-Einschenken und Buh beim Vordrängeln auch auf dem Lautsprecher, der gerade spielt (Einstellungen → Party, abschaltbar)

## 0.1.125
- App: Schalter „Unterwegs per WebRTC verbinden“ (Standard aus = Nabu Casa)

## 0.1.124
- Einstellungen → „Meldungen der App“ (nur in der Android-App): Abbrüche, Aussetzer und Fehler verständlich übersetzt

## 0.1.123
- Podcast-Push: „Jetzt abspielen“ versucht es bis zu 20 s lang (Handy-Lautsprecher wacht evtl. gerade auf)

## 0.1.122
- Radio: Cover lange drücken merkt den laufenden Song als Favorit (statt des Senders); Ring zeigt den Song

## 0.1.121
- Lautsprecher ausblenden greift jetzt; Bereich liegt unter „Persönlich“

## 0.1.120
- Startseite: Reihen rasten mit Abstand zum linken Rand ein

## 0.1.119
- Einstellungen → Persönlich → Lautsprecher: nicht genutzte Lautsprecher pro Profil ausblenden

## 0.1.118
- „Abspielen auf“: spielende Lautsprecher mit animierten Balken statt ▶

## 0.1.117
- Android-App: Einstellungs-Knopf rechts oben (statt des Gäste-Knopfs)

## 0.1.116
- Android-App: Knopf zur Gäste-Seite oben ausgeblendet (bleibt unter Einstellungen → Party)

## 0.1.115
- „Abspielen auf“ auch auf der Seite einer Playlist, eines Albums, Podcasts oder Künstlers

## 0.1.114
- Lautsprecher-Auswahl: ⇄ übergibt die laufende Musik samt Warteschlange an einen anderen Lautsprecher

## 0.1.113
- Abspiel-Menü zeigt „Abspielen auf“ mit allen Lautsprechern (gewählter hervorgehoben, spielende mit ▶) – Ziel direkt dort ändern; Bestätigung nennt den Lautsprecher

## 0.1.112
- Einstellungen → Persönlich: neuer Bereich „Handy im Auto“ (wer bin ich, Podcast-Vorschlag, Adressen der App) für die Android-App

## 0.1.111
- App-Updates: Die Android-App kann neue Versionen aus einem (auch privaten) GitHub-Repository über das Add-on laden (Optionen „App-Updates“)

## 0.1.110
- Fern-Log der Jukebox-App: Ereignisse des Handy-Players erscheinen im Add-on-Protokoll (Fehlersuche)

## 0.1.109
- Jukebox auf dem Echo Show (Silk-Browser): erster Tipp schaltet Vollbild ein

## 0.1.108
- Podcast-Push mit Bluetooth-Sensor als Auslöser: nur noch verbundene Geräte zählen (gekoppelte, aber ausgeschaltete Autos lösten fälschlich aus)

## 0.1.107
- Handy-Player-Status bricht um (zeigt auch die Aussetzer-Zähler der App)

## 0.1.106
- Einstellungen: neuer Reiter „Klang“ für den gewählten Lautsprecher – Klangregelung an/aus, Bass, Mitten, Höhen, Balance, Voreinstellungen aus Music Assistant

## 0.1.105
- Suche mit Profil: Bibliothek wird mit durchsucht (Treffer auch, wenn Spotify gerade gedrosselt ist)
- Neue Podcast-Folgen 2 Stunden auf dem Gerät gemerkt (weniger Spotify-Anfragen)

## 0.1.104
- Logo oben links bewegt sich, solange Musik läuft (drehender Farbschein, leichtes Pochen)

## 0.1.103
- Startseite: Favoriten als waagerechte Reihe wie die anderen Bereiche
- Überschriften der Bereiche größer und mit Farbbalken hervorgehoben

## 0.1.102
- Einstellungen → Handy als Lautsprecher: Format und Verbindungsweg (direkt / WebRTC / Nabu Casa) gut lesbar; „Name des Players“ statt veraltetem „Einrichten / anmelden“

## 0.1.101
- Mini-Player: Cover auch unterwegs (Bild-Adresse des Players wird über das Add-on geladen); bei Podcasts/Hörbüchern steht der Name darunter

## 0.1.100
- Sendspin-Weiterleitung (/sendspin): Handy-Player der Android-App funktioniert auch unterwegs über Nabu Casa, ohne VPN

## 0.1.99
- Podcast-Push: Equalizer-Symbol in Logo-Farbe (Pink)

## 0.1.98
- Podcast-Push: Party-Jukebox-Logo als großes Symbol, Podcast-Symbol in der Statusleiste (Android)

## 0.1.97
- Podcast-Push: solange Android Auto/CarPlay aktiv ist, zusätzlich jede Stunde prüfen

## 0.1.96
- „Podcasts für dich“ wird 12 Stunden gemerkt (weniger Suchanfragen an Spotify)

## 0.1.95
- Podcast-Push: immer die wirklich neueste Folge (nach Datum, sonst Folgennummer); „Jetzt prüfen“ schickt die aktuellste Folge auch wenn schon gehört

## 0.1.94
- Push bei neuen Podcast-Folgen pro Person: einmal prüfen, wenn Android Auto/CarPlay aktiv wird; Benachrichtigung mit Cover und „Jetzt abspielen“
- Anleitung: Auslöser für Android Auto, Bluetooth und CarPlay

## 0.1.93
- „Neue Podcast-Folgen“: schon gehörte Folgen werden ausgeblendet

## 0.1.92
- Startseite: „Neue Podcast-Folgen“ zeigt ohne Folge der letzten 7 Tage die neueste Folge je Podcast
- Neue Reihe „Podcasts für dich“ (ähnlich wie die eigenen Lieblings-Podcasts), in der Reihenfolge einstellbar
- Android-App: Reihenfolge der Startseite gilt auch für den Start-Reiter in Android Auto

## 0.1.91
- Titel in Playlist/Album/Podcast antippen → „Playlist ab hier“: die ganze Liste startet bei diesem Titel
- Suchfeld in langen Listen (ab 40 Einträgen), z. B. „Folge 12“ in einer Playlist mit allen Folgen

## 0.1.90
- Schnell-Scrollleiste rechts bei Playlists, Alben und Podcast-Folgen (ab 40 Einträgen): erscheint nur beim Scrollen, Ziehen springt durch die ganze Liste, Blase zeigt Nummer und Titel

## 0.1.89
- Schwebender Zurück-Knopf (bleibt beim Scrollen stehen) in Playlist, Album, Künstler, Podcast und Favoriten-Listen
- Große Playlists: alle Titel, je 200 beim Runterscrollen nachgeladen (vorher max. 300); lange Ladezeiten brechen nicht mehr ab

## 0.1.88
- Einstellungen in Reitern: Persönlich · Party · TV & Räume · Info (letzter Reiter bleibt gewählt)

## 0.1.87
- Einstellungen → Startseite: Reihenfolge der Reihen pro Person festlegen (▲▼) und einzelne Reihen ausblenden

## 0.1.86
- Empfehlungen auf der Startseite im Namen der gewählten Person (ihr Hörverhalten, ihre Musikquellen)
- „Neue Podcast-Folgen“ automatisch ganz oben, wenn jemand mind. 3 Lieblings-Podcasts hat (per „↑/↓“ änderbar)

## 0.1.85
- Favoriten: Zuordnung über die Adresse statt über den Namen (gleichnamige Podcasts werden nicht mehr alle markiert)
- Erstes Befüllen überschreibt nie eine vorhandene Liste

## 0.1.84
- „Neue Podcast-Folgen“ aus den Podcast-Favoriten der gewählten Person; lädt sofort neu, wenn ein Podcast dazukommt

## 0.1.83
- Favoriten pro Person: jede Person (MA-Benutzer) hat eigene Favoriten auf der Startseite; beim ersten Öffnen mit den bisherigen Favoriten aus ihren Musikquellen befüllt
- In Music Assistant wird ein Favorit erst entfernt, wenn ihn niemand mehr hat
- Startseite: „Neue Podcast-Folgen“ per „↑ Ganz oben“ pro Person nach oben holen

## 0.1.82
- Suche startet erst nach 0,8 s Tipp-Pause (weniger Anfragen an Spotify & Co.)

## 0.1.81
- Logo oben links: Apps, die ihr eigenes Symbol liefern, zeigen dieses (sonst wie bisher)

## 0.1.80
- „Zuletzt gespielt“ aktualisiert sich bei jedem Öffnen der Startseite und jede Minute; zählt schon ab dem Start (nicht erst nach komplettem Hören)

## 0.1.79
- Überall die Quelle sichtbar: Tidal, Spotify [Konto], TuneIn, Radio Browser … (bei Bibliothek: wo der Eintrag liegt)

## 0.1.78
- Startseite „Zuletzt gespielt“: nur von der gewählten Person gestartet (Playlist/Album statt einzelner Titel)

## 0.1.77
- Startseite lädt höchstens alle 10 Minuten neu (Podcast-Folgen alle 30) – weniger Anfragen an Spotify
- „&amp;“ in Podcast-Namen korrigiert

## 0.1.76
- Startseite: Personen-Auswahl oben; Favoriten und Podcasts nur aus den Musikquellen der gewählten Person

## 0.1.75
- Startseite: Reihen lassen sich auch auf den Covern seitlich wischen; Kacheln etwas kleiner

## 0.1.74
- Neuer Aufbau wie bei Spotify: Startseite (Zuletzt gespielt, Favoriten, Empfehlungen, Meine Playlists, neue Podcast-Folgen)
- Player klappt aus der Mini-Leiste hoch; ⌄, Wischen nach unten oder Zurück klappt zu
- Untere Leiste: Start · Suche · Warteschlange

## 0.1.73
- Favoriten: Übersicht als Kacheln je Art (mit Cover-Collage und Anzahl); antippen = Liste mit Suchfeld

## 0.1.72
- ♥-Knopf oben rechts bei Playlist, Album, Künstler, Podcast; langes Drücken aufs Cover zuverlässiger (mit Rückmeldung)

## 0.1.71
- Neuer Reiter „Favoriten“ – nach Art sortiert (Playlists, Alben, Künstler, Titel, Podcasts, Hörbücher, Radio)
- Suche: Cover lange drücken = Favorit speichern/entfernen (auch das große Cover von Playlist, Album, Künstler)
- Großes Cover mit Titel darunter beim Öffnen von Playlist, Album, Künstler, Podcast

## 0.1.70
- Suche: Filter Radio, Podcasts und Hörbücher; Podcast antippen = Folgen (neueste zuerst)

## 0.1.69
- Einstellungen → Handy als Lautsprecher: zeigt das Übertragungsformat (FLAC/PCM), wenn die App es liefert

## 0.1.68
- Jukebox: Wiedergabe-Knöpfe kleiner, Lautstärke ohne Scrollen erreichbar

## 0.1.67
- TV-Ton jetzt im Menü des Mülleimers (Warteschlange) statt in der Knopfreihe

## 0.1.66
- Jukebox-Einstellungen: Schalter-Zustand aktualisiert sich (alle 5 s und beim Zurückkehren in die App)

## 0.1.65
- Jukebox: TV-Knopf rechts in der Knopfreihe, Knöpfe schrumpfen auf schmalen Handys statt aus dem Bild zu laufen

## 0.1.64
- Schalter auswählen: zuerst nur Helfer (input_boolean), die Suche findet auch alle anderen Schalter
- Anleitung: Schalter, TV-Ton und Liste leeren beschrieben

## 0.1.63
- Jukebox-Einstellungen: Versionsnummern ganz unten

## 0.1.62
- Jukebox: Knopf „TV-Ton“ für Lautsprecher mit TV-Eingang (z. B. Sonos Beam) – nochmal tippen = zurück zur Musik
- Jukebox-Einstellungen: „Schalter“ – ausgewählte Home-Assistant-Schalter direkt schalten (auch für die Android-Auto-App)

## 0.1.61
- Jukebox-Einstellungen: Versionsnummer von App und Add-on

## 0.1.60
- Neu: /party/presence – wer ist zuhause (Personen aus Home Assistant, nur Gastgeber)

## 0.1.59
- Jukebox: schwebender Knopf „Liste leeren“ in der Warteschlange (nur kommende Titel oder alles)

## 0.1.58
- Jukebox: Radio zeigt den laufenden Song (Titel, Interpret, Cover aus den Stream-Daten), Sender darunter; kein Fortschrittsbalken bei Radio

## 0.1.57
- TV-Ton: App-Logos weiß auf dunkler Fläche (DAZN war unsichtbar)

## 0.1.56
- TV-Ton: App-Logo (z. B. DAZN, Netflix, YouTube), wenn die App kein eigenes Bild meldet

## 0.1.55
- TV-Ton: App-Namen statt Paketnamen (z. B. „DAZN“ statt „com.dazn“)

## 0.1.54
- Jukebox: Läuft TV-Ton über eine Soundbar, werden Sender, Sendung bzw. App angezeigt (optional, neue Optionen „TV-Ton …“), mit Senderlogo

## 0.1.53
- Lautsprecher-Liste zeigt auch private Player (z. B. Handy mit der Music-Assistant-App)

## 0.1.52
- Einstellungen: „Handy als Lautsprecher“ (nur in Android-Apps mit dieser Funktion sichtbar)

## 0.1.51
- Jukebox auch über Home Assistant erreichbar (Seitenleiste „Jukebox“, unterwegs über Nabu Casa) – dort ohne Gastgeber-PIN, Home Assistant hat schon angemeldet
- Schnittstelle für Android-Auto-Apps (gewählter Lautsprecher und Profil)

## 0.1.50
- Profile: Technik-Konten (Dashboard-Anzeige, Gast, Kiosk) werden ausgeblendet
- Jukebox-Einstellungen → „Profile in der Suche“: festlegen, welche Benutzer angezeigt werden

## 0.1.49
- Jukebox → Suche: Profile aus den Music-Assistant-Benutzern („Musik von …“), pro Gerät gemerkt
- Ohne Suchbegriff: Playlists und Lieblingssongs des Profils; Suche und Abspielen nur über die für den Benutzer freigegebenen Musikquellen (z. B. eigenes Spotify-Konto)

## 0.1.48
- Jukebox-Einstellungen: „Projekt unterstützen“ (PayPal)

## 0.1.47
- Jukebox-Kopf: Lautsprecher-Auswahl wieder mittig (⚙ links neben dem Logo)

## 0.1.46
- Jukebox: Party-Logo mit Pfeil oben rechts führt zur Gäste-Seite

## 0.1.45
- Android-Apps 0.1.3 zum Herunterladen (Jukebox-App lässt sich von der Gäste-Seite aus öffnen)

## 0.1.44
- Gäste-Seite im Android-Browser: Jukebox-Logo öffnet die Jukebox-App (ab App 0.1.3), ohne App die Web-Jukebox

## 0.1.43
- Gäste-Seite: Zurück-Pfeil vor dem Jukebox-Logo

## 0.1.42
- Gäste-Seite: Knopf zur Jukebox jetzt nur als Jukebox-Logo

## 0.1.41
- Gastgeber-PIN (Jukebox → ⚙): Jukebox, Einstellungen und Vollzugriff auf Music Assistant nur nach PIN; Gerät bleibt angemeldet, nach 5 Fehlversuchen 1 Minute Sperre
- Gäste-Seite: Logo lange drücken → PIN-Abfrage → Jukebox; Knopf „‹ Jukebox“ nur auf angemeldeten Geräten
- TV-Anzeige und Gäste-Seite brauchen keine PIN (TV mit dem Add-on-Token nur noch lesend, wenn eine PIN gesetzt ist)

## 0.1.40
- Jukebox-Einstellungen → Gäste: „Gäste-Seite öffnen“
- Gäste-Seite: Knopf „‹ Jukebox“ oben – nur auf Geräten, auf denen die Jukebox schon geöffnet wurde (Gastgeber), Gäste sehen ihn nicht

## 0.1.39
- Gäste-Seite: Antippen des Suchfelds öffnet die Suche als Vollbild-Popup – Treffer direkt unter dem Feld, kein Scrollen mehr; „Fertig“ oder Zurück schließt
- Gäste-Seite lässt sich aus dem Browser als App installieren (eigenes Icon, Manifest, iPhone-Homescreen-Icon)

## 0.1.38
- TV-Anzeige im Spar-Modus lädt sich alle 90 Minuten beim Songwechsel kurz neu (Smart-TV-Browser geben Speicher sonst nicht frei)

## 0.1.37
- TV-Anzeige im Browser eines Smart-TVs (Samsung, LG, Hisense …): Spar-Modus automatisch an – behebt Abstürze nach dem Songwechsel
- Spar-Modus zusätzlich ohne drehende Platte, ohne Wechsel-Animation und mit kleinerem Cover (512 statt 1024 Pixel)

## 0.1.36
- Startseite: TV-App und Jukebox-App in Version 0.1.2 zum Herunterladen

## 0.1.35
- TV-Anzeige: deutlich weniger Grafikspeicher beim Songwechsel (unscharfes Cover-Hintergrundbild wird klein vorberechnet statt per Weichzeichner über den ganzen Bildschirm) – behebt Abstürze auf schwachen TV-Boxen
- Spar-Modus schaltet sich auf Geräten mit ≤ 1 GB Arbeitsspeicher automatisch ein
- TV-App 0.1.2: nach einem Absturz der Anzeige geht es automatisch im Spar-Modus weiter

## 0.1.34
- TV-Anzeige im Browser (Samsung, LG, PC): Hinweis „OK / Enter = Vollbild“, ein Tastendruck oder Klick schaltet auf Vollbild
- Neu im Repo: Samsung-App (Tizen) im Ordner `tizen-tv` mit Anleitung

## 0.1.33
- Song-Radio-Knopf (links): 2× tippen = ab dem laufenden Titel endlos ähnliche Musik (ersetzt die kommenden Titel), animiert solange aktiv

## 0.1.32
- Autoplay-Knopf rechts neben dem AI DJ, links nur Übergänge

## 0.1.31
- Autoplay-Knopf: ∞ bleibt als Zeichen erkennbar, wenn an pulsiert er leicht

## 0.1.30
- Jukebox: Audioqualität steht fest in der Mitte, Übergänge/Autoplay links, AI DJ rechts

## 0.1.29
- Jukebox: Cover in Playlists (und überall, wo MA Titel ohne Bild liefert) werden nachgeladen; Playlist ohne eigenes Bild bekommt das erste Titel-Cover

## 0.1.28
- Jukebox ⚙: Party-Name direkt in der App ändern (TV übernimmt ihn sofort, auch im Party-Plugin von Music Assistant)
- Autoplay-Knopf (∞, animiert): am Ende der Warteschlange hängt Music Assistant ähnliche Titel an

## 0.1.27
- Jukebox-Kopf: nur Logo + Lautsprecher, der Name der Box hat jetzt Platz
- Unter dem Titel: Übergänge an/aus (animiert), Audioqualität (HQ / Hi-Res / MP3 – antippen zeigt Format und Übertragungsrate), AI-Radio-DJ mit Moderator-Auswahl (animiert, nur wenn das MA-Plugin „AI Radio“ da ist)

## 0.1.26
- TV-Widmung: Cover des Songs statt Notensymbol, darunter Titel und Interpret

## 0.1.25
- Jukebox ⚙ → Party zurücksetzen: Getränke-Ranking bzw. Wünsche/Vordrängler leeren (mit Rückfrage)
- Getränke-Ranking verschwindet jetzt automatisch vom TV, wenn 12 Stunden nichts bestellt wurde (vorher erst bei der nächsten Bestellung)

## 0.1.24
- Jukebox in einer Android-App: Warteschlange (laufender + nächste 30 Titel) auch auf der Uhr und dem Sperrbildschirm, Titel dort antippen springt hin

## 0.1.23
- Nachschub-Benachrichtigung: mehrere notify-Dienste möglich (mit Komma trennen); auf dem iPhone mit Ton und als „zeitkritisch“, damit sie auch im Fokus-Modus durchkommt

## 0.1.22
- Jukebox: kurzer Einblender am Cover beim Antippen („🎤 Songtext“ / „🖼️ Cover“) und beim Favorit; die ersten drei Male erklärt er „Antippen: Songtext · Halten: Favorit“

## 0.1.21
- Jukebox: Cover kurz antippen → dreht sich und zeigt den Songtext mitlaufend (wie auf dem TV, gleicher Versatz); nochmal antippen = zurück zum Cover

## 0.1.20
- Anleitung: Abschnitt zu den Jukebox-Einstellungen (Räume, TV, Favoriten)

## 0.1.19
- Auto-Beitritt: nach einem Neustart des Add-ons wird erst beim nächsten Wechsel des Bewegungsmelders reagiert

## 0.1.18
- Räume · Auto-Beitritt (Jukebox ⚙): je Raum Lautsprecher + Bewegungsmelder wählen. Bewegung → die Box spielt die laufende Musik mit, ohne Bewegung wird sie nach einstellbarer Zeit wieder getrennt. Sperre per Schloss-Knopf (mit Restzeit), optional über einen eigenen HA-Schalter (z. B. für Alexa) und mit Zusatz-Bedingung. Bei TV-Ton an der Soundbar wird nichts verändert

## 0.1.17
- Jukebox: Cover lange drücken = laufenden Titel zu den Favoriten hinzufügen bzw. entfernen; Favoriten haben einen Rahmen im Farbverlauf

## 0.1.16
- Jukebox-Suche: Künstler, Alben und Playlists antippen öffnet sie (Titel, Alben, Titelliste); ⋯ bzw. die Knöpfe oben spielen alles ab. Zurück-Pfeil oder Zurück-Taste des Handys

## 0.1.15
- Jukebox: Teilnehmer-Laufband unter der Kopfzeile (wer gerade auf der Party-Seite dabei ist)
- Jukebox in einer Android-App mit Medien-Schnittstelle: Player in der Benachrichtigung/auf dem Sperrbildschirm, Steuerung über Lautstärketasten, Uhr und Bluetooth

## 0.1.14
- Jukebox ⚙ → Party-Plugin: direkt aus der App in Music Assistant installieren, ein- und ausschalten; Link „In Music Assistant öffnen“ für alle weiteren Plugin-Einstellungen

## 0.1.13
- Jukebox ⚙ → TV-Anzeige: Songtext-Versatz (in 0,1-s-Schritten) und Darstellung (Automatisch / Volle Optik / Spar-Modus) – wirkt sofort auf dem Fernseher, gespeichert im Add-on

## 0.1.12
- TV-Anzeige auf Android-TV-Boxen wieder in voller Optik (unscharfes Cover im Hintergrund, Animationen) – der Spar-Modus gilt automatisch nur noch für den Raspberry Pi

## 0.1.11
- Startseite: TV-App und Jukebox-App (APK, Version 0.1.1) direkt vom Add-on herunterladen

## 0.1.10
- Jukebox-Warteschlange: Titel am Griff ≡ an jede Stelle ziehen (statt nur Pfeil nach oben); bereits von MA vorgeladene Titel bleiben fest

## 0.1.9
- Jukebox: Zahnrad oben rechts → Party-Einstellungen: Lichteffekte an/aus, Abstimmung an/aus, Gast-Limits (Wünsche und Vordrängeln pro Gast, Nachfüllzeit) – die Limits werden direkt im Party-Plugin von Music Assistant gespeichert
- Jukebox: Einzelregler der Gruppe gehen nach oben auf, größerer Pfeil

## 0.1.8
- Lichteffekt-Skripte und Nachschub-Benachrichtigung funktionieren (Supervisor-Token wurde unter s6 nicht gefunden)
- Protokoll zeigt, ob Home Assistant erreichbar ist und welche Skripte ausgeführt wurden

## 0.1.7
- Jukebox: Lautstärke-Regler mit Punkt im Farbverlauf, Fortschrittsbalken des Titels ohne Punkt

## 0.1.6
- Jukebox: „Gruppe · N Lautsprecher“ antippen klappt einzelne Regler für jede Box der Gruppe auf

## 0.1.5
- Jukebox: Lautsprecher gruppieren – im Lautsprecher-Menü unter „Mitspielen mit …“ weitere Boxen zu- oder abschalten

## 0.1.4
- Cover wieder sichtbar (Jukebox-Suche, Warteschlange, TV, Party-Seite): MA-Imageproxy mit erlaubten Bildgrößen und proxy_id

## 0.1.3
- Jukebox: Bedienung funktioniert sofort nach dem Öffnen (vorher „Erst einen Lautsprecher wählen“, solange die Warteschlange noch nicht geladen war)

## 0.1.2
- Ungültige Music-Assistant-Adresse (z. B. vom Browser eingetragener Benutzername) wird ignoriert, MA wird dann automatisch gesucht

## 0.1.1
- Music-Assistant-Adresse darf auch ohne http:// und Port eingetragen werden (z. B. 192.168.1.10)
- Party-Player wird auch über den Anzeigenamen gefunden; Hinweis im Protokoll, wenn es ihn nicht gibt

## 0.1.0
- Erste Version: Jukebox (Web-App), Party-Seite für Gäste, TV-Anzeige
- Party-Logik im Add-on: Wünsche mit Widmung, Vordrängeln, Abstimmung (Skip bei Mehrheit), Nachschub mit Getränkewahl, Getränke-Ranking, Teilnehmerliste
- Music Assistant wird automatisch gefunden, Token einmal in den Optionen eintragen
- Kein Zugriff auf die Home-Assistant-API aus dem Browser
