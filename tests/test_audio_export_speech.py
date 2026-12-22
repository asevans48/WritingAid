"""Round 241, X.1 (b): the audio export's *Format text for speech* reaches a
model (it imported a file that was never there). Fake models only."""

from __future__ import annotations

import pytest

pytest.importorskip("PyQt6")

TEXT = "Dr. Vale had 42 casks. Mr. Orme had none."


class Fake:
    def __init__(self, reply):
        self.reply, self.asked = reply, []

    def generate_text(self, prompt, system_prompt="", max_tokens=0, temperature=0.7):
        self.asked.append((prompt, max_tokens))
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def _worker(monkeypatch, llm, engine="kokoro"):
    from src.services import tts_service
    from src.ui.export_audio_dialog import _ExportWorker
    built = []
    monkeypatch.setattr(tts_service, "speech_client", lambda: built.append(1) or llm)
    return _ExportWorker([], engine, "", "", True, True), built


def test_the_text_is_sent_and_the_reply_is_spoken(monkeypatch):
    said = "Doctor Vale had forty-two casks. Mister Orme had none."
    llm = Fake(said)
    w, built = _worker(monkeypatch, llm)
    assert w._format_for_speech(TEXT) == said and w._format_for_speech(TEXT) == said
    assert len(llm.asked) == 2 and len(built) == 1          # one model for the whole export
    sent = llm.asked[0][0]
    assert sent.count(TEXT) == 1                             # the whole text, once
    # S.21 (rules_rewording, measured on in S.23b): the format line comes after it
    assert sent.rstrip().endswith("Output ONLY the complete reformatted text.")


@pytest.mark.parametrize("reply", ["", "Vale.", "Error generating text: down",
                                   RuntimeError("down"), TEXT * 30])
def test_a_reply_that_would_lose_words_is_not_used(monkeypatch, reply):
    w, _ = _worker(monkeypatch, Fake(reply))
    assert w._format_for_speech(TEXT) == TEXT


def test_with_no_model_the_text_is_read_as_written(monkeypatch):
    w, _ = _worker(monkeypatch, None)
    assert w._format_for_speech(TEXT) == TEXT


def test_read_aloud_and_the_export_build_the_same_client(monkeypatch):
    from src.ai import llm_client
    from src.config import ai_config
    from src.services import tts_service
    made = []
    monkeypatch.setattr(llm_client, "LLMClient", lambda **kw: made.append(kw) or Fake("x y"))
    monkeypatch.setattr(ai_config.AIConfig, "get_api_key", lambda self, p: "key")
    tts_service.enhance_text_for_speech("x y")
    tts_service.speech_client()
    assert len(made) == 2 and made[0] == made[1]
    monkeypatch.setattr(ai_config.AIConfig, "get_api_key", lambda self, p: "")
    assert tts_service.speech_client() is None
