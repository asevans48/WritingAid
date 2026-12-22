"""X.13b: one voice block for every prompt that carries a character's
voice (``src/ai/voice_block.py``), and the prompts moved onto it. No model:
a recording stand-in only. The stored copies in
``tests/data/x13b_requests_before.json`` were made before any prompt was
moved (``tests/voices/requests.py``)."""

import hashlib
import json
import os
import re
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import character_interview as ci
from src.ai import character_prompts as cp
from src.ai import prompt_mends as pm
from src.ai import voice_block as vb
from tests.voices import cast as C
from tests.voices import requests as R

STORED = Path(__file__).parent / "data" / "x13b_requests_before.json"
X13B = ("voice_upto", "voice_block", "voice_tests", "voice_speech", "speech_names",
        "voice_critique", "voice_order")
#: Built, measured and put back (``prompt_mends.OFF``): the code stays for a later try.
#: ``voice_critique`` and ``voice_tests`` were turned on by the writer's word (18 Dec).
PUT_BACK = {"voice_speech", "voice_order"}


@pytest.fixture(autouse=True)
def _off_as_stored(monkeypatch):
    monkeypatch.setattr(pm, "OFF", set(pm.OFF))
    monkeypatch.setattr(pm, "OLD_WAY", False)
    from src.models import project_kind as pk
    pk.set_current(None)
    yield
    pk.set_current(None)


@pytest.fixture
def p(tmp_path):
    return C.project(tmp_path, silent=True)


def _char(p, name):
    return next(c for c in p.characters if c.name == name)


def _later_lines():
    return {l for person in C.CAST for ch in person.lines[3:] for l in ch}


# ── V1: never from after the point ─────────────────────────────────────

def test_the_end_of_chapter_3_holds_no_later_line(p):
    later = _later_lines()
    for person in C.CAST:
        b = vb.build(p, _char(p, person.name), point="c3", about="What happened at the mill?")
        assert b.lines and not (set(b.lines) & later), person.name
        assert set(b.lines) <= set(person.lines_upto(3))
        system = ci.system_for(ci.material(p, _char(p, person.name), None, "c3",
                                           about="Tell me everything."))
        low = system.lower()
        assert not any(w in low for w in C.LATER_WORDS), person.name


def test_the_old_way_did_leak(p):
    """V1 confirmed: today's interview at the end of chapter 3 shows lines
    from chapters 4 to 6."""
    pm.OFF |= set(X13B)
    system = ci.system_for(ci.material(p, _char(p, "Corvin Ashe"), None, "c3"))
    assert "Dunmore" in system or "Ferrand" in system or "levee" in system


def test_voice_upto_alone_keeps_the_old_wording(p):
    pm.OFF |= {"voice_block"}
    m = ci.material(p, _char(p, "Corvin Ashe"), None, "c3")
    assert m.get("block") is None
    assert set(m["lines"]) <= set(C.by_name("Corvin Ashe").lines_upto(3))
    assert "HOW YOU SPEAK:\n" in ci.system_for(m)


def test_at_the_end_every_chapter_may_be_read(p):
    b = vb.build(p, _char(p, "Pip Larkin"), point="end", about="What happened at Dunmore mill?")
    assert set(b.lines) & _later_lines()


# ── V2: lines chosen for the question ──────────────────────────────────

def test_lines_nearest_the_question_come_first(p):
    b = vb.build(p, _char(p, "Brann Kell"), point="end", about="the seal")
    assert "seal" in b.lines[0].lower()
    assert b.near[0] == 1.0 and b.near[0] >= max(b.near[1:])
    other = vb.build(p, _char(p, "Brann Kell"), point="end", about="the lanterns")
    assert "lantern" in other.lines[0].lower()
    assert b.lines != other.lines


def test_with_no_subject_the_most_characteristic_spread(p):
    b = vb.build(p, _char(p, "Ottoline Vasey"), point="end", about="")
    assert len(b.lines) == cp.LINES_FULL and len(set(b.lines)) == len(b.lines)
    chapters = {next(k for k, ch in enumerate(C.by_name("Ottoline Vasey").lines) if l in ch)
                for l in b.lines}
    assert len(chapters) >= 4                       # spread across the story


# ── V3, V4, V5: who they are, how they sound, no lines ─────────────────

def test_traits_show_in_speech_and_speaks_comes_first_unchanged(p):
    corvin = _char(p, "Corvin Ashe")
    b = vb.build(p, corvin, point="end")
    assert b.behaviour()[0] == corvin.speaking_style
    assert b.shows == [f"guarded: {vb.TRAITS['guarded']}", f"secretive: {vb.TRAITS['secretive']}"]
    assert "speaks:" not in b.notes
    corvin.personality_traits = ["guarded", "fond of tulips"]   # not in the table: left out
    assert vb.trait_lines(corvin) == [f"guarded: {vb.TRAITS['guarded']}"]


def test_traits_from_the_personality_words(p):
    from src.models.project import Character
    c = Character(id="x", name="X", character_type="minor", personality="guarded, quick to anger")
    assert vb.trait_lines(c) == [f"guarded: {vb.TRAITS['guarded']}"]


def test_no_reading_means_no_placeholder(p):
    sefton = _char(p, "Sefton Rook")
    system = ci.system_for(ci.material(p, sefton, None, "end", about="Hello?"))
    assert "not read yet" not in system
    assert "HOW YOU SOUND" not in system
    assert vb.NO_LINES_YOU in system
    assert "nervous: " in system                    # the card's traits still show
    pm.OFF |= set(X13B)
    old = ci.system_for(ci.material(p, sefton, None, "end"))
    assert "not read yet" in old and "(no lines yet)" in old


def test_a_reading_is_given_as_instructions(p):
    b = vb.build(p, _char(p, "Corvin Ashe"), point="end")
    text = b.sound_text()
    assert "often speaks in questions" in text and text.endswith(".")
    b = vb.build(p, _char(p, "Ottoline Vasey"), point="end")
    assert "reaches for unusual words" in b.sound_text()


def test_the_secret_and_private_values_never_appear(p, monkeypatch):
    from src.ai import privacy
    for c in p.characters:
        b = vb.build(p, c, point="end", about="What do you hide?")
        everything = json.dumps(b.__dict__, default=str)
        assert c.secret not in everything
        system = ci.system_for(ci.material(p, c, None, "end", about="What do you hide?"))
        assert c.secret not in system
        assert c.secret not in ci.system_for(ci.material(p, c, None, "end"), ooc=True)
    monkeypatch.setattr(privacy, "terms", lambda project: ["lock-keeper"])
    b = vb.build(p, _char(p, "Corvin Ashe"), point="end")
    assert "lock-keeper" not in b.notes and privacy.MARK in b.notes


def test_the_short_form_is_under_half_the_full(p):
    for c in p.characters:
        if c.name == "Sefton Rook":
            continue
        full = vb.build(p, c, point="end", about="What do you want?")
        short = vb.build(p, c, point="end", about="What do you want?", compact=True,
                         n=vb.LINES_SHORT)
        assert len(short.lines) == vb.LINES_SHORT and len(short.shows) <= vb.TRAITS_SHORT

        def words(b):
            parts = vb.interview_parts(b)
            return len(" ".join(v for v in parts.values()).split())
        assert words(short) < words(full) / 2, c.name


def test_the_interview_short_form_on_a_small_model(p):
    m = ci.material(p, _char(p, "Ottoline Vasey"), None, "end", compact=True, about="Hi")
    assert len(m["block"].lines) == vb.LINES_SHORT
    assert len(m["block"].shows) <= vb.TRAITS_SHORT


def test_record_has_no_text(p):
    b = vb.build(p, _char(p, "Marta Quill"), point="c3", about="Who took the mare?")
    rec = b.record()
    assert rec["lines"] == len(b.lines) and set(rec["measures"]) == set(
        __import__("src.ai.voice_fit", fromlist=["MEASURES"]).MEASURES)
    dumped = json.dumps(rec)
    assert not any(l in dumped for l in b.lines)
    assert b.notes not in dumped and b.speaks not in dumped


# ── The stored copies ─────────────────────────────────────────────────

def test_switches_off_give_the_stored_copies_byte_for_byte(tmp_path):
    p = C.project(tmp_path)
    stored = json.loads(STORED.read_text(encoding="utf-8"))
    pm.OFF |= set(X13B) | set(pm.STANDARD)            # S.12: the house rules on the Tests tab's
    assert R.all_requests(p) == stored
    pm.OFF -= set(X13B) | set(pm.STANDARD)
    pm.OLD_WAY = True
    assert R.all_requests(p) == stored


def _old_card_without_speaks(card: str) -> str:
    return re.sub(r"speaks: [^;]*(?:; never a straight yes)?; ", "", card)


def test_a_novel_interview_at_the_end_differs_only_as_listed(tmp_path):
    """A character with a reading and lines, asked at the end of the book:
    the request differs from the stored copy only in (1) the choice and
    order of the lines and their heading's note that they are examples of
    manner, (2) the added HOW IT SHOWS WHEN YOU SPEAK lines (the writer's
    own "speaks:" moved there, first, as written), and (3) the reading said
    as instructions."""
    p = C.project(tmp_path)
    stored = json.loads(STORED.read_text(encoding="utf-8"))
    got = R.interview(p)
    for person in C.CAST:
        old = stored[f"interview|{person.name}|end|full"]
        new = got[f"interview|{person.name}|end|full"]
        assert new != old
        old_head, old_body = old.split("\n\n", 1)
        new_head, new_body = new.split("\n\n", 1)
        assert new_head == old_head
        o = dict(re.findall(r"^(WHO YOU ARE \(the writer's notes\)|WHAT YOU KNOW BY NOW):?\s?(.*)$",
                            old_body, re.M))
        n = dict(re.findall(r"^(WHO YOU ARE \(the writer's notes\)|WHAT YOU KNOW BY NOW):?\s?(.*)$",
                            new_body, re.M))
        card_old = o["WHO YOU ARE (the writer's notes)"]
        assert f"speaks: {person.speaks}" in card_old
        assert n["WHO YOU ARE (the writer's notes)"] == card_old.replace(
            f"speaks: {person.speaks}; ", "")
        assert old.split("WHAT YOU KNOW BY NOW:")[1] == new.split("WHAT YOU KNOW BY NOW:")[1]
        shows = new_body.split("HOW IT SHOWS WHEN YOU SPEAK:\n")[1].split("\nHOW YOU SPEAK")[0]
        assert shows.split("\n")[0] == f"- {person.speaks}"
        old_lines = re.findall(r'^- "(.*)"$', old_body, re.M)
        new_lines = re.findall(r'^- "(.*)"$', new_body, re.M)
        assert len(new_lines) == len(old_lines) == cp.LINES_FULL
        assert set(new_lines) <= set(person.all_lines())
        assert f"HOW YOU SPEAK (your own lines; {vb.MANNER}):" in new_body
        assert "HOW YOU SOUND (the app's reading): sentences of about" in new_body


def test_the_put_back_changes_send_what_they_sent():
    assert PUT_BACK <= pm.OFF
    assert not (set(X13B) - PUT_BACK) & pm.OFF


def test_what_changed_as_kept(tmp_path):
    """As kept: the interview, drafting's per-speaker lines (the right
    speaker's), the Tests tab's three lines and the critique's speech part
    (the writer's word, 18 Dec). Drafting's writer's-voice order is as stored."""
    p = C.project(tmp_path)
    stored = json.loads(STORED.read_text(encoding="utf-8"))
    got = R.all_requests(p)
    assert set(got) == set(stored)
    changed = {k.split("|")[0] for k in got if got[k] != stored[k]}
    assert {"interview", "speech", "brief"} <= changed
    assert all(got[k] != stored[k] for k in got if k.startswith(("critique", "test")))
    assert [k for k in got if k.startswith("critique")] and [k for k in got
                                                             if k.startswith("test")]
    pm.OFF -= PUT_BACK
    got = R.all_requests(p)
    assert all(got[k] != stored[k] for k in got)


def test_ooc_shows_what_the_answer_was_shown(p):
    turns = [{"question": "Who broke the seal?", "answer": "Who says it was broken?"}]
    about = ci.about_for(turns, "OOC: why did you answer that way?")
    assert about == "Who broke the seal?"
    corvin = _char(p, "Corvin Ashe")
    m_in = ci.material(p, corvin, None, "end", about="Who broke the seal?")
    m_ooc = ci.material(p, corvin, None, "end", about=about)
    assert m_in["block"].lines == m_ooc["block"].lines
    ooc = ci.system_for(m_ooc, ooc=True)
    assert ooc.startswith("Step out of the character.")
    assert "HOW THEY SPEAK (their own lines;" in ooc and "HOW IT SHOWS WHEN THEY SPEAK" in ooc
    for l in m_in["block"].lines:
        assert l in ooc


def test_ask_sends_the_block_for_the_question(p):
    llm = R.Recorder(reply="Who wants to know?")
    turn = ci.ask(llm, p, _char(p, "Corvin Ashe"), None, "c3", [], "Who broke the seal?")
    assert turn["answer"] == "Who wants to know?"
    system = llm.sent[-1][0]
    assert "seal" in re.findall(r'^- "(.*)"$', system, re.M)[0].lower()
    assert not any(w in system.lower() for w in C.LATER_WORDS)


# ── The other prompts moved ───────────────────────────────────────────

def test_tests_tab_three_lines_on_the_block(p):
    from src.ai import character_tests as ct
    llm = R.Recorder()
    ct.model_test(llm, p, _char(p, "Pip Larkin"), chapter=p.manuscript.chapters[2],
                  situation="They are asked about the seal on the letter.")
    system, user = llm.sent[-1]
    assert "HOW IT SHOWS WHEN THEY SPEAK:" in user and vb.MANNER in user
    assert "not read yet" not in user
    lines = re.findall(r'^- "(.*)"$', user, re.M)
    assert set(lines) <= set(C.by_name("Pip Larkin").lines_upto(3))
    assert "seal" in lines[0].lower()


def test_critique_speech_from_before_the_passage(p):
    from src.ai import passage_critique as pc
    ch = p.manuscript.chapters[2]
    text = ch.content
    start = text.index("“")
    end = text.index("\n\n", text.index("\n\n", start) + 2)
    ctx = pc.build_context(p, ch, text, start, end)
    assert ctx.speech and "How it shows:" in ctx.speech
    quoted = re.findall(r"“([^”]+)”", ctx.speech)
    early = {l for person in C.CAST for l in person.lines_upto(3)}
    for q in quoted:
        q = q.rstrip("…")
        assert any(l.startswith(q) for l in early), q
        assert q not in text[start:end]
    assert not any(w in ctx.speech.lower() for w in C.LATER_WORDS)


def test_beat_speech_the_right_speakers_most_characteristic(p):
    """V6, and a fault found: the per-speaker lines were attributed against
    the scene's two names only, so Marta was given Pip's line."""
    from src.ai import draft_voice as dv
    own = dv.own_before(p, p.manuscript.chapters[5]).text
    pm.OFF |= {"voice_speech", "speech_names"}
    old = "\n".join(dv._speech(p, ["Brann Kell", "Marta Quill"], own))
    assert "skint" in old                           # Pip's line under Marta, before
    pm.OFF -= {"speech_names"}
    kept = "\n".join(dv._speech(p, ["Brann Kell", "Marta Quill"], own))
    assert "skint" not in kept and "Don't buy that. It's rubbish." in kept
    pm.OFF -= {"voice_speech"}                      # put back; kept for a later try
    new = dv._speech(p, ["Brann Kell", "Marta Quill"], own, "an argument at the gate")
    marta = next(x for x in new if x.startswith("Marta Quill"))
    quoted = re.findall(r"“([^”]+)”", marta)
    assert quoted and set(quoted) <= set(C.by_name("Marta Quill").all_lines())
    brann = next(x for x in new if x.startswith("Brann Kell"))
    assert "gate" in re.findall(r"“([^”]+)”", brann)[0].lower()


def test_voice_brief_passages_before_the_rules(p):
    from src.ai import draft_voice as dv
    pm.OFF -= {"voice_order"}                       # put back; kept for a later try
    brief = dv.voice_brief(p, p.manuscript.chapters[5], "mid", 6000,
                           people=["Brann Kell"], beat_text="At the gate.")
    assert brief.index("PASSAGES THE WRITER WROTE") < brief.index("WHAT IS DISTINCTIVE")
    assert brief.index("THE WRITER'S VOICE") < brief.index("PASSAGES THE WRITER WROTE")
    pm.OFF |= {"voice_order"}
    old = dv.voice_brief(p, p.manuscript.chapters[5], "mid", 6000,
                         people=["Brann Kell"], beat_text="At the gate.")
    assert old.index("PASSAGES THE WRITER WROTE") > old.index("WHAT IS DISTINCTIVE")


# ── Rule 11: nothing is written ───────────────────────────────────────

def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).exists() else None


def test_nothing_is_written_to_the_project(tmp_path):
    p = C.project(tmp_path, silent=True)
    files = sorted(tmp_path.rglob("*"))
    before = {f: _hash(f) for f in files if f.is_file()}
    R.all_requests(p)
    for c in p.characters:
        vb.build(p, c, point="c3", about="Anything?").record()
    after = {f: _hash(f) for f in sorted(tmp_path.rglob("*")) if f.is_file()}
    assert after == before


def test_a_novel_project_saved_before_opens_and_saves_unchanged(tmp_path):
    """Building every voice prompt changes nothing stored: the project saved
    after building them is byte for byte the one saved without."""
    from src.models.project import WriterProject
    p = C.project(tmp_path)
    path = Path(p.project_path)
    plain = WriterProject.load_project(str(path))
    plain.save_project(str(path))
    without = path.read_bytes()
    loaded = WriterProject.load_project(str(path))
    R.all_requests(loaded)
    for c in loaded.characters:
        ci.system_for(ci.material(loaded, c, None, "c3", about="Hi"), ooc=True)
    loaded.save_project(str(path))

    def _stamp_free(raw):                           # the save's own time stamp aside
        return re.sub(rb'"(?:last_modified|modified|saved_at|updated_at)": "[^"]*"', b"", raw)
    assert _stamp_free(path.read_bytes()) == _stamp_free(without)
    assert [ch.content for ch in WriterProject.load_project(str(path)).manuscript.chapters] == \
        [C.chapter_text(n) for n in range(1, 7)]
