from __future__ import annotations

import logging
import sys

from wacap.config import APP_DIR, LOG_PATH

# Third-party libraries that spam DEBUG on startup (Pillow, etc.)
_QUIET_LOGGERS = (
    "PIL",
    "PIL.Image",
    "vosk",
    "pyaudio",
    "urllib3",
    "comtypes",
)


def setup_logging(debug: bool = False) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(logging.DEBUG if debug else logging.INFO)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    root.addHandler(console)

    file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)

    # Only our package at DEBUG; keep root/third-party noise down.
    logging.getLogger("wacap").setLevel(logging.DEBUG if debug else logging.INFO)
    for name in _QUIET_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
