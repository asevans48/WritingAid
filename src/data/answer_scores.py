"""Checks scored from your answers (piece M.2, README decision 20).

Every answer the writer gives a flag is counted against its check, per
kind of manuscript (a Novel, a script, an article), in 4.3's store
(``check_outcomes``): a fix made from the flag (the card's fix, Fix all,
the editor's Replace with, an edit on the flagged words) is **right**; Not
a problem, Not a claim, Common knowledge and Meant (intended) are **not
right**. A flag that simply goes is not counted; Skip is counted as 4.3
counts it and never read as either.

What is decided from the figure (``MIN_ANSWERS`` answers, four in five
right, decision 3):

* **A report's measure** (the Hook report's weak measures, the lede and
  the kicker) stays a measure until the writer's own answers reach 20 at
  four in five; a flag that met four in five on the samples is an issue
  until the writer's answers say otherwise.
* **A model's note** (the Hook report's model reading, the model's claims)
  is a note until 20 answers *for that model* at four in five; then an
  issue; below again, a note. The model's name is in the check's name, so
  a new model starts afresh and the old one's figure is kept.
* **A check on trial** (Hard to say, Could be misheard: off because they
  scored low on the samples) is offered once in a script; tried, it runs
  as notes until 20 answers; then it is offered as a full check at four in
  five, or turns itself off below (the writer can keep it on).

Counts only (check, kind, model, right, not right, the date of the last):
no text is stored; nothing leaves the computer or reaches a model. No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.data import check_outcomes as co

MIN_ANSWERS = co.MIN_ANSWERS          # 20
FOUR_IN_FIVE = co.FOUR_IN_FIVE        # 0.8

# How each was right on the samples (benchmark runs; ``docs/publishing/
# check_scores.md`` for the readiness checks, the code's own tables for the
# rest): (flags right, flags made).
_READINESS_SAMPLES = {
    "spelling_grammar": (56, 64), "passive": (3, 6), "adverbs": (4, 8),
    "filler": (8, 9), "cliches": (3, 4), "echoes": (1, 5), "sticky": (1, 17),
    "overdescribed": (4, 7)}

# The checks on trial: style kinds that start off because they scored low
# on the samples, and the kind they could be tried in.
TRIALS = {"hard_to_say": co.SCRIPT, "misheard": co.SCRIPT}

ON, FULL, OFF, KEPT, DECLINED = "on", "full", "off", "kept", "declined"

_WHERE = {co.NOVEL: "in your novels", co.SCRIPT: "in your scripts",
          co.ARTICLE: "in your articles"}


def sample(check: str) -> Optional[Tuple[int, int]]:
    """(right, made) on the samples, where it was measured."""
    if check in _READINESS_SAMPLES:
        return _READINESS_SAMPLES[check]
    try:
        if check.startswith("style:"):
            kind = check[6:]
            if kind == "claim":
                from src.utils import claim_checks
                return claim_checks.SCORES["right"], claim_checks.SCORES["flags"]
            from src.utils import ear_checks
            return ear_checks.SCORES.get(kind)
        if check.startswith("hook:"):
            from src.ai import hook_retention as hr
            got = hr.SCORES.get(check[5:])
            return (got[0], got[1]) if got else None
    except Exception:
        return None
    return None


def meets(project: Any, check: str, kind: Optional[str] = None) -> Optional[bool]:
    """Four in five right in the writer's own answers: None under 20."""
    o = co.outcome(project, check, kind)
    if o.answers < MIN_ANSWERS:
        return None
    return o.share >= FOUR_IN_FIVE


def figure(project: Any, check: str, kind: Optional[str] = None) -> str:
    """"right 17 of 20 in your scripts · 4 of 5 on the samples" (", below
    four in five, toned down" when it is); fewer than 20: "too few answers
    yet (6)"; nothing answered: ""."""
    o = co.outcome(project, check, kind)
    if not o.answers:
        return ""
    if o.answers >= MIN_ANSWERS:
        line = f"right {o.right} of {o.answers} {_WHERE[o.kind]}"
        if o.share < FOUR_IN_FIVE:
            line += ", below four in five" + (", toned down" if o.toned_down else "")
    else:
        line = f"too few answers yet ({o.answers})"
    got = sample(check)
    if got and got[1]:
        line += f" · {got[0]} of {got[1]} on the samples"
    return line


def verdict_words(project: Any, check: str, kind: Optional[str] = None) -> str:
    """The figure with what it means, for a report's note."""
    o = co.outcome(project, check, kind)
    if o.answers < MIN_ANSWERS:
        return ""
    good = o.share >= FOUR_IN_FIVE
    return (f"right {o.right} of {o.answers} {_WHERE[o.kind]}: "
            + ("meets four in five" if good else "below four in five"))


def is_issue(project: Any, check: str, sample_meets: bool = False,
             kind: Optional[str] = None) -> bool:
    """A flag shown as an issue: the writer's own figure once there are 20
    answers, the samples' until then."""
    mine = meets(project, check, kind)
    return sample_meets if mine is None else mine


# ── A model's notes ──────────────────────────────────────────────────

MODEL_NOTES = {"hook": "The model's hook reading", "kept": "The model's kept-promise reading",
               "claim": "The model's claims",
               "contradiction": "The model's reading across formats",       # G.12
               "deliver": "The model's reading of a title",                  # G.11
               "promise": "The model's open promises",                       # G.18
               # C.1, the Tests tab (a scan's are counted under the model "scan")
               "emotion": "The model's emotion readings",
               "personality": "The model's out-of-character notes",
               "voice": "The model's lines out of voice",
               "test": "The model's lines in a character's voice",
               "arc": "The model's emotion notes",                          # C.3, the Critique
               "who": "The model's “sound alike” notes",                   # C.4
               "pov": "The model's point-of-view slips",                   # C.5
               "cold": "The model's cold-read notes",                      # C.6
               "wants": "The model's wants-and-subtext readings",          # C.7
               "tone": "The model's tone readings",                        # C.8
               "knows": "The model's “too soon” notes",                   # C.9
               "facts": "The model's notes against the facts",           # C.14
               "narration": "The model's “read alike” notes",           # C.12
               "opening": "The model's hook-and-opening notes",         # C.15
               "pace": "The model's tension notes",                     # C.16
               "engage": "The model's engagement notes",                  # C.17
               "setups": "The model's setup notes",                       # C.18
               "relation": "The model's notes against your notes on two characters"}  # C.10
# G.12's notes made without a model, scored from the writer's answers.
ACROSS = {"across:pair": "Adapted parts that differ", "across:spoiler": "The spoiler guard"}


def model_name(llm: Any) -> str:
    """The model's name, as the key keeps it ("" when it has none)."""
    if llm is None:
        return ""
    try:
        from src.ai.task_server import TaskServerClient
        if isinstance(llm, TaskServerClient) and getattr(llm, "last_used", "") == "fallback":
            llm = llm.fallback_llm()
    except Exception:
        pass
    for attr in ("model", "model_name", "model_id"):
        v = getattr(llm, attr, None)
        if isinstance(v, str) and v.strip():
            return v.strip()[:120]
    return type(llm).__name__


def model_check(note: str, model: str) -> str:
    """The check a model's note of one kind is counted under."""
    return f"model:{note}|{(model or '').replace('|', '/')}"


def split_model(check: str) -> Tuple[str, str]:
    """("hook", "Cydonia") from "model:hook|Cydonia"."""
    note, _, model = check[6:].partition("|")
    return note, model


def model_is_issue(project: Any, note: str, model: str, kind: Optional[str] = None) -> bool:
    """A model's note becomes an issue only after 20 answers at four in
    five for that model; never on the samples."""
    return bool(model) and bool(meets(project, model_check(note, model), kind))


def model_line(project: Any, note: str, model: str, kind: Optional[str] = None) -> str:
    """For the report: how this model's notes of this kind have scored."""
    if not model:
        return ""
    check = model_check(note, model)
    o = co.outcome(project, check, kind)
    what = MODEL_NOTES.get(note, "The model's notes")
    if o.answers < MIN_ANSWERS:
        return (f"{what} ({model}): a note, not an issue, until you have answered 20 of them "
                f"(Right or Not right) and four in five are right; {o.answers} so far.")
    return f"{what} ({model}): {verdict_words(project, check, kind)}."


def label(check: str) -> str:
    """A scored check's name as the writer sees it."""
    if check.startswith("model:"):
        note, model = split_model(check)
        what = MODEL_NOTES.get(note, 'The model’s notes')
        if model == "scan":                              # C.1: a scan's notes (T6)
            return what.replace("The model's", "The scan's", 1)
        return f"{what} ({model})"
    if check in ACROSS:
        return ACROSS[check]
    if check.startswith("hook:"):
        try:
            from src.ai import hook_retention as hr
            return hr.FLAG_LABELS.get(check[5:], check[5:])
        except Exception:
            return check[5:]
    return co.label_of(check)


def other_figures(project: Any, kind: Optional[str] = None) -> List[Tuple[str, str]]:
    """[(name, figure)] of the scored checks that are not readiness checks
    (style kinds, a report's measures, a model's notes) answered in this
    kind, for the Checks row."""
    try:
        from src.ai import readiness as rd
        rd._load_checks()
        known = set(rd.REGISTRY)
    except Exception:
        known = set()
    out = []
    for check in sorted(co.counts(project)):
        if check in known:
            continue
        line = figure(project, check, kind)
        if line:
            out.append((label(check), line))
    return out


# ── Checks on trial ──────────────────────────────────────────────────

def trial_check(style_kind: str) -> str:
    return co.check_for_kind(style_kind)


def could_try(project: Any, style_kind: str, ticked: Optional[set]) -> bool:
    """Offer the trial: a trial check, in its kind, off, never answered."""
    if style_kind not in TRIALS or project is None or ticked is None:
        return False
    if co.kind_now(project) != TRIALS[style_kind] or style_kind in ticked:
        return False
    return not co.trial_of(project, trial_check(style_kind))


def start(project: Any, style_kind: str) -> bool:
    """The writer chose to try it: it runs as notes from here."""
    check = trial_check(style_kind)
    o = co.outcome(project, check)
    return co.set_trial(project, check, {"state": ON, "since": co._today(),
                                         "from": [o.accepted, o.rejected]})


def set_state(project: Any, style_kind: str, state: str) -> bool:
    check = trial_check(style_kind)
    trial = co.trial_of(project, check) or {"since": co._today()}
    trial["state"] = state
    return co.set_trial(project, check, trial)


def trial_counts(project: Any, style_kind: str) -> Tuple[int, int]:
    """(right, answered) since the trial started."""
    check = trial_check(style_kind)
    trial = co.trial_of(project, check)
    o = co.outcome(project, check)
    base = trial.get("from") if isinstance(trial.get("from"), list) else [0, 0]
    try:
        a0, r0 = int(base[0]), int(base[1])
    except (TypeError, ValueError, IndexError):
        a0 = r0 = 0
    right = max(0, o.accepted - a0)
    return right, right + max(0, o.rejected - r0)


def trial_state(project: Any, style_kind: str) -> str:
    return str(co.trial_of(project, trial_check(style_kind)).get("state") or "")


def trial_due(project: Any, style_kind: str) -> str:
    """FULL or OFF when a trial has its 20 answers; "" otherwise."""
    if trial_state(project, style_kind) != ON:
        return ""
    right, answered = trial_counts(project, style_kind)
    if answered < MIN_ANSWERS:
        return ""
    return FULL if right >= FOUR_IN_FIVE * answered else OFF
