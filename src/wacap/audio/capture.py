from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

import numpy as np
import pyaudiowpatch as pyaudio

from wacap.audio.resample import float32_to_int16_pcm, int16_bytes_to_float32, resample_linear

logger = logging.getLogger(__name__)


def _default_loopback_device(pa: pyaudio.PyAudio) -> dict[str, Any]:
    wasapi_info = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
    default_out = pa.get_device_info_by_index(wasapi_info["defaultOutputDevice"])
    print("Default output device:", default_out, flush=True)
    if default_out.get("isLoopbackDevice"):
        return default_out
    name = default_out.get("name", "")
    for loopback in pa.get_loopback_device_info_generator():
        if name and name in loopback.get("name", ""):
            return loopback
    raise RuntimeError(
        "No WASAPI loopback device found. Enable stereo mix or use default speakers."
    )


class LoopbackCapture:
    """Captures system playback via WASAPI loopback in a background thread."""

    def __init__(
        self,
        on_pcm: Callable[[bytes, int], None],
        target_rate: int = 16000,
        chunk_frames: int = 1024,
    ) -> None:
        self._on_pcm = on_pcm
        self._target_rate = target_rate
        self._chunk_frames = chunk_frames
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._device_rate = 48000
        self._channels = 2

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.is_running:
            return
        self._stop.clear()
        # Probe device on this thread so logs appear before the capture thread runs.
        pa = pyaudio.PyAudio()
        try:
            device = _default_loopback_device(pa)
            logger.info(
                "Loopback device selected: [%s] %s",
                device.get("index"),
                device.get("name"),
            )
        finally:
            pa.terminate()
        self._thread = threading.Thread(target=self._run, name="loopback-capture", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3.0)
            self._thread = None

    def _run(self) -> None:
        pa = pyaudio.PyAudio()
        stream = None
        try:
            device = _default_loopback_device(pa)
            self._device_rate = int(device["defaultSampleRate"])
            self._channels = int(device["maxInputChannels"]) or 2
            fmt = pyaudio.paFloat32
            stream = pa.open(
                format=fmt,
                channels=self._channels,
                rate=self._device_rate,
                frames_per_buffer=self._chunk_frames,
                input=True,
                input_device_index=device["index"],
                stream_callback=None,
            )
            logger.info(
                "Loopback capture started: %s @ %s Hz (%s ch)",
                device.get("name"),
                self._device_rate,
                self._channels,
            )
            while not self._stop.is_set():
                raw = stream.read(self._chunk_frames, exception_on_overflow=False)
                samples = np.frombuffer(raw, dtype=np.float32)
                if self._channels > 1:
                    samples = samples.reshape(-1, self._channels).mean(axis=1)
                resampled = resample_linear(samples, self._device_rate, self._target_rate)
                pcm = float32_to_int16_pcm(resampled)
                self._on_pcm(pcm, self._target_rate)
        except Exception:
            logger.exception("Loopback capture failed")
            raise
        finally:
            if stream is not None:
                stream.stop_stream()
                stream.close()
            pa.terminate()
