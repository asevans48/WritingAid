"""A chapter revised from its critique, passage by passage (A.31, 4 Dec).

The plan groups the notes the writer took by passage (whole paragraphs,
two touching notes' paragraphs joined, held under about 450 words: A.19
measured that a model returns that much whole). Each passage is asked
for three times (``draft_engine.VERSIONS``), the versions differing in
the writer's passages shown and the temperature; each version is checked:

* ``rewrite_quality.check_rewrite`` (names, person and tense, length,
  copied context, new facts, stock phrases), the do-not-write list;
* :func:`untouched_kept`: sentences no note touches (and not next to a
  mend) come back word for word, nine in ten or it is a fix;
* :func:`note_met`: the passage a note names is no longer there word for
  word, a repeated word's count is down; a note the app cannot measure is
  a note, not a fix;
* :func:`flow`: the seven checks of the design's *Flow*;
* the writer's own lines kept word for word.

At most one mend of the best failing version (never for the voice
alone); the best by (fixes, untouched kept, flow findings, voice fit).
If the best still has a fix the passage is **left as it was** and the
report says which and why. When the chapter is whole every changed
passage's joins are read again; a join that still fails gets one
``revise.join`` request (only the two sentences at it, inside the
passage) and, still failing, is named in the report and flagged on its
change.

:func:`land` puts the revised chapter in a **new draft that is not the
main one** (the writer, 4 Dec; ``revise_draft.add``), lists the changes
pending (A.29) and records the changed paragraphs as the model's
(``drafted_text.record``, ``how="revision"``).

Every request is sized with ``model_room`` (a cut passage is carried
on), redacted for private terms, and holds the story so far (A.39) when
kept. The gate (``revise_session.Session.may_revise``) is asked before
every passage.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.ai import revise_changes as rc, revise_notes as rn

PASSAGE_WORDS = 450
VERSIONS = 3
TEMPERATURES = (0.7, 0.9, 0.5)
UNTOUCHED = 0.9            # share of untouched sentences that must come back word for word
CONNECTIVES = ("but", "yet", "so", "then", "still", "instead", "however", "and")
PRONOUNS = ("he", "she", "it", "they", "this", "that", "him", "her", "them")
_PERSON = {"he": ("he", "him", "his", "himself", "boy", "man", "lad", "fellow", "father",
                  "uncle", "brother", "son", "captain"),
           "she": ("she", "her", "hers", "herself", "girl", "woman", "lady", "mother", "aunt",
                   "sister", "daughter"),
           "they": ("they", "them", "their", "men", "women", "people", "children", "boys")}
_TIME = ("dawn", "morning", "noon", "midday", "afternoon", "evening", "dusk", "night",
         "midnight", "sunrise", "sunset")
_COMMON = set("""the a an and or but of to in on at by for with from as is was were be been are it
its this that these those not no so than then into about over his her him she he they them their
there here had has have did does do would could should will just only very what when where which
who whom while all any each some out off down up back again still even once i me my we our you
your said says upon one two""".split())


@dataclass
class Finding:
    kind: str
    text: str
    weight: str = "fix"          # fix | note

    def __str__(self) -> str:
        return self.text


# ── Paragraphs and the plan ───────────────────────────────────────────

def paragraph_spans(text: str) -> List[Tuple[int, int]]:
    out, pos = [], 0
    for m in re.finditer(r"\n\s*\n", text or ""):
        if text[pos:m.start()].strip():
            out.append((pos, m.start()))
        pos = m.end()
    if (text or "")[pos:].strip():
        out.append((pos, len(text)))
    return out


@dataclass
class Passage:
    start: int
    end: int
    notes: List[rn.Note]
    text: str = ""

    @property
    def words(self) -> int:
        return len(self.text.split())


@dataclass
class Plan:
    passages: List[Passage] = field(default_factory=list)
    left: List[Tuple[rn.Note, str]] = field(default_factory=list)

    @property
    def notes(self) -> List[rn.Note]:
        return [n for p in self.passages for n in p.notes]


def plan(notes: Sequence[rn.Note], text: str, brief: Any = None, *,
         taken: Optional[Sequence[str]] = None, words: int = PASSAGE_WORDS) -> Plan:
    """The taken notes grouped by passage; the rest under ``left`` with why."""
    out = Plan()
    want = set(taken) if taken is not None else None
    paras = paragraph_spans(text)

    def para_of(i: int) -> int:
        return next((k for k, (s, e) in enumerate(paras) if s <= i < e or i == e), -1)

    groups: Dict[Tuple[int, int], List[rn.Note]] = {}
    for n in notes:
        if want is not None and n.id not in want:
            continue
        if want is None and n.state != "taken":
            continue
        if n.state in ("refused", "left"):
            continue
        if n.found == "whole":
            out.left.append((n, "it is about the whole chapter: say where and what, and I can "
                                "act on it"))
            continue
        if not n.located:
            out.left.append((n, "its passage could not be found; the chapter may have changed"))
            continue
        a, b = para_of(n.start), para_of(max(n.start, n.end - 1))
        if a < 0 or b < 0:
            out.left.append((n, "its passage could not be found"))
            continue
        groups.setdefault((a, b), []).append(n)
    spans = sorted(groups)
    merged: List[Tuple[int, int, List[rn.Note]]] = []
    for a, b in spans:
        if merged and a <= merged[-1][1] + 1:
            pa, pb, pn = merged[-1]
            nb = max(pb, b)
            size = len(text[paras[pa][0]:paras[nb][1]].split())
            if size <= words:
                merged[-1] = (pa, nb, pn + groups[(a, b)])
                continue
        merged.append((a, b, list(groups[(a, b)])))
    for a, b, ns in merged:
        s, e = paras[a][0], paras[b][1]
        out.passages.append(Passage(s, e, ns, text[s:e]))
    return out


def about_to_change(p: Plan, text: str, *, word: str = "chapter", models: str = "",
                    voice: str = "") -> str:
    """The one message before anything changes."""
    total = max(1, len(text.split()))
    share = sum(x.words for x in p.passages) / total
    lines = [f"**What I am about to change** ({len(p.passages)} "
             f"passage{'s' if len(p.passages) != 1 else ''}, about {share:.0%} of the {word}):"]
    for i, x in enumerate(p.passages, 1):
        first = " ".join(x.text.split()[:12])
        lines.append(f"{i}. “{first}…” for: " + "; ".join(n.problem for n in x.notes))
    if p.left:
        lines.append("Left for you: " + "; ".join(f"“{n.problem}” ({why})" for n, why in p.left))
    if voice:
        lines.append(voice)
    if models:
        lines.append(models)
    lines.append("Nothing changes until you say **Revise it**. The revision goes into a new "
                 "draft beside your main one, with every change highlighted.")
    return "\n".join(lines)


# ── The checks ────────────────────────────────────────────────────────

def _sents(text: str) -> List[str]:
    return [text[s:e] for s, e in rn.sentence_spans(text or "")]


def _k(s: str) -> str:
    return " ".join((s or "").split())


def _first_word(s: str) -> str:
    m = re.match(r"[\W_]*([A-Za-z']+)", s or "")
    return m.group(1).lower() if m else ""


_WHOLE_PARAGRAPH = re.compile(r"\b(every|each|all|throughout|the paragraph|this paragraph|"
                              r"\w+ times\b|times in)\b", re.I)


def touched_span(note: rn.Note, passage: "Passage") -> Tuple[int, int]:
    """The part of ``passage`` a note asks to change, relative to it: the
    quoted words, or their whole paragraph when the note speaks of the
    paragraph ("every tag", "the adverbs throughout", "six times"). A.32,
    4 Dec: the tags note was failed for changing the tags it asked for."""
    s, e = note.start - passage.start, note.end - passage.start
    if _WHOLE_PARAGRAPH.search(f"{note.problem} {note.fix}"):
        for ps, pe in paragraph_spans(passage.text):
            if ps <= max(0, s) < pe or ps < e <= pe:
                return ps, pe
    return s, e


def untouched_kept(old: str, new: str, touched: Sequence[Tuple[int, int]] = ()) -> float:
    """The share of the old passage's sentences that no note touched (and
    that are not next to one that was) which came back word for word."""
    spans = rn.sentence_spans(old)
    hit = [any(s < te and e > ts for ts, te in touched) for s, e in spans]
    near = [hit[i] or (i > 0 and hit[i - 1]) or (i + 1 < len(hit) and hit[i + 1])
            for i in range(len(hit))]
    keep = [_k(old[s:e]) for (s, e), n in zip(spans, near) if not n]
    if not keep:
        return 1.0
    have = {_k(x) for x in _sents(new)}
    return sum(1 for x in keep if x in have) / len(keep)


_REPEAT = re.compile(r"['‘\"“](\w+)['’\"”][^.]*?\b(?:used|repeated)\b[^.]*?\b(\w+) times", re.I)


def note_met(note: rn.Note, old: str, new: str) -> Tuple[Optional[bool], str]:
    """(met: True, False, or None when the app cannot measure it; why)."""
    m = _REPEAT.search(note.problem or "")
    if m:
        w = m.group(1).lower()
        count = lambda t: len(re.findall(rf"\b{re.escape(w)}\b", t, re.I))
        if count(new) < count(old):
            return True, ""
        return False, f"“{w}” is still used {count(new)} times"
    q = _k(note.quote).strip("“”\"' ")
    if q and len(q.split()) >= 3:
        if q.lower() in _k(new).lower():
            return False, "the passage the note names is still there word for word"
        return True, ""
    return None, ""


def _names(text: str) -> List[str]:
    return [m.group(0) for m in re.finditer(r"(?<=[a-z,;:] )[A-Z][a-z]{2,}", text or "")]


def _things(text: str) -> List[str]:
    return [m.group(1).lower() for m in re.finditer(r"\b(?:the|that|this) ([a-z]{4,})\b",
                                                   text or "", re.I)]


def flow(before: str, passage: str, after: str, old_passage: str, *,
         spread: float = 0.0) -> List[Finding]:
    """The seven flow checks of a revised passage, read in place. Quiet
    when the passage is as it was."""
    from src.ai.rewrite_quality import restated_sentences, similarity
    out: List[Finding] = []
    if _k(passage) == _k(old_passage):
        return out
    old_s, new_s = _sents(old_passage), _sents(passage)
    new_keys = {_k(s) for s in new_s}
    gone = [s for s in old_s if _k(s) not in new_keys]
    after_s = _sents(after)[:2]
    before_s = _sents(before)
    after_lead = " ".join(after_s)

    # 1. a dangling reference: a name or a thing only a gone sentence introduced
    for g in gone:
        for name in set(_names(g) + re.findall(r"\b[A-Z][a-z]{2,}\b", g)):
            if name.lower() in _COMMON or name in passage or name in before:
                continue
            if name in after_lead:
                out.append(Finding("dangling", f"“{name}” is still named after the passage, "
                                               "but the sentence that brought them in is gone."))
        for thing in set(_things(g)):
            if thing in _COMMON or re.search(rf"\b{thing}\b", passage + before, re.I):
                continue
            if re.search(rf"\b(?:the|that|this) {thing}\b", after_lead, re.I):
                out.append(Finding("dangling", f"“the {thing}” is referred to after the "
                                               "passage, but the sentence it came from is gone."))

    # 2. a pronoun with nothing before it
    lead = after_s[0] if after_s else ""
    pron = re.search(r"\b(?:says|said|cried|asked) (he|she|they)\b|^[\W_]*(He|She|They)\b", lead)
    if pron:
        p = (pron.group(1) or pron.group(2)).lower()
        refs = _PERSON.get(p, ())
        # the sentence just before the pronoun: someone it can point back to
        last_old, last_new = " ".join(old_s[-1:]), " ".join(new_s[-1:])
        old_has = any(re.search(rf"\b{r}\b", last_old.lower()) for r in refs) or \
            bool(re.search(r"\b[A-Z][a-z]{2,}\b", last_old[1:]))
        new_has = any(re.search(rf"\b{r}\b", last_new.lower()) for r in refs) or \
            bool(re.search(r"\b[A-Z][a-z]{2,}\b", last_new[1:]))
        if old_has and not new_has:
            out.append(Finding("pronoun", f"“{p}” after the passage has no one before it now."))

    # 3. a connective whose partner was cut (and nothing took its place)
    before_last = _k(before_s[-1]) if before_s else ""
    new_keys_l = [_k(x) for x in new_s]
    old_keys_l = [_k(x) for x in old_s]
    candidates = [(i, s) for i, s in enumerate(new_s)] + \
        ([(len(new_s), after_s[0])] if after_s else [])
    for i, s in candidates:
        if _first_word(s) not in CONNECTIVES:
            continue
        k = _k(s)
        if i == len(new_s):                            # the sentence after the passage
            j = len(old_s)
        elif k in old_keys_l:
            j = old_keys_l.index(k)
        else:
            continue
        old_pred = old_keys_l[j - 1] if j > 0 else before_last
        new_pred = new_keys_l[i - 1] if i > 0 else before_last
        if not old_pred or old_pred in new_keys_l or old_pred == before_last:
            continue
        earlier = set(old_keys_l[:max(0, j - 1)]) | {before_last}
        if new_pred in earlier:
            out.append(Finding("connective", f"“{s.split()[0]}” opens a sentence whose partner "
                                             "was cut."))

    # 4. a restated join
    last_before = before.strip().split("\n\n")[-1] if before.strip() else ""
    first_after = after.strip().split("\n\n")[0] if after.strip() else ""
    for text, other, where in ((" ".join(new_s[:1]), last_before, "start"),
                               (" ".join(new_s[-1:]), first_after, "end")):
        if text and other and restated_sentences(text, other):
            was = " ".join(old_s[:1]) if where == "start" else " ".join(old_s[-1:])
            if not restated_sentences(was, other):
                out.append(Finding("restated", f"The passage's {where} says again what the text "
                                               f"{'before' if where == 'start' else 'after'} it "
                                               "says."))

    # 5. an echo at the join
    def echo(a: str, b: str) -> str:
        fa, fb = _first_word(a), _first_word(b)
        if fa and fa == fb and fa not in _COMMON:
            return fa
        wa = {w.lower() for w in re.findall(r"[A-Za-z']{6,}", a)} - _COMMON
        wb = {w.lower() for w in re.findall(r"[A-Za-z']{6,}", b)} - _COMMON
        both = wa & wb
        return sorted(both)[0] if both else ""
    pairs = [((before_s[-1] if before_s else ""), (new_s[0] if new_s else ""),
              (before_s[-1] if before_s else ""), (old_s[0] if old_s else "")),
             ((new_s[-1] if new_s else ""), (after_s[0] if after_s else ""),
              (old_s[-1] if old_s else ""), (after_s[0] if after_s else ""))]
    for a, b, oa, ob in pairs:
        w = echo(a, b) if a and b else ""
        if w and w != (echo(oa, ob) if oa and ob else ""):
            out.append(Finding("echo", f"“{w}” is echoed across the join."))

    # 6. a jump in rhythm (a note)
    changed = [s for s in new_s if _k(s) not in {_k(o) for o in old_s}]
    near = (before_s[-3:] + after_s)
    if changed and near and spread > 0:
        mean = lambda ss: sum(len(x.split()) for x in ss) / max(1, len(ss))
        if abs(mean(changed) - mean(near)) > spread:
            out.append(Finding("rhythm", "The changed sentences run "
                               f"{'longer' if mean(changed) > mean(near) else 'shorter'} than "
                               "the text round them, more than the writer's own do.", "note"))

    # 7. time and place carried across the join
    def last_time(t: str) -> str:
        found = re.findall(rf"\b({'|'.join(_TIME)})\b", t, re.I)
        return found[-1].lower() if found else ""
    first_after_time = (re.findall(rf"\b({'|'.join(_TIME)})\b", after_lead, re.I) or [""])[0].lower()
    t_old, t_new = last_time(old_passage), last_time(passage)
    if first_after_time and t_new and t_new != t_old and t_old == first_after_time:
        out.append(Finding("time", f"The passage now ends at {t_new}, but the text after it "
                                   f"is still at {t_old}."))
    return out


def own_lines_kept(old: str, new: str, lines: Sequence[str]) -> List[str]:
    """The writer's own lines in ``old`` that ``new`` does not keep word for word."""
    return [x for x in lines if x and _k(x) in _k(old) and _k(x) not in _k(new)]


# ── The engine ────────────────────────────────────────────────────────

@dataclass
class Version:
    text: str
    findings: List[Finding] = field(default_factory=list)
    untouched: float = 1.0
    voice: float = float("nan")
    temperature: float = 0.7
    cannot: str = ""
    request: str = ""
    reason: str = ""                # the model's own reason (``explain``), as it gave it

    @property
    def fixes(self) -> List[Finding]:
        return [f for f in self.findings if f.weight == "fix"]

    @property
    def flow_count(self) -> int:
        return sum(1 for f in self.findings if f.kind in ("dangling", "pronoun", "connective",
                                                          "restated", "echo", "time"))

    def rank(self) -> Tuple:
        v = self.voice if self.voice == self.voice else 9.0
        return (1 if self.cannot else 0, len(self.fixes), -self.untouched, self.flow_count, v)


@dataclass
class Done:
    passage: Passage
    new: str
    kept: bool                      # True: the passage was left as it was
    why: str = ""
    versions: List[Version] = field(default_factory=list)
    chosen: Optional[Version] = None
    join: str = ""                  # a join still failing, said in the report


@dataclass
class Report:
    old: str = ""
    text: str = ""
    done: List[Done] = field(default_factory=list)
    left: List[Tuple[rn.Note, str]] = field(default_factory=list)
    voice_before: Any = None
    voice_after: Any = None
    refused: str = ""
    stopped: bool = False
    requests: int = 0
    word: str = "chapter"
    fitted: List[str] = field(default_factory=list)   # X.9: left out to fit the model

    @property
    def changed(self) -> List[Done]:
        return [d for d in self.done if not d.kept]

    def words(self) -> str:
        if self.refused:
            return self.refused
        w = self.word
        lines = []
        if self.voice_before is not None and self.voice_after is not None:
            vb, va = self.voice_before.distance, self.voice_after.distance
            if vb == vb and va == va and va > vb + 0.25:
                lines.append(f"**The revision moved the {w} away from your voice** "
                             f"(distance {vb:.2f} before, {va:.2f} after). Read the changes "
                             "with that in mind.")
        n_notes = sum(len(d.passage.notes) for d in self.changed)
        total = max(1, len(self.old.split()))
        share = sum(len(d.new.split()) for d in self.changed) / total
        lines.append(f"I revised {len(self.changed)} passage{'s' if len(self.changed) != 1 else ''}"
                     f" for {n_notes} note{'s' if n_notes != 1 else ''}, about {share:.0%} of the "
                     f"{w}." + (" I stopped when you asked; the passages done are kept." if
                                self.stopped else ""))
        for d in self.done:
            if d.kept:
                first = " ".join(d.passage.text.split()[:8])
                lines.append(f"- Left as it was: “{first}…”: {d.why}")
            elif d.join:
                lines.append(f"- {d.join}")
        if self.left:
            lines.append("Left for you: " + "; ".join(f"“{n.problem}” ({why})"
                                                      for n, why in self.left))
        if self.fitted:
            lines.append("To fit the model, some passages were revised with less around them: "
                         + "; ".join(self.fitted) + ". A model with more room for Writing, in "
                         "Settings ▸ Task Routing, is given all of it.")
        if self.voice_before is not None and self.voice_after is not None:
            vb, va = self.voice_before.distance, self.voice_after.distance
            if vb == vb and va == va:
                lines.append(f"Your voice: distance {vb:.2f} before, {va:.2f} after (lower is "
                             "closer to your own words).")
        lines.append("These are proposals, in a new draft beside your main one: accept, put "
                     "back or rewrite each.")
        return "\n".join(lines)


def flat(text: str) -> str:
    """``text`` with each single line break read as a space (5 Dec). The
    voice measure ends a sentence at every line break, so a hard-wrapped
    chapter whose revised passages come back unwrapped seemed to move away
    from its writer with no word changed. Both sides are measured flat."""
    return re.sub(r"(?<!\n)\n(?!\n)", " ", text or "")


class Engine:
    def __init__(self, project: Any, chapter: Any, session: Any, *, llm: Any = None,
                 tier: str = "mid", versions: int = VERSIONS,
                 progress: Optional[Callable[[str], None]] = None,
                 should_stop: Optional[Callable[[], bool]] = None,
                 keep: Optional[Callable[[], None]] = None,
                 own_lines: Sequence[str] = ()):
        self.project, self.chapter, self.session = project, chapter, session
        self.llm, self.tier = llm, tier
        self.versions = max(1, int(versions or VERSIONS))
        self.progress = progress or (lambda _m: None)
        self.should_stop = should_stop or (lambda: False)
        self.keep = keep or (lambda: None)
        self.own_lines = list(own_lines)
        self.requests = 0
        self.prompts: List[str] = []
        self.explain = False         # 9 Dec: the passage chat asks the model why (change_reason)
        from src.ai import privacy
        self.private = privacy.terms(project) if project is not None else []
        self.text = getattr(chapter, "content", "") or ""
        self._own = None
        self.fitted: List[str] = []         # X.9: what was left out to fit the model

    # ── What a request holds ─────────────────────────────────────────

    def _redact(self, s: str) -> str:
        from src.ai import privacy
        return privacy.redact(s, self.private) if self.private else s

    def own(self) -> Any:
        if self._own is None:
            from src.ai import draft_voice as dv
            self._own = dv.own_before(self.project, self.chapter)
        return self._own

    def _this_chapters_own(self, passage: Passage, n: int = 3) -> List[str]:
        """The writer's own paragraphs of this chapter (not the passage
        being revised, not its neighbours): shown first for the voice."""
        try:
            from src.data import drafted_text as dt
            own = dt.own_words(self.project, [self.chapter]).text
        except Exception:                                   # noqa: BLE001
            own = self.text
        paras = [p for p in re.split(r"\n\s*\n", own) if len(p.split()) >= 40]
        far = [p for p in paras if _k(p) not in _k(self.text[max(0, passage.start - 1500):
                                                              passage.end + 1500])]
        return far[:n]

    def want(self, passage: Passage) -> int:
        """The reply a revision of ``passage`` needs (as before X.9)."""
        return max(500, int(passage.words * 2.2)) + (120 if self.explain else 0)

    def request(self, passage: Passage, version: int = 0, *, want: int = 0,
                job: str = "revise.passage", more: Sequence[Any] = ()) -> str:
        """The request for ``passage``, fitted to the model with its reply
        first (X.9): the passage, the notes, the writer's own lines and the
        format never cut; the text before keeps its end and the text after
        its start; the plan what the app knows; the story so far (its end),
        the chapter's own paragraphs and the voice the wider story. A request
        that fits is the same text as before."""
        from src.ai import context_budget as cb, request_budget as rb, request_fit
        parts = self.request_parts(passage, version) + list(more)
        from src.ai import revise_prompts
        last = revise_prompts.format_part(job, self.explain)
        if last:                                # X.12: the format once, last
            parts = [p for p in parts if getattr(p, "name", "") != "format"] \
                + [cb.Part("format", last)]
        want = int(want or self.want(passage))
        if self.llm is None:
            return self._redact(request_fit.text_of(parts))
        shaped = request_fit.shape(self.llm, "revise: chapter", rb.Reply(tokens=want), parts,
                                   system=self._system(job), want=want)
        if shaped.changed:
            for words in shaped.left_out + ([shaped.read] if shaped.read else []):
                if words not in self.fitted:
                    self.fitted.append(words)
        return self._redact(shaped.prompt)

    def request_parts(self, passage: Passage, version: int = 0) -> List[Any]:
        from src.ai import context_budget as cb, draft_voice as dv, prompt_mends as pm
        large = self.tier in ("large", "frontier")
        span = 3000 if large else 1200
        before = self.text[max(0, passage.start - span):passage.start]
        after = self.text[passage.end:passage.end + span]
        parts: List[Any] = []
        try:
            from src.ai import story_so_far
            so_far = story_so_far.up_to(self.project, self.chapter, 4000 if large else 1500)
        except Exception:                                   # noqa: BLE001
            so_far = ""
        if so_far:
            head = "=== THE STORY SO FAR ===\n"
            parts.append(cb.Part("story so far", head + so_far, cb.WIDER, "the story so far",
                                 head=head, keep="end"))
        try:
            from src.ai import draft_brief
            plan_part = draft_brief._plan_part(self.chapter)
        except Exception:                                   # noqa: BLE001
            plan_part = ""
        if plan_part:
            head = pm.say(self.project, "=== THIS CHAPTER'S PLAN ===\n")
            parts.append(cb.Part("plan", head + plan_part, cb.KNOWN, "the chapter's plan",
                                 head=head, keep="start"))
        own = self._this_chapters_own(passage)
        if own:
            head = pm.say(self.project, "=== THIS CHAPTER IN THE WRITER'S OWN WORDS (for the "
                                        "voice; never copy) ===\n")
            parts.append(cb.Part("own words", head + "\n\n---\n\n".join(own), cb.WIDER,
                                 "the chapter's own paragraphs", head=head, keep="start"))
        try:
            vb = dv.voice_brief(self.project, self.chapter, self.tier,
                                6000 if large else 2500, own=self.own(), skip=version)
        except Exception:                                   # noqa: BLE001
            vb = ""
        if vb:
            head = pm.say(self.project, "=== THE MANUSCRIPT'S VOICE ===\n")
            parts.append(cb.Part("voice", head + vb, cb.WIDER, "the voice and its passages",
                                 head=head, keep="start"))
        notes = []
        for n in passage.notes:
            line = f"- {n.problem}"
            if n.fix and n.fix != n.problem:
                line += f" Proposed: {n.fix}"
            if n.words:
                line += f" The writer says: {n.words}"
            if n.quote:
                line += f" (about: “{n.quote}”)"
            notes.append(line)
        if self.own_lines:
            mine = [x for x in self.own_lines if _k(x) in _k(passage.text)]
            if mine:
                parts.append(cb.Part("own lines", "=== THE WRITER'S OWN LINES (keep word for "
                                     "word) ===\n" + "\n".join(mine)))
        head = ("=== THE TEXT BEFORE (do not change; write so the passage reads on from "
                "it) ===\n")
        parts.append(cb.Part("before", head + before.strip(), cb.KNOWN, "the text before",
                             head=head, keep="end"))
        parts.append(cb.Part("passage", "=== THE PASSAGE (revise this) ===\n"
                             + passage.text.strip()))
        head = ("=== THE TEXT AFTER (do not change; write so the passage reads into "
                "it) ===\n")
        parts.append(cb.Part("after", head + after.strip(), cb.KNOWN, "the text after",
                             head=head, keep="start"))
        parts.append(cb.Part("notes", "=== THE NOTES ===\n" + "\n".join(notes)))
        parts.append(cb.Part("format", "Reply with the revised passage, then its WHY line."
                             if self.explain else "Reply with the revised passage only."))
        return parts

    def _system(self, job: str) -> str:
        from src.ai import prompt_mends as pm, revise_prompts
        system = revise_prompts.system(job, self.tier, self.project, task="revise",
                                       explain=self.explain)
        if self.explain and job in ("revise.passage", "revise.mend") \
                and not pm.on("format_last"):    # X.12: else the request's last line asks it
            from src.ai import change_reason
            system += "\n\n" + change_reason.ASK
        return system

    def _ask(self, prompt: str, job: str, temperature: float, want: int) -> str:
        from src.ai import model_room
        from src.ai.output_sanitizer import strip_meta_tokens
        system = self._system(job)
        prompt = self._redact(prompt)
        self.prompts.append(prompt)
        self.requests += 1
        max_tokens = model_room.fit(self.llm, prompt, system, want)
        try:
            with model_room.writing_prose(self.llm):
                from src.ai.sampling import controller as _tuned   # T.1 (c), T.5: a revision's numbers, only while the log is allowed; today's settings unless it has a gate entry
                from src.ai.sampling import voice_goal as _vg   # T.6: a revision in the writer's voice is the voiced family
                _task, _voice = _vg.voiced("revise", self.own()) \
                    if job in ("revise.passage", "revise.mend") else (job, {})
                with _tuned.writing(_task,
                                    self.llm, project=self.project, temperature=temperature,
                                    prompt=prompt, max_tokens=max_tokens,
                                    original=getattr(self, "_passage_text", ""), **_voice) as _w:
                    raw = self.llm.generate_text(prompt, system_prompt=system,
                                                 temperature=_w.temperature,
                                                 max_tokens=max_tokens) or ""
                    _w.done(raw)
                if model_room.cut(raw, model_room.finish_of(self.llm), max_tokens):
                    raw, rounds, _still = model_room.carry_on(
                        self.llm, prompt, system, raw, temperature=temperature,
                        max_tokens=max_tokens, finish=model_room.finish_of(self.llm))
                    self.requests += rounds
        except Exception as e:                              # noqa: BLE001
            print(f"[revise engine] {job}: {e}")
            return ""
        if raw.startswith("Error generating text:"):
            return ""
        return strip_meta_tokens(raw).strip()

    # ── One passage ──────────────────────────────────────────────────

    def check(self, passage: Passage, new: str) -> Version:
        from src.ai.rewrite_quality import check_rewrite
        v = Version(new)
        cannot = re.match(r'^\s*\{\s*"cannot"\s*:\s*"(.*)"\s*\}\s*$', new or "", re.S)
        if cannot:
            v.cannot = cannot.group(1) or "the model could not meet the note without inventing"
            v.findings.append(Finding("cannot", "The model said it could not: " + v.cannot))
            return v
        old = passage.text
        before = self.text[max(0, passage.start - 2000):passage.start]
        after = self.text[passage.end:passage.end + 2000]
        names = [c.name for c in getattr(self.project, "characters", []) or []
                 if getattr(c, "name", "")]
        try:
            rw = check_rewrite(old, new, known_names=names, before=before, after=after,
                               focus="; ".join(n.problem for n in passage.notes))
            v.findings += [Finding("rewrite", s) for s in rw.serious]
            v.findings += [Finding("rewrite", s, "note") for s in rw.minor]
            if rw.voice_fit is not None:
                v.voice = -float(rw.voice_fit)
        except Exception as e:                              # noqa: BLE001
            print(f"[revise engine] check: {e}")
        try:
            from src.data import prose_extras
            for rule, n in prose_extras.broken(getattr(self.project, "prose_profile", None), new):
                if n > len(re.findall(re.escape(rule), old, re.I)):
                    v.findings.append(Finding("do_not_write", f"“{rule}” is on your "
                                                              "do-not-write list."))
        except Exception:                                   # noqa: BLE001
            pass
        touched = [touched_span(n, passage) for n in passage.notes]
        v.untouched = untouched_kept(old, new, touched)
        if v.untouched < UNTOUCHED:
            v.findings.append(Finding("untouched", f"Only {v.untouched:.0%} of the sentences no "
                                                   "note touched came back word for word."))
        for n in passage.notes:
            met, why = note_met(n, old, new)
            if met is False:
                v.findings.append(Finding("note", f"Not met: {n.problem} ({why})."))
        for line in own_lines_kept(old, new, self.own_lines):
            v.findings.append(Finding("own_line", f"Your own line was changed: “{line[:60]}”."))
        v.findings += flow(before, new, after, old, spread=self._spread())
        return v

    def _spread(self) -> float:
        try:
            paras = [p for p in re.split(r"\n\s*\n", self.own().text) if len(p.split()) > 30]
            means = [len(p.split()) / max(1, len(_sents(p))) for p in paras]
            if len(means) < 4:
                return 0.0
            mu = sum(means) / len(means)
            return (sum((m - mu) ** 2 for m in means) / len(means)) ** 0.5 * 2
        except Exception:                                   # noqa: BLE001
            return 0.0

    def mend(self, passage: Passage, v: Version) -> Optional[Version]:
        fixes = [f for f in v.fixes if f.kind != "rewrite" or "voice" not in f.text.lower()]
        if not fixes or v.cannot:
            return None
        from src.ai import context_budget as cb
        want = max(400, len(v.text.split()) * 2)
        more = [cb.Part("revision", "=== YOUR REVISION ===\n" + v.text),
                cb.Part("found", "=== WHAT THE CHECKS FOUND ===\n"
                        + "\n".join("- " + str(f) for f in fixes))]
        prompt = self.request(passage, want=want, job="revise.mend", more=more)
        text, reason = self._reason(self._ask(prompt, "revise.mend", 0.4, want))
        if not text:
            return None
        mended = self.check(passage, text)
        mended.reason = reason
        return mended

    def _reason(self, text: str) -> Tuple[str, str]:
        """(the version, the model's reason) when the model was asked why."""
        if not self.explain or not text:
            return text, ""
        from src.ai import change_reason
        return change_reason.split(text)

    @staticmethod
    def _twice(versions: List["Version"]) -> bool:
        """The last version gives the same words as an earlier one (line
        breaks and spacing aside). On a clear note Gemma 4 wrote the same
        revision at 0.5, 0.7 and 0.9 in six cases of eight (A.46)."""
        if len(versions) < 2:
            return False
        last = " ".join(flat(versions[-1].text).split())
        return any(" ".join(flat(v.text).split()) == last for v in versions[:-1])

    def one(self, passage: Passage) -> Done:
        ok, why = self.session.may_revise() if self.session is not None else (True, "")
        if not ok:
            return Done(passage, passage.text, True, why)
        versions: List[Version] = []
        want = self.want(passage)
        self._passage_text = passage.text                    # T.5: what a version's numbers are checked against
        for i in range(self.versions):
            prompt = self.request(passage, i, want=want)
            text, reason = self._reason(self._ask(prompt, "revise.passage",
                                                  TEMPERATURES[i % len(TEMPERATURES)], want))
            if not text:
                continue
            v = self.check(passage, text)
            v.reason = reason
            v.temperature, v.request = TEMPERATURES[i % len(TEMPERATURES)], prompt
            versions.append(v)
            if self._twice(versions):
                break        # A.46 (b), agreed 5 Dec: two the same, a third would be too
        if not versions:
            return Done(passage, passage.text, True, "no version came back from the model")
        best = min(versions, key=lambda v: v.rank())
        if best.fixes and not best.cannot:
            mended = self.mend(passage, best)
            if mended is not None:
                versions.append(mended)
                if mended.rank() < best.rank():
                    best = mended
        if best.cannot:
            return Done(passage, passage.text, True, "the model said it could not meet the note "
                        "without inventing: " + best.cannot, versions, best)
        if best.fixes:
            return Done(passage, passage.text, True,
                        "every version failed a check (" + "; ".join(str(f) for f in
                                                              best.fixes[:2]) + ")",
                        versions, best)
        return Done(passage, best.text, False, "", versions, best)

    # ── The chapter ──────────────────────────────────────────────────

    def run(self, the_plan: Optional[Plan] = None) -> Report:
        from src.ai import draft_voice as dv
        try:
            from src.models import project_kind as pk
            word = pk.word(self.project, "chapter")
        except Exception:                                   # noqa: BLE001
            word = "chapter"
        rep = Report(old=self.text, text=self.text, word=word)
        if self.session is not None:
            ok, why = self.session.may_revise()
            if not ok:
                rep.refused = why
                return rep
        if self.llm is None:
            rep.refused = ("Revising needs a model set for Writing & rephrasing (Settings ▸ "
                           "AI models).")
            return rep
        p = the_plan or plan(self.session.note_list() if self.session is not None else [],
                             self.text, taken=(self.session.plan.get("notes")
                                               if self.session is not None else None))
        rep.left = list(p.left)
        for i, passage in enumerate(p.passages):
            if self.should_stop():
                rep.stopped = True
                break
            self.progress(f"Revising passage {i + 1} of {len(p.passages)}…")
            rep.done.append(self.one(passage))
            self.keep()
        rep.text = self._assemble(rep.done)
        self._joins(rep)
        rep.requests = self.requests
        rep.fitted = list(self.fitted)
        try:
            own = flat(self.own().text)
            rep.voice_before = dv.measure(flat(self.text), own)
            rep.voice_after = dv.measure(flat(rep.text), own)
        except Exception:                                   # noqa: BLE001
            pass
        return rep

    def _assemble(self, done: List[Done]) -> str:
        text = self.text
        for d in sorted(done, key=lambda d: d.passage.start, reverse=True):
            if not d.kept:
                text = text[:d.passage.start] + d.new + text[d.passage.end:]
        return text

    def _where(self, done: List[Done], text: str) -> List[Tuple[Done, int, int]]:
        out, shift = [], 0
        for d in sorted(done, key=lambda d: d.passage.start):
            s = d.passage.start + shift
            e = s + len(d.new)
            out.append((d, s, e))
            shift += len(d.new) - (d.passage.end - d.passage.start)
        return out

    def _joins(self, rep: Report) -> None:
        """Every changed passage's joins read again in the whole text."""
        for d, s, e in self._where(rep.changed, rep.text):
            if self.should_stop():
                return
            before, after = rep.text[max(0, s - 2000):s], rep.text[e:e + 2000]
            bad = [f for f in flow(before, d.new, after, d.passage.text) if f.weight == "fix"]
            if not bad:
                continue
            sents = rn.sentence_spans(d.new)
            if len(sents) < 2:
                d.join = f"The join {'before' if s else 'after'} this passage reads abruptly."
                continue
            at_start = bool([f for f in flow(before, d.new, "", d.passage.text)
                             if f.weight == "fix"])
            a, b = (sents[0][0], sents[1][1]) if at_start else (sents[-2][0], sents[-1][1])
            two = d.new[a:b]
            prompt = ("=== THE TEXT BEFORE ===\n" + (before + d.new[:a])[-1200:] +
                      "\n\n=== THE TWO SENTENCES (rewrite only these) ===\n" + two +
                      "\n\n=== THE TEXT AFTER ===\n" + (d.new[b:] + after)[:1200] +
                      "\n\n=== WHAT READS BADLY ===\n" + "\n".join("- " + str(f) for f in bad))
            from src.ai import prompt_mends as pm
            prompt += pm.format_line("\n\nReply with the two sentences only.")
            new_two = self._ask(prompt, "revise.join", 0.4, 300)
            if new_two:
                trial = d.new[:a] + new_two + d.new[b:]
                if not [f for f in flow(before, trial, after, d.passage.text) if f.weight == "fix"]:
                    rep.text = rep.text[:s] + trial + rep.text[e:]
                    d.new = trial
                    continue
            n = len(paragraph_spans(rep.text[:s])) + (0 if at_start else 1)
            d.join = (f"The join {'before' if at_start else 'after'} paragraph {n} reads "
                      f"abruptly: {bad[0]}")


# ── Landing ───────────────────────────────────────────────────────────

def land(project: Any, chapter: Any, report: Report, *, session: Any = None, store: Any = None,
         project_dir: Any = None, model: str = "") -> Optional[Any]:
    """The revised chapter as a new draft beside the main one (the main
    one untouched), its changes pending in the session. Returns the new
    draft, or None when nothing changed."""
    if not report.changed or report.text == report.old:
        return None
    from src.ai import revise_draft
    from src.data import drafted_text
    rev = revise_draft.add(chapter, report.text, project_dir)
    notes = session.note_list() if session is not None else []
    spans = [(n.start, n.end, n.id) for n in notes if n.located]
    changes = rc.between(report.old, report.text, spans)
    for c in changes:
        for d in report.changed:
            if _k(c.new) and _k(c.new) in _k(d.new):
                c.versions = [v.text for v in d.versions if v is not d.chosen][:4]
                if d.join and not getattr(c, "flag", ""):
                    c.flag = d.join
    if session is not None:
        session.set_changes(changes)
        session.drafts = dict(session.drafts or {}, revised=rev.revision_number)
        try:                                                # A.36: kept as training data
            from src.ai import revise_capture
            revise_capture.capture(project, chapter, session, report, model=model)
        except Exception as e:                              # noqa: BLE001
            print(f"[revise engine] capture: {e}")
        session.landed_hash = rn.text_hash(report.old)
        session.stage = "review"
    prose = "\n\n".join(c.new for c in changes if c.new.strip())
    if prose:
        try:
            drafted_text.record(project, chapter.id, prose, model=model, how="revision")
        except Exception as e:                              # noqa: BLE001
            print(f"[revise engine] record: {e}")
    if store is not None:
        store.save()
    return rev
