"""add_subtitles puts the subtitles into the video, or says that it could not."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from vera.brain.agents.media_factory import AddSubtitlesTool


class _Clip:
    """Any moviepy clip: the with_* methods return the clip itself."""

    w = 1080

    def __init__(self, *args, **kwargs):
        self.audio = SimpleNamespace(write_audiofile=lambda path, logger=None: None)

    def with_start(self, *args, **kwargs):
        return self

    with_duration = with_position = with_start

    def write_videofile(self, path, **kwargs):
        open(path, "wb").close()

    def close(self):
        pass


@pytest.fixture
def media(tmp_path, monkeypatch):
    state = SimpleNamespace(texts=[], layers=[], can_render=True)

    class TextClip(_Clip):
        def __init__(self, *, text, size, **kwargs):
            if not isinstance(size[0], int):  # moviepy hands the width to Pillow
                raise TypeError(f"'{type(size[0]).__name__}' object cannot be interpreted as an integer")
            if not state.can_render:
                raise ValueError("Invalid font")
            state.texts.append(text)
            super().__init__()

    class CompositeVideoClip(_Clip):
        def __init__(self, clips):
            state.layers = clips
            super().__init__()

    class WhisperModel:
        def __init__(self, *args, **kwargs):
            pass

        def transcribe(self, path):
            return [
                SimpleNamespace(start=0.0, end=1.0, text=" Hello "),
                SimpleNamespace(start=1.0, end=2.0, text="world"),
            ], None

    moviepy = SimpleNamespace(VideoFileClip=_Clip, TextClip=TextClip, CompositeVideoClip=CompositeVideoClip)
    monkeypatch.setitem(sys.modules, "moviepy", moviepy)
    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=WhisperModel))
    state.video = tmp_path / "v.mp4"
    state.video.write_bytes(b"video")
    return state


async def test_subtitles_are_added_to_the_video(media):
    result = await AddSubtitlesTool().execute(video_path=str(media.video))
    assert result["status"] == "success", result
    assert media.texts == ["Hello", "world"]
    assert len(media.layers) == 3  # the video and two subtitles
    assert media.video.with_name("v_subtitled.mp4").exists()


async def test_nothing_rendered_is_an_error(media):
    media.can_render = False
    result = await AddSubtitlesTool().execute(video_path=str(media.video))
    assert result["status"] == "error"
    assert "Hello" in media.video.with_name("v.srt").read_text(encoding="utf-8")
    assert not media.video.with_name("v_subtitled.mp4").exists()
