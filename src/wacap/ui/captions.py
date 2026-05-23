from __future__ import annotations

import logging
import queue
import textwrap
import threading
import tkinter as tk
from collections.abc import Callable
from tkinter import font as tkfont

logger = logging.getLogger(__name__)

_BG = "#1a1a1a"
_BAR = "#2d2d2d"
_FG = "#ffffff"
_FG_PARTIAL = "#9aa0a6"
_FG_STATUS = "#9aa0a6"
_FG_WARN = "#f9ab00"
_FG_OK = "#81c995"
_FG_ERR = "#f28b82"


class CaptionOverlay:
    """
    Meet-style captions: rolling finalized lines, live partial on the last row,
    draggable title bar, resizable window.
    """

    def __init__(
        self,
        max_visible_lines: int = 5,
        lines_trim_count: int = 2,
        min_width: int = 320,
        min_height: int = 120,
        default_width: int = 480,
        default_height: int = 160,
    ) -> None:
        self._max_lines = max(2, max_visible_lines)
        self._trim_count = max(1, lines_trim_count)
        self._min_w = min_width
        self._min_h = min_height
        self._default_w = default_width
        self._default_h = default_height

        self._lines: list[str] = []
        self._last_final_line_count = 0
        self._partial = ""
        self._status = "Ready"
        self._chars_per_line = 52

        self._queue: queue.Queue[tuple[str, Callable[[], None]]] = queue.Queue()
        self._thread = threading.Thread(target=self._run_ui, name="caption-ui", daemon=True)
        self._thread.start()
        self._ready = threading.Event()

        self._root: tk.Tk | None = None
        self._text: tk.Text | None = None
        self._status_lbl: tk.Label | None = None
        self._drag_x = 0
        self._drag_y = 0
        self._resize_start: tuple[int, int, int, int] | None = None
        self._visible = True

        self._ready.wait(timeout=5.0)

    @property
    def is_visible(self) -> bool:
        return self._visible

    def _run_ui(self) -> None:
        root = tk.Tk()
        root.title("WaCap captions")
        root.attributes("-topmost", True)
        root.overrideredirect(True)
        root.configure(bg=_BG)
        root.geometry(f"{self._default_w}x{self._default_h}+80+80")
        root.wm_attributes("-alpha", 0.94)

        # --- Title bar (drag) ---
        bar = tk.Frame(root, bg=_BAR, height=28, cursor="fleur")
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        tk.Label(
            bar,
            text="WaCap  ·  drag to move",
            bg=_BAR,
            fg="#cccccc",
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(side="left", padx=10, pady=4)

        tk.Button(
            bar,
            text="×",
            command=self.hide,
            bg=_BAR,
            fg="#aaaaaa",
            activebackground="#444444",
            activeforeground="#ffffff",
            bd=0,
            font=("Segoe UI", 11),
            padx=8,
            pady=0,
        ).pack(side="right")

        bar.bind("<ButtonPress-1>", self._on_drag_start)
        bar.bind("<B1-Motion>", self._on_drag_motion)

        # --- Caption body ---
        body = tk.Frame(root, bg=_BG)
        body.pack(fill="both", expand=True, padx=8, pady=(6, 4))

        caption_font = tkfont.Font(family="Segoe UI", size=12)
        self._text = tk.Text(
            body,
            bg=_BG,
            fg=_FG,
            font=caption_font,
            wrap="word",
            relief="flat",
            highlightthickness=0,
            borderwidth=0,
            padx=4,
            pady=4,
            cursor="arrow",
            state="disabled",
        )
        self._text.pack(fill="both", expand=True)
        self._text.tag_configure("final", foreground=_FG)
        self._text.tag_configure("partial", foreground=_FG_PARTIAL)
        self._text.tag_configure("status", foreground=_FG_STATUS)

        self._status_lbl = tk.Label(
            root,
            text="",
            bg=_BG,
            fg=_FG_STATUS,
            font=("Segoe UI", 9),
            anchor="w",
            justify="left",
        )
        self._status_lbl.pack(fill="x", padx=12, pady=(0, 6))

        # --- Resize grip (bottom-right) ---
        grip = tk.Label(
            root,
            text="◢",
            bg=_BG,
            fg="#666666",
            font=("Segoe UI", 10),
            cursor="size_nw_se",
        )
        grip.pack(side="right", padx=6, pady=(0, 4))
        grip.bind("<ButtonPress-1>", self._on_resize_start)
        grip.bind("<B1-Motion>", self._on_resize_motion)

        root.bind("<Configure>", self._on_configure)

        self._root = root
        self._ready.set()
        self._render()

        def pump() -> None:
            try:
                while True:
                    msg, fn = self._queue.get_nowait()
                    if msg == "quit":
                        root.destroy()
                        return
                    fn()
            except queue.Empty:
                pass
            root.after(50, pump)

        root.after(50, pump)
        try:
            root.mainloop()
        except Exception:
            logger.exception("Caption overlay exited")

    def _on_drag_start(self, event: tk.Event) -> None:
        if self._root:
            self._drag_x = event.x
            self._drag_y = event.y

    def _on_drag_motion(self, event: tk.Event) -> None:
        if not self._root:
            return
        x = self._root.winfo_x() + event.x - self._drag_x
        y = self._root.winfo_y() + event.y - self._drag_y
        self._root.geometry(f"+{x}+{y}")

    def _on_resize_start(self, event: tk.Event) -> None:
        if not self._root:
            return
        self._resize_start = (
            event.x_root,
            event.y_root,
            self._root.winfo_width(),
            self._root.winfo_height(),
        )

    def _on_resize_motion(self, event: tk.Event) -> None:
        if not self._root or not self._resize_start:
            return
        sx, sy, w0, h0 = self._resize_start
        w = max(self._min_w, w0 + event.x_root - sx)
        h = max(self._min_h, h0 + event.y_root - sy)
        self._root.geometry(f"{w}x{h}+{self._root.winfo_x()}+{self._root.winfo_y()}")

    def _on_configure(self, _event: tk.Event) -> None:
        if not self._text or not self._root:
            return
        # Approximate chars per line from pixel width (Segoe 12 ≈ 7px per char).
        width = max(self._min_w, self._root.winfo_width())
        self._chars_per_line = max(24, int((width - 40) / 7))

    def _trim_lines(self) -> None:
        while len(self._lines) > self._max_lines:
            drop = min(self._trim_count, len(self._lines))
            del self._lines[:drop]

    def _wrap_to_lines(self, text: str) -> list[str]:
        text = text.strip()
        if not text:
            return []
        return textwrap.wrap(text, width=self._chars_per_line) or [text]

    def _render(self) -> None:
        if not self._text:
            return
        self._text.configure(state="normal")
        self._text.delete("1.0", tk.END)
        for line in self._lines:
            self._text.insert(tk.END, line + "\n", "final")
        if self._partial:
            self._text.insert(tk.END, self._partial + "\n", "partial")
        self._text.configure(state="disabled")
        self._text.see(tk.END)
        if self._status_lbl:
            self._status_lbl.configure(text=self._status)

    def _dispatch(self, fn: Callable[[], None]) -> None:
        self._queue.put(("", fn))

    def show(self) -> None:
        """Show the caption window (after user clicked × or hid it)."""

        def _update() -> None:
            self._visible = True
            if self._root:
                self._root.deiconify()
                self._root.lift()
                self._root.attributes("-topmost", True)

        self._dispatch(_update)

    def hide(self) -> None:
        """Hide the caption window; captions can still run in the background."""

        def _update() -> None:
            self._visible = False
            if self._root:
                self._root.withdraw()

        self._dispatch(_update)

    def toggle_visibility(self) -> None:
        if self._visible:
            self.hide()
        else:
            self.show()

    def set_status(self, text: str, tone: str = "normal") -> None:
        colors = {
            "normal": _FG_STATUS,
            "warn": _FG_WARN,
            "ok": _FG_OK,
            "error": _FG_ERR,
        }

        def _update() -> None:
            self._status = text
            if self._status_lbl:
                self._status_lbl.configure(text=text, fg=colors.get(tone, _FG_STATUS))

        self._dispatch(_update)

    def set_listening(self, active: bool) -> None:
        if active:
            self.set_status("Listening for speech…", "ok")
        else:
            self.set_status("Stopped", "normal")
            self._partial = ""
            self._dispatch(self._render)

    def set_gate_open(self, open_: bool) -> None:
        if open_:
            self.set_status("Listening — play audio in WhatsApp", "ok")
        else:
            self.set_status(
                "Paused — WhatsApp not focused (set always_listen in config)",
                "warn",
            )

    def set_partial(self, text: str) -> None:
        def _update() -> None:
            self._partial = text.strip()
            if not self._partial and self._lines:
                self._status = "Listening for next speech…"
            self._render()

        self._dispatch(_update)

    def _append_final_lines(self, text: str) -> None:
        new_lines = self._wrap_to_lines(text)
        self._last_final_line_count = len(new_lines)
        self._lines.extend(new_lines)
        self._trim_lines()

    def set_final(self, text: str) -> None:
        """Append a finalized caption line (Meet-style roll)."""

        def _update() -> None:
            self._append_final_lines(text)
            self._partial = ""
            self._status = "Listening for next speech…"
            self._render()

        self._dispatch(_update)

    def replace_last_final(self, text: str) -> None:
        """Replace the most recent final utterance (e.g. after Groq polish)."""

        def _update() -> None:
            if self._last_final_line_count > 0:
                del self._lines[-self._last_final_line_count :]
            self._append_final_lines(text)
            self._render()

        self._dispatch(_update)

    def clear_captions(self) -> None:
        def _update() -> None:
            self._lines.clear()
            self._last_final_line_count = 0
            self._partial = ""
            self._render()

        self._dispatch(_update)

    def set_audio_level(self, rms: float, hearing: bool, active: bool) -> None:
        def _update() -> None:
            if not active:
                return
            bars = 20
            filled = int(min(bars, rms / 400))
            meter = "█" * filled + "░" * (bars - filled)
            if hearing:
                self._partial = f"Sound detected  ·  RMS {rms:.0f}  {meter}"
                self._status = "Loopback working"
                tone = _FG_OK
            else:
                self._partial = f"Waiting for sound…  RMS {rms:.0f}  {meter}"
                self._status = "Play audio on your PC"
                tone = _FG_STATUS
            if self._status_lbl:
                self._status_lbl.configure(text=self._status, fg=tone)
            self._render()

        self._dispatch(_update)

    def show_error(self, message: str) -> None:
        def _update() -> None:
            self._partial = ""
            self._status = message
            if self._status_lbl:
                self._status_lbl.configure(text=message, fg=_FG_ERR)
            self._render()

        self._dispatch(_update)

    def close(self) -> None:
        self._queue.put(("quit", lambda: None))
