# 🎙️ Sprachbefehle

🇬🇧 [English](voice-commands.md) · Stand: noch in Entwicklung, Rückmeldungen sind willkommen.

## 1. Lautsprecher eintragen
**⚙ → Einrichtung → Sprachbefehle einrichten → + Lautsprecher hinzufügen**

| Feld | Bedeutung |
|---|---|
| Lautsprecher | jeder Lautsprecher aus Music Assistant |
| Beschreibung | Namen, unter denen man ihn anspricht, z. B. „Küche, unten“ |
| Gehört zu | die Person, deren Musikquellen und Hörstellen gelten |
| Wird bedient über | das Gerät, in das man spricht (Echo, Sprachassistent). Ohne genannten Raum spielt dann dieser Lautsprecher |

Auch nicht eingetragene Lautsprecher kannst du mit ihrem Namen oder Gerätetyp ansprechen („… im Wohnzimmer“, „… auf der Move“).

Unter **Ausprobieren** kannst du Sätze eintippen: „Prüfen“ zeigt nur den Treffer, „Abspielen“ startet wirklich.

## 2. Was man sagen kann
| Wunsch | Beispiel |
|---|---|
| Podcast an der eigenen Stelle weiter | „Spiele den Podcast … weiter“, „Setze … fort“ |
| neueste oder erste Folge | „Spiele die neueste Folge von …“ |
| Titel und Interpret, in jeder Reihenfolge | „Spiele *(Titel)* von *(Interpret)*“, „Spiele *(Interpret)* mit *(Titel)*“ |
| Playlist, Album, Interpret, Sender | „Spiele die Playlist …“ |
| für eine Person oder in einem Raum | „… für Max“, „… in der Küche“ |
| anhalten | „Stopp“, bei Assist auch „Stoppe den Podcast“ |

**Musik steuern** (ab 0.62.0; in der Assist-Vorlage den Schalter „Musik steuern“ einschalten)

| Wunsch | Beispiel |
|---|---|
| Lautstärke | „Mach die Musik leiser“, „Musik auf 30 Prozent“ |
| Titel wechseln | „Nächstes Lied“, „Lied zurück“ |
| Was läuft? | „Was läuft gerade?“, „Was ist das für ein Lied?“ |
| Warteschlange | „Füge … zur Warteschlange hinzu“, „Spiele als nächstes …“ |
| Räume verbinden | „Verbinde Küche mit Wohnzimmer“, „Trenne die Küche vom Wohnzimmer“, „Nimm die Küche dazu“, „Nimm die Küche raus“, „Musik überall“, „Gruppe auflösen“ |
| Musik mitnehmen | „Übertrage die Musik ins Bad“, „… vom Wohnzimmer ins Bad“, „Übertrage den Podcast ins Bad“ |
| Fernsehton | „Sonos auf TV“ |

Ohne Raum gilt der Lautsprecher zum Mikrofon, wenn dort Musik läuft, sonst der Lautsprecher, auf dem gerade Musik läuft. Von einem Echo oder einem Lautsprecher „nur Podcasts und Hörbücher“ aus wird nie ein anderer Raum gesteuert, wenn keiner genannt wird. „Musik überall“ nimmt die eingetragenen Lautsprecher und die Räume mit Auto-Beitritt.

## 3. Womit man spricht
| | Freie Sätze | Was nötig ist |
|---|---|---|
| **Assist** (Home Assistant) | ja | die Vorlage auf der Seite „Sprachbefehle“ importieren |
| **Alexa** | ja, mit Rufname: „Alexa, öffne meine Jukebox“ | eigener Skill und die Erweiterung [JUKEIT Alexa](https://github.com/pivlersmom/jukeit-alexa) |
| **Google Assistant** | nein | Google gibt frei gesprochene Sätze nicht weiter. Möglich sind nur feste Sätze über Routinen, die ein Skript in Home Assistant starten |

**Assist und Musik:** Die Vorlage gibt zuerst nur Podcasts, Hörbücher und „Setze … fort“ weiter. Für Musik in der Automation **Alle „Spiele …“-Sätze** einschalten. Behandelt schon eine andere Automation „Spiele …“, startet sonst beides.

## 4. Der Echo soll selbst spielen (freiwillig)
Zum **Sprechen** genügt Abschnitt 3; der Ton kommt dann aus dem zugeordneten Lautsprecher. Nur wenn der **Ton aus dem Echo** kommen soll, muss er ein Lautsprecher in Music Assistant werden. Das macht ein fremdes Projekt: [Music Assistant Alexa API](https://github.com/timlaing/music-assistant-alexa-api). Es gehört nicht zu JUKEIT.

**Du brauchst** zwei öffentliche https-Adressen auf Port 443 mit gültigem Zertifikat, z. B. über DuckDNS und Nginx Proxy Manager. Nabu Casa reicht hierfür nicht. Beide Adressen sind aus dem Internet erreichbar; gib nur Port 443 frei (Port 80 höchstens für die Zertifikate).

1. **Add-on installieren.** Ist Port 5000 schon belegt (z. B. durch Frigate), unter *Netzwerk* einen anderen nehmen, hier 5002.
2. **Zwei Einträge im Nginx Proxy Manager**, beide mit eigenem Let's-Encrypt-Zertifikat, *Force SSL* und ohne Access List:

   | Adresse | Ziel |
   |---|---|
   | `https://skill.example.org` | `http://<HA-IP>:5002` |
   | `https://ton.example.org` | `http://<HA-IP>:8097` (Ton von Music Assistant) |

   Beim ersten zusätzlich eine **Custom Location**: `/ma-alexa-skill/` → Scheme `http`, Host `<HA-IP>/` (mit Schrägstrich am Ende), **Port 5002**.
3. **Add-on → Setup:** *Public audio URL* = Ton-Adresse, *Public skill endpoint* = `https://skill.example.org/ma-alexa-skill/`. Dann Amazon-Konto verbinden (Security Profile, Callback URL bei *Allowed Return URLs*), Skill anlegen oder auswählen, Sprache `de-DE`, Zertifikat *Trusted*, **Deploy**. Hier nicht den JUKEIT-Skill auswählen, er würde überschrieben.
4. **Music Assistant → Einstellungen → Anbieter → Alexa:** `amazon.de`, API-URL `http://<HA-IP>:5002`, Benutzername und Passwort aus dem Add-on. Danach in den Einstellungen des Anbieters **Alexa Language auf `de-DE`** stellen.
5. Geräte, die du nicht brauchst, in Music Assistant abschalten. Amazon meldet auch Fernseher, Autos und Sonos-Boxen; die stehen sonst doppelt in der Liste.
6. Im Add-on unter **Devices** jeden Echo seinem Lautsprecher zuordnen („Alexa, frage Music Assistant nach Hilfe“, dann *Refresh*).
7. Den Echo in JUKEIT wie in Abschnitt 1 eintragen.

### Wenn es hakt
| Was passiert | Ursache und Abhilfe |
|---|---|
| „Bei der Antwort des Skills ist ein Problem aufgetreten“, im Protokoll des Add-ons kommt nichts an | Im Zugriffsprotokoll von Nginx (*Logs*) steht bei `POST /ma-alexa-skill/` **301**: Die Custom Location zeigt auf den falschen Port |
| „Die Wiedergabe von Music Assistant wird nicht unterstützt“ | **Alexa Language** im Alexa-Anbieter von Music Assistant steht noch auf `en-US` |
| Alexa liest eine lange Fehlermeldung vor oder meldet ein nicht zugeordnetes Gerät | Im Protokoll steht „Failed to resolve“: *Public audio URL* ist falsch geschrieben. Danach einen neuen Titel starten |
| DuckDNS meldet `KO` | Ein Name in der Liste gehört nicht zu deinem DuckDNS-Konto |
| Echo Show hört beim Abspielen ständig zu, die Musik wird leiser | [Bekannter Fehler](https://github.com/timlaing/music-assistant-alexa-skill/issues/101) der Cover-Anzeige: **Show artwork and controls on Echo Show** ausschalten und neu deployen |

**Grenzen:** Der Start dauert einige Sekunden. Zusammen mit anderen Lautsprechern gruppieren geht nicht, und Licht im Takt passt wegen der Verzögerung vermutlich nicht genau. Für eine Party sind andere Lautsprecher besser.
