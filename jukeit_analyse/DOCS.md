# JUKEIT Sound Analysis (Klang-Analyse)

🇩🇪 [Deutsche Fassung](https://github.com/pivlersmom/party-jukebox/blob/main/docs/klang-analyse.de.md)

An **optional extra** for JUKEIT. JUKEIT works completely without it.

## Please read first: this add-on needs Docker access

Music Assistant analyses every track in great detail, but its interface only hands out tempo, key and
energy. The fine data (individual beats, bar starts, vocal curve, bass curve) lives in Music Assistant's private
folder. To read it, this add-on reaches into the Music Assistant container through **Docker**.

That only works if you **switch off protection mode** for this add-on. You should know what that means:

- An add-on with Docker access could technically do **anything** on your Home Assistant machine.
  Home Assistant therefore shows a clear warning and rates the add-on as unsafe.
- You are trusting the program in this folder. It is short and open to read: `run.py` and `inner.py`
  in the `jukeit_analyse` folder on GitHub. Read it, or have someone you trust read it.
- **It is your decision.** If you are unsure, do not install it. JUKEIT works anyway.

This is how the add-on is built to keep the risk small:

- no web server, no open port, nothing that can be reached from outside
- runs for a few seconds only (a few minutes the first time) and then stops by itself
- only reads in Music Assistant and writes nothing there, apart from a short-lived copy of the analysis file in the container's temporary folder
- writes one file only: `/share/ma_analyse/analyse.db`
- JUKEIT itself stays protected and only reads this file

## What do you get?

| Feature in JUKEIT | Without this add-on | With this add-on |
|---|---|---|
| Automatic transitions when a track starts with vocals | normal transition | a short transition only (3 s) |
| Light on the beats of the track | listens along and estimates the beat | beat-accurate from the analysis |
| Strobe up to the bass drop | based on the waveform | exactly up to the drop |

Requirement: audio analysis is switched on in Music Assistant (Smart Fades). Otherwise there is nothing to fetch.

## Setup

1. Install the add-on.
2. At the top of the add-on page, **switch off protection mode**.
3. **Start** it. After a short while the **Log** tab shows a line "Fertig in … s: … Titel insgesamt" (done, with the number of tracks).
   The add-on then stops by itself; that is correct.
4. To pick up new tracks, have the add-on started regularly: [import the blueprint](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fpivlersmom%2Fparty-jukebox%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fjukeit%2Fklang_analyse_holen.yaml),
   create the automation, choose "JUKEIT Klang-Analyse" from the list and save (Home Assistant 2026.2 or newer; for older
   versions there is an automation to paste in the `vorlagen` folder). It starts the add-on every night, and whenever JUKEIT reports
   that the analysis for a track is missing.

To fetch once by hand: in JUKEIT ⚙ → Setup → **Fetch the sound analysis now** (JUKEIT 0.89.0 or newer).

## Settings

Normally you do not need to change anything.

- **Music Assistant container:** part of the name of the Music Assistant container.
- **Output folder:** JUKEIT reads `/share/ma_analyse`. Only change it if you know why.
- **Fetch everything again once:** fetches everything again on the next run. Switch it off afterwards.

## If it does not work

The log messages are currently in German.

| Message in the log | Meaning |
|---|---|
| "Kein Zugriff auf Docker" | No Docker access: protection mode is still on. Switch it off and start again. |
| "Music-Assistant-Container nicht gefunden" | Music Assistant is not running or has a different name. The message lists the running containers. |
| "keine lesbare Analyse-Tabelle" | No readable analysis table: Music Assistant has not analysed any tracks yet, or analysis is switched off there. |

## Removing it again

Uninstall the add-on. You can then delete the file `/share/ma_analyse/analyse.db`. JUKEIT then works without the
fine data again.
