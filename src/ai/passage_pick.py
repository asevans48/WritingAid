"""The model's pick among the places the chat asks about (A.47, 5 Dec).

The rules (``passage_ref``) stay the finder. When they are not sure which
passage a description means, the chat asks with up to three places
(A.42); this module asks the chat's model which paragraph is meant, and
puts that paragraph first among the places, marked as the model's pick.
Nothing is taken without the writer's click (the writer's answer to
A.46 (c)).

The model quotes the sentence that shows what the writer describes; the
quote is placed anywhere in a paragraph (quotation marks and case aside),
and a quote running into the next paragraph takes both. Measured 5 Dec
on the ten descriptions: Gemma 4 and the server's model 10 of 10 each
(asking for "the first eight words of the paragraph", the server's model
had found 7).

No Qt. Only a description that is not sure is ever sent: a selection, a
quote, a place said plainly and a beat never reach a model.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple

from src.ai import passage_ref as pr

SYSTEM = ("You find the passage a writer means in their chapter. Quote, exactly as written in "
          "the chapter, the one sentence that best shows what they describe, and nothing else. "
          "If no part of the chapter fits, reply NONE.")
from src.ai import prompt_standard as _ps                      # noqa: E402
_ps.register("passage.pick", SYSTEM)                          # S.21: in the bank
# 5 Dec, after A.47: the first way ("the first eight words of the paragraph they mean")
# had the server's model quote the paragraph next to the right one 3 times in 10 (on a
# hard-wrapped chapter); quoting the sentence itself: 9, then 10 with the quote's end
# placed too (a sentence running into the next paragraph takes both).
#: The shortest reply that can be placed with confidence.
LEAST_CHARS = 12
#: Room kept for the reply and the system prompt, in tokens.
SPARE = 400
MARK = "the model's pick"

_QUOTES = re.compile(r"[“”‘’\"']")


def wanted(ref: Optional[pr.Ref]) -> bool:
    """True for a description the rules are not sure of, with places to ask."""
    return (ref is not None and not ref.sure and ref.how == "described"
            and bool(ref.choices))


def _bare(s: str) -> str:
    return " ".join(_QUOTES.sub("", s or "").split()).lower()


def _one(words: str, text: str) -> Optional[Tuple[int, int]]:
    """The one paragraph of ``text`` holding ``words`` (quotation marks,
    spacing and case aside), or None (not found, too short, or in two)."""
    key = _bare(words)
    key = key[:max(LEAST_CHARS, len(key) - 4)]
    if len(key) < LEAST_CHARS:
        return None
    hits = [(a, b) for a, b in pr.paragraphs(text) if key in _bare(text[a:b])]
    return hits[0] if len(hits) == 1 else None          # two paragraphs hold it: not sure


def place(reply: str, text: str) -> Optional[Tuple[int, int]]:
    """Where the model's quote is: from the paragraph holding its first
    words to the one holding its last (at most :data:`pr.CHOICES`
    paragraphs), or the one of them that can be placed. None when neither
    can be placed with confidence."""
    words = (reply or "").strip().split()
    if not words or " ".join(words).strip(" .").upper() == "NONE":
        return None
    start = _one(" ".join(words[:8]), text)
    end = _one(" ".join(words[-8:]), text) if len(words) > 8 else None
    if start and end and end[0] >= start[0]:
        paras = pr.paragraphs(text)
        i, j = paras.index(start), paras.index(end)
        if j - i < pr.CHOICES:
            return (start[0], end[1])
    return start or end


def system_for(llm: Any, project: Any = None) -> str:
    """:data:`SYSTEM` as sent (S.21): from the bank, in the kind's words, with
    the house rules for lines once, while ``rules_rewording`` and
    ``kind_rewording`` are on; :data:`SYSTEM` while they are off."""
    from src.ai import rewording_kind as rk
    return rk.system("passage.pick", SYSTEM, llm, project)


def _fits(llm: Any, prompt: str) -> bool:
    from src.ai import model_room
    room = model_room.room(llm)
    if not room.context:
        return True                                     # not known: try, as other requests do
    return model_room.tokens(prompt) + model_room.tokens(SYSTEM) + SPARE <= room.context


def ask(llm: Any, text: str, message: str, project: Any = None) -> Optional[pr.Ref]:
    """The paragraph the chat's model says ``message`` means, or None (no
    model, NONE, an error, a reply not in the text, or a chapter too long
    for the model)."""
    if llm is None or not (text or "").strip() or not (message or "").strip():
        return None
    from src.ai import privacy
    private = privacy.terms(project) if project is not None else []

    def clean(s: str) -> str:
        return privacy.redact(s, private) if private else s
    def prompt_of(chapter: str) -> str:
        return (f"=== THE CHAPTER ===\n{chapter}\n\n=== THE WRITER SAYS ===\n"
                f"{clean(message)}\n\nFIND:")
    prompt = prompt_of(clean(text))
    system = system_for(llm, project)                   # S.21: SYSTEM while the switches are off
    # X.9: a chapter too long for the model is read in pieces (before, it was
    # never asked); a request that fits is sent as before
    from src.ai import context_budget as cb, request_budget as rb
    budget = rb.plan(llm, "passage pick", rb.Reply(tokens=REPLY))
    if budget.fits(prompt, system):
        chapters = [clean(text)]
    else:
        fixed = cb.count_messages(llm, prompt_of(""), system) + 8
        chapters = cb.pieces(clean(text), max(cb.SPLIT_LEAST, budget.room - fixed), llm)
    spans = []
    for chapter in chapters[:MOST_PIECES]:
        try:
            reply = llm.generate_text(prompt_of(chapter), system_prompt=system,
                                      temperature=0.0, max_tokens=REPLY) or ""
        except Exception as e:                              # noqa: BLE001
            print(f"[passage pick] {e}")
            return None
        if reply.startswith("Error generating text:"):
            return None
        span = place(reply, text)
        if span is not None and span not in spans:
            spans.append(span)
    if len(spans) != 1:                 # none, or two pieces each hold one: not sure
        return None
    return pr.at(text, spans[0][0], spans[0][1], "described")


REPLY = 160               #: the quote asked for, in tokens
MOST_PIECES = 12          #: X.9: a chapter is read in at most this many pieces


def _overlaps(a: pr.Ref, b: pr.Ref) -> bool:
    return a.start < b.end and b.start < a.end


def first(ref: pr.Ref, picked: Optional[pr.Ref]) -> Tuple[pr.Ref, bool]:
    """``ref`` with the model's pick first among its choices, and whether
    the first is the model's pick (the screen marks it; the place's own
    label stays as it is, for when the writer takes it)."""
    if picked is None or not ref.choices:
        return ref, False
    choices: List[pr.Ref] = list(ref.choices)
    same = next((c for c in choices if _overlaps(c, picked)), None)
    if same is not None:
        choices.remove(same)
        top = same
    else:
        top = picked
        choices = choices[:pr.CHOICES - 1]
    from dataclasses import replace
    return replace(ref, choices=[top] + choices), True


def option(label: str, first_words: str, model_s: bool) -> str:
    """The words of one place offered: "paragraph 12 (the model's pick): “…”"."""
    return f"{label}{f' ({MARK})' if model_s else ''}: “{first_words}”"
