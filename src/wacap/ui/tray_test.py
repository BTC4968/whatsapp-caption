from __future__ import annotations

import logging

from pystray import Icon, Menu, MenuItem

from wacap.audio.monitor import HEAR_THRESHOLD, AudioMonitorPipeline
from wacap.config import AppConfig
from wacap.ui.captions import CaptionOverlay
from wacap.ui.tray import _tray_image

logger = logging.getLogger(__name__)


class TrayAudioTestApp:
    """Tray UI for loopback verification — no Vosk / no SQLite."""

    def __init__(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self._overlay = (
            CaptionOverlay(
                max_visible_lines=cfg.overlay_max_lines,
                lines_trim_count=cfg.overlay_lines_trim,
            )
            if cfg.show_overlay
            else None
        )
        self._pipeline = AudioMonitorPipeline(
            on_level=self._on_level,
            on_listening=self._on_listening,
            on_error=self._on_error,
        )

    def _on_level(self, rms: float, hearing: bool) -> None:
        if self._overlay:
            self._overlay.set_audio_level(rms, hearing, self._pipeline.enabled)

    def _on_listening(self, active: bool) -> None:
        if self._overlay:
            if active:
                self._overlay.clear_captions()
                self._overlay.set_status("Audio test — play any sound on your PC", "ok")
            else:
                self._overlay.clear_captions()
                self._overlay.set_status("Stopped", "normal")

    def _on_error(self, message: str) -> None:
        if self._overlay:
            self._overlay.show_error(message)
        logger.error(message)

    def _toggle(self, _icon: Icon, _item: MenuItem) -> None:
        if self._pipeline.enabled:
            self._pipeline.stop()
        else:
            try:
                self._pipeline.start()
            except Exception as exc:
                self._on_error(str(exc))

    def _toggle_overlay(self, _icon: Icon, _item: MenuItem) -> None:
        if self._overlay:
            self._overlay.toggle_visibility()

    def _quit(self, icon: Icon, _item: MenuItem) -> None:
        self._pipeline.stop()
        if self._overlay:
            self._overlay.close()
        icon.stop()

    def run(self) -> None:
        menu = Menu(
            MenuItem("Start / Stop audio test", self._toggle, default=True),
            MenuItem("Show / Hide caption window", self._toggle_overlay),
            Menu.SEPARATOR,
            MenuItem("Quit", self._quit),
        )
        tip = f"WaCap audio test (RMS threshold {HEAR_THRESHOLD:.0f})"
        self._icon = Icon("WaCap", _tray_image(), tip, menu)
        logger.info("Audio test mode — no AI model loaded")
        print(
            "Audio test mode: tray → Start / Stop audio test, then play any sound.\n"
            f"Console logs 'Sound detected' when RMS >= {HEAR_THRESHOLD:.0f}.",
            flush=True,
        )
        self._icon.run()
