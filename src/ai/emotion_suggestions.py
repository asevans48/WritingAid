"""Suggestions keep the emotion (piece C.3; prompt 7 of
``docs/publishing/character_prompts.md``).

When the Improve window's 💡 Suggestions run on a passage, the passage's
emotion reading (prompt 1) is added to the existing suggestion prompt with
the rule to keep it (``character_prompts.keep_block``, ``keep_rule``); a
suggestion that changes a character's feeling says so in its reason; where
the reading says a feeling is told, one **Show the feeling** suggestion may
be offered (``character_prompts.show_feeling``), checked by the voice check
and shown with its diff like every suggestion (rule 3).

* **The reading** is the Tests tab's last one of the same words when it is
  current (``character_tests.latest``: no model call); otherwise it is made
  first (one more call, said in the status line) by the Character model the
  writer chose, or, with none chosen, by the Suggestions' own model, already
  loaded for them. When the Character task resolves to no model at all
  (T2), nothing is read. Nothing new is stored.
* **Without a model nothing is added**: the Suggestions need a model
  anyway, and the prompt stays exactly as before when there is no reading.
* **A true story** reads no real person's feelings (F.9): nothing is added.

No Qt.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

READING = "Reading what the characters feel here (one more call to the model)…"


def _items(res: Dict[str, Any], names: List[str]) -> List[Dict[str, Any]]:
    out = []
    for it in res.get("items") or []:
        if isinstance(it, dict) and it.get("name") in names and it.get("emotion"):
            out.append({k: it.get(k) for k in ("name", "emotion", "strength", "also", "quote",
                                                 "told", "start", "end")})
    return out


def _reader(llm: Any) -> Any:
    """The model that reads the feelings: a Character task (T2: found by
    resolving the Character model, by name, without building it). None
    when there is none (nothing is read); the Character model itself when
    the writer chose one (Settings ▸ Character, or Change… this session);
    otherwise the Suggestions' own model, already loaded."""
    if llm is None:
        return None
    try:
        chosen = ct.choice()
    except Exception:
        chosen = None
    if chosen is None:
        return None
    if chosen.source in ("session", "Character"):
        try:
            built = ct.build_llm(chosen)
        except Exception as e:
            print(f"[suggestions] the Character model could not be built: {e}")
            built = None
        if built is not None:
            return built
    return llm


def reading(project: Any, chapter: Any, text: str, start: int, end: int, llm: Any = None,
            progress: Optional[Callable[[str], None]] = None) -> Tuple[List[Dict[str, Any]], str]:
    """([{name, emotion, strength, also, quote, told}], where it came from:
    "kept" (the Tests tab's), "read" (made now) or "")."""
    if project is None or not ct.offered(project):
        return [], ""
    passage = text[start:end]
    names = [c.name for c in ct.in_passage(project, passage)]
    if not names:
        return [], ""
    kept = ct.latest(project, getattr(chapter, "id", "") or "", ct.EMOTION, text, start, end) \
        if chapter is not None else None
    if kept is not None:
        items = _items(kept, names)
        if items:
            return items, "kept"
    reader = _reader(llm)
    if reader is None:
        return [], ""
    if progress is not None:
        progress(READING)
    try:
        res = ct.model_emotion(reader, project,
                               cp.Passage(passage, start, title=getattr(chapter, "title", "")
                                          or ""), chapter)
    except Exception as e:                        # no reading: the prompt stays as before
        print(f"[suggestions] the emotion reading failed: {e}")
        return [], ""
    if res.get("by") != ct.MODEL:
        return [], ""
    return _items(res, names), "read"


def apply(ctx: Any, items: List[Dict[str, Any]]) -> None:
    """Put the reading into the Suggestions' context (nothing when empty)."""
    if not items:
        return
    ctx.emotion = cp.keep_block(items)
    ctx.emotion_rule = cp.keep_rule(items)
    ctx.emotion_items = list(items)
    ctx.show_feeling = cp.show_feeling(items)


def add(ctx: Any, project: Any, chapter: Any, text: str, start: int, end: int, llm: Any,
        progress: Optional[Callable[[str], None]] = None) -> str:
    """One call line in ``SuggestionWorker``: the reading into ``ctx``.
    Returns where it came from ("kept", "read" or "")."""
    try:
        items, source = reading(project, chapter, text, start, end, llm, progress)
        apply(ctx, items)
        return source if items else ""
    except Exception as e:                         # Suggestions run as before
        print(f"[suggestions] emotion not added: {e}")
        return ""
