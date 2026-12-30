"""Wake mode in the web page reacts to "Vera", not to words that contain it."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

# Loads listener.js with a stand-in speech recognizer, switches to wake mode and
# feeds it the results a browser sends while and after a sentence is spoken.
HARNESS = """
const fs = require("fs");
const [script, sentences] = process.argv.slice(2);
globalThis.setTimeout = () => 0;
globalThis.clearTimeout = () => {};
Object.defineProperty(globalThis, "navigator", {
  value: { mediaDevices: { getUserMedia: async () => ({ getTracks: () => [] }) } },
});
const run = (spoken) => {
  let recognizer = null;
  globalThis.window = { SpeechRecognition: class { constructor() { recognizer = this; } start() {} stop() {} } };
  const listener = new Function(fs.readFileSync(script, "utf8") + "; return VeraListener;")();
  const out = { woke: 0, sent: [] };
  listener.init({ onWakeWord: () => out.woke++, onTranscript: (text) => out.sent.push(text) });
  listener.setMode("wake");
  for (const text of spoken) {
    for (const isFinal of [false, true]) {
      recognizer.onresult({ results: [Object.assign([{ transcript: text }], { isFinal })] });
    }
  }
  return out;
};
console.log(JSON.stringify(JSON.parse(sentences).map(run)));
"""


@pytest.fixture(scope="module")
def speak(tmp_path_factory):
    harness = tmp_path_factory.mktemp("wake") / "harness.js"
    harness.write_text(HARNESS, encoding="utf-8")

    def run(*spoken: str) -> dict:
        result = subprocess.run(
            [NODE, str(harness), str(ROOT / "vera" / "static" / "listener.js"), json.dumps([spoken])],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)[0]

    return run


@pytest.mark.parametrize(
    "sentence",
    [
        "There are several people here",
        "the average price went up",
        "Overall it was fine",
        "two beverages please",
        "hace calor en verano",  # Spanish: summer
        "il achèvera demain",  # French: will finish
        "nothing to do with it",
    ],
)
def test_other_words_do_not_wake(speak, sentence):
    assert speak(sentence) == {"woke": 0, "sent": []}


@pytest.mark.parametrize(
    "sentence",
    [
        "Vera what time is it",
        "ok Vera, what time is it",
        "tell me the time, Vera",
        "Vera's turn: what time is it",
        "Hey Vera what time is it",
        "hey verah what time is it",  # as a recognizer may spell it
        "hey buddy what time is it",
        "vera今何時",  # no spaces between words
        "several times I said Vera",
    ],
)
def test_wake_word_wakes_and_sends_the_sentence(speak, sentence):
    assert speak(sentence) == {"woke": 1, "sent": [sentence]}


def test_question_after_the_wake_word_is_sent(speak):
    assert speak("hey vera", "what is the average price") == {"woke": 1, "sent": ["what is the average price"]}


def test_talk_before_the_wake_word_is_not_sent(speak):
    assert speak("we saw several of them", "hey vera", "stop the music") == {"woke": 1, "sent": ["stop the music"]}
