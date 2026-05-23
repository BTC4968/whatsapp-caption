from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SttResult:
    text: str
    is_final: bool


class StreamingSttEngine(ABC):
    @abstractmethod
    def reset(self) -> None:
        """Start a new utterance."""

    @abstractmethod
    def accept_pcm(self, frame: bytes) -> SttResult | None:
        """Feed 16 kHz mono PCM; return partial/final when available."""

    @abstractmethod
    def finalize(self) -> SttResult | None:
        """Flush remaining audio at utterance end."""
