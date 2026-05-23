from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Allow running without pip install (`python -m wacap` from src/).
_SRC = Path(__file__).resolve().parents[1]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from wacap.config import LOG_PATH, AppConfig, MODELS_DIR, DEFAULT_MODEL_NAME  # noqa: E402
from wacap.logging_setup import setup_logging  # noqa: E402
from wacap.ui.tray import TrayApp  # noqa: E402
from wacap.ui.tray_test import TrayAudioTestApp  # noqa: E402

logger = logging.getLogger(__name__)


def _ensure_model(cfg: AppConfig) -> None:
    if cfg.model_path.exists():
        return
    hint = (
        "Run:  python scripts/download_model.py\n"
        if not getattr(sys, "frozen", False)
        else (
            f"Put the Vosk model folder here:\n  {cfg.model_path}\n"
            "Or copy your project data\\models\\ next to WaCap.exe."
        )
    )
    print(f"Vosk model missing at {cfg.model_path}\n{hint}")
    sys.exit(1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WaCap — local WhatsApp live captions")
    parser.add_argument("--debug", action="store_true", help="Verbose logging")
    parser.add_argument(
        "--test-audio",
        action="store_true",
        help="Verify loopback capture only (no Vosk model / no transcription)",
    )
    args = parser.parse_args(argv)

    setup_logging(debug=args.debug)
    logger.info("WaCap starting. Log file: %s", LOG_PATH)
    print(f"WaCap running. Console + log file: {LOG_PATH}", flush=True)
    cfg = AppConfig.load()

    if args.test_audio:
        logger.info("Mode: audio test (no AI)")
        TrayAudioTestApp(cfg).run()
        return 0

    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    if not cfg.model_path.exists():
        # Default path hint for first run
        logger.warning(
            "Model not found (%s). Expected folder name: %s",
            cfg.model_path,
            DEFAULT_MODEL_NAME,
        )
    _ensure_model(cfg)

    if cfg.polish_active():
        logger.info("Groq polish is ON (%s)", cfg.groq_model)
    elif cfg.groq_enabled:
        logger.warning("groq_enabled is true but no API key (set GROQ_API_KEY)")

    app = TrayApp(cfg)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
