from __future__ import annotations

import logging
import sys

import psutil

from wacap.config import AppConfig

logger = logging.getLogger(__name__)

WHATSAPP_DESKTOP = "whatsapp.exe"


def _foreground_pid() -> int | None:
    if sys.platform != "win32":
        return None
    try:
        import win32gui
        import win32process

        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return None
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        return int(pid)
    except Exception:
        logger.debug("Could not read foreground window", exc_info=True)
        return None


def _foreground_title() -> str:
    if sys.platform != "win32":
        return ""
    try:
        import win32gui

        hwnd = win32gui.GetForegroundWindow()
        return win32gui.GetWindowText(hwnd) or ""
    except Exception:
        return ""


def is_whatsapp_active(cfg: AppConfig) -> bool:
    """
    True when WhatsApp Desktop or a browser tab likely showing WhatsApp Web is focused.
    """
    pid = _foreground_pid()
    if pid is None:
        return False
    try:
        proc = psutil.Process(pid)
        name = (proc.name() or "").lower()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False

    if name == WHATSAPP_DESKTOP:
        return True

    if name in cfg.browser_processes:
        title = _foreground_title().lower()
        return any(hint in title for hint in cfg.whatsapp_title_hints)

    return False
