# WaCap — Live captions for WhatsApp (Windows)

WaCap is a **Windows desktop app** that listens to audio playing on your PC (WhatsApp Desktop, WhatsApp Web, etc.), transcribes speech **locally** with [Vosk](https://alphacephei.com/vosk/), and shows **Google Meet–style** rolling captions in a floating window.

Optional **Groq** post-processing can clean up punctuation and grammar after each phrase.

---

## Table of contents

1. [What you need](#1-what-you-need)
2. [Option A — Run from source (developers)](#2-option-a--run-from-source-developers)
3. [Option B — Run the built app (end users)](#3-option-b--run-the-built-app-end-users)
4. [Daily use](#4-daily-use)
5. [Configuration](#5-configuration)
6. [Optional: Groq text polish](#6-optional-groq-text-polish)
7. [Build `WaCap.exe` (distributor)](#7-build-wacapex-distributor)
8. [Verify audio capture (no AI)](#8-verify-audio-capture-no-ai)
9. [Troubleshooting](#9-troubleshooting)
10. [Privacy and consent](#10-privacy-and-consent)
11. [Project layout](#11-project-layout)

---

## 1. What you need

| Requirement | Details |
|-------------|---------|
| **OS** | Windows 10 or 11 (64-bit) |
| **RAM** | 8 GB recommended (4 GB minimum with small Vosk model) |
| **Disk** | ~500 MB free (app + Vosk model) |
| **Audio** | Default speakers or headphones; voice notes must **play** on the PC |
| **Python** | 3.10+ (only if running from source or building the exe) |
| **Internet** | Once, to download the Vosk model; optional for Groq polish |

**Important:** WaCap captures **system playback** (loopback). It does not read WhatsApp chats or files directly. It only transcribes audio you **hear** through the PC.

---

## 2. Option A — Run from source (developers)

### Step 1 — Install Python

1. Download [Python 3.10+](https://www.python.org/downloads/).
2. During setup, enable **“Add python.exe to PATH”**.
3. Open a **new** Command Prompt and check:

```cmd
py -3 --version
```

### Step 2 — Clone the repository

```cmd
git clone <your-repo-url>
cd whatsapp-ai
```

### Step 3 — Create a virtual environment

```cmd
py -3 -m venv .venv
.venv\Scripts\activate.bat
```

You should see `(.venv)` in the prompt.

### Step 4 — Install dependencies

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

### Step 5 — Create config from the example

```cmd
mkdir data 2>nul
copy data\config.example.json data\config.json
```

Edit `data\config.json` if needed (see [Configuration](#5-configuration)).

### Step 6 — Download the speech model (~40–130 MB)

Default in `config.example.json` is the small English model. For better accuracy, use `vosk-model-en-us-0.22-lgraph` (~128 MB) — see [Configuration](#5-configuration).

```cmd
python scripts\download_model.py
```

Wait until you see:

```text
Ready: ...\data\models\vosk-model-...
```

### Step 7 — Run WaCap

```cmd
python -m wacap
```

Or use the helper script:

```cmd
run.bat
```

### Step 8 — First test

1. A **tray icon** (green circle) appears near the clock.
2. Right-click → **Start / Stop captions** (or double-click the tray icon).
3. Play a **WhatsApp voice note** (or any video with speech).
4. Captions appear in the floating window.

Logs: `data\wacap.log`

---

## 3. Option B — Run the built app (end users)

Your distributor should give you **two items in the same folder**:

```text
WaCap.exe
data\
   config.json
   models\
      vosk-model-...\
```

### Step 1 — Place files

Copy `WaCap.exe` and the entire `data\` folder to any location (e.g. `C:\Tools\WaCap\`).

### Step 2 — Run

Double-click **`WaCap.exe`**.

If Windows SmartScreen appears, choose **More info → Run anyway** (unsigned app).

### Step 3 — Use the tray

Same as [Daily use](#4-daily-use).

**Missing model?** Ask for a build that includes `data\models\`, or run `download_model.py` on a machine with Python (see developer steps).

**First run:** If `data\config.json` is missing, WaCap creates one with defaults.

---

## 4. Daily use

### Tray menu

| Action | How |
|--------|-----|
| Start / stop transcription | Right-click tray → **Start / Stop captions** |
| Show hidden caption window | Right-click tray → **Show / Hide caption window** |
| Open settings file | **Open config** |
| Open data folder | **Open data folder** |
| Exit | **Quit** |

### Caption window

| Control | Action |
|---------|--------|
| **Top bar** | Drag to move |
| **◢** (bottom-right) | Drag to resize |
| **×** | Hide window (captions can keep running; restore from tray) |

Captions **roll** like Google Meet: when the window fills up, older lines drop off the top.

### What gets transcribed

- Audio **playing** through your default Windows output device.
- With default config (`always_listen: true`), any app’s audio can be transcribed while listening is on.
- With `require_whatsapp_focus: true`, only when WhatsApp Desktop or WhatsApp Web (browser title contains “whatsapp”) is focused.

---

## 5. Configuration

File: **`data\config.json`** (created automatically on first run).

Copy from **`data\config.example.json`** when setting up from Git.

| Setting | Default (example) | Description |
|---------|-------------------|-------------|
| `always_listen` | `true` | Transcribe all system audio while listening is on |
| `require_whatsapp_focus` | `false` | If `true`, only transcribe when WhatsApp is focused |
| `model_name` | `vosk-model-small-en-us-0.15` | Folder name under `data\models\` |
| `vad_aggressiveness` | `2` | `0`–`3`; higher = stricter speech detection |
| `utterance_silence_ms` | `800` | Silence (ms) before a phrase ends |
| `overlay_max_lines` | `5` | Max caption lines on screen |
| `overlay_lines_trim` | `2` | Lines removed from top when rolling |
| `show_overlay` | `true` | Floating caption window |
| `groq_enabled` | `false` | Enable Groq text polish |
| `groq_model` | `llama-3.1-8b-instant` | Groq model name |

### Recommended Vosk models

| Model | Size | Quality | Command |
|-------|------|---------|---------|
| `vosk-model-small-en-us-0.15` | ~40 MB | Basic | Default in example config |
| `vosk-model-en-us-0.22-lgraph` | ~128 MB | Better | See below |

Better accuracy (English):

```cmd
python scripts\download_model.py --name vosk-model-en-us-0.22-lgraph --url https://alphacephei.com/vosk/models/vosk-model-en-us-0.22-lgraph.zip
```

Then set in `data\config.json`:

```json
"model_name": "vosk-model-en-us-0.22-lgraph"
```

### Custom data folder

Set environment variable before starting WaCap:

```cmd
set WACAP_DATA_DIR=D:\MyWaCapData
```

---

## 6. Optional: Groq text polish

After Vosk produces raw text, WaCap can send each phrase to **Groq** to fix punctuation and obvious errors.

1. Create an API key at [console.groq.com](https://console.groq.com/).
2. Set the key (recommended — not stored in config):

```cmd
set GROQ_API_KEY=gsk_your_key_here
```

3. In `data\config.json`:

```json
"groq_enabled": true
```

4. Restart WaCap.

**Flow:** Raw text appears first → status “Polishing with Groq…” → line updates with polished text.

**Never commit API keys to Git.** Use the environment variable or a local `config.json` only (see `.gitignore`).

---

## 7. Build `WaCap.exe` (distributor)

### Prerequisites

- Steps 1–6 from [Option A](#2-option-a--run-from-source-developers) completed.
- Vosk model present in `data\models\`.

### Build

```cmd
.venv\Scripts\activate.bat
pip install pyinstaller
python scripts\build_app.py
```

Or:

```cmd
scripts\build_exe.bat
```

### Output

```text
dist\WaCap.exe       ← single executable
dist\data\           ← config, models, database template
```

**Ship both** `WaCap.exe` and `data\` together in the same folder.

### Give to clients

1. Zip `WaCap.exe` + `data\` folder.
2. Client unzips and runs `WaCap.exe`.
3. Optional: document `GROQ_API_KEY` if they use polish.

---

## 8. Verify audio capture (no AI)

Confirm Windows loopback **before** installing Vosk:

```cmd
python -m wacap --test-audio
```

1. Tray → **Start / Stop audio test**
2. Play any sound (YouTube, music, WhatsApp).
3. Overlay shows **Sound detected** and a level meter.

---

## 9. Troubleshooting

| Problem | What to try |
|---------|-------------|
| No tray icon | Run from Command Prompt to see errors; check `data\wacap.log` |
| No captions | Tray → **Start / Stop captions** must be ON; volume up; play audio |
| Captions stop after one phrase | Normal between voice notes; status shows “Listening for next speech…” |
| Chrome / YouTube not transcribed | Set `always_listen` to `true` in config, or focus WhatsApp only |
| WhatsApp Web not detected | Tab title may not say “WhatsApp”; use Desktop or `always_listen: true` |
| `Vosk model not found` | Run `python scripts\download_model.py` or check `data\models\` |
| Hidden caption window | Tray → **Show / Hide caption window** |
| Poor accuracy | Use `vosk-model-en-us-0.22-lgraph`; enable Groq polish; reduce background noise |
| Groq not working | Check `GROQ_API_KEY`, `groq_enabled: true`, internet |
| Exe won’t start | Install [VC++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist); check `data\` is beside exe |

**Debug mode (source only):**

```cmd
python -m wacap --debug
```

---

## 10. Privacy and consent

- WaCap records **audio that plays on the PC**, not private chat databases.
- Transcripts are stored locally in `data\transcripts.db`.
- Groq polish sends **text only** to Groq’s API (not audio), when enabled.
- Use only with **consent** of people being transcribed, and in line with local laws and workplace policies.

---

## 11. Project layout

```text
whatsapp-ai/
├── src/wacap/           # Application source
├── scripts/
│   ├── download_model.py
│   └── build_app.py     # Build WaCap.exe
├── data/                # Local app data (not in Git)
│   ├── config.example.json
│   ├── config.json      # Your settings (create locally)
│   ├── models/          # Vosk models (download locally)
│   ├── transcripts.db
│   └── wacap.log
├── WaCap.spec           # PyInstaller spec
├── requirements.txt
├── run.bat
└── README.md
```

---

## License

MIT — see [LICENSE](LICENSE) if present. Use responsibly.
