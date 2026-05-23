from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You improve speech-to-text transcripts for on-screen captions.
Fix punctuation, capitalization, and obvious word errors.
Do not add, remove, or change the meaning. Do not answer questions in the text.
Output ONLY the corrected transcript, nothing else."""


class GroqPolisher:
    """Post-process Vosk output with a Groq chat model."""

    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant") -> None:
        self._api_key = api_key
        self._model = model

    def polish(self, raw_text: str) -> str:
        raw_text = raw_text.strip()
        if not raw_text:
            return raw_text

        try:
            from groq import Groq
        except ImportError as exc:
            raise RuntimeError("Install groq: pip install groq") from exc

        client = Groq(api_key=self._api_key)
        response = client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": raw_text},
            ],
            temperature=0,
            max_tokens=1024,
        )
        out = (response.choices[0].message.content or "").strip()
        out = _strip_wrapping_quotes(out)
        if not out:
            logger.warning("Groq returned empty polish; using raw text")
            return raw_text
        return out


def _strip_wrapping_quotes(text: str) -> str:
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1].strip()
    return re.sub(r"^(?:corrected|transcript):\s*", "", text, flags=re.I).strip()
