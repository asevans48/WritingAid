"""Results made without a model (piece A.8, 3 Dec).

Rule 1: every feature works with no model. These are the plain results
for tasks that before A.8 stopped at a "No AI" message box. Each says
plainly that no model made it, and none guesses: it reports what the
writer's own text and notes hold.

* :func:`personality` — Characters ▸ Assess from Writing: how often the
  character appears in the chapter, which of their listed traits the
  chapter's words near them name, and the first few lines they are in.
* :func:`scene_outline` — the planner's outline from the text: a beat
  where each scene (or run of paragraphs) begins.
* :func:`long_form_outline` — the long-form writer: the chapter's own
  planned beats as an outline; nothing is written into the text.

No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, List

MADE_WITHOUT = "Made without a model ({why}): counted from the chapter's text and your notes."


def _names(character: Any) -> List[str]:
    full = (getattr(character, "name", "") or "").strip()
    out = [full] if full else []
    first = full.split()[0] if full else ""
    if first and first != full and len(first) >= 3:
        out.append(first)
    return out


def _sentences(text: str) -> List[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?…])[\"”’]?\s+", text or "") if s.strip()]


def lines_with(character: Any, text: str) -> List[str]:
    """The sentences of ``text`` that name the character."""
    pats = [re.compile(rf"(?<!\w){re.escape(n)}(?!\w)", re.I) for n in _names(character)]
    if not pats:
        return []
    return [s for s in _sentences(text) if any(p.search(s) for p in pats)]


def personality(character: Any, text: str, chapter_id: str, number: int, title: str,
                why: str = "none is set up") -> Any:
    """A ``PersonalitySnapshot`` from the chapter's text and the
    character's own fields (never raises on ordinary input)."""
    from src.models.project import PersonalitySnapshot
    found = lines_with(character, text)
    sents = _sentences(text)
    near = " ".join(" ".join(sents[i:i + 2]) for i, s in enumerate(sents) if s in found).lower()
    traits = [t for t in (getattr(character, "personality_traits", None) or [])
              if t and re.search(rf"(?<!\w){re.escape(t.lower())}(?!\w)", near)]
    name = getattr(character, "name", "") or "This character"
    if found:
        seen = f"{name} is named in {len(found)} sentence{'s' if len(found) != 1 else ''} here."
        if traits:
            seen += " Of the traits you listed, the words near them name: " + ", ".join(traits) + "."
        examples = "\n".join(f"• {s[:240]}" for s in found[:4])
    else:
        seen = f"{name} is not named in this text."
        examples = ""
    baseline = (getattr(character, "emotional_baseline", "") or "").strip()
    return PersonalitySnapshot(
        chapter_id=chapter_id, chapter_number=number, chapter_title=title,
        traits_active=traits,
        emotional_state=f"(from your notes) {baseline}" if baseline else "",
        behavior_examples=examples,
        growth_notes="",
        ai_assessment=MADE_WITHOUT.format(why=why) + "\n\n" + seen,
        is_ai_generated=False,
    )


# ── The planner and the long-form writer ─────────────────────────────

PLAIN_MARK = "(Built without a model: each beat is where a part of the text begins.)"


def _first_sentence(part: str, cap: int = 160) -> str:
    s = _sentences(" ".join((part or "").split()))
    one = s[0] if s else ""
    return one if len(one) <= cap else one[:cap].rsplit(" ", 1)[0] + "…"


def _parts(text: str, most: int = 6) -> List[str]:
    """The text's scenes; a text of one scene, in up to ``most`` runs of
    paragraphs of about the same length."""
    from src.ai import reverse_outline as ro
    spans = ro.split_scenes(text or "")
    if len(spans) >= 2:
        return [text[a:b] for a, b in spans]
    paras = [p for p in re.split(r"\n\s*\n|\n", text or "") if p.strip()]
    if not paras:
        return []
    n = max(1, min(most, len(paras), len((text or "").split()) // 150 or 1))
    size = -(-len(paras) // n)
    return ["\n".join(paras[i:i + size]) for i in range(0, len(paras), size)]


def scene_outline(text: str) -> str:
    """The planner's "outline from the text" with no model: numbered
    beats the planner's parser reads, each the first sentence of a part."""
    lines = [PLAIN_MARK]
    for i, part in enumerate(_parts(text), 1):
        first = _first_sentence(part)
        if first:
            lines.append(f"{i}. {first}")
    return "\n".join(lines)


def long_form_outline(chapter: Any, why: str = "none is set up") -> str:
    """The long-form writer with no model: the chapter's own plan as an
    outline to write from, said once; nothing is written into the text."""
    head = f"No model is set up for writing ({why}), so nothing was written."
    beats: List[str] = []
    plan = getattr(chapter, "planning", None)
    for ev in getattr(plan, "events", None) or []:
        t = (getattr(ev, "text", "") or "").strip()
        d = (getattr(ev, "description", "") or "").strip()
        if t or d:
            beats.append(f"{t}" + (f": {d}" if d and d != t else ""))
    if not beats:
        beats = [s.strip() for s in (getattr(plan, "scene_list", None) or [])
                 if isinstance(s, str) and s.strip()]
    if not beats:
        return (head + " This chapter has no planned events yet: add them in the Planner, "
                "or choose a model in Settings ▸ Models.")
    body = "\n".join(f"{i}. {b}" for i, b in enumerate(beats, 1))
    return f"{head} Here is the chapter's plan to write from:\n\n{body}"


def register() -> None:
    """These results in the adapter (A.4's ``register_plain``)."""
    from src.ai import adapter
    adapter.register_plain("character", personality)
    adapter.register_plain("rephrase_long_form", long_form_outline)
    adapter.register_plain("chapter_outline", scene_outline)


register()
