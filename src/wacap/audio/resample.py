from __future__ import annotations

import numpy as np


def float32_to_int16_pcm(samples: np.ndarray) -> bytes:
    """Convert float32 [-1, 1] to 16-bit little-endian PCM bytes."""
    clipped = np.clip(samples, -1.0, 1.0)
    ints = (clipped * 32767.0).astype(np.int16)
    return ints.tobytes()


def int16_bytes_to_float32(pcm: bytes) -> np.ndarray:
    arr = np.frombuffer(pcm, dtype=np.int16)
    return arr.astype(np.float32) / 32768.0


def resample_linear(samples: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    """Lightweight linear resample (good enough for speech STT)."""
    if src_rate == dst_rate or samples.size == 0:
        return samples
    ratio = dst_rate / src_rate
    dst_len = int(round(samples.size * ratio))
    if dst_len <= 0:
        return np.array([], dtype=np.float32)
    x_old = np.linspace(0.0, 1.0, num=samples.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=dst_len, endpoint=False)
    return np.interp(x_new, x_old, samples).astype(np.float32)
