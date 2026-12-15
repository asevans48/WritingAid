"""The work on one passage of a chapter (A.43, 5 Dec): rephrasings, a
revision, or suggestions. No Qt.

Told the passage (an A.41 ``Ref``), the kind and the writer's words,
``run`` gives back checked versions (rephrase, revise) or suggestions,
and what it left out and why. A.44 shows them and puts one in the open
draft.

- Rephrase: one request for three versions under the house rules for
  rewriting (``passage.rephrase``, its own prompt: the revision prompt's
  rule is "change only what the note asks").
- Revise: ``revise_engine.Engine.one`` unchanged, with a note made from
  the writer's words placed on the passage (``placed``); a kept critique
  note joins it when the writer says "from the critique" or "note 3".
- Suggest: ``passage_critique.critique_passage`` with the writer's words
  as its focus.

Rephrase and revise share one path once the versions are written: each
is checked (``Engine.check``), the failing ones are left out with their
reasons, the rest are ordered by fewest notes and nearest to the
writer's voice, and each gets its changes (``revise_changes.between``).
Every request goes through a guard that takes out the project's private
terms and stops between requests when asked.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional, Tuple

from src.ai import model_tier, prompt_bank
from src.ai import revise_changes as rc, revise_engine as re_, revise_notes as rn

REPHRASE, REVISE, SUGGEST = "rephrase", "revise", "suggest"
VERSIONS = 3
TASK_NAMES = {REPHRASE: "Writing & rephrasing", REVISE: "Writing & rephrasing",
              SUGGEST: "Critique"}

# ── The prompt ────────────────────────────────────────────────────────

REPHRASE_SMALL = """You rephrase one passage of a writer's chapter: three versions that say the same thing another way, in the writer's own voice. Keep what happens, who is there, the names, the order and the facts; add nothing that is not in the passage. Follow the writer's words about how (shorter, plainer, smoother).
The text before and after is shown so each version reads on from it and into it: never change or repeat that text.
Write each version under its own line "=== VERSION 1 ===", "=== VERSION 2 ===", "=== VERSION 3 ===", as plain paragraphs, nothing else."""

REPHRASE_LARGE = """You rephrase one passage of a writer's chapter. Write three versions, each a different way of saying the same thing, in the writer's own voice for this manuscript and this chapter.
Each version keeps what happens, who is there, the names, the order of events and the outcome; it invents no person, place, thing or fact. The writer's words about how ("shorter", "plainer", "smoother", "tighter") are the instruction: follow them in every version. Otherwise make the versions differ from each other in how they say it, not in what they say.
Sound like the writer, not like a model: keep their sentence length, their words and the diction of their period; never a stock phrase or a stock gesture the passage does not give.
The text before and after the passage is shown, marked not to be changed: write so each version reads on from the text before and into the text after, as one piece.
Write each version under its own line "=== VERSION 1 ===", "=== VERSION 2 ===", "=== VERSION 3 ===", as plain paragraphs. No commentary."""


def register() -> None:
    prompt_bank.register("passage.rephrase", REPHRASE_SMALL,
                         {model_tier.MID: REPHRASE_LARGE, model_tier.LARGE: REPHRASE_LARGE,
                          model_tier.FRONTIER: REPHRASE_LARGE})


register()


#: X.12 (format last): the system's format line, by tier; with
#: ``format_last`` the request says it once, last (:func:`format_text`).
FORMAT_LINES = ('\nWrite each version under its own line "=== VERSION 1 ===", "=== VERSION 2 '
                '===", "=== VERSION 3 ===", as plain paragraphs, nothing else.',
                '\nWrite each version under its own line "=== VERSION 1 ===", "=== VERSION 2 '
                '===", "=== VERSION 3 ===", as plain paragraphs. No commentary.')
_WHY = ((", as plain paragraphs, nothing else.",
         ", as plain paragraphs, each with its WHY line (asked for below)."),
        (", as plain paragraphs. No commentary.",
         ", as plain paragraphs, each with its WHY line (asked for below)."))


def system(tier: str, project: Any = None, explain: bool = False) -> str:
    """The rephrase prompt for the tier with the rewriting house rules.

    X.12: with ``format_last`` the format is said in the request; with a
    WHY line asked for, no "nothing else"; "invent nothing" once (the
    prompt says it); in the project's words."""
    from src.ai import house_rules, prompt_mends as pm
    text = prompt_bank.get("passage.rephrase", tier)
    if pm.on("format_last"):
        for f in FORMAT_LINES:
            text = text.replace(f, "")
    elif explain and pm.on("why"):
        for old, new in _WHY:
            text = text.replace(old, new)
    skip = ("no_inventing",) if pm.on("said_once") else ()
    return pm.say(project, house_rules.with_rules(text, "rephrase", tier, project, skip=skip))


def format_text(n: int, explain: bool) -> str:
    """X.12: the versions' format, once, last, with an example that cannot
    be sent back as an answer; before X.12 (the mend off) the short line."""
    from src.ai import prompt_mends as pm
    if not pm.on("format_last"):
        return (f"Write {n} versions, each under its own \"=== VERSION n ===\" line"
                + (", each ending with its WHY line." if explain else "."))
    from src.ai import change_reason
    why = "WHY: <what this version changed, and why>\n" if explain else ""
    return (f"Write {n} versions, each under its own \"=== VERSION n ===\" line, as plain "
            "paragraphs. " + (change_reason.ASK_EACH if explain else "Nothing else.")
            + "\nThe shape (not the words):\n=== VERSION 1 ===\n<the passage, said another "
            f"way>\n{why}=== VERSION 2 ===\n<…>")


# ── The kind of work ──────────────────────────────────────────────────

_SUGGEST = re.compile(
    r"\b(what would you|what do you think|any (?:thoughts|ideas|suggestions)|is (?:this|it) "
    r"working|does (?:this|it) (?:work|read|land)|suggestions?|suggest|critique|feedback|"
    r"how (?:can|could|would|should) (?:i|we|you) (?:improve|fix|make)|ideas for|"
    r"what(?:'s| is) wrong|thoughts on|your (?:take|opinion|view)|is (?:this|it) (?:too|clear|"
    r"good|ok|okay|right))\b", re.I)
_REPHRASE = re.compile(
    r"\b(rephrase|re-?phrase|reword|re-?word|say (?:it|this|that) (?:another way|differently|"
    r"better)|another way|other ways?|differently|tighten|tighter|shorter|shorten|trim|"
    r"smoother|smooth (?:it|this|out)|another version|other versions|alternatives?|"
    r"variations?|rewrite (?:it|this|that)$|rewrite (?:it|this|that)(?: please)?[.!]?$|"
    r"plainer|simpler|simplify|clean (?:it|this) up|polish)\b", re.I)
_REVISE = re.compile(
    r"\b(revise|rework|make|change|cut|add|fix|remove|drop|move|give|show|keep|put|turn|"
    r"replace|swap|let|have|use|less|more|without|instead|should|needs?|wants?|angrier|"
    r"sadder|darker|lighter|warmer|colder|faster|slower|funnier|clearer|stronger|"
    r"sharper|softer|harder|bigger|longer|tense|age|past|present)\b|\w+er\b(?= (?:and|,|$))",
    re.I)


def kind_of(message: str) -> str:
    """rephrase, revise or suggest, by rules alone; "" when the message
    only names a passage ("this paragraph") and the chat must ask."""
    m = (message or "").strip()
    if not m:
        return ""
    if _SUGGEST.search(_CRITIQUE.sub(" ", _NOTE_N.sub(" ", m))) or (m.endswith("?") and re.match(
            r"^(is|does|do|should|would|could|can|how|why|what|am)\b", m, re.I)):
        return SUGGEST
    if _REPHRASE.search(m):
        return REPHRASE
    if _REVISE.search(m):
        return REVISE
    return ""


# ── The note on the passage ───────────────────────────────────────────

def placed(note: rn.Note, ref: Any) -> rn.Note:
    """``note`` placed on the passage: its quote's place when the quote is
    found inside the passage, else the whole passage."""
    inside = note.located and ref.start <= note.start and note.end <= ref.end
    if not inside:
        note.start, note.end, note.found = ref.start, ref.end, "exact"
    return note


_CRITIQUE = re.compile(r"\b(from|by|per|as in) the critique\b|\bcritique(?:'s|’s)? notes?\b",
                       re.I)
_NOTE_N = re.compile(r"\bnote\s+(\d+)\b", re.I)
_ONLY_REF = re.compile(r"\b(revise|rework|fix|this|that|it|the|paragraph|passage|scene|"
                       r"selection|here|please|from|by|per|as|in|critique(?:'s|’s)?|notes?|"
                       r"\d+|and|with|using|use)\b", re.I)


def critique_notes(project: Any, chapter: Any, words: str, ref: Any,
                   text: str) -> List[rn.Note]:
    """The kept critique notes the writer points to: "note 3", or those
    on the passage when they say "from the critique"."""
    n = _NOTE_N.search(words or "")
    if not (n or _CRITIQUE.search(words or "")) or project is None or chapter is None:
        return []
    try:
        from src.ai import revise_tools
        notes, _s = revise_tools.notes_for(project, chapter)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] critique notes: {e}")
        return []
    notes = [x for x in notes if getattr(x, "state", "") not in ("refused", "left")]
    if n:
        k = int(n.group(1)) - 1
        picked = [notes[k]] if 0 <= k < len(notes) else []
    else:
        picked = []
        for x in notes:
            if x.quote:
                rn.locate(x, text)
            if x.located and x.start < ref.end and x.end > ref.start:
                picked.append(x)
    out = []
    for x in picked:
        x = rn.Note.from_dict(x.to_dict())
        if x.quote:
            rn.locate(x, text)
        out.append(placed(x, ref))
    return out


def _says_more(words: str) -> bool:
    """The writer's words say something beyond pointing at a critique note."""
    rest = _ONLY_REF.sub(" ", _CRITIQUE.sub(" ", words or ""))
    return len(re.findall(r"[A-Za-z]{2,}", rest)) >= 2


# ── The result ────────────────────────────────────────────────────────

@dataclass
class Version:
    text: str
    changes: List[rc.Change] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)      # what a check noticed (not a fault)
    why: str = ""
    voice: float = float("nan")                         # lower is nearer the writer
    request: str = ""
    reason: str = ""                                    # 9 Dec: the model's own why


@dataclass
class Result:
    kind: str
    ref: Any
    versions: List[Version] = field(default_factory=list)
    left_out: List[str] = field(default_factory=list)   # one reason per version left out
    dropped: List[Version] = field(default_factory=list)  # A.46: those versions, kept as data
    said: Any = None                                    # suggestions: the PassageCritique
    request: str = ""
    refused: str = ""
    why: str = ""                                       # no version: the engine's words
    stopped: bool = False
    requests: int = 0
    reading: List[str] = field(default_factory=list)    # suggest with no model: by rules
    fitted: str = ""            # X.9: what was left out to fit the model, or asked apart


# ── The guard every request goes through ──────────────────────────────

class _Guard:
    """The model, with the private terms taken out of every request and
    no request sent once ``should_stop`` says so."""

    def __init__(self, llm: Any, private: List[str], should_stop: Callable[[], bool]):
        self.llm, self.private, self.should_stop = llm, private, should_stop
        self.prompts: List[str] = []
        self.stopped = False

    def _redact(self, s: Any) -> Any:
        from src.ai import privacy
        return privacy.redact(s, self.private) if self.private and isinstance(s, str) else s

    def generate_text(self, prompt: str = "", system_prompt: str = "", *a, **k) -> str:
        if self.should_stop():
            self.stopped = True
            return ""
        if "prompt" in k:
            k["prompt"] = self._redact(k["prompt"])
        else:
            prompt = self._redact(prompt)
        if "system_prompt" in k:
            k["system_prompt"] = self._redact(k["system_prompt"])
        else:
            system_prompt = self._redact(system_prompt)
        self.prompts.append(k.get("prompt", prompt))
        if "prompt" in k:
            return self.llm.generate_text(*a, **k)
        if "system_prompt" in k:
            return self.llm.generate_text(prompt, *a, **k)
        return self.llm.generate_text(prompt, system_prompt, *a, **k)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.llm, name)


# ── Rephrase and revise: one path once written ────────────────────────

# A stray character before the number ("VERSION \ufffd2", Gemma 4, 9 Dec) is
# still a heading.
_SPLIT = re.compile(r"^[\s=#*_]*version\s*[^\w\n]{0,3}\s*\d+[\s:.)*_=]*$", re.I | re.M)


def split_versions(raw: str) -> List[str]:
    """The versions in one reply, by their "=== VERSION n ===" lines."""
    parts = [p.strip() for p in _SPLIT.split(raw or "")]
    parts = [p for p in parts if p]
    if len(parts) <= 1 and "\n---\n" in (raw or ""):
        parts = [p.strip() for p in raw.split("\n---\n") if p.strip()]
    return parts


def _same(a: str, b: str) -> bool:
    return " ".join(re_.flat(a).split()) == " ".join(re_.flat(b).split())


def _its_own(eng: re_.Engine, passage: re_.Passage) -> set:
    """What the checks find in the passage as it stands (its tense or
    person already unlike the chapter's, A.46). A rephrasing that keeps it
    is not the rephrasing's fault: the finding is shown as a note."""
    try:
        return {str(f) for f in eng.check(passage, passage.text).fixes
                if f.kind == "rewrite"}
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] own check: {e}")
        return set()


def _shared(eng: re_.Engine, passage: re_.Passage, written: List[Tuple[str, Any, str]],
            res: Result, *, keep_its_own: bool = False) -> None:
    """``written``: (text, an engine Version already checked or None, its
    request[, the model's reason]). Left out with the reason, or kept, ordered and given changes.
    ``keep_its_own`` (a rephrasing): a fix the passage itself already has
    does not leave a version out; it stays among the version's notes."""
    kept: List[Tuple[re_.Version, str]] = []
    seen: List[str] = []
    own: Optional[set] = None
    for item in written:
        text, v, request = item[:3]
        reason = item[3] if len(item) > 3 else getattr(v, "reason", "")
        if not (text or "").strip():
            continue
        if _same(text, passage.text):
            res.left_out.append("it was the passage unchanged" if text.strip() ==
                                passage.text.strip() else "it only re-wrapped the lines")
            continue
        if any(_same(text, s) for s in seen):
            res.left_out.append("it was the same as another version")
            continue
        v = v if v is not None else eng.check(passage, text)
        fixes = v.fixes
        if keep_its_own and fixes and not v.cannot:
            if own is None:
                own = _its_own(eng, passage)
            fixes = [f for f in fixes if str(f) not in own]
        why = ("the model said it could not: " + v.cannot if v.cannot else
               "; ".join(str(f) for f in fixes[:2]) if fixes else "")
        if why:
            res.left_out.append(why)
            if not v.cannot:
                res.dropped.append(Version(text=v.text, notes=[str(f) for f in v.findings],
                                           why=why, voice=v.voice, request=request,
                                           reason=reason))
            continue
        seen.append(text)
        kept.append((v, request, reason))
    kept.sort(key=lambda vr: (len(vr[0].findings),
                              vr[0].voice if vr[0].voice == vr[0].voice else 9.0))
    for v, request, reason in kept:
        res.versions.append(Version(
            text=v.text, changes=rc.between(passage.text, v.text),
            notes=[str(f) for f in v.findings], voice=v.voice, request=request,
            why=("A check noticed: " + "; ".join(str(f) for f in v.findings[:2]))
            if v.findings else "", reason=reason))
    if res.versions and not res.request:
        res.request = res.versions[0].request


def _rephrase_request(eng: re_.Engine, passage: re_.Passage, words: str) -> str:
    from src.ai import request_fit
    return eng._redact(request_fit.text_of(_rephrase_parts(eng, passage, words)))


def _rephrase_parts(eng: re_.Engine, passage: re_.Passage, words: str) -> List[Any]:
    """X.9: the request as ranked parts: the passage, the writer's words and
    the format never cut; the text before keeps its end and the text after
    its start; the chapter's own paragraphs and the voice the wider story."""
    from src.ai import context_budget as cb, draft_voice as dv, prompt_mends as pm
    large = eng.tier in ("large", "frontier")
    span = 3000 if large else 1200
    before = eng.text[max(0, passage.start - span):passage.start]
    after = eng.text[passage.end:passage.end + span]
    parts: List[Any] = []
    own = eng._this_chapters_own(passage)
    if own:
        head = pm.say(eng.project, "=== THIS CHAPTER IN THE WRITER'S OWN WORDS (for the "
                                   "voice; never copy) ===\n")
        parts.append(cb.Part("own words", head + "\n\n---\n\n".join(own), cb.WIDER,
                             "the chapter's own paragraphs", head=head, keep="start"))
    try:
        vb = dv.voice_brief(eng.project, eng.chapter, eng.tier, 6000 if large else 2500,
                            own=eng.own())
    except Exception:                                       # noqa: BLE001
        vb = ""
    if vb:
        head = pm.say(eng.project, "=== THE MANUSCRIPT'S VOICE ===\n")
        parts.append(cb.Part("voice", head + vb, cb.WIDER, "the voice and its passages",
                             head=head, keep="start"))
    head = ("=== THE TEXT BEFORE (do not change; write so the passage reads on from "
            "it) ===\n")
    parts.append(cb.Part("before", head + before.strip(), cb.KNOWN, "the text before",
                         head=head, keep="end"))
    parts.append(cb.Part("passage", "=== THE PASSAGE (rephrase this) ===\n"
                         + passage.text.strip()))
    head = ("=== THE TEXT AFTER (do not change; write so the passage reads into "
            "it) ===\n")
    parts.append(cb.Part("after", head + after.strip(), cb.KNOWN, "the text after",
                         head=head, keep="start"))
    parts.append(cb.Part("words", "=== THE WRITER'S WORDS ===\n"
                         + (words or "Say it another way.").strip()))
    parts.append(cb.Part("format", format_text(VERSIONS, eng.explain)))
    return parts


def one_at_a_time(i: int, n: int) -> Any:
    """X.9: the line that asks one request for one version only, when the
    model's reply cannot hold them all."""
    from src.ai import context_budget as cb
    return cb.Part("this reply", f"THIS REPLY: write only version {i} of the {n}, under its "
                   f"\"=== VERSION {i} ===\" line (the others are asked for in other "
                   "replies).")


def rephrase_reply(words: int, versions: int, explain: bool = False) -> Any:
    """X.9 (B7): the reply the versions need: the passage's words once for
    each, with their marker lines (and WHY lines when asked)."""
    from src.ai import request_budget as rb
    return rb.Reply(words=int(words) * versions,
                    format=(12 + (120 if explain else 0)) * versions)


def _rephrase(eng: re_.Engine, passage: re_.Passage, words: str, res: Result,
              progress: Callable[[str], None]) -> None:
    progress("Writing three ways to say it…")
    from src.ai import model_room, request_budget as rb, request_fit
    from src.ai.output_sanitizer import strip_meta_tokens
    from src.ai import prompt_mends as pm
    sysp = system(eng.tier, eng.project, eng.explain)
    if eng.explain and not pm.on("format_last"):    # X.12: else the request's last line
        from src.ai import change_reason
        sysp += "\n\n" + change_reason.ASK_EACH
    want = max(600, int(passage.words * 2.2 * VERSIONS)) + (120 * VERSIONS if eng.explain else 0)
    parts = _rephrase_parts(eng, passage, words)
    whole = rb.plan(eng.llm, "passage: rephrase",
                    rephrase_reply(passage.words, VERSIONS, eng.explain))
    if whole.enough:
        asks = [(request_fit.shape(eng.llm, "passage: rephrase", rephrase_reply(
            passage.words, VERSIONS, eng.explain), parts, system=sysp, want=want), 0.8)]
    else:                                   # X.9: one version a request, said in the result
        res.fitted = (f"The model's longest reply holds less than {VERSIONS} versions, so "
                      "each was asked for in a reply of its own.")
        asks = [(request_fit.shape(eng.llm, "passage: rephrase", rephrase_reply(
            passage.words, 1, eng.explain), parts + [one_at_a_time(i, VERSIONS)],
            system=sysp), t) for i, t in zip(range(1, VERSIONS + 1), (0.7, 0.8, 0.9))]
    raw_all: List[Tuple[str, str]] = []
    for n_ask, (shaped, temp) in enumerate(asks, 1):
        request = eng._redact(shaped.prompt)
        if shaped.line() and shaped.line() not in res.fitted:
            res.fitted = (res.fitted + " " + shaped.line()).strip()
        try:
            max_tokens = model_room.fit(eng.llm, request, sysp, shaped.max_tokens)
            from src.ai.sampling import controller as _tuned   # T.1 (c), T.5: the rephrasing's numbers, only while the log is allowed; today's settings unless it has a gate entry
            from src.ai.sampling import voice_goal as _vg   # T.6: with the voice brief sent, the voiced family
            _task, _voice = _vg.voiced("rephrase", eng.own()) if any(
                getattr(x, "name", "") == "voice" for x in parts) else ("rephrase", {})
            with model_room.writing_prose(eng.llm), _tuned.writing(
                    _task, eng.llm, project=eng.project, temperature=temp, prompt=request,
                    max_tokens=max_tokens, version=(n_ask, len(asks)),
                    original=passage.text, **_voice) as _w:
                raw = eng.llm.generate_text(request, system_prompt=sysp, temperature=_w.temperature,
                                            max_tokens=max_tokens) or ""
                _w.done(raw)
        except Exception as e:                              # noqa: BLE001
            print(f"[passage work] rephrase: {e}")
            raw = ""
        eng.requests += 1
        if raw.startswith("Error generating text:"):
            raw = ""
        raw_all.append((raw, request))
    texts = [(t, request) for raw, request in raw_all
             for t in split_versions(strip_meta_tokens(raw).strip())][:VERSIONS]
    progress("Checking each version…")
    from src.ai import change_reason
    written = [(t, None, request, reason) for chunk, request in texts
               for t, reason in change_reason.split_all(chunk)][:VERSIONS]
    _shared(eng, passage, written, res, keep_its_own=True)
    if not texts:
        res.why = "no version came back from the model"


def _revise(eng: re_.Engine, passage: re_.Passage, res: Result,
            progress: Callable[[str], None]) -> None:
    progress("Revising the passage…")
    done = eng.one(passage)
    if done.kept and not any(not v.fixes and not v.cannot for v in done.versions):
        res.why = done.why
        for v in done.versions:
            if v.cannot:
                res.left_out.append("the model said it could not: " + v.cannot)
            elif v.fixes:
                why = "; ".join(str(f) for f in v.fixes[:2])
                res.left_out.append(why)
                res.dropped.append(Version(text=v.text, notes=[str(f) for f in v.findings],
                                           why=why, voice=v.voice, request=v.request,
                                           reason=v.reason))
        if res.versions == [] and done.versions and not res.request:
            res.request = done.versions[0].request
        return
    _shared(eng, passage, [(v.text, v, v.request) for v in done.versions], res)
    if eng.fitted:
        res.fitted = ("To fit the model, it was given less around the passage: "
                      + "; ".join(eng.fitted) + ".")
    if not res.versions:
        res.why = done.why or "every version failed a check"


# ── Suggestions ───────────────────────────────────────────────────────

def rules_reading(project: Any, chapter: Any, text: str, ref: Any) -> List[str]:
    """What the app can say of the passage with no model: the word scan's
    statements and the passage's measures beside the writer's own."""
    out: List[str] = []
    try:
        from src.ai import overdescription as od
        flags = od.scan(text, ref.start, ref.end)
        if flags:
            out.append(f"The word scan found {len(flags)} statement"
                       f"{'s' if len(flags) != 1 else ''} that may be overly descriptive "
                       "(clues, not proof):")
            out += [f"“{' '.join(f.text.split())[:90]}”: {f.reason}" for f in flags[:3]]
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] scan: {e}")
    try:
        from src.ai import draft_voice as dv
        own = dv.own_before(project, chapter).text if project is not None else ""
        passage = re_.flat(ref.text)
        mine = _measures(passage)
        theirs = _measures(re_.flat(own)) if own else None
        if mine:
            line = (f"Sentences here average {mine[0]:.0f} words")
            if theirs:
                line += f" (yours elsewhere: {theirs[0]:.0f})"
            line += f"; {mine[1]:.0f}% of the words are in dialogue"
            if theirs:
                line += f" (yours: {theirs[1]:.0f}%)"
            out.append(line + ".")
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] measures: {e}")
    return out


def _measures(text: str) -> Optional[Tuple[float, float]]:
    from src.ai.voice_fingerprint import MEASURES, vector_of
    v = vector_of(text)
    if v is None:
        sents = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.split()]
        if not sents:
            return None
        return (sum(len(s.split()) for s in sents) / len(sents), 0.0)
    return (v[MEASURES.index("sentence_len_mean")], v[MEASURES.index("dialogue_pct")])


def _suggest(project: Any, chapter: Any, text: str, ref: Any, words: str, guard: _Guard,
             tier: str, res: Result, progress: Callable[[str], None]) -> None:
    from src.ai import passage_critique as pc
    voice = None
    try:
        from src.ai.writer_voice import project_voice
        voice = project_voice(project, chapter, text, selection=ref.text)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] voice: {e}")
    try:
        ctx = pc.build_context(project, chapter, text, ref.start, ref.end,
                               compact=tier == model_tier.SMALL, voice=voice)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] context: {e}")
        ctx = pc.PassageContext(passage=text[ref.start:ref.end],
                                before=text[max(0, ref.start - 3000):ref.start],
                                after=text[ref.end:ref.end + 1200])
    try:
        res.said = pc.critique_passage(guard, ctx, focus=words or "", progress=progress,
                                       voice=voice)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage work] critique: {e}")
        res.said = None
        res.why = "the model did not answer"
        return
    res.request = guard.prompts[0] if guard.prompts else ""
    for s in list(getattr(res.said, "suggestions", []) or [])[:3]:
        res.versions.append(Version(
            text=s.text, changes=rc.between(ref.text, s.text) if s.text else [],
            notes=list(s.notes), why=s.why, request=res.request,
            voice=-float(s.voice_fit) if s.voice_fit is not None else float("nan")))
    if res.said is not None:
        res.said.suggestions = list(res.said.suggestions)[:3]


# ── The work ──────────────────────────────────────────────────────────

def run(project: Any, chapter: Any, ref: Any, kind: str, words: str, *, llm: Any = None,
        tier: str = "mid", text: Optional[str] = None,
        progress: Optional[Callable[[str], None]] = None,
        should_stop: Optional[Callable[[], bool]] = None) -> Result:
    """Rephrasings, a revision or suggestions of ``ref``'s passage of
    ``text`` (the open editor's words; the chapter's when None)."""
    say = progress or (lambda _m: None)
    stop = should_stop or (lambda: False)
    res = Result(kind=kind, ref=ref)
    if text is None:
        text = getattr(chapter, "content", "") or ""
    if kind not in (REPHRASE, REVISE, SUGGEST):
        res.refused = "Say whether to rephrase it, revise it or give suggestions."
        return res
    if not getattr(ref, "text", "") or text[ref.start:ref.end] != ref.text:
        res.refused = "That passage has changed since; ask again."
        return res
    if llm is None:
        name = TASK_NAMES[kind]
        if kind == SUGGEST:
            res.reading = rules_reading(project, chapter, text, ref)
            res.refused = (f"Suggestions need a model set for {name} (Settings ▸ AI models). "
                           "Here is what the app can say without one.")
        else:
            verb = "Rephrasing" if kind == REPHRASE else "Revising"
            res.refused = (f"{verb} needs a model set for {name} (Settings ▸ AI models).")
        return res
    from src.ai import privacy
    guard = _Guard(llm, privacy.terms(project) if project is not None else [], stop)
    if kind == SUGGEST:
        _suggest(project, chapter, text, ref, words, guard, tier, res, say)
        res.requests, res.stopped = len(guard.prompts), guard.stopped
        return res
    eng = re_.Engine(project, chapter, None, llm=guard, tier=tier, versions=VERSIONS,
                     progress=say, should_stop=stop)
    eng.text = text
    eng.explain = True              # 9 Dec: each version comes with the model's why
    if kind == REPHRASE:
        note = rn.Note(problem="Say all of it another way: " + (words or "").strip(),
                       fix=words or "", weight="major", by="writer", state="taken",
                       words=words or "")
        passage = re_.Passage(ref.start, ref.end, [placed(note, ref)], ref.text)
        _rephrase(eng, passage, words, res, say)
    else:
        notes = critique_notes(project, chapter, words, ref, text)
        if not notes or _says_more(words):
            notes.insert(0, placed(rn.from_writer(words, text), ref))
        passage = re_.Passage(ref.start, ref.end, notes, ref.text)
        _revise(eng, passage, res, say)
    res.requests, res.stopped = eng.requests, guard.stopped
    if not res.versions and res.stopped and not res.why:
        res.why = "you stopped it before a version came back"
    return res
