"""Z.3: every model is told the form (the beat's line, and one sentence in
the kind's block).

Written first; run in Z.18 (phase Z: built first, tested after). Copies of
the projects saved before phase Z and phase J; invented text only; no
model. That a Novel's and a kind's requests with no form are byte for byte
as before is proven by the existing snapshot tests run unchanged
(test_x12_prompts.py, test_x13_prompts.py); the sweep for size is
test_every_request_fits.py, with fits_baseline.json compared below."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
BEFORE_Z = ROOT / "tests" / "fixtures" / "before_phase_z"
BEFORE_J = ROOT / "tests" / "fixtures" / "before_phase_j"
BASELINE = ROOT / "docs" / "publishing" / "fits_baseline.json"

from src.ai import prompt_mends as pm  # noqa: E402
from src.data import part_forms as pf  # noqa: E402
from src.data import safe_store  # noqa: E402
from src.models import project_kind as pk  # noqa: E402
from src.models.project import WriterProject  # noqa: E402


@pytest.fixture(autouse=True)
def _quiet_store():
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)
    off, old = set(pm.OFF), pm.OLD_WAY
    yield
    pm.OFF, pm.OLD_WAY = off, old
    safe_store._reset_for_tests()
    pk.forget()
    pk.set_current(None)


def _load(tmp_path, root, name):
    shutil.copytree(root / name, tmp_path / name)
    return WriterProject.load_project(str(next((tmp_path / name).glob("*.writerproj"))))


def _beat(p, ch=None, tier="small"):
    from src.ai import draft_prompts
    return draft_prompts.system("draft.beat", tier, p, task="long_form", chapter=ch)


def _block(p, ch=None):
    from src.ai import story_memory
    return story_memory.prompt_block(p, "the council", chapter=ch)


# ── The beat's line ────────────────────────────────────────────────────

@pytest.mark.parametrize("tier", ["small", "mid", "large"])
def test_a_part_with_a_form_is_told_its_form_not_the_familys(tmp_path, tier):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    ch = p.find_chapter("c1")
    before = _beat(p, ch, tier)
    assert pm.say(p, pm.BEAT_FORMS["article"]) in before          # no form: today's line
    assert _beat(p, None, tier) == before
    pf.set_form(p, "c1", "op_ed")
    after = _beat(p, ch, tier)
    assert pm.say(p, pf.FORMS["op_ed"].form_line) in after
    assert pm.BEAT_FORMS["article"] not in after and pm.say(p, pm.BEAT_FORMS["article"]) not in after
    assert _beat(p, None, tier) == before                         # a caller with no part


def test_with_the_mend_off_a_part_with_a_form_is_as_before(tmp_path):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    ch = p.find_chapter("c1")
    before_beat, before_block = _beat(p, ch), _block(p, ch)
    pf.set_form(p, "c1", "news")
    pm.OFF = set(pm.OFF) | {"form"}
    assert _beat(p, ch) == before_beat and _block(p, ch) == before_block
    pm.OFF = set(pm.OFF) - {"form"}
    pm.OLD_WAY = True
    assert pf.FORMS["news"].form_line not in _beat(p, ch)


@pytest.mark.parametrize("key", sorted(pf.FORMS))
def test_no_forms_line_is_longer_than_the_line_it_replaces(key):
    assert len(pf.FORMS[key].form_line.split()) <= len(pm.BEAT_FORMS["article"].split())
    assert len(pf.FORMS[key].form_line.split()) <= 30


# ── The sentence in the kind's block ───────────────────────────────────

def test_the_kinds_block_holds_the_forms_sentence_once(tmp_path):
    p = _load(tmp_path, BEFORE_Z, "journalism")
    ch = p.find_chapter("c2")
    before = _block(p, ch)
    assert before == _block(p)
    pf.set_form(p, "c2", "op_ed")
    after = _block(p, ch)
    said = "This article is an op-ed: an opinion piece that argues one position in the " \
           "writer's own voice."
    assert after.count(said) == 1
    assert after.replace(" " + said, "") == before
    assert _block(p) == before                                    # a caller with no part


@pytest.mark.parametrize("key", sorted(pf.FORMS))
def test_each_forms_sentence_is_short(key):
    f = pf.FORMS[key]
    assert len(f"This article is an {f.label}: {f.about}.".split()) <= 25


def test_words_follow_the_kind_and_the_writers_renamed_words(tmp_path):
    p = _load(tmp_path, BEFORE_Z, "editorial_series")
    pf.set_form(p, "c1", "column")
    assert pf.says(p, "c1").startswith("This part is a column:")
    pk.set_word(p, "chapter", "Dispatch", "Dispatches")
    assert pf.says(p, "c1").startswith("This dispatch is a column:")
    block = _block(p, p.find_chapter("c1")).lower()
    assert "this dispatch is a column:" in block
    # The kind's own note (F.0) names the label a model sees, 'chapter', on purpose.
    assert "chapter" not in block.replace("each 'chapter' below", "")


def test_a_novel_is_never_told_a_form(tmp_path):
    p = _load(tmp_path, BEFORE_J, "novel_plain")
    ch = p.find_chapter("c1")
    assert pm.form_line(p, ch) == "" and pm.part_form_line(p, ch) == ""
    assert _block(p, ch) == _block(p)
    assert _beat(p, ch) == _beat(p)


# ── Size and privacy ───────────────────────────────────────────────────

def test_fits_baseline_is_still_empty():
    """Nothing added to it (it was empty when Z.3 was built, 20 Dec)."""
    import json
    assert json.loads(BASELINE.read_text()) == {}


def test_nothing_private_is_in_what_is_told(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import kind_samples as ks
    p = _load(tmp_path, BEFORE_Z, "journalism")
    for cid, key in (("c1", "news"), ("c2", "op_ed"), ("c3", "explainer")):
        pf.set_form(p, cid, key)
    told = []
    for cid in ("c1", "c2", "c3"):
        ch = p.find_chapter(cid)
        told += [_beat(p, ch, t) for t in ("small", "mid", "large")] + [_block(p, ch)]
    for private in ks.PRIVATE + ("A council employee",):
        assert not any(private in t for t in told)
