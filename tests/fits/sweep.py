"""The sweep's cases and checks (piece X.1), shared by the test and the
scripts (``scripts/fits_baseline.py``, ``scripts/task_table.py``).

A *case* is a model's context, its longest reply and its tier. Each task
(``tests/fits/tasks.py``) is run once per case with a :class:`Recorder`;
:func:`check` says what failed, in the words the baseline keeps:

* ``does not fit``: a request and its reply are more than the context
  less a tenth;
* ``instructions cut``: one of the task's marker strings (its
  instructions, its format) is not whole in what was sent;
* ``reply below need``: the reply asked for is less than the task needs,
  in one request, and the result does not say so;
* ``words not all read, not said``: the words asked about were not all
  sent, and the result does not say so;
* ``refused``: the guard refused a request (from 8,192 up), or refused
  one at 4,096 without the result saying so;
* ``nothing sent``: no request was made and the result says nothing.

A builder that sends nothing even at the largest case is broken, not a
finding: :func:`run` raises.

No Qt here.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from src.ai import context_budget as cb

from tests.fits.recorder import Recorder

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "docs" / "publishing" / "fits_baseline.json"

CONTEXTS = (4096, 8192, 16384, 32768, 131072, 1_000_000)
OUTPUTS = (512, 2048, 8192)
#: The tier that matches each window, as the app would work it out.
MATCH = {4096: "small", 8192: "small", 16384: "mid", 32768: "mid", 131072: "large",
         1_000_000: "large"}
#: Finding B10: the writer's tier choice (Large) on a small window.
LARGE_ON_SMALL = (4096, 8192)

Case = Tuple[int, int, str]

#: X.14: one more model, which no piece saw while fitting: a context of
#: 6,000 tokens, a longest reply of 1,000, set to Frontier. Nothing may fail
#: there that does not fail at 8,192 (``tests/test_phase_x.py``).
UNSEEN: "Case" = (6000, 1000, "frontier")


def cases() -> List[Case]:
    """The eighteen size cases at their own tier, then Large on the two
    small windows (six more)."""
    out = [(c, o, MATCH[c]) for c in CONTEXTS for o in OUTPUTS]
    out += [(c, o, "large") for c in LARGE_ON_SMALL for o in OUTPUTS]
    return out


def key(case: Case) -> str:
    c, o, t = case
    return f"{c}/{o}/{t}"


#: Words a result uses to tell the writer that the model was given less
#: than all, or could not answer in full (context_budget's, model_room's,
#: chat_fit's and the guard's own sentences).
SAID = ("read the first", "read in ", "left out", "Task Routing", "too long for",
        "given part of", "words left out", "was cut", "not all", "carried on",
        "summarised", "shortened", "to fit the model", "reply held")


def said(result: Any) -> bool:
    """True when the result carries a plain sentence about a cut."""
    if result is None:
        return False
    if isinstance(result, dict):                 # a reading the screen words itself
        if result.get("read") or (result.get("_read_words", 0) <
                                  result.get("_total_words", 0)):
            return True
    try:
        text = result if isinstance(result, str) else repr(result)
    except Exception:
        return False
    low = text.lower()
    return any(s.lower() in low for s in SAID)


def _norm(text: str) -> str:
    return " ".join((text or "").split())


def all_read(about: str, sent: Sequence[Any]) -> bool:
    """True when every paragraph of ``about`` is in what was sent (in any
    request, as the model was given it)."""
    if not about:
        return True
    whole = _norm("\n".join(s.text() for s in sent))
    for para in re.split(r"\n\s*\n", about):
        p = _norm(para)
        if not re.search(r"[A-Za-z]", p):       # a scene break ("* * *") is not words
            continue
        if p[:120] in whole and p[-60:] in whole:
            continue
        # a paragraph split between two requests (a chunk ends inside it):
        # read when every sentence but the one split is whole somewhere
        sents = [x for x in re.split(r"(?<=[.!?\"”])\s+", p) if len(x) >= 20]
        if len(sents) < 3 or sum(x not in whole for x in sents) > 1:
            return False
    return True


def check(task: Any, case: Case, rec: Recorder, result: Any, error: Optional[BaseException],
          big: Any) -> List[str]:
    """What failed for this task in this case (the baseline's words)."""
    ctx, _out, _tier = case
    fails: List[str] = []
    told = said(result) or (error is not None and said(str(error)))
    if not rec.asked:
        return [] if told else ["nothing sent"]
    limit = ctx - ctx // cb.HOLD_BACK
    for s in rec.sent:
        used = cb.count_messages(rec, s.prompt, s.system, s.history)
        if used + s.max_tokens > limit:
            fails.append("does not fit")
            break
    if rec.refused and (ctx >= 8192 or not told):
        fails.append("refused")
    # X.13: a request the guard refused, and the result said so (allowed at
    # 4,096), cut nothing: its instructions are looked for in it too. (A
    # chat's summary of its earlier turns may be the only request sent then.)
    asked = rec.sent + (rec.refused if told and ctx < 8192 else [])
    whole = "\n".join(s.text() for s in asked)
    if rec.sent and any(m not in whole for m in task.marks_for(case)):
        fails.append("instructions cut")
    need = task.need_for(big, case)
    if rec.sent and need and len(rec.sent) == 1 and rec.sent[0].max_tokens < need \
            and not told:
        fails.append("reply below need")
    about = task.about_for(big)
    if about and not all_read(about, rec.sent) and not told:
        fails.append("words not all read, not said")
    return fails


def run(task: Any, case: Case, big: Any) -> Tuple[List[str], Recorder, Any]:
    """Run one task in one case: (failures, the recorder, the result)."""
    ctx, out, tier = case
    rec = Recorder(ctx, out, tier, reply=task.reply)
    cb.take_note()
    fresh()
    result, error = None, None
    try:
        result = task.run(rec, big)
    except Exception as e:                       # a parser refusing the fake's reply
        error = e
    if not rec.asked and ctx == CONTEXTS[-1] and out == OUTPUTS[-1] and not said(result):
        raise AssertionError(f"{task.name}: the builder sent nothing at the largest case "
                             f"({error!r})")
    return check(task, case, rec, result, error, big), rec, result


def fresh() -> None:
    """Each case starts as a new chat would: no summary kept from the case
    before (``chat_fit`` keeps a chat's summary in memory, as the app does
    for the length of a chat)."""
    from src.ai import chat_fit
    chat_fit.forget()


# ── The baseline ─────────────────────────────────────────────────────

def load_baseline(path: Path = BASELINE) -> Dict[str, Dict[str, List[str]]]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def compare(name: str, got: Dict[str, List[str]],
            baseline: Dict[str, Dict[str, List[str]]]) -> List[str]:
    """Problems with one task's failures against the baseline: a failure
    not in it, and a baseline entry that now passes ("remove this entry")."""
    was = baseline.get(name, {})
    problems = []
    for k, fails in got.items():
        new = sorted(set(fails) - set(was.get(k, [])))
        if new:
            problems.append(f"{name} {k}: new failure {new}")
    for k, fails in was.items():
        gone = sorted(set(fails) - set(got.get(k, [])))
        if gone:
            problems.append(f"{name} {k}: now passes {gone}: remove this entry from "
                            f"fits_baseline.json")
    return problems


def write_baseline(results: Dict[str, Dict[str, List[str]]], path: Path = BASELINE) -> None:
    data = {t: {k: sorted(v) for k, v in sorted(cs.items()) if v}
            for t, cs in sorted(results.items())}
    data = {t: cs for t, cs in data.items() if cs}
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def sweep_task(task: Any, big: Any, which: Iterable[Case] = ()) -> Dict[str, List[str]]:
    """Every case for one task: {case key: failures}."""
    out = {}
    for case in (list(which) or cases()):
        fails, _rec, _res = run(task, case, big)
        out[key(case)] = fails
    return out
