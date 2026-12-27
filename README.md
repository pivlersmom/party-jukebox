# 🎉 JUKEIT

🇩🇪 [Deutsche Fassung](README.de.md)

<sub>Formerly "Party-Jukebox". The repository address and the add-on ID are unchanged, so existing installations keep working.</sub>

A Home Assistant add-on for parties and everyday listening with **Music Assistant**: a jukebox for your phone, a party page for guests and a display for the TV. Everything comes from one add-on, no YAML needed.

> **Language:** The documentation is available in English and German. In the interface, the party page for guests, the TV display, the setup wizard and the host sign-in are available in English (chosen automatically from the phone or browser language, switchable with "DE · EN" or `?lang=en`). The jukebox itself and its settings are still German and will follow; where it helps, the German label is given in brackets.

<p align="center">
  <img src="docs/screenshots/tv.jpg" width="100%" alt="TV display">
</p>

| Jukebox – home | Player (expanded) | Party page (guests) |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-start.jpg" width="260"> | <img src="docs/screenshots/jukebox-jetzt.jpg" width="260"> | <img src="docs/screenshots/party.jpg" width="260"> |

---

## What can it do?

### 🎛️ Jukebox (for you)
- Search for tracks, artists, albums, playlists, radio, podcasts and audiobooks. Artists, albums, playlists and podcasts can be opened (large cover) and browsed. Every entry shows its source (e.g. Tidal, Spotify, TuneIn).
- Queue: move tracks with the ≡ handle, remove them, play them next or **add them to the back** (behind your own requests; automatically added tracks stay behind those). The top shows which playlist or album the music comes from. The queue is also reachable straight from the player.
- **Voice search**: 🎤 on the right of the search field (also on the party page)
- Playing a playlist or an album replaces the queue
- **Your own playlists**: create a playlist (Search → "＋ New playlist"), add tracks from the track menu or with the ＋ button in the player, save the queue as a playlist, remove tracks again. Playlists are stored with the music service of your profile (they then show up in that service's app too) or in Music Assistant.
- **Listening progress** for podcast episodes and audiobooks ("12 min left", "✓ played", progress bar)
- Choose and group speakers; set the volume for the whole group or for each speaker. In the speaker list, every speaker that is playing shows the cover (or the channel/app logo for TV sound).
- **Tap the cover** → lyrics scroll along · **Long-press the cover** → add the current track to your favourites (gradient frame)
- **Home screen** like Spotify: recently played, favourites (tiles per type, tap for a list with a search field), recommendations, my playlists, new podcast episodes. The bottom bar has Home · Search · Queue.
- **Expandable player**: tap the mini bar → large cover with controls; ⌄, swipe down or Back closes it
- **Save a favourite**: ♥ at the top right of a playlist/album/artist, or long-press the cover
- **Play from here**: in a playlist (e.g. with all episodes of an audio drama), find the episode with the search field, tap it → "Playlist from here"; the rest of the list follows
- A podcast shows its episodes (newest first, with date and "played")
- **Several people**: pick the person at the top of the home screen. Favourites, recently played, recommendations and playlists then belong to that person (their own music sources in Music Assistant)
- Guest ticker: who is at the party right now
- **Clear list**: floating button in the queue; remove upcoming tracks or everything
- **Tempo and key** on every track Music Assistant has analysed: in the queue, search, albums and playlists, e.g. "124 · 8A" (Camelot notation as used in DJ software, each key in its own colour). Tracks that fit the one playing (matching key, at most 4 BPM apart) are highlighted green in the queue and can be queued next with one tap
- **Automatic transitions** (switchable per speaker): picks the right transition for every track change: beat-matched when tempo and beats of both tracks are known, a normal crossfade otherwise, and a short one when the new track starts with vocals straight away. Needs the optional "Sound Analysis" add-on
- **Pull here** ("Hierher ziehen"): if music is playing on another speaker, the jukebox offers to move it to the speaker you selected
- **Co-control**: as host you invite others (link via WhatsApp, Telegram, Signal or QR code) and approve every request. Co-controllers may play/stop, skip, change the volume and queue tracks, but cannot open the settings
- **Light to the beat, per speaker**, can be switched on and off. If Music Assistant does not yet know the beat of a track, JUKEIT estimates it from the bass
- In the Android app: player in the notification and on the lock screen, volume keys control the music, start sound, **update straight from the app**

| Search | Album opened | Queue |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-suche.jpg" width="240"> | <img src="docs/screenshots/jukebox-album.jpg" width="240"> | <img src="docs/screenshots/jukebox-warteschlange.jpg" width="240"> |

### 🎙️ Voice commands – still in development

- Under ⚙️ → *Setup* → *Set up voice commands* you pick your speakers, describe them briefly ("kitchen, downstairs") and assign each one to a person
- JUKEIT understands sentences such as "Play the latest episode of … for Max" or "Continue my podcast" (German and English) and plays **on behalf of that person**, so two children can listen to the same podcast at different positions
- Optional per speaker: podcasts and audiobooks only, and a maximum volume at the start
- **Speak through Home Assistant Assist:** import the [blueprint](blueprints/automation/jukeit/sprachbefehle.yaml) with the button on that page. The room you speak in is passed on, so "Continue …" in the kitchen plays in the kitchen
- **Speak through Alexa** ("Alexa, ask my jukebox to play …"): with your own skill and the small Home Assistant integration [JUKEIT Alexa](https://github.com/pivlersmom/jukeit-alexa). The page guides you through the setup
- **Control the music:** volume, next track, "What's playing?", music everywhere, moving it to another room
- **Room detection (optional):** when you talk to your phone, JUKEIT uses the speaker in the room you are in. Requires [ESPresense](https://espresense.com) (Bluetooth receivers in the rooms) and one room sensor per person in Home Assistant; can be switched off at any time
- **Want the Echo itself to play?** That works too, through a third-party add-on
- You can also type sentences on that page to try them out
- 📖 **[Full guide](docs/voice-commands.md)** with example sentences, a comparison of Assist/Alexa/Google and troubleshooting

### 🥳 Party page (for guests)
Guests scan the QR code on the TV and can:
- request songs (with a dedication "for …") and jump the queue
- vote on the current song (a 👎 majority skips it)
- order more drinks; if you like, a message arrives on your phone

### 📺 TV display
Current song with time-synced lyrics, queue, "Up next", QR code, new guests, drinks ranking and refill notices.

### 💡 Light to the beat – without a microphone

https://github.com/user-attachments/assets/4ff5819b-14bc-4ed9-925a-21361b57ccb3

| Set up lamps: effects, colours and strength per lamp |
|:---:|
| <img src="docs/screenshots/licht.jpg" width="300"> |

The lamps do not listen to the room. JUKEIT gets the music data straight from Music Assistant (the same stream the speakers get) and sends the picture to the lamps over your home network – no cloud, no microphone, no extra hardware. That is why the light also fits at low volume and when people are talking.

- **Govee with segments in real time:** floor lamps, strips and wall panels show each segment separately, many times per second. This uses Govee's local real-time mode (the one made for PC sync); the usual route through the Govee cloud only allows a few commands per minute. All you need: "LAN control" switched on in the Govee app.
- **Philips Hue** through an entertainment area of the Hue Bridge – as fast as a Hue Sync Box, without one
- **WLED** – either JUKEIT computes the effects itself, or it feeds WLED's own music effects ("Audio Sync") in place of a microphone
- **DMX** through Art-Net – spots, a mirror ball, a fog machine on the drop
- **Any colour lamp from Home Assistant** (Shelly, Zigbee …) follows more slowly with colour and brightness
- **Effects per lamp:** pulse, wave, spectrum, bar, traffic light – plus a different effect for passages without bass
- **Strobe in the build-up:** if Music Assistant knows the waveform of a track, the lamps flash while the track builds up and stop exactly on the drop
- **Light profile by music style** (electro, party, pop, rock, hip-hop, calm) – it decides colours, how often they change and how hard it flashes
- **Rooms:** every lamp follows the speaker you choose, lamps on the same speaker change colour together
- **Lounge mode** for the start of the evening: soft, never dark, no strobe, a gentle swell on the beat (electronic and dance music only), and six to seven colours per musical mood that melt into each other
- **Genre in player and queue:** below the artist you see the genre and the light profile it leads to. Tap to change the profile for this track; JUKEIT remembers it
- **Brightness follows the waveform:** dimmed in quiet passages, bright in loud ones – strong in party, gentle in lounge; strobe always at full power
- Afterwards each lamp goes back to the way it was shining before

Everything is set on one page: **⚙ → Party → Set up lamps**, with a test pattern and fine-tuning per lamp.

> 🚧 **Still in development.** The light is being built and tested with the lamps I own (a Govee floor lamp, strips and panels, Hue, one DMX spot). Other models may need a different packet format or may not work yet. If a lamp stays dark or only lights up in part, please [open an issue](https://github.com/pivlersmom/party-jukebox/issues/new) with the model name – that is how it gets better.

### 🔈 TV sound (soundbar with TV input, e.g. Sonos Beam)
- In the **player below the volume**, speakers with a TV input have a switch **Music / TV**; next to it, the **light menu** with party/lounge and a switch for every lamp
- The jukebox also notices TV sound when the soundbar switches by itself (it asks the Sonos directly)
- The player then shows the channel or app, the programme and its picture instead of a song; music buttons are hidden
- **With the TV app on the TV box** (Android TV / Google TV): programme picture, running time and **time left**, **play/pause** and **seeking** on the bar. For this the TV app needs access to media sessions once, via ADB:
  `adb shell cmd notification allow_listener de.partyjukebox.tv/de.partyjukebox.tv.MediaListener`
  For play/pause, enter the box under `tv_box_entities` (see options).

### ⚙️ Settings right inside the jukebox
Gear icon at the top left, with the tabs **Personal · Sound · Party · Setup · TV & Rooms · Info** (German: Persönlich · Klang · Party · Einrichtung · TV & Räume · Info):
- **Light effects** on/off (your own HA scripts on a request, a queue jump or a refill – [blueprints](blueprints/))
- **Voting** on/off, **guest limits** (requests and queue jumps per guest, refill time)
- **TV display**: lyrics offset, full visuals or an economy mode for slow devices
- **Rooms · auto-join**: a speaker plus a motion sensor per room. Whoever enters the room hears the music that is playing; without motion the speaker leaves again. Lock with a padlock (with time left), optionally through your own HA switch (e.g. for Alexa)
- Install the **Party plugin** of Music Assistant and switch it on and off
- **Push for new podcast episodes** (per person): as soon as **Android Auto or CarPlay** becomes active, the add-on checks the ♥ podcasts once. If there is a new, unplayed episode, a notification arrives through the Home Assistant app (phone, watch, car display) with the cover and a **"Play now"** button. The trigger is a sensor of the HA app: *Android Auto* (Android), *Bluetooth connection* with a search text (e.g. the car's name) or *Audio output* = "CarPlay" (iPhone)
- **Home screen per person**: set the order of the rows (recently played, favourites, recommendations, my playlists, new podcast episodes) with ▲▼ and hide individual rows
- **Switches**: toggle your own Home Assistant switches right in the jukebox (e.g. "Music when coming home"). Under "Choose switches" your **helpers** (`input_boolean`) come first. You create them in HA under *Settings → Devices & services → Helpers → Toggle* and use them as a condition in your automations. The **search field** also finds all other switches (`switch.*`). Only the switches you select appear; without a selection the section stays empty.

| Settings (tabs) | Party settings | Speakers and groups |
|:---:|:---:|:---:|
| <img src="docs/screenshots/jukebox-einstellungen.jpg" width="240"> | <img src="docs/screenshots/jukebox-party.jpg" width="240"> | <img src="docs/screenshots/jukebox-lautsprecher.jpg" width="240"> |

---

## Requirements

- Home Assistant OS or Supervised (add-ons must be possible)
- [Music Assistant](https://www.music-assistant.io/) 2.x or newer as an add-on. If its first-run setup asks "How do you want to use Music Assistant?", choose **the full Music Assistant experience**: JUKEIT needs the music services and the library in Music Assistant
- Speakers that are set up in Music Assistant (Sonos, AirPlay, Chromecast …)

## Installation

**Quick way:** this button opens the JUKEIT page in your own Home Assistant. Confirm that the repository may be added, then continue with step 3. (Needs Home Assistant 2026.2 or newer.)

[![Show JUKEIT in your Home Assistant](https://my.home-assistant.io/badges/supervisor_app.svg)](https://my.home-assistant.io/redirect/supervisor_app/?app=924d7a47_party_jukebox&repository_url=https%3A%2F%2Fgithub.com%2Fpivlersmom%2Fparty-jukebox)

**By hand:**

1. In Home Assistant: **Settings → Apps → Install app → ⋮ → Repositories** (older versions call it "Add-ons → Add-on Store")
2. Add the URL: `https://github.com/pivlersmom/party-jukebox`
3. Install **JUKEIT**
4. Start it → **Open web UI** (or, in your home network, `http://<HA-IP>:8099`). Tip: on the same page switch on **"Show in sidebar"** and **"Watchdog"**. JUKEIT is then always one click away and restarts by itself after a crash.
5. Follow the setup. A wizard leads you through four steps: it finds Music Assistant on the same Home Assistant by itself, then asks for a token, the speaker and a host PIN. The token is checked immediately; no restart is needed.
6. In the jukebox: ⚙ → **Party plugin → Install** (for the QR code and guest sign-in)

<p align="center"><img src="docs/screenshots/start.jpg" width="260" alt="Start page"></p>

## Optional add-on: JUKEIT Sound Analysis ("Klang-Analyse")

The same repository contains a second, small add-on. It fetches the fine data of the audio analysis (individual beats,
vocal curve, bass curve) from Music Assistant, so that lights and transitions work even more precisely.

**It needs Docker access** (protection mode off) and Home Assistant therefore rates it as unsafe.
Whether you want that is your decision. Please read its [documentation](jukeit_analyse/DOCS.md) first.
JUKEIT works completely without this add-on and stays protected itself.

## What needs Home Assistant, and what does not?

Search, queue, party page, TV display, voting, host PIN and light to the beat for Govee, WLED, DMX and
Hue run with Music Assistant alone. Notifications, light effects by script, switches, rooms, persons,
the TV sound display and access from outside your home need devices, services or scripts in Home Assistant.
The exact table is in the [documentation](party_jukebox/DOCS.md).

## Settings

Settings are made in the jukebox, no longer in the add-on configuration:

| Where | What |
|---|---|
| **⚙ → Setup** (Einrichtung) | Party speaker, notifications to your phone, drinks, "Party on → start the TV app", scripts from Home Assistant (ready-made blueprints in [`blueprints`](blueprints/), in the jukebox via "Vorlage ↗") |
| **⚙ → Party** | Party plugin, party name, limits, voting, co-control, host PIN |
| **⚙ → Party → Set up lamps** (Lampen einstellen) | All lamps (Govee, WLED, Hue) and, under "More light devices", DMX (Art-Net, e.g. an ESP32 with [LuxDMX](https://github.com/tombueng/LuxDMX)), WLED with its own audio sync, lamps from Home Assistant, main switch, light profile, strobe |
| **⚙ → TV & Rooms** (TV & Räume) | TV appearance, rooms, switches |

Coming from an older version? The previous values from the add-on configuration are taken over automatically on update.

Only these remain in the **add-on configuration**:

| Option | Meaning |
|---|---|
| `ma_url` / `ma_token` | Emergency exit: address and token of Music Assistant. Leave empty = found automatically, or asked for during setup |
| `tv_cast_entity` | Optional: Cast player of the TV box; delivers channel and programme for the TV sound |
| `tv_box_entities` | Optional: further players of the TV box (Android TV, Fire TV …), comma-separated |
| `tv_logo_index` / `tv_logo_dir` | Optional: channel logos under `/local` |
| `app_update_repo` / `app_update_token` / `app_update_package` | Optional: offer your own app builds from a GitHub repository |
| `viz_probe` | Diagnostics |

**Let other lamps follow:** while the DMX light is running, the add-on reports the current colour (`sensor.party_jukebox_farbe`, attribute `rgb_color`), the tempo (`sensor.party_jukebox_bpm`) and the energy (`sensor.party_jukebox_energie`, 0–100 %) to Home Assistant. Every colour change fires the event `party_jukebox_color`, a drop fires `party_jukebox_drop`. Example automation: trigger "event `party_jukebox_color`", action `light.turn_on` with `rgb_color: "{{ trigger.event.data.rgb_color }}"`.

**Light does not start?** The lamps reach a Sonos speaker through its AirPlay route in Music Assistant. If the speaker stops announcing AirPlay (this can happen after long uptime), Music Assistant refuses to link the light. The lamp page and the light button then show a ⚠ with the reason. Fix: unplug the speaker for a moment.

**Light on/off:** once a DMX or WLED light is set up, a "Light" button appears below the title in the jukebox. The add-on also creates the helper `input_boolean.party_jukebox_licht` in Home Assistant, so the light can be switched from automations and dashboards as well. Off means: the add-on sends nothing any more and the lamp belongs to Home Assistant again.

Everything else (limits, rooms, TV appearance) is set in the jukebox under ⚙.

## Devices

| | iPhone / iPad | Android | TV |
|---|---|---|---|
| **Jukebox** | Safari → `…:8099/jukebox.html` → Share → *Add to Home Screen* | Jukebox APK (updates itself) or Chrome → *Install app* | – |
| **Party page** | Scan the QR code on the TV | Scan the QR code on the TV | – |
| **Player** 🚧 | – | Player APK: phone as a speaker, Android Auto, on the road – **in development**, see [Player app](docs/player-app.md) | – |
| **TV display** | – | – | Android TV box / Fire TV with the TV APK, or a browser at `…:8099/tv.html` |

**TVs in detail**
- **Android TV / Google TV / Fire TV** (also Sony, Philips, TCL …): install the TV app (APK). It starts automatically, stays on and fetches its own updates. Optionally it reports what is playing on the box (see TV sound).
- **Samsung (Tizen):** simply use the TV's browser (tested on a Samsung projector: cover, lyrics, waveform, ranking and QR code all work). A separate app is in the [`tizen-tv`](tizen-tv/) folder, but it has to be installed through developer mode.
- **LG (webOS) and all others:** open `http://<IP>:8099/tv.html` in the TV's browser, **OK / Enter = full screen**.
- A cheap alternative for any TV: a streaming stick (Fire TV / Google TV) on an HDMI port with the TV app.

The apps are available under [Releases](https://github.com/pivlersmom/party-jukebox/releases/latest) (see “Assets”) and directly on the add-on's start page. `Jukester-TV` is the TV app for the Jukester music quiz and only useful with the Jukester add-on. `Jukester-Handy` can also install the TV app on an Android TV, Google TV or Fire TV in the same Wi-Fi (USB debugging has to be enabled on the TV).

**Two apps for Android phones**
- **Jukebox app** – the remote control for home and for the party. Stable, bundled with the add-on.
- **Player app** 🚧 – turns the phone itself into a speaker, mainly for the car (Android Auto) and on the road; just as usable at a party. **Still in development** and being extended continuously. Everything about it is kept separately in [docs/player-app.md](docs/player-app.md).

## Security

- The pages are reachable in your home network (port 8099). Do **not** expose port 8099 to the internet.
- **Three roles:** the **host** (host PIN, or opened through Home Assistant) may do everything, including the settings.
  **Co-controllers** ask for access and are approved by the host; they may search and queue music, play/stop,
  skip and change the volume. **Guests** use the party page and the TV display.
- **Without a host PIN, every device on your Wi-Fi counts as the host.** That is why the setup asks for a PIN.
  After 15 wrong attempts within 10 minutes, signing in with the PIN pauses for 5 minutes.
- **Host key:** a second, long identifier that always lets the host in, even while the PIN is locked.
  It is shown once when the PIN is set and can be regenerated under ⚙ → Host PIN.
- **Other websites** cannot send commands to JUKEIT; only calls from JUKEIT itself, from the home network,
  from the apps and through Home Assistant are accepted.
- The browser gets **no access to Home Assistant**. Guests cannot control anything in the house. Only the add-on
  itself uses HA (scripts, notifications, motion sensors of the rooms you entered, and the switches selected under
  "Switches" – for hosts and co-controllers only).
- Guest events (requests, drinks, votes) are limited per device.
- Guests in a separate guest Wi-Fi cannot reach the pages.

## Support

Do you like JUKEIT? I am happy about voluntary support:

[![Support with PayPal](https://img.shields.io/badge/☕_Support-PayPal-00457C?logo=paypal&logoColor=white)](https://paypal.me/stephanstiefermann)

<sub>Voluntary and with nothing in return – JUKEIT stays free.</sub>

## Staying fair

- **Built on the work of others:** JUKEIT would not exist without [Home Assistant](https://www.home-assistant.io/) and
  [Music Assistant](https://www.music-assistant.io/). Thank you to everyone who works on them. JUKEIT uses their open
  interfaces but contains no code from these projects.
- **Not an official project:** JUKEIT is a private hobby project and is not affiliated with Home Assistant,
  Music Assistant or the Open Home Foundation.
- **Developed with AI assistance:** the ideas, the decisions and the everyday testing are mine; the code was written
  with the help of an AI (Claude). I am not a trained programmer.
- **Support the foundation first:** if you want to give money, please also think of the projects everything is built
  on. How to do that is described at Music Assistant under ["I want to help"](https://music-assistant.io/help/) and at
  the [Open Home Foundation](https://www.openhomefoundation.org/).

## Feedback

Found a bug or have an idea? Please open an [issue](https://github.com/pivlersmom/party-jukebox/issues), ideally with a
screenshot and the version number (jukebox → ⚙ → Info). English and German are both welcome.

## Trademarks

WhatsApp, Telegram and Signal are trademarks of their respective owners. Their marks appear in JUKEIT only on the
buttons for sharing an invitation, unchanged from the providers' official brand resources. JUKEIT is not affiliated
with these providers and is not endorsed by them.

## Licence

© 2026 pivlersmom – **All rights reserved.** Installation and private use are permitted;
changes, distribution of modified versions and commercial use only with consent.
Use at your own risk. Details: [LICENSE](LICENSE).

Uses the QR code generator by Kazuhiko Arase (MIT licence).

**Sounds** (`party_jukebox/www/sfx/`): `start.mp3`, `beer.mp3` and `boost.mp3` were created for this project and belong to it.

**Logo and icons** were also created for this project and belong to it.

<sub>Screenshots with demo data (invented titles and covers).</sub>
