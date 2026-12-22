"""Headlines suggested, and a pitch (piece Z.8; articles_and_papers.md,
*Journalism*).

Two of the most formulaic things a journalist writes, both in the Article
package (``article_package``), where the standfirst is already drafted:

* **Suggest headlines** (:func:`suggest`): one request with the article's
  first 115 words (``title_variants.OPENING_WORDS``), the standfirst if the
  writer has one, and the form's sentence (Z.3); five headlines asked for,
  one to a line, each within the headline's limit. :func:`add_under` puts
  them **under the writer's own lines**, which stay word for word and in
  order. Each is then measured as any variant is, and
  :func:`not_in_article` lists a figure, date, name or quotation in a
  headline that the article does not hold (Z.4's check, no model).
* **Pitch** (:data:`PITCH`, "Pitch"): a part's short letter offering the
  story to an editor. Its template (:func:`pitch_doc`) has five prompts in
  square brackets: the story in a sentence; why now; what I have; why me;
  the length and when it can be filed. With no model the first two are
  filled from the writer's own standfirst and Nut graf card where there are
  any, and the length from the part's form; **Draft** with a model
  (:func:`draft_pitch`) words the first two from the headline, the
  standfirst and the Nut graf card, and fills the length, leaving "what I
  have" and "why me" for the writer. 150 words at most.

Both use the model the standfirst uses (``word_suggest.get_llm``, the
package's drafting model); no new setting. Neither request is given
anything from the sources file. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence

from src.ai import prompt_standard

PITCH = "article_pitch"
PITCH_LABEL = "Pitch"
HEADLINES = 5
PITCH_MOST = 150
HEADLINE_TOKENS = 220
PITCH_TOKENS = 260

STORY_PROMPT = "[The story in a sentence: what happened, or what you will show]"
WHY_NOW_PROMPT = "[Why now: what makes it news this week]"
HAVE_PROMPT = ("[What I have: who has spoken to you, on the record, and what documents you "
               "have. Only you can fill this in]")
WHY_ME_PROMPT = "[Why me: why you are the one to write it]"
WHEN_PROMPT = "[when you can file it]"

HEADLINE_JOB = "article.headlines"
HEADLINE_SYSTEM = prompt_standard.register(HEADLINE_JOB, (
    "You suggest headlines for a writer's article. You write only from the words you are "
    "given: no fact, name, figure or quotation that is not in them.\n"
    f"Each headline says what the reader will learn, plainly, in under {{limit}} characters; "
    "no clickbait, no question unless the article asks it."))
HEADLINE_FORMAT = (f"Write {HEADLINES} headlines, one to a line, and nothing else: no numbers, "
                   "no quotation marks, no notes.")

PITCH_JOB = "article.pitch"
PITCH_SYSTEM = prompt_standard.register(PITCH_JOB, (
    "You help a writer pitch an article to an editor. You write only from the words you are "
    "given: no fact, name, figure, quotation or source that is not in them.\n"
    "Write two things: the story in one sentence, and why it matters now, in one or two "
    "sentences. Plain and direct, in the writer's own terms."))
PITCH_FORMAT = ("Answer in these two lines and nothing else:\n"
                "STORY: <the story in one sentence>\n"
                "WHY NOW: <why it matters now, in one or two sentences>")

_NUMBERING = re.compile(r"^\s*(?:\d{1,2}[.):]|[-•*✓★])\s*")


def _private_out(project: Any, text: str) -> str:
    """``text`` with the project's private values taken out (``privacy``),
    as the other readers' requests are: an off-the-record name typed into
    the article never reaches the model."""
    try:
        from src.ai import privacy
        private = privacy.terms(project) if project is not None else []
        return privacy.redact(text, private) if private else text
    except Exception:                                       # noqa: BLE001
        return text


# ── Headlines ─────────────────────────────────────────────────────────

def headline_limit() -> int:
    from src.data import title_variants as tv
    return tv.LIMITS[tv.HEADLINE][1]


def _opening(text: str) -> str:
    from src.data import title_variants as tv
    words = (text or "").split()
    return " ".join(words[:tv.OPENING_WORDS]) + (" …" if len(words) > tv.OPENING_WORDS else "")


def _standfirst(project: Any, scope: Optional[str]) -> str:
    """The writer's standfirst (the one marked to use), "" when it is still
    the template's prompt."""
    from src.ai import article_package as ap
    from src.data import submission_store as store
    entry = store.document(project, scope, ap.STANDFIRST)
    text = entry.get("text") if isinstance(entry.get("text"), str) else ""
    if not text.strip():
        return ""
    return ap.value(project, scope, ap.STANDFIRST)


def headline_prompt(project: Any, scope: Optional[str]) -> str:
    """The request: the article's opening, the standfirst, the form's
    sentence, the format last. Only the part's own words."""
    from src.ai import media_package as mp
    from src.data import part_forms
    p = mp.part(project, scope)
    what = mp._what(p)
    parts = []
    says = part_forms.says(project, p.chapter) if p.chapter is not None else ""
    if says:
        parts.append(says)
    parts.append(f"THE {what.upper()}'S OPENING:\n{_opening(p.text)}")
    stand = _standfirst(project, scope)
    if stand:
        parts.append(f"ITS STANDFIRST:\n{stand}")
    parts.append(HEADLINE_FORMAT)
    return "\n\n".join(parts)


def headline_system(llm: Any, project: Any) -> str:
    text = prompt_standard.system(HEADLINE_JOB, llm, "lines", "rules_headlines", project)
    return text.replace("{limit}", str(headline_limit()))


def parse_headlines(reply: str, most: int = HEADLINES) -> List[str]:
    """The reply's headlines, one a line, numbering, bullets and outer
    quotation marks taken off; a line that is a note ("Here are…") is not
    one. At most ``most``; none twice."""
    out: List[str] = []
    for line in (reply or "").splitlines():
        line = _NUMBERING.sub("", line.strip()).strip().strip('"“”*').strip()
        if not line or line.endswith(":") or line.lower().startswith(("here are", "headline")):
            continue
        if line not in out:
            out.append(line)
        if len(out) >= most:
            break
    return out


def suggest(llm: Any, project: Any, scope: Optional[str]) -> Dict[str, Any]:
    """{"headlines", "model"}: the model's suggestions. Raises when there is
    no model or the reply holds none (nothing is added then)."""
    if llm is None:
        raise RuntimeError(NO_MODEL)
    from src.ai import submission_package as sp
    prompt = _private_out(project, headline_prompt(project, scope))
    reply = sp.generate(llm, prompt, HEADLINE_TOKENS, system=headline_system(llm, project))
    got = parse_headlines(reply)
    if not got:
        raise RuntimeError("the model gave no headlines")
    return {"headlines": got, "model": str(getattr(llm, "model", "") or "model")}


def add_under(text: str, headlines: Sequence[str]) -> str:
    """``text`` with ``headlines`` after the writer's own lines (which stay
    word for word and in order); one already there is not added again."""
    from src.data import title_variants as tv
    have = {" ".join(v.split()).lower() for v in tv.variants(tv.HEADLINE, text)}
    new = [h for h in headlines if " ".join(h.split()).lower() not in have]
    if not new:
        return text
    base = (text or "").rstrip("\n")
    return (base + "\n" if base else "") + "\n".join(new)


def not_in_article(headline: str, article: str) -> List[Any]:
    """Z.4's check: what a headline states that the article does not hold."""
    if not (headline or "").strip() or not (article or "").strip():
        return []
    from src.utils import not_in_reporting as nir
    try:
        return nir.missing(headline, article)
    except Exception as e:                                  # noqa: BLE001
        print(f"[article drafts] {e}")
        return []


def not_in_line(headline: str, article: str) -> str:
    """"Not in the article: “$4m” (a figure)" ("" when nothing)."""
    from src.ai import reporting_check as rc
    rows = not_in_article(headline, article)
    if not rows:
        return ""
    return "Not in the article: " + ", ".join(
        f"“{w}” ({what})" for w, what, _t in (rc.row(m) for m in rows))


NO_MODEL = ("Suggest needs a model: choose one for Writing (the Rephrase task) in Settings ▸ "
            "Task Routing, the model the standfirst is drafted with.")


# ── The pitch ─────────────────────────────────────────────────────────

def offered(p: Any) -> bool:
    """A part (never a whole series) of an article's package."""
    return p is not None and not p.whole and p.chapter is not None


def nut_graf(chapter: Any) -> str:
    """The part's Nut graf card's text ("" when it has none)."""
    if chapter is None:
        return ""
    try:
        from src.utils import form_measures as fm
        return (fm.cards(chapter).get("nut graf") or "").strip()
    except Exception:                                       # noqa: BLE001
        return ""


def length_line(project: Any, chapter: Any) -> str:
    """"About 600 words, a News story, [when you can file it]."."""
    from src.data import part_forms
    form = part_forms.form_of(project, chapter) if chapter is not None else None
    target = part_forms.target_for(project, chapter) if chapter is not None else None
    words = len((getattr(chapter, "content", "") or "").split())
    if target:
        low, high = target
        about = f"{low:,} to {high:,} words"
    elif words:
        about = f"about {words:,} words"
    else:
        about = "[how long]"
    kind = f", a {form.label.lower()}" if form is not None else ""
    return f"Length and filing: {about}{kind}; I can file it {WHEN_PROMPT}."


def _pitch(headline: str, story: str, why_now: str, length: str) -> str:
    lines = [f"Pitch: {headline}" if headline else "Pitch: [the headline]", "",
             story or STORY_PROMPT, "", why_now or WHY_NOW_PROMPT, "",
             HAVE_PROMPT, "", WHY_ME_PROMPT, "", length]
    return "\n".join(lines)


def _headline(p: Any) -> str:
    from src.ai import article_package as ap
    own = p.title if p.title and p.title != "[Title]" else ""
    return ap.headline(p.project, p.scope, own)


def pitch_doc(p: Any) -> str:
    """The template, with no model: the five prompts, the first two filled
    from the writer's own standfirst and Nut graf card where there are any,
    the length from the part's form."""
    if not offered(p):
        return (f"[A pitch is written for one {_what(p)}: choose one above.]")
    stand = _standfirst(p.project, p.scope)
    return _pitch(_headline(p), stand, nut_graf(p.chapter), length_line(p.project, p.chapter))


def _what(p: Any) -> str:
    from src.ai import media_package as mp
    return mp._what(p)


def pitch_prompt(p: Any) -> str:
    """The request: the headline, the standfirst, the Nut graf card, the
    form's label; the format last. Nothing from the sources file."""
    from src.data import part_forms
    parts = []
    form = part_forms.form_of(p.project, p.chapter) if p.chapter is not None else None
    if form is not None:
        parts.append(f"THE FORM: {form.label}.")
    parts.append(f"THE HEADLINE: {_headline(p) or '(none yet)'}")
    stand = _standfirst(p.project, p.scope)
    if stand:
        parts.append(f"THE STANDFIRST: {stand}")
    nut = nut_graf(p.chapter)
    if nut:
        parts.append(f"THE NUT GRAF (why it matters, in the writer's notes): {nut}")
    if not stand and not nut:
        parts.append(f"THE OPENING:\n{_opening(p.text)}")
    parts.append(PITCH_FORMAT)
    return "\n\n".join(parts)


_STORY = re.compile(r"^\s*\**STORY\**\s*[:：]\s*(.+)$", re.I | re.M)
_WHY = re.compile(r"^\s*\**WHY\s+NOW\**\s*[:：]\s*(.+)$", re.I | re.M)


def _clip(text: str, words: int) -> str:
    ws = (text or "").split()
    return " ".join(ws[:words]) + ("…" if len(ws) > words else "")


def draft_pitch(llm: Any, project: Any, scope: Optional[str]) -> Dict[str, Any]:
    """{"text", "model", "fit", "room"}: the pitch with its first two parts
    worded by the model; "what I have" and "why me" left as prompts. Raises
    when there is no model, for a whole series, or when the reply cannot be
    read (the document is unchanged then)."""
    from src.ai import media_package as mp
    from src.ai import submission_package as sp
    if llm is None:
        raise RuntimeError("drafting needs a model")
    p = mp.part(project, scope)
    if not offered(p):
        raise RuntimeError(f"a pitch is written for one {mp._what(p)}")
    prompt = _private_out(project, pitch_prompt(p))
    system = prompt_standard.system(PITCH_JOB, llm, "lines", "rules_pitch", project)
    reply = sp.generate(llm, prompt, PITCH_TOKENS, system=system)
    story, why = _STORY.search(reply or ""), _WHY.search(reply or "")
    if story is None or why is None:
        raise RuntimeError("the model's reply could not be read")
    length = length_line(project, p.chapter)
    fixed = len(_pitch(_headline(p), "", "", length).split()) - \
        len(STORY_PROMPT.split()) - len(WHY_NOW_PROMPT.split())
    room = max(30, PITCH_MOST - fixed)
    s_text = _clip(" ".join(story.group(1).split()), max(15, room // 3))
    w_text = _clip(" ".join(why.group(1).split()), max(15, room - len(s_text.split())))
    text = _pitch(_headline(p), s_text, w_text, length)
    known = "\n".join(x for x in (_headline(p), _standfirst(project, scope), nut_graf(p.chapter),
                                  p.text) if x)
    missing = not_in_line(f"{s_text}\n{w_text}", known).replace("Not in the article",
                                                                 "Not in your article or notes")
    out = {"text": text, "model": str(getattr(llm, "model", "") or "model"), "fit": None}
    if missing:
        out["room"] = missing + "."
    return out


def pitch_notes(project: Any, scope: Optional[str]) -> str:
    return ("Pitch: a short letter offering this story to an editor, 150 words at most. Draft "
            "fills the story, why now and the length; what you have and why you are left for "
            "you. Never exported with the article.")
