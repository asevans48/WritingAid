"""The prompt bank: one entry per job, a version per tier (piece A.6, 3 Dec).

* :func:`register` puts a job's prompt in the bank: ``default`` is the
  prompt every model got before A.6 (it stays where it was written and is
  registered from there, so nothing is copied); ``variants`` maps a tier
  to its own version.
* :func:`get` gives the version for a tier: its own, else the nearest
  smaller tier's, else the default. A job can start with only its
  default and gain versions one at a time.
* The writer decided (3 Dec) that new versions go live when built.

The chat's general prompt is the first to have versions: before A.6 a
16K model on this computer and a frontier model both got its 23,600
characters (with the tool documentation, more than a small model's
room). Now:

| Tier | The general chat prompt |
|---|---|
| small | :data:`GENERAL_SMALL`, about 3,000 characters: the role, the project first, the create tags with their fields in one line each |
| mid | :data:`GENERAL_MID`: that, with every create block's full fields |
| large, frontier | the prompt as before |

No Qt here.
"""

from __future__ import annotations

import re
from typing import Callable, Dict, Optional, Union

from src.ai import model_tier

Text = Union[str, Callable[[], str]]

ORDER = (model_tier.SMALL, model_tier.MID, model_tier.LARGE, model_tier.FRONTIER)

_BANK: Dict[str, Dict[str, Text]] = {}


def register(job: str, default: Text, variants: Optional[Dict[str, Text]] = None) -> None:
    entry = dict(variants or {})
    entry["default"] = default
    _BANK[job] = entry


def jobs() -> list:
    return sorted(_BANK)


#: Jobs registered but never sent (A.11, 4 Dec): kept, not deleted, so an
#: older path that still names them finds them; marked so no one edits
#: them thinking they are live.
_UNUSED: Dict[str, str] = {}


def mark_unused(job: str, why: str) -> None:
    _UNUSED[job] = why


def is_unused(job: str) -> bool:
    return job in _UNUSED


def unused() -> Dict[str, str]:
    return dict(_UNUSED)


def _text(t: Text) -> str:
    return t() if callable(t) else t


def get(job: str, tier: str, fallback: str = "") -> str:
    """The job's prompt for ``tier``: its own version, else the nearest
    smaller tier's, else the default; ``fallback`` for an unknown job."""
    entry = _BANK.get(job)
    if entry is None:
        return fallback
    if tier in ORDER:
        for t in reversed(ORDER[:ORDER.index(tier) + 1]):
            if t in entry:
                return _text(entry[t])
    return _text(entry["default"])


def which(job: str, tier: str) -> str:
    """The tier whose version ``get`` gives ("default" for the old one)."""
    entry = _BANK.get(job) or {}
    if tier in ORDER:
        for t in reversed(ORDER[:ORDER.index(tier) + 1]):
            if t in entry:
                return t
    return "default"


# ── The general chat, small and mid ─────────────────────────────────────

_CORE = """You are the writing assistant inside the writer's own project. Answer what is asked, briefly, then stop.

USE THE PROJECT: the PROJECT CONTEXT below holds the manuscript (the truth), then the characters, the plot and the world. Point at the manuscript with the chapter number and a short exact quote. If the context does not say, say so; do not guess.

WRITING: when asked to write or describe something (a scene, a line, a description), write it, in the story's voice and the writer's spelling. That is not a question about the project, and it adds nothing to it.

ADDING TO THE PROJECT: only when the writer asks, or gives a name and details to keep. Check EXISTING ELEMENTS first; to update one, use its exact name. Put each new element at the END of your reply in its tag, with JSON inside, then confirm in one line. The app adds it and lists it under your reply, where the writer can Undo it. Without the tag nothing is added."""

_TAGS_SHORT = """
TAGS (JSON fields in brackets; give the ones you know):
<create_character>{"name", "character_type": protagonist|antagonist|major|minor, "personality", "backstory", "physical_description", "want", "need", "lie", "ghost", "arc", "speaking_style"}</create_character>
<create_place>{"name", "description", "location_type", "significance"}</create_place>
<create_faction>{"name", "description", "ideology", "leadership", "relationships"}</create_faction>
<create_culture>{"name", "description", "customs", "values"}</create_culture>
<create_myth>{"name", "myth_type", "description", "moral_lesson"}</create_myth>
<create_historical_event>{"name", "date", "event_type", "description", "consequences"}</create_historical_event>
<create_technology>{"name", "technology_type", "description", "limitations"}</create_technology>
<create_flora>{"name", "flora_type", "description", "habitat"}</create_flora>
<create_fauna>{"name", "fauna_type", "description", "habitat", "behavior"}</create_fauna>
<create_chapter>{"title", "description", "pov_character", "scene_list": [..]}</create_chapter>
For a chapter that exists, never create_chapter: <update_chapter_plan>{"chapter": 8, "description", "replace_events" or "add_events": [{"text", "description"}]}</update_chapter_plan>
<create_plot_event>{"title", "description", "stage": exposition|rising_action|climax|falling_action|resolution, "intensity": 0-100}</create_plot_event>
<create_subplot>{"title", "description", "connection_to_main", "status": active|resolved}</create_subplot>
<create_tension>{"title", "tension_type", "description", "stakes", "intensity": 0-100}</create_tension>
<create_theme>{"title", "statement", "description"}</create_theme>
<create_promise>{"promise_type": tone|plot|genre|character, "title", "description"}</create_promise>
Example: <create_place>{"name": "Greywater", "description": "A drowned harbour town.", "location_type": "town"}</create_place>
No tag unless the writer asked to add or keep something."""

GENERAL_SMALL = _CORE + "\n" + _TAGS_SHORT

_TAGS_FULL = """
TAGS, each with every field it takes:
<create_character>{"name": "…", "character_type": "protagonist|antagonist|major|minor", "personality": "…", "backstory": "…", "physical_description": "…", "notes": "…"}</create_character>
<create_place>{"name": "…", "description": "…", "location_type": "city|town|landmark|region|building", "significance": "…"}</create_place>
<create_faction>{"name": "…", "description": "…", "ideology": "…", "leadership": "…", "relationships": "…"}</create_faction>
<create_culture>{"name": "…", "description": "…", "customs": "…", "values": "…"}</create_culture>
<create_myth>{"name": "…", "myth_type": "creation|hero|prophecy|cautionary|origin|religious", "description": "…", "full_text": "…", "moral_lesson": "…", "key_figures": "…"}</create_myth>
<create_historical_event>{"name": "…", "date": "…", "event_type": "war|treaty|discovery|disaster|founding|coronation|revolution|general", "description": "…", "consequences": "…", "key_figures": "…", "factions_involved": "…", "location": "…"}</create_historical_event>
<create_technology>{"name": "…", "technology_type": "weapon|transportation|communication|medical|energy|computing|manufacturing|other", "description": "…", "applications": "…", "limitations": "…", "story_relevance": "…"}</create_technology>
<create_flora>{"name": "…", "flora_type": "tree|shrub|flower|grass|vine|fungus|crop|herb|medicinal|toxic|other", "description": "…", "habitat": "…", "edible": true, "medicinal_properties": "…", "toxicity": "…", "cultural_significance": "…"}</create_flora>
<create_fauna>{"name": "…", "fauna_type": "mammal|bird|reptile|fish|insect|mythical_creature|predator|herbivore|other", "description": "…", "habitat": "…", "diet": "…", "behavior": "…", "danger_level": 50, "cultural_significance": "…"}</create_fauna>
<create_chapter>{"title": "…", "description": "…", "pov_character": "…", "scene_list": ["opening: …", "middle: …", "close: …"], "characters_featured": ["…"], "locations": ["…"], "themes": ["…"], "tone": "…", "voice": "…", "pacing": "…", "timeline_position": "…"}</create_chapter>
For a chapter that exists, never create_chapter: use <update_chapter_plan>{"chapter": 8, "description": "…", "replace_events": [{"text": "…", "description": "…"}]}</update_chapter_plan> (or "add_events" to add beats).
<create_plot_event>{"title": "…", "description": "…", "stage": "exposition|rising_action|climax|falling_action|resolution", "act": 1, "intensity": 50, "related_characters": ["…"], "outcome": "…"}</create_plot_event>
<create_subplot>{"title": "…", "description": "…", "connection_to_main": "…", "related_characters": ["…"], "status": "active|resolved|abandoned"}</create_subplot>
<create_promise>{"promise_type": "tone|plot|genre|character", "title": "…", "description": "…", "related_characters": ["…"]}</create_promise>
<create_tension>{"title": "…", "tension_type": "internal|interpersonal|societal|cosmic", "description": "…", "characters_involved": ["…"], "stakes": "…", "current_state": "rising|stable|escalating|resolving|unresolved|resolved", "intensity": 75}</create_tension>
<create_theme>{"title": "…", "statement": "…", "description": "…", "motifs": ["…"], "related_characters": ["…"]}</create_theme>
<create_climate_preset>, <create_planet>, <create_star_system>: {"name": "…", "description": "…"} and their type.

TO MERGE two elements (keeps the target, removes the source; the app asks the writer first):
<merge_elements>{"element_type": "character", "target_name": "…", "source_name": "…", "merged_fields": {}}</merge_elements>
TO ADD DETAILS to an existing element: <enrich_element>{"element_type": "character", "name": "…", "<field>": "…"}</enrich_element>

GOOD: "Added Greywater." then the tag. BAD: the JSON without its tag (nothing is added), or a long analysis nobody asked for."""

GENERAL_MID = _CORE + "\n" + _TAGS_FULL


#: A message that asks to add, keep or change something (A.9).
_ASKS_TO_ADD = re.compile(
    r"\b(?:add|adding|create|creating|make|new|keep|save|store|record|note down|put|"
    r"update|change|rename|merge|enrich|insert|include|track|log|register|introduce|"
    r"plan|outline|map out)\b",
    re.IGNORECASE)

_NO_TAGS = """
This message does not ask to add anything, so no tags are given: answer or write, and add nothing."""


def asks_to_add(message: str) -> bool:
    return bool(_ASKS_TO_ADD.search(message or ""))


def chat_system(mode: str, tier: str, writer_output: str = "",
                message: Optional[str] = None) -> str:
    """The chat's system prompt for ``mode`` and ``tier``: what the chat
    sends and what its context preview shows (A.6: the preview showed an
    older Write prompt than the one sent).

    A.9: a small model is given the tags only when ``message`` asks to add,
    keep or change something; measured, a 7B model added a plot event to
    every scene it was asked to write while it had them."""
    if mode == "writer":
        return get("chat.writer.outline" if writer_output == "outline" else "chat.writer.prose",
                   tier)
    out = get(f"chat.{mode}", tier) or get("chat.general", tier)
    if (tier == model_tier.SMALL and message is not None and out == GENERAL_SMALL
            and not asks_to_add(message)):
        return _CORE + "\n" + _NO_TAGS
    return out
