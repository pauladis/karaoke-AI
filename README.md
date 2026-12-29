# 🎤 Karaoke AI

A karaoke app that runs entirely on your own PC. Search for a song, and it downloads the video, turns the original vocals down, and shows lyrics that light up word by word.

The interface is in Portuguese.

## Features

- **Search** YouTube from the app and add songs to a queue
- **Vocals at 10%**, instruments at full volume, with a slider to change it while singing
- **Synchronized lyrics**, timed against the singer's voice in that specific video
- **Queue** that processes songs in the background and plays the next one automatically
- **Library** of processed songs, ready to play instantly, with a button to delete everything from disk
- **Phone page** where guests scan a QR code and add songs to the queue
- **Manual fixes**: paste or replace lyrics, or shift their timing

## How it works

1. `yt-dlp` downloads the video (up to 1080p, 15 minutes at most).
2. [Demucs](https://github.com/adefossez/demucs) splits the audio into vocals and instruments.
3. [LRCLIB](https://lrclib.net) provides candidate lyrics.
4. A speech model (torchaudio `MMS_FA`) aligns each candidate with the isolated vocals. The best match wins, and lyrics that do not fit the voice are rejected.
5. The browser plays both audio tracks in sync. Audio is the clock; video and lyrics follow it.

Processing runs on the CPU, with no GPU needed. On a Ryzen 9 5900X, a new song takes roughly 3 minutes plus the download. Each song is processed only once.

## Setup (Windows)

You need Python 3.12 and [FFmpeg](https://ffmpeg.org) on the `PATH`. In the project folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The AI models are downloaded the first time they are used (over 1 GB).

### Optional: the `localhost.karaoke` address

Run this once and accept the administrator prompt. It adds the name to the Windows `hosts` file and opens port 80 and name discovery (UDP 5353) to the local network only.

```powershell
Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PWD\configurar-rede.ps1`""
```

## Running

```powershell
.venv\Scripts\python.exe -m app.main
```

Open **http://localhost**, or **http://localhost.karaoke** if you ran the optional step.

- Add `--local` to accept connections from this PC only.
- Other devices on the network open **http://karaoke.local**, once the optional step above has opened the ports. If a device does not support `.local` names (some TVs and older Android phones), use this PC's IP address. The `localhost.karaoke` name works only on this PC.

### At a party

1. On the TV, open `http://karaoke.local`.
2. Press **Tocar**. From then on, the queue plays by itself.
3. Guests scan the QR code on the TV, which opens `/fila`. There they can search, see the queue and add songs, with an optional name so everyone knows who asked for each one.

There is no password: anyone on the network who opens the main address instead of `/fila` can control the player and delete songs.

## Limitations

- **Languages:** Portuguese and English are the focus. Japanese is written the way a Brazilian would read it (`chou ni natte` becomes `tchô ni nattê`). Other alphabets are converted to Latin letters, with mixed results.
- **Lyrics timing:** when the voice is hard to recognize, lines use LRCLIB's timing and the word highlight is approximate.
- **Vocal removal** is not perfect, and traces of the voice may remain.
- **Downloads** can break when YouTube changes. Updating usually helps:

```powershell
.venv\Scripts\python.exe -m pip install -U yt-dlp
```

## Project layout

| Path | Contents |
| --- | --- |
| `app/main.py` | Web server, queue and library |
| `app/pipeline.py` | Download and vocal separation |
| `app/lyrics.py` | Lyrics search and alignment |
| `app/japanese.py` | Japanese lyrics in Brazilian-friendly spelling |
| `app/static/index.html` | Main screen (PC and TV) |
| `app/static/fila.html` | Guest page for phones |
| `data/` | Your songs and queue (not in git) |

## Legal

For personal use. Downloading from YouTube goes against its Terms of Service, and songs and lyrics are protected by copyright. Do not redistribute the files this app creates.

Code licensed under the [Apache License 2.0](LICENSE).
