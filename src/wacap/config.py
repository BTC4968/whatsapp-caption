from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path


def _runtime_base_dir() -> Path:
    """Return the folder that should own portable app data."""
    override = os.environ.get("WACAP_DATA_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data"
    return Path(__file__).resolve().parents[2] / "data"


def _app_data_dir() -> Path:
    return _runtime_base_dir()


APP_DIR = _app_data_dir()
CONFIG_PATH = APP_DIR / "config.json"
DB_PATH = APP_DIR / "transcripts.db"
MODELS_DIR = APP_DIR / "models"
LOG_PATH = APP_DIR / "wacap.log"

# US English small (~40 MB): better accuracy than small, desktop-friendly.
DEFAULT_MODEL_NAME = "vosk-model-small-en-us-0.15"
DEFAULT_MODEL_URL = (
    "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
)


@dataclass
class AppConfig:
    """User-tunable settings persisted to config.json."""

    # Only transcribe when WhatsApp Desktop or browser with WhatsApp is focused.
    require_whatsapp_focus: bool = False
    # If True, transcribe even when focus gate fails (more noise, higher CPU).
    always_listen: bool = True
    # WebRTC VAD aggressiveness 0–3 (3 = strictest).
    vad_aggressiveness: int = 2
    # ms of silence before an utterance is considered finished.
    utterance_silence_ms: int = 800
    # ms of speech required before STT starts (filters clicks/pops).
    speech_start_ms: int = 200
    # Show always-on-top caption overlay.
    show_overlay: bool = True
    # Max caption lines visible; older lines drop from the top.
    overlay_max_lines: int = 5
    overlay_lines_trim: int = 2
    # Vosk model folder name under MODELS_DIR.
    model_name: str = DEFAULT_MODEL_NAME
    model_url: str = DEFAULT_MODEL_URL
    sample_rate: int = 16000
    # Loopback read chunk in frames (frames per buffer from device).
    capture_chunk_frames: int = 1024
    # Browser process names treated as WhatsApp Web when title matches hints.
    browser_processes: list[str] = field(
        default_factory=lambda: ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"]
    )
    whatsapp_title_hints: list[str] = field(
        default_factory=lambda: ["whatsapp", "web.whatsapp"]
    )
    # Groq LLM polish after Vosk (optional). Prefer GROQ_API_KEY env var.
    groq_enabled: bool = False
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"

    def resolved_groq_api_key(self) -> str:
        env = os.environ.get("GROQ_API_KEY", "").strip()
        return env or (self.groq_api_key or "").strip()

    def polish_active(self) -> bool:
        return self.groq_enabled and bool(self.resolved_groq_api_key())

    @classmethod
    def load(cls) -> AppConfig:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        if not CONFIG_PATH.exists():
            cfg = cls()
            cfg.save()
            return cfg
        with CONFIG_PATH.open(encoding="utf-8") as f:
            data = json.load(f)
        known = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered = {k: v for k, v in data.items() if k in known}
        return cls(**filtered)

    def save(self) -> None:
        APP_DIR.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATH.open("w", encoding="utf-8") as f:
            json.dump(asdict(self), f, indent=2)

    @property
    def model_path(self) -> Path:
        return MODELS_DIR / self.model_name
