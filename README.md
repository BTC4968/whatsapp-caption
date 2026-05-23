# WaCap — WhatsApp live captions (local)

Desktop tray app for **Windows**: captures **system audio** (WASAPI loopback), detects speech (VAD), transcribes with **local streaming Vosk**, stores finals in **SQLite**, and shows a **Meet-style overlay** (partial + final text).

Works when you **play** voice notes or calls in **WhatsApp Desktop** or **WhatsApp Web** (audio must play through the PC speakers/headphones).

## Manual setup (recommended)

Full step-by-step guide: **[SETUP.md](SETUP.md)**

```cmd
cd /d D:\workspace\whatsapp-ai
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
python scripts\download_model.py
python -m wacap
```

All app data is portable by default and stays in this project folder under `data\`.

**Test loopback only (no AI model):**

```cmd
python -m wacap --test-audio
```

## Quick start (optional `run.bat`)

1. Install [Python 3.10+](https://www.python.org/downloads/) (check “Add to PATH”).
2. Open **Command Prompt**, `cd` to this folder, run `run.bat` (so errors stay visible).
3. Tray icon → **Start / Stop captions** → play a voice note in WhatsApp.

## One-click Windows app build

Run:

```cmd
build.bat
```

It creates/uses `.venv`, installs dependencies, downloads the Vosk model into `data\models\`, and builds:

```text
dist\WaCap\WaCap.exe
```

Ship or shortcut the whole `dist\WaCap\` folder. The packaged app writes its config, database, model, and log to `dist\WaCap\data\`.

## How it works

```text
Speaker loopback (pyaudiowpatch)
  → resample 16 kHz mono
  → Energy VAD (utterance boundaries)
  → Vosk streaming (partial + final)
  → SQLite + overlay UI
```

**Focus gate** (default on): only transcribes when `WhatsApp.exe` is focused, or a browser window title contains `whatsapp` / `web.whatsapp`.  
WhatsApp Web tabs often show the **contact name** only — if captions never start, set in config:

```json
"always_listen": true
```

or relax browser detection (edit `whatsapp_title_hints` in `data\config.json`).

## Data locations

| Path | Purpose |
|------|---------|
| `data\config.json` | Settings |
| `data\transcripts.db` | Final transcripts |
| `data\models\` | Vosk model |
| `data\wacap.log` | Logs |

Set `WACAP_DATA_DIR` to override this location when needed.

## Config options

| Key | Default | Description |
|-----|---------|-------------|
| `require_whatsapp_focus` | `true` | Gate on WhatsApp / browser focus |
| `always_listen` | `false` | Transcribe all system audio while running |
| `vad_aggressiveness` | `2` | 0–3, higher = stricter speech detection |
| `utterance_silence_ms` | `800` | Silence before utterance ends |
| `show_overlay` | `true` | Floating caption window |
| `model_name` | `vosk-model-en-us-0.22-lgraph` | Folder under `models/` (~128 MB) |

Smaller/faster: `vosk-model-small-en-us-0.15`. Multilingual: download another model and set `model_name` in config.

| Key | Default | Description |
|-----|---------|-------------|
| `groq_enabled` | `false` | LLM polish after each Vosk phrase |
| `groq_model` | `llama-3.1-8b-instant` | Groq chat model |
| `GROQ_API_KEY` | env var | API key (preferred over `groq_api_key` in config) |

## Build single-file `WaCap.exe`

Requires a prepared `data\` folder (config, Vosk model under `data\models\`).

```cmd
.venv\Scripts\activate.bat
pip install pyinstaller
python scripts\build_app.py
```

Or double-click `scripts\build_exe.bat`.

**Output:**

```text
dist\WaCap.exe      ← one-file app (double-click)
dist\data\          ← config, models, DB (ship together)
```

Copy **both** `WaCap.exe` and `data\` to any folder. The exe stores settings in `data\` beside it.

**First run / deleted config:** `data\config.json` is recreated with defaults automatically.

**Note:** The Vosk model (~128 MB) is not inside the exe — keep it in `data\models\` or download with `python scripts\download_model.py` before building.

## Caption overlay

- **×** hides the window (captions keep running). Restore via tray → **Show / Hide caption window**.
- **Drag** the top bar to move the window.
- **Resize** using the **◢** grip at the bottom-right.
- Captions **roll** like Google Meet: when more than 5 lines fill up, the oldest 2 lines drop off the top.
- Tune in config: `overlay_max_lines`, `overlay_lines_trim`.

## Limitations

- Captures **played audio**, not unread messages in the chat list.
- Other apps playing sound may be picked up if `always_listen` is on.
- Speaker diarization (“Alice: …”) is not included in v0.1 (STT only).
- Windows-focused (WASAPI loopback + focus detection).

## License

MIT — use responsibly; obtain consent before transcribing others’ audio.
