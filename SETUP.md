# Manual setup (Windows)

Use **Command Prompt** or **PowerShell**. Run each step in order.

## 1. Prerequisites

- [Python 3.10 or newer](https://www.python.org/downloads/)
- During install: check **“Add python.exe to PATH”**
- Test in a new terminal:

```cmd
py -3 --version
```

If that fails, try:

```cmd
python --version
```

Use whichever works below (`py -3` or `python`).

---

## 2. Open project folder

```cmd
cd /d D:\workspace\whatsapp-ai
```

---

## 3. Create virtual environment

```cmd
py -3 -m venv .venv
```

Activate it:

**Command Prompt:**

```cmd
.venv\Scripts\activate.bat
```

**PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks scripts:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

You should see `(.venv)` in the prompt.

---

## 4. Install dependencies

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

`pip install -e .` is required so `python -m wacap` finds the app.

---

## 5. Download Vosk speech model (~128 MB)

Default: **`vosk-model-en-us-0.22-lgraph`** (better accuracy than `small`, desktop-friendly).

```cmd
python scripts\download_model.py
```

Wait until you see:

```text
Ready: D:\workspace\whatsapp-ai\data\models\vosk-model-en-us-0.22-lgraph
```

If you already used the app with the old small model, either run the command above (updates `config.json`) or edit `data\config.json`:

```json
"model_name": "vosk-model-en-us-0.22-lgraph"
```

---

## 6. Groq polish (optional, better caption text)

After Vosk transcribes, WaCap can send each phrase to **Groq** to fix punctuation and obvious errors.

1. Get an API key: [console.groq.com](https://console.groq.com/)
2. Install the package (if not already):

```cmd
pip install groq
```

3. Enable in `data\config.json`:

```json
"groq_enabled": true,
"groq_model": "llama-3.1-8b-instant"
```

4. Set the key (**recommended** — not stored in config):

```cmd
set GROQ_API_KEY=gsk_your_key_here
```

Or in config (less secure): `"groq_api_key": "gsk_..."`

5. Run `python -m wacap`. Flow: **raw text appears** → ~1 s later **polished line replaces** it.

Logs: `Raw:` then `Polished:` in the console / `wacap.log`. SQLite stores both `raw_text` and `polished_text`.

---

## 7. Run the app

### Audio test only (no AI model)

Verify Windows loopback **before** downloading Vosk:

```cmd
python -m wacap --test-audio
```

1. Tray → **Start / Stop audio test**
2. Play any sound (YouTube, music, WhatsApp voice note)
3. Overlay shows **SOUND DETECTED** and a level meter; console logs `Sound detected — RMS …`

No `download_model.py` needed for this step.

### Full app (with transcription)

With venv still activated:

```cmd
python -m wacap
```

- Tray icon (green circle) appears near the clock.
- Right-click → **Start / Stop captions** (or double-click tray).
- Open WhatsApp, **play a voice note** through PC speakers.
- Captions show in the overlay.

Debug logging (WaCap only — hides Pillow/Vosk spam):

```cmd
python -m wacap --debug
```

Log file: `data\wacap.log`

### `logger.info` in `capture.py` does not show in the terminal

1. **Run from Command Prompt** (not by double-clicking a shortcut with no window):
   ```cmd
   .venv\Scripts\activate.bat
   python -m wacap --debug
   ```
2. **Click tray → Start / Stop captions** — device logs run only when capture **starts**, not when the app opens.
3. **Always check the log file** — every `logger.info` is written to `data\wacap.log` even if there is no console.

---

## 8. If captions never appear

### Watched a video in Chrome (YouTube, etc.) — nothing happens

**Expected.** By default WaCap only transcribes when **WhatsApp** is the focused app (or a browser tab title contains `whatsapp`). A normal Chrome video does **not** pass that gate.

The overlay should show an orange message: *"Not transcribing — WhatsApp not focused…"*

**To test that audio/STT works** (any Chrome speech):

Edit `data\config.json`:

```json
"always_listen": true
```

Restart the app, start captions, play a **spoken** video (not music-only). You should see text.

**For real WhatsApp use**, set `always_listen` back to `false` and use **WhatsApp Desktop**, or keep `always_listen` true (will also transcribe other apps).

### WhatsApp Web in Chrome still silent

Tab titles are often a **contact name**, not "WhatsApp". Use WhatsApp Desktop, or:

```json
"always_listen": true
```

### General fix

Also check: tray → **Start / Stop captions** is ON, volume is up, default playback device is your speakers/headphones.

---

## Run again later

Every new terminal:

```cmd
cd /d D:\workspace\whatsapp-ai
.venv\Scripts\activate.bat
python -m wacap
```

No need to re-download the model unless you deleted `data\models`.

---

## Build single-file `WaCap.exe`

1. Prepare `data\` (config + model):

```cmd
python scripts\download_model.py
```

2. Build:

```cmd
scripts\build_exe.bat
```

Or:

```cmd
pip install pyinstaller
python scripts\build_app.py
```

**Output:**

```text
dist\WaCap.exe     ← one-file executable
dist\data\         ← config, models, DB (must stay next to the exe)
```

Copy **both** to another PC/folder. Logs: `data\wacap.log`.

### Deleted `config.json` or first run

On start, if `data\config.json` is missing, WaCap **creates a new one** with defaults (`AppConfig.load()` → `save()`).

Your model in `data\models\` is kept; only settings reset.

Do not run executables from `build\...` (PyInstaller temp files).

---

## Common errors

| Error | Fix |
|-------|-----|
| `'py' is not recognized` | Reinstall Python with PATH, or use `python` instead of `py -3` |
| `'python' is not recognized` | Install Python; open a **new** terminal after install |
| `Vosk model not found` | Run step 5 again: `python scripts\download_model.py` |
| `No module named wacap` | Run step 4 again: `pip install -e .` from project folder with venv active |
| Window closes instantly | Run from Command Prompt, not double-click, to see the error |
| No loopback device | Set a default playback device in Windows Sound settings |

---

## Optional: run without activating venv

```cmd
D:\workspace\whatsapp-ai\.venv\Scripts\python.exe -m wacap
```
