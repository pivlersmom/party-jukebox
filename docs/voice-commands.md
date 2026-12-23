# 🎙️ Voice commands

🇩🇪 [Deutsch](sprachbefehle.de.md) · Status: still in development, feedback is welcome.

## 1. Enter your speakers
**⚙ → Setup → Set up voice commands → + Add a speaker**

| Field | Meaning |
|---|---|
| Speaker | any speaker in Music Assistant |
| Description | the names you use for it, e.g. "kitchen, downstairs" |
| Belongs to | the person whose music sources and listening positions apply |
| Controlled from | the device you talk to (Echo, voice assistant). If no room is named, this speaker plays |

Speakers you have not entered can also be addressed by name or device type ("… in the living room", "… on the Move").

You can type sentences on the same page to try them out: checking only shows the match, playing really starts it.

## 2. What you can say
| Wish | Example |
|---|---|
| Continue a podcast at your own position | "Continue …", "Continue my podcast" |
| Latest or first episode | "Play the latest episode of …" |
| Title and artist | "Play *(title)* by *(artist)*" |
| Playlist, album, artist, station | "Play the playlist …" |
| For a person or in a room | "… for Max", "… in the kitchen" |
| Stop | "Stop", with Assist also "Stop the podcast" |

**Controlling the music** (from 0.62.0; switch on "Control the music" in the Assist blueprint)

| Wish | Example |
|---|---|
| Volume | "Turn the music down" |
| Change track | "Next song", "Previous song" |
| What is playing? | "What's playing?" |
| Queue | "Add … to the queue", "Play … next" |
| Rooms | "Music everywhere", "Move the music to the kitchen", without a room (= the room you speak in): "Connect the music", "Move the music" |

Without a room, the speaker of the microphone is meant if music is playing there, otherwise the one that is playing. From an Echo or a speaker set to "podcasts and audiobooks only", no other room is ever controlled unless you name it. "Music everywhere" uses the speakers you entered and the rooms with auto-join.

## 3. What you talk to
| | Free sentences | What you need |
|---|---|---|
| **Assist** (Home Assistant) | yes | import the blueprint from the voice commands page |
| **Alexa** | yes, with a name: "Alexa, open my jukebox" | your own skill and the integration [JUKEIT Alexa](https://github.com/pivlersmom/jukeit-alexa) |
| **Google Assistant** | no | Google does not pass on freely spoken sentences. Only fixed sentences are possible, through routines that start a script in Home Assistant |

**Assist and music:** at first the blueprint only passes on podcasts, audiobooks and "Continue …". For music, switch on **All "Play …" sentences** in the automation. If another automation already handles "Play …", both would start.

### Room detection (optional, from 0.74.0)
A phone does not belong to a room. With room detection JUKEIT still knows where you are: "Next song" in the kitchen then means the kitchen. It is **off** by default, and everything works as before without it.

**What you need:**

- [ESPresense](https://espresense.com): one small Bluetooth receiver (ESP32) per room that recognises your phone or watch
- MQTT in Home Assistant and one sensor per person whose **state is the room** ("Kitchen"). This can be the *MQTT Room Presence* integration or your own sensor that combines phone and watch. Another system also works if it provides such a sensor, e.g. Bermuda
- the sensor has to be recorded in the Home Assistant history (normally it is)

**Switching it on:** voice commands page, at the bottom → *Switch on room detection* → choose the sensor for each person. For the Alexa app, tick your phone under *Speaking with Alexa* and choose the person it belongs to. The same tick box switches everything off again.

**How JUKEIT decides:**

1. A room you name always wins.
2. If music is playing in your room, that speaker is meant.
3. If nothing is playing there, the room with music is meant; with several, Alexa asks.
4. "Play …" starts in your room, "Transfer the music" brings it there.

Children's speakers ("podcasts and audiobooks only") are left alone. Bluetooth tends to jump between rooms, so what counts is where you spent most of the last minute: after changing rooms it takes about 20 seconds. Under *Rooms and speakers* you decide which room belongs to which speaker. Two rooms with the same speaker count as one.

It applies to the Alexa app and to Assist in the Home Assistant app on your phone. For Assist there is nothing to tick: what counts is who is signed in to the app; the name of the person in Home Assistant has to match the user in Music Assistant (blueprint from 0.75.0). Echos and fixed Assist devices have their own room, and Google does not pass on who is speaking.

## 4. Let the Echo play the sound itself (optional)
For **talking**, section 3 is enough; the sound then comes from the assigned speaker. Only if the **sound should come from the Echo** does it have to become a speaker in Music Assistant. A third-party project does that: [Music Assistant Alexa API](https://github.com/timlaing/music-assistant-alexa-api). It is not part of JUKEIT.

**You need** two public https addresses on port 443 with a valid certificate, e.g. through DuckDNS and Nginx Proxy Manager. Nabu Casa is not enough for this. Both addresses can be reached from the internet; only open port 443 (and port 80 at most for the certificates).

1. **Install the add-on.** If port 5000 is taken (e.g. by Frigate), choose another one under *Network*, here 5002.
2. **Two entries in Nginx Proxy Manager**, each with its own Let's Encrypt certificate, *Force SSL* and no access list:

   | Address | Target |
   |---|---|
   | `https://skill.example.org` | `http://<HA-IP>:5002` |
   | `https://audio.example.org` | `http://<HA-IP>:8097` (audio of Music Assistant) |

   For the first one also add a **custom location**: `/ma-alexa-skill/` → scheme `http`, host `<HA-IP>/` (with the trailing slash), **port 5002**.
3. **Add-on → Setup:** *Public audio URL* = audio address, *Public skill endpoint* = `https://skill.example.org/ma-alexa-skill/`. Then connect the Amazon account (security profile, callback URL under *Allowed Return URLs*), create or choose a skill, pick the language of your Echos, certificate *Trusted*, **Deploy**. Do not choose the JUKEIT skill here, it would be overwritten.
4. **Music Assistant → Settings → Providers → Alexa:** your Amazon domain, API URL `http://<HA-IP>:5002`, user name and password from the add-on. Then set **Alexa Language** in the provider settings to the same language as the skill.
5. Disable the devices you do not need in Music Assistant. Amazon also reports TVs, cars and Sonos speakers, which would appear twice.
6. In the add-on under **Devices**, map each Echo to its speaker ("Alexa, ask Music Assistant for help", then *Refresh*).
7. Enter the Echo in JUKEIT as in section 1.

### If something does not work
| What happens | Cause and fix |
|---|---|
| "There was a problem with the requested skill's response", nothing arrives in the add-on log | The Nginx access log (*Logs*) shows **301** for `POST /ma-alexa-skill/`: the custom location points to the wrong port |
| "Playback from Music Assistant is not supported" | **Alexa Language** in the Alexa provider of Music Assistant does not match the skill |
| Alexa reads out a long error or reports a device that is not paired | The log says "Failed to resolve": the *Public audio URL* is misspelled. Start a new track afterwards |
| DuckDNS reports `KO` | A name in the list does not belong to your DuckDNS account |
| The Echo Show keeps listening while playing and the music gets quieter | [Known bug](https://github.com/timlaing/music-assistant-alexa-skill/issues/101) of the cover display: switch off **Show artwork and controls on Echo Show** and deploy again |

**Limits:** starting takes a few seconds. Grouping with other speakers is not possible, and lights to the beat will probably be slightly off because of the delay. For a party, other speakers are the better choice.
