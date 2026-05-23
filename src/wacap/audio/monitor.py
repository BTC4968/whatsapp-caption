from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

import numpy as np

from wacap.audio.capture import LoopbackCapture

logger = logging.getLogger(__name__)

# RMS above this ≈ sound playing (tune if too sensitive/quiet).
HEAR_THRESHOLD = 450.0


class AudioMonitorPipeline:
    """Loopback only — no STT. Shows live level to verify Windows capture."""

    def __init__(
        self,
        on_level: Callable[[float, bool], None],
        on_listening: Callable[[bool], None],
        on_error: Callable[[str], None],
        hear_threshold: float = HEAR_THRESHOLD,
    ) -> None:
        self._on_level = on_level
        self._on_listening = on_listening
        self._on_error = on_error
        self._threshold = hear_threshold
        self._capture = LoopbackCapture(on_pcm=self._on_pcm, target_rate=16000)
        self._enabled = False
        self._last_log = 0.0

    @property
    def enabled(self) -> bool:
        return self._enabled

    def start(self) -> None:
        if self._enabled:
            return
        self._enabled = True
        self._capture.start()
        self._on_listening(True)
        logger.info("Audio monitor started (no AI). Play sound on your PC.")

    def stop(self) -> None:
        if not self._enabled:
            return
        self._enabled = False
        self._capture.stop()
        self._on_listening(False)
        self._on_level(0.0, False)
        logger.info("Audio monitor stopped")

    def _on_pcm(self, pcm: bytes, _rate: int) -> None:
        if not self._enabled or not pcm:
            return
        samples = np.frombuffer(pcm, dtype=np.int16).astype(np.float32)
        rms = float(np.sqrt(np.mean(samples**2))) if samples.size else 0.0
        hearing = rms >= self._threshold
        self._on_level(rms, hearing)

        now = time.time()
        if now - self._last_log >= 1.0:
            self._last_log = now
            if hearing:
                logger.info("Sound detected — RMS %.0f (threshold %.0f)", rms, self._threshold)
            else:
                logger.debug("Monitor idle — RMS %.0f", rms)
