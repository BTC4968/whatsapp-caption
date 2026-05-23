from __future__ import annotations

import json
import logging
from pathlib import Path

from vosk import KaldiRecognizer, Model, SetLogLevel

from wacap.stt.base import SttResult, StreamingSttEngine

logger = logging.getLogger(__name__)
SetLogLevel(-1)


class VoskStreamingEngine(StreamingSttEngine):
    """Local streaming STT with partial and final results."""

    def __init__(self, model_path: Path, sample_rate: int = 16000) -> None:
        if not model_path.exists():
            raise FileNotFoundError(
                f"Vosk model not found at {model_path}. Run: python scripts/download_model.py"
            )
        logger.info("Loading Vosk model from %s", model_path)
        self._model = Model(str(model_path))
        self._rate = sample_rate
        self._rec: KaldiRecognizer | None = None
        self.reset()

    def reset(self) -> None:
        self._rec = KaldiRecognizer(self._model, self._rate)
        self._rec.SetWords(True)

    def accept_pcm(self, frame: bytes) -> SttResult | None:
        if not self._rec or not frame:
            return None
        if self._rec.AcceptWaveform(frame):
            data = json.loads(self._rec.Result())
            text = (data.get("text") or "").strip()
            if text:
                return SttResult(text=text, is_final=True)
            return None
        partial = json.loads(self._rec.PartialResult())
        text = (partial.get("partial") or "").strip()
        if text:
            return SttResult(text=text, is_final=False)
        return None

    def finalize(self) -> SttResult | None:
        if not self._rec:
            return None
        data = json.loads(self._rec.FinalResult())
        text = (data.get("text") or "").strip()
        if text:
            return SttResult(text=text, is_final=True)
        return None
