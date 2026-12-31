# JUKEIT – Documentation

🇩🇪 [Deutsche Fassung](https://github.com/pivlersmom/party-jukebox/blob/main/docs/DOCS.de.md)

> Party page, TV display, setup and host sign-in are available in English (automatic by phone/browser language; switch with "DE · EN" or `?lang=en`, e.g. `tv.html?lang=en` for the TV). The jukebox and its settings are still German; where it helps, the German label is given in brackets.

## 1. Prepare Music Assistant
1. Music Assistant (version 2.x or newer) must be running and know your speakers.
2. The **Party** plugin: the easiest way is later in the jukebox under ⚙ → **Party plugin → Install** (on/off is there too).
   Alternatively add it in Music Assistant under **Settings → Plugins**. Guests sign in through it (QR code with a join code).
3. You create the token (key) for JUKEIT during setup; the page shows you where.
4. Optional, for lyrics on the TV: under **Settings → Providers** add the metadata providers **LRCLIB** and/or **Genius Lyrics**.
   Without them the TV display searches lrclib.net itself (the TV then needs internet access).

## 2. Set up the add-on
1. Start the add-on and open it (**Open web UI**, or from the sidebar). The setup leads you through four steps:
   find Music Assistant, paste the token (checked immediately), choose speaker and party name, set a host PIN. No restart needed.
   If you prefer, you can enter the token in the **Configuration** tab instead, as before; that then takes priority.
2. Optional, in the jukebox under ⚙ → Setup (Einrichtung):
   - **Party name** – appears on the TV and the party page.
   - **Party speaker** – the speaker or group for the party (name as in Music Assistant). Empty = whichever is playing.
   - **Notification for refills** – e.g. `notify.mobile_app_my_phone`; every drinks order then arrives on your phone or watch.
   - **Scripts** – your own HA scripts for light effects on a request, a queue jump or a refill.
     Ready-made blueprints: in the jukebox under ⚙ → Setup tap **Vorlage ↗** next to the script field, import it into Home Assistant and pick the lamps
   - **Drinks** – your own drinks list (`Name|Emoji|Sentence`).

The start page is reachable in your home network at `http://<IP-of-Home-Assistant>:8099`.

### What is Home Assistant needed for?
JUKEIT runs as an add-on in Home Assistant; the music itself comes from Music Assistant. Everything in the left column
works without further setup. For the right column you need devices, services or scripts in Home Assistant.

| Works right away (Music Assistant only) | Needs something from Home Assistant |
|---|---|
| Jukebox: search, queue, volume, speakers | **Notifications** to your phone or watch (refill, "wants to co-control"): a `notify` service of the Home Assistant app |
| Party page: request, jump the queue, vote, refill | **Light effects by script** on a request, a queue jump, a drink: your own scripts (`script.…`) |
| TV display with QR code, lyrics, ranking | **Switches** in the jukebox and in the car: `switch` or `input_boolean` entities |
| Skip a song on a "thumbs down" majority | **Rooms joining automatically** and **persons with a picture**: motion sensors and persons from Home Assistant |
| Light to the beat directly in the home network: Govee, WLED, DMX (Art-Net), Hue Bridge | **Light to the beat through Home Assistant** (`ha_lights`) for lamps that are only integrated there |
| Host PIN, co-control (the request appears in the jukebox) | **Showing TV sound** (channel, app): media player of the TV or the TV box |
| Apps for Android, Android TV and Fire TV | **Pausing the Hue Sync Box** while JUKEIT controls the Hue lamps: the switch of the Sync Box |
| | **Party on → start the TV app** and scripts on "Party on/off": the TV box and the TV as entities |
| | **Controlling from outside your home**: remote access of Home Assistant |

#### Party on → start the TV app
When you switch the **Party plugin** from off to on in the jukebox under ⚙, JUKEIT can open the TV app on your TV box.
1. Install the TV app on the box (start page → TV app) and integrate the box into Home Assistant
   (integration **Android TV Remote** or **Android Debug Bridge**; for Fire TV the second one).
2. In the jukebox under **⚙ → Setup → Party on → start the TV app**, choose the box.
3. Optionally choose the TV below it. If it is off, nothing happens.
4. Optionally choose your own scripts for **"Party on"** and **"Party off"**, e.g. to select the input on the TV.
   Ready-made blueprints for this: ⚙ → Setup → **Vorlage ↗** next to the field

The app only starts when you flip the switch, not when the TV, the box or the add-on restart.

#### What the Sound Analysis add-on adds
Music Assistant hands out tempo, key, energy level and the waveform per track. Lights and automatic transitions work
with that for everyone. Music Assistant does not hand out the fine data (individual beats, vocal curve, bass curve).
If you want to use it, additionally install the add-on **JUKEIT Klang-Analyse** (Sound Analysis) from the same repository.
It is optional and needs Docker access (protection mode off). Please read its documentation first and decide for
yourself. JUKEIT stays protected in any case and only reads the file the extra add-on writes.
Without the fine data, this is missing:

| Feature | Without the fine data |
|---|---|
| Automatic transitions: a short transition only (3 s) when the next track starts with vocals straight away | The rule does not apply; a normal crossfade is used |
| Automatic transitions: beat-matched mixing ("Smart") | Only when Music Assistant itself already has the beats of both tracks |
| Light exactly on the beats of the track | The light listens along and estimates the beat |
| Strobe exactly up to the bass drop | Strobe based on the waveform |

### Who may do what?
| Role | How | May |
|---|---|---|
| **Host** | Host PIN (⚙ → Host PIN) or opened through Home Assistant | everything, including settings, light, speakers |
| **Co-controller** | asks on the PIN page, the host approves it (notification or jukebox), valid for 24 hours | search and queue music, play/stop, skip, volume, released switches |
| **Guest** | Party page (QR code) | request songs, jump the queue, vote, refills |

The PIN comes with a **host key** (12 characters). It is shown once when the PIN is set, so please write it down.
In everyday use you do not need it. It is for emergencies: it always lets you in, even when the PIN is locked for a
short time after too many wrong attempts (PIN page → "Mit Gastgeber-Schlüssel anmelden"). You create a new one under ⚙ → Host PIN.

Without a host PIN, every device on your Wi-Fi counts as the host. If a **party speaker** is set, co-controllers only affect
that speaker and its group. For the notification on your phone, **Notification for refills** must be filled in.

## 3. Devices

### TV (TV display)
- **Android TV box / Fire TV:** install the **TV app** (from the add-on's start page or the releases on GitHub); on first start enter the address
  `http://<IP>:8099`, *Test*, *Save*.
- **Samsung (Tizen):** a separate app in the GitHub repository, folder `tizen-tv` (installation through developer mode, instructions there).
- **Without an app (LG, Samsung, PC …):** open `http://<IP>:8099/tv.html` in the TV's browser and press **OK / Enter** → full screen.
- Tip: use the **IP address**, not `homeassistant.local`; otherwise some phones cannot open the QR code.

### Jukebox (for you)
- **iPhone/iPad:** open `http://<IP>:8099/jukebox.html` in Safari → Share → **Add to Home Screen**.
- **Android:** open it in Chrome → ⋮ → **Install app**, or use the Jukebox app from the start page or the releases.

### Guests (party page)
- Guests scan the **QR code on the TV** and land on the party page.
- There they can request songs (with a dedication), jump the queue, vote on the current song and order refills.
- Guests must be on the **same Wi-Fi** as Home Assistant.

## 4. Jukebox settings (⚙ at the top left)
- **Light effects, voting, guest limits** – take effect immediately.
- **TV display** – lyrics offset (+ = text earlier), appearance (economy mode for slow TV boxes) and **TV brightness** (normal · dimmed · night for dark rooms).
- **Rooms · auto-join** – choose a speaker and a motion sensor per room:
  - Motion in the room → the speaker joins the music that is playing.
  - No motion for the set time → the speaker leaves the group again (0 = never).
  - The padlock button locks the room for the set time. Optionally your own HA switch as a lock (e.g. so Alexa can lock it).
  - "Only if" (optional): an additional condition, e.g. `sensor.charging_station=charging`.
  - If the soundbar is playing TV sound, nothing is joined or separated.
- **Party plugin** – install it in Music Assistant, switch it on/off, link to all plugin settings.
- **Home screen** – per person: change the order of the rows (recently played, favourites, recommendations, my playlists, new podcast episodes) with ▲▼, hide individual rows. Without your own choice, podcast episodes come first if someone has at least 3 favourite podcasts.
- **Push for new podcast episodes** – Settings → Personal, for the person selected at the top:
  - **Notify**: the HA app of the phone (`notify.mobile_app_…`).
  - **Trigger**: a sensor of the Home Assistant app on the phone:
    - Android: *Android Auto* (`binary_sensor.<phone>_android_auto`). Enable it in the HA app under *Settings → Companion app → Manage sensors → Android Auto*.
    - Android without that sensor: *Bluetooth connection* (`sensor.<phone>_bluetooth_connection`) with the car's name as the search text, e.g. `My car` (separate several with `|`).
    - iPhone: *Audio output* (`sensor.<iphone>_audio_output`) with the search text `CarPlay`.
  - **"Play now" on**: the player the episode starts on (e.g. the phone player of the Android app). Empty = notification without a button.
  - It checks **when you get in** (when the trigger becomes active) and then **every hour while it stays active**, otherwise never. New, unplayed episodes of the ♥ podcasts from the last 7 days are pushed, each episode only once.
  - "Check now" sends the newest unplayed episode immediately as a test.
  - Android Auto usually shows notifications with text and one button only; the cover appears on the phone and the watch.
- **Switches** – toggle selected Home Assistant switches right in the jukebox:
  - "Choose switches" lists the **helpers** (`input_boolean`) first. You create a helper in HA under *Settings → Devices & services → Helpers → Create helper → Toggle* and query it as a condition in your automation (e.g. "music when coming home only if the helper is on").
  - The **search field** also finds all other switches (`switch.*`, e.g. sockets).
  - Only selected switches appear; nothing selected = the section stays empty. 20 at most.
  - For the host only; guests see and switch nothing.
- **TV sound** – for speakers with a TV input (e.g. Sonos Beam): open the player, tap “Group” or “Sound” below the volume and choose Music or TV.
- **Light menu** – next to it below the volume, “Light” opens Off/Party/Lounge, a switch for every lamp, lamps that follow another speaker (“Get” assigns them to this one), the strobe test and the way to the light settings.
- **Light in the room** – light settings → choose the position of every lamp under “Lamp” (as seen from the TV), then the “Room picture” at the top: automatic, side switch, wave, call and response or roles. Needs at least two lamps with a position on the same speaker. DMX devices get their position as the fifth field of the device list: `Spot | beat | r=1,g=2,b=3 | | front left`.
- **Favourites per person** – ♥ at a playlist/album/artist, or long-press the cover. The jukebox remembers who marked what. "New podcast episodes" can be moved to the top of the home screen per person with "↑ Ganz oben".
- **Lyrics** – tap the cover briefly in the player.

## 5. Security
- Set a **host PIN** in the jukebox under ⚙ → Host PIN: after that, the jukebox, the settings and full access to Music Assistant are only reachable with the PIN (each device once; it stays signed in). The guest page and the TV display stay open. On the guest page: long-press the logo → PIN → jukebox. Without a PIN, anyone on your Wi-Fi can open the jukebox.
- The pages have **no general access** to Home Assistant, only to the switches you selected yourself under ⚙ → Switches, and only from the jukebox (host). The guest page and the TV display cannot switch anything.
- Do **not** forward port 8099 to the internet in your router.

## 6. Problems
| Problem | Solution |
|---|---|
| "Music Assistant ist noch nicht eingerichtet" (not set up yet) | Open JUKEIT and follow the setup |
| TV shows no QR code / guests cannot get in | Jukebox ⚙ → install or switch on the Party plugin |
| Phone does not open the QR code | Open the TV page via the IP address instead of `homeassistant.local` |
| Wrong speaker | Set the **party speaker** under ⚙ → Setup, or switch it at the top of the jukebox |
| Lyrics too early/too late | Jukebox ⚙ → adjust the **lyrics offset** (+ = text earlier) |
| TV stutters | Jukebox ⚙ → appearance **economy mode** |
| TV too bright in a dark room | Jukebox ⚙ → TV brightness **dimmed** or **night** (to test: `tv.html?dim=night`) |
| Song is not skipped despite 👎 | Check the switch **Voting skips songs** under ⚙ → Party; it needs the majority of the guests (at least 2) |
| A transition sounded wrong | Speaker menu → Transitions (Übergänge): the box lists what was chosen for the last transitions and why. A screenshot of it helps with a bug report |

Logs: the **Log** tab of the add-on.

## Several music accounts (profiles)

If Music Assistant has several users (Settings → User management), the jukebox shows "Musik von …" (music of …) at the top of **Search**.
Each device remembers its profile. Search, playlists, favourite songs and playback then only use the music sources
released for that user in Music Assistant, e.g. a second Spotify account as its own music source.

## Voice commands (still in development)

Under **⚙ → Setup → Set up voice commands** you enter speakers and people. Then speak through Assist or Alexa, e.g. "Play the latest episode of … for Max".
Everyone keeps their own listening position. Example sentences, setup and troubleshooting: [guide to voice commands](https://github.com/pivlersmom/party-jukebox/blob/main/docs/voice-commands.md).

## Showing TV sound (optional)

When a soundbar (e.g. Sonos Beam) plays the sound of the TV, the jukebox can show what is on instead of "TV Audio":
- **TV sound – Cast player:** the Cast player of the TV device (e.g. a TV box). Delivers channel and programme, or app and title.
- **TV sound – further players:** e.g. Android TV or Fire TV players, comma-separated; for the app name.
- **Channel logos (optional):** a JS file under /local with `{"channel name": "file.png"}` and the folder of the logos.
- **Running time, time left, picture, play/pause, seeking:** install the TV app on the TV box and grant access once via ADB:
  `adb shell cmd notification allow_listener de.partyjukebox.tv/de.partyjukebox.tv.MediaListener`
  Play/pause goes to the first player under "TV sound – further players".
- Switching music ↔ TV: in the player below the volume, under “Group” or “Sound”.

## DMX light: events and sensors in Home Assistant

**Without DMX/WLED:** the add-on also controls colour lamps from Home Assistant (Shelly RGBW, Govee, Hue …) directly: under ⚙ → Party → Set up lamps → More light devices → "Lampen aus Home Assistant" (`ha_lights`), e.g. `light.floor_lamp, light.sofa`. The colour changes to the beat and the brightness follows the volume; the previous state is restored afterwards. There is no flash on every beat (Wi-Fi/cloud lamps only tolerate a few commands per second).

While the DMX light is running (set up under ⚙ → Party → Set up lamps → More light devices), the add-on reports its music analysis to Home Assistant. That way lamps without DMX/WLED (Hue, Zigbee, Govee, Loxone …) can follow through an automation. There is nothing to set up; it only needs the Supervisor access the add-on has anyway.

**Events** (trigger "Event" in an automation):

| Event | When | Data |
|---|---|---|
| `party_jukebox_drop` | on every drop, at the same moment as the strobe and drop devices, also on the drop test (light menu → “Test strobe”) | `confidence` (0–1; a longer build-up and a bigger bass jump = more certain), `build_seconds`, `bass_before`, `bass_after`, `player`, `manual` (true = by hand) |
| `party_jukebox_color` | on a colour change, at most once per second | `rgb_color`, `hs_color`, `hex`, `beat_count` |

**Sensors** (only sent on change; after a restart of Home Assistant they reappear with the next value):

- `sensor.party_jukebox_farbe` – current colour as hex, attributes `rgb_color`, `hs_color`, `beat_count`
- `sensor.party_jukebox_energie` – 0–100 %, smoothed over about 1 s, at most twice per second
- `sensor.party_jukebox_bpm` – tempo; `unknown` as long as Music Assistant delivers no beat grid
- `binary_sensor.party_jukebox_licht_aktiv` – on while the add-on is sending DMX (music is playing or a drop is running)

Tip: energy and colour change constantly. To keep the database from growing, exclude both in the `recorder`.

Example – a lamp takes over the spot colour:

```yaml
triggers:
  - trigger: event
    event_type: party_jukebox_color
actions:
  - action: light.turn_on
    target:
      entity_id: light.bar_stripe
    data:
      rgb_color: "{{ trigger.event.data.rgb_color }}"
      transition: 0.3
```
