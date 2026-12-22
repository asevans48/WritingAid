"""Video and podcast packages (piece F.11): the words published with a
video or an episode, as a novel is submitted with a synopsis and a query.

For a **Video series** (per video, and for a whole series):

    Title options · Description · Tags · Timestamps · Thumbnail text ·
    Pinned comment · Cue list · Shot list (G.3)

For a **Podcast** (per episode, and for a whole season):

    Episode title · Summary · Show notes · Speakers · Transcript ·
    Sound sheet (G.3)

Built on the submission package (9.3) and kept in the same drafts file
(``submission_store``: a manuscript's documents beside its synopsis, a
chapter's under ``"chapters"``), with the same tiers:

* **Without a model** (the full tier) each document is filled in from the
  script and the plan: the chapter's title and summary, the headings
  (sections) and the pace (F.3) for the timestamps, the cues (F.4), the
  speakers, the hook and promise of the opening (F.6), the call to action,
  the themes and genre. What is missing is left as a [bracketed] prompt.
* **With a model** (the one Rephrase uses, ``word_suggest.get_llm``; rule
  2) the titles, description, tags, thumbnail text, pinned comment,
  summary and show notes are drafted "in my voice". The timestamps, cue
  list, speakers and transcript are facts read from the script: the model
  never writes them, and where a draft holds them (description, show
  notes) the app's own lines are appended, unchanged.

**Timestamps** (F.0 §2): a heading line (``## Cold open``) starts a
section; its time is the spoken words before it at the project's pace,
rounded to the second (``runtime.seconds``). The first section is always
0:00, even with no heading. For a whole series or season the times are
where each video or episode starts when they are played one after another.
Once the real video exists (F.10) the writer corrects the times by hand in
the Timestamps document; the description and show notes then use the
corrected times. Reading them from the video is a later step.

The script is never changed. No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import article_package as ap
from src.ai import paper_package as pp
from src.data import submission_store as store

VIDEO, PODCAST = "video_series", "podcast"
KINDS = (VIDEO, PODCAST) + ap.KINDS + pp.KINDS   # F.12: the article's; Z.14: the paper's

DOCS = {
    VIDEO: ("video_titles", "video_description", "video_tags", "video_timestamps",
            "video_thumbnail", "video_pinned", "video_guests",              # G.7
            "video_cues", "video_shots"),
    PODCAST: ("podcast_title", "podcast_summary", "podcast_notes", "podcast_speakers",
              "podcast_guests", "podcast_transcript", "podcast_sounds"),    # G.7
    **{k: ap.DOCS for k in ap.KINDS},                                       # F.12
    **{k: pp.DOCS for k in pp.KINDS},                                       # Z.14
}
LABELS = {
    "video_titles": "Title options", "video_description": "Description", "video_tags": "Tags",
    "video_timestamps": "Timestamps", "video_thumbnail": "Thumbnail text",
    "video_pinned": "Pinned comment", "video_cues": "Cue list",
    "podcast_title": "Episode title", "podcast_summary": "Summary",
    "podcast_notes": "Show notes", "podcast_speakers": "Speakers",
    "podcast_transcript": "Transcript",
    "video_shots": "Shot list", "podcast_sounds": "Sound sheet",              # G.3
    "video_guests": "Guest sheet", "podcast_guests": "Guest sheet",          # G.7
    **ap.LABELS,                                                            # F.12
    **pp.LABELS,                                                            # Z.14
}
# Read from the script, never drafted by a model; brought up to date by
# themselves while the writer hasn't changed them.
FACTS = frozenset({"video_timestamps", "video_cues", "podcast_speakers",
                   "podcast_transcript", "video_shots", "podcast_sounds"})
NAMES = {VIDEO: "Video package", PODCAST: "Podcast package",
         **{k: ap.NAME for k in ap.KINDS},                                  # F.12
         **{k: pp.NAME for k in pp.KINDS}}                                  # Z.14
ABOUT = {VIDEO: "Title options, description, tags, timestamps, thumbnail text, pinned "
                "comment, the cue list and the shot list, for each video and for a series",
         PODCAST: "Episode title, summary, show notes with timestamps, the speakers, the "
                  "transcript and the sound sheet, for each episode and for a season",
         **{k: ap.ABOUT for k in ap.KINDS},                                 # F.12
         **{k: pp.ABOUT for k in pp.KINDS}}                                 # Z.14
TITLE_CHARS = 60            # what a phone shows of a video title
TAG_CHARS = 500             # YouTube's limit for all tags together


# ── Which projects, which documents ─────────────────────────────────────

def package_kind(project: Any) -> Optional[str]:
    """``video_series`` or ``podcast`` when this project has a package of
    its own; None (a Novel, an Editorial series, Journalism) otherwise."""
    if project is None:
        return None
    try:
        from src.models import project_kind as pk
        k = pk.kind_of(project)
    except Exception:
        return None
    return k if k in KINDS else None


def applies(project: Any) -> bool:
    return package_kind(project) is not None


def docs(project: Any) -> Tuple[str, ...]:
    return DOCS.get(package_kind(project) or "", ())


def is_media(doc: str) -> bool:
    return doc in LABELS


def label(doc: str) -> str:
    if doc in LABELS:
        return LABELS[doc]
    from src.ai import submission_package as sp
    if doc == "previously":                     # G.16
        return "Previously"
    return sp.LABELS.get(doc, doc)


def name(project: Any) -> str:
    """"Video package", "Podcast package", or the submission package."""
    return NAMES.get(package_kind(project) or "", "Submission package")


def drafts_with_model(doc: str) -> bool:
    return is_media(doc) and doc not in FACTS and doc not in ap.NOT_DRAFTED \
        and doc not in pp.NOT_DRAFTED                                       # Z.14


def follows(doc: str) -> bool:
    """Brought up to date by itself while the writer hasn't changed it: the
    script's facts (F.11), an article's byline and date (F.12)."""
    return doc in FACTS or doc in ap.FOLLOWS or doc in pp.FOLLOWS          # Z.14: the title


def made_from(project: Any) -> str:
    """What the package is filled in from, in the button's words: "script"
    for a video or podcast, "text" for an article (F.12)."""
    return "text" if package_kind(project) in ap.KINDS + pp.KINDS else "script"


def _w(project: Any, key: str, plural: bool = False) -> str:
    from src.models import project_kind as pk
    return pk.word(project, key, plural)


# ── The parts: a whole series or season, or one video or episode ────────

@dataclass
class Part:
    project: Any
    kind: str
    scope: Optional[str]                 # the store's scope
    ms_scope: Optional[str]              # the manuscript it is in
    manuscript: Any
    chapter: Any = None                  # one video or episode; None: the whole
    number: int = 0
    title: str = ""
    show: str = ""                       # the series' or season's name
    items: List[Tuple[int, Any, str]] = field(default_factory=list)   # (number, chapter, text)

    @property
    def whole(self) -> bool:
        return self.chapter is None

    @property
    def text(self) -> str:
        return "\n\n".join(t for _n, _c, t in self.items)


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def chapter_text(project: Any, ch: Any) -> str:
    """The chapter's text, read from its file when not in memory."""
    if not getattr(ch, "content", "") and getattr(project, "project_path", ""):
        try:
            from pathlib import Path
            if getattr(ch, "folder_path", None) or getattr(ch, "file_path", None):
                ch.load_content_from_file(Path(project.project_path).parent)
        except Exception:
            pass
    return getattr(ch, "content", "") or ""


def chapter_title(project: Any, ch: Any, number: int) -> str:
    t = _s(getattr(ch, "title", ""))
    return t or f"{_w(project, 'chapter').capitalize()} {number}"


def _manuscripts(project: Any) -> List[Tuple[Optional[str], str, Any]]:
    from src.data import publishing_goal as pg
    return pg.manuscripts(project)


def parts(project: Any) -> List[Tuple[str, str]]:
    """(scope, label) for the package's picker: each manuscript as a whole
    ("Season 2: whole season"), then each of its chapters ("3. Ash Road")."""
    out: List[Tuple[str, str]] = []
    many = _w(project, "manuscript")
    whole_only = package_kind(project) in pp.KINDS          # Z.14: a paper, never its sections
    for scope, ms_name, ms in _manuscripts(project):
        if whole_only:
            out.append((store.scope_key(scope), ms_name))
            continue
        out.append((store.scope_key(scope), f"{ms_name}: whole {many}"))
        for i, ch in enumerate(getattr(ms, "chapters", None) or [], 1):
            out.append((store.chapter_scope(ch.id), f"{i}. {chapter_title(project, ch, i)}"))
    return out


def part(project: Any, scope: Optional[str]) -> Part:
    """What one scope stands for. A chapter that has gone (deleted) gives
    an empty part with its id, so its stored documents still show."""
    kind = package_kind(project) or VIDEO
    cid = store.chapter_of(scope)
    for ms_scope, ms_name, ms in _manuscripts(project):
        chapters = list(getattr(ms, "chapters", None) or [])
        if cid is None:
            if store.scope_key(ms_scope) != store.scope_key(scope):
                continue
            items = [(i, ch, chapter_text(project, ch)) for i, ch in enumerate(chapters, 1)]
            return Part(project, kind, scope, ms_scope, ms, None, 0, ms_name, ms_name, items)
        for i, ch in enumerate(chapters, 1):
            if ch.id == cid:
                return Part(project, kind, scope, ms_scope, ms, ch, i,
                            chapter_title(project, ch, i), ms_name,
                            [(i, ch, chapter_text(project, ch))])
    ms = getattr(project, "manuscript", None)
    show = _s(getattr(ms, "title", "")) or _s(getattr(project, "name", ""))
    return Part(project, kind, scope, None, ms, None, 0, show or "[Title]", show, [])


# ── Reading the script ──────────────────────────────────────────────────

def sections(project: Any, text: str) -> List[Tuple[int, str]]:
    """(seconds, heading) for each section of one script: the first always
    at 0, named "" when the script starts before any heading."""
    from src.data import runtime, script_marks as sm
    text = (text or "").replace("\r\n", "\n")
    heads = [m for m in sm.marks(project, text) if m.what == sm.HEADING]
    out: List[Tuple[int, str]] = []
    if not heads or runtime.spoken_words(project, text[:heads[0].start]) > 0:
        out.append((0, ""))
    for h in heads:
        # G.6: a break's length before the heading moves it on (none: as before)
        out.append((sm.seconds_at(project, text, h.start), h.body))
    return out


def seconds_of(project: Any, text: str) -> int:
    """How long one script runs: its spoken words at the pace, and (G.6)
    its breaks' lengths."""
    from src.data import script_marks as sm
    return sm.seconds_at(project, text)


def fmt(seconds: int) -> str:
    from src.data import script_marks as sm
    return sm.fmt_time(seconds)


def computed_timestamps(p: Part) -> List[Tuple[int, str]]:
    """(seconds, label): a video's or episode's sections, or, for a whole
    series or season, where each one starts played one after another."""
    if not p.whole:
        return [(s, h or "[Intro]") for s, h in sections(p.project, p.text)]
    out, at = [], 0
    for n, ch, text in p.items:
        out.append((at, f"{n}. {chapter_title(p.project, ch, n)}"))
        at += seconds_of(p.project, text)
    return out


def _stamp_lines(stamps: Sequence[Tuple[int, str]]) -> str:
    return "\n".join(f"{fmt(s)} {t}" for s, t in stamps)


def _timestamps_doc(p: Part) -> str:
    return _stamp_lines(computed_timestamps(p)) or \
        f"[No {_w(p.project, 'chapter', True)} yet: the times are read from each script's ## headings.]"


def _stored_or(p: Part, doc: str, made: str) -> str:
    """The writer's corrected text of ``doc`` (edited by hand), else ``made``."""
    entry = store.document(p.project, p.scope, doc)
    if store.is_edited(entry):
        return (entry.get("text") or "").strip()
    return made


def timestamps(p: Part) -> str:
    """A video's timestamps as the writer has them: corrected by hand in
    the Timestamps document, else worked out from the script."""
    return _stored_or(p, "video_timestamps", _stamp_lines(computed_timestamps(p)))


def _hook(p: Part):
    """F.6's scan of the opening (the hook, the promise, a call to action)
    for one video or episode; None for a whole or an empty script."""
    if p.whole or not p.text.strip():
        return None
    try:
        from src.ai import hook_retention
        return hook_retention.analyze(p.project, p.text, chapter_id=p.chapter.id)
    except Exception as e:
        print(f"[package] hook: {e}")
        return None


def _summary_of(ch: Any) -> str:
    return _sentence(getattr(getattr(ch, "planning", None), "description", ""))


def _sentence(text: Any) -> str:
    t = _s(text)
    if not t:
        return ""
    return t if t[-1] in ".!?…\"”’)" else t + "."


def _first_sentences(text: str, n: int = 2) -> str:
    found = re.findall(r"[^.!?…]+[.!?…]+[\"”’)]*", _s(text))
    return " ".join(x.strip() for x in found[:n]) or _s(text)[:200]


def spoken(p: Part) -> str:
    from src.data import script_marks as sm
    return sm.spoken_text(p.project, p.text)


def speakers(p: Part) -> List[Dict[str, Any]]:
    """Who speaks, in order of first line: {"label", "name", "lines",
    "first", "about"} (the character's full name and a line about them when
    the label is a character's)."""
    from src.data import runtime, script_marks as sm
    chars = list(getattr(p.project, "characters", None) or [])
    found: Dict[str, Dict[str, Any]] = {}
    at = 0
    for _n, _ch, text in p.items:
        text = (text or "").replace("\r\n", "\n")
        for m in sm.marks(p.project, text):
            if m.what != sm.SPEAKER:
                continue
            key = m.name.lower()
            if key not in found:
                who = next((c for c in chars if _s(c.name).lower() == key
                            or (_s(c.name).split() or [""])[0].lower() == key), None)
                found[key] = {"label": m.name, "name": _s(who.name) if who else m.name.title(),
                              "lines": 0,
                              "first": at + sm.seconds_at(p.project, text, m.start),
                              "about": _first_sentences(getattr(who, "personality", "") or
                                                        getattr(who, "backstory", ""), 1)
                              if who else "",
                              "character": who is not None}
            found[key]["lines"] += 1
        at += seconds_of(p.project, text)
    return list(found.values())


_STOP = set("""a an the and or but so to of in on at by for with from into onto over under
this that these those it its it's is are was were be been being he she they them his her
their our we you your i me my mine us not no yes do does did done have has had will would
can could should shall may might must just very really then than there here what when where
which who whom whose why how all any some each every more most much many such only own same
other into about after before again also back down even ever first last like make made
said says say says still well way into upon while because through though off out up one two
now know going get got gonna yeah okay right think thing things""".split())


def keywords(p: Part, limit: int = 8) -> List[str]:
    """Starting points for tags, read from the script: the names and places
    it says (capitalised inside a sentence), then its most used content
    words (four letters or more, said at least three times)."""
    text = spoken(p)
    names: Dict[str, int] = {}
    for m in re.finditer(r"(?<=[a-z,;:] )([A-Z][a-z’']+(?: [A-Z][a-z’']+)*)", text):
        w = m.group(1).replace("’", "'")
        if w.lower() not in _STOP:
            names[w] = names.get(w, 0) + 1
    counts: Dict[str, int] = {}
    for w in re.findall(r"[A-Za-z][A-Za-z’'-]{3,}", text):
        low = w.lower().replace("’", "'").strip("'-")
        if low in _STOP or len(low) < 4:
            continue
        counts[low] = counts.get(low, 0) + 1
    ranked = [w.lower() for w, _n in sorted(names.items(), key=lambda kv: (-kv[1], kv[0]))]
    ranked += [w for w, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if n > 2]
    return list(dict.fromkeys(ranked))[:limit]


def runtime_line(p: Part) -> str:
    """"about 12 min (target 18–25 min: 6 min short of your target)"."""
    from src.data import runtime
    words = len(p.text.split())
    timed = runtime.timed_words(p.project, p.text)
    pause = sum(runtime.break_seconds(p.project, t) for _n, _c, t in p.items)
    head = runtime.time_part(p.project, words, timed)
    if pause:                                    # G.6: "about 24 min + 2 min of breaks"
        from src.data import script_marks as sm
        head += f" + {sm.fmt_length(pause)} of breaks"
    t = runtime.target(p.project, runtime.MANUSCRIPT if p.whole else runtime.CHAPTER)
    if t:
        m = runtime.measure(p.project, words, timed) + pause / 60.0
        head += (f" (target {runtime.fmt_target(p.project, t)}: "
                 f"{runtime.beside(p.project, m, t)})")
    return head


# ── The documents without a model ───────────────────────────────────────

def _what(p: Part) -> str:
    """"video", "episode", "series", "season" in the project's words."""
    return _w(p.project, "manuscript" if p.whole else "chapter")


def _opening(p: Part) -> str:
    """The line the description or summary starts from: the opening up to
    its promise (F.6), else the chapter's summary, else the script's first
    lines."""
    if p.whole:
        return _sentence(getattr(p.project, "description", "")) or ""
    res = _hook(p)
    if res is not None and res.promise is not None:
        try:
            from src.ai import hook_retention as hr
            sents = hr.sentences(spoken(p))
            upto = next((i for i, x in enumerate(sents)
                         if " ".join(x.text.split())[:40] == res.promise.quote[:40]), None)
            if upto is not None:
                return " ".join(" ".join(x.text.split()) for x in sents[max(0, upto - 2):upto + 1])
        except Exception as e:
            print(f"[package] opening: {e}")
        return res.promise.quote
    return _summary_of(p.chapter) or (_first_sentences(spoken(p)) if spoken(p).strip() else "")


def titles(p: Part) -> str:
    opts: List[str] = []
    title = p.title if p.title and p.title != "[Title]" else ""
    if title:
        opts.append(title)
        if p.whole:
            opts.append(f"{title}: the full {_w(p.project, 'manuscript')}")
        elif p.kind == PODCAST:
            opts.append(f"{_what(p).capitalize()} {p.number}: {title}")
            if p.show and p.show != title:
                opts.append(f"{p.show}: {title}")
        else:
            if p.show and p.show != title:
                opts.append(f"{title} | {p.show} #{p.number}")
    res = _hook(p)
    if res is not None and res.hook is not None and res.hook.what == "question":
        q = res.hook.quote
        if len(q) <= 90:
            opts.append(q)
    opts = list(dict.fromkeys(o for o in opts if o))
    if not opts:
        opts.append(f"[A title for this {_what(p)}]")
    lines = [f"{i}. {o}" for i, o in enumerate(opts, 1)]
    lines.append(f"{len(opts) + 1}. [A title in your own words: the promise first, under "
                 f"{TITLE_CHARS} characters]")
    return "\n".join(lines)


def description(p: Part) -> str:
    paras = []
    lead = _opening(p)
    paras.append(lead or f"[What the viewer gets from this {_what(p)}, in one or two "
                         "sentences.]")
    if not p.whole:
        summ = _summary_of(p.chapter)
        if summ and summ not in lead:
            paras.append(summ)
        if p.show:
            paras.append(f"{_what(p).capitalize()} {p.number} of {p.show}.")
    else:
        lines = [f"{n}. {chapter_title(p.project, ch, n)}" + (f": {_summary_of(ch)}"
                                                            if _summary_of(ch) else "")
                 for n, ch, _t in p.items]
        if lines:
            paras.append(f"In this {_what(p)}:\n" + "\n".join(lines))
    stamps = timestamps(p)
    if stamps:
        paras.append(("Chapters" if not p.whole else _w(p.project, "chapter", True))
                     + "\n" + stamps)
    paras += _mentioned(p)                                     # G.18
    paras.append("[Links: where to find more, sources and credits.]")
    return "\n\n".join(paras)


def _mentioned(p: Part) -> List[str]:
    """G.18: "Mentioned", the earlier parts this one mentions, with their
    links (F.13), for one video or episode ([] for a whole series)."""
    if p.whole or p.chapter is None:
        return []
    try:
        from src.ai import callbacks
        block = callbacks.mentioned_block(p.project, p.ms_scope, p.chapter, p.text)
    except Exception as e:
        print(f"[package] mentioned: {e}")
        return []
    return [block] if block else []


def tags(p: Part) -> str:
    from src.data import publishing_goal as pg
    out: List[str] = []
    title = p.title if p.title and p.title != "[Title]" else ""
    if title:
        out.append(title.lower())
    if p.show and p.show != title:
        out.append(p.show.lower())
    _key, genre = pg.genre_of(p.project)
    if genre:
        out.append(genre.lower())
    from src.models import plot_reading; sp_ = plot_reading.plot_for(p.project, p.ms_scope)   # J.6: the part's own plot
    for t in (getattr(sp_, "theme_details", None) or []):
        if _s(getattr(t, "title", "")):
            out.append(_s(t.title).lower())
    for t in (getattr(sp_, "themes", None) or []):
        if _s(t):
            out.append(_s(t).lower())
    for _s_, h in (sections(p.project, p.text) if not p.whole else []):
        if h:
            out.append(h.lower())
    out += keywords(p)
    seen, kept, total = set(), [], 0
    for t in out:
        t = t.strip(" ,.#")
        if not t or t in seen:
            continue
        if total + len(t) + (2 if kept else 0) > TAG_CHARS:
            break
        seen.add(t)
        kept.append(t)
        total += len(t) + (2 if len(kept) > 1 else 0)
    if len(kept) < 3:
        kept.append("[more tags: the subject, the people, the place]")
    return ", ".join(kept)


def thumbnail(p: Part) -> str:
    opts: List[str] = []
    title = p.title if p.title and p.title != "[Title]" else ""
    if title and len(title.split()) <= 5:
        opts.append(title.upper())
    res = _hook(p)
    if res is not None and res.hook is not None:
        words = res.hook.quote.rstrip(".!…").split()
        short = " ".join(words[:5]).upper()
        if len(words) > 5:
            short += "…"
        elif res.hook.what == "question" and not short.endswith("?"):
            short += "?"
        opts.append(short)
    opts = list(dict.fromkeys(opts))
    lines = [f"{i}. {o}" for i, o in enumerate(opts, 1)]
    lines.append(f"{len(opts) + 1}. [Three to five words that make someone click: a question or "
                 "a promise, not the title again]")
    return "\n".join(lines)


def pinned(p: Part) -> str:
    lines = []
    res = _hook(p)
    if res is not None and res.cta is not None:
        lines.append(res.cta.quote)
    else:
        lines.append(f"Thanks for watching. [What you'd like viewers to do: answer a "
                     "question, watch the next one, subscribe.]")
    if res is not None and res.hook is not None and res.hook.what == "question":
        lines.append(f"What do you think: {res.hook.quote}")
    else:
        lines.append(f"[A question about this {_what(p)} for viewers to answer in the "
                     "comments.]")
    nxt = _next(p)
    if nxt:
        lines.append(f"Next: {nxt}.")
    return "\n\n".join(lines)


def _next(p: Part) -> str:
    """The next video's or episode's title, or ""."""
    if p.whole:
        return ""
    chapters = list(getattr(p.manuscript, "chapters", None) or [])
    if p.number < len(chapters):
        return f"“{chapter_title(p.project, chapters[p.number], p.number + 1)}”"
    return ""


def cues(p: Part) -> str:
    from src.data import script_marks as sm
    blocks = []
    for n, ch, text in p.items:
        title = chapter_title(p.project, ch, n)
        blocks.append(sm.cue_list_text(p.project, text, f"{n}. {title}" if p.whole else title))
    if not blocks:
        return f"[No {_w(p.project, 'chapter', True)} yet: the cues are listed from the script.]"
    return "\n\n".join(blocks)


def shots(p: Part) -> str:
    """G.3: the shot list (video) or the sound sheet (podcast): the cues
    grouped by kind, as a checklist with times; for a whole series or
    season, each one's in turn."""
    from src.data import script_columns as sc
    blocks = []
    for n, ch, text in p.items:
        title = chapter_title(p.project, ch, n)
        blocks.append(sc.shot_list_text(p.project, text, f"{n}. {title}" if p.whole else title))
    if not blocks:
        return (f"[No {_w(p.project, 'chapter', True)} yet: the list is made from the "
                "script's cues.]")
    return "\n\n\n".join(blocks)


def episode_title(p: Part) -> str:
    return titles(p)


def summary(p: Part) -> str:
    lead = _opening(p)
    body = [lead] if lead else []
    if not p.whole:
        summ = _summary_of(p.chapter)
        if summ and summ not in lead:
            body.append(summ)
    else:
        for n, ch, _t in p.items[:6]:
            if _summary_of(ch):
                body.append(f"{chapter_title(p.project, ch, n)}: {_summary_of(ch)}")
    if not body:
        body.append(f"[What this {_what(p)} is about and why someone should listen, in two or "
                    "three sentences.]")
    return " ".join(body) if not p.whole else "\n\n".join(body)


def _talk(p: Part) -> List[Any]:
    """G.6: each speaker's talk time over the part (one episode, or each
    episode of the season)."""
    from src.data import talk_time as tt
    return tt.talk(p.project, [t for _n, _c, t in p.items])


def _speaker_lines(p: Part, talk: bool = False) -> List[str]:
    """One line for each speaker; with ``talk`` (the Speakers document,
    G.6) their talk time and share too, and the lines no one is labelled
    for. The show notes, which are published, have no talk time."""
    out = []
    times = {t.label: t for t in _talk(p)} if talk else {}
    for s in speakers(p):
        line = f"- {s['name']}"
        if s["name"].lower() != s["label"].lower():
            line += f" ({s['label']})"
        line += f": {s['lines']} line{'s' if s['lines'] != 1 else ''}, first heard at " \
                f"{fmt(s['first'])}"
        said = times.get(s["label"].upper())
        if said is not None:
            line += f", speaks for {said.time} ({said.percent}% of the talk)"
        if s["about"]:
            line += f". {s['about']}"
        elif s["label"].lower() in ("host", "co-host", "guest", "narrator"):
            line += f". [The {s['label'].lower()}'s name, and a line about them]"
        out.append(line)
    if talk and out and times.get("") is not None:
        rest = times[""]
        out.append(f"- Not labelled: {rest.time} ({rest.percent}% of the talk)")
    return out


def speakers_doc(p: Part) -> str:
    lines = _speaker_lines(p, talk=True)
    head = f"Speakers in {p.title}" if p.title else "Speakers"
    if not lines:
        return (f"{head}\n\n[No speaker labels in the script yet. Start a line with a name "
                "and a colon (HOST: …), or use right-click ▸ More ▸ 🎬 Cue or speaker.]")
    from src.data import talk_time as tt
    note = tt.share_note(p.project, _talk(p), f"in this {_what(p)}")
    return head + "\n\n" + "\n".join(lines) + (f"\n\n{note}" if note else "") + \
        _say_as_lines(p) + "\n\n[For a guest: their role, and where listeners can find them.]"


def _say_as_lines(p: Part) -> str:
    """F.15 (F.9 (e)): how to say each real person's name, for the host,
    in the Speakers document only (a fact read from the project, never sent
    to a model and not in the show notes)."""
    from src.data import script_marks
    names = [(n, how) for n, how in script_marks.say_as(p.project) if " " in n] or \
        script_marks.say_as(p.project)
    if not names:
        return ""
    return "\n\nHow to say the names:\n" + "\n".join(f"- {n}: {how}" for n, how in names)


def _with_breaks(p: Part, stamps: List[Tuple[int, str]]) -> List[Tuple[int, str]]:
    """G.6: one episode's timestamps with its breaks among them, each at
    its time ("14:10 Ad break (1 min 30 s)"); a whole season's as they are."""
    if p.whole:
        return stamps
    from src.data import script_marks as sm
    found = [(c.seconds, c.label + (f": {c.what}" if c.what else "")
              + (f" ({sm.fmt_length(c.length)})" if c.length else ""))
             for c in sm.breaks(p.project, p.text)]
    if not found:
        return stamps
    return sorted(stamps + found, key=lambda x: x[0])


def show_notes(p: Part) -> str:
    paras = [summary(p) if not p.whole else
             (_opening(p) or f"[What this {_what(p)} is about, in two or three sentences.]")]
    stamps = _stamp_lines(_with_breaks(p, computed_timestamps(p)))   # corrected by hand there
    if stamps:
        paras.append(("In this episode" if not p.whole else
                      f"The {_w(p.project, 'chapter', True)}") + "\n" + stamps)
    sp_lines = _speaker_lines(p)
    if sp_lines:
        paras.append("Speakers\n" + "\n".join(sp_lines))
    paras += _mentioned(p)                                     # G.18
    paras.append("[Links and sources mentioned, and credits: music, editing, artwork.]")
    return "\n\n".join(paras)


def transcript(p: Part) -> str:
    from src.data import script_marks as sm
    blocks = []
    for n, ch, text in p.items:
        body = sm.transcript_text(p.project, text)
        if p.whole:
            blocks.append(f"{n}. {chapter_title(p.project, ch, n)}\n\n{body}".rstrip())
        else:
            blocks.append(body)
    if not any(b.strip() for b in blocks):
        return f"[The {_what(p)}'s script is empty: the transcript is read from it.]"
    return "\n\n\n".join(blocks)


def guest_sheet(p: Part) -> str:
    """G.7: the guest sheet, filled in from the guests' pages and the plan:
    the guests already on the sheet, else the people who speak in it."""
    from src.data import guest_sheet as gs
    names = gs.parse(store.text(p.project, p.scope, gs.DOCS.get(p.kind, ""))).names() \
        if p.project is not None and p.scope else []
    return gs.template(p.project, p.scope, names or None)


# For the recording, not for publishing: left out of "the whole package" (G.7).
NOT_PUBLISHED = frozenset({"video_guests", "podcast_guests"})


TEMPLATES = {
    "video_titles": titles, "video_description": description, "video_tags": tags,
    "video_timestamps": _timestamps_doc,
    "video_thumbnail": thumbnail, "video_pinned": pinned, "video_cues": cues,
    "podcast_title": episode_title, "podcast_summary": summary,
    "podcast_notes": show_notes, "podcast_speakers": speakers_doc,
    "podcast_transcript": transcript,
    "video_shots": shots, "podcast_sounds": shots,                          # G.3
    "video_guests": guest_sheet, "podcast_guests": guest_sheet,             # G.7
    **ap.TEMPLATES,                                                         # F.12
    **pp.TEMPLATES,                                                         # Z.14
}


def template(doc: str, project: Any, scope: Optional[str] = None) -> str:
    """One document filled in from the script and the plan. Never needs a
    model; never empty (gaps are [bracketed])."""
    return TEMPLATES[doc](part(project, scope))


def notes(doc: str, project: Any, scope: Optional[str] = None) -> str:
    """A line for the status: how long it runs, how the times were worked
    out, what a site needs. Information only."""
    if doc in ap.LABELS:                      # F.12: an article's
        return ap.notes(doc, project, scope)
    if doc in pp.LABELS:                      # Z.14: a paper's
        return pp.notes(doc, project, scope)
    p = part(project, scope)
    from src.data import runtime
    bits = [f"{p.title or _what(p).capitalize()}: {runtime_line(p)}"]
    if doc in NOT_PUBLISHED:                  # G.7
        from src.data import guest_sheet as gs
        bits.append(gs.notes(project, scope))
    if doc in ("video_timestamps", "video_description", "podcast_notes"):
        made = "the video is made" if p.kind == VIDEO else "it is recorded"
        bits.append(f"times worked out from the script at {runtime.pace(project)} words a "
                    f"minute; correct them by hand once {made}")
        stamps = computed_timestamps(p)
        if doc == "video_timestamps" and not p.whole:
            if len(stamps) < 3:
                bits.append("YouTube shows chapters from three timestamps, each 10 s or "
                            "longer: add ## headings to the script for more")
            elif any(b[0] - a[0] < 10 for a, b in zip(stamps, stamps[1:])):
                bits.append("two sections are under 10 s apart: YouTube needs 10 s or more")
        vids = _videos(p)
        if vids:
            bits.append(vids)
    if doc in ("video_titles", "podcast_title"):
        bits.append(f"a phone shows about {TITLE_CHARS} characters of a title")
    if doc == "video_tags":
        bits.append(f"{len(template(doc, project, scope))} of YouTube's {TAG_CHARS} characters")
    return "; ".join(bits) + "."


def _videos(p: Part) -> str:
    """"The video “trailer” in the Studio runs 12:41." for a chapter with a
    video whose length is known (F.10)."""
    if p.whole:
        return ""
    try:
        from src.video_studio import chapter_video
        cards = chapter_video.cards(p.project, p.chapter.id)
    except Exception:
        return ""
    out = []
    for c in cards:
        try:
            clip = c.favorite_clip()
            secs = int(round(float(getattr(clip, "duration_seconds", 0) or 0)))
        except Exception:
            secs = 0
        if secs:
            out.append(f"the video “{_s(getattr(c, 'title', '') or getattr(c, 'name', ''))}” "
                       f"in the Studio runs {fmt(secs)}")
    return "; ".join(out)


# ── With a model ─────────────────────────────────────────────────────────

SYSTEM = ("You help a creator prepare the words published with a {thing}. You write only "
          "from the facts and the script you are given: never invent guests, events, facts, "
          "links, sponsors, numbers or quotes. Where a fact is missing, keep the author's "
          "[bracketed] prompt as it is.")

ASK = {
    "video_titles": ("Write five title options for this {what}, one per line, numbered. Each "
                     "under 60 characters, the promise or the question first, in the author's "
                     "voice; no clickbait the video does not deliver; no emoji."),
    "video_description": ("Write the opening of the video's description: two short paragraphs "
                          "(60 to 120 words) saying what the viewer gets, in the author's "
                          "voice. Don't give away the ending. No timestamps, links or hashtags: "
                          "the app adds those."),
    "video_tags": ("Write 10 to 20 tags for this {what}, separated by commas, all in lower "
                   "case, most specific first, under 450 characters in all. Only subjects the "
                   "script is about."),
    "video_thumbnail": ("Write five options for the thumbnail's text, one per line, numbered: "
                        "three to five words each, a question or a promise that makes someone "
                        "click, not the title again."),
    "video_pinned": ("Write a pinned comment of 25 to 60 words from the author: thank the "
                     "viewer, ask one question about this {what} they can answer in the "
                     "comments, and point to the next one if it is named."),
    "podcast_title": ("Write five title options for this {what}, one per line, numbered. Each "
                      "under 60 characters, what the listener will get first, in the author's "
                      "voice."),
    "podcast_summary": ("Write the {what}'s summary for podcast apps: 40 to 90 words, what the "
                        "listener will get and why it matters, in the author's voice. Don't "
                        "give away the ending."),
    "podcast_notes": ("Write the opening of the show notes: one paragraph of 60 to 120 words "
                      "on what the {what} covers, then three to six short bullet points "
                      "('- ') of what is discussed, in order. No timestamps, speaker list or "
                      "links: the app adds those."),
}
MAX_TOKENS = {"video_titles": 250, "video_description": 400, "video_tags": 250,
              "video_thumbnail": 150, "video_pinned": 200, "podcast_title": 250,
              "podcast_summary": 300, "podcast_notes": 500}
MIN_WORDS = {"video_titles": 5, "video_tags": 5, "video_thumbnail": 4, "podcast_title": 5}


def build_prompt(doc: str, p: Part, filled: str, voice: str = "", memory: str = "",
                 compact: bool = False) -> str:
    thing = _what(p)
    script = spoken(p)
    limit = 3000 if compact else 12000
    if len(script) > limit:
        script = script[:limit].rsplit(" ", 1)[0] + " …"
    parts_ = [f"THE {thing.upper()}: “{p.title}”" + (f", {thing} {p.number} of {p.show}"
                                                     if not p.whole and p.show else "")
              + f". Runtime {runtime_line(p)}.",
              "THE FILLED-IN TEMPLATE (facts from the script and plan; [brackets] mark what "
              "the author hasn't filled in):\n" + filled[: (1500 if compact else 4000)]]
    if p.whole:
        lines = [f"- {n}. {chapter_title(p.project, ch, n)}" + (f": {_summary_of(ch)}"
                                                              if _summary_of(ch) else "")
                 for n, ch, _t in p.items]
        parts_.append(f"THE {_w(p.project, 'chapter', True).upper()}, in order:\n"
                      + "\n".join(lines)[: (1500 if compact else 5000)])
    if script.strip():
        parts_.append("THE SCRIPT, as it is heard (cues and labels left out):\n" + script)
    res = _hook(p)
    if res is not None and (res.hook or res.promise):
        bits = []
        if res.hook:
            bits.append(f"The hook ({fmt(res.hook.seconds)}): {res.hook.quote}")
        if res.promise:
            bits.append(f"The promise ({fmt(res.promise.seconds)}): {res.promise.quote}")
        parts_.append("THE OPENING:\n" + "\n".join(bits))
    if memory:
        parts_.append(memory[: (600 if compact else 2000)])
    if voice:
        parts_.append(voice[: (700 if compact else 2500)]
                      + "\n(Keep the author's word choice and mood.)")
    parts_.append(ASK[doc].format(what=thing) + "\nAnswer with the text only.")
    return "\n\n".join(parts_)


def _is_local(llm: Any) -> bool:
    from src.ai import submission_package as sp
    return sp._is_local(llm)


def draft(llm: Any, doc: str, project: Any, scope: Optional[str] = None) -> Dict[str, Any]:
    """A model draft of one document: {"text", "model", "fit"}. Raises when
    the model fails or replies with too little (the screen keeps what it
    had), and for a document read from the script (the model never writes
    those)."""
    if doc in ap.LABELS:                      # F.12: an article's standfirst
        return ap.draft(llm, doc, project, scope)
    if doc in pp.LABELS:                      # Z.14: a paper's abstract
        return pp.draft(llm, doc, project, scope)
    if not drafts_with_model(doc):
        raise RuntimeError(f"the {label(doc).lower()} is read from the script, not drafted")
    if doc in NOT_PUBLISHED:                  # G.7: questions for the guest sheet
        from src.ai import guest_questions
        entry = store.document(project, scope, doc)
        return guest_questions.draft(llm, project, scope, entry.get("text") or "",
                                     entry.get("generated") or "")
    from src.ai import submission_package as sp
    p = part(project, scope)
    filled = TEMPLATES[doc](p)
    voice, memory, fit_voice = "", "", None
    try:
        from src.ai.writer_voice import project_voice
        fit_voice = project_voice(project, scope=p.ms_scope)    # G.13: this manuscript's voice
        voice = fit_voice.to_prompt()
    except Exception as e:
        print(f"[package] voice: {e}")
    try:
        from src.ai import story_memory
        memory = story_memory.prompt_block(project, filled)
    except Exception:
        pass
    prompt = build_prompt(doc, p, filled, voice, memory, _is_local(llm))
    system = SYSTEM.format(thing="video" if p.kind == VIDEO else "podcast episode")
    reply = sp.generate(llm, prompt, MAX_TOKENS[doc], system=system)
    if len(reply.split()) < MIN_WORDS.get(doc, 15):
        raise RuntimeError("the model's draft was too short to use")
    # The facts are the app's, never the model's.
    if doc == "video_description":
        stamps = timestamps(p)
        tail = ([("Chapters" if not p.whole else _w(project, "chapter", True)) + "\n" + stamps]
                if stamps else [])
        reply = "\n\n".join([reply] + tail + _mentioned(p)
                              + ["[Links: where to find more, sources and credits.]"])
    elif doc == "podcast_notes":
        stamps = _stamp_lines(computed_timestamps(p))
        extra = []
        if stamps:
            extra.append(("In this episode" if not p.whole else
                          f"The {_w(project, 'chapter', True)}") + "\n" + stamps)
        sp_lines = _speaker_lines(p)
        if sp_lines:
            extra.append("Speakers\n" + "\n".join(sp_lines))
        reply = "\n\n".join([reply] + extra + _mentioned(p)
                              + ["[Links and sources mentioned, and credits: music, editing, "
                                 "artwork.]"])
    elif doc == "video_tags":
        reply = ", ".join(t.strip(" .#") for t in re.split(r"[,\n]", reply) if t.strip(" .#"))
        if len(reply) > TAG_CHARS:
            reply = reply[:TAG_CHARS].rsplit(",", 1)[0]
    fit = None
    if doc in ("video_description", "podcast_summary", "podcast_notes", "video_pinned") \
            and fit_voice is not None:
        try:
            fit = fit_voice.fit_score(reply)
        except Exception:
            fit = None
    from src.ai.format_voice import result_note                  # G.13: which voice
    return {"text": reply, "model": str(getattr(llm, "model", "") or "model"), "fit": fit,
            **result_note(fit_voice)}


# ── Export ───────────────────────────────────────────────────────────────

def export(project: Any, scope: Optional[str], texts: Dict[str, str], path: str,
           fmt_: str) -> bool:
    """Write the given documents (doc → text, in the kind's order) with the
    app's existing exporter. One document: no title page; the package: a
    title page with the video's or episode's title and the byline."""
    from src.ai import submission_package as sp
    from src.export.manuscript_exporter import ManuscriptExporter
    from src.models.project import Chapter, Manuscript
    p = part(project, scope)
    order = DOCS.get(p.kind, ()) + ("previously",)          # G.16: a whole season's recap
    kinds = [k for k in order if (texts.get(k) or "").strip()]
    if not kinds:
        return False
    chapters = [Chapter(id=k, number=i + 1, title=label(k), content=texts[k])
                for i, k in enumerate(kinds)]
    byline = sp.facts(project, p.ms_scope)["byline"]
    title = p.title if p.whole else (f"{p.show}: {p.title}" if p.show else p.title)
    ms = Manuscript(title=title or "[Title]", author=byline)
    return ManuscriptExporter(ms).export_document(path, fmt_, chapters,
                                                  title_page=len(kinds) > 1)
