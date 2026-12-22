"""A chapter that has not changed keeps its marks (piece SP.14).

Every time a chapter opened, every paragraph of it was checked again for
spelling, grammar, repeated words and style. Here the marks of a chapter are
kept, through ``src/data/kept_work.py``, once its check has finished; when it
opens again with the same text and the same rules, the marks are drawn from
what was kept and no paragraph is checked.

**Only the whole chapter.** Nearly every mark depends on the whole chapter as
well as its paragraph: a word is taken for a name by how it is written
elsewhere in the chapter, a word of the story's world by how often it comes,
a British spelling by the chapter's leaning, an acronym by whether it is
spelled out somewhere, a repeated word or phrase by the chapter's counts. So
what was kept is used only when the chapter's text (as the checks see it) is
the same as when it was kept. A chapter that changed while it was shut is
checked as before.

**Found by the chapter's id and the stamp; used only by hashes.** The stamp
(:func:`stamp`) is everything else the marks are made from; the code is added
by ``kept_work`` (``KIND``'s sources). What is kept holds a hash of the text
the checks saw, and one for each paragraph: the id only says where to look.

**What a model said is checked, not trusted.** A model's verdict on a flag
(``flag_judge``), its stored corrections (``proof_store``) and what
LanguageTool found are answers from outside the app. Each lookup a paragraph's
check made of a verdict is kept as the verdict's key (itself a hash) and a
hash of the answer then; when the chapter opens again, each is looked up again
and the paragraph is checked afresh if any answer differs. A paragraph that
had a stored correction or LanguageTool's issues is never kept: it is checked
each time, and what LanguageTool finds is laid over as before.

**What a kept mark is:** its kind, its place in the paragraph, its style kind,
the part of it a grammar mark underlines, and its reason and suggestions only
when those hold nothing but the app's own words and the marked word itself
(which is read from the paragraph again). A paragraph whose marks say more is
not kept: it is checked each time. No sentence of the writer's is kept.

No Qt here.
"""

from __future__ import annotations

import functools
import hashlib
import json
import re
import threading
import time
from typing import Any, Dict, Iterator, List, Optional, Sequence, Set, Tuple

from src.data import kept_work

SOURCES = (
    "utils/editor_flags.py", "utils/style_checks.py", "utils/style_reports.py",
    "utils/ear_flags.py", "utils/ear_checks.py", "utils/claim_flags.py",
    "utils/claim_checks.py", "utils/proofing.py", "utils/overuse.py",
    "utils/spell_checker.py", "utils/spelling_auto.py", "utils/spelling_varieties.py",
    "utils/grammar_checker.py", "utils/proof_store.py", "ai/flag_judge.py",
    "ai/style_sheet.py", "ai/intentional.py", "ai/word_suggest.py", "data/script_marks.py",
    "data/source_links.py", "utils/house_style.py", "data/people_timeline.py", "data/check_switches.py",
    "models/project_kind.py", "utils/kept_marks.py", "ui/first_check.py",
    "ui/enhanced_text_editor.py",
)
KIND = kept_work.Kind("marks", SOURCES)
KEPT = "_sp14_kept"             # on a highlighter: what was kept for the chapter opened
MADE = "_sp14_made"             # on a highlighter: each paragraph's marks as they were made
WORD = "\u2063"                 # in a kept reason: where the marked word goes
LOWER = "\u2064"                # … and where it goes in small letters ("Phrase 'mara venn'")
FIRST = "\u2062"                # … and where its first word goes ("Repeated word: 'Thunder'")

# For the tests: paragraphs drawn from what was kept, and checked afresh.
counts: Dict[str, int] = {"kept": 0, "checked": 0}

# The highlighter's own attributes that are not settings (work in hand, caches).
_NOT_SETTINGS = {
    "_kept_errors", "_block_hashes", "_full_text", "_full_text_fresh", "_typing",
    "_style_cache", "_lt_cache", "_intended_cache", "_name_cache", "edited",
    "_grammar_worker", "_grammar_rerun", "_suspended", "_doing_on_demand_check",
    "_full_grammar_check", "learn_callback", "first_check", KEPT, MADE,
    "spell_checker", "grammar_checker", "overuse_detector", "project", "_sp14_where",
    "_claim_links",
}


def _h(text: str) -> str:
    return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:20]


# ── What a model said, looked up while a paragraph is checked ──────────

_watch = threading.local()


class Looks:
    """The verdicts one paragraph's check looked up: key → hash of the answer."""

    def __init__(self) -> None:
        self.verdicts: Dict[str, str] = {}


def _answer(value: Any) -> str:
    return "" if value is None else _h(json.dumps(list(value), ensure_ascii=False))


def looked_up(key: str, value: Any) -> None:
    """``flag_judge.verdict``'s call line: what it answered, while watched."""
    looks = getattr(_watch, "looks", None)
    if looks is not None:
        looks.verdicts[key] = _answer(value)


class _Watching:
    def __init__(self) -> None:
        self.looks = Looks()

    def __enter__(self) -> Looks:
        self.before = getattr(_watch, "looks", None)
        _watch.looks = self.looks
        return self.looks

    def __exit__(self, *_a: Any) -> None:
        _watch.looks = self.before


def _still(looks: Dict[str, str]) -> bool:
    """Each verdict looked up answers as it did."""
    if not looks:
        return True
    from src.ai import flag_judge as fj
    with fj._LOCK:
        return all(_answer(fj._CACHE.get(k)) == a for k, a in looks.items())


# ── The stamp: everything the marks are made from but the text ─────────

def _plain(value: Any) -> Any:
    """``value`` as something JSON can say the same way every time."""
    from enum import Enum
    if isinstance(value, Enum):
        return f"{type(value).__name__}.{value.name}"
    if isinstance(value, dict):
        return sorted(([_plain(k), _plain(v)] for k, v in value.items()), key=repr)
    if isinstance(value, (set, frozenset)):
        return sorted((_plain(v) for v in value), key=repr)
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return None                                       # not a setting


def _settings(hl: Any) -> Dict[str, Any]:
    """Every setting the highlighter holds (modes, kinds, the stage, Focus,
    the words ignored, the ear checks off for a transcript, a source's
    links): its attributes of plain kinds, but work in hand and caches."""
    out: Dict[str, Any] = {}
    for name, value in sorted(vars(hl).items()):
        if name in _NOT_SETTINGS or callable(value):
            continue
        plain = _plain(value)
        if plain is not None or value is None:
            out[name] = plain
    for name in ("_hide_intended",):
        out[name] = getattr(hl, name, None)
    return out


def stamp(hl: Any) -> str:
    """A hash of every input of the marks but the chapter's text and the
    code (which ``kept_work`` adds): the Outcome of SP.14 lists them."""
    text = json.dumps(stamp_parts(hl), ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def stamp_parts(hl: Any) -> Dict[str, Any]:
    """What :func:`stamp` hashes."""
    project = getattr(hl, "project", None)
    parts: Dict[str, Any] = {"settings": _settings(hl)}
    spell = getattr(hl, "spell_checker", None)
    parts["spelling"] = {
        "custom": sorted(getattr(spell, "_custom_words", ()) or ()),
        "project": sorted(getattr(spell, "_project_words", ()) or ()),
        "dictionary": len(getattr(spell, "_dictionary", ()) or ()),
        "available": bool(spell.is_available()) if spell is not None else None,
    }
    try:
        from src.utils import spelling_auto, spelling_varieties as sv
        parts["variety"] = [spelling_auto.mode(project), _plain(dict(sv.current()))]
    except Exception as e:
        parts["variety"] = f"unknown: {type(e).__name__}"
    detector = getattr(hl, "overuse_detector", None)
    if detector is not None:
        parts["repeats"] = {k: _plain(v) for k, v in sorted(vars(detector).items())
                            if k in ("threshold", "phrase_threshold", "window_size",
                                     "review_low_counts", "strong_threshold",
                                     "phrase_strong_threshold", "_verdicts", "_names",
                                     "names", "_skip", "_ignored")}
    if project is not None:
        try:
            from src.ai import style_sheet as ss
            parts["style_sheet"] = sorted(
                [str(getattr(r, "kind", "")), str(getattr(r, "subject", "")),
                 str(getattr(r, "replacement", ""))] for r in ss.rules(project))
        except Exception as e:
            parts["style_sheet"] = f"unknown: {type(e).__name__}"
        try:
            from src.ai.intentional import intended_keys
            parts["intended"] = sorted(intended_keys(project))
        except Exception as e:
            parts["intended"] = f"unknown: {type(e).__name__}"
        try:
            from src.models import project_kind as pk
            parts["kind"] = str(pk.kind_of(project))
        except Exception as e:
            parts["kind"] = f"unknown: {type(e).__name__}"
        try:
            from src.utils import claim_flags
            parts["claims"] = [bool(claim_flags.applies(project)),
                               sorted(claim_flags.people(project)),
                               sorted(claim_flags.linked_words(hl))]
        except Exception as e:
            parts["claims"] = f"unknown: {type(e).__name__}"
        try:
            from src.utils import house_style                 # Z.10: only once one is chosen
            style = house_style.chosen(project)
            if style:
                parts["house_style"] = style
        except Exception as e:
            parts["house_style"] = f"unknown: {type(e).__name__}"
        parts["manuscript"] = str(getattr(getattr(project, "manuscript", None), "kind", "") or "")
        parts["subproject"] = str(getattr(project, "active_subproject_id", "") or "")
    return parts


# ── A mark kept, and back ──────────────────────────────────────────────

_WORD_RX = re.compile(r"[A-Za-z][A-Za-z'’-]*")
_vocabulary: Optional[Set[str]] = None


def app_words() -> Set[str]:
    """Every word in the source files the marks come from: the app's own
    words. A reason or a suggestion made only of these (and the marked
    word) may be kept."""
    global _vocabulary
    if _vocabulary is None:
        words: Set[str] = set()
        for rel in SOURCES:
            try:
                words.update(w.lower() for w in _WORD_RX.findall(
                    (kept_work.SRC / rel).read_text(encoding="utf-8")))
            except OSError:
                pass
        _vocabulary = words
    return _vocabulary


def _parts_of(word: str) -> List[Tuple[str, str]]:
    """What a reason may say of the marked word, each with its marker: the
    word, the word in small letters, its first word ("Repeated word:
    'Thunder'" for "Thunder thunder")."""
    out = [(word, WORD)]
    if word.lower() != word:
        out.append((word.lower(), LOWER))
    first = word.split()[0] if word.split() else ""
    if first and first not in (word, word.lower()):
        out.append((first, FIRST))
    return out


@functools.lru_cache(maxsize=4096)
def _bounded(part: str) -> "re.Pattern[str]":
    return re.compile(r"(?<![A-Za-z])" + re.escape(part) + r"(?![A-Za-z])")


@functools.lru_cache(maxsize=8192)
def _template(said: Optional[str], word: str) -> Optional[str]:
    """``said`` with the marked word put aside, if what is left is the app's
    own words only; else None (not to be kept)."""
    if said is None:
        return None
    if WORD in said or LOWER in said or FIRST in said:
        return None
    t = said
    if word:
        for part, mark in _parts_of(word):
            t = _bounded(part).sub(mark, t)
    vocab = app_words()
    left = t.replace(WORD, " ").replace(LOWER, " ").replace(FIRST, " ")
    if any(w.lower() not in vocab for w in _WORD_RX.findall(left)):
        return None
    return t


def _said(kept: str, word: str) -> str:
    """What :func:`_template` put aside, put back."""
    for part, mark in _parts_of(word):
        kept = kept.replace(mark, part)
    return kept


def to_kept(errors: Sequence[Any]) -> Optional[List[List[Any]]]:
    """Each mark as [kind, start, end, style kind, reason, suggestions,
    span replaced, parts underlined, rule]; None when one of them cannot be
    kept without the writer's words."""
    out: List[List[Any]] = []
    for e in errors:
        word = e.word or ""
        reason = _template(e.reason, word)
        if reason is None:
            return None
        sugg = None
        if e.suggestions is not None:
            sugg = []
            for s in e.suggestions:
                t = _template(s, word)
                if t is None:
                    return None
                sugg.append(t)
        extra = {k: v for k, v in vars(e).items()
                 if k not in ("error_type", "word", "start", "end", "reason", "suggestions",
                              "replace_span")}
        known = {"style_kind", "draw_segments", "rule_id"}
        if set(extra) - known:
            return None                               # something this code does not know
        rule = extra.get("rule_id")
        if rule is not None and _template(rule, "") is None:
            return None
        out.append([e.error_type.value, e.start, e.end,
                    extra.get("style_kind"), reason, sugg,
                    list(e.replace_span) if e.replace_span else None,
                    [list(s) for s in extra["draw_segments"]] if "draw_segments" in extra else None,
                    rule, "style_kind" in extra, "rule_id" in extra])
    return out


def from_kept(text: str, kept: Sequence[Sequence[Any]]) -> List[Any]:
    """The marks again, each word read from ``text``."""
    from src.utils.editor_flags import ErrorType, WritingError
    out = []
    for kind, start, end, style_kind, reason, sugg, span, segments, rule, has_kind, has_rule in kept:
        word = text[start:end]
        e = WritingError(error_type=ErrorType(kind), word=word, start=start, end=end,
                         reason=_said(reason, word),
                         suggestions=None if sugg is None else [_said(s, word) for s in sugg],
                         replace_span=tuple(span) if span else None)
        if has_kind:
            e.style_kind = style_kind
        if segments is not None:
            e.draw_segments = [tuple(s) for s in segments]
        if has_rule:
            e.rule_id = rule
        out.append(e)
    return out


# ── Opening: what was kept, if it may be used ──────────────────────────

class Opened:
    """What was kept for the chapter opened, while it may be used."""

    def __init__(self, value: Any) -> None:
        self.text = value["text"]
        self.paragraphs = value["paragraphs"]
        self._seen: Any = None          # the full text last found the same (by identity)
        self.last_block = -1            # the paragraph last drawn from it
        self.stamp_at = 0.0             # when the rules were last found the same

    def same_rules(self, hl: Any, block_number: int) -> bool:
        """The rules the marks were kept by are still the highlighter's: asked
        again as each pass over the page begins (a setting changed redraws
        the page from the top) and every few milliseconds within one, at
        about a tenth of a millisecond each time."""
        now = time.monotonic()
        if block_number > self.last_block and now - self.stamp_at < 0.004:
            self.last_block = block_number
            return True
        where = getattr(hl, "_sp14_where", None)
        if where is None or stamp(hl) != where[1][2]:
            return False
        self.last_block, self.stamp_at = block_number, now
        return True

    def same_text(self, full: str) -> bool:
        if full is self._seen:
            return True
        if _h(full) != self.text:
            return False
        self._seen = full
        return True


def _made_from(chapter_id: str, hl: Any) -> List[str]:
    return ["chapter", str(chapter_id), stamp(hl)]


def opening(hl: Any, project: Any, chapter_id: Optional[str]) -> None:
    """Asked as a chapter opens, before its first paragraph is checked: at
    most one small file read."""
    setattr(hl, MADE, {})
    setattr(hl, KEPT, None)
    hl._sp14_where = None
    if not chapter_id or project is None:
        return
    try:
        made_from = _made_from(chapter_id, hl)
        hl._sp14_where = (project, made_from)
        value = kept_work.get(project, KIND, made_from)
        if (isinstance(value, dict) and isinstance(value.get("paragraphs"), list)
                and value.get("text") == _h(hl._full_text)):
            setattr(hl, KEPT, Opened(value))
    except Exception as e:
        print(f"[kept marks] {e}")


def for_paragraph(hl: Any, text: str, block_number: int, position: int
                  ) -> Tuple[List[Any], Optional[List[Any]]]:
    """``paragraph_flags``, or the same marks from what was kept."""
    kept: Optional[Opened] = getattr(hl, KEPT, None)
    if kept is not None:
        if (not hl._full_text_fresh or hl._typing is not None or not kept.same_text(hl._full_text)
                or not kept.same_rules(hl, block_number)):
            setattr(hl, KEPT, None)                   # the chapter or a rule changed: none used
        elif 0 <= block_number < len(kept.paragraphs):
            rec = kept.paragraphs[block_number]
            if (rec is not None and rec[0] == _h(text) and _still(rec[3])
                    and not _outside(hl, text)):
                counts["kept"] += 1
                errors = from_kept(text, rec[1])
                keep = None if rec[2] is None else [errors[i] for i in rec[2]]
                _note(hl, block_number, text, errors, keep, dict(rec[3]), True)
                return errors, keep
    counts["checked"] += 1
    with _Watching() as looks:
        errors, keep = hl.paragraph_flags(text, block_number, position)
    _note(hl, block_number, text, errors, keep, looks.verdicts, False)
    return errors, keep


def _outside(hl: Any, text: str) -> bool:
    """LanguageTool's issues or a model's stored corrections for this
    paragraph: answers from outside the app, never kept."""
    try:
        if hl._lt_issues_for_block(text):
            return True
        from src.utils import proof_store
        return bool(proof_store.has(text))
    except Exception:
        return True


def _note(hl: Any, block_number: int, text: str, errors: List[Any],
          keep: Optional[List[Any]], verdicts: Dict[str, str], from_store: bool) -> None:
    made = getattr(hl, MADE, None)
    if made is None:
        return
    made[block_number] = (text, hl._full_text if hl._full_text_fresh else None, errors, keep,
                          verdicts, _outside(hl, text), from_store)


# ── Keeping, when the check has finished ───────────────────────────────

STEP_S = 0.006                  # the most one quiet turn spends making what is kept


def keep_later(hl: Any, document_texts: Sequence[str], alive: Any = None) -> None:
    """The chapter's marks kept, in quiet turns of a few milliseconds each,
    if every paragraph was checked whole, for the text as it is now and by
    the rules it was opened with, with no word being typed. Nothing is
    written when every paragraph came from what was kept (it holds the same
    already). ``document_texts``: each paragraph of the page, in order.
    ``alive``: whether the editor is still there then."""
    where = getattr(hl, "_sp14_where", None)
    made = getattr(hl, MADE, None)
    if where is None or made is None:
        return
    texts = list(document_texts)
    if (getattr(hl, KEPT, None) is not None and len(made) == len(texts)
            and all(rec[6] for rec in made.values())):
        return                                        # all from what was kept: the same
    project, made_from = where
    steps = _value_steps(hl, texts, hl._full_text, made_from)

    def turn() -> Any:
        end = time.monotonic() + STEP_S
        try:
            while time.monotonic() < end:
                next(steps)
        except StopIteration as done:
            return done.value                         # put by kept_work, this same turn
        kept_work.later(project, KIND, made_from, turn, alive=alive)
        return None                                   # more next turn
    kept_work.later(project, KIND, made_from, turn, alive=alive)


def _value(hl: Any, texts: List[str], full: str, made_from: List[str]) -> Optional[Dict[str, Any]]:
    """What is kept for the chapter, all at once (the tests)."""
    steps = _value_steps(hl, texts, full, made_from)
    while True:
        try:
            next(steps)
        except StopIteration as done:
            return done.value


def _same(a: Optional[str], b: Optional[str]) -> bool:
    """The same chapter text: the same object, or equal (the text set again
    unchanged, as a window does after loading)."""
    return a is b or (a is not None and b is not None and a == b)


def _still_whole(hl: Any, full: str) -> bool:
    made = getattr(hl, MADE, None)
    return not (made is None or hl._typing is not None or not hl._full_text_fresh
                or not _same(hl._full_text, full) or not getattr(hl, "_highlights_visible", True))


def _value_steps(hl: Any, texts: List[str], full: str, made_from: List[str]
                 ) -> Iterator[None]:
    """What is kept for the chapter, a paragraph a step; its value None when
    it cannot be (the page no longer as it was asked for, at any step)."""
    if not _still_whole(hl, full) or made_from[2] != stamp(hl):
        return None                                   # a rule changed since it was opened
    made = getattr(hl, MADE)
    paragraphs: List[Any] = []
    for n, text in enumerate(texts):
        yield
        if not _still_whole(hl, full) or getattr(hl, MADE) is not made:
            return None                               # typed in, or another chapter
        rec = made.get(n)
        if rec is None or rec[0] != text or not _same(rec[1], full):
            return None                               # not checked whole, or by other counts
        _text, _full, errors, keep, verdicts, outside, _from_store = rec
        marks = None if outside else to_kept(errors)
        order = None
        if marks is not None and keep is not None:
            ids = [id(e) for e in errors]
            if not all(id(e) in ids for e in keep):
                marks = None
            else:
                order = [ids.index(id(e)) for e in keep]
        paragraphs.append(None if marks is None else [_h(text), marks, order, dict(verdicts)])
    if made_from[2] != stamp(hl):
        return None
    return {"text": _h(full), "paragraphs": paragraphs}
