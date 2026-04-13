# 🎤 Karaoke AI (Real-Time Web Karaoke Engine)

A real-time, AI-powered karaoke experience built on top of YouTube, focused on **smooth user experience**, **low latency**, and **interactive feedback**.

This project is designed as a **frontend-first, real-time system**, with optional backend support for scoring and data processing.

---

## 🚀 Vision

Deliver a seamless karaoke experience where:

* 🎬 Users can sing along to any song instantly
* ⚡ Lyrics and feedback are synchronized in real time
* 🧠 AI scoring provides meaningful results after the performance
* 🎉 The experience feels smooth, responsive, and fun

---

## ⚙️ Core Principles

### 1. Real-Time First

All critical interactions happen in real time on the client:

* Video playback
* Lyrics synchronization
* Microphone capture
* UI updates

### 2. Non-Blocking UX

* No heavy processing during playback
* All expensive operations are deferred (post-processing)

### 3. Asynchronous Intelligence

* Scoring happens after the song ends
* Results are computed as fast as possible (target: <5s)

### 4. External Content Orchestration

* YouTube is used via **official embed only**
* No downloading or modifying media

---

## 🧱 Architecture Overview

```
Frontend (React / Web App)
   ↓
YouTube IFrame API (video source)

Frontend Responsibilities:
   ├── Video control (YouTube API)
   ├── Lyrics synchronization
   ├── Microphone capture (Web Audio API)
   ├── Real-time UI feedback
   └── Audio buffering (user voice)

Backend (FastAPI - optional but recommended):
   ├── Lyrics fetching + caching
   ├── Audio processing (post-song)
   ├── Scoring engine
   └── Session management
```

---

## 🔄 Execution Flow

### During Playback (Real-Time Loop)

1. User selects a song
2. Video loads via YouTube embed
3. Real-time loop starts:

```
requestAnimationFrame loop:
   → getCurrentTime()
   → update lyrics
   → capture mic input
   → update UI
```

4. User sings while:

   * Lyrics are synced
   * UI provides lightweight feedback

---

### After Playback (Post-Processing)

1. Song ends

2. Recorded audio is sent to backend

3. Backend processes:

   * Pitch detection
   * Timing alignment
   * Stability analysis

4. Score is returned:

```
Total Score
Pitch Accuracy
Timing Accuracy
Confidence / Stability
```

⏱ Target: **as fast as possible (<5s ideal)**

---

## 🎤 Audio Processing Strategy

### During Song (Client-Side)

* Capture audio using **Web Audio API**
* Store chunks in memory
* No heavy processing

### After Song

* Send full audio buffer to backend
* Perform analysis using:

  * librosa / CREPE (pitch detection)
  * custom scoring logic

---

## 📜 Lyrics System

### MVP

* Use timestamped lyrics (LRC format)

```json
[
  { "time": 12.3, "text": "Hello, it's me" }
]
```

### Rendering

* Sync using video time (`getCurrentTime`)
* Render via Canvas or DOM overlay

---

## 🧠 Scoring System

### Metrics

* 🎯 Pitch Accuracy
* ⏱ Timing Alignment
* 🎤 Vocal Stability

### Strategy

* Analyze full performance post-song
* Compare user pitch vs expected melody (approximation)
* Compute weighted score:

```
score =
  0.5 * pitch +
  0.3 * timing +
  0.2 * stability
```

---

## ⚡ UX Design Decisions

### Real-Time Feedback (Lightweight)

During playback:

* “🔥 Great!”
* “🎯 On pitch”
* “⚠️ Try higher”

→ Based on simple heuristics (volume + rough pitch)

---

### Post-Song Feedback (Accurate)

After playback:

* Show detailed scoring
* Animate results for better engagement

---

### Smooth Transitions

* Freeze UI at song end
* Show “Analyzing…” state
* Display results with animation

---

## 🧩 Key Design Patterns

### 1. Single Source of Truth

* Video time drives everything

### 2. Event-Driven Flow

```
onSongStart → startRecording
onSongEnd → processAudio
onScoreReady → renderResults
```

### 3. Frontend-Heavy Architecture

* Real-time logic stays in browser
* Backend is optional support layer

### 4. Web Workers

* Offload audio processing
* Prevent UI blocking

---

## 🛠️ Tech Stack

### Frontend

* React
* Web Audio API
* YouTube IFrame API
* Canvas / DOM overlays
* Web Workers

### Backend

* FastAPI
* Python (librosa / CREPE)
* Redis (optional caching)

---

## 📦 MVP Scope

### Phase 1

* [ ] YouTube embed + search
* [ ] Lyrics sync (basic)
* [ ] Mic capture
* [ ] Playback UI

### Phase 2

* [ ] Audio recording buffer
* [ ] Backend scoring
* [ ] Score display

### Phase 3

* [ ] Real-time feedback
* [ ] UI polish
* [ ] Performance improvements

---

## ⚠️ Legal Notes

* Uses YouTube via official embed only
* Does not download or modify media
* Lyrics may be subject to copyright
* Intended for personal / experimental use

---

## 🎯 Future Ideas

* Multiplayer sessions
* Voice ranking system
* AI-generated vocal coaching
* Real-time pitch visualization
* Mobile optimization

---

## 💡 Final Thought

This project is not just karaoke.

It is a **real-time interactive media system** combining:

* streaming
* audio processing
* and user interaction

The goal is not perfection —
the goal is **a smooth, fun, and responsive experience**.

---
