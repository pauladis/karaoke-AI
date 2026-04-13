# 🎤 Karaoke-AI

An AI-powered home karaoke system that automatically fetches music videos, removes vocals, and displays synchronized lyrics in real time.

Built for fun, performance, and experimentation with audio processing and AI.

---

## 🚀 Features

* 🔍 Search any song on demand
* 🎬 Automatically fetch official music videos from YouTube
* 🎵 AI-powered vocal removal (karaoke mode)
* 📜 Lyrics overlay synced with the video
* ⚡ Fast processing (~10–15 seconds per song)
* 🧠 Smart caching for instant replay
* 🎉 Queue system for multiple users (party-ready)

---

## 🧱 Architecture Overview

```
User Input
   ↓
Backend (FastAPI)
   ├── YouTube Search (yt-dlp)
   ├── Video Download (1080p when available)
   ├── Audio Extraction (FFmpeg)
   ├── Vocal Removal (Demucs / UVR5)
   ├── Lyrics Fetch (API or scraping)
   ↓
Frontend (Web Player)
   ├── Video Playback
   ├── Instrumental Audio
   ├── Lyrics Overlay (Canvas)
```

---

## ⚙️ Tech Stack

**Backend**

* Python
* FastAPI
* yt-dlp
* FFmpeg
* Demucs / UVR5

**Frontend**

* HTML / JavaScript (or React)
* HTML5 Video Player
* Canvas / Overlay UI

**Optional**

* Redis (queue management)
* GPU (for faster audio processing)

---

## 🔄 Execution Flow

1. User enters a song name
2. Backend searches YouTube (`song + official clip`)
3. Video is downloaded locally (1080p if available)
4. Audio is extracted and processed to remove vocals
5. Lyrics are fetched from an external provider
6. Frontend plays:

   * video (background)
   * instrumental audio (no vocals)
   * synchronized lyrics overlay

⏱ Total processing time: ~10–15 seconds

---

## 🛠️ Setup (MVP)

### 1. Clone the repository

```bash
git clone https://github.com/your-username/karaoke-AI.git
cd karaoke-AI
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Install system dependencies

* FFmpeg
* Python 3.10+
* (Optional) GPU drivers for faster processing

### 4. Run the backend

```bash
uvicorn app.main:app --reload
```

### 5. Run the frontend

Open `index.html` or start your frontend dev server.

---

## 📦 Roadmap

### MVP

* [] YouTube video fetch
* [] Audio extraction
* [] Vocal removal
* [] Lyrics overlay
* [] Basic UI

### Next Steps

* [ ] Real-time lyrics synchronization (word-level)
* [ ] Queue system (multi-user)
* [ ] Smart caching system
* [ ] Mobile/tablet support
* [ ] GPU acceleration
* [ ] Docker setup

### Future Vision

* Browser extension (YouTube karaoke mode)
* Real-time AI lyric alignment
* Voice scoring system
* Multiplayer karaoke sessions

---

## ⚠️ Legal Disclaimer

This project is intended for **personal and educational use only**.

* YouTube content is subject to its Terms of Service
* Song lyrics are protected by copyright
* Do not use this system for commercial distribution without proper licenses

---

## ➕ Pros & Cons

**Pros**

* High-quality karaoke experience at home
* Fully automated pipeline
* Great for learning AI + audio processing

**Cons**

* Processing time per song (~10–15s)
* CPU-intensive (GPU recommended for scaling)
* Legal limitations for commercial use

---

## 📄 License

This project is licensed under the **Apache License 2.0**.

---

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

---

## 💡 Inspiration

Built as a fun experiment combining:

* AI audio processing
* real-time media systems
* and a love for karaoke 🎤
