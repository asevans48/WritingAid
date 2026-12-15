"""Critique this passage, fitted to the model (piece X.10, item 6, finding
B14).

Before X.10 the passage critique asked for 1,800 tokens whatever the
passage's length, for a critique and three or four whole rewrites of it, and
sent its fourteen sections of story notes whole: a long passage's last
rewrite was cut (and read as whole), and a small model refused the request.
Here (``critique_passage`` calls :func:`first` and :func:`more`):

* the reply is planned from the passage's length and the rewrites asked
  for (:func:`reply`); 1,800 tokens as before when that is more and the
  model can give it;
* when one reply cannot hold them all, the first request still asks for
  the critique in its own format, and the rewrites it could not hold are
  asked for **one a request** (the existing top-up prompt, one at a time);
* a cut reply's last rewrite is dropped, never read as a whole one
  (:func:`drop_cut`), and asked for again;
* the prompt's slices are parts: the story notes (outline, plot, earlier
  chapters, characters, world, what was found…) shrink first, then the
  text before the passage keeps its end and the text after its opening;
  the passage, the instructions and the format are never cut.

The prompt's words are unchanged (X.13). No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional

from src.ai import check_room
from src.ai import context_budget as cb
from src.ai import request_budget as rb

TASK = "passage critique"
#: X2: the request before X.10, for comparison.
OLD_WAY = False
WANT = 1800
#: Words beside the rewrites: what works, what doesn't, order and flow, and
#: a WHY line for each rewrite.
NOTES_WORDS, WHY_WORDS = 250, 30
ONE_EACH = ("One reply from this model cannot hold every rewrite, so they are asked for one "
            "a request. A model with a longer reply, in Settings ▸ Task Routing, writes them "
            "in one.")
#: The top-up rounds when the rewrites are asked for one a request.
MOST_ROUNDS = 4

#: Story notes, shortened first; the order is their place in the prompt.
_NOTES = ("STORY MEMORY", "STYLE SHEET", "STORY OUTLINE", "PLOT", "HOW THESE CHARACTERS TALK",
          "WHAT'S BETWEEN THE SPEAKERS", "EARLIER CHAPTERS", "THIS CHAPTER",
          "WHERE WE ARE IN THE SCENE", "CHARACTERS IN THIS PASSAGE",
          "WORLDBUILDING IN THIS PASSAGE", "OTHER RELATED PROJECT NOTES",
          "THE GENRE (questions, not rules)", "THE AUTHOR'S TASTE")


@dataclass
class First:
    raw: str
    cut: bool = False
    one_each: bool = False           #: the rewrites the reply could not hold, one a request
    max_tokens: int = WANT
    left_out: List[str] = field(default_factory=list)   #: sentences for the writer


def rewrites_wanted(ctx: Any) -> int:
    from src.ai import passage_critique as pc
    return pc.NUM_SUGGESTIONS + (1 if getattr(ctx, "show_feeling", None) else 0)


def reply(ctx: Any, count: Optional[int] = None) -> rb.Reply:
    """The critique's reply: the notes, and ``count`` rewrites of the
    passage's length (each "about the same length", a little more for the
    expanded one) with a WHY line each."""
    words = len((getattr(ctx, "passage", "") or "").split())
    n = rewrites_wanted(ctx) if count is None else count
    return rb.Reply(words=NOTES_WORDS + n * (int(words * 1.1) + WHY_WORDS))


def one_reply(ctx: Any) -> rb.Reply:
    """One rewrite and its WHY line."""
    words = len((getattr(ctx, "passage", "") or "").split())
    return rb.Reply(words=int(words * 1.1) + WHY_WORDS)


def _spans(ctx: Any) -> List[check_room.Span]:
    spans: List[check_room.Span] = []
    for title, body in ctx.sections():
        body = (body or "").strip()
        if not body or title not in _NOTES:
            continue
        spans.append(check_room.Span(body, cb.KNOWN, keep="start", label=title.lower()))
    before = ctx.before if hasattr(ctx, "before") else ""
    after = ctx.after if hasattr(ctx, "after") else ""
    if before:
        spans.append(check_room.Span(before, cb.WIDER, keep="end",
                                     label="the text before the passage"))
    if after:
        spans.append(check_room.Span(after, cb.WIDER, keep="start",
                                     label="the text after the passage"))
    return spans


def first(llm: Any, ctx: Any, focus: str, system: str) -> First:
    """The critique's first request, fitted; its reply planned from the
    passage. Never raises for the fitting (the model's own error does)."""
    from src.ai import model_room
    from src.ai import passage_critique as pc
    prompt = pc.build_prompt(ctx, focus)
    if OLD_WAY:
        return First(llm.generate_text(prompt, system, max_tokens=WANT, temperature=0.7))
    one_each = False
    try:
        shaped = check_room.fit_prompt(llm, TASK, reply(ctx), prompt, _spans(ctx),
                                       system=system, want=WANT)
        if not shaped.budget.enough or not shaped.fits:
            # one reply cannot hold every rewrite: the critique and one rewrite
            # first, the others one a request (``more``)
            one_each = True
            shaped = check_room.fit_prompt(llm, TASK, reply(ctx, 1), prompt, _spans(ctx),
                                           system=system, want=WANT)
    except Exception as e:                                  # noqa: BLE001
        print(f"[passage fit] {e}")
        return First(llm.generate_text(prompt, system, max_tokens=WANT, temperature=0.7))
    sent = prompt
    left: List[str] = []
    if shaped.changed and shaped.fits:
        sent = shaped.prompt
        left = list(shaped.left_out)
    tokens = shaped.max_tokens
    raw = llm.generate_text(sent, system, max_tokens=tokens, temperature=0.7)
    raw = raw if isinstance(raw, str) else str(raw or "")
    got = check_room.held(llm, tokens, sent, system)
    finish = model_room.finish_of(llm)
    need = shaped.budget.need
    short = got < max(need, 1)
    cut = model_room.cut(raw, finish, got) if not short else (
        finish == "length" or (not finish and model_room.looks_cut(raw)))
    cut = bool(cut) and not raw.startswith("Error generating text:")
    notes = ["Left out to fit the model: " + "; ".join(left) + "."] if left else []
    if one_each or short:
        notes.append(ONE_EACH)
    if cut:
        notes.append(check_room.REPLY_CUT.format(got=got or tokens))
    return First(raw, cut, one_each=one_each or short, max_tokens=tokens, left_out=notes)


def drop_cut(result: Any) -> Any:
    """A cut reply's last rewrite is not a whole one: it is dropped (and so
    asked for again)."""
    if getattr(result, "suggestions", None):
        result.suggestions = result.suggestions[:-1]
    return result


def more(llm: Any, ctx: Any, have: List[Any], wanted: int, one_each: bool,
         system: str = "") -> List[Any]:
    """The rewrites still wanted: all in one request as before, or, when one
    reply cannot hold them, one a request (each its own reply). ``system``
    (X.13): the first call's rules; the bare prompt when not given."""
    from src.ai import passage_critique as pc
    system = system or pc.SYSTEM_PROMPT
    if not one_each or OLD_WAY:
        return pc.parse_critique(llm.generate_text(
            pc.build_more_prompt(ctx, have, wanted), system,
            max_tokens=1200, temperature=0.8)).suggestions[:wanted]
    budget = rb.plan(llm, TASK, one_reply(ctx))
    got: List[Any] = []
    for _ in range(min(wanted, MOST_ROUNDS)):
        raw = llm.generate_text(pc.build_more_prompt(ctx, list(have) + got, 1),
                                system, max_tokens=budget.reply_tokens,
                                temperature=0.8)
        raw = raw if isinstance(raw, str) else str(raw or "")
        if raw.startswith("Error generating text:"):
            break
        extra = pc.parse_critique(raw).suggestions[:1]
        if not extra:
            break
        got += extra
    return got
