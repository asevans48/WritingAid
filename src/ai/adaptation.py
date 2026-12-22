"""Start an adaptation (piece G.14): one or more parts of a manuscript made
into a new part of another manuscript (a novel's chapter into a podcast
episode, an episode into an article, a script into prose).

* **Without a model** the new part gets **an outline to write from**: the
  source's scenes (the scene outline, ``reverse_outline``) as the beats of
  its plan, each with the people in it and the key lines quoted, and the
  target length for the new kind (F.3). It goes where a part's plan
  already lives (``planning.outline`` and ``planning.events``), so the
  side panel's outline shows it beside the draft in Write and the
  Critique's Scene outline (7.3) marks which source scenes the draft has
  told. The part's text is left empty: it is planned (F.13 reads "planned"
  from an empty part; nothing is stored for it).
* **With the writer's model** ("Draft it") a first draft in the new kind's
  form (speaker labels and cues for a script; a headline, a standfirst and
  sections for an article; prose for a novel), in that format's voice
  (G.13: ``writer_voice.project_voice(project, scope=<the new
  manuscript>)``), one section (one source scene) at a time so it can be
  stopped. The model is told to keep every fact and invent none, and to
  list what it could not place. The draft is only a draft: the writer
  accepts it into the part or discards it (``src/ui/adaptation_ui.py``).
* **A true story:** links to sources in the source part (F.7) are carried
  to the same words in the draft where they survive, and listed where
  they do not (``adaptation_ui.carry_sources``: the sources list is never
  read by model code).

The original is never changed. The new part is linked **Adapted from**
each source (G.2, ``adapted_from.link``).

**The model** is the writer's choice (rule 2): Settings ▸ Task Routing
▸ "Adaptation drafts" (``model_for_adaptation``); left at (default), the
Writing & rephrasing model (``word_suggest.get_llm``).

No Qt.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Tuple

from src.models import project_kind as pk

TASK = "adaptation"
SETTING = "model_for_adaptation"
MAX_LINES = 3                    # key lines quoted for each scene
MAX_PEOPLE = 6
NOT_PLACED = "NOT PLACED"
_QUOTED = re.compile(r'"([^"\n]{3,})"|“([^”\n]{3,})”')
_NOT_PLACED_RE = re.compile(r"^\s*\**\s*NOT\s+PLACED\s*\**\s*:?\s*(.*)$", re.IGNORECASE)
_NOTHING = {"nothing", "none", "nothing.", "none.", "n/a", "-", "—", "[]", "(none)"}


# ── The parts ─────────────────────────────────────────────────────────

def _chapter(project: Any, chapter_id: str) -> Tuple[Optional[str], Any]:
    try:
        return project.find_chapter_with_scope(chapter_id)
    except Exception:
        return None, None


def text_of(project: Any, chapter: Any) -> str:
    """A part's text, read from its file when it is not in memory."""
    text = getattr(chapter, "content", "") or ""
    if text or not getattr(project, "project_path", ""):
        return text
    try:
        if getattr(chapter, "folder_path", None) or getattr(chapter, "file_path", None):
            chapter.load_content_from_file(Path(project.project_path).parent)
    except Exception:
        pass
    return getattr(chapter, "content", "") or ""


def in_order(project: Any, chapter_ids: Sequence[str]) -> List[str]:
    """The ids that are parts of the project, in the project's reading
    order, each once."""
    want = set(chapter_ids or ())
    out = []
    try:
        for _scope, ch in project.all_chapters():
            if ch.id in want and ch.id not in out:
                out.append(ch.id)
    except Exception:
        pass
    return out


def kind_at(project: Any, scope: Optional[str]) -> str:
    return pk.kind_of(project, scope)


def true_story(project: Any, scopes: Sequence[Optional[str]]) -> bool:
    """Any of these manuscripts tells a true story (ticked, or a kind that
    always does): a journalism piece made into a podcast still is one."""
    for s in scopes:
        with pk.as_manuscript(project, s):
            if pk.true_story(project):
                return True
    return False


def _scopes(project: Any, chapter_ids: Sequence[str]) -> List[Optional[str]]:
    return list(dict.fromkeys(_chapter(project, c)[0] for c in chapter_ids))


def part_word(project: Any, scope: Optional[str], capital: bool = False) -> str:
    """"episode", "article", "chapter" … in that manuscript's words."""
    with pk.as_manuscript(project, scope):
        return pk.word(project, "chapter", capital=capital)


def title_for(project: Any, chapter_ids: Sequence[str]) -> str:
    """The new part's title: the source's, or the first and last's."""
    titles = [getattr(_chapter(project, c)[1], "title", "") or "" for c in chapter_ids]
    titles = [t for t in titles if t]
    if not titles:
        return ""
    if len(titles) == 1:
        return titles[0]
    return f"{titles[0]} to {titles[-1]}"


def source_label(project: Any, chapter_id: str) -> str:
    """"“The Pier” (Night Shift)": by its title, so no other kind's word
    is shown (G.2's ``source_name``)."""
    scope, ch = _chapter(project, chapter_id)
    where = ""
    try:
        where = project.scope_label(scope) or ""
    except Exception:
        pass
    t = getattr(ch, "title", "") or ""
    if t:
        return f"“{t}” ({where})" if where else f"“{t}”"
    return f"{part_word(project, scope, capital=True)} {getattr(ch, 'number', '')} of {where}"


# ── The scenes ────────────────────────────────────────────────────────

@dataclass
class SceneBrief:
    """One scene of a source part, as the outline and the draft use it."""
    source_id: str
    source_title: str
    scene: int                    # its number within its part
    of: int                       # how many scenes the part has
    text: str
    words: int
    opening: str
    people: List[str] = field(default_factory=list)
    lines: List[str] = field(default_factory=list)
    sources: List[Tuple[str, str]] = field(default_factory=list)   # (outside name, words)

    @property
    def heading(self) -> str:
        """"“The Pier”, scene 2: Mara ran to the pier…"."""
        name = f"“{self.source_title}”" if self.source_title else "The source"
        where = f"{name}, scene {self.scene}" if self.of > 1 else name
        if not self.opening:
            return where
        tail = "" if self.opening[-1:] in ".!?”\"" else "…"
        return f"{where}: {self.opening}{tail}"


def _names(project: Any) -> List[str]:
    out = []
    for c in getattr(project, "characters", None) or []:
        name = (getattr(c, "name", "") or "").strip()
        if name:
            out.append(name)
    return out


def _people(project: Any, text: str, speakers: Sequence[Tuple[str, int]]) -> List[str]:
    """Who is in the scene: who speaks, then each character it names."""
    full = {}
    for name in _names(project):
        full.setdefault(name.lower(), name)
        full.setdefault(name.split()[0].lower(), name)
    out: List[str] = []
    for n, _k in speakers:
        n = full.get(n.lower(), n)
        if n not in out:
            out.append(n)
    low = text.lower()
    for name in _names(project):
        first = name.split()[0]
        if any(n.lower() in (name.lower(), first.lower()) for n in out):
            continue
        if re.search(r"\b" + re.escape(first.lower()) + r"\b", low):
            out.append(name)
    return out[:MAX_PEOPLE]


def _script_lines(project: Any, text: str) -> List[str]:
    try:
        from src.data import script_marks as sm
        rx = sm.speaker_re(project)
    except Exception:
        return []
    return [line.strip() for line in text.split("\n") if rx.match(line)]


def key_lines(project: Any, text: str, limit: int = MAX_LINES) -> List[str]:
    """The scene's longest lines of dialogue (in quotes, or a script's
    labelled lines), in the order they come, quoted as written."""
    found: List[Tuple[int, str]] = []
    for m in _QUOTED.finditer(text):
        found.append((m.start(), "“" + (m.group(1) or m.group(2)).strip() + "”"))
    if not found:
        at = 0
        for line in _script_lines(project, text):
            at = text.find(line, at)
            found.append((max(at, 0), line))
    found = [f for f in found if len(f[1].split()) >= 3]
    keep = sorted(sorted(found, key=lambda f: -len(f[1]))[:limit])
    return [t for _at, t in keep]


def _links_in(project: Any, scope: Optional[str], chapter: Any, text: str, start: int,
              end: int) -> List[Tuple[str, str]]:
    try:
        from src.data import source_links as sl
        if not true_story(project, [scope]):
            return []
        out = []
        for a in sl.links_in(chapter):
            at = text.find(a.content or "\x00", start)
            if a.content and 0 <= at < end:
                out.append((a.referenced_name or "a source", a.content))
        return out
    except Exception:
        return []


def scenes(project: Any, chapter_ids: Sequence[str]) -> List[SceneBrief]:
    """Every scene of the chosen parts, in the project's order."""
    from src.ai import reverse_outline
    names = _names(project)
    for n in list(names):
        first = n.split()[0]
        if first != n:
            names.append(first)
    out: List[SceneBrief] = []
    for cid in in_order(project, chapter_ids):
        scope, ch = _chapter(project, cid)
        text = text_of(project, ch)
        found = reverse_outline.outline(text, names) if text.strip() else []
        for sc in found:
            part = text[sc.start:sc.end]
            out.append(SceneBrief(
                source_id=cid, source_title=getattr(ch, "title", "") or "",
                scene=sc.number, of=len(found), text=part.strip(), words=sc.words,
                opening=sc.opening, people=_people(project, part, sc.speakers),
                lines=key_lines(project, part),
                sources=_links_in(project, scope, ch, text, sc.start, sc.end)))
        if not found:
            out.append(SceneBrief(source_id=cid, source_title=getattr(ch, "title", "") or "",
                                  scene=1, of=1, text="", words=0, opening=""))
    return out


# ── The target length (F.3) ───────────────────────────────────────────

def _source_words(project: Any, chapter_ids: Sequence[str]) -> Tuple[int, int]:
    """(every word, the words said) of the sources, each read in its own
    manuscript (a script's labels and cues are not said)."""
    from src.data import runtime
    total = said = 0
    for cid in chapter_ids:
        scope, ch = _chapter(project, cid)
        text = text_of(project, ch)
        n = len(text.split())
        total += n
        with pk.as_manuscript(project, scope):
            said += runtime.spoken_words(project, text) if runtime.timed(project) else n
    return total, said


def target_line(project: Any, scope: Optional[str], chapter_ids: Sequence[str]) -> str:
    """"Target: 18–25 min for each episode. The source: 1,840 words, about
    12 min said." In the new manuscript's own unit and words."""
    from src.data import runtime
    total, said = _source_words(project, chapter_ids)
    with pk.as_manuscript(project, scope):
        word = pk.word(project, "chapter")
        t = runtime.target(project, runtime.CHAPTER)
        if t:
            head = f"Target: {runtime.fmt_target(project, t)} for each {word}."
        elif runtime.applies(project):
            head = f"No target set for each {word} (Revise ▸ Prose Profile ▸ Length)."
        else:
            head = ""
        if runtime.timed(project):
            size = f"{runtime.fmt_minutes(runtime.minutes(project, said))} said"
            tail = f"The source: {total:,} words, {size}."
        elif runtime.read(project):
            tail = (f"The source: {total:,} words, "
                    f"{runtime.time_part(project, total)}.")
        else:
            tail = f"The source: {total:,} words."
    return " ".join(x for x in (head, tail) if x)


def target_words(project: Any, scope: Optional[str], chapter_ids: Sequence[str]) -> int:
    """About how many words the new part should have: the middle of its
    target (minutes at the pace, or words), else the source's length."""
    from src.data import runtime
    total, said = _source_words(project, chapter_ids)
    with pk.as_manuscript(project, scope):
        t = runtime.target(project, runtime.CHAPTER)
        if t:
            low, high = t
            mid = ((low or high) + (high or low)) / 2
            if runtime.unit(project) == runtime.MINUTES:
                return int(mid * runtime.pace(project))
            return int(mid)
    return said or total


# ── The outline (no model) ────────────────────────────────────────────

def _scene_body(b: SceneBrief) -> List[str]:
    lines = [f"{b.words:,} words." if b.words else "No text yet."]
    if b.people:
        lines.append("People: " + ", ".join(b.people) + ".")
    for line in b.lines:
        lines.append(f"> {line}")
    for name, words in b.sources:
        short = " ".join(words.split()[:12])
        lines.append(f"Source: {name} (“{short}{'…' if len(words.split()) > 12 else ''}”)")
    return lines


def outline_text(project: Any, scope: Optional[str], chapter_ids: Sequence[str],
                 briefs: Optional[List[SceneBrief]] = None) -> str:
    """The plan of the new part, in the side panel's outline format
    (``## [ ] beat`` headings): a line saying where it comes from and the
    target length, then each source scene in order."""
    briefs = scenes(project, chapter_ids) if briefs is None else briefs
    ids = in_order(project, chapter_ids)
    head = ("Adapted from " + ", ".join(source_label(project, c) for c in ids) + ". "
            + target_line(project, scope, ids)
            + " Each beat below is a scene of the source: tell it in this "
              f"{part_word(project, scope)}'s own form, keeping its facts.")
    parts = [head]
    for b in briefs:
        parts.append(f"## [ ] {b.heading}")
        parts.append("\n".join(_scene_body(b)))
    text = "\n\n".join(parts)
    return text + "\n"


def events(briefs: Sequence[SceneBrief]) -> List[Any]:
    """One planned event for each source scene (7.3 marks which the draft
    has told): its heading, and the people and key lines to match by."""
    from src.models.project import StoryEvent
    out = []
    for i, b in enumerate(briefs):
        desc = " ".join(_scene_body(b)).replace("> ", "")
        out.append(StoryEvent(id=uuid.uuid4().hex[:12], text=b.heading, description=desc,
                              order=i, arc_position=int(100 * (i + 0.5) / max(1, len(briefs)))))
    return out


# ── Making the part ───────────────────────────────────────────────────

def can_start(project: Any) -> bool:
    """A saved project (the Adapted from link is kept beside it)."""
    return (project is not None and hasattr(project, "iter_manuscripts")
            and bool(getattr(project, "project_path", "")))


def targets(project: Any, source_scope: Optional[str]) -> List[Tuple[Optional[str], str]]:
    """Every manuscript a part of ``source_scope`` can be adapted into:
    (scope, its name), main first."""
    out = []
    try:
        for s, _ms in project.iter_manuscripts():
            if (s or None) != (source_scope or None):
                out.append((s, project.scope_label(s)))
    except Exception:
        pass
    return out


def make_part(project: Any, scope: Optional[str], chapter_ids: Sequence[str],
              title: str = "") -> Any:
    """A **new** part at the end of manuscript ``scope`` (never over one):
    empty, its plan the outline, linked Adapted from each source. Returns
    the Chapter. The caller saves the project (the editor's normal save)
    before linking; ``link_part`` links."""
    from src.models.project import Chapter
    ms = project.get_manuscript_for(scope)
    if ms is None:
        raise ValueError("that manuscript is no longer in the project")
    ids = in_order(project, chapter_ids)
    if not ids:
        raise ValueError("nothing to adapt")
    briefs = scenes(project, ids)
    ch = Chapter(id=str(uuid.uuid4()), number=len(ms.chapters) + 1,
                 title=title or title_for(project, ids) or part_word(project, scope, True),
                 folder_root=ms.folder_root)
    ch.planning.outline = outline_text(project, scope, ids, briefs)
    ch.planning.events = events(briefs)
    ms.chapters.append(ch)
    return ch


def link_part(project: Any, new_id: str, chapter_ids: Sequence[str]) -> List[str]:
    """Link the new part Adapted from each source (G.2); the ids linked."""
    from src.data import adapted_from as af
    return [c for c in in_order(project, chapter_ids) if af.link(project, new_id, c)]


# ── The draft (a model) ───────────────────────────────────────────────

FORMS = {
    "spoken": ("a script to be said aloud. Begin the section with a heading line "
               "(## and a short title). Put each speaker's lines after their label in "
               "capitals and a colon (HOST:, NARRATOR:, or a character's first name: MARA:). "
               "Put what is not said in a cue on its own line: [VISUAL: …], [B-ROLL: …], "
               "[MUSIC: …], [SOUND: …]. Write for the ear: short sentences."),
    "article": ("an article. {first}Then write the section's text in paragraphs; give a "
                "longer section a subheading line (## …). No speaker labels or cues."),
    "written": ("prose for a novel: narration, and dialogue in quotation marks with who "
                "says it. No speaker labels, cues or headings."),
}
ARTICLE_FIRST = ("This is the first section: begin with the headline on a line starting "
                 "# , then a standfirst of one or two sentences on its own line. ")
SYSTEM = ("You adapt a writer's own work from one format into another, in the writer's "
          "voice. You keep every fact of the source and invent none: no new events, people, "
          "places, numbers, dates or quotes. You answer with the section only, then the "
          "NOT PLACED line.")
from src.ai import prompt_standard as _ps                      # noqa: E402
_ps.register("adaptation.draft", SYSTEM)                      # S.21: in the bank


def system_for(llm: Any, project: Any = None) -> str:
    """:data:`SYSTEM` as sent (S.21): from the bank with the rules for a
    rewrite once while ``rules_rewording`` is on; :data:`SYSTEM` while off."""
    from src.ai import rewording_kind as rk
    return rk.system("adaptation.draft", SYSTEM, llm, project, rk.REWRITE)


def family(project: Any, scope: Optional[str]) -> str:
    from src.ai import format_voice
    return format_voice.family_of(kind_at(project, scope))


# G.19 (G.3's cues): a video's script can also put words and graphics on screen.
VIDEO_CUES = ("[MUSIC: …], [SOUND: …].",
              "[MUSIC: …], [SOUND: …], and words or a graphic on screen as [TEXT: …] "
              "or [GFX: …].")


def form_line(project: Any, scope: Optional[str], first: bool) -> str:
    fam = family(project, scope)
    text = FORMS.get(fam, FORMS["written"])
    if fam == "spoken" and kind_at(project, scope) == "video_series":
        text = text.replace(*VIDEO_CUES)
    return text.format(first=ARTICLE_FIRST if first else "")


def limit_of(compact: bool) -> int:
    """The characters of a source scene one request is given (before X.9
    the scene was cut there; since X.9 a longer scene is adapted in pieces
    of at most this, :func:`scene_pieces`)."""
    return 2500 if compact else 9000


def build_prompt(project: Any, scope: Optional[str], brief: SceneBrief, index: int,
                 total: int, words: int, voice: str = "", compact: bool = False,
                 piece: Tuple[int, int] = (1, 1)) -> str:
    """The request for one section: the source scene, the form, the
    length, the voice, and the rule to keep every fact. ``piece``: (k, n)
    when the scene is adapted in n pieces (X.9), this the k-th."""
    source_kind = pk.label(kind_at(project, _chapter(project, brief.source_id)[0]))
    to_kind = pk.label(kind_at(project, scope))
    limit = limit_of(compact)
    text = brief.text if len(brief.text) <= limit else (
        brief.text[:limit].rsplit(" ", 1)[0] + " …")
    lead = (f"Adapt this scene of a {source_kind} into part of a {to_kind} "
            f"{part_word(project, scope)}: section {index} of {total}.")
    if piece[1] > 1:
        lead += (f" The scene is long, so it comes in {piece[1]} pieces: this is piece "
                 f"{piece[0]}; adapt this piece only, going on from the one before.")
    parts = [lead,
             "THE FORM: " + form_line(project, scope, index == 1),
             f"THE SOURCE ({brief.heading.split(':')[0]}):\n{text}"]
    if brief.people:
        parts.append("WHO IS IN IT: " + ", ".join(brief.people) + ".")
    if true_story(project, [scope, _chapter(project, brief.source_id)[0]]):
        parts.append("This is a true story: quotes stay word for word, and nothing is "
                     "added that the source does not say.")
    if voice:
        parts.append(voice[: (700 if compact else 2500)]
                     + "\n(Keep the author's word choice and mood.)")
    parts.append(f"Write this section only, about {max(40, words):,} words. Keep every fact "
                 "and invent none. After it, on a line of its own, write NOT PLACED: and what "
                 "from the source you could not place in this form (or NOT PLACED: nothing).")
    return "\n\n".join(parts)


@dataclass
class Section:
    index: int
    heading: str
    text: str
    not_placed: List[str] = field(default_factory=list)


def parse_reply(reply: str) -> Tuple[str, List[str]]:
    """(the section's text, what it could not place)."""
    lines = (reply or "").replace("\r\n", "\n").split("\n")
    for i, line in enumerate(lines):
        m = _NOT_PLACED_RE.match(line)
        if m is None:
            continue
        rest = [m.group(1)] + lines[i + 1:]
        items = []
        for r in rest:
            for bit in re.split(r";|\n", r):
                bit = bit.strip().lstrip("-*•").strip()
                if bit and bit.lower() not in _NOTHING:
                    items.append(bit)
        return "\n".join(lines[:i]).strip(), items
    return (reply or "").strip(), []


def _is_local(llm: Any) -> bool:
    from src.ai import submission_package as sp
    return sp._is_local(llm)


def section_words(briefs: Sequence[SceneBrief], want: int) -> List[int]:
    """Each section's share of the length wanted, by its scene's length."""
    total = sum(b.words for b in briefs) or 1
    return [max(40, min(1500, round(want * (b.words or 1) / total))) for b in briefs]


def voice_for(project: Any, scope: Optional[str]) -> Any:
    """The new manuscript's voice (G.13); a new one with too little text
    falls back to the project's and says so."""
    from src.ai.writer_voice import project_voice
    return project_voice(project, scope=scope)


def draft(llm: Any, project: Any, scope: Optional[str], chapter_ids: Sequence[str],
          task: Any = None, send: Optional[Callable[[Section], None]] = None,
          voice: Any = None) -> List[Section]:
    """A first draft, one section (one source scene) at a time. Stops
    between sections when ``task.stopping``; ``send(section)`` hands each
    over as it is done. Raises when the first section fails (the screen
    keeps the outline); a later failure ends the draft there."""
    from src.ai import submission_package as sp
    ids = in_order(project, chapter_ids)
    briefs = [b for b in scenes(project, ids) if b.text.strip()]
    if not briefs:
        raise RuntimeError("the source has no text to adapt")
    if voice is None:
        try:
            voice = voice_for(project, scope)
        except Exception as e:
            print(f"[adaptation] voice: {e}")
    voice_text = voice.to_prompt() if voice is not None else ""
    sizes = section_words(briefs, target_words(project, scope, ids))
    compact = _is_local(llm)
    out: List[Section] = []
    for i, (b, words) in enumerate(zip(briefs, sizes), 1):
        if task is not None and getattr(task, "stopping", False):
            break
        if task is not None and hasattr(task, "report"):
            task.report(f"Section {i} of {len(briefs)}…")
        # X.9 (B6): a scene too long for one request is adapted in pieces and
        # joined, never cut and silently dropped
        pieces = scene_pieces(llm, project, scope, b, i, len(briefs), words, voice_text,
                              compact)
        texts: List[str] = []
        missing: List[str] = []
        for k, (piece, piece_words) in enumerate(pieces, 1):
            one = replace(b, text=piece)
            prompt = build_prompt(project, scope, one, i, len(briefs), piece_words, voice_text,
                                  compact, piece=(k, len(pieces)))
            try:
                reply = sp.generate(llm, prompt, min(3000, max(300, piece_words * 2)),
                                    system=system_for(llm, project))
            except Exception:
                if not out and not texts:
                    raise
                reply = ""
            text, gone = parse_reply(reply)
            if not text.strip():
                if not out and not texts:
                    raise RuntimeError("the model's reply was empty")
                if texts:
                    missing.append(f"the rest of scene {b.scene} of “{b.source_title}” (the "
                                   f"model gave nothing for piece {k} of {len(pieces)})")
                break
            texts.append(text.strip())
            missing += gone
        if not texts:
            break
        sec = Section(index=i, heading=b.heading, text="\n\n".join(texts), not_placed=missing)
        out.append(sec)
        if send is not None:
            send(sec)
    return out


def scene_pieces(llm: Any, project: Any, scope: Optional[str], brief: SceneBrief, index: int,
                 total: int, words: int, voice: str = "", compact: bool = False
                 ) -> List[Tuple[str, int]]:
    """X.9: the scene's text in pieces one request each can take whole, and
    each piece's share of the words wanted: one piece, the scene as it is,
    when it fits (the request then reads as before). A piece is at most
    :func:`limit_of` characters and fits what the model's window leaves
    after the instructions and the reply."""
    from src.ai import context_budget as cb, request_budget as rb
    text = brief.text
    limit = limit_of(compact)
    reply = min(3000, max(300, words * 2))
    room = rb.plan(llm, "adaptation", rb.Reply(tokens=reply)).room if llm is not None else 0
    fixed = cb.count_messages(llm, build_prompt(project, scope, replace(brief, text=""), index,
                                                total, words, voice, compact),
                                  system_for(llm, project))
    can = max(cb.SPLIT_LEAST, room - fixed) if room else 0
    if len(text) <= limit and (not can or cb.count(llm, text) <= can):
        return [(text, words)]
    size = min(can or limit, int(limit / 3.2))           # tokens: within the characters too
    chunks = cb.pieces(text, max(cb.SPLIT_LEAST // 2, size), llm)
    chunks = [c for c in chunks if c.strip()] or [text]
    while any(len(c) > limit for c in chunks) and size > cb.SPLIT_LEAST // 2:
        size = int(size * 0.8)
        chunks = [c for c in cb.pieces(text, size, llm) if c.strip()]
    total_chars = sum(len(c) for c in chunks) or 1
    return [(c, max(40, round(words * len(c) / total_chars))) for c in chunks]


def joined(project: Any, scope: Optional[str], sections: Sequence[Section]) -> str:
    """The draft's text: sections one after another (prose sections with a
    scene break between them)."""
    gap = "\n\n* * *\n\n" if family(project, scope) == "written" else "\n\n"
    return gap.join(s.text.strip() for s in sections if s.text.strip()) + "\n"


def not_placed(sections: Sequence[Section]) -> List[str]:
    seen, out = set(), []
    for s in sections:
        for item in s.not_placed:
            if item.lower() not in seen:
                seen.add(item.lower())
                out.append(item)
    return out


# ── The model ─────────────────────────────────────────────────────────

def own_model_set() -> bool:
    """The writer gave adaptation a model of its own (Settings)."""
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        if not (cfg.get(SETTING, "") or "").strip():
            return False
        return (cfg.resolve_task_model(TASK) or {}).get("source") == "task"
    except Exception:
        return False


def get_llm() -> Any:
    """The adaptation model, else the Writing model (worker thread only)."""
    from src.ai import word_suggest
    if own_model_set():
        try:
            from src.ai.task_llm import build_task_llm_override
            llm = build_task_llm_override(TASK, fallback=word_suggest.get_llm)
            if llm is not None:
                return llm
        except Exception as e:
            print(f"[adaptation] own model: {e}")
    return word_suggest.get_llm()
