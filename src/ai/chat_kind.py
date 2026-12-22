"""S.16 (21 Dec): the chats, the Plot tab's talk and the older long-form writer
to the standard (``docs/publishing/pieces/367-…``; the batch's rules in brief 366).

Eleven requests said a Novel's words to every kind of writing in the lines
the app writes around the project's material ("=== CHAPTER GOAL (the
chapter's intended purpose …) ===", the lookup tools' notes, "STORY THEMES
(what the book is about …)"), and four sent no house rules (the research
brief, which is also Write mode's first request, the Plot tab's Discuss box,
the chapter planner's chat, the older long-form writer's running synopsis).
Two switches in ``prompt_mends``, both in ``OFF`` until S.23 measures them:

* ``kind_chats``: the app's own lines in the kind's words. Only lines the
  app wrote change, found by how they start (:data:`LINES`), or a tool's
  notes as a whole block (:func:`tools`); the writer's text, titles, names,
  answers and every tag, key and category the app reads stay as they are
  (:data:`KEEP`). The genre's name is the writer's setting and stays; with
  no genre set, "General Fiction" reads "General" for another kind, as
  ``prompt_standard.line`` has it. A Novel's words never change.
* ``rules_chats``: the house rules once on the requests that had none.

With both off every request is letter for letter what it was. The chapter
planner's instructions are registered in the prompt bank here, where they
are written now (moved from ``chapter_planner_widget``, word for word), and
the research brief's where it is written (``research_agent``). No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Tuple

from src.ai import prompt_standard as ps

WORDS = "kind_chats"
RULES = "rules_chats"

#: What the app reads in a reply, kept whatever the kind: the search tool's
#: categories ("chapter" is one the app looks under).
KEEP: Tuple[str, ...] = (
    "Categories: character, worldbuilding, subplot, chapter, place, faction, culture.",
)

#: The app's own lines around the project's material, by how they start;
#: the whole line is the app's (the writer's titles and names in it are
#: kept by ``project_kind.say``, quotes too).
LINES: Tuple[str, ...] = (
    "MANUSCRIPT IN FOCUS: ",
    "=== CHAPTER GOAL (", "=== CHAPTER FOCUS (", "=== STORY-WIDE SUPPORTING CONTEXT (",
    "=== CURRENT CHAPTER CONTENT (", "…[middle of chapter omitted", "=== SECTION FOCUS: ",
    "=== REFERENCED CHAPTER: ", "=== PRIOR CHAPTERS (", "=== PREVIOUS CHAPTER ENDING (",
    "=== CHAPTER OUTLINE (", "STORY THEMES (what the book", "--- (… ",
    "--- full text of currently open chapter ---", "IMPORTANT: Write prose that seamlessly",
    "CHAPTER-LEVEL THEMES (", "Chapter prose (the actual text", "MODE: ",
    "RUNNING SYNOPSIS (", '"chapter_synopsis": "',
)
#: Lines whose label is the app's and whose value is the writer's: only the
#: label changes (up to its first ": "), and a known ending of the app's.
LABELS: Tuple[str, ...] = (
    "CURRENT CHAPTER: ", "CURRENTLY OPEN CHAPTER: ", "Character POV: ", "Chapter: ",
    "Chapter intent: ", "Chapter tone: ", "Chapter voice: ", "Chapter style: ",
    "Chapter pacing: ",
)
_ENDINGS = re.compile(r" \((?:Chapter \d+ of \d+|from chapter)\)$")
_GENRE = "=== GENRE PACING TARGETS ("
_DEFAULT_GENRE = re.compile(r"\bGeneral Fiction\b")
#: A block of tool notes: "=== LOOKUP TOOLS ===", "=== REVISION TOOLS ===" …
_TOOLS = re.compile(r"^=== [A-Z][A-Z ]*TOOLS\b")
_SEP = "\n\n" + "=" * 60 + "\n"


def kinds(project: Any) -> bool:
    """The app's words change: not a Novel, and ``kind_chats`` is on."""
    return ps.kinds(project, WORDS)


_FICTION_WRITER = re.compile(r"\b([Ff])iction writer")


def words(project: Any, text: str) -> str:
    """The app's own ``text`` in the kind's words (``kind_chats``); "a
    fiction writer" is "a writer" (not "a writing writer")."""
    if not text or not kinds(project):
        return text
    return ps.words(project, _plain(text), switch=WORDS)


def _plain(text: str) -> str:
    return _FICTION_WRITER.sub(lambda m: "Writer" if m.group(1) == "F" else "writer", text)


def tools(project: Any, text: str) -> str:
    """A block of tool notes in the kind's words: every tag, key and
    category the app reads as it was."""
    if not text or not kinds(project):
        return text
    for i, keep in enumerate(KEEP):
        text = text.replace(keep, chr(0xF8E0 + i))
    text = words(project, text)
    for i, keep in enumerate(KEEP):
        text = text.replace(chr(0xF8E0 + i), keep)
    return text


def _line(project: Any, line: str) -> str:
    bare = line.lstrip()
    lead = line[:len(line) - len(bare)]
    if bare.startswith(_GENRE):
        return _DEFAULT_GENRE.sub("General", line)          # the genre's name is the writer's
    if bare.startswith(LINES):
        return lead + words(project, bare)
    if bare.startswith(LABELS):
        label, _sep, value = bare.partition(": ")
        end = _ENDINGS.search(value)
        if end:
            value = value[:end.start()] + words(project, end.group(0))
        return f"{lead}{words(project, label)}: {value}"
    return line


def lines(project: Any, text: str) -> str:
    """``text`` (the project's material with the app's lines among it) with
    only the app's lines in the kind's words."""
    if not text or not kinds(project):
        return text
    return "\n".join(_line(project, ln) for ln in text.split("\n"))


def system(project: Any, text: str) -> str:
    """The chat's system prompt as built (its blocks between rules of "="):
    the mode's instructions as they are (said in the kind's words since
    X.13), each block of tool notes in the kind's words, and in the others
    only the app's lines."""
    if not text or not kinds(project):
        return text
    blocks = text.split(_SEP)
    out = [blocks[0]]
    for block in blocks[1:]:
        first = block.lstrip("\n").split("\n", 1)[0]
        out.append(tools(project, block) if _TOOLS.match(first) else lines(project, block))
    return _SEP.join(out)


def rules(text: str, task: str, llm: Any = None, project: Any = None) -> str:
    """``text`` with the house rules for ``task`` after it, once
    (``rules_chats``)."""
    return ps.rules(text, task, llm, project, switch=RULES)


# ── The research brief (``research_agent``) ─────────────────────────────

def research_system(text: str, llm: Any, project: Any) -> str:
    """The research brief's instructions (from the bank: ``research.brief``),
    in the kind's words, the words in its slots too, with the house rules
    ("lines": the brief is the answer, with nothing around it)."""
    bank = ps.bank("research.brief", llm) or text
    said = ps.slots(project, _plain(bank), switch=WORDS) if kinds(project) else bank
    return rules(said, "lines", llm, project)


# ── The older long-form writer's running synopsis ──────────────────────

def synopsis_system(text: str, llm: Any, project: Any) -> str:
    """The running synopsis's instructions (``lf.synopsis``), in the kind's
    words, with the house rules ("lines": plain text, nothing around it)."""
    bank = ps.bank("lf.synopsis", llm) or text
    return rules(words(project, bank), "lines", llm, project)


# ── The chapter planner's chat (``chapter_planner_widget``) ─────────────

PLANNER = ps.register("planner.chat", """You are the chapter-planner sub-agent. Help the user shape this chapter using the project context above (plot map, characters, worldbuilding, current outline, and any RAG-selected items relevant to the question).

WHEN THE DISCUSSION CALLS FOR NEW BEATS:
You may propose new story beats (the events shown on the chapter arc) by emitting one or more inline blocks the user reviews with Add / Skip cards. Use this exact tag and JSON shape:

  <suggest_event>{"text":"short beat name","description":"one or two sentences on what happens","stage":"exposition|rising|climax|falling|resolution","arc_position":<int 0-100>,"why":"why this beat belongs in the chapter"}</suggest_event>

Rules for suggestions:
- Only suggest when the discussion genuinely calls for it (e.g. user asks "what should happen first?", "add a beat where Marcus confronts Lena", "what's missing from this chapter?"). Don't pad answers with suggestions.
- For a series of beats (3-6 events covering opening → close), emit one <suggest_event> per beat in order. Cap at 6 per reply.
- ``arc_position`` should be 0 (chapter open) → 100 (chapter end), spread sensibly across the suggested beats.
- ``stage`` should match where the beat falls in the chapter's arc. For a single new beat slotted into an existing chapter, pick the stage that fits its position relative to the events already in the outline.
- Use character names from the CHARACTERS context — don't invent characters.
- The block goes inline in your reply; the rest of your reply stays normal prose so the user can read your reasoning before clicking Add.

WHEN THE DISCUSSION CALLS FOR THEMES:
You may also propose chapter-level themes the writing AI will use to anchor its prose (the writer + research agents pull these into the brief under THEMES TO LAND). Use this exact tag and JSON shape:

  <suggest_theme>{"title":"short theme label","description":"what the theme is about (1-2 sentences)","statement":"the argument the chapter makes (one sentence — e.g. 'loyalty has a cost when the cost is named')","motifs":["recurring image","phrase","object"]}</suggest_theme>

Rules for theme suggestions:
- Suggest themes when the user asks "what is this chapter about underneath?", "what should this chapter say?", "give me themes to land", "what theme connects these beats?", or when reviewing the chapter outline reveals a thematic thread that's not yet named.
- ``title`` is a short label (2-5 words) that becomes the entry in the chapter's themes field.
- ``statement`` is the chapter's argument — what point the events make. Specific over generic ("Inheritance survives refusal" beats "Family is hard").
- ``motifs`` (optional) are the recurring images/phrases/objects that signal the theme on the page.
- Themes should grow out of the events / characters / tensions actually in scope for this chapter. Don't invent themes the chapter has no chance to land.
- Cap at 3 theme suggestions per reply (themes earn their space; don't dilute by stacking five).
- Same inline placement as event blocks — the rest of your reply explains your reasoning.

Respond conversationally otherwise — quotes from the project, references to specific characters or plot events by name, and concrete actionable advice the user can adopt or refine.""")


def planner_prompt(message: str) -> str:
    """The planner's question and its instructions, as the planner built
    them (the instructions from the bank)."""
    return f"USER QUESTION:\n{message}\n\nINSTRUCTIONS:\n{ps.bank('planner.chat')}"


def planner(project: Any, prompt: str, llm: Any = None) -> str:
    """The planner's whole request (its context, the question, the
    instructions) as sent: the app's lines and the instructions in the
    kind's words, the house rules after the instructions (``rules_chats``).
    The question and the project's material as they were."""
    if not prompt:
        return prompt
    head, mark, instructions = prompt.rpartition("\n\nINSTRUCTIONS:\n")
    if not mark:
        return lines(project, prompt)
    if llm is None:
        from src.ai import chat_parts
        llm = chat_parts.planner_model()
    question, qmark, context = _split_question(head)
    said = words(project, instructions)
    return (f"{lines(project, context)}{qmark}{question}{mark}"
            f"{rules(said, 'plot', llm, project)}")


_ASK = "USER QUESTION:\n"
_FRAME = "\n\n" + "=" * 60 + "\n\n" + _ASK          #: the planner's context, then the question


def _split_question(head: str) -> Tuple[str, str, str]:
    """(the writer's question, the frame before it, the context before that)."""
    at = head.find(_FRAME)
    if at >= 0:
        return head[at + len(_FRAME):], _FRAME, head[:at]
    if head.startswith(_ASK):
        return head[len(_ASK):], _ASK, ""
    return "", "", head
