"""A.40 (4 Dec): the ways of writing a beat. Fake models only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_draft_engine import Writer, _engine, _ready  # noqa: E402

from src.ai import draft_ask as da, draft_engine as de, draft_way as dw  # noqa: E402


class Rec:
    """Records what each beat request was sent with."""

    def __init__(self, reply=None):
        self.w = Writer()
        self.calls = []
        self.reply = reply

    def generate_text(self, prompt, system_prompt="", **kw):
        self.calls.append({"prompt": prompt, "history": kw.get("conversation_history"),
                           "sampling": dict(getattr(self, "sampling", {}) or {}),
                           "temperature": kw.get("temperature")})
        if self.reply is not None and "You draft fiction" in (system_prompt or ""):
            return self.reply
        return self.w.generate_text(prompt, system_prompt, **kw)


def _beat_calls(llm):
    return [c for c in llm.calls if "WRITE THIS" in c["prompt"] or c["history"]]


def test_with_no_way_the_requests_are_as_before(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    llm = Rec()
    _engine(p, ch, store, s, llm).run()
    calls = _beat_calls(llm)
    assert calls and all(c["history"] is None and not c["sampling"] for c in calls)
    assert not hasattr(llm, "sampling")


def test_continuing_sends_the_writers_pages_as_the_models_own_turn(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    llm = Rec()
    eng = _engine(p, ch, store, s, llm, way=dw.WAYS["continue"])
    eng.run()
    first = next(c for c in llm.calls if c["history"])
    assert first["history"][-1]["role"] == "assistant"
    pages = first["history"][-1]["content"]
    assert pages and pages.split()[-5:] == eng.own.text.split()[-5:]     # the writer's own end
    assert "THE WAY TO WRITE IT" in first["history"][0]["content"]


def test_sampling_is_passed_and_taken_back(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    llm = Rec()
    _engine(p, ch, store, s, llm, way=dw.WAYS["sampling"]).run()
    beat = [c for c in llm.calls if c["sampling"]]
    assert beat and beat[0]["sampling"] == {"top_p": 0.95, "min_p": 0.05}
    assert not hasattr(llm, "sampling")
    assert {c["temperature"] for c in beat} <= {0.9, 1.0, 1.05}


def test_more_versions_and_more_of_the_writer(tmp_path):
    p, ch, store, s = _ready(tmp_path)
    eng = _engine(p, ch, store, s, Rec(), way=dw.WAYS["more_versions"])
    assert eng.n_versions == 5
    p2, ch2, store2, s2 = _ready(tmp_path / "b")
    small = _engine(p2, ch2, store2, s2, Rec()).request([0])
    big = _engine(p2, ch2, store2, s2, Rec(), way=dw.WAYS["more_writer"]).request([0])
    assert len(big) > len(small)


def test_copied_text_is_caught_and_never_chosen(tmp_path):
    own = "The wind rose over the dark water and the boy held the rope with both hands."
    assert da.copied("Then the wind rose over the dark water and the boy fell.", own)
    assert not da.copied("The wind rose. The boy held on.", own)
    p, ch, store, s = _ready(tmp_path)
    eng = _engine(p, ch, store, s, Rec())
    quote = " ".join(eng.own.text.split()[100:160])
    v = de.Version(quote, [], 0.5)
    w = de.Version("A fresh line of his own about the sea and the hold.", [], 0.9)
    eng._judge_copy(v)
    eng._judge_copy(w)
    from src.ai import beat_choice
    assert beat_choice.rank([v, w])[0] is w and v.failed


def test_the_barred_list_never_holds_a_name_or_a_story_word():
    drafts = ("Suddenly Ransome gazed at the tapestry. Suddenly the tapestry shimmered. "
              "Suddenly Ransome gazed again at the brig. The tapestry shimmered. ") * 3
    own = "He looked at the sea. The brig rolled. He looked again. " * 8
    words = da.overused(drafts, own, ["the brig Covenant"])
    assert "suddenly" in words and "tapestry" in words
    assert "ransome" not in words and "brig" not in words


def test_a_sentence_written_again_leaves_the_others_byte_for_byte():
    class One:
        def generate_text(self, prompt, system_prompt="", **kw):
            return "He waited."
    text = ("He looked at the sea. The brig rolled. " + "x " * 60 + "end. He looked again.\n\n"
            "Second paragraph here. And more.")
    picks = da.furthest(text, "He looked. The brig rolled. He waited.")
    out, n = da.write_again(One(), text, "He looked. The brig rolled. He waited.", "s")
    before, after = da._sentences(text.replace("\n\n", " ")), da._sentences(out.replace("\n\n", " "))
    assert n == len(picks) >= 1 and len(before) == len(after)
    for i, (a, b) in enumerate(zip(before, after)):
        assert a == b or (i in picks and b == "He waited.")
    assert out.count("\n\n") == text.count("\n\n")


def test_together_combines_the_ways():
    w = dw.together("continue", "sampling", "more_versions")
    assert w.frame == "continue" and w.top_p == 0.95 and w.versions == 5


def test_a_private_term_never_reaches_a_model_by_any_way(tmp_path):
    p, ch, store, s = _ready(tmp_path, private_term=True)
    for name in ("continue", "barred", "again"):
        llm = Rec()
        eng = _engine(p, ch, store, s, llm, way=dw.WAYS[name])
        private = getattr(eng.brief, "private", None) or []
        eng.run()
        for c in llm.calls:
            text = c["prompt"] + " ".join(h["content"] for h in c["history"] or [])
            for term in private:
                assert term not in text, (name, term)
