"""S.22 (21 Dec): the Video Studio's requests to the standard
(``docs/publishing/pieces/373-…``; the batch's rules in brief 366).

Twelve requests, fitted by S.9 but given no new words: the director's fill
from a part and from its plan, a card's rewrite, its actions, one action
enriched, the two picture and clip prompts refined, the picker's passage
and its summary, the card's chat, the slide assistant and the export's
tip. Two switches in ``prompt_mends``, both in ``OFF`` until S.23 measures
them:

* ``rules_studio``: each request's system prompt read from the bank
  (registered there word for word where it is written) and the house rules
  after it, once: ``"lines"`` where the app reads or keeps the whole answer
  (the JSON of the fill, the rewrite, the actions and the enriched action;
  the passage found; the summary; a refined prompt), so a model is told "do
  not invent story facts" (a storyboard invents what is seen, never the
  story's facts) and never "say so" outside what is asked; the chat's rules
  for the card's chat and the slide assistant, without the three that speak
  of the writer's prose (:data:`CHAT_SKIP`) and without the chat's genre
  part; the rules for every task (``"plot"``) for the export's tip, which
  the writer reads. The tip had no system prompt: it is given the house
  rules alone, its words as they were;
* ``kind_studio``: the app's own lines in the kind's words ("Given a
  chapter", "the scenes for this chapter", the labels "Chapter title:",
  "Chapter intent:", the found context's "Chapter Planning — …", the slide
  assistant's "video-book / audiobook tool"). The writer's titles, card
  text, names and every JSON key, tag and heading the app reads stay as
  they are; a block's name in capitals ("CHAPTER PROSE", which the fitting
  and the Studio's background look for) is kept. A Novel's words never
  change.

With both off every request is letter for letter what it was. The same ways
as ``world_kind`` (S.20) and ``rewording_kind`` (S.21), through
``prompt_standard``. Nothing here is stored, and no Studio model is read or
written. No Qt here.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

from src.ai import prompt_mends
from src.ai import prompt_standard as ps

WORDS = "kind_studio"
RULES = "rules_studio"
#: The house rules' task where the app reads or keeps the whole answer.
LINES = "lines"
#: The rules for every task, where the writer reads the answer (the tip).
EVERY = "plot"
#: The chat's rules that speak of the writer's prose, not of a picture or a
#: deck: quoting the manuscript by chapter, keeping the writer's voice.
CHAT_SKIP: Tuple[str, ...] = ("quote_exactly", "the_writers_voice")

#: The export's tip (``slide_editor_dialog.SlideEditorDialog._maybe_llm_recommend``),
#: moved here word for word (that file is over 3,000 lines: one call line left).
EXPORT_TIP = ps.register("studio.export_tip", (
    "You are helping polish a narrated slide-deck video. "
    "It has {groups} group(s) and runs about "
    "{seconds} seconds. In 2-3 sentences, "
    "recommend a target export size for easy sharing and "
    "suggest one title-card and one ending-card idea and "
    "any material that would strengthen it. Be concise."))

#: The found context's own label for a part's planning (``enhanced_rag``).
PLANNING = "Chapter Planning — "
#: The slide assistant's tool, for a kind that is not a book.
_VIDEO_BOOK = "inside a video-book / audiobook tool"
_TOOL = "inside a narrated-video and audio tool"


# ── The switches ───────────────────────────────────────────────────────

def rules_on() -> bool:
    return prompt_mends.on(RULES)


def kinds(project: Any = None) -> bool:
    """The app's words change: not a Novel, and ``kind_studio`` is on."""
    return ps.kinds(project, WORDS)


def open_project() -> Any:
    """The open project (the picker, the card's chat and the slide editor
    are handed none)."""
    try:
        from src.models import project_kind as pk
        return pk.current()
    except Exception:
        return None


def words(project: Any, text: str) -> str:
    """The app's own ``text`` in the kind's words (``kind_studio``)."""
    if not text or not kinds(project):
        return text
    return ps.words(project, text.replace(_VIDEO_BOOK, _TOOL), switch=WORDS)


def found(project: Any, text: str) -> str:
    """What the search found, with only its own label for a part's planning
    ("Chapter Planning — <the part>") in the kind's words; the part's name
    and everything the project holds as they were."""
    if not text or not kinds(project) or PLANNING not in text:
        return text
    head = words(project, PLANNING.rstrip(" —")) + " — "
    return "\n".join(head + ln[len(PLANNING):] if ln.startswith(PLANNING) else ln
                     for ln in text.split("\n"))


def own(job: str, text: str, llm: Any = None) -> str:
    """The request's instructions: ``text`` as written, or (``rules_studio``
    on) the bank's for the model's tier (registered from ``text``)."""
    if not rules_on():
        return text
    return ps.bank(job, llm) or text


def rules(text: str, task: str = LINES, llm: Any = None, project: Any = None) -> str:
    """``text`` with the house rules for ``task`` after it, once
    (``rules_studio``)."""
    return ps.rules(text, task, llm, project, switch=RULES)


def system(job: str, text: str, llm: Any, project: Any = None, task: str = LINES) -> str:
    """A system prompt as sent: its instructions (from the bank when
    ``rules_studio`` is on), in the kind's words, then the house rules once.
    Off: ``text``, letter for letter."""
    return rules(words(project, own(job, text, llm)), task, llm, project)


def chat_rules(text: str, llm: Any, project: Any) -> str:
    """``text`` with the chat's house rules after it, once (``rules_studio``):
    less :data:`CHAT_SKIP` and without the chat's genre part (A.51), which is
    for the story's outline."""
    if not rules_on() or not text or ps.HEAD in text:
        return text
    from src.ai import house_rules
    got = house_rules.lines("chat", ps.tier(llm), project, CHAT_SKIP)
    if not got:
        return text
    return f"{text.rstrip()}\n\n{ps.HEAD}\n" + "\n".join(f"- {x}" for x in got)


# ── The card's chat and the slide assistant ───────────────────────────

CHAT_MODES = ("scene", "action beat")


def card_chat(system: str, head: str, llm: Any, project: Any = None) -> str:
    """The card's chat's system prompt as sent. ``system`` is the prompt as
    the panel built it; ``head`` its opening as written (``{mode}`` for
    "scene" or "action beat"). The card's state and its RULES stay as
    built, the chat's house rules after them. Off: ``system``, letter for
    letter."""
    if not system:
        return system
    for mode in CHAT_MODES:
        built = head.replace("{mode}", mode)
        if system.startswith(built):
            break
    else:
        return system
    project = project if project is not None else open_project()
    first = words(project, own("studio.card_chat", head, llm)).replace("{mode}", mode)
    return chat_rules(first + system[len(built):], llm, project)


def slides(system: str, head: str, llm: Any, project: Any = None,
           before: str = "CURRENT DECK STATE:") -> str:
    """The slide assistant's system prompt as sent: its opening (``head``,
    the deck tool's instructions as written) from the bank, in the kind's
    words; its tools, its example and the deck as built; the chat's house
    rules once, after the instructions and before the deck's state (which
    the fitting may shorten, and the Studio's background goes before)."""
    if not system or not system.startswith(head):
        return system
    project = project if project is not None else open_project()
    rest = system[len(head):]
    first = words(project, own("studio.slides", head, llm))
    if not rules_on():
        return first + rest
    at = rest.find("\n" + before)
    if at < 0:
        return chat_rules(first + rest, llm, project)
    return chat_rules(first + rest[:at], llm, project) + "\n" + rest[at:]


# ── The export's tip ───────────────────────────────────────────────────

def export_tip(groups: int, seconds: float, llm: Any,
               project: Any = None) -> Tuple[str, Optional[str]]:
    """(the tip's request, its system prompt). Off: the request as it was
    and no system; with ``rules_studio`` on, the request from the bank and
    the house rules alone as the system."""
    text = own("studio.export_tip", EXPORT_TIP, llm)
    prompt = text.replace("{groups}", str(groups)).replace("{seconds}", f"{seconds:.0f}")
    if not rules_on():
        return prompt, None
    project = project if project is not None else open_project()
    return prompt, rules("", EVERY, llm, project) or None
