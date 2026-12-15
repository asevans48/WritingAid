"""X.13b: every request that carries a voice, built on the invented cast,
for the stored copies (``tests/data/x13b_requests_before.json``, made
before any prompt was moved) and the tests that compare with them."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from tests.voices import cast as C


class Recorder:
    """A stand-in model that records what it is sent."""

    def __init__(self, reply: str = "LINE: Yes.\nLINE: No.\nLINE: Maybe.\nWHY: short"):
        self.reply = reply
        self.sent: List[Tuple[str, str]] = []
        self.model = "stand-in"

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a, **k) -> str:
        self.sent.append((system_prompt or "", prompt or ""))
        return self.reply


def interview(p: Any) -> Dict[str, str]:
    from src.ai import character_interview as ci
    out = {}
    for c in p.characters:
        for point in ("end", "c3"):
            for compact in (False, True):
                m = ci.material(p, c, None, point, compact,
                                about="What do you think of the letter?")
                key = f"interview|{c.name}|{point}|{'compact' if compact else 'full'}"
                out[key] = ci.system_for(m)
                out[key + "|ooc"] = ci.system_for(m, ooc=True)
    return out


def tests_prompt(p: Any) -> Dict[str, str]:
    from src.ai import character_tests as ct
    out = {}
    chapter = p.manuscript.chapters[2]
    for c in p.characters:
        for ch in (None, chapter):
            llm = Recorder()
            ct.model_test(llm, p, c, chapter=ch, situation="They are asked who broke the seal.")
            system, user = llm.sent[-1]
            out[f"test|{c.name}|{getattr(ch, 'id', 'none')}"] = system + "\n\n" + user
    return out


def critique_speech(p: Any) -> Dict[str, str]:
    from src.ai import passage_critique as pc
    out = {}
    for ch in (p.manuscript.chapters[2], p.manuscript.chapters[5]):
        text = ch.content
        start = text.index("“")
        end = text.index("\n\n", text.index("\n\n", start) + 2)
        ctx = pc.build_context(p, ch, text, start, end)
        out[f"critique|{ch.id}"] = ctx.speech
    return out


def beat_speech(p: Any) -> Dict[str, str]:
    from src.ai import draft_voice as dv
    out = {}
    ch = p.manuscript.chapters[5]
    for pair in (("Brann Kell", "Marta Quill"), ("Ottoline Vasey", "Edmund Hesketh"),
                 ("Pip Larkin", "Corvin Ashe")):
        out[f"speech|{'+'.join(pair)}"] = "\n".join(
            dv._speech(p, list(pair), dv.own_before(p, ch).text))
    return out


def voice_brief(p: Any) -> Dict[str, str]:
    from src.ai import draft_voice as dv
    ch = p.manuscript.chapters[5]
    return {f"brief|{tier}": dv.voice_brief(p, ch, tier, 6000, people=["Brann Kell", "Marta Quill"],
                                            beat_text="Brann and Marta argue at the gate.")
            for tier in ("small", "mid")}


def all_requests(p: Any) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for build in (interview, tests_prompt, critique_speech, beat_speech, voice_brief):
        out.update(build(p))
    return out
