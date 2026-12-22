"""X.10: critique and checks, fitted to the model the writer picked.

- the sweep: no entry of the critique area is left in the baseline (the
  companion's reader pass aside: X.11's), and the baseline only shrank;
- on a roomy model each task sends what it sent before this piece
  (``tests/data/x10_requests_before.json``, made first), except where a cut
  was mended (``CHANGED_ON_PURPOSE``);
- loose threads on a sixty-chapter invented book: a setup in chapter 2 paid
  off in chapter 58 is not reported; one never paid off is, on a roomy model
  and on a small one that reads the book in parts;
- open promises: a promise in the last lines of an earlier part is sent;
- the critique report's label says what was sent, at three sizes;
- a cut reply is never parsed as a whole one;
- rule 11: a roomy model's stored readings carry no new keys.

Invented text only; recording stand-in models only.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from tests.fits.recorder import Recorder

ROOT = Path(__file__).resolve().parents[1]
BEFORE = ROOT / "tests" / "data" / "x10_requests_before.json"

#: X.11's: the companion's reader pass (its brief owned it; it passes since
#: round 186, so nothing is left).
LEFT_FOR_X11: set = set()
#: Requests meant to change on a roomy model too (each a mended cut):
#: - the critique reports: the whole chapter (was its first 2,500 words) and
#:   a label that says so; the manuscript context in its order (B17);
#: - the Analyze reports: the whole chapter (was a sample) and the records
#:   most relevant first; the claims report every sentence, 40 a request
#:   (was the first 40);
#: - the promise check: the whole chapter (was its first 6,000 characters);
#: - open promises: each earlier part whole (was its first 5,000 characters);
#: - overly descriptive, chapter: the whole chapter (was 12,000 characters);
#: - the series recap: the oldest books shortened first (was: the latest cut);
#: - continuity across manuscripts: a chapter with no plan line is described
#:   by its digest or story so far (B16; was: nothing).
CHANGED_ON_PURPOSE = {"series recap", "cross-manuscript continuity",
    "critique: pacing", "critique: voice", "critique: tension", "critique: plot",
    "critique: dialog", "critique: style", "critique: canon", "critique: grammar",
    "critique: character", "critique: worldbuilding",
    "analyze: promises", "analyze: prose_fit", "analyze: character_check",
    "analyze: plot_plan", "analyze: hints", "analyze: claims",
    "promise check", "open promises", "overly descriptive: chapter",
    # X.11: the companion's reader pass reads the chapter whole (was its
    # first part, not said); tests/test_chat_fitted.py checks the rest.
    "companion: reader pass",
    # X.13 (each a fault mended on purpose; tests/test_x13_prompts.py checks
    # the rest byte for byte against its own stored copies): the passage
    # critique's standards no longer ask for "one option" beside three
    # rewrites. (The judges' answer line was measured and put back.)
    "passage critique", "passage: suggest"}


@pytest.fixture(scope="module")
def big():
    from tests.fits import big_project, env, tasks
    tmp = Path(tempfile.mkdtemp(prefix="fits_"))
    with env.isolated(tmp):
        b = big_project.build(tmp / "big")
        tasks.prepare(b)
        yield b


def _h(s):
    return hashlib.sha256((s or "").encode()).hexdigest()


# ── The sweep ────────────────────────────────────────────────────────

def test_no_critique_entry_is_left_in_the_baseline():
    from tests.fits import sweep, tasks
    base = sweep.load_baseline()
    left = sorted(n for n, cases in base.items() if cases and n in tasks.TASKS
                  and (tasks.TASKS[n].area == "critique" or n == "passage: suggest")
                  and n not in LEFT_FOR_X11)
    assert left == []


def test_the_baseline_only_shrank():
    """No entry was added by this piece (686 entries before it, 191 after)."""
    from tests.fits import sweep
    base = sweep.load_baseline()
    assert sum(len(v) for v in base.values()) <= 191


# ── The same request on a roomy model ────────────────────────────────

def _before():
    data = json.loads(BEFORE.read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


@pytest.mark.parametrize("key", sorted(_before()))
def test_a_roomy_model_is_sent_what_it_was_before(big, key, monkeypatch):
    from tests.fits import sweep, tasks
    name, case_key = key.split("|")
    if name in CHANGED_ON_PURPOSE:
        pytest.skip("changed on purpose (see CHANGED_ON_PURPOSE)")
    c, o, t = case_key.split("/")
    from src.models import project_kind as pk
    pk.set_current(big.project)             # as when the copies were made
    from src.ai import prompt_mends          # S.10 to S.13: the house rules, tested on their own
    monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | set(prompt_mends.STANDARD)
                        | prompt_mends.BATCH)          # S.23 turned some of the batch on
    if name == "tests tab: character test":  # the voice lines, on since 18 Dec: all else as it was
        monkeypatch.setattr(prompt_mends, "OFF", prompt_mends.OFF | {"voice_tests"})
    _f, rec, _r = sweep.run(tasks.TASKS[name], (int(c), int(o), t), big)
    was = _before()[key]
    got = [[_h(s.prompt), _h(s.system), _h(json.dumps(s.history, sort_keys=True))]
           for s in rec.sent]
    assert len(got) == len(was)
    for i, (w, g) in enumerate(zip(was, got)):
        for j, what in enumerate(("prompt", "system", "history")):
            if w[j] is not None:
                assert w[j] == g[j], f"request {i + 1}: the {what} changed"


# ── Loose threads on a sixty-chapter book (B4) ───────────────────────

def _book(n=60):
    current = []
    for i in range(1, n + 1):
        ch = NS(id=f"c{i}", title=f"Chapter {i}", number=i)
        d = {"scenes": [{"pov": "Mara", "what": f"Mara walks the harbour wall in chapter {i} "
                         "and counts the boats that did not come back from the storm",
                         "purpose": "the town's grief grows"} for _ in range(3)],
             "changes": [{"who": "Mara", "how": "a little more tired"}],
             "setups": [], "payoffs": [], "reader": {"pull": 3}}
        if i == 2:
            d["setups"] = [{"what": "the locked sea chest under the stairs"},
                           {"what": "the brother who never wrote back"}]
        if i == 58:
            d["payoffs"] = [{"what": "the locked sea chest under the stairs is opened"}]
        current.append((ch, d))
    setups = [(ch, s) for ch, d in current for s in d["setups"]]
    return current, setups


def _threads_reply(prompt, _system, _n):
    """A careful reader: a setup is loose when no payoff line in the outline
    it was sent names it."""
    outline = prompt.split("SETUPS, with the chapter each appears in:")[0]
    listing = prompt.split("SETUPS, with the chapter each appears in:")[1].split("\n\n")[0]
    out = []
    for m in re.finditer(r"^(\d+)\. \[[^\]]*\] (.+)$", listing, re.M):
        if f"payoff: {m.group(2)}" not in outline:
            out.append(f"{m.group(1)} | still waiting for {m.group(2)}")
    return "\n".join(out) or "NONE"


@pytest.mark.parametrize("context", [131072, 4096, 2048])
def test_loose_threads_on_a_sixty_chapter_book(big, context):
    from src.ai import threads_fit
    from src.ai.readiness_checks.editor import THREADS_SYSTEM, parse_threads
    current, setups = _book()
    llm = Recorder(context, 2048, "large", reply=_threads_reply)
    loose, said = threads_fit.ask(llm, current, setups, THREADS_SYSTEM, parse_threads)
    reported = [setups[n - 1][1]["what"] for n, _why in loose]
    assert reported == ["the brother who never wrote back"]
    assert not llm.refused
    if context == 4096:                  # the scene lines left out, and said
        assert len(llm.sent) == 1 and "setups and payoffs" in said
        assert "Chapter 60" in llm.sent[0].prompt
    elif context == 2048:                # read in parts, and said
        assert len(llm.sent) > 1 and "parts" in said
    else:                                # one request, the whole outline
        assert len(llm.sent) == 1 and said == ""
        assert "Chapter 60" in llm.sent[0].prompt


def test_the_old_outline_lost_the_late_payoff():
    """Why B4 was a fault: the old 14,000-character outline of this book has
    neither the payoff in chapter 58 nor the book's end."""
    from src.ai import threads_fit
    current, _setups = _book()
    whole = threads_fit.outline(current)
    assert len(whole) > 14000 and "payoff:" in whole
    old = "\n\n".join("\n".join(x for x in blk.split("\n") if not x.startswith("  "))
                      for blk in whole.split("\n\n"))[:14000]
    assert "payoff:" not in old and "Chapter 60" not in old


# ── Open promises (B5) ───────────────────────────────────────────────

def _part(i, text):
    from src.ai.callbacks import Part
    return Part(scope=None, chapter=NS(id=f"e{i}"), number=i, text=text,
                label=f"Episode {i}", short=f"Episode {i}", rank=i)


@pytest.mark.parametrize("context", [131072, 8192])
def test_open_promises_reads_each_parts_close(big, context):
    from src.ai import promises_fit
    filler = "The tide came in over the harbour wall and the gulls went quiet. " * 120
    promise = "Next time we will finally open the lighthouse keeper's ledger."
    parts = [_part(i, f"Episode {i} begins at the quay. {filler}"
                      + (promise if i == 3 else "Thanks for listening.")) for i in range(1, 6)]
    llm = Recorder(context, 2048, "large")
    prompt, chosen, read, tokens = promises_fit.fit(llm, parts, "Today, the storm.",
                                                    "episodes", False)
    assert promise in prompt                             # never only the head (was [:5000])
    assert len(parts[2].text) > 5000
    assert tokens >= 1
    if context == 8192:
        assert "opening and close" in read
    else:
        assert read == "" and len(chosen) == 5


# ── The critique report's label ──────────────────────────────────────

@pytest.mark.parametrize("case", [(1000000, 8192, "large"), (16384, 8192, "mid"),
                                  (4096, 2048, "small")])
def test_the_report_label_says_what_was_sent(big, case):
    from tests.fits import sweep, tasks
    _f, rec, _r = sweep.run(tasks.TASKS["critique: pacing"], case, big)
    prompt = rec.sent[0].prompt
    m = re.search(r"CHAPTER TEXT \(([^)]*)\):\n", prompt)
    assert m
    total = len(big.long.content.split())
    body = prompt[m.end():]
    if m.group(1).startswith("all "):
        assert m.group(1) == f"all {total:,} words"
        assert " ".join(big.long.content.split()[-30:]) in " ".join(body.split())
    else:
        first, last, of = (int(x.replace(",", "")) for x in re.findall(r"[\d,]+", m.group(1)))
        assert of == total and first + last < total
        words = body.split()
        assert words[:first] == big.long.content.split()[:first]


# ── A cut reply is never read as whole ───────────────────────────────

class _Cut(Recorder):
    last_finish = "length"


def test_a_cut_overly_descriptive_reply_loses_its_last_block():
    from src.ai import overdesc_fit
    raw = ("STATEMENT [1]: She was very sad.\nVERDICT: overly descriptive\nWHY: named.\n\n"
           "STATEMENT [2]: The sea was so")
    assert "STATEMENT [2]" not in overdesc_fit.whole_blocks(raw, True)
    assert overdesc_fit.whole_blocks(raw, False) == raw


def test_a_cut_digest_drops_its_last_line_and_says_so(big):
    from src.ai import chapter_digest
    from tests.fits.tasks import _digest_reply
    llm = _Cut(131072, 8192, "large", reply=lambda p, s, n: _digest_reply(p, s, n) + "\nSCENE | Ma")
    found = chapter_digest.read_chapter(llm, big.long, big.long.content)
    assert found.get("cut") and "Task Routing" in found["cut"]
    assert all("Ma" != (s.get("pov") or "") for s in found["scenes"])


def test_a_cut_relation_reading_says_so(big):
    from src.ai import relations
    a, b = big.project.characters[0].name, big.project.characters[1].name
    reply = (f"SEES: {a} | trusts {b} a little\nSEES: {b} | wary of {a}\n"
             f"TRUST: {a} | 3\nTRUST: {b} | 2\nTURN: NONE\nAGAINST: NONE\nTRUST: {a} | ")
    llm = _Cut(131072, 8192, "large", reply=reply)
    try:
        entry = relations.read_chapter(llm, big.project, big.long, big.long.content, a, b)
    except Exception as e:                       # unreadable: the reason says it was cut
        assert "Task Routing" in str(e)
        return
    assert "Task Routing" in entry.get("cut", "")


# ── Rule 11: no new keys from a roomy model ──────────────────────────

def test_a_roomy_reading_stores_no_new_keys(big):
    from src.ai import scene_tension
    from tests.fits.tasks import TASKS
    reply = TASKS["scene tension"].reply
    short = big.chapter(2)
    llm = Recorder(1000000, 8192, "large", reply=reply)
    found = scene_tension.rate_chapter(llm, short, short.content)
    if len(short.content.split()) <= scene_tension.MAX_WORDS:
        assert "read" not in found
    small = Recorder(4096, 2048, "small", reply=reply)
    cut = scene_tension.rate_chapter(small, big.long, big.long.content, compact=True)
    assert "Task Routing" in cut["read"]


def test_a_voice_reading_from_part_of_the_sample_says_so(big):
    from src.ai import voice_profile
    sample = voice_profile.voice_sample(big.project)
    reply = ("VOICE: Plain and close.\nSTYLE: Short sentences.\nHABIT: fragments — they set "
             "the pace\nHABIT: repetition — it is the tide's")
    roomy = voice_profile.read_voice(Recorder(131072, 8192, "large", reply=reply), sample)
    assert roomy and "read" not in roomy
    small = voice_profile.read_voice(Recorder(4096, 2048, "small", reply=reply), sample,
                                     compact=True)
    assert small and "to fit the model" in small["read"]


# ── The recap keeps the latest book (item 9) ─────────────────────────

def test_the_recap_shortens_the_oldest_books_first():
    from src.ai import series_recap
    text = "\n".join(f"Book One, chapter {i}: the harbour freezes." for i in range(300)) \
        + "\nBook Two, chapter 1: the lighthouse is relit."
    kept = series_recap.latest_kept(text, 2000)
    assert len(kept) <= 2000 and kept.endswith("the lighthouse is relit.")
    assert series_recap.latest_kept("short", 2000) == "short"
