"""The Rephrase window's prompt, in parts (piece S.7; X.9 (b), X.12 (e)).

The window's prompt was one string inside ``rephrasing_agent.py``; on a
model of 4,096 tokens, with the scene and what was found, it was about
4,100 tokens and was refused. Here it is put together from named parts, so
``rephrase_fit.ask`` can give up the ones that matter least first:

1. what the thesaurus offered, then what was found in the project's world;
2. what the revision found besides, and the writer's note of context;
3. the versions already shown (the newest kept) and the writer's examples;
4. the text around the passage;
5. the speakers' profiles (their openings kept);
6. last, the dialogue rules are said in their short form.

Never given up: the passage, what the writer asked for (styles, tones,
point of view, feedback), the writer's voice, the rules, and the format. A request that fits is sent byte for byte as before.

:class:`Prompt` is a ``str``: what the agent adds after it (a retry's
words) is kept as its tail and never given up. No Qt here.
"""

from __future__ import annotations

from typing import Any, List, Sequence, Tuple

from src.ai import context_budget as cb

#: A part that may be given up: (its name on screen, its text, which end to
#: keep when part of it fits: "start", "end", "" for whole or nothing, or
#: "=" and the shorter words sent in its place).
Loose = Tuple[str, str, str]

#: ``rephrasing_agent._DIALOG_TAG_RULES``, shorter: the same rules.
DIALOG_RULES_SHORT = (
    "DIALOG TAG RULES (apply when the rephrasing contains spoken dialog): use 'said', or "
    "'asked' for a question; 'whispered', 'shouted' or 'muttered' sparingly. No tag that names "
    "a mood ('snapped', 'pleaded') or is not speech ('smiled'), and no adverb on a tag. An "
    "action beat may take a tag's place. Name first: 'Marcus said'. Drop tags once a "
    "two-person exchange is clear.")

LEAST = 40          #: tokens: a shorter remainder is left out whole


class Prompt(str):
    """The prompt, with the parts of it that may be given up, the least
    important first. Each ``Loose`` text stands in the prompt as it is."""

    loose: Tuple[Loose, ...] = ()

    def __add__(self, more: str) -> "Prompt":
        return of(str.__add__(self, more), self.loose)


def of(text: str, loose: Sequence[Loose]) -> Prompt:
    out = Prompt(text)
    out.loose = tuple((n, t, k) for n, t, k in loose if (t or "").strip() and t in text)
    return out


def first(*, text: str, count: int, notes: str, variations: str, shape: str,
          loose: Sequence[Loose] = ()) -> Prompt:
    """The window's first request (its words as before S.7)."""
    return of(f"""Please rephrase the following text in {count} different ways:

Original text: "{text}"
{notes}
Generate these variations:
{variations}

For each variation, provide:
- The rephrased text
- A brief explanation (1 sentence) of what changed

Format your response as:
{shape}
""", loose)


def loose_parts(*, scene: str = "", context: str = "", examples: str = "", before: str = "",
                after: str = "", profiles: Sequence[str] = (), refinement: Any = None
                ) -> List[Loose]:
    """What may be given up in a request built from these, the least
    important first."""
    from src.ai.rephrase_fit import THESAURUS_HEAD, WORLD_HEAD
    refinement = refinement or {}
    out: List[Loose] = []
    own, thesaurus, world = _found(scene, THESAURUS_HEAD, WORLD_HEAD)
    out.append(("the thesaurus", thesaurus, ""))
    out.append(("what was found in your world", world, "start"))
    out.append(("what was found for this revision",
                (refinement.get("new_context") or "").strip(), "start"))
    out.append(("the context given", context, "start"))
    shown = [p.strip() for p in refinement.get("previous_options", []) or [] if p and p.strip()]
    for p in shown[:6]:                       # oldest first, as the prompt lists them
        out.append(("a version already shown", f'  - "{p}"', ""))
    out.append(("your earlier picks and examples", (examples or "").strip(), "start"))
    if before:
        out.append(("the text before the passage", f"[BEFORE]: ...{before[-300:]}", ""))
    if after:
        out.append(("the text after the passage", f"[AFTER]: {after[:300]}...", ""))
    for p in profiles:
        out.append(("a character's profile", (p or "").strip(), "start"))
        out.append(("a character's profile",              # as a speaker's section indents it
                    (p or "").strip().replace("\n", "\n    "), "start"))
    if own and cb.count(None, own) > 150:
        out.append(("your scene description", own, "start"))
    from src.ai.rephrasing_agent import _DIALOG_TAG_RULES
    out.append(("the dialogue rules", _DIALOG_TAG_RULES, "=" + DIALOG_RULES_SHORT))
    return out


def _found(scene: str, thesaurus_head: str, world_head: str) -> Tuple[str, str, str]:
    """The scene text apart: the writer's own words, the thesaurus block,
    the found world block (``rephrase_fit.scene_and_found`` joined them)."""
    scene = (scene or "").strip()
    cut = [(scene.find(h), h) for h in (thesaurus_head, world_head)]
    cut = sorted((i, h) for i, h in cut if i >= 0)
    if not cut:
        return scene, "", ""
    own = scene[:cut[0][0]].strip()
    got = {}
    for n, (i, h) in enumerate(cut):
        end = cut[n + 1][0] if n + 1 < len(cut) else len(scene)
        got[h] = scene[i:end].strip()
    return own, got.get(thesaurus_head, ""), got.get(world_head, "")


def fitted(llm: Any, prompt: str, room_tokens: int) -> Tuple[Prompt, List[str]]:
    """``prompt`` within ``room_tokens``, by giving up its loose parts in
    order: (the prompt, what was left out in words). A prompt that fits, or
    one with no parts, comes back as it is."""
    loose = list(getattr(prompt, "loose", ()) or ())
    text, said = str(prompt), []
    for name, part, keep in loose:
        over = cb.count(llm, text) - room_tokens
        if over <= 0:
            break
        if part not in text:
            continue
        short = ""
        left = cb.count(llm, part) - over - 8
        if keep.startswith("="):
            short = keep[1:]
        elif keep and left >= LEAST:
            short = cb.keep_within(part, left, llm, keep)[0]
        text = _without(text, part, short)
        line = f"{name} ({'in their short form' if keep.startswith('=') else 'shortened' if short else 'left out'})"
        if line not in said:
            said.append(line)
    if not said:
        return (prompt if isinstance(prompt, Prompt) else of(text, loose)), []
    return of(text, loose), said


#: A line that only introduces a part, given up with it.
_LEADS = ("ALREADY SHOWN TO THE AUTHOR — do not reproduce or lightly reword these:",
          "Surrounding text from the document (for context only — do NOT rephrase this):")
_CONTEXT_LEAD = "NEW CONTEXT retrieved for this revision"


def _without(text: str, part: str, short: str) -> str:
    """``text`` with ``part`` replaced by ``short``; a heading left with
    nothing under it goes too."""
    text = text.replace(part, short, 1)
    if short:
        return text
    out: List[str] = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
        bare = line.strip()
        if nxt == "" and (bare in _LEADS or bare.startswith(_CONTEXT_LEAD)):
            continue
        if bare == "Context:":
            continue
        out.append(line)
    return "\n".join(out)
