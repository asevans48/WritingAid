"""A voice for each format (piece G.13). No Qt.

The way a writer writes prose and the way they speak on a podcast differ,
so in a project whose manuscripts are of more than one kind (G.1) the
writer's voice is read **per kind of manuscript**, in three families:

* the **written voice**: from the Novel manuscripts;
* the **spoken voice**: from what is said in the Video series and Podcast
  scripts (headings, cues and speaker labels left out, F.15);
* the **article voice**: from the Editorial series and Journalism ones.

Every "in my voice" action (``writer_voice.project_voice``: Rephrase,
Suggestions, the Companion's fixes, the packages' Draft in my voice, the
Critique's voice) uses the voice of the family of the manuscript it works
on. A family with too little text yet (``WriterVoice.has_measurements``)
says so and falls back to the project's voice (the family of the project's
own kind), saying which it used.

**A speaker's voice.** For scripts with two or more speakers, the spoken
voice can be read from one speaker's lines (the host), so a guest's lines
do not colour it. Off to start; stored only when chosen, in
``<project>.kind.json`` under ``"voice_speaker"`` (the label as written in
capitals, ``"HOST"``), through ``runtime._update`` (safe write, a newer
app's file never written).

**A project with one voice is as before.** ``applies(project)`` is False
when every manuscript is of one family and no speaker is chosen: then
nothing here is used, and the measured voice, the model's reading, its
stored entry and its cache key are exactly what they were (tested).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.models import project_kind as pk

WRITTEN, SPOKEN, ARTICLE = "written", "spoken", "article"
ORDER = (WRITTEN, SPOKEN, ARTICLE)
_FAMILY = {"novel": WRITTEN, "video_series": SPOKEN, "podcast": SPOKEN,
           "editorial_series": ARTICLE, "journalism": ARTICLE,
           "academic": ARTICLE}             # Z.11: the article voice for now (Z (l))
NAMES = {WRITTEN: "written voice", SPOKEN: "spoken voice", ARTICLE: "article voice"}
SHORT = {WRITTEN: "Written", SPOKEN: "Spoken", ARTICLE: "Article"}
_DONE = {WRITTEN: "written", SPOKEN: "said", ARTICLE: "written"}
SPEAKER_KEY = "voice_speaker"
MIN_WORDS = 1500                       # as ``writer_voice.manuscript_sample``


# ── Which voices a project has ─────────────────────────────────────────

def family_of(kind: Optional[str]) -> str:
    return _FAMILY.get(kind or "", WRITTEN)


def family_at(project: Any, scope: Any) -> str:
    """The family of one manuscript (``None``: the main one)."""
    try:
        return family_of(pk.kind_of(project, scope))
    except Exception:
        return WRITTEN


def _manuscripts(project: Any) -> List[Tuple[Optional[str], Any]]:
    if project is None:
        return []
    try:
        return list(project.iter_manuscripts())
    except Exception:
        ms = getattr(project, "manuscript", None)
        return [(None, ms)] if ms is not None else []


def families(project: Any) -> Dict[str, List[Optional[str]]]:
    """family → the manuscripts (scopes) of it, in the project's order."""
    out: Dict[str, List[Optional[str]]] = {}
    for scope, _ms in _manuscripts(project):
        out.setdefault(family_at(project, scope), []).append(scope)
    return {f: out[f] for f in ORDER if f in out}


def several(project: Any) -> bool:
    """The project's manuscripts are of more than one family."""
    try:
        return project is not None and bool(pk.manuscript_kinds(project)) \
            and len(families(project)) > 1
    except Exception:
        return False


def project_family(project: Any) -> str:
    return family_of(pk.kind_of(project, pk.PROJECT))


def scope_of(project: Any, chapter: Any = None, scope: Any = pk.ACTIVE) -> Optional[str]:
    """The manuscript an action works on: the chapter's, else ``scope``,
    else the one open in Write."""
    cid = getattr(chapter, "id", None)
    if cid and project is not None and hasattr(project, "find_chapter_with_scope"):
        try:
            found, ch = project.find_chapter_with_scope(cid)
            if ch is not None:
                return found
        except Exception:
            pass
    if scope is pk.ACTIVE:
        return pk.open_manuscript(project) if project is not None else None
    if isinstance(scope, str) and project is not None:
        try:
            from src.data import submission_store as store
            cid = store.chapter_of(scope)       # a package's part ("chapter:<id>")
            if cid:
                found, ch = project.find_chapter_with_scope(cid)
                return found if ch is not None else None
        except Exception:
            pass
    return scope or None


# ── A speaker's voice ──────────────────────────────────────────────────

def speaker(project: Any) -> Optional[str]:
    """The speaker the spoken voice is read for (``"HOST"``), or None
    (every speaker; the start)."""
    if project is None or not pk.can_have_own(project):
        return None
    try:
        from src.data import runtime
        v = runtime.load(project).get(SPEAKER_KEY)
    except Exception:
        return None
    return v.strip().upper() if isinstance(v, str) and v.strip() else None


def set_speaker(project: Any, label: Optional[str]) -> bool:
    """Read the spoken voice for ``label`` only (None: every speaker,
    which removes the key). False when it could not be saved."""
    if not pk.can_have_own(project):
        return False
    from src.data import runtime
    label = (label or "").strip().upper() or None

    def change(data):
        if label is None:
            data.pop(SPEAKER_KEY, None)
        else:
            data[SPEAKER_KEY] = label
    runtime._update(project, change)
    return speaker(project) == label


def _spoken_chapters(project: Any) -> List[Any]:
    fam = families(project)
    scopes = fam.get(SPOKEN, [])
    out = []
    for scope, ms in _manuscripts(project):
        if scope in scopes:
            out += [ch for ch in getattr(ms, "chapters", None) or []
                    if (getattr(ch, "content", "") or "").strip()]
    return out


def speakers(project: Any) -> List[str]:
    """The speakers in the project's scripts (labels in capitals), most
    lines first; [] when there are no scripts."""
    from src.data import script_marks as sm
    counts: Dict[str, int] = {}
    try:
        rx = sm.speaker_re(project)
        for ch in _spoken_chapters(project):
            for m in rx.finditer(ch.content or ""):
                name = m.group(2).upper()
                counts[name] = counts.get(name, 0) + 1
    except Exception:
        return []
    return sorted(counts, key=lambda n: (-counts[n], n))


def offered(project: Any) -> bool:
    """A speaker's voice is offered: the scripts have two or more speakers."""
    return len(speakers(project)) >= 2


def speaker_lines(project: Any, text: str, label: str) -> str:
    """Only what ``label`` says: each line that starts with its label, and
    the unlabelled lines that follow one (the same speaker going on)."""
    from src.data import script_marks as sm
    rx = sm.speaker_re(project)
    out, current = [], None
    label = (label or "").upper()
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        m = rx.match(line)
        if m is not None:
            current = m.group(2).upper()
        elif sm.HEADING_RE.match(line):
            out.append(line)                   # kept for the shape; left out as unspoken
            continue
        if current == label:
            out.append(line)
    return "\n".join(out)


# ── What is measured ───────────────────────────────────────────────────

def applies(project: Any) -> bool:
    """More than one voice, or a speaker chosen. False for a one-kind
    project as it was before this piece (then nothing here is used)."""
    return several(project) or (speaker(project) is not None and bool(_spoken_chapters(project)))


def said(project: Any, text: str, family: str, who: Optional[str] = None) -> str:
    """What a family's voice is read from: for a script, what is said (by
    ``who`` only, when given); other text as it is."""
    if family != SPOKEN or not text:
        return text
    from src.data import script_marks as sm
    if who:
        text = speaker_lines(project, text, who)
    return sm.spoken_text(project, text)


def reading_text(project: Any, scope: Optional[str], text: str) -> str:
    """The text a model's reading of a manuscript's voice samples
    (``voice_profile.voice_sample``): unchanged unless ``applies``."""
    if not text or not applies(project):
        return text
    fam = family_at(project, scope)
    return said(project, text, fam, speaker(project) if fam == SPOKEN else None)


def family_chapters(project: Any, family: str) -> List[Tuple[Optional[str], Any]]:
    scopes = families(project).get(family, [])
    return [(scope, ch) for scope, ms in _manuscripts(project) if scope in scopes
            for ch in getattr(ms, "chapters", None) or []]


def sample(project: Any, family: str, chapter: Any = None, chapter_text: str = "",
           who: Optional[str] = None, at: Optional[str] = None,
           min_words: int = MIN_WORDS) -> Tuple[str, List[Optional[str]]]:
    """(text, manuscripts read) for one family, as
    ``writer_voice.manuscript_sample`` does for the project: the chapter
    first, topped up from the family's other chapters only."""
    first = chapter_text or getattr(chapter, "content", "") or ""
    parts = [said(project, first, family, who)] if first else []
    used: List[Optional[str]] = [at] if first else []
    words = len(parts[0].split()) if parts else 0
    current = getattr(chapter, "id", None)
    if words < min_words:
        for scope, ch in family_chapters(project, family):
            content = getattr(ch, "content", "") or ""
            if getattr(ch, "id", None) == current or not content.strip():
                continue
            content = said(project, content, family, who)
            if not content.strip():
                continue
            parts.append(content)
            if scope not in used:
                used.append(scope)
            words += len(content.split())
            if words >= min_words * 3:
                break
    return "\n\n".join(p for p in parts if p), used


def _targets(project: Any) -> Dict[str, str]:
    pp = getattr(project, "prose_profile", None) if project is not None else None
    if pp is None:
        return {}
    return {"Voice": getattr(pp, "voice", ""), "Style": getattr(pp, "style", ""),
            "Tone": getattr(pp, "tone", ""), "Notes": getattr(pp, "notes", "")}


def _names(project: Any, scopes: List[Optional[str]]) -> str:
    names = []
    for s in scopes:
        try:
            names.append(f"“{project.scope_label(s)}”")
        except Exception:
            continue
    if len(names) > 1:
        return ", ".join(names[:-1]) + " and " + names[-1]
    return names[0] if names else ""


def voice_for(project: Any, chapter: Any = None, chapter_text: str = "",
              selection: str = "", scope: Any = pk.ACTIVE, family: Optional[str] = None):
    """The writer's voice for the manuscript an action works on (or for
    ``family``), with ``voice_name`` (which voice) and ``voice_note`` (said
    when it fell back) set, and the model's stored reading attached."""
    from src.ai.writer_voice import analyze_writer_voice
    from src.ai import voice_profile
    at = scope_of(project, chapter, scope)
    fam = family or family_at(project, at)
    if family is not None and family_at(project, at) != family:
        at = (families(project).get(family) or [None])[0]
        chapter, chapter_text = None, ""
    who = speaker(project) if fam == SPOKEN else None
    targets = _targets(project)
    text, used = sample(project, fam, chapter, chapter_text, who, at)
    voice = analyze_writer_voice(text, selection=selection, stated_targets=targets)
    name, note, reading_from = NAMES[fam], "", [at]
    if who:
        if voice.has_measurements:
            name = f"spoken voice ({who.title()})"
        else:
            words = len(text.split())
            text, used = sample(project, fam, chapter, chapter_text, None, at)
            voice = analyze_writer_voice(text, selection=selection, stated_targets=targets)
            note = (f"Too little said by {who.title()} yet ({words:,} words), so every "
                    "speaker's lines are read.")
    if not voice.has_measurements and several(project):
        base = project_family(project)
        if base != fam:
            words = len(text.split())
            fb_text, fb_used = sample(project, base)
            fallback = analyze_writer_voice(fb_text, selection=selection, stated_targets=targets)
            if fallback.has_measurements:
                note = (f"Too little {_DONE[fam]} in your {NAMES[fam]} yet ({words:,} words), "
                        f"so your {NAMES[base]} (the project's) is used.")
                voice, name, used = fallback, NAMES[base], fb_used
                reading_from = families(project).get(base, [])
    for s in reading_from:                     # the model's stored reading, if any
        voice = voice_profile.attach_cached(voice, project, s)
        if voice.has_ai_reading:
            break
    voice.voice_name = name
    voice.voice_note = note
    voice.voice_from = list(used)
    return voice


# ── What the writer is told ────────────────────────────────────────────

def note(voice: Any) -> str:
    """One line saying which voice an action used ("" for a project with
    one voice, which is told nothing new)."""
    name = getattr(voice, "voice_name", "") or ""
    if not name:
        return ""
    return getattr(voice, "voice_note", "") or f"In your {name}."


def result_note(voice: Any) -> Dict[str, str]:
    """``{"voice": note}`` for a draft's result, or {} (a project with one
    voice: the result is as before)."""
    n = note(voice)
    return {"voice": n} if n else {}


def summary(project: Any, family: str) -> str:
    """What the Prose Profile's Voice row says about one family's voice."""
    voice = voice_for(project, family=family)
    scopes = families(project).get(family, [])
    lines = []
    if several(project):
        lines.append(f"Used for {_names(project, scopes)}.")
    if getattr(voice, "voice_note", ""):
        lines.append(voice.voice_note)
    if voice.has_measurements:
        low, high = voice.sentence_range()
        bits = [f"sentences of about {voice.avg_sentence_len:.0f} words (most {low}–{high})"]
        if voice.person or voice.tense:
            bits.append(f"{voice.person or 'mixed'} person, {voice.tense or 'mixed'} tense")
        bits.append(f"{voice.contractions_per_100_words:.1f} contractions per 100 words")
        done = "said" if voice.voice_name.startswith("spoken") else "written"
        lines.append(f"Read from {voice.word_count:,} words {done}: " + "; ".join(bits) + ".")
        if voice.has_ai_reading:
            lines.append("The model's reading: "
                         + " ".join(x for x in (voice.ai_voice, voice.ai_style) if x))
    else:
        lines.append(f"Too little {_DONE[family]} yet to read this voice "
                     "(about 60 words in five sentences are needed).")
    return " ".join(lines)

