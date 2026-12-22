"""Previously: a recap of the earlier books (piece G.16).

For the start of a sequel, or a series bible: what happened in the books
before this one (the books put in reading order, ``book_order``). One more
document in the package (Publish ▸ Publishing ▸ 📦 Submission package, or
a kind's own package for a whole season or series), offered only for a
manuscript that has earlier books, and kept with the package's drafts
(``submission_store``, the document ``"previously"``: its text, who made
it, and its earlier versions; nothing anywhere else).

* **Without a model** (Fill in from the story): each earlier book in order,
  then each of its chapters in order, with its summary: the chapter plan's
  description when the writer has written one, else the model's stored
  reverse outline of its scenes (``chapter_digest``, only one already made:
  no request), else the scenes 7.1 reads from the text
  (``reverse_outline``: the first words, the length, who speaks). A
  chapter with nothing yet says so. Every chapter is listed.
* **With the writer's model** (Draft in my voice; the package's model,
  ``word_suggest.get_llm``): one request for a page of prose in the voice
  of the manuscript it is for (G.13), from the summaries above, the stored
  outline and the story memory; told to invent nothing. The draft is
  marked as the model's and as a draft.

No Qt.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

HINT = ("[A chapter shown by its scenes has no summary yet: write one in its plan "
        "(Description) to say what happens.]")
DOC = "previously"
LABEL = "Previously"
from src.ai.prompt_standard import register as _register   # S.17: in the bank, where written

SYSTEM = _register("reading.recap", (
    "You write the \"previously\" recap at the start of the next book in a writer's "
    "series. You write only from the summaries and facts you are given: never invent "
    "events, characters, places or details, and never add a moral or a review."))
ASK = ("Write \"Previously\": a recap of the earlier book or books for a reader about to start "
       "the next one, about one page (300 to 450 words) of prose, past tense, in the author's "
       "voice. Tell what happened in order, the ending included, and where the main "
       "characters are left at the end. Use only what the summaries say. Answer with the "
       "recap only, no heading.")


def _s(x: Any) -> str:
    return " ".join(str(x or "").split()).strip()


def _sentence(text: str) -> str:
    t = _s(text)
    return t if not t or t[-1] in ".!?…\"”’)" else t + "."


def manuscript_scope(scope: Optional[str]) -> Optional[str]:
    """The manuscript a package scope stands for (None for one video's or
    episode's own scope, ``"chapter:<id>"``)."""
    from src.data import submission_store as store
    if store.chapter_of(scope) is not None:
        return None
    return None if scope in (None, "", store.MAIN) else scope


def earlier(project: Any, scope: Optional[str]) -> List[Optional[str]]:
    from src.data import book_order
    from src.data import submission_store as store
    if project is None or store.chapter_of(scope) is not None:
        return []
    try:
        return book_order.earlier(project, manuscript_scope(scope))
    except Exception:
        return []


def offered(project: Any, scope: Optional[str]) -> bool:
    """Previously is in the package's list for a manuscript with earlier
    books (none without an order)."""
    return bool(earlier(project, scope))


# ── Without a model ─────────────────────────────────────────────────────

def chapter_label(project: Any, scope: Optional[str], chapter: Any) -> str:
    """"Chapter 2 “The Pier”", in the chapter's own manuscript's word."""
    from src.models import project_kind as pk
    with pk.as_manuscript(project, scope):
        word = pk.word(project, "chapter", capital=True)
    number = getattr(chapter, "number", 0) or 0
    title = _s(getattr(chapter, "title", ""))
    head = f"{word} {number}" if number else word
    if title and title.lower() != head.lower():
        head += f" “{title}”"
    return head


def summary_of(project: Any, scope: Optional[str], chapter: Any, text: str,
               digest: Optional[Dict[str, Any]] = None) -> tuple:
    """(the chapter's summary, where it came from: "plan", "outline",
    "scenes" or "empty")."""
    desc = _s(getattr(getattr(chapter, "planning", None), "description", ""))
    if desc:
        return _sentence(desc), "plan"
    if digest:
        what = [_sentence(s.get("what", "")) for s in digest.get("scenes", []) or []
                if isinstance(s, dict) and _s(s.get("what"))]
        if what:
            return " ".join(what) + " (from the model's outline)", "outline"
    if not _s(text):
        return "[Nothing written yet.]", "empty"
    from src.ai import reverse_outline
    names = [c.name for c in getattr(project, "characters", None) or [] if c.name]
    scenes = reverse_outline.outline(text, names)
    if not scenes:
        return "[Nothing written yet.]", "empty"
    bits = [f"“{sc.opening}{'…' if len(sc.opening.split()) < sc.words else ''}” "
            f"({reverse_outline.describe(sc)})" for sc in scenes]
    n = len(scenes)
    return f"{n} scene{'s' if n != 1 else ''}: " + "; ".join(bits) + ".", "scenes"


def book_chapters(project: Any, scope: Optional[str]) -> List[tuple]:
    """[(chapter, label, summary, where it came from)] for one earlier
    book, in order."""
    from src.ai import adaptation, chapter_digest
    ms = project.get_manuscript_for(scope)
    chapters = list(getattr(ms, "chapters", None) or [])
    texts = {ch.id: adaptation.text_of(project, ch) for ch in chapters}
    try:
        digests = chapter_digest.Digests(project, scope, chapters, texts)
    except Exception:
        digests = None
    out = []
    for ch in chapters:
        d = digests.get(ch, texts[ch.id]) if digests is not None else None
        text, how = summary_of(project, scope, ch, texts[ch.id], d)
        out.append((ch, chapter_label(project, scope, ch), text, how))
    return out


def template(project: Any, scope: Optional[str]) -> str:
    """The recap without a model: every chapter of every earlier book, in
    order, with its summary."""
    from src.data import book_order
    books = earlier(project, scope)
    if not books:
        return (f"{LABEL}\n\n[Put the {book_order.word(project, manuscript_scope(scope), True)} "
                "in reading order (the tree's right-click on a manuscript ▸ Order in the "
                "series…) to recap the earlier ones.]")
    blocks = [LABEL]
    for s in books:
        blocks.append(book_order.label(project, s))
        rows = book_chapters(project, s)
        lines = [f"{label}: {summary}" for _ch, label, summary, _how in rows]
        from src.models import project_kind as pk
        with pk.as_manuscript(project, s):              # the earlier book's own words
            blocks.append("\n".join(lines) if lines else pk.say(project, "[No chapters yet.]"))
            if any(how == "scenes" for *_x, how in rows):
                blocks.append(pk.say(project, HINT))
    return "\n\n".join(blocks)


# ── With a model ─────────────────────────────────────────────────────────

#: X.2: the recap's text before X.10 kept the oldest books and cut the latest.
OLD_WAY = False
#: Said when the oldest books were shortened (X.10, item 9).
SHORTENED = ("To fit, the model was given the later chapters whole and the oldest ones "
             "shortened.")


def latest_kept(text: str, cap: int) -> str:
    """``text`` (oldest first) within ``cap`` characters: unchanged when it
    fits; else the oldest lines are shortened first (X.10: before, the
    latest were cut), so the book just before this one is kept whole."""
    if len(text) <= cap or OLD_WAY:
        return text[:cap]
    tail = text[-(cap - 2):]
    nl = tail.find("\n")
    if 0 <= nl < len(tail) // 3:
        tail = tail[nl + 1:]
    return "…\n" + tail


def build_prompt(project: Any, scope: Optional[str], filled: str, voice: str = "",
                 memory: str = "", outline: str = "", compact: bool = False) -> str:
    from src.ai.chat_short import say as _k        # X.13: the kind's words
    _kind = lambda t: _k(project, t, book="manuscript")   # noqa: E731
    parts = [_kind("THE EARLIER BOOKS, chapter by chapter (the author's summaries; [brackets] "
                   "mark what they haven't written down):") + "\n"
             + latest_kept(filled, 3000 if compact else 9000)]
    if outline:
        parts.append(_kind("THE MODEL'S EARLIER OUTLINE OF THOSE CHAPTERS (scenes, in order):") + "\n"
                     + latest_kept(outline, 1500 if compact else 6000))
    if memory:
        parts.append(memory[: (600 if compact else 2000)])
    if voice:
        parts.append(voice[: (700 if compact else 2500)]
                     + "\n(Keep the author's word choice and mood; the tense asked for below "
                       "comes first.)")
    parts.append(_kind(ASK))
    return "\n\n".join(parts)


def draft(llm: Any, project: Any, scope: Optional[str]) -> Dict[str, Any]:
    """The model's recap: {"text", "model", "fit", "voice"}. Raises when the
    model fails or replies with too little (the package keeps its text)."""
    from src.ai import chapter_digest
    from src.ai import submission_package as sp
    books = earlier(project, scope)
    if not books:
        raise RuntimeError("there are no earlier books to recap")
    filled = template(project, scope)
    outlines = []
    for s in books:
        try:
            text = chapter_digest.outline(chapter_digest.for_project(project, s))
        except Exception:
            text = ""
        if text:
            outlines.append(text)
    compact = sp._is_local(llm)
    voice_text, fit_voice = "", None
    try:
        from src.ai.writer_voice import project_voice
        fit_voice = project_voice(project, scope=manuscript_scope(scope))   # G.13
        voice_text = fit_voice.to_prompt()
    except Exception as e:
        print(f"[previously] voice: {e}")
    memory = ""
    try:
        from src.ai import story_memory
        memory = story_memory.prompt_block(project, filled)
    except Exception:
        pass
    prompt = build_prompt(project, scope, filled, voice_text, memory, "\n\n".join(outlines),
                          compact)
    shortened = not OLD_WAY and (len(filled) > (3000 if compact else 9000)
                                 or len("\n\n".join(outlines)) > (1500 if compact else 6000))
    from src.ai.chat_short import say as _kind      # X.13: the kind's words
    from src.ai import reading_kind as rk          # S.17: from the bank, the house rules once
    system = rk.system("reading.recap", SYSTEM, llm, project, rk.LETTER,
                       lambda t: _kind(project, t, book="manuscript"))
    reply = sp.generate(llm, prompt, 900, system=system)
    if len(reply.split()) < 30:
        raise RuntimeError("the model's recap was too short to use")
    fit = None
    if fit_voice is not None:
        try:
            fit = fit_voice.fit_score(reply)
        except Exception:
            fit = None
    from src.ai.format_voice import result_note
    note = result_note(fit_voice).get("voice", "")
    return {"text": f"{LABEL}\n\n{reply.strip()}", "model": str(getattr(llm, "model", "")
                                                                 or "model"),
            "fit": fit,
            "voice": ("A draft by the model, from your summaries: read it against the "
                      "books before you use it." + (f" {note}" if note else "")),
            **({"room": SHORTENED} if shortened else {})}
