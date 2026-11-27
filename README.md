# Eren AI Agent 🎙️

> A fully local, voice-controlled AI assistant that lives on your desktop. Talk to it — it opens folders, writes code, plays music, searches the web, reads your Gmail, and answers questions. No cloud. No API keys. No subscriptions.

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/LLM-Ollama-orange" />
  <img src="https://img.shields.io/badge/STT-faster--whisper-green" />
  <img src="https://img.shields.io/badge/UI-PyQt5-purple" />
  <img src="https://img.shields.io/badge/License-MIT-yellow" />
</p>

---

## The Problem

Every "AI assistant" today is a chat window in a browser. It can't open your files, play your music, or write code to your disk. And most of them send your data to a cloud server.

**Eren is different.** It runs entirely on your laptop. It controls your actual operating system. And it speaks to you — no typing required.

---

## What It Does

| You Say | Eren Does |
|---|---|
| *"Open downloads"* | Opens your Downloads folder |
| *"Create file notes.txt"* | Creates and opens `~/Documents/notes.txt` |
| *"Write a python program for binary search"* | Generates code via the local LLM and opens it in your editor |
| *"Play lofi music"* | Searches YouTube and plays audio through VLC |
| *"Open Instagram on Chrome"* | Launches Chrome at instagram.com |
| *"Google the gold price"* | Runs a Google search |
| *"Read my emails"* | Reads your 5 most recent Gmail subjects aloud |
| *"Who are you?"* | Replies in character as Eren Yeager |
| *"Shut down"* | Closes the assistant |

A draggable anime character sits on your desktop. Every reply appears as a **speech bubble** above it, and is spoken aloud via TTS.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          🎤 Your Voice                           │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  sounddevice → VAD → faster-whisper (persistent subprocess)     │
│  Model loads ONCE at startup. Every transcription: ~0.5s        │
└──────────────────────────┬───────────────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│              intent_router()  —  plain Python keywords           │
│  Routes to: folders · files · music · web · gmail · chat · exit │
└──┬────────┬────────┬────────┬────────┬────────┬──────────────────┘
   ▼        ▼        ▼        ▼        ▼        ▼
folders   files    music    web    gmail   Ollama LLM
os.start  write()  yt-dlp   Chrome  API    qwen2.5:3b
   │        │        │        │        │        │
   └────────┴────────┴────────┴────────┴────────┘
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│         Response → TTS (SAPI/Piper) + Speech Bubble (PyQt5)     │
└──────────────────────────────────────────────────────────────────┘
```

### Why These Choices?

| Decision | Reason |
|---|---|
| **STT in a subprocess** | Loading Whisper + PyQt5 in the same process causes a Windows OpenMP access violation. Isolation fixes it permanently. |
| **Keyword router, not LLM router** | A 3B model hallucinates tool arguments and takes 3–5s per decision. Keywords are instant and deterministic. The LLM is reserved for chat and code generation. |
| **VAD recording** | Stops recording 0.8s after you stop speaking instead of a fixed 7s. Commands feel instant. |
| **Persistent Whisper worker** | Model stays in RAM. First command: ~10s load. Every command after: ~0.5s. |

---

## Tech Stack

| Layer | Technology |
|---|---|
| **LLM** | Ollama + `qwen2.5:3b` (non-reasoning, fast, accurate at tool use) |
| **STT** | faster-whisper `small` (offline, ~470 MB, CPU-friendly) |
| **TTS** | Windows SAPI (built-in) or Piper (optional neural voice) |
| **Audio** | sounddevice + NumPy |
| **UI** | PyQt5 (transparent, draggable, always-on-top) |
| **Music** | yt-dlp + python-vlc |
| **Browser** | Chrome (direct launch) |
| **Email** | Google Gmail API (optional) |

---

## Quick Start

### Prerequisites

- Windows 10/11 (macOS/Linux mostly work)
- Python **3.12** (3.13+ lacks wheels for several dependencies)
- [Ollama](https://ollama.com/download) installed
- [VLC](https://videolan.org) desktop app installed
- Chrome installed

### 1. Clone and set up

```powershell
git clone https://github.com/prabhuling226/eren-ai-agent.git
cd eren-ai-agent

# Use Python 3.12 — NOT 3.15
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# If activation is blocked:
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

python -m pip install -r requirements.txt
```

### 2. Pull the local LLM

```powershell
ollama pull qwen2.5:3b
```

### 3. Run

```powershell
python jarvis_main.py
```

**First run**: ~10–15 seconds (Whisper model downloads and loads into the persistent worker). After that, startup is instant.

### 4. Speak

When you see `[MIC] Listening`, say:

> **"Open downloads"**

You should see:

```
[HEARD] 'Open downloads.'
[ROUTER] matched folder alias: downloads
Eren: Opened downloads.
```

---

## Voice Commands

### Files & Folders
| Say | Action |
|---|---|
| "Open downloads / documents / desktop" | Opens the folder |
| "Open resume" | Searches Documents/Downloads/Desktop, opens first match |
| "Create file notes.txt" | Creates and opens the file |
| "Write a python program for X" | Generates code and opens it |
| "Open that file" | Reopens the last file touched |

### Music
| Say | Action |
|---|---|
| "Play lofi music" | YouTube search + VLC playback |
| "Play Arijit Singh" | Plays first YouTube result |
| "Pause the music" | Pauses VLC |
| "Change the song" | Stops and plays top hits |

### Web
| Say | Action |
|---|---|
| "Open Instagram on Chrome" | Opens instagram.com |
| "Google the gold price" | Opens Google search |
| "Search for best laptops" | Opens Google search |

### Gmail (optional)
| Say | Action |
|---|---|
| "Read my emails" | Speaks 5 most recent emails |

### System
| Say | Action |
|---|---|
| "Shut down" / "Exit" / "Goodbye" | Closes the assistant |

---

## Optional Integrations

### Better Voice (Piper TTS)

1. Download `en_US-lessac-medium.onnx` and `.json` from [HuggingFace](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium)
2. Create a `voices/` folder in the project root
3. Place both files inside

Next run: `[TTS] Piper ready.`

### Gmail

1. [Google Cloud Console](https://console.cloud.google.com) → new project → enable **Gmail API**
2. OAuth consent screen → External → add your email as a test user
3. Credentials → Create OAuth Client ID → **Desktop app**
4. Download the JSON → rename to `credentials.json` → place in project root

First "read my emails" opens a browser for authorization. After approval, `token.json` is cached.

---

## Project Structure

```
eren-ai-agent/
├── jarvis_main.py       # Entry point: Qt window, voice loop, intent router
├── voice_core.py        # STT worker, VAD, TTS, LLM client
├── mikasa_window.py     # Draggable PyQt5 character + speech bubble
├── music_tool.py        # YouTube + VLC playback
├── vlc_tool.py          # Local video playback
├── web_tool.py          # Chrome launch + Google search
├── gmail_tool.py        # Gmail API
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Adding a New Command

It takes **4 steps** and zero model retraining:

```python
# 1. Create a tool (e.g. screenshot_tool.py)
def take_screenshot():
    import pyautogui
    from pathlib import Path
    target = Path.home() / "Pictures" / "screen.png"
    pyautogui.screenshot(str(target))
    return f"Saved to {target}"

# 2. Import it in jarvis_main.py
import screenshot_tool

# 3. Add a branch in intent_router()
if "screenshot" in t:
    return screenshot_tool.take_screenshot()

# 4. Add dependency to requirements.txt
# pyautogui
```

No LLM retraining. No graph rewiring. Just Python.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip.exe blocked by Application Control` | Use `python -m pip` instead of `pip` |
| `UnicodeEncodeError: charmap` | Remove emoji from `print()` or set `$env:PYTHONUTF8="1"` |
| `Access violation` on Whisper load | Ensure `voice_core.py` uses the subprocess pattern (it does by default) |
| No mic input | Windows Settings → Privacy → Microphone → allow desktop apps |
| Whisper transcribes gibberish | Speak clearly within 1s of `[MIC] Listening`; lower `threshold=0.008` |
| Music search hangs | `python -m pip install --upgrade yt-dlp` |
| `ModuleNotFoundError: PyQt5` | `python -m pip install PyQt5` inside venv |

---

## License

MIT — use it, fork it, ship it.

Attack on Titan character names are property of Hajime Isayama and Kodansha. This is a fan project with no affiliation.

---

## Acknowledgments

- [Ollama](https://ollama.com) — local LLM runtime
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — fast offline STT
- [Piper TTS](https://github.com/rhasspy/piper) — offline neural voice
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — YouTube extraction
- [python-vlc](https://github.com/oaubert/python-vlc) — VLC bindings
