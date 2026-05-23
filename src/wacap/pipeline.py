from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from wacap.audio.capture import LoopbackCapture
from wacap.audio.vad import SegmentEvent, SpeechSegmenter
from wacap.config import AppConfig
from wacap.db.store import TranscriptStore
from wacap.focus.windows import is_whatsapp_active
from wacap.stt.polish import GroqPolisher
from wacap.stt.vosk_engine import VoskStreamingEngine

logger = logging.getLogger(__name__)


class CaptionPipeline:
    """
    Loopback → VAD → Vosk streaming STT → optional Groq polish → SQLite.
    """

    def __init__(
        self,
        cfg: AppConfig,
        store: TranscriptStore,
        on_partial: Callable[[str], None],
        on_final: Callable[[str], None],
        on_polished: Callable[[str], None],
        on_listening: Callable[[bool], None],
        on_gate_open: Callable[[bool], None],
        on_error: Callable[[str], None],
    ) -> None:
        self._cfg = cfg
        self._store = store
        self._on_partial = on_partial
        self._on_final = on_final
        self._on_polished = on_polished
        self._on_listening = on_listening
        self._on_gate_open = on_gate_open
        self._on_error = on_error
        self._stt = VoskStreamingEngine(cfg.model_path, cfg.sample_rate)
        self._vad = SpeechSegmenter(
            sample_rate=cfg.sample_rate,
            aggressiveness=cfg.vad_aggressiveness,
            speech_start_ms=cfg.speech_start_ms,
            utterance_silence_ms=cfg.utterance_silence_ms,
        )
        self._capture = LoopbackCapture(
            on_pcm=self._on_pcm,
            target_rate=cfg.sample_rate,
            chunk_frames=cfg.capture_chunk_frames,
        )
        self._polisher: GroqPolisher | None = None
        self._polish_pool: ThreadPoolExecutor | None = None
        if cfg.polish_active():
            self._polisher = GroqPolisher(
                api_key=cfg.resolved_groq_api_key(),
                model=cfg.groq_model,
            )
            self._polish_pool = ThreadPoolExecutor(
                max_workers=2, thread_name_prefix="groq-polish"
            )
            logger.info("Groq caption polish enabled (model=%s)", cfg.groq_model)

        self._enabled = False
        self._session_id: str | None = None
        self._lock = threading.Lock()
        self._last_partial = ""
        self._last_gate: bool | None = None
        self._gate_thread: threading.Thread | None = None

    @property
    def enabled(self) -> bool:
        return self._enabled

    def start(self) -> None:
        if self._enabled:
            return
        self._enabled = True
        self._capture.start()
        self._on_listening(True)
        self._gate_thread = threading.Thread(
            target=self._gate_poll_loop, name="focus-gate", daemon=True
        )
        self._gate_thread.start()
        logger.info("Pipeline started")

    def stop(self) -> None:
        if not self._enabled:
            return
        self._enabled = False
        self._capture.stop()
        with self._lock:
            self._end_session()
        self._on_listening(False)
        self._on_gate_open(True)
        self._on_partial("")
        logger.info("Pipeline stopped")

    def shutdown(self) -> None:
        if self._polish_pool:
            self._polish_pool.shutdown(wait=False, cancel_futures=True)

    def _gate_poll_loop(self) -> None:
        while self._enabled:
            gate = self._should_process()
            if gate != self._last_gate:
                self._last_gate = gate
                self._on_gate_open(gate)
                logger.debug("Transcription gate open: %s", gate)
            time.sleep(0.4)

    def _should_process(self) -> bool:
        if self._cfg.always_listen:
            return True
        if not self._cfg.require_whatsapp_focus:
            return True
        return is_whatsapp_active(self._cfg)

    def _on_pcm(self, pcm: bytes, _rate: int) -> None:
        if not self._enabled:
            return
        if not self._should_process():
            return

        events = self._vad.process(pcm)
        for event, frame in events:
            self._handle_vad_event(event, frame)

    def _handle_vad_event(self, event: SegmentEvent, frame: bytes) -> None:
        with self._lock:
            if event == SegmentEvent.SPEECH_START:
                self._session_id = self._store.start_session(source="whatsapp_loopback")
                self._stt.reset()
                self._last_partial = ""
                logger.debug("Utterance started session=%s", self._session_id)

            elif event == SegmentEvent.SPEECH_FRAME:
                result = self._stt.accept_pcm(frame)
                if result and not result.is_final:
                    self._last_partial = result.text
                    self._on_partial(result.text)
                elif result and result.is_final and self._session_id:
                    self._persist_final(result.text)

            elif event == SegmentEvent.UTTERANCE_END:
                final = self._stt.finalize()
                if final and final.text and self._session_id:
                    if final.text != self._last_partial:
                        self._persist_final(final.text)
                    elif self._last_partial:
                        self._persist_final(self._last_partial)
                self._on_partial("")
                self._end_session()

    def _persist_final(self, text: str) -> None:
        if not self._session_id:
            return
        text = text.strip()
        if not text:
            return
        row_id = self._store.insert_transcript(self._session_id, raw_text=text)
        self._on_final(text)
        self._last_partial = ""
        if self._polisher and self._polish_pool:
            self._polish_pool.submit(self._run_polish, row_id, text)

    def _run_polish(self, row_id: int, raw_text: str) -> None:
        if not self._polisher:
            return
        try:
            polished = self._polisher.polish(raw_text)
            self._store.update_polished(row_id, polished)
            self._on_polished(polished)
            logger.info("Polished: %s", polished)
        except Exception as exc:
            logger.warning("Groq polish failed, keeping raw text: %s", exc)

    def _end_session(self) -> None:
        if self._session_id:
            self._store.end_session(self._session_id)
            self._session_id = None
