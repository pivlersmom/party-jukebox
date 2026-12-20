# JUKEIT Player (Android) – in development

🇩🇪 [Deutsche Fassung](player-app.de.md)

> **Status: in development.** The Player app is being extended continuously. It is usable but not finished yet;
> in the car in particular there are still bugs. The add-on, the TV app and the Jukebox app are independent of it and stable.

## What is it for?

The Player app turns the **phone itself into a speaker** of Music Assistant. It is meant mainly
**for the car and on the road**: the same music, playlists and favourites as at home, operated through
Android Auto or on the phone.

It is **just as usable at a party**: the app shows the normal jukebox (search, queue, choosing speakers,
co-control), only as an app instead of in the browser.

| | Jukebox app | Player app |
|---|---|---|
| Operate the jukebox (party, at home) | ✔ | ✔ |
| Listen to music on the phone itself | – | ✔ |
| Android Auto | – | ✔ |
| On the road (via VPN or remote access) | – | ✔ |
| Status | stable | in development |

If you only want to control the music at home and at parties, take the **Jukebox app**. It is bundled with the add-on.

## What it can already do

- The phone as its own speaker in Music Assistant
- Android Auto: library, playlists, favourites and controls on the car display
- Controls in the notification and on the lock screen; the volume keys control the music
- On the road: a second address for remote access and, if you like, an automatic VPN (WireGuard)
- Switches from Home Assistant, also in Android Auto
- Update straight from the app

On the add-on side, this includes the **notification for new podcast episodes** as soon as Android Auto
or CarPlay becomes active (see the add-on documentation). This part is still being extended as well.

## What is still open

- **While driving** there are still bugs, especially with weak or changing mobile reception (dropouts, buffer too small).
- The podcast notification and further car features are not finished yet.
- The app is not in the Play Store yet, only as a file (APK).

## Installing

1. Under [Releases](https://github.com/pivlersmom/party-jukebox/releases), download the file `PartyJukeboxPlayer-….apk` to the phone and open it
   (allow "Install unknown apps").
2. On first start enter the address of the add-on, e.g. `http://192.168.x.x:8099`, then **Testen** (test) and **Speichern** (save).
3. Optional: enter a second address for use on the road.

## Feedback

Please report bugs and wishes for the Player app as an [issue](https://github.com/pivlersmom/party-jukebox/issues) and
put **"Player:"** at the start of the title. That keeps them separate from reports about the add-on.
Helpful details: phone model, Android version, whether in the car or at home, and what exactly happened.
