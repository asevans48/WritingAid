"""A chapter written beat by beat from its plan, each beat into the
chapter as it is done (6 Dec, the writer's request).

The writer asked the chat "Given the outline please write the chapter."
The message was not read as a drafting request, the general chat wrote
the prose into the chat, and the reply was cut off twice. What was asked
for instead: go through the chapter's outline (the Planner's beats) in
order, one request per beat, each with enough of the story to write it
(the chapter's plan and outline, the story so far from the chapter
summaries, the plot, the people in the beat, the places and the world's
and the encyclopedia's entries it names, how the chapter before ends, and
the last words of the beat before), and put each beat in the chapter as
it is done, not in the chat. One beat per request keeps each answer short
enough to come back whole.

* :class:`Run` writes the beats with the drafting engine
  (``draft_engine.Engine``: its voice brief, its checks, its revisions,
  continuing a beat the model cut short), one version per beat, in order,
  and calls ``landed(index, text)`` for each as it is done. A stop
  (``should_stop``) ends it after the beat being written; the beats
  written stay. :meth:`Run.run` can start again from a later beat.
* :func:`world_part` — the world's and the encyclopedia's entries the
  beats name (``canon_index``), private ones left out.
* :class:`Lander` — the beats into a chapter that is not open in the
  editor: the writer's text kept as a revision first when the draft
  starts fresh; one Undo for all of it.

The drafting session of A.24 (questions, payoff, ideas, outline, approval)
is unchanged and still there ("Talk it through first").

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence

#: The brief's parts each beat is given (``draft_brief.ORDER``).
BRIEF_PARTS = ("plan", "people", "places", "before", "so_far", "facts", "story")
WORLD_MOST = 8               # entries of the world and the encyclopedia per beat
WORLD_WORDS = 70             # words of each


def _s(x: Any) -> str:
    return " ".join(str(x if x is not None else "").split()).strip()


# ── The world and the encyclopedia, as the beats name them ──────────────

def _encyclopedia(project: Any) -> List[Dict[str, str]]:
    wb = getattr(project, "worldbuilding", None)
    out = []
    for e in getattr(wb, "custom_encyclopedia", None) or []:
        if not isinstance(e, dict):
            continue
        title = _s(e.get("title"))
        if title:
            out.append({"name": title, "category": _s(e.get("category")) or "Encyclopedia",
                        "summary": _s(e.get("summary") or e.get("description"))})
    return out


def world_part(project: Any, text: str, private: Sequence[str] = ()) -> str:
    """The entries of the world and the encyclopedia that ``text`` names,
    at most :data:`WORLD_MOST`, each cut to :data:`WORLD_WORDS` words."""
    if project is None or not _s(text):
        return ""
    from src.ai import canon_index as ci
    wb = getattr(project, "worldbuilding", None)
    entries: List[Dict[str, str]] = []
    try:
        for ent in ci.collect_world_entities(wb) if wb is not None else []:
            entries.append({"name": _s(ent.name), "category": _s(getattr(ent, "category", "")),
                            "summary": _s(getattr(ent, "summary", ""))})
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat draft] world: {e}")
    entries += _encyclopedia(project)
    if not entries:
        return ""
    names = {}
    for i, ent in enumerate(entries):
        if ent["name"]:
            names[str(i)] = ci._name_variants(ent["name"])
    try:
        hits = ci.find_mentions(text, names)
    except Exception:                                       # noqa: BLE001
        hits = {}
    lines, seen = [], set()
    for key in sorted(hits, key=lambda k: -int((hits[k] or {}).get("count", 1) or 1)):
        ent = entries[int(key)]
        low = ent["name"].lower()
        if low in seen or not ent["summary"]:
            continue
        seen.add(low)
        words = ent["summary"].split()
        summary = " ".join(words[:WORLD_WORDS]) + ("…" if len(words) > WORLD_WORDS else "")
        lines.append(f"- {ent['name']} ({ent['category'] or 'World'}): {summary}")
        if len(lines) >= WORLD_MOST:
            break
    if not lines:
        return ""
    out = "THE WORLD, AS THIS BEAT NAMES IT:\n" + "\n".join(lines)
    if private:
        from src.ai import privacy
        out = privacy.redact(out, private)
    return out


# ── How a beat begins and ends ──────────────────────────────────────────

def seam_part(beats: Sequence[Dict[str, Any]], k: int, project: Any = None) -> str:
    """What the request says about the beat's first and last lines."""
    n = len(beats)
    if k == 0:
        begin = ("This is the chapter's first beat: begin in the scene, with what happens, "
                 "not with a summary of what came before.")
    else:
        begin = ("Begin where the last words leave off, as the next sentence of the same "
                 "prose: no recap of what the reader has just read, and no new setting of "
                 "the scene unless time or place has moved.")
    if k == n - 1:
        aim = _s(beats[k].get("outcome"))
        end = ("This is the chapter's last beat: end the chapter here"
               + (f", where the plan ends it ({aim})" if aim else "")
               + ", on an action, a line of dialogue or an image. No summary, no moral, "
                 "nothing about what is to come.")
    else:
        nxt = _s(beats[k + 1].get("text"))
        end = ("End where this beat's moment ends, on an action, a line of dialogue or an "
               f"image, so the next beat (“{nxt}”) can begin from it. No summary, no moral, "
               "nothing about what is to come, and do not begin the next beat.")
    from src.ai import prompt_mends as pm                     # X.12: in the project's words
    return pm.say(project, "HOW THIS BEAT BEGINS AND ENDS:\n" + begin + "\n" + end)


_ABBR = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|St|Mt|Capt|Col|Gen|Lt|Sgt|Rev|Prof|Jr|Sr)|"
                   r"\b[A-Z])\.$")


def _sentences(text: str) -> List[str]:
    """Sentences, not cut after "Mr." or an initial."""
    out: List[str] = []
    for part in re.split(r"(?<=[.!?…”\"])\s+", (text or "").strip()):
        if not part.strip():
            continue
        if out and _ABBR.search(out[-1]):
            out[-1] += " " + part
        else:
            out.append(part)
    return out


def _norm(s: str) -> str:
    return " ".join(re.findall(r"[a-z0-9’']+", (s or "").lower()))


def tidy(text: str, before: str) -> str:
    """The beat without opening sentences that repeat the last lines of
    the beat before it."""
    if not text.strip() or not before.strip():
        return text.strip()
    from difflib import SequenceMatcher
    tail = [_norm(s) for s in _sentences(before)[-3:]]
    out = text.strip()
    while True:
        first = _sentences(out)[:1]
        if not first:
            break
        f = _norm(first[0])
        if f and any(f == t or SequenceMatcher(None, f, t).ratio() >= 0.9 for t in tail):
            rest = out[len(first[0]):].lstrip() if out.startswith(first[0]) else \
                out.split(first[0], 1)[-1].lstrip()
            if not rest:
                break
            out = rest
            continue
        break
    return out


_SUMMARY = re.compile(
    r"(?i)^(?:and\s+so\b|little\s+did\b|it\s+was\s+(?:only\s+)?the\s+(?:beginning|start)\b|"
    r"(?:in\s+(?:that|this)\s+moment\b.*\b(?:knew|realis|realiz|understood))|"
    r".*\bnothing\s+would\s+(?:ever\s+)?be\s+the\s+same\b|.*\bwould\s+never\s+be\s+the\s+same\b|"
    r".*\b(?:only|just)\s+(?:the|a)\s+beginning\b|.*\bfor\s+better\s+or\s+(?:for\s+)?worse\b|"
    r".*\bknew\s+(?:then\s+)?that\s+(?:his|her|their|my|our)\s+life\b|"
    r"(?:whatever|what\s*ever)\s+(?:came|lay)\s+(?:next|ahead)\b)")


def summary_ending(text: str) -> bool:
    """Whether the beat ends on a summary, a moral or a look ahead."""
    last = _sentences(text)[-1:] or [""]
    return bool(_SUMMARY.match(last[0].strip().strip("“”\"'")))


# ── The run ─────────────────────────────────────────────────────────────

@dataclass
class Result:
    written: List[Dict[str, Any]] = field(default_factory=list)   # {index, title, words}
    stopped: bool = False
    failed: Optional[int] = None          # the beat the model gave nothing for
    requests: int = 0
    cut_back: int = 0                     # beats still cut after continuing, kept whole-sentence
    notes: List[str] = field(default_factory=list)
    not_in_reporting: List[Any] = field(default_factory=list)   # Z.5: the whole draft's

    @property
    def words(self) -> int:
        return sum(int(w.get("words") or 0) for w in self.written)


def suggest_length(project: Any, chapter: Any, beats: Sequence[Dict[str, Any]]) -> tuple:
    """(words, why): the length recommended for ``chapter``. The middle of
    the writer's other chapters that hold text (300 words or more); with
    none, about 500 words a beat (1,500 to 6,000). Rounded to 100."""
    from src.data.drafted_text import _chapters
    lengths = sorted(len((c.content or "").split()) for c in _chapters(project)
                     if c is not chapter and len((c.content or "").split()) >= 300)
    if lengths:
        mid = lengths[len(lengths) // 2]
        words = max(300, int(round(mid / 100.0)) * 100)
        why = (f"the middle of your other chapters, which run {lengths[0]:,} to "
               f"{lengths[-1]:,} words" if len(lengths) > 1 else
               f"as long as your other chapter, {lengths[0]:,} words")
        return words, why
    n = max(1, len(beats))
    words = max(1500, min(6000, n * 500))
    return words, f"about 500 words for each of {n} {'beat' if n == 1 else 'beats'}"


_LENGTH = re.compile(r"(?i)(?<![\d.,])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(k\b|thousand\b)?")


def parse_length(text: str) -> Optional[int]:
    """A length the writer typed ("2500", "about 4,000 words", "3k"); None
    when there is none, or it is under 300 or over 20,000 words."""
    m = _LENGTH.search(text or "")
    if not m:
        return None
    n = float(m.group(1).replace(",", ""))
    if m.group(2):
        n *= 1000
    n = int(round(n))
    return n if 300 <= n <= 20000 else None


def relength(want: int, old: Sequence[Dict[str, Any]], new: Sequence[Dict[str, Any]]) -> int:
    """A.56: the length recommended after the beats were reshaped. Each beat
    weighs what its plan holds against the old beats' middle (half to
    twice); the length moves with the total weight, rounded to 100. A
    change under 5% (or 100 words) keeps ``want``."""
    def size(b: Dict[str, Any]) -> int:
        return max(1, len(_s(b.get("description") or b.get("text")).split()))
    if not old:
        return want
    mean = sum(size(b) for b in old) / len(old)

    def weight(b: Dict[str, Any]) -> float:
        return min(2.0, max(0.5, size(b) / mean))
    before = sum(weight(b) for b in old) or 1.0
    words = int(round(want * sum(weight(b) for b in new) / before / 100.0)) * 100
    words = max(300, words)
    return want if abs(words - want) < max(100, want * 0.05) else words


def plan_beats(chapter: Any, want_words: int = 0) -> List[Dict[str, Any]]:
    """The chapter's beats as the engine reads them, each with the words
    it is asked for (the chapter's length spread over the beats by how
    much each holds)."""
    from src.ai import beat_split, draft_engine
    beats = []
    for i, b in enumerate(beat_split.beats_of(chapter)):
        item = dict(b)
        detail = {}
        for line in str(b.get("description") or "").split("\n"):
            if ":" in line and line.split(":", 1)[0] in ("Who", "Where", "Outcome"):
                k, v = line.split(":", 1)
                detail[k.lower()] = v.strip()
        item["who"] = detail.get("who", "")
        item["where"] = detail.get("where", "")
        item["outcome"] = detail.get("outcome", "")
        eb = draft_engine.beat_from(item, i)
        eb["id"] = b.get("id") or eb["id"]
        beats.append(eb)
    want = want_words or draft_engine.DEFAULT_WORDS
    # each beat's share by how much it holds, never less than half or more
    # than twice the even share, so a one-line beat is not a paragraph
    even = want / max(1, len(beats))
    sizes = [max(1, len(_s(b.get("description")).split())) for b in beats]
    total = sum(sizes) or 1
    shares = [min(even * 2, max(even / 2, want * n / total)) for n in sizes]
    scale = want / (sum(shares) or 1)
    for b, share in zip(beats, shares):
        b["words"] = int(max(100, round(share * scale / 50.0) * 50))
    return beats


def session_for(chapter: Any, beats: List[Dict[str, Any]]) -> Any:
    """A drafting session held in memory only (nothing is saved): the
    plan's beats as the outline the writer asked to have written."""
    from src.ai.draft_session import Session, _now
    s = Session(target="chapter_draft", chapter_id=getattr(chapter, "id", ""),
                stage="drafting")
    s.outline = {"beats": list(beats), "agreed": _now()}
    return s


class Run:
    """The beats of ``chapter``'s plan, written in order from ``start``."""

    def __init__(self, project: Any, chapter: Any, llm: Any, *, tier: str = "mid",
                 local: bool = False, beats: Optional[List[Dict[str, Any]]] = None,
                 want_words: int = 0, landed: Optional[Callable[[int, str], None]] = None,
                 progress: Optional[Callable[[str], None]] = None,
                 should_stop: Optional[Callable[[], bool]] = None, way: Any = None,
                 known_before: str = ""):
        self.project, self.chapter, self.llm = project, chapter, llm
        self.tier, self.local = tier or "mid", local
        self.beats = beats if beats is not None else plan_beats(chapter, want_words)
        self.landed = landed or (lambda _i, _t: None)
        self.progress = progress or (lambda _m: None)
        self.should_stop = should_stop or (lambda: False)
        self.session = session_for(chapter, self.beats)
        self.way = way
        self._engine = None
        self.answers: Dict[int, str] = {}          # the writer's answers, by beat
        self.known_before = known_before
        self.texts: Dict[int, str] = {}            # each beat as it went in
        self.private: List[str] = []               # filled with the engine's brief
        self.keeps: Dict[str, List[str]] = {}      # A.61: kept passages, by beat id
        self.placed: List[tuple] = []              # A.61: (beat, how) for each kept passage

    def reshape(self, beats: List[Dict[str, Any]]) -> None:
        """A.56: the plan's beats changed while being written (a later beat
        renamed, changed or deleted; those written already stay as they
        are). The run, its session and the engine read the new ones; an
        answer kept for a beat that moved is dropped."""
        old_ids = [self._id(i) for i in range(len(self.beats))]
        self.beats = beats
        self.session.outline["beats"] = list(beats)
        written = max(self.texts) + 1 if self.texts else 0
        if self.keeps:                       # A.61: a kept passage never lost with its beat
            ids = [self._id(i) for i in range(len(beats))]
            for kid in [k for k in self.keeps if k not in ids]:
                at = old_ids.index(kid) if kid in old_ids else len(beats) - 1
                to = min(max(at, written), len(beats) - 1)
                if to >= 0:
                    self.keeps.setdefault(ids[to], []).extend(self.keeps.pop(kid))
        self.answers = {k: v for k, v in self.answers.items() if k < written}
        if self._engine is not None:
            self._engine.beats = list(beats)

    def _id(self, k: int) -> str:
        b = self.beats[k] if 0 <= k < len(self.beats) else {}
        return str(b.get("id") or f"beat {k + 1}")

    def keep(self, by_beat: Dict[int, List[str]]) -> None:
        """A.61: the writer's kept passages, by beat index now."""
        for k, texts in by_beat.items():
            self.keeps.setdefault(self._id(k), []).extend(texts)

    def kept_in(self, k: int) -> List[str]:
        return list(self.keeps.get(self._id(k)) or [])

    def engine(self) -> Any:
        if self._engine is None:
            from src.ai import draft_engine
            from src.ai.draft_brief import brief_for
            brief = brief_for(self.project, self.chapter,
                              large=self.tier in ("large", "frontier"))
            private = list(getattr(brief, "private", None) or [])
            self.private = private
            from src.ai import subproject_uses as su; others = su.text_for("beat", self.project, self.chapter, llm=self.llm, tier=self.tier)   # J.11: the other subprojects, when on

            def extra(group: List[int]) -> List[str]:
                text = " ".join(f"{_s(self.beats[k].get('text'))}. "
                                f"{_s(self.beats[k].get('description'))} "
                                f"{_s(self.beats[k].get('place'))}" for k in group)
                out = [world_part(self.project, text, private)]
                for k in group:
                    said = _s(self.answers.get(k))
                    if said:
                        from src.ai import privacy
                        out.append("THE WRITER'S ANSWERS FOR THIS BEAT:\n"
                                   + (privacy.redact(said, private) if private else said))
                for k in group:                     # A.61: the writer's kept passages
                    part = keep_part(self.kept_in(k), private)
                    if part:
                        out.append(part)
                if others:
                    out.append(others)
                out.append(seam_part(self.beats, group[-1], self.project))
                return out
            eng = draft_engine.Engine(self.project, self.chapter, self.session, llm=self.llm,
                                      tier=self.tier, local=self.local, piece="beat",
                                      brief=brief, way=self.way, brief_parts=BRIEF_PARTS,
                                      extra=extra)
            eng.n_versions = 1               # one version a beat: short answers, whole ones
            if self.known_before.strip():
                eng.running.text = self.known_before.strip()
            self._engine = eng
        return self._engine

    def _mend_ending(self, k: int, text: str) -> str:
        """A beat that ends on a summary: its last paragraph asked for again
        once; when that does not end better, the summing-up sentence goes."""
        paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
        last = paras[-1]
        eng = self.engine()
        prompt = (f"THE BEAT: {_s(self.beats[k].get('text'))}. "
                  f"{_s(self.beats[k].get('description'))}\n\n"
                  f"THE LAST PARAGRAPH:\n{last}\n\n"
                  "Write this last paragraph again so the beat ends on an action, a line of "
                  "dialogue or an image: no summary, no moral, nothing about what is to come. "
                  "Keep what happens in it. Write the paragraph only.")
        from src.ai import prompt_mends as pm
        new = eng._ask(prompt, pm.ending_job(), 0.5, max(400, len(last.split()) * 3)).strip()
        if new and not summary_ending(new) and len(new.split()) <= len(last.split()) * 2 + 40:
            paras[-1] = new
            return "\n\n".join(paras)
        sents = _sentences(last)
        if len(sents) > 1:
            paras[-1] = last[:last.rfind(sents[-1])].rstrip()
        elif len(paras) > 1:
            paras = paras[:-1]
        return "\n\n".join(paras)

    def write(self, k: int, answer: str = "") -> str:
        """Beat ``k`` written (one version, checked and revised by the
        engine), its repeated opening dropped and a summary ending mended;
        "" when the model gave nothing. The engine's record of the chapter
        so far is moved on."""
        if answer:
            self.answers[k] = answer
        eng = self.engine()
        versions = eng.write_piece([k]).get(k) or []
        if not versions:
            return ""
        from src.ai import draft_engine
        text, _how = draft_engine._first_choice(k, versions)
        text, _n = eng.sharpen(k, text)
        if eng.way.again:
            from src.ai import draft_ask, draft_prompts
            system = draft_prompts.system("draft.beat", eng.tier, self.project, task="long_form",
                                          chapter=getattr(eng, "chapter", None),   # Z.3
                                          where=eng.where())                       # Z.5
            text, asked = draft_ask.write_again(eng.llm, text, eng.own.text, system,
                                                barred=eng.barred)
            eng.requests += asked
        text = tidy(text, eng.running.text)
        if text and summary_ending(text):
            text = self._mend_ending(k, text)
        text = text.strip()
        if self.kept_in(k):                               # A.61: word for word, at their place
            text, how = put_keeps(text, self.kept_in(k))
            self.placed += [(k, h) for h in how]
        if not text:
            return ""
        eng.running.after(k, self.beats, text, eng.names)
        self.texts[k] = text
        return text

    def run(self, start: int = 0, known_before: str = "") -> Result:
        """Beats ``start`` onwards, without asking (scripts and "write the
        rest without asking"). ``known_before``: the text the chapter holds
        before them, read as the chapter so far."""
        res = Result()
        if self.llm is None:
            res.notes.append("Writing needs a model: choose one for Writing in Settings.")
            return res
        if known_before.strip() and self._engine is None:
            self.known_before = known_before
        eng = self.engine()
        for k in range(start, len(self.beats)):
            if self.should_stop():
                res.stopped = True
                break
            title = _s(self.beats[k].get("text"))
            self.progress(f"Beat {k + 1} of {len(self.beats)}: {title}")
            text = self.write(k)
            if not text:
                if self.should_stop():
                    res.stopped = True
                else:
                    res.failed = k
                    res.notes.append(f"The model gave nothing for beat {k + 1}; the beats "
                                     "before it are in the chapter.")
                break
            self.landed(k, text)
            res.written.append({"index": k, "title": title, "words": len(text.split())})
        res.requests = eng.requests
        res.cut_back = eng.cut_back
        res.not_in_reporting = self.not_in_reporting()              # Z.5
        return res

    def not_in_reporting(self, k: Optional[int] = None) -> List[Any]:
        """Z.5: what beat ``k`` (or every beat written) states that is not in
        the part's cards as they stood before the draft ([] for a part whose
        drafts are not checked)."""
        texts = [self.texts.get(k, "")] if k is not None else \
            [self.texts[i] for i in sorted(self.texts)]
        return self.engine().not_in_reporting("\n\n".join(t for t in texts if t))


# ── Into a chapter that is not open in the editor ───────────────────────

# ── A.61: pieces of the old draft kept word for word ────────────────────

KEEP_HEAD = "THE WRITER KEEPS THESE PASSAGES WORD FOR WORD"
_MARK = re.compile(r"\[\[\s*KEEP\s*(\d{1,2})\s*\]\]", re.I)


def keep_part(passages: Sequence[str], private: Sequence[str] = ()) -> str:
    """What a beat's request is told of the passages kept in it."""
    if not passages:
        return ""
    lines = [f"{KEEP_HEAD} (from their earlier draft). They belong in this beat. Do not "
             "write them yourself and do not change them: where each belongs, put its marker "
             "on a line of its own ([[KEEP 1]], [[KEEP 2]] …), and write the rest of the beat "
             "around it so it reads on from what comes before and into what comes after."]
    for i, text in enumerate(passages, 1):
        lines.append(f"[[KEEP {i}]]:\n{text.strip()}")
    out = "\n\n".join(lines)
    if private:
        from src.ai import privacy
        out = privacy.redact(out, private)
    return out


def _norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


def put_keeps(text: str, passages: Sequence[str]) -> tuple:
    """``text`` with each kept passage in at its marker, word for word; one
    with no marker that the model wrote out anyway is left; one nowhere
    goes at the end. Returns (text, how each was placed)."""
    how: List[str] = []
    for i, passage in enumerate(passages, 1):
        passage = passage.strip()
        marks = [m for m in _MARK.finditer(text) if int(m.group(1)) == i]
        if marks:
            m = marks[0]
            text = text[:m.start()] + passage + text[m.end():]
            how.append("placed")
        elif _norm(passage) in _norm(text):
            how.append("written in")
        else:
            text = text.rstrip() + "\n\n" + passage
            how.append("at the end")
    text = _MARK.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text, how


def place_keeps(keeps: Sequence[tuple], old: str, beats: Sequence[Dict[str, Any]],
                written: Optional[Sequence[str]] = None) -> Dict[int, List[str]]:
    """Which beat each kept piece goes in: ``keeps`` are (text, where it
    stood in ``old``, the beat the writer named or None). The writer's
    beat first; else the beat whose text held it (``written``, when the
    old draft was written beat by beat); else its place in the old draft."""
    out: Dict[int, List[str]] = {}
    n = max(1, len(beats))
    for text, start, beat in keeps:
        k = None
        if beat is not None and 0 <= beat < n:
            k = beat
        elif written:
            k = next((i for i, t in enumerate(written) if i < n and _norm(text) in _norm(t)),
                     None)
        if k is None:
            frac = (start + len(text) / 2) / max(1, len(old))
            k = min(n - 1, max(0, int(frac * n)))
        out.setdefault(k, []).append(text)
    return out


# ── A.61 (8 Dec): what happens to the draft there ──────────────────────

NEW, WIPE, REDO, AFTER = "new", "wipe", "redo", "after"


def how_of(fresh: Any) -> str:
    """A lander's ``fresh``: True (A.54's "start fresh") is a new draft."""
    if isinstance(fresh, str) and fresh in (NEW, WIPE, REDO, AFTER):
        return fresh
    return NEW if fresh else AFTER


def project_dir_of(project: Any) -> Any:
    """The project's folder (a chapter's drafts are files in it), or None."""
    from pathlib import Path
    path = getattr(project, "project_path", "") or ""
    return Path(path).parent if path else None


def prepare(chapter: Any, how: str, project_dir: Any = None, project: Any = None) -> None:
    """The chapter made ready for a draft written over the text there.

    * ``new``: the text there stays as its own draft (📄 Chapter ▾ ▸ View
      drafts…) and a new draft is started and made the one in use, as the
      tree's New draft does; the new text goes in the new one.
    * ``redo``: a copy of the text there is saved among the drafts, and the
      draft in use is written over.
    * ``wipe``: the draft in use is written over, no copy (the writer was
      asked first).

    Before 8 Dec, "start fresh" saved the text as a revision that then
    became the one in use, so saving wrote the new draft into it; with no
    drafts before, the old text was lost. The draft in use is now always
    one whose text is the chapter's own.

    LF.8d: whose files they are is asked of ``project`` (``own_files``): a
    chapter of a saved draft of the manuscript has none, and its drafts are
    kept in memory. When the text cannot be kept, ``NotKept``: nothing changed."""
    from src.models.own_files import NotKept, undoing
    if how in (NEW, REDO) and (getattr(chapter, "content", "") or "").strip():
        back = undoing(chapter)
        try:
            _keep_there(chapter, how, project_dir, project)
        except Exception as e:                              # noqa: BLE001 - a full disk, a drive away
            back()
            raise NotKept(e) from e
    chapter.content = ""
    if hasattr(chapter, "html_content"):
        chapter.html_content = ""


def _keep_there(chapter: Any, how: str, project_dir: Any, project: Any) -> None:
    """:func:`prepare`'s ``new`` and ``redo``: the text there, in a draft of its own."""
    from datetime import datetime
    from src.models.own_files import files_dir
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    content = getattr(chapter, "content", "") or ""
    html = getattr(chapter, "html_content", "") or ""
    project_dir = files_dir(chapter, project_dir, project)
    if project_dir is not None:                    # a draft's file needs the folder now
        chapter.ensure_folder(project_dir)
    now = next((r for r in chapter.revisions
                if r.revision_number == chapter.active_revision_number), None)
    if now is None:                                # the text there, as draft 1
        chapter.add_revision(notes="Your draft", project_dir=project_dir)
    elif project_dir is not None:                  # the draft in use holds the text now
        chapter.save_active_revision_to_file(project_dir)
    else:
        now.content, now.html_content, now.word_count = content, html, len(content.split())
    in_use = chapter.active_revision_number
    if how == NEW:
        rev = chapter.add_revision(notes=f"New draft ({stamp}), written in the chat",
                                   project_dir=None)         # its file: written at the save
        rev.content, rev.html_content, rev.word_count = "", "", 0
    else:
        chapter.add_revision(notes=f"Before the redo ({stamp})", project_dir=project_dir)
        chapter.active_revision_number = in_use


class Lander:
    """Each beat appended to ``chapter.content``. With ``fresh`` and text
    already there, that text is first kept as a revision. :meth:`undo`
    puts the chapter back as it was before the first beat."""

    def __init__(self, project: Any, chapter: Any, *, fresh: bool = False,
                 project_dir: Any = None, model: str = ""):
        self.project, self.chapter, self.fresh = project, chapter, fresh
        # A.61: a draft saved here must be written as its file, or a save loses it
        self.project_dir = project_dir if project_dir is not None else project_dir_of(project)
        self.model = model
        self.before = None
        self.added = 0

    def add(self, text: str) -> None:
        ch = self.chapter
        if self.before is None:
            self.before = (ch.content, getattr(ch, "html_content", ""), len(ch.revisions),
                           ch.active_revision_number)
            how = how_of(self.fresh)
            if how != AFTER and (ch.content or "").strip():
                try:
                    prepare(ch, how, self.project_dir, self.project)   # A.61: never into the old draft
                except Exception:
                    self.before = None                 # nothing changed: the next try starts again
                    raise
        base = (ch.content or "").rstrip()
        ch.content = (base + "\n\n" + text.strip()) if base else text.strip()
        if hasattr(ch, "html_content"):
            ch.html_content = ""
        self.added += 1
        from src.data import drafted_text
        drafted_text.record(self.project, ch.id, text, model=self.model, how="draft")
        from src.ai import references_check                 # Z.15: a paper's marks linked
        references_check.link_taken(self.project, ch, text)

    def undo(self) -> str:
        if self.before is None:
            return "Nothing was put in the chapter."
        ch = self.chapter
        content, html, n, active = self.before
        ch.content = content
        if hasattr(ch, "html_content"):
            ch.html_content = html
        del ch.revisions[n:]
        ch.active_revision_number = active
        self.before = None
        return f"{getattr(ch, 'title', '') or 'The chapter'} is as it was."

    # A.55: the transitions smoothed in place, and back
    def text(self) -> str:
        return self.chapter.content or ""

    def replace(self, edits: Sequence[tuple]) -> List[tuple]:
        """``edits``: (start, end, new) in :meth:`text`. Returns the edits
        that put it back."""
        ch = self.chapter
        ch.content, back = apply_edits(ch.content or "", edits)
        if hasattr(ch, "html_content"):
            ch.html_content = ""
        return back


def apply_edits(text: str, edits: Sequence[tuple]) -> tuple:
    """(new text, the edits that undo them). ``edits`` do not overlap."""
    edits = sorted(edits, key=lambda e: e[0])
    out, back, at, shift = [], [], 0, 0
    for start, end, new in edits:
        out.append(text[at:start])
        out.append(new)
        back.append((start + shift, start + shift + len(new), text[start:end]))
        shift += len(new) - (end - start)
        at = end
    out.append(text[at:])
    return "".join(out), back
