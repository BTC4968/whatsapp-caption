from __future__ import annotations

import collections
from enum import Enum, auto

import numpy as np


class SegmentEvent(Enum):
    SPEECH_START = auto()
    SPEECH_FRAME = auto()
    UTTERANCE_END = auto()


class SpeechSegmenter:
    """
    Energy-based VAD state machine (no native deps).
    Emits speech frames and utterance boundaries on 16 kHz mono 16-bit PCM.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        frame_ms: int = 20,
        aggressiveness: int = 2,
        speech_start_ms: int = 200,
        utterance_silence_ms: int = 800,
    ) -> None:
        self.sample_rate = sample_rate
        self.frame_ms = frame_ms
        self.frame_bytes = int(sample_rate * frame_ms / 1000) * 2
        # RMS threshold scales with aggressiveness 0 (low) .. 3 (high)
        thresholds = [350.0, 550.0, 800.0, 1100.0]
        self._rms_threshold = thresholds[min(3, max(0, aggressiveness))]
        self._speech_start_frames = max(1, speech_start_ms // frame_ms)
        self._silence_end_frames = max(1, utterance_silence_ms // frame_ms)
        self._ring: collections.deque[bytes] = collections.deque(maxlen=self._speech_start_frames)
        self._in_speech = False
        self._speech_frames = 0
        self._silence_frames = 0
        self._pending = bytearray()

    def _is_speech(self, frame: bytes) -> bool:
        samples = np.frombuffer(frame, dtype=np.int16)
        if samples.size == 0:
            return False
        rms = float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))
        return rms >= self._rms_threshold

    def process(self, pcm: bytes) -> list[tuple[SegmentEvent, bytes]]:
        self._pending.extend(pcm)
        events: list[tuple[SegmentEvent, bytes]] = []
        while len(self._pending) >= self.frame_bytes:
            frame = bytes(self._pending[: self.frame_bytes])
            del self._pending[: self.frame_bytes]
            is_speech = self._is_speech(frame)
            events.extend(self._handle_frame(frame, is_speech))
        return events

    def _handle_frame(self, frame: bytes, is_speech: bool) -> list[tuple[SegmentEvent, bytes]]:
        out: list[tuple[SegmentEvent, bytes]] = []
        if not self._in_speech:
            self._ring.append(frame)
            if is_speech:
                self._speech_frames += 1
            else:
                self._speech_frames = 0
            if self._speech_frames >= self._speech_start_frames:
                self._in_speech = True
                self._silence_frames = 0
                out.append((SegmentEvent.SPEECH_START, b""))
                for pre in self._ring:
                    out.append((SegmentEvent.SPEECH_FRAME, pre))
                self._ring.clear()
            return out

        if is_speech:
            self._silence_frames = 0
        else:
            self._silence_frames += 1
        out.append((SegmentEvent.SPEECH_FRAME, frame))
        if self._silence_frames >= self._silence_end_frames:
            out.append((SegmentEvent.UTTERANCE_END, b""))
            self._in_speech = False
            self._speech_frames = 0
            self._silence_frames = 0
            self._ring.clear()
        return out

    def flush(self) -> list[tuple[SegmentEvent, bytes]]:
        if self._in_speech:
            self._in_speech = False
            return [(SegmentEvent.UTTERANCE_END, b"")]
        return []
