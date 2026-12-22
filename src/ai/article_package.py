"""The article's own words (piece F.12): the standfirst, byline, date and
pull quotes of each part of an Editorial series or each Journalism
article, and of a whole series.

Shown where a Video series has its video package (F.11): Publish ▸
Publishing, the list's first entry, "📦 Article package", one document at a
time, for one part or a whole series (``media_package`` registers these
documents for the two kinds; the view is the same). Stored in
``<project>.submission.json`` (9.3's store): a part's under
``"chapters"`` (``submission_store.chapter_scope``), a series' beside its
other documents.

* **Headline:** the part's own title (F.0 §3, answered) until the writer
  writes variants of it (G.11): the **Headline** document, one variant a
  line, the one marked to use is what the export prints; the part's title
  is unchanged unless the writer says "Use as the title". While the writer
  hasn't changed it, it follows the title. Not one of ``DOCS`` (the view
  puts it first: ``title_variants_ui.docs``).
* **Standfirst** (a sentence or two under the headline): filled in from
  the part's summary (its plan), else a prompt (never the text's own first
  lines, which would be printed twice). With a model it
  can be drafted "in my voice" (one call, the app's configured model, as
  F.11's are). G.11: several standfirsts, one a paragraph, once the
  writer asks for another; the one marked to use is exported.
* **Byline:** "By " and the name the work goes out under (the pen name,
  else the writer's name, as Publisher Ready's). Follows the name until the
  writer changes it.
* **Date:** the day of the export until the writer sets one.
* **Pull quotes:** one per line, copied by the writer from the text; each
  is shown after the paragraph that holds it. Never drafted.
* **Corrections** (G.10): only for a part whose status is Published (or
  that has some already): date, what was wrong, what it says now
  (``src/data/corrections.py``). Not one of ``DOCS``: the package view
  adds it for such a part. Never drafted; the app never changes the text.

What is still a [bracketed] prompt is left out of an export. Nothing here
reads the sources list (the export is handed only what may leave the
computer; see ``src/data/article_sources.py``). No Qt.
"""

from __future__ import annotations

import re
import time
from typing import Any, Dict, Optional

KINDS = ("editorial_series", "journalism")
STANDFIRST, BYLINE, DATE, PULL = ("article_standfirst", "article_byline", "article_date",
                                  "article_pull_quotes")
DOCS = (STANDFIRST, BYLINE, DATE, PULL)
CORRECTIONS = "article_corrections"            # G.10: a published part's only
HEADLINE = "article_headline"                  # G.11: headline variants (not in DOCS)
PITCH = "article_pitch"                        # Z.8: a part's pitch (not in DOCS)
LABELS = {STANDFIRST: "Standfirst", BYLINE: "Byline", DATE: "Date", PULL: "Pull quotes",
          CORRECTIONS: "Corrections", HEADLINE: "Headline", PITCH: "Pitch"}
# Never drafted by a model; the byline and the date follow the project (and
# the calendar) while the writer hasn't changed them; the headline the title.
NOT_DRAFTED = frozenset({BYLINE, DATE, PULL, CORRECTIONS, HEADLINE})
FOLLOWS = frozenset({BYLINE, DATE, HEADLINE})
NAME = "Article package"
ABOUT = ("Standfirst, byline, date and pull quotes for each part and for a series; the "
         "headline is the part's title")
PULL_PROMPT = ("[Copy a sentence from the text onto each line: each becomes a pull quote, "
               "shown after the paragraph that holds it. Leave this as it is for none.]")
_PROMPT = re.compile(r"\[[^\[\]]*\](?!\()")


def applies(project: Any) -> bool:
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) in KINDS
    except Exception:
        return False


def today() -> str:
    """"28 November 2026"."""
    t = time.localtime()
    return f"{t.tm_mday} {time.strftime('%B', t)} {t.tm_year}"


# ── Filled in without a model ───────────────────────────────────────────

def _mp():
    from src.ai import media_package
    return media_package


def standfirst(p: Any) -> str:
    mp = _mp()
    if p.whole:
        lead = mp._sentence(getattr(p.project, "description", ""))
        return lead or (f"[A sentence or two about the whole {mp._what(p)}: what the reader "
                        "will learn and why it matters.]")
    lead = mp._summary_of(p.chapter)          # the plan's summary; never the text's own
    return lead or (f"[A sentence or two under the headline: what the reader will learn from "
                    f"this {mp._what(p)} and why it matters.]")


def byline_doc(p: Any) -> str:
    from src.ai import submission_package as sp
    name = sp.facts(p.project, p.ms_scope).get("byline") or \
        (sp.facts(p.project, None).get("byline") if p.ms_scope else "") or ""
    return f"By {name}" if name else "By [Your name]"


def date_doc(p: Any) -> str:
    return today()


def pull_doc(p: Any) -> str:
    return PULL_PROMPT


def corrections_doc(p: Any) -> str:
    """G.10: one correction to fill in, dated today."""
    from src.data import corrections
    return corrections.template(today())


def headline_doc(p: Any) -> str:
    """G.11: the part's title as the first variant, and a prompt for more."""
    mp = _mp()
    title = p.title if p.title and p.title != "[Title]" else ""
    lines = [f"1. {title}"] if title else []
    lines.append(f"{len(lines) + 1}. [Another headline, one a line: what the reader will learn, "
                 f"under 60 characters. ✓ Use this marks the one the export prints]")
    return "\n".join(lines)


def pitch_doc(p: Any) -> str:
    """Z.8: the pitch's five prompts (``article_drafts.pitch_doc``)."""
    from src.ai import article_drafts
    return article_drafts.pitch_doc(p)


TEMPLATES = {STANDFIRST: standfirst, BYLINE: byline_doc, DATE: date_doc, PULL: pull_doc,
             CORRECTIONS: corrections_doc, HEADLINE: headline_doc, PITCH: pitch_doc}


def notes(doc: str, project: Any, scope: Optional[str] = None) -> str:
    """The status line's first words: the headline, and what the document
    does in the export."""
    mp = _mp()
    p = mp.part(project, scope)
    what = mp._what(p)
    own = p.title if p.title and p.title != "[Title]" else ""
    chosen = headline(project, scope, own)
    if doc == HEADLINE:                               # G.11
        return (f"Headline: “{chosen or '…'}” is the one the export prints (✓); one headline a "
                f"line. The {what}'s title stays “{own or '…'}” unless you choose Use as the "
                "title.")
    if doc == PITCH:                                  # Z.8
        from src.ai import article_drafts
        return article_drafts.pitch_notes(project, scope)
    if chosen and chosen != own:
        head = f"Headline: “{chosen}” (chosen under Headline)"
    else:
        head = (f"Headline: “{p.title}” (its title: rename the {what} to change it)"
                if own else f"Headline: the title of the {what}")
    bits = [head]
    if doc == DATE:
        bits.append("until you change it, the article is dated the day you export it")
    elif doc == BYLINE:
        bits.append("it follows your pen name (Publishing tab) until you change it")
    elif doc == PULL:
        bits.append("each line is shown after the paragraph that holds it; a line not "
                    "found in the text goes between paragraphs")
    elif doc == STANDFIRST:
        bits.append("shown under the headline")
    elif doc == CORRECTIONS:                          # G.10
        return (f"{head}. One correction per paragraph: the date, then “What was wrong:” and "
                "“What it says now:”. Export ▸ Export Article prints them at the end, newest "
                "first, under Corrections. The app never changes the text itself: correct it "
                "in Write.")
    bits.append("what is still in [brackets] is left out of Export ▸ Export Article")
    return "; ".join(bits) + "."


# ── What the export uses ────────────────────────────────────────────────

def strip_prompts(text: str) -> str:
    """The text without its [bracketed] prompts (a Markdown link's
    [words](address) stays), and without lines left empty by them."""
    out = []
    for line in (text or "").splitlines():
        had = bool(_PROMPT.search(line))
        line = " ".join(_PROMPT.sub("", line).split())
        if line or not had:
            out.append(line)
    return "\n".join(out).strip()


def value(project: Any, scope: Optional[str], doc: str) -> str:
    """A document as the export writes it: the writer's or the model's text
    as stored; a byline or date the writer hasn't changed as it is today;
    nothing stored, the template. Prompts left out. Reading writes nothing."""
    from src.data import submission_store as store
    from src.data import title_variants as tv
    entry = store.document(project, scope, doc)
    text = entry.get("text") if isinstance(entry.get("text"), str) else ""
    mine = text.strip() and (store.is_edited(entry) or entry.get("source") in ("writer", "model"))
    if not mine:
        text = TEMPLATES[doc](_mp().part(project, scope)) if (doc in FOLLOWS or not text.strip()) \
            else text
    if tv.is_variant_doc(doc):                        # G.11: the one marked to use
        text = tv.chosen(doc, text, entry if mine or doc == STANDFIRST else None)
    text = strip_prompts(text)
    if doc == BYLINE and text.lower().rstrip(":") == "by":   # no name yet: no byline
        return ""
    return text


def headline(project: Any, scope: Optional[str], title: str = "") -> str:
    """G.11: the headline the export prints: the variant marked to use in
    the Headline document once the writer has written one, else ``title``
    (the part's title, as before)."""
    try:
        from src.data import submission_store as store
        entry = store.document(project, scope, HEADLINE)
        text = entry.get("text") if isinstance(entry.get("text"), str) else ""
        if not (text.strip() and (store.is_edited(entry) or
                                  entry.get("source") in ("writer", "model"))):
            return title
        return value(project, scope, HEADLINE) or title
    except Exception as e:
        print(f"[article] headline: {e}")
        return title


def pull_quotes(project: Any, scope: Optional[str]) -> list:
    """The pull quotes, one per line, their outer quotation marks taken off."""
    out = []
    for line in value(project, scope, PULL).splitlines():
        q = line.strip().lstrip("-•* ").strip().strip("\"“”'‘’").strip()
        if q:
            out.append(q)
    return out


# ── With a model ─────────────────────────────────────────────────────────

SYSTEM = ("You help a writer prepare an article for the web and newsletters. You write only "
          "from the text you are given: never invent facts, people, quotes, numbers or "
          "sources. Where a fact is missing, keep the author's [bracketed] prompt as it is.")
ASK = ("Write the standfirst for this {what}: one or two sentences (20 to 45 words) under the "
       "headline that say what the reader will learn and why it matters, in the author's "
       "voice. No quotes, no names the text does not give, no clickbait.\nAnswer with the "
       "text only.")
MAX_TOKENS = 160
MIN_WORDS = 8


def build_prompt(p: Any, filled: str, voice: str = "", memory: str = "",
                 compact: bool = False) -> str:
    mp = _mp()
    what = mp._what(p)
    body = p.text or ""
    limit = 3000 if compact else 12000
    if len(body) > limit:
        body = body[:limit].rsplit(" ", 1)[0] + " …"
    parts = [f"THE {what.upper()}: “{p.title}”" + (f", {what} {p.number} of {p.show}"
                                                    if not p.whole and p.show else "") + ".",
             "THE FILLED-IN TEMPLATE ([brackets] mark what the author hasn't filled in):\n"
             + filled[: (800 if compact else 2000)]]
    if p.whole:
        lines = [f"- {n}. {mp.chapter_title(p.project, ch, n)}"
                 + (f": {mp._summary_of(ch)}" if mp._summary_of(ch) else "")
                 for n, ch, _t in p.items]
        parts.append(f"THE {mp._w(p.project, 'chapter', True).upper()}, in order:\n"
                     + "\n".join(lines)[: (1500 if compact else 5000)])
    elif body.strip():
        parts.append("THE TEXT:\n" + body)
    if memory:
        parts.append(memory[: (600 if compact else 2000)])
    if voice:
        parts.append(voice[: (700 if compact else 2500)]
                     + "\n(Keep the author's word choice and mood.)")
    parts.append(ASK.format(what=what))
    return "\n\n".join(parts)


def draft(llm: Any, doc: str, project: Any, scope: Optional[str] = None) -> Dict[str, Any]:
    """A model draft of the standfirst: {"text", "model", "fit"}. Raises
    when the model fails or replies with too little, and for the byline,
    date and pull quotes (never drafted)."""
    if doc == PITCH:                                  # Z.8: three of its five parts
        from src.ai import article_drafts
        return article_drafts.draft_pitch(llm, project, scope)
    if doc != STANDFIRST:
        raise RuntimeError(f"the {LABELS.get(doc, doc).lower()} is not drafted by a model")
    from src.ai import submission_package as sp
    mp = _mp()
    p = mp.part(project, scope)
    filled = standfirst(p)
    voice, memory, fit_voice = "", "", None
    try:
        from src.ai.writer_voice import project_voice
        fit_voice = project_voice(project, scope=p.ms_scope)    # G.13: this manuscript's voice
        voice = fit_voice.to_prompt()
    except Exception as e:
        print(f"[article] voice: {e}")
    try:
        from src.ai import story_memory
        memory = story_memory.prompt_block(project, filled, chapter=p.chapter)   # Z.3: its form
    except Exception:
        pass
    prompt = build_prompt(p, filled, voice, memory, sp._is_local(llm))
    reply = sp.generate(llm, prompt, MAX_TOKENS, system=SYSTEM)
    reply = " ".join(reply.split())
    if len(reply.split()) < MIN_WORDS:
        raise RuntimeError("the model's draft was too short to use")
    fit = None
    if fit_voice is not None:
        try:
            fit = fit_voice.fit_score(reply)
        except Exception:
            fit = None
    from src.ai.format_voice import result_note                  # G.13: which voice
    return {"text": reply, "model": str(getattr(llm, "model", "") or "model"), "fit": fit,
            **result_note(fit_voice)}
