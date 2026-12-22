"""The standard for prompts, measured task by task (piece X.14).

right_context.md's standard, read from what each task sends on the
invented big project (``big_project.py``) at a million-token context, as a
Small model and as a Large one:

* **in the bank**: the task's instructions come from the prompt bank
  (``prompt_bank.get`` or ``chat_system`` was asked while it was built);
* **the house rules once**: every request carries the house rules' own
  rule on formats (``house_rules`` "format", in every task's rules) once;
  ``none`` when no request does, ``some`` when only some do, ``twice``
  when one carries it twice;
* **the kind's words**: with the project set to a Podcast, the words a
  Novel would use ("chapter", "novel", "book", "manuscript", "fiction")
  that are left in lines which are not the project's own material (a
  block's name in capitals and a short quoted key do not count, as in
  ``tests/test_x13_prompts.py``);
* **ends with the instructions**: the last request's last two lines are
  the task's own words (its format, or the words asked about in a chat),
  not the project's material.

Nothing is sent anywhere. Used by ``scripts/task_table.py`` and
``tests/test_phase_x.py``. No Qt here unless a task's builder needs it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

NOVEL_WORDS = re.compile(r"(?i)\b(chapters?|novels?|novellas?|books?|manuscripts?|fiction)\b")
#: A block's name in capitals ("CURRENT CHAPTER CONTENT") keeps its words.
CAPS = re.compile(r"\b[A-Z][A-Z'’\-]*(?:\s+[A-Z][A-Z'’\-]*)*\b")
#: A key or value the app reads ("chapter") keeps its words.
SHORT_QUOTE = re.compile(r"\"[^\"\s]+(?: [^\"\s]+)?\"|'[^'\s]+'")
#: The house rules' rule on formats, short and full (``house_rules.RULES``).
FORMAT_RULE = ("Write any tag or format exactly as shown.",
               "When the instructions give a tag or a format for your reply")
ROOMY = 1_000_000, 8192
OTHER_KIND = "podcast"


def bare(text: str) -> str:
    text = SHORT_QUOTE.sub("", text or "")
    return CAPS.sub(lambda m: "" if NOVEL_WORDS.search(m.group(0)) else m.group(0), text)


def _norm(text: str) -> str:
    return " ".join((text or "").split())


@dataclass
class Standard:
    name: str
    bank: bool = False
    rules: str = "none"                       #: once · none · some · twice
    kind_words: List[str] = field(default_factory=list)
    kind_line: str = ""                       #: the first line that holds one
    ends: str = "instructions"                #: instructions · material

    @property
    def meets(self) -> bool:
        return self.bank and self.rules == "once" and not self.kind_words and \
            self.ends == "instructions"


def material(big: Any) -> str:
    """The invented project's own words: its text (``run_all.project_text``)
    and every string the saved project file holds (cards, plans, the world)."""
    from tests.fits.run_all import project_text
    from tests.fits.tasks import ASKED, PAYOFF
    out = [project_text(big)]
    out += [_norm(f"{k}: {v}") for k, v in PAYOFF.items()]   # S.15: the writer's agreed
                                                             # payoff, as the brief lists it
    out += [_norm(q) for q in ASKED]                         # S.16: what the writer asks

    def walk(x: Any) -> None:
        if isinstance(x, str):
            if len(x) > 2:
                out.append(_norm(x))
        elif isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    try:
        walk(json.loads(Path(big.path).read_text(encoding="utf-8")))
    except Exception:
        pass
    return "\n".join(out)


def kept(big: Any) -> List[str]:
    """S.16: words in the app's lines that are not the app's to change: the
    name of the genre the writer set ("Literary Fiction"), and what the app
    reads in a reply (the search tool's categories, ``chat_kind.KEEP``)."""
    out: List[str] = []
    try:
        from src.ai import chat_kind
        out += list(chat_kind.KEEP)
    except Exception:
        pass
    try:
        from src.ai.chapter_analysis_agent import resolve_genre_profile
        genre = getattr(getattr(big.project, "prose_profile", None), "genre", "") or ""
        if genre:
            out.append(resolve_genre_profile(genre).name)
    except Exception:
        pass
    try:                       # S.19: the genre the writer set, as the submission package
        from src.data import publishing_goal    # says it ("a literary fiction podcast")
        label = publishing_goal.genre_of(big.project)[1]
        if label:
            out.append(label.lower())
    except Exception:
        pass
    return [k for k in out if k]


def _own_lines(text: str, mat: str) -> List[str]:
    lines = []
    for line in (text or "").splitlines():
        ln = _norm(line)
        if len(ln) < 3 or ln in mat:
            continue
        lines.append(ln)
    return lines


def _without(line: str, keep: List[str]) -> str:
    for k in keep:
        line = line.replace(k, "")
    return line


def measure(task: Any, big: Any, mat: str) -> Standard:
    """One task against the standard (three runs of its builder), with the
    project open, as it always is in the app (``big_project.build`` opens
    it; a test's conftest closes it between tests)."""
    from src.models import project_kind as pk
    was_open = pk.current()
    pk.set_current(big.project)
    try:
        return _measure(task, big, mat)
    finally:
        pk.set_current(was_open)


def _measure(task: Any, big: Any, mat: str) -> Standard:
    from src.ai import prompt_bank
    from src.models import project_kind as pk
    from tests.fits import sweep
    from tests.fits.tasks import patched
    st = Standard(task.name)
    asked: List[str] = []
    real_get, real_chat = prompt_bank.get, prompt_bank.chat_system

    def get(*a: Any, **k: Any) -> Any:
        asked.append(str(a[0]) if a else "?")
        return real_get(*a, **k)

    def chat(*a: Any, **k: Any) -> Any:
        asked.append("chat")
        return real_chat(*a, **k)
    counts: List[int] = []
    ends: List[bool] = []
    from tests.fits.tasks import ASKED              # S.16: the words asked about end a chat
    questions = {_norm(q) for q in ASKED}
    for tier in ("small", "large"):
        with patched((prompt_bank, "get", get), (prompt_bank, "chat_system", chat)):
            _f, rec, _r = sweep.run(task, (ROOMY[0], ROOMY[1], tier), big)
        counts += [sum(s.text().count(f) for f in FORMAT_RULE) for s in rec.sent]
        if rec.sent:
            last = rec.sent[-1]
            lines = [_norm(x) for x in (last.prompt or last.system or "").splitlines()
                     if x.strip()]
            ends.append(any(x not in mat or x in questions for x in lines[-2:]))
    st.bank = bool(asked)
    if counts and max(counts) > 1:
        st.rules = "twice"
    elif counts and min(counts) == 1:
        st.rules = "once"
    elif counts and max(counts) == 1:
        st.rules = "some"
    st.ends = "instructions" if ends and all(ends) else "material"
    was = pk.kind_of(big.project)
    pk.set_kind(big.project, OTHER_KIND)
    try:
        _f, rec, _r = sweep.run(task, (ROOMY[0], ROOMY[1], "large"), big)
    finally:
        pk.set_kind(big.project, was)
    found: Dict[str, str] = {}
    keep = kept(big)
    for s in rec.sent:
        for ln in _own_lines(s.text(), mat):
            for w in NOVEL_WORDS.findall(bare(_without(ln, keep))):
                found.setdefault(w.lower(), ln)
    st.kind_words = sorted(found)
    st.kind_line = next(iter(found.values()), "")
    return st


def measure_all(names: Optional[List[str]] = None, progress: Any = None) -> Dict[str, Standard]:
    """Every task (or ``names``) on its own invented project, in a scratch
    settings folder (``env.isolated``)."""
    import tempfile
    from tests.fits import env
    tmp = Path(tempfile.mkdtemp(prefix="standard_"))
    out: Dict[str, Standard] = {}
    with env.isolated(tmp):
        from tests.fits import big_project, tasks
        big = big_project.build(tmp / "big")
        tasks.prepare(big)
        mat = material(big)
        for name in (names or sorted(tasks.TASKS)):
            out[name] = measure(tasks.TASKS[name], big, mat)
            if progress:
                progress(out[name])
    return out


#: Why a task does not meet the standard, by the group it belongs to (the
#: first prefix that matches). Read from the code on 14 Dec (X.14).
WHY: Tuple[Tuple[str, str], ...] = (
    ("critique: ", "a Critique tab report: its prompt is built in chapter_analysis_agent.py "
                   "with editorial_standards' HOW TO PUT A FINDING in place of the house "
                   "rules, and is not in the bank (X.13 gave it the kind's words in its "
                   "system and format only)"),
    ("analyze: ", "an Analyze report: analysis_prompts.py and editorial_standards, as the "
                  "Critique tab's reports; not in the bank, no house rules"),
    ("tests tab: ", "a Tests tab reading (character_tests._ask): the pattern right_context.md "
                    "calls right (fitted, the passage first, the format last) with its own "
                    "rules; not in the bank, no house rules"),
    ("companion: ", "the companion's own prompts (companion.py); not in the bank, no house "
                    "rules"),
    ("flag judge: ", "the judges' prompt (flag_judge.py), measured in X.13; not in the bank, "
                     "no house rules"),
    ("overly descriptive: ", "overdescription.py's own prompt; not in the bank, no house rules"),
    ("submission package: ", "submission_package.py's own prompts, for a finished book; not "
                             "in the bank, no house rules"),
    ("world: ", "the world and character cards' own prompts (field_synthesizer, "
                "character_profile); not in the bank, no house rules"),
    ("studio: ", "a Video Studio request (S.9 gave it the budget, not new words); not in the "
                 "bank, no house rules"),
    ("rephrase window", "the Rephrase window (rephrasing_agent.py, over 3,000 lines): its own "
                        "prompts; its chat turn and who-speaks request carry no house rules"),
    ("", "its prompt is written in its own module, outside the bank and the house rules "
         "(not one of X.12's or X.13's moves)"),
)


#: In the bank, but the house rules are not on every request.
RULES_WHY: Dict[str, str] = {
    "beat reshape": "in the bank; its house rules were measured and put back in X.12 (with "
                    "them it read a wish as a change to the beat)",
    "none": "in the bank, but no house rules are attached to it",
    "some": "in the bank with the house rules, but one of its requests (a lookup round or a "
            "second step) carries none",
    "twice": "the house rules are attached twice",
}


def why(st: Standard) -> str:
    parts = []
    if not st.bank:
        for prefix, words in WHY:
            if st.name.startswith(prefix):
                parts.append(words)
                break
    elif st.rules != "once":
        parts.append(RULES_WHY.get(st.name, RULES_WHY.get(st.rules, "")))
    if st.kind_words:
        parts.append(f"to a Podcast it still says {', '.join(st.kind_words)} "
                     f"(“{st.kind_line[:90]}”)")
    if st.ends != "instructions":
        parts.append("its last request ends with the project's own text, not its format")
    return "; ".join(parts)
