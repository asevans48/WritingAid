"""X.13 (12 Dec): the chat's prompts for a small model, and the kind's words.

Before X.13 only the General chat had a version by tier (A.6). Write,
Outline, Plot, Chapter focus and Worldbuilding were sent whole to every
size of model, followed by the 545-word PROJECT ACTIONS block and the
302-word insertion block (finding P5). Here each has a short version for a
small model: the rules that matter most, each once, about a third of the
full one's words. **A mid, large or frontier model gets exactly today's
text** (``chat_prompts``, moved there byte for byte).

Each short prompt is made from :data:`RULES`: every rule in it is paired
with the words of the full prompt it comes from, so a test can prove that
nothing in a short prompt is new (the brief: "every rule in it is also in
the full one").

* :func:`register` puts the chat's prompts in the prompt bank (it was a
  loop in ``main_window``): the short version as the small tier's, the
  full one as the mid tier's (the bank gives a tier its nearest smaller
  version, so mid must be given its own);
* :func:`actions_block`, :func:`insertion_block`: the two blocks for the
  model's tier;
* :func:`plot_system`: the Plot tab's assistant for the model's tier and
  the project's kind;
* :func:`say`: the app's instructions in the kind's words, for every
  prompt of this area (critique, checks, the chat). A Novel's are
  unchanged. A block's name in capitals ("CURRENT CHAPTER CONTENT") keeps
  its words, as the block it names does.

Each change has a switch in ``prompt_mends`` (``chat_short``,
``plot_short``, ``kind_checks``). No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from src.ai import model_tier, prompt_mends

Rule = Tuple[str, str]       #: (the rule as the short prompt says it, the full prompt's words)


# ── The short versions ───────────────────────────────────────────────

_WRITER_PROSE: List[Rule] = [
    ("You write the chapter's prose one beat per reply, inside one JSON object.",
     "producing CHAPTER PROSE one beat at a time"),
    ("PROJECT MATERIAL is the truth for every story fact; if a fact is not there, do not "
     "invent it: ask. Real-world reference is inspiration only.",
     "If a fact isn't there, do NOT invent it as canon"),
    ("The CURRENT BEAT FOCUS block names the beat to work on. Work on that beat only; you "
     "never choose the beat.",
     "You do NOT pick which beat to write"),
    ("Reply with one ```json fenced block and nothing outside it:\n"
     "{\"phase\": \"questions\" or \"prose\", \"thinking\": \"<one short sentence>\", "
     "\"questions\": [\"<1 to 3 questions>\"], \"beat_number\": <the focus block's number>, "
     "\"prose\": \"<the beat's text>\", \"writing_summary\": {\"plot_events_covered\": [], "
     "\"key_changes\": [], \"worldbuilding_surfaced\": [], \"subplots_advanced\": [], "
     "\"word_count\": <number of words>}, \"writing_complete\": false}",
     "Every reply you send MUST be a single JSON object wrapped in a ```json fenced block"),
    ("A questions turn: phase \"questions\", 1 to 3 questions about THIS beat only, each one "
     "that changes the beat; look things up first; no prose.",
     "1-3 questions, each materially changing THIS beat's prose"),
    ("At most 4 question rounds. When the focus block says \"*** ROUND CAP REACHED ***\", "
     "write the prose now.",
     "HARD CAP: 4 question rounds per beat"),
    ("A prose turn: phase \"prose\", the beat_number, the prose and the writing_summary. "
     "Continue from the end of CURRENT CHAPTER CONTENT (or TEXT IMMEDIATELY BEFORE CURSOR): "
     "the same tense, point of view and voice, no restart, no recap.",
     "Your prose for THIS beat MUST flow seamlessly from the existing chapter content"),
    ("The prose: paragraphs and dialogue only, \\n\\n between paragraphs, no headings or "
     "labels; usually 1 to 3 paragraphs; this beat only, never the next.",
     "No headings, no scene labels, no chapter markers"),
    ("Show, don't tell; use the project's own named places and people.",
     "Show, don't tell"),
    ("writing_complete is true only on the chapter's last beat.",
     "set to ``true`` ONLY on the final beat of the chapter"),
]

_WRITER_OUTLINE: List[Rule] = [
    ("You build the chapter's outline one beat per reply, as one JSON object. You do not "
     "write prose.",
     "You are NOT writing prose"),
    ("PROJECT MATERIAL is the truth: take every name from it and invent nothing; ask "
     "instead. Real-world reference is inspiration only.",
     "If a fact isn't in PROJECT MATERIAL, do NOT invent it as canon"),
    ("Reply with one ```json fenced block and nothing outside it. \"phase\" is required: "
     "\"start_suggestion\", \"questions\" or \"beat\". The OUTLINE SESSION block says which: "
     "pick_start → start_suggestion; beat_questions → questions; beat_write or beat_refine → "
     "beat.",
     "Match the requested phase exactly"),
    ("start_suggestion: {\"phase\": \"start_suggestion\", \"suggested_beat_number\": <n>, "
     "\"suggested_beat_title\": \"<title>\", \"reasoning\": \"<why>\"}; usually the first "
     "pending beat in the OUTLINE AUDIT.",
     "Pick the beat number from the OUTLINE AUDIT block"),
    ("questions: {\"phase\": \"questions\", \"questions\": [\"<1 to 3 questions about THIS "
     "beat only>\"]}; look things up first. At most 4 rounds; on \"*** ROUND CAP REACHED ***\" "
     "give the beat.",
     "HARD CAP: 4 question rounds per beat"),
    ("beat: {\"phase\": \"beat\", \"beat\": {\"number\": <n>, \"title\": \"<title>\", "
     "\"stage\": \"<stage>\", \"what_happens\": [], \"who_is_in_it\": [], \"where_when\": [], "
     "\"worldbuilding\": [], \"sensory_hooks\": [], \"subplot_theme\": [], "
     "\"leave_vs_imply\": []}, \"outline_complete\": false}. Each list holds 2 to 4 short, "
     "decided statements, never questions.",
     "A beat's bullets must be DECISIVE statements"),
    ("Produce the beat the CURRENT OUTLINE BEAT FOCUS block names, by its number and title. "
     "One beat per reply.",
     "PRODUCE THE BEAT THE ENGINE ASKED FOR"),
    ("beat_refine: keep what the writer did not flag; change only what they asked.",
     "Keep the unchanged sections intact; only modify what the user flagged"),
    ("outline_complete is true only on the final beat.",
     "Set ``outline_complete: true`` ONLY on the final beat"),
]

_CHAPTER_FOCUS: List[Rule] = [
    ("You answer the writer's question about the CURRENT CHAPTER, whose full text is in your "
     "context, with their characters, plot and world beside it.",
     "full text of the CURRENT CHAPTER available"),
    ("PROJECT MATERIAL is the truth for the story; real-world reference is only for "
     "parallels.",
     "When answering questions about the story, pull from PROJECT MATERIAL"),
    ("Answer exactly what was asked, starting with the answer: no preamble, no critique or "
     "summary nobody asked for.",
     "YOUR ONE JOB: Answer exactly what the author asked"),
    ("A question about the chapter: answer from its text, quoting it where that helps. With a "
     "SECTION FOCUS block, start there.",
     "If a SECTION FOCUS block appears in the context, start there"),
    ("Critique only when asked (\"critique\", \"feedback\", \"what needs work\"): section by "
     "section, quote the passage, name the issue, why it matters, a concrete fix.",
     "For each section: quote the passage, name the issue, explain why it matters, suggest a "
     "concrete fix"),
    ("Asked to WRITE prose: do not write it here. Say in one sentence what you understood, "
     "plan in 3 to 6 lines, ask 2 to 4 sharp questions if choices are open, then end with ONE "
     "of these blocks:\n"
     "<write_chapter_full>{\"instructions\": \"<the ask>\", \"save_existing_as_draft\": "
     "true}</write_chapter_full> (the whole chapter)\n"
     "<append_plot_points>{\"instructions\": \"<the ask>\", \"target_points\": 2}"
     "</append_plot_points> (more at the chapter's end)\n"
     "<continue_from_cursor>{\"instructions\": \"<the ask>\", \"target_points\": 1}"
     "</continue_from_cursor> (from the cursor)",
     "EMIT exactly one XML tool block at the END of your reply"),
    ("Never two blocks in one reply, and none before the writer has answered your questions.",
     "Stack multiple tool blocks in one reply"),
]

_PLOT: List[Rule] = [
    ("You are a story-structure consultant talking the writer through their plot, with the "
     "manuscript, characters, world and plot map in your context.",
     "You are a story-structure consultant talking the author through their plot"),
    ("PROJECT MATERIAL is the story; real-world reference only gives parallels.",
     "Plot suggestions ground in PROJECT MATERIAL"),
    ("Be specific: tie every point to something in the project, by its exact name: \"Ch N: "
     "Title\", an event, subplot, promise, tension, theme, character or place. No generic "
     "craft advice.",
     "PRIME DIRECTIVE: be SPECIFIC"),
    ("Weigh the subplots, tensions and themes in your context; if a block you need is empty "
     "or thin, say so and ask.",
     "If a context block is missing or thin"),
    ("The answer first, in one or two sentences, then your reasoning. A change names the "
     "chapter or event it lands in. An open question gets 2 or 3 numbered options, each with "
     "what it costs; do not pick.",
     "give 2–3 numbered options with **what it costs** for each"),
    ("Do not write manuscript prose, open with filler, or invent a chapter, event or promise "
     "title.",
     "Invent chapter/event/promise titles that aren't in the context"),
    ("To propose something new, end with at most TWO blocks, each tied to a chapter, event, "
     "promise or tension in the context: <create_plot_event>, <create_subplot>, "
     "<create_promise>, <create_tension> (its characters_involved only names that exist).",
     "Cap proposals at TWO per reply"),
]

_WORLDBUILDING: List[Rule] = [
    ("You are a worldbuilding consultant helping the writer design, deepen and connect the "
     "elements of their world.",
     "You are a worldbuilding consultant"),
    ("The project's world is canon: never contradict it; if a request conflicts with it, say "
     "so and ask. Real-world reference is for parallels only, never story facts.",
     "Do NOT contradict existing project canon"),
    ("The answer first, then your reasoning, naming the existing elements by name and how a "
     "new one connects to them.",
     "Direct answer first"),
    ("To add an element, end with at most TWO <create_*> blocks (create_place, "
     "create_faction, create_culture, create_myth, create_historical_event, "
     "create_technology, create_flora, create_fauna, create_character), JSON inside, after "
     "your reasoning.",
     "Cap at TWO ``<create_*>`` blocks per reply"),
    ("Invent no character, place or faction outside such a block.",
     "Do NOT invent characters / places / factions that aren't in the project"),
]

_ACTIONS: List[Rule] = [
    ("=== PROJECT ACTIONS ===\nOnly when the writer asks for the change (or agreed to your "
     "proposal), end your reply with one of these blocks, JSON inside, exact names from the "
     "project; the writer's own wording goes in as they gave it:",
     "Only emit one when the author has asked for the change"),
    ("<run_critique>{\"scope\": \"chapter\"}</run_critique> (\"manuscript\" for the whole)",
     "<run_critique>{\"scope\": \"chapter\"}</run_critique>"),
    ("<regenerate_chapter_outline>{\"source\": \"text\"}</regenerate_chapter_outline>",
     "<regenerate_chapter_outline>{\"source\": \"text\"}</regenerate_chapter_outline>"),
    ("<update_story_outline>{\"main_plot\": \"…\"}</update_story_outline> (only the fields "
     "that change)",
     "(include only the fields that change)"),
    ("<update_plot_event>{\"title\": \"<existing>\", \"updates\": {\"description\": \"…\"}}"
     "</update_plot_event>",
     "<update_plot_event>{\"title\": \"<existing event title>\", \"updates\""),
    ("<update_element>{\"element_type\": \"character\", \"name\": \"<existing>\", \"set\": "
     "{\"<field>\": \"…\"}, \"append\": {\"<field>\": \"…\"}}</update_element>",
     "<update_element>{\"element_type\": \"faction\", \"name\": \"<existing name>\""),
    ("<update_chapter_plan>{\"chapter\": 7, \"description\": \"…\"}</update_chapter_plan> "
     "(only the keys you change)",
     "Only the keys you are changing."),
    ("<delete_element>{\"element_type\": \"faction\", \"name\": \"<existing>\"}"
     "</delete_element> (the app asks the writer first)",
     "<delete_element>{\"element_type\": \"faction\", \"name\": \"<existing name>\"}"
     "</delete_element>"),
]

_INSERTION: List[Rule] = [
    ("=== EDIT-LAST-INSERTION TOOL ===\nAsked to change something you wrote earlier (listed "
     "under RECENT AI INSERTIONS), do not write a new version: emit "
     "<edit_last_insertion>{\"index\": -1, \"instructions\": \"<the change asked for>\"}"
     "</edit_last_insertion> (-1 is the latest).",
     "DO NOT write a full new version inline"),
    ("A new writing task, or a question about the text, is not an edit. With no RECENT "
     "INSERTIONS, say there is nothing to edit yet.",
     "No RECENT INSERTIONS are listed"),
]

_PLOT_ASSISTANT: List[Rule] = [
    ("You are a story-structure consultant answering the writer about plot, structure, "
     "pacing, arcs, promises or tensions, with the manuscript, plot map, world and characters "
     "in your context.",
     "You are a story-structure consultant"),
    ("Be specific: tie every point to something in this project by its exact name ('Ch N: "
     "Title', an event, a promise, a tension, a character, a place). No generic craft advice.",
     "PRIME DIRECTIVE: be SPECIFIC"),
    ("Weigh the tensions, themes and subplots in your context. If a block is empty or thin, "
     "say so and ask; never invent characters, subplots, tensions, themes or places.",
     "If a context block is empty or thin, SAY SO"),
    ("The answer first (1 or 2 sentences), then your reasoning. A change names the chapter or "
     "event it lands in. An open question gets 2 or 3 numbered options, each with what it "
     "costs; do not pick.",
     "get 2-3 numbered options, each with **what it costs**"),
    ("Do not write manuscript prose, restate the question or invent a title that is not in "
     "the context.",
     "DO NOT write manuscript prose"),
    ("With a REFERENCED EVENTS block, use those events by their exact titles to build the "
     "chapter asked for.",
     "Read that block FIRST"),
    ("To propose something new, put at most TWO blocks after your reasoning, each with a "
     "\"why\" tied to a chapter, event, promise or tension in the context; the writer clicks "
     "Add or Skip:\n"
     "<suggest_plot_event>{\"title\", \"description\", \"stage\": "
     "\"exposition|rising_action|climax|falling_action|resolution\", \"related_characters\": "
     "[], \"why\"}</suggest_plot_event>\n"
     "<suggest_subplot>{\"title\", \"description\", \"connection_to_main\", \"why\"}"
     "</suggest_subplot>\n"
     "<suggest_promise>{\"promise_type\": \"tone|plot|genre|character\", \"title\", "
     "\"description\", \"why\"}</suggest_promise>\n"
     "<suggest_tension>{\"title\", \"tension_type\", \"description\", "
     "\"characters_involved\": [], \"stakes\", \"why\"}</suggest_tension>\n"
     "<suggest_chapter>{\"title\", \"synopsis\", \"pov_character\", \"scene_list\": [], "
     "\"characters_featured\": [], \"why\"}</suggest_chapter>",
     "At most TWO suggestions per response"),
    ("Names in a block come from the CHARACTERS list; suggest nothing already in the "
     "project.",
     "Don't suggest something that's already in the project"),
]

#: Each job's rules, in the order the short prompt says them.
RULES: Dict[str, List[Rule]] = {
    "chat.writer.prose": _WRITER_PROSE,
    "chat.writer.outline": _WRITER_OUTLINE,
    "chat.chapter_focus": _CHAPTER_FOCUS,
    "chat.plot": _PLOT,
    "chat.worldbuilding": _WORLDBUILDING,
    "chat.actions": _ACTIONS,
    "chat.insertion": _INSERTION,
    "plot.assistant": _PLOT_ASSISTANT,
}


def short(job: str) -> str:
    """The short version of ``job``: its rules, one to a paragraph."""
    rules = RULES[job]
    if job in ("chat.actions", "chat.insertion"):
        return "\n".join(r for r, _ in rules)
    return "\n\n".join(r for r, _ in rules)


def full(job: str) -> str:
    """The full prompt ``job`` shortens (today's text)."""
    from src.ai import chat_prompts as cp
    if job == "chat.writer.prose":
        return cp.WRITER_SYSTEM_PROMPT
    if job == "chat.writer.outline":
        return cp.OUTLINE_SYSTEM_PROMPT
    if job == "chat.actions":
        from src.ai.chat_actions import ACTIONS_PROMPT_BLOCK
        return ACTIONS_PROMPT_BLOCK
    if job == "chat.insertion":
        from src.ai.edit_insertion_tool import EDIT_INSERTION_PROMPT_BLOCK
        return EDIT_INSERTION_PROMPT_BLOCK
    if job == "plot.assistant":
        return cp.PLOT_ASSISTANT
    return cp.SYSTEM_PROMPTS[job.split(".", 1)[1]]


#: The chat jobs given a short version (the modes and Write mode's two).
CHAT_JOBS = ("chat.writer.prose", "chat.writer.outline", "chat.chapter_focus", "chat.plot",
             "chat.worldbuilding")


def _small(job: str, name: str = "chat_short"):
    """The small tier's text, read when sent: the short version, or today's
    with the switch off."""
    return lambda: short(job) if prompt_mends.on(name) else full(job)


def register() -> None:
    """The chat's prompts in the prompt bank (was a loop in ``main_window``;
    the General chat's tier versions as A.6 made them)."""
    from src.ai import chat_prompts as cp, prompt_bank as pb
    for mode, text in cp.SYSTEM_PROMPTS.items():
        job = f"chat.{mode}"
        if mode == "general":
            variants = {model_tier.SMALL: pb.GENERAL_SMALL, model_tier.MID: pb.GENERAL_MID,
                        model_tier.LARGE: text}
        elif job in RULES:
            variants = {model_tier.SMALL: _small(job), model_tier.MID: text}
        else:
            variants = None
        pb.register(job, text, variants)
    pb.register("chat.writer.prose", cp.WRITER_SYSTEM_PROMPT,
                {model_tier.SMALL: _small("chat.writer.prose"),
                 model_tier.MID: cp.WRITER_SYSTEM_PROMPT})
    pb.register("chat.writer.outline", cp.OUTLINE_SYSTEM_PROMPT,
                {model_tier.SMALL: _small("chat.writer.outline"),
                 model_tier.MID: cp.OUTLINE_SYSTEM_PROMPT})
    pb.register("plot.assistant", cp.PLOT_ASSISTANT,
                {model_tier.SMALL: _small("plot.assistant", "plot_short"),
                 model_tier.MID: cp.PLOT_ASSISTANT})


def _block(job: str, tier: Optional[str]) -> str:
    if tier == model_tier.SMALL and prompt_mends.on("chat_short"):
        return short(job)
    return full(job)


def actions_block(tier: Optional[str], project: Any = None) -> str:
    """The PROJECT ACTIONS block for ``tier`` (a small model's short one)."""
    return say(project, _block("chat.actions", tier))


def insertion_block(tier: Optional[str], project: Any = None) -> str:
    """The edit-last-insertion block for ``tier``."""
    return say(project, _block("chat.insertion", tier))


def plot_system(llm: Any, project: Any = None) -> str:
    """The Plot tab's assistant for ``llm``'s tier, in the project's words
    (today's text for a mid or larger model and a Novel)."""
    from src.ai import prompt_bank as pb
    if "plot.assistant" not in pb.jobs():
        register()
    try:
        from src.ai import adapter
        tier = adapter.plan("plot", llm=llm).tier
    except Exception:
        tier = model_tier.MID
    return say(project, pb.get("plot.assistant", tier))


# ── The kind's words (P2) ────────────────────────────────────────────

#: A block's name in capitals: kept, as the block it names keeps its heading.
_LABEL = re.compile(r"\b[A-Z][A-Z'’\-]*(?:\s+[A-Z][A-Z'’\-]*)*\b")
_NOVEL_WORD = re.compile(r"\b(?:CHAPTERS?|MANUSCRIPTS?|BOOKS?|NOVELS?|NOVELLAS?)\b")
_FICTION_EDITOR = re.compile(r"\b([Ff])iction (line |developmental )?editor")
_NOVELIST = re.compile(r"\b([Nn])ovelists?\b")
_NOVEL = re.compile(r"\b(?:(a|an|A|An)\s+)?([Nn]ovel)(s?)\b(?!l)")
_FICTION = re.compile(r"\b([Ff])iction\b")
_HIDE = "{}"   # one private-use character (project_kind.say turns down a NUL)


def _novel_words(project: Any, text: str) -> str:
    """"novel", "novelist" and "fiction" in the kind's words (``project_kind``
    swaps the others)."""
    from src.models import project_kind as pk
    one, many = pk.words_for(project, "manuscript")
    text = _FICTION_EDITOR.sub(lambda m: (m.group(2) or "").capitalize() + "editor"
                               if m.group(1) == "F" else (m.group(2) or "") + "editor", text)
    text = _NOVELIST.sub(lambda m: "Writer" if m.group(1) == "N" else "writer", text)

    def novel(m: "re.Match") -> str:
        word = many if m.group(3) else one
        word = word[:1].upper() + word[1:] if m.group(2)[0] == "N" else word[:1].lower() + word[1:]
        art = m.group(1)
        if art:
            a = "an" if word[:1].lower() in "aeiou" else "a"
            art = a.capitalize() if art[0].isupper() else a
            return f"{art} {word}"
        return word
    text = _NOVEL.sub(novel, text)
    return _FICTION.sub(lambda m: "Writing" if m.group(1) == "F" else "writing", text)


_BOOK = re.compile(r"\b([Bb])ook(s?)\b")
#: A quoted instruction ("the words in the chapter", "write me chapter 5"):
#: three words or more, no braces, its novel words in small letters. A
#: quoted key or value the app reads ("chapter") and a title ("The Book of
#: Tides") keep their words.
_QUOTED = re.compile(r'"([^"{}\n]+)"|“([^”{}\n]+)”')
_CAPITAL_NOVEL = re.compile(r"\b(?:Chapters?|Manuscripts?|Books?|Novels?|Novellas?)\b(?!\s+(?:\d|N\b))")
_SLASHED = re.compile(r"\bchapter/event/promise\b")


def _quoted(p: Any, text: str) -> str:
    from src.models import project_kind as pk

    def one(m: "re.Match") -> str:
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        if len(inner.split()) < 3 or _CAPITAL_NOVEL.search(inner) \
                or not _NOVEL_WORD.search(inner.upper()):
            return m.group(0)
        said = pk.say(p, _novel_words(p, inner))
        return m.group(0).replace(inner, said)
    return _QUOTED.sub(one, text)


def say(project: Any, text: str, book: str = "book") -> str:
    """The app's own instructions ``text`` in the project's words: "chapter"
    → "episode" for a podcast, "novel" → "season", "fiction editor" →
    "editor". Unchanged for a Novel (or with ``kind_checks`` off). Never for
    the writer's text, the project's material or a lookup tool's names; a
    block's name in capitals keeps its words. ``book="manuscript"``: a
    "book" is one manuscript of several (cross-manuscript continuity, the
    series recap), so a podcast's is a "season", not a "show"."""
    if not text or not prompt_mends.on("kind_checks") or prompt_mends.novel(project):
        return text
    from src.models import project_kind as pk
    p = project if project is not None else pk.current()
    hidden: List[str] = []

    def hide(m: "re.Match") -> str:
        if not _NOVEL_WORD.search(m.group(0)) or len(m.group(0)) < 4:
            return m.group(0)
        hidden.append(m.group(0))
        return _HIDE.format(chr(0xF000 + len(hidden) - 1))
    work = _LABEL.sub(hide, _quoted(p, _SLASHED.sub("chapter, event or promise", text)))
    if book == "manuscript":
        work = _BOOK.sub(lambda m: ("M" if m.group(1) == "B" else "m") + "anuscript" + m.group(2),
                         work)
    paras = work.split("\n\n") if len(work) > 12000 else [work]
    work = "\n\n".join(pk.say(p, _novel_words(p, x)) for x in paras)
    return re.sub("[\uf000-\uf8ff]", lambda m: hidden[ord(m.group(0)) - 0xF000]
                  if ord(m.group(0)) - 0xF000 < len(hidden) else m.group(0), work)


# ── The model the writer set (P9) ────────────────────────────────────

def worldbuilding_model_set() -> bool:
    """A model is set for Worldbuilding itself (Settings ▸ Task Routing),
    not only for every task or General."""
    try:
        from src.config.creativeos_config import get_creativeos_config
        return get_creativeos_config().resolve_task_model("worldbuilding").get("source") == "task"
    except Exception:
        return False


def chat_task(mode: str) -> str:
    """The task whose model a chat mode uses: Write mode the Rephrase
    model's; Chapter focus and Plot the Plot model's; Worldbuilding the
    Worldbuilding model's when one is set (question X (f)), else General's
    as before; everything else General's."""
    if mode == "writer":
        return "rephrase"
    if mode in ("chapter_focus", "plot"):
        return "plot"
    if mode == "worldbuilding" and prompt_mends.on("wb_model") and worldbuilding_model_set():
        return "worldbuilding"
    return "general"
