"""Unit tests for the audio that VoiceActivityDetector hands back.

The detector keeps a short ring buffer of chunks heard before speech starts
and prepends it to the utterance. The chunk on which speech is detected must
appear in the returned audio exactly once, after the pre-speech chunks.
"""

from __future__ import annotations

import random

from vera.perception.vad import VADState, VoiceActivityDetector

CHUNK_BYTES = 960  # 30 ms of 16-bit mono audio at 16 kHz


class _FakeVad:
    """Stand-in for webrtcvad.Vad: a chunk is speech when its first byte is odd."""

    def is_speech(self, chunk: bytes, sample_rate: int) -> bool:
        return bool(chunk[0] & 1)


def _detector() -> VoiceActivityDetector:
    det = VoiceActivityDetector(
        sample_rate=16000,
        aggressiveness=1,
        trailing_silence_ms=60,
        chunk_duration_ms=30,
    )
    det._vad = _FakeVad()
    return det


def _chunk(tag: int) -> bytes:
    return bytes([tag]) * CHUNK_BYTES


def _tags(audio: bytes) -> list[int]:
    """The tag of every chunk in an audio buffer, in order."""
    assert len(audio) % CHUNK_BYTES == 0
    return list(audio[::CHUNK_BYTES])


def _run(det: VoiceActivityDetector, chunks: list[bytes]) -> list[list[int]]:
    """Feed chunks; return the chunk tags of each finished utterance."""
    return [_tags(r.audio_buffer) for r in map(det.process_chunk, chunks) if r.is_speech_end]


def test_onset_chunk_is_not_duplicated():
    det = _detector()
    pre = [_chunk(2), _chunk(4)]
    speech = [_chunk(3), _chunk(5)]
    trailing = [_chunk(6), _chunk(8)]
    ended = _run(det, pre + speech + trailing + [_chunk(10)])

    assert ended == [[2, 4, 3, 5, 6, 8]]
    assert det.state == VADState.SILENCE


def test_speech_on_first_chunk_is_returned_once():
    det = _detector()
    ended = _run(det, [_chunk(1), _chunk(2), _chunk(4), _chunk(6)])

    assert ended == [[1, 2, 4]]


def test_random_streams_return_each_chunk_once():
    """Every chunk fed from the ring buffer start to speech end appears once, in order."""
    for seed in range(200):
        rng = random.Random(seed)
        det = _detector()
        # Distinct even tags for silence, distinct odd tags for speech.
        n_pre = rng.randint(0, 12)
        n_speech = rng.randint(1, 6)
        pre = [_chunk(2 * i) for i in range(1, n_pre + 1)]
        speech = [_chunk(101 + 2 * i) for i in range(n_speech)]
        trailing = [_chunk(200), _chunk(202)]
        ended = _run(det, pre + speech + trailing + [_chunk(204)])

        kept_pre = pre[-9:] if pre else []  # ring buffer holds 10 chunks incl. onset
        assert ended == [_tags(b"".join(kept_pre + speech + trailing))], f"seed {seed}"
