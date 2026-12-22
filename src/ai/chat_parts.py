"""The chats' requests as ranked parts, fitted to the model (piece X.11).

The writer, 11 Dec: the context must leave "enough room for input and
output tokes in the models the user configures for a task."

Before X.11 the Assistant chat cut its blocks at fixed character caps,
fitted only its earlier turns and the open chapter (``chat_fit``), and
asked for a fixed reply (Write mode at least 6,000 tokens); the Plot
assistant and the chapter planner fitted nothing but earlier turns (the
planner to the Plot model's room, not the model it sends to). On a model
with less room the request was refused. Here, for each:

1. **The reply first** (:func:`reply_for`): by the mode. Write mode's need
   comes from the words asked for (as a drafted beat's does: three tokens
   a word, at least 900), never a floor of 6,000; the writer's own setting
   still raises it when set above. The other modes need about 400 words.
2. **The blocks as ranked parts** (:data:`CHAT`, :data:`PLOT`,
   :data:`PLANNER`): the instructions, the tools, the rules and the
   format are never cut; the words asked about (the open chapter, the
   passage, a chapter the message names) are cut last, keeping their
   opening and close; what the app knows and found (the characters, the
   world, what was found) is cut before that, from its end; the wider
   story (the summary, the reference library, the plot blocks outside
   Plot mode, other chapters) before that; earlier turns first, but never
   below a quarter of the room.
3. **A request that fits is sent exactly as before** (the same text and
   the reply asked before), and a model whose context is not known is
   sized by the careful figure, as ``context_budget.fit`` does.
4. **Said, never silent**: what was shortened, what of the chapter was
   read, and a reply held below the need are lines in the chat after the
   answer (``chat_fit``'s lines).

The tier's caps (``chat_room.grow``) stay as ceilings (X5). The words of
every prompt are unchanged (X.13). ``OLD_WAY`` sends each request as
before (rule X2). No Qt here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.ai import context_budget as cb
from src.ai import request_budget as rb

#: X2: every chat's request as before X.11, for comparison.
OLD_WAY = False

#: Earlier turns keep at least this share of the room when they must shrink.
TURNS_SHARE = 0.25
#: Write mode's words when the message names none: about one beat.
WRITE_WORDS = 1000
#: A discussion reply (General, Chapter focus, Plot, Worldbuilding).
TALK_REPLY = rb.Reply(words=400, format=60)
#: The Plot assistant and the chapter planner: a reply with suggestions.
PLOT_REPLY = rb.Reply(words=600, format=120)

REPLY_SHORT = ("The model can reply with about {got:,} tokens here, less than the {need:,} "
               "this needs, so its answer may stop short. A model with a longer reply, in "
               "Settings ▸ Task Routing, gives the whole answer.")
WRITE_SHORT = ("This model can write about {words:,} words at a time here (its longest reply "
               "and what its context leaves), so a longer passage comes in parts: it carries "
               "on from where it stopped when you ask. A model with more room, in Settings ▸ "
               "Task Routing, writes more at once.")
SHORTENED = "To fit the model, this was shortened: {what}."
READ = "The model was given part of {what}: it {read}."


# ── The blocks, by their headings ───────────────────────────────────

@dataclass(frozen=True)
class Head:
    """A block whose first line starts with ``start``: its rank, which end it
    keeps when shortened, its label, and whether its entries are items."""
    start: str
    rank: int
    keep: str = "start"
    label: str = ""
    items: bool = False


_PLOT_BLOCKS = ("PLOT OUTLINE:", "FREYTAG PYRAMID:", "PLOT EVENTS:", "SUBPLOTS (",
                "STORY PROMISES (", "STORY TENSIONS (", "STORY THEMES (", "PLOT MAP (")

#: The Assistant's context blocks (``ChatWorker._build_context_prompt``).
CHAT: Tuple[Head, ...] = (
    Head("PROJECT INDEX (", cb.WIDER, "start", "the project index"),
    Head("PLOT OUTLINE:", cb.WIDER, "start", "the plot outline"),
    Head("FREYTAG PYRAMID:", cb.WIDER, "start", "the Freytag stages"),
    Head("PLOT EVENTS:", cb.WIDER, "start", "the plot events"),
    Head("SUBPLOTS (", cb.WIDER, "start", "the subplots"),
    Head("STORY PROMISES (", cb.WIDER, "start", "the story's promises"),
    Head("STORY TENSIONS (", cb.WIDER, "start", "the story's tensions"),
    Head("STORY THEMES (", cb.WIDER, "start", "the story's themes"),
    Head("PLOT MAP (", cb.WIDER, "start", "the plot map"),
    Head("REAL-WORLD REFERENCE (", cb.WIDER, "start", "the reference library"),
    Head("From other subprojects of this project", cb.WIDER, "start",
         "what the other subprojects hold"),                           # J.10
    Head("=== PRIOR CHAPTERS", cb.WIDER, "end", "the story so far"),
    Head("=== PREVIOUS CHAPTER ENDING", cb.WIDER, "end", "the chapter before's ending"),
    Head("MANUSCRIPT CHAPTERS:", cb.WIDER, "start", "the list of chapters"),
    Head("CHAPTER EXCERPTS (", cb.WIDER, "start", "the chapters' excerpts"),
    Head("EXISTING ELEMENTS (", cb.KNOWN, "start", "the names already in the project"),
    Head("MAIN CHARACTERS:", cb.KNOWN, "start", "the characters", items=True),
    Head("WORLDBUILDING:", cb.KNOWN, "start", "the world"),
    Head("=== RAG-FOCUSED CONTEXT", cb.KNOWN, "start", "what was found for this question"),
    Head("RELEVANT PROJECT ELEMENTS (", cb.KNOWN, "start", "what was found"),
    Head("=== PROSE PROFILE", cb.KNOWN, "start", "the prose profile"),
    Head("=== GENRE PACING TARGETS", cb.KNOWN, "start", "the genre's targets"),
    Head("=== CURRENT CHAPTER MEASURED", cb.KNOWN, "start", "the chapter's measures"),
    Head("=== CURRENT CHAPTER CONTENT", cb.WORDS, "", "the chapter"),
    Head("=== TEXT IMMEDIATELY BEFORE CURSOR", cb.WORDS, "end", "the text before the cursor"),
    Head("=== SECTION FOCUS", cb.WORDS, "", "the section asked about"),
    Head("=== REFERENCED CHAPTER", cb.WORDS, "", "the chapter asked about"),
)

#: The Plot assistant's user block (``plot_manager._build_plot_ai_user_block``).
PLOT: Tuple[Head, ...] = tuple(
    [Head(h, cb.KNOWN, "start", label) for h, label in (
        ("FREYTAG PYRAMID:", "the Freytag stages"), ("PLOT EVENTS:", "the plot events"),
        ("SUBPLOTS (", "the subplots"), ("STORY PROMISES (", "the story's promises"),
        ("STORY TENSIONS (", "the story's tensions"), ("STORY THEMES (", "the story's themes"),
        ("PLOT MAP (", "the plot map"), ("PLOT OUTLINE:", "the plot outline"))]
    + [Head("MANUSCRIPT CHAPTERS (", cb.WIDER, "start", "the list of chapters"),
       Head("CHAPTER EXCERPTS (", cb.WIDER, "start", "the chapters' excerpts"),
       Head("--- full text of currently open chapter ---", cb.WORDS, "", "the open chapter"),
       Head("=== RAG-FOCUSED CONTEXT", cb.KNOWN, "start", "what was found for this question"),
       Head("CHARACTERS (full roster):", cb.KNOWN, "start", "the characters"),
       Head("WORLDBUILDING (full set):", cb.KNOWN, "start", "the world"),
       Head("RELEVANT PROJECT DETAIL", cb.KNOWN, "start", "what was found"),
       Head("From other subprojects of this project", cb.WIDER, "start",
            "what the other subprojects hold"),                                # J.11
       Head("EARLIER IN THIS CONVERSATION", cb.WIDER, "end", "the earlier conversation")])

#: The chapter planner's context blocks (``ChapterPlannerWidget._run_ai_request``).
PLANNER: Tuple[Head, ...] = (
    Head("PLOT OUTLINE:", cb.KNOWN, "start", "the plot outline"),
    Head("PLOT SCAFFOLDING relevant", cb.KNOWN, "start", "the plot found for this question"),
    Head("CHARACTERS most relevant", cb.KNOWN, "start", "the characters found"),
    Head("WORLDBUILDING most relevant", cb.KNOWN, "start", "the world found"),
    Head("SUBPLOTS most relevant", cb.KNOWN, "start", "the subplots found"),
    Head("MAIN CHARACTERS (full roster):", cb.KNOWN, "start", "the cast"),
    Head("WORLDBUILDING (full set):", cb.KNOWN, "start", "the world"),
    Head("CURRENT CHAPTER OUTLINE:", cb.WORDS, "start", "the chapter's outline"),
    Head("EARLIER IN THIS CONVERSATION", cb.WIDER, "end", "the earlier conversation"),
    Head("RECENT CONVERSATION TURNS:", cb.TURNS, "end", "earlier messages"),
)


def _head_of(piece: str, table: Sequence[Head]) -> Optional[Head]:
    bare = piece.lstrip("\n")
    for h in table:
        if bare.startswith(h.start):
            return h
    return None


def _entries(body: str) -> List[str]:
    """A roster's entries: each line starting "- " with the indented lines
    under it; any other line (a summary's) is an entry of its own."""
    out: List[str] = []
    for line in body.split("\n"):
        if out and line.startswith((" ", "\t")) and not line.lstrip().startswith("- "):
            out[-1] += "\n" + line
        else:
            out.append(line)
    return out


def piece_part(name: str, piece: str, h: Optional[Head], rank: Optional[int] = None) -> cb.Part:
    """One block as a part (never cut when ``h`` is None)."""
    if h is None:
        return cb.Part(name, piece, cb.NEVER)
    bare = piece.lstrip("\n")
    lead = piece[:len(piece) - len(bare)]
    first, nl, body = bare.partition("\n")
    head = f"{lead}{first}\n" if nl else ""
    r = h.rank if rank is None else rank
    part = cb.Part(name, piece, r, h.label, head=head, keep=h.keep)
    if h.items and r == cb.KNOWN and body.startswith("- "):
        trail = ""
        while body.endswith("\n"):
            body, trail = body[:-1], trail + "\n"
        items = _entries(body)
        if len(items) > 1 and not trail:
            part.items, part.joiner = items, "\n"
    return part


def pieces_parts(pieces: Sequence[str], table: Sequence[Head], joiner: str = "\n",
                 prefix: str = "", ranks: Optional[Dict[str, int]] = None) -> List[cb.Part]:
    """``pieces`` (joined with ``joiner`` they are the text) as parts that join
    with "" into that text, byte for byte: each piece by its heading in
    ``table`` (a piece with none is never cut), the joiner kept after it.
    ``ranks`` moves a heading to another rank (by its ``start``)."""
    out: List[cb.Part] = []
    n = len(pieces)
    for i, piece in enumerate(pieces):
        h = _head_of(piece, table)
        rank = (ranks or {}).get(h.start) if h is not None else None
        part = piece_part(f"{prefix}{i}", piece, h, rank)
        if i < n - 1 and joiner:
            if part.items is not None:
                part.items = part.items[:-1] + [part.items[-1] + joiner]
            part.text += joiner
        out.append(part)
    return out


def split_at(text: str, table: Sequence[Head]) -> List[str]:
    """``text`` cut before each line (after a blank line) that starts with a
    heading of ``table``; joined with "" the pieces are ``text``."""
    starts = sorted({m.start() + 1 for h in table
                     for m in re.finditer(r"\n(?=\n?" + re.escape(h.start) + ")", text)})
    out, at = [], 0
    for s in starts:
        if s > at:
            out.append(text[at:s])
            at = s
    out.append(text[at:])
    return [p for p in out if p]


# ── The reply ───────────────────────────────────────────────────────

_WORDS_ASKED = re.compile(r"\b(\d{2,5}|\d{1,2},\d{3})\s*(?:[-–]|to)?\s*(?:\d{2,5}\s*)?words?\b",
                          re.I)


def words_asked(message: str) -> int:
    """The words a message asks for ("write 800 words", "1,200-word scene"),
    0 when it names none."""
    m = _WORDS_ASKED.search(message or "")
    if not m:
        m = re.search(r"\b(\d{2,5}|\d{1,2},\d{3})-word\b", message or "", re.I)
    if not m:
        return 0
    try:
        return max(50, min(8000, int(m.group(1).replace(",", ""))))
    except ValueError:
        return 0


def reply_for(mode: str, message: str = "", context: Optional[Dict[str, Any]] = None,
              asked: int = 0) -> rb.Reply:
    """What the chat's reply must hold, by the mode. Write mode: the words
    asked for (or about a beat's), three tokens a word, at least 900, as a
    drafted beat's reply; its outline: ``asked`` (one beat's outline, as
    before). The other modes: about 400 words."""
    if mode == "writer":
        if (context or {}).get("writer_output_mode") == "outline":
            return rb.Reply(tokens=int(asked or 1500))
        words = words_asked(message) or WRITE_WORDS
        return rb.Reply(tokens=max(900, words * 3))
    return TALK_REPLY


def words_for(llm: Any, tokens: int) -> int:
    """About how many words of prose ``tokens`` hold."""
    try:
        return max(1, int(tokens / max(0.5, rb.tokens_per_word(llm)) / rb.MARGIN))
    except Exception:
        return max(1, tokens * 3 // 4)


# ── Fitting one request ─────────────────────────────────────────────

@dataclass
class Fitted:
    """A request as it is to be sent."""
    system: Optional[str]
    prompt: str
    history: List[Dict[str, Any]]
    max_tokens: int
    lines: List[str] = field(default_factory=list)
    changed: bool = False
    read: str = ""


def _join(parts: Sequence[cb.Part]) -> str:
    return "".join(p.text for p in parts)


def _render(turns: Sequence[Dict[str, Any]]) -> str:
    return "\n".join(f"{t.get('role', '')}: {t.get('content', '')}" for t in turns)


def _turns_tokens(llm: Any, turns: Sequence[Dict[str, Any]]) -> int:
    return sum(cb.count(llm, str(t.get("content") or "")) + cb.PER_MESSAGE for t in turns)


def fit_request(llm: Any, task: str, reply: rb.Reply, want: int = 0, *,
                system: Optional[str] = "", prompt: str = "",
                history: Optional[Sequence[Dict[str, Any]]] = None,
                system_parts: Optional[Sequence[cb.Part]] = None,
                prompt_parts: Optional[Sequence[cb.Part]] = None,
                chat: str = "", short: Optional[Callable[[int, int], str]] = None) -> Fitted:
    """One chat request fitted to ``llm`` for a reply of ``reply``.

    ``system_parts`` / ``prompt_parts`` (each joining with "" into the text)
    say what may shrink; without them that text is never cut. ``want`` is
    the reply asked before X.11: kept when the whole request fits with it.
    ``chat`` names the chat whose lines and kept summary are used
    (``chat_fit``). ``short(got, need)`` words the line for a reply held
    below the need. Never raises."""
    # the caller's own list when nothing is cut (as before: the same object)
    history = history if isinstance(history, list) else list(history or [])
    sys_text = _join(system_parts) if system_parts is not None else (system or "")
    pr_text = _join(prompt_parts) if prompt_parts is not None else (prompt or "")
    budget = rb.plan(llm, task, reply)
    out = Fitted(sys_text, pr_text, history, budget.reply_tokens)
    if llm is None:
        out.max_tokens = max(budget.reply_tokens, int(want or 0))
        return out
    try:
        return _fit(llm, budget, int(want or 0), out, system_parts, prompt_parts, chat, short)
    except Exception as e:                                  # noqa: BLE001
        print(f"[chat parts] {task}: {e}")
        out.max_tokens = max(budget.reply_tokens, int(want or 0))
        return out


def _fit(llm: Any, budget: rb.Budget, want: int, out: Fitted,
         system_parts: Optional[Sequence[cb.Part]], prompt_parts: Optional[Sequence[cb.Part]],
         chat: str, short: Optional[Callable[[int, int], str]]) -> Fitted:
    from src.ai import chat_fit
    ctx, _src, _known = cb.context_of(llm)
    used = cb.count_messages(llm, out.prompt, out.system, out.history)
    held = 0
    if want and want > budget.reply_tokens:                  # as before, when it fits
        held = min(want, rb.output_limit(llm) or want, max(1, ctx // 2))
        if held > budget.reply_tokens and used <= cb.room(llm, held):
            out.max_tokens = held
            return out
    lines: List[str] = []
    top = max(budget.reply_tokens, held)     # the reply asked before, where what is left allows

    def say_short(got: int) -> None:
        lines.append(short(got, budget.need) if short else
                     REPLY_SHORT.format(got=got, need=budget.need))

    if used <= budget.room:
        if not budget.enough:
            say_short(budget.reply_tokens)
        thinking0 = cb.THINKING if cb.thinks(llm, budget.reply_tokens) else 0
        out.max_tokens = max(budget.reply_tokens,
                             min(top, ctx - ctx // cb.HOLD_BACK - used - thinking0))
        if used > cb.room(llm, out.max_tokens):
            out.max_tokens = budget.reply_tokens
        out.lines = lines
        _say(chat, lines)
        return out
    s_parts = [cb.Part(**vars(p)) for p in (system_parts or
                                            [cb.Part("s fixed", out.system or "", cb.NEVER)])]
    p_parts = [cb.Part(**vars(p)) for p in (prompt_parts or
                                            [cb.Part("p fixed", out.prompt, cb.NEVER)])]
    for p in s_parts:
        p.name = "s:" + p.name
    for p in p_parts:
        p.name = "p:" + p.name
    limit_all = ctx - ctx // cb.HOLD_BACK
    least = cb.count_messages(llm, "".join(p.text for p in p_parts if p.rank == cb.NEVER),
                              "".join(p.text for p in s_parts if p.rank == cb.NEVER), None)
    if least + min(budget.reply_tokens, cb.MIN_REPLY) > limit_all:
        return out          # nothing can make it fit: the last guard says so, nothing else sent
    reply = budget.reply_tokens
    thinking = cb.THINKING if cb.thinks(llm, reply) else 0
    if least + reply + thinking > limit_all:
        # the instructions and a reply this size do not both fit: the prompt
        # keeps its least and up to half of what is left; the reply the rest
        spare = max(0, limit_all - thinking - least)
        reply = min(reply, max(cb.MIN_REPLY, spare - spare // 2))
    room = cb.room(llm, reply) if reply != budget.reply_tokens else budget.room
    history = list(out.history)
    others = used - cb.count_messages(llm, "", None, history) + cb.PER_MESSAGE
    if history and others + _turns_tokens(llm, history) > room:
        # a quarter of the room, or a third of what the instructions leave
        turns_room = max(room - others, min(int(room * TURNS_SHARE), max(0, room - least) // 3))
        history, how = cb.compact_chat(history, turns_room, llm,
                                       summarise=chat_fit._summariser(llm) if chat else None,
                                       store=chat_fit.store(chat) if chat else None)
        if "summarised" in how and chat:
            chat_fit._say(chat, cb.SUMMARISED_LINE, "said_summarised")
        elif how and chat:
            chat_fit._say(chat, chat_fit.LEFT_OUT_LINE, "said_left_out")
    extra = _turns_tokens(llm, history) + cb.PER_MESSAGE
    fitted = cb.fit(s_parts + p_parts, room, llm, joiner="", extra_tokens=extra)
    sys_text = "".join(p.text for p in fitted.parts if p.name.startswith("s:"))
    pr_text = "".join(p.text for p in fitted.parts if p.name.startswith("p:"))
    used = cb.count_messages(llm, pr_text, sys_text, history)
    if used > room and history:                              # the turns, all the way down
        left = max(0, room - (used - _turns_tokens(llm, history)))
        history, _how = cb.compact_chat(history, left, llm)
        used = cb.count_messages(llm, pr_text, sys_text, history)
    out.system = sys_text if out.system is not None else None
    out.prompt, out.history, out.changed = pr_text, history, fitted.changed
    out.read = fitted.read
    left = limit_all - used - thinking
    if left >= cb.MIN_REPLY:               # the reply is what the prompt leaves, up to the need
        reply = min(top, left)
        if reply > budget.reply_tokens and used > cb.room(llm, reply):
            reply = min(budget.reply_tokens, left)
    if reply < budget.need:
        say_short(reply)
    out.max_tokens = reply
    if fitted.read:
        what = next((p.label for p in fitted.parts if p.rank == cb.WORDS and p.label),
                    "the text")
        lines.insert(0, READ.format(what=what, read=fitted.read))
    shortened = [x for x in fitted.left_out]
    if shortened:
        lines.insert(0, SHORTENED.format(what="; ".join(shortened)))
    out.lines = lines
    _say(chat, lines)
    return out


def _say(chat: str, lines: Sequence[str]) -> None:
    if not chat:
        return
    from src.ai import chat_fit
    for line in lines:
        chat_fit._say(chat, line)


# ── The Assistant (ChatWorker) ──────────────────────────────────────

_SUMMARY = re.compile(r"=== CONTEXT SUMMARY \(read this first\) ===\n.*?\n\n(?==== DETAILED CONTEXT)",
                      re.S)
_BRIEF_HEAD = "RESEARCH BRIEF (written by a"


def chat_parts(system: str, pieces: Optional[Sequence[str]], mode: str,
               has_brief: bool = False) -> Optional[List[cb.Part]]:
    """The Assistant's system prompt as parts (joining with "" into it), or
    None when its context blocks cannot be found in it."""
    if not pieces:
        return None
    context = "\n".join(pieces)
    at = system.find(context)
    if at < 0 or not context:
        return None
    ranks: Dict[str, int] = {}
    if mode == "plot":                                  # the plot is Plot mode's subject
        ranks.update({h: cb.KNOWN for h in _PLOT_BLOCKS})
    if mode == "writer" and has_brief:                  # the brief distils the rosters
        ranks.update({"MAIN CHARACTERS:": cb.WIDER, "WORLDBUILDING:": cb.WIDER})
    parts: List[cb.Part] = []
    head = system[:at]
    m = _SUMMARY.search(head)
    if m:
        parts.append(cb.Part("lead", head[:m.start()], cb.NEVER))
        parts.append(cb.Part("summary", m.group(0), cb.WIDER, "the context summary"))
        parts.append(cb.Part("lead 2", head[m.end():], cb.NEVER))
    else:
        parts.append(cb.Part("lead", head, cb.NEVER))
    parts += pieces_parts(pieces, CHAT, "\n", "c", ranks)
    tail = system[at + len(context):]
    b = tail.find(_BRIEF_HEAD)
    if b >= 0:
        start = tail.find("\n", tail.find("\n", b) + 1) + 1    # after its "=====" line
        ends = [x for x in (tail.find("\n\n" + "=" * 60, start),
                            tail.find("\n\nIMPORTANT: Write prose", start)) if x >= 0]
        end = min(ends) if ends else len(tail)
        if 0 < start < end:
            parts.append(cb.Part("tail", tail[:start], cb.NEVER))
            parts.append(cb.Part("brief", tail[start:end], cb.KNOWN, "the research brief",
                                 keep="start"))
            tail = tail[end:]
    parts.append(cb.Part("tail end", tail, cb.NEVER))
    return [p for p in parts if p.text]


def fit_chat(worker: Any, llm: Any, mode: str, message: str, system: str,
             history: Sequence[Dict[str, Any]], max_tokens: int, setting: int = 0,
             context: Optional[Dict[str, Any]] = None) -> Tuple[str, List[Dict[str, Any]], int]:
    """(the system prompt, the earlier turns, the reply) for the Assistant's
    request, fitted to ``llm``. ``max_tokens`` is the reply asked before
    X.11; ``setting`` the writer's own figure (Settings ▸ AI). Write mode's
    prose asks for its need, raised by the setting when set above it.
    ``OLD_WAY``: ``chat_fit.fit_history`` and the reply as before."""
    from src.ai import chat_fit
    context = context or {}
    if OLD_WAY:
        system, history = chat_fit.fit_history(llm, message, system, list(history or []),
                                               max_tokens, "assistant")
        return system, history, max_tokens
    prose = mode == "writer" and context.get("writer_output_mode") != "outline"
    reply = reply_for(mode, message, context, max_tokens)
    want = int(setting or 0) if prose else int(max_tokens or 0)
    short = None
    if prose:
        def short(got: int, need: int) -> str:
            return WRITE_SHORT.format(words=words_for(llm, got))
    pieces = getattr(worker, "_context_pieces", None)
    parts = chat_parts(system, pieces, mode, bool(context.get("writer_research_brief")))
    got = fit_request(llm, "general", reply, want, system=system, prompt=message,
                      history=history, system_parts=parts, chat="assistant", short=short)
    return got.system or "", got.history, got.max_tokens


#: Tiers from the fullest instructions to the shortest.
_TIERS = ("frontier", "large", "mid", "small")
#: The most of the window a tier's instructions may take: the rest is for
#: the chapter, what the app knows and found, and the reply.
INSTRUCTIONS_SHARE = 0.6
HELD_LINE = ("This model's context is too small for the full instructions of its prompt "
             "size ({was}, in Settings ▸ Models), so it was given the shorter ones.")


def actions_wanted(mode: str, tier: str, message: str) -> bool:
    """Whether the Assistant's request carries the PROJECT ACTIONS block
    (about 2,600 tokens). Every mode but Write, as before; a small-tier
    model only when the message asks to add, keep or change something, as
    A.9 does for the create tags (on 8,192 tokens the block alone left no
    room for the chapter). ``OLD_WAY``: every mode but Write."""
    if mode == "writer":
        return False
    if OLD_WAY or tier != "small":
        return True
    from src.ai import prompt_bank
    return prompt_bank.asks_to_add(message)


def instructions(llm: Any, tier: str, mode: str, context: Dict[str, Any],
                 message: str) -> int:
    """Tokens of the Assistant's instructions for ``mode`` at ``tier``: its
    prompt, the lookup tools, the actions and the house rules."""
    from src.ai import house_rules, prompt_bank, tool_registry as tr
    from src.ai.project_lookup import LOOKUP_TOOLS_PROMPT_BLOCK
    bits = [prompt_bank.chat_system(mode, tier, context.get("writer_output_mode") or "",
                                    message) or "",
            house_rules.block("writer" if mode == "writer" else "chat", tier,
                              context.get("_project"))]
    if mode in ("writer", "chapter_focus", "plot", "worldbuilding"):
        bits.append(tr.doc(tr.names("lookups"), tier, "LOOKUP TOOLS",
                           full_block=LOOKUP_TOOLS_PROMPT_BLOCK))
    if actions_wanted(mode, tier, message):
        from src.ai.chat_actions import ACTIONS_PROMPT_BLOCK
        bits.append(ACTIONS_PROMPT_BLOCK)
    return cb.count(llm, "\n\n".join(b for b in bits if b))


def tier_held(llm: Any, tier: str, mode: str, context: Optional[Dict[str, Any]] = None,
              message: str = "") -> str:
    """The tier whose wording the Assistant uses: ``tier`` (the writer's
    choice, or what the model is), unless the model's known context cannot
    hold that tier's instructions in :data:`INSTRUCTIONS_SHARE` of it, beside
    the material and the reply; then the next shorter one that does (said in
    the chat). The
    window decides how much (X5): here the full instructions alone would
    not fit. ``OLD_WAY``: ``tier``."""
    if OLD_WAY or tier not in _TIERS:
        return tier
    try:
        ctx, _src, known = cb.context_of(llm)
        if not known:
            return tier
        context = context or {}
        most = int((ctx - ctx // cb.HOLD_BACK) * INSTRUCTIONS_SHARE)
        for t in _TIERS[_TIERS.index(tier):]:
            if instructions(llm, t, mode, context, message) <= most:
                if t != tier:
                    from src.ai import chat_fit
                    chat_fit._say("assistant", HELD_LINE.format(was=tier.capitalize()))
                return t
        return tier
    except Exception as e:                                  # noqa: BLE001
        print(f"[chat parts] tier: {e}")
        return tier


# ── The Plot assistant (plot_manager._ask_plot_ai) ──────────────────

def fit_plot(llm: Any, prompt: str, system: str, history: Sequence[Dict[str, Any]],
             want: int = 1500, chat: str = "plot") -> Tuple[str, List[Dict[str, Any]], int]:
    """(the user block, the earlier turns, the reply) for the Plot assistant,
    fitted to ``llm``: its blocks as parts, the open chapter cut last.
    ``OLD_WAY``: as before (``chat_fit.fit_history``, 1,500 tokens)."""
    from src.ai import chat_fit
    if OLD_WAY:
        _sys, history = chat_fit.fit_history(llm, prompt, system, history if isinstance(
            history, list) else list(history or []), want, chat)
        return prompt, history, want
    pieces = split_at(prompt, PLOT)
    parts = [piece_part(f"b{i}", p, _head_of(p, PLOT)) for i, p in enumerate(pieces)]
    got = fit_request(llm, "plot", PLOT_REPLY, want, system=system, prompt=prompt,
                      history=history, prompt_parts=parts, chat=chat)
    return got.prompt, got.history, got.max_tokens


# ── The chapter planner (ChapterPlannerWidget._run_ai_request) ──────

PLANNER_WANT = 4000
_PROSE_HEAD = "Chapter prose (the actual text"
_ROSTER_HEAD = "MAIN CHARACTERS (full roster):"


def planner_model() -> Any:
    """The model the planner's request goes to (the Plot task's, as its
    handler chooses it), else a stand-in with the Plot model's known room."""
    try:
        from src.ai import task_model
        m = task_model.chosen("plot")
        if m is not None:
            return m
    except Exception:
        pass
    return cb.task_model_room("plot")


def planner_prose(content: str) -> str:
    """The chapter's prose for the planner: all of it (``fit_planner`` keeps
    its opening and close when the model's room is short). ``OLD_WAY``: the
    first 3,000 and last 2,500 characters of a long chapter, as before."""
    if not OLD_WAY or len(content) <= 6000:
        return content
    wc = len(content.split())
    return (f"{content[:3000].rstrip()}\n\n... [middle of chapter elided, ~{wc - 1000} "
            f"words omitted] ...\n\n{content[-2500:].lstrip()}")


def fit_planner(blocks: Sequence[str], prompt: str, llm: Any = None) -> str:
    """The planner's context blocks joined with blank lines, fitted to the
    model the request goes to (the chapter's prose cut last, its opening
    and close kept); lines for the planner's chat say what was shortened.
    ``OLD_WAY``: ``chat_fit.fit_parts`` to the Plot model's room."""
    from src.ai import chat_fit
    if OLD_WAY:
        return chat_fit.fit_parts(list(blocks), prompt, cb.task_model_room("plot"),
                                  PLANNER_WANT, "planner")
    llm = llm if llm is not None else planner_model()
    parts: List[cb.Part] = []
    n = len(blocks)
    for i, block in enumerate(blocks):
        tail = "\n\n" if i < n - 1 else ""
        at = block.find(_PROSE_HEAD)
        if at >= 0:
            line_end = block.find("\n", at)
            if line_end > 0:
                parts.append(cb.Part(f"b{i}", block[:line_end + 1], cb.NEVER))
                parts.append(cb.Part(f"b{i} prose", block[line_end + 1:] + tail, cb.WORDS,
                                     "the chapter"))
                continue
        h = _head_of(block, PLANNER)
        if h is not None and h.start == _ROSTER_HEAD and "\n" in block:
            # the planner's instructions name the roster: its heading stays
            # when the cast itself is cut (4,096 tokens)
            first, _nl, body = block.partition("\n")
            parts.append(cb.Part(f"b{i}", first + "\n", cb.NEVER))
            parts.append(cb.Part(f"b{i} cast", body + tail, cb.KNOWN, h.label,
                                 keep=h.keep))
            continue
        part = piece_part(f"b{i}", block + tail, h)
        if h is not None and h.rank == cb.TURNS:     # the recent turns: as text, its end kept
            part.rank, part.keep = cb.WIDER, "end"
        parts.append(part)
    frame = f"\n\n{'=' * 60}\n\n{prompt}"
    whole = "".join(p.text for p in parts)
    got = fit_request(llm, "plot", PLOT_REPLY, PLANNER_WANT, system="",
                      prompt=whole + frame,
                      prompt_parts=parts + [cb.Part("frame", frame, cb.NEVER)], chat="planner")
    return got.prompt[:len(got.prompt) - len(frame)] if got.prompt.endswith(frame) else whole


def planner_reply(llm: Any, prompt: str) -> int:
    """The planner's reply: 4,000 tokens as before when the request fits with
    them, else what its suggestions need (held to the model)."""
    if OLD_WAY:
        return PLANNER_WANT
    got = fit_request(llm, "plot", PLOT_REPLY, PLANNER_WANT, system="", prompt=prompt)
    return got.max_tokens


# ── What the message names, when a summary stands for the rest (B18) ──

def named_cards(project: Any, message: str, chapter_focused: bool,
                edges: Optional[Callable[..., str]] = None) -> Tuple[str, str]:
    """(character cards, world lines) for the people and places the message
    names, written as the chat writes them when no project summary exists;
    ("", "") when it names none."""
    chars, world = [], []
    low = (message or "").lower()
    if not low or project is None:
        return "", ""

    def named(x: Any) -> bool:              # as context_plan.Plan.named_first reads a name
        name = str(getattr(x, "name", "") or "").strip().lower()
        return len(name) >= 3 and re.search(
            rf"(?<![\w]){re.escape(name)}(?![\w])", low) is not None

    def ties(kind: str, x: Any) -> str:
        try:
            return edges(kind, getattr(x, "id", "")) if edges else ""
        except Exception:
            return ""

    for char in getattr(project, "characters", None) or []:
        if not named(char):
            continue
        info = f"- {char.name} ({char.character_type})"
        if chapter_focused:
            if char.personality:
                info += f"\n  Personality: {char.personality[:200]}"
            if getattr(char, "personality_traits", None):
                info += f"\n  Traits: {', '.join(char.personality_traits)}"
            if getattr(char, "speaking_style", None):
                info += f"\n  Speech: {char.speaking_style[:100]}"
            if getattr(char, "motivations", None):
                info += f"\n  Motivations: {char.motivations[:100]}"
            if getattr(char, "fears", None):
                info += f"\n  Fears: {char.fears[:100]}"
            if getattr(char, "emotional_baseline", None):
                info += f"\n  Baseline mood: {char.emotional_baseline}"
            if getattr(char, "personality_arc", None):
                latest = char.personality_arc[-1]
                if latest.emotional_state:
                    info += (f"\n  Current state (Ch{latest.chapter_number}): "
                             f"{latest.emotional_state}")
        elif char.personality:
            info += f": {char.personality[:100]}"
        t = ties("character", char)
        if t:
            info += f"\n  Ties: {t}"
        chars.append(info)
    wb = getattr(project, "worldbuilding", None)
    for kind, label in (("faction", "factions"), ("place", "places")):
        for x in getattr(wb, label, None) or []:
            if not named(x):
                continue
            desc = (x.description[:100] if getattr(x, "description", "") else "")
            line = f"  - {x.name}: {desc}"
            t = ties(kind, x)
            if t:
                line += f"  [ties: {t}]"
            world.append(line)
    return "\n".join(chars), "\n".join(world)


def with_named(context: Dict[str, Any], project: Any, message: str, chapter_focused: bool,
               edges: Optional[Callable[..., str]] = None) -> None:
    """B18: when a project summary stands for the characters and the world,
    the cards of those the message names are added after it, so a minor
    character asked about is never left to the summary's first few. Nothing
    changes when the message names none. ``OLD_WAY``: nothing added."""
    if OLD_WAY:
        return
    try:
        chars, world = named_cards(project, message, chapter_focused, edges)
    except Exception as e:                                  # noqa: BLE001
        print(f"[chat parts] named cards: {e}")
        return
    if chars:                               # first, so they are the last to be cut
        base = context.get("characters") or ""
        context["characters"] = chars + ("\n" + base if base else "")
    if world:
        base = context.get("worldbuilding") or ""
        context["worldbuilding"] = world + ("\n" + base if base else "")


# ── What is found: the room the budget gives it ─────────────────────

#: World word: 5 to 8 suggestions, each a word and a short reason, and the
#: speaker's line (X.11, brief item 7).
WORLD_WORD_REPLY = rb.Reply(items=8, per_item=40, format=60)
#: The character's arc: four lines, a few short quotes (X.11, item 8).
ARC_REPLY = rb.Reply(words=150, format=30)


def held_reply(llm: Any, reply: rb.Reply, want: int, prompt: str, system: str = "") -> int:
    """A short reply (a list, a few lines): ``want`` (the figure before X.11) when the request fits
    with it, else what the model leaves, never below what ``reply``'s items
    need where the model can give it. The prompt is never cut here.
    ``OLD_WAY``: ``want``."""
    if OLD_WAY or llm is None:
        return int(want)
    try:
        return fit_request(llm, "worldbuilding", reply, want, system=system,
                           prompt=prompt).max_tokens
    except Exception:
        return int(want)


def found_room(mode: str, figure: int) -> int:
    """Tokens of found context for the chat in ``mode``: today's figure held
    to the share of the room the chat's model leaves (read from Settings
    without building it); the figure itself when that model's context is
    not known. ``OLD_WAY``: the figure."""
    if OLD_WAY:
        return int(figure)
    try:
        from src.ai.retrieval import tasks
        task = {"writer": "rephrase", "chapter_focus": "plot", "plot": "plot"}.get(mode,
                                                                                 "general")
        known = cb.task_model_room(task)
        return tasks.room("chat", known, int(figure)) if known is not None else int(figure)
    except Exception:
        return int(figure)
