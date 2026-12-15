"""Write mode's research brief, fitted to the model (piece X.11, item 6).

Before X.11 the librarian's request (``research_agent.ResearchAgent.research``)
sent its slices at fixed character caps (the chapter before's ending 1,200,
each plot block 1,500, each roster 2,500), the full lookup instructions to
every model, and asked for 700 tokens while telling the model to keep the
brief "under 600 words". Here:

* the reply is planned from those 600 words (700 tokens kept when the
  model can give more and the request fits), and when the model's longest
  reply is less, the brief ends with a line saying so;
* the user block is ranked parts: the request, the chapter, its themes
  and the point of view never cut; the rosters (what the app knows) kept
  from their opening; the plot blocks and the chapter before's ending (the
  wider story, the ending keeping its end) shortened or left out first;
* the lookup instructions follow the model's tier, as the chat's do
  (``tool_registry.doc``): one line a tool for a small model, the line and
  what comes back for a mid one, the full block for a large one.

The words of the prompt are unchanged (X.13). ``OLD_WAY`` sends it as
before (rule X2). No Qt here.
"""

from __future__ import annotations

from typing import Any, List, Sequence, Tuple

from src.ai import context_budget as cb
from src.ai import request_budget as rb
from src.ai import request_fit

#: X2: the request before X.11, for comparison.
OLD_WAY = False

WANT = 700
#: "Keep the entire brief under 600 words": five headed sections of lines.
REPLY = rb.Reply(words=600, format=60)

#: The user block's pieces by their heading: (rank, which end to keep).
_RANKS: Tuple[Tuple[str, int, str, str], ...] = (
    ("WRITING REQUEST:", cb.NEVER, "", ""),
    ("CURRENT CHAPTER:", cb.NEVER, "", ""),
    ("PREVIOUS CHAPTER ENDING", cb.WIDER, "end", "the chapter before's ending"),
    ("FREYTAG STAGES", cb.WIDER, "start", "the Freytag stages"),
    ("STORY THEMES", cb.WIDER, "start", "the story's themes"),
    ("STORY PROMISES", cb.WIDER, "start", "the story's promises"),
    ("STORY TENSIONS", cb.WIDER, "start", "the story's tensions"),
    ("SUBPLOTS", cb.WIDER, "start", "the subplots"),
    ("CHAPTER-LEVEL THEMES", cb.NEVER, "", ""),
    ("CHARACTERS (RAG-focused", cb.KNOWN, "start", "the characters found for this scene"),
    ("CHARACTERS (full roster)", cb.KNOWN, "start", "the cast"),
    ("WORLDBUILDING (RAG-focused", cb.KNOWN, "start", "the world found for this scene"),
    ("WORLDBUILDING (full set)", cb.KNOWN, "start", "the world"),
)

#: Said after the brief when the model cannot give the reply it asks for.
SHORT = ("(This brief was held to about {got:,} tokens by the model's longest reply, "
         "less than the {need:,} it asks for, so it may be shorter than asked; a model "
         "with a longer reply can be chosen in Settings ▸ Task Routing.)")


def lookup_block(tier: str, full_block: str) -> str:
    """The lookup instructions for a model of ``tier`` (the chat's way)."""
    if OLD_WAY:
        return full_block
    try:
        from src.ai import tool_registry as tr
        return tr.doc(tr.names("lookups"), tier, "LOOKUP TOOLS", full_block=full_block) \
            or full_block
    except Exception:
        return full_block


def tier_of(llm: Any) -> str:
    try:
        from src.ai import model_tier
        return model_tier.tier_of(llm)
    except Exception:
        return "large"


def parts(pieces: Sequence[str]) -> List[cb.Part]:
    """The user block's pieces (joined with "\\n" they are the block) as
    ranked parts."""
    out: List[cb.Part] = []
    for i, piece in enumerate(pieces):
        bare = piece.lstrip("\n")
        rank, keep, label = cb.NEVER, "", ""
        for head, r, k, lab in _RANKS:
            if bare.startswith(head):
                rank, keep, label = r, k, lab
                break
        if rank == cb.NEVER:
            out.append(cb.Part(f"fixed {i}", piece, cb.NEVER))
            continue
        lead = piece[:len(piece) - len(bare)]
        first = bare.split("\n", 1)[0]
        head = lead + first + "\n" if "\n" in bare else ""
        out.append(cb.Part(label, piece, rank, label, head=head, keep=keep))
    return out


def request(llm: Any, pieces: Sequence[str], system: str) -> Tuple[str, int, str]:
    """(the user block, the reply to ask for, the line for after the brief).
    Never raises."""
    whole = "\n".join(pieces)
    if OLD_WAY or llm is None:
        return whole, WANT, ""
    try:
        shaped = request_fit.shape(llm, "general", REPLY, parts(pieces), system=system,
                                   want=WANT, joiner="\n")
        line = ""
        if not shaped.budget.enough:
            line = SHORT.format(got=shaped.max_tokens, need=shaped.budget.need)
        return shaped.prompt, shaped.max_tokens, line
    except Exception as e:                                  # noqa: BLE001
        print(f"[research fit] {e}")
        return whole, WANT, ""


def with_line(brief: str, line: str) -> str:
    return f"{brief.rstrip()}\n\n{line}" if line and brief else brief
