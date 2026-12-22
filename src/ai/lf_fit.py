"""The older long-form writer's requests fitted to the model (piece X.9).

``long_form_writer_agent`` plans a chapter, then writes it beat by beat,
each request carrying 3,448 characters of lookup instructions in its
system prompt. Before X.9 the plan asked for 2,000 tokens and the beats
for their words × 2.2, and the prompt took what it took. Here the reply
is decided first (the plan by its beats, a beat by its words), the
system prompt with the lookup instructions is counted as instructions,
and the prompt's blocks are fitted to what is left as ranked parts. A
request that fits is sent as before.

No Qt here.
"""

from __future__ import annotations

from typing import Any, Callable, List, Sequence

from src.ai import context_budget as cb
from src.ai import request_budget as rb
from src.ai import request_fit

PER_POINT = 120            #: tokens: one plot point's JSON (title, description, stage, …)
PLAN_FORMAT = 260          #: the plan's own fields around its plot points
PLAN_REPLY = 2000          #: the plan's reply before X.9, asked when there is room

#: The plan's blocks by their first words: rank and which end to keep.
PLAN_RANKS = {
    "USER INSTRUCTIONS:": cb.NEVER,
    "MODE:": cb.NEVER,
    "PROJECT PROSE PROFILE:": (cb.WIDER, "start"),
    "WHAT A READER OF THE GENRE EXPECTS": (cb.WIDER, "start"),
    "CHAPTER CONTEXT:": (cb.KNOWN, "start"),
    "PROJECT PLOT SCAFFOLD:": (cb.WIDER, "start"),
    "EXISTING PROSE": (cb.KNOWN, "end"),
    "OUTPUT FORMAT": cb.NEVER,
}
#: A beat's blocks.
BEAT_RANKS = {
    "CHAPTER CONSTRAINTS:": cb.NEVER,
    "RUNNING SYNOPSIS": (cb.KNOWN, "end"),
    "ADJACENT BEATS:": (cb.KNOWN, "start"),
    "THIS BEAT:": cb.NEVER,
    "RELEVANT BACKGROUND:": (cb.WIDER, "start"),
    "IMMEDIATELY-PRIOR PROSE": (cb.KNOWN, "end"),
    "Now write the prose": cb.NEVER,
}


def points_wanted(chapter: Any, target_points: int = 0) -> int:
    """The plot points a plan will hold: those asked for, else the
    chapter's planned events, else six."""
    if target_points:
        return int(target_points)
    events = list(getattr(getattr(chapter, "planning", None), "events", None) or [])
    return max(3, min(30, len(events) or 6))


def plan_request(llm: Any, blocks: Sequence[str], system: str, points: int) -> request_fit.Shaped:
    reply = rb.Reply(per_item=PER_POINT, items=max(1, int(points)), format=PLAN_FORMAT)
    return request_fit.shape(llm, "older long-form writer: plan", reply,
                             request_fit.parts_of(blocks, PLAN_RANKS), system=system,
                             want=PLAN_REPLY)


def plan_line(shaped: request_fit.Shaped) -> str:
    """What the writer is told of the plan's request: what was left out,
    and when the model's longest reply is shorter than the plan needs."""
    bits = [shaped.line()] if shaped.line() else []
    b = shaped.budget
    if not b.enough:
        bits.append(f"The model's longest reply ({b.reply_tokens:,} tokens) is shorter than "
                    f"this plan needs (about {b.need:,}), so it was carried on where it was "
                    "cut; a model with a longer reply for Writing, in Settings ▸ Task "
                    "Routing, gives the whole plan in one reply.")
    return " ".join(bits)


def beat_request(llm: Any, blocks: Sequence[str], system: str, want: int) -> request_fit.Shaped:
    return request_fit.shape(llm, "older long-form writer: write", rb.Reply(tokens=int(want)),
                             request_fit.parts_of(blocks, BEAT_RANKS), system=system,
                             want=int(want))


def found(search: Callable[..., str], query: str, kinds: List[str], llm: Any) -> str:
    """The beat's search, its room from the budget (``retrieval.tasks.room``
    for the beat, held to the model's window); a search that takes no
    room is asked as before."""
    try:
        from src.ai.retrieval import tasks as rt
        room = rt.room("beat", llm)
    except Exception:                                       # noqa: BLE001
        room = None
    if room is not None:
        try:
            return search(query, kinds, room_tokens=room)
        except TypeError:                                    # a search with no room to take
            pass
    return search(query, kinds)


# ── X.12: its system prompts in the bank, with the house rules (P6) ─────

#: The house rules' task of each request: the plan is planning (the rules
#: for every task); a beat is prose, as the drafting flow's beat.
RULES_TASK = {"plan": "lf_plan", "execute": "long_form"}


def register(plan: str, execute: str) -> None:
    """The writer's two system prompts in the prompt bank (``lf.plan``,
    ``lf.execute``), registered from where they are written."""
    from src.ai import prompt_bank
    prompt_bank.register("lf.plan", plan)
    prompt_bank.register("lf.execute", execute)


_NOT_FICTION = (("You are a senior fiction editor planning a chapter rewrite for a long-form "
                 "novel.", "You are a senior editor planning a chapter rewrite for a long-form "
                 "{label}."),
                ("You are a long-form fiction writer drafting one scene-beat of a chapter.",
                 "You are a long-form writer drafting one beat of a chapter."))


def system(which: str, old: str, llm: Any, project: Any, lookup_block: str) -> str:
    """The plan's (``which`` "plan") or a beat's ("execute") system prompt
    with the lookup instructions. With the mend ``bank`` on (X.12): the
    bank's version, the house rules of its task, the lookup instructions
    for the model's tier (the chat's short ones for a small or mid model),
    and for any kind but a Novel its own words and form; else ``old`` with
    the full lookup instructions, as before."""
    from src.ai import prompt_mends as pm
    if not pm.on("bank"):
        return f"{old}\n\n{'=' * 60}\n{lookup_block}"
    from src.ai import house_rules, prompt_bank, research_fit
    tier = research_fit.tier_of(llm)
    text = prompt_bank.get(f"lf.{which}", tier, old)
    if not pm.novel(project):
        try:
            from src.models import project_kind as pk
            label = pk.label(pk.kind_of(project)).lower()
        except Exception:
            label = "work"
        for a, b in _NOT_FICTION:
            text = text.replace(a, b.format(label=label))
        form = pm.form_line(project) if which == "execute" else ""
        if form:
            text = text.replace("\nOUTPUT: prose only.", f"\nFORM: {form}\n\nOUTPUT: "
                                f"{pm.what_is_written(project)} only.")
    text = pm.say(project, house_rules.with_rules(text, RULES_TASK[which], tier, project))
    # the lookup tools' own names and categories ("chapter") are never swapped
    # (S.16: their notes in the kind's words with ``kind_chats``, the names kept)
    from src.ai import chat_kind
    return f"{text}\n\n{'=' * 60}\n{chat_kind.tools(project, research_fit.lookup_block(tier, lookup_block))}"
