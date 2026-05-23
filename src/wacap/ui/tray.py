from __future__ import annotations

import logging
import threading
import webbrowser
from pathlib import Path

from PIL import Image, ImageDraw
from pystray import Icon, Menu, MenuItem

from wacap.config import APP_DIR, CONFIG_PATH, DB_PATH, AppConfig
from wacap.db.store import TranscriptStore
from wacap.pipeline import CaptionPipeline
from wacap.ui.captions import CaptionOverlay

logger = logging.getLogger(__name__)


def _tray_image() -> Image.Image:
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse((4, 4, 60, 60), fill="#25D366")
    draw.rounded_rectangle((18, 28, 46, 40), radius=6, fill="white")
    return img


class TrayApp:
    def __init__(self, cfg: AppConfig) -> None:
        self._cfg = cfg
        self._store = TranscriptStore(DB_PATH)
        self._overlay: CaptionOverlay | None = None
        if cfg.show_overlay:
            self._overlay = CaptionOverlay(
                max_visible_lines=cfg.overlay_max_lines,
                lines_trim_count=cfg.overlay_lines_trim,
            )

        self._pipeline = CaptionPipeline(
            cfg=cfg,
            store=self._store,
            on_partial=self._on_partial,
            on_final=self._on_final,
            on_polished=self._on_polished,
            on_listening=self._on_listening,
            on_gate_open=self._on_gate_open,
            on_error=self._on_error,
        )
        self._icon: Icon | None = None

    def _on_partial(self, text: str) -> None:
        if self._overlay:
            self._overlay.set_partial(text)

    def _on_final(self, text: str) -> None:
        if self._overlay:
            self._overlay.set_final(text)
            if self._cfg.polish_active():
                self._overlay.set_status("Polishing with Groq…", "normal")
        logger.info("Raw: %s", text)

    def _on_polished(self, text: str) -> None:
        if self._overlay:
            self._overlay.replace_last_final(text)
        logger.info("Polished: %s", text)

    def _on_listening(self, active: bool) -> None:
        if self._overlay:
            self._overlay.set_listening(active)
            if not active:
                self._overlay.clear_captions()

    def _on_gate_open(self, open_: bool) -> None:
        if self._overlay:
            self._overlay.set_gate_open(open_)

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
        elif self._cfg.show_overlay:
            self._overlay = CaptionOverlay(
                max_visible_lines=self._cfg.overlay_max_lines,
                lines_trim_count=self._cfg.overlay_lines_trim,
            )
        else:
            logger.warning("Overlay disabled in config (show_overlay: false)")

    def _open_data_dir(self, _icon: Icon, _item: MenuItem) -> None:
        webbrowser.open(APP_DIR.as_uri())

    def _open_config(self, _icon: Icon, _item: MenuItem) -> None:
        self._cfg.save()
        webbrowser.open(CONFIG_PATH.as_uri())

    def _quit(self, icon: Icon, _item: MenuItem) -> None:
        self._pipeline.stop()
        self._pipeline.shutdown()
        self._store.close()
        if self._overlay:
            self._overlay.close()
        icon.stop()

    def run(self) -> None:
        menu = Menu(
            MenuItem("Start / Stop captions", self._toggle, default=True),
            MenuItem("Show / Hide caption window", self._toggle_overlay),
            MenuItem("Open data folder", self._open_data_dir),
            MenuItem("Open config", self._open_config),
            Menu.SEPARATOR,
            MenuItem("Quit", self._quit),
        )
        self._icon = Icon("WaCap", _tray_image(), "WaCap — WhatsApp captions", menu)
        logger.info("Tray ready. DB: %s", DB_PATH)
        self._icon.run()

    def run_background(self) -> None:
        """Start without blocking (for tests)."""
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
