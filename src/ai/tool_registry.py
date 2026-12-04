"""The tools a model may call, in one place (piece A.5, 2 Dec).

Modelled on ``video_studio/slide_agent.TOOLS``. Each :class:`Tool` has its
name, its arguments with an example, whether it only reads, the tasks that
may use it, a one-line and a full description, and its handler. From the
registry come:

* **the documentation the model is sent**, at the length its tier takes
  (:func:`doc`): one-line signatures for a small model; signatures with
  what each does for a mid one; the full blocks for large and frontier
  (for the chat's lookups, exactly the block sent before A.5);
* **one forgiving reading of a tag** (:func:`find_calls`): JSON in a code
  fence, single quotes, trailing commas, Python's True / False / None,
  and a tag written empty or self-closing (``<manuscript_map/>``). A tag
  that still cannot be read is reported (:class:`Broken`), so the caller
  can ask the model once to write it again (``project_lookup``'s repair
  round) instead of letting it leak into the reply;
* :func:`loads`, the same forgiving JSON for any tag's body (the chat's
  ``create_*`` blocks and actions use it too).

Tools register themselves where they live (``project_lookup``,
``manuscript_tools``, ``web_research``). No Qt here.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from src.ai import model_tier


@dataclass
class Tool:
    name: str
    example: Dict[str, Any]
    short: str                                  # one line: what comes back
    handler: Optional[Callable[..., str]] = None
    reads_only: bool = True
    group: str = "lookups"                     # lookups, reading, web
    full: str = ""                             # the long description (large, frontier)


REGISTRY: Dict[str, Tool] = {}


def register(tool: Tool) -> Tool:
    REGISTRY[tool.name] = tool
    return tool


def names(group: Optional[str] = None) -> List[str]:
    return [n for n, t in REGISTRY.items() if group is None or t.group == group]


# ── Forgiving JSON ──────────────────────────────────────────────────────

_FENCE = re.compile(r"^\s*```(?:json|JSON)?\s*(.*?)\s*```\s*$", re.S)


def loads(body: str) -> Optional[Dict[str, Any]]:
    """A tag's JSON body as a dict, forgiving the usual slips; {} for an
    empty body; None when it cannot be read."""
    raw = (body or "").strip()
    if not raw:
        return {}
    m = _FENCE.match(raw)
    if m:
        raw = m.group(1).strip()
    if raw and raw[0] != "{" and "{" in raw and raw.rstrip().endswith("}"):
        raw = raw[raw.index("{"):]               # words before the JSON
    fixes = [
        lambda s: s,
        lambda s: re.sub(r",\s*([}\]])", r"\1", s),
        lambda s: re.sub(r"\bNone\b", "null", re.sub(r"\bFalse\b", "false",
                                                     re.sub(r"\bTrue\b", "true", s))),
        lambda s: s.replace("'", '"') if '"' not in s else s,
        lambda s: s.replace("“", '"').replace("”", '"'),
    ]
    text = raw
    for _ in range(2):                           # each fix alone, then all together
        for fix in fixes:
            try:
                data = json.loads(fix(text))
                return data if isinstance(data, dict) else None
            except (json.JSONDecodeError, TypeError):
                continue
        for fix in fixes:
            text = fix(text)
    return None


# ── Finding calls in a reply ────────────────────────────────────────────

@dataclass
class Broken:
    """A tag the model wrote that could not be read."""
    tool: str
    raw: str
    why: str = "its JSON could not be read"


def _rx(name: str) -> Tuple[re.Pattern, re.Pattern]:
    paired = re.compile(rf"<{name}\s*>(.*?)</{name}\s*>", re.S | re.I)
    single = re.compile(rf"<{name}\s*/>", re.I)
    return paired, single


def find_calls(text: str, tools: Iterable[str]) -> Tuple[List[Dict[str, Any]], List[Broken]]:
    """(calls in the order written, tags that could not be read). A call is
    ``{"tool", "params", "raw"}``, as ``project_lookup`` has always given."""
    found: List[Tuple[int, Dict[str, Any]]] = []
    broken: List[Broken] = []
    for name in tools:
        paired, single = _rx(name)
        for m in paired.finditer(text or ""):
            params = loads(m.group(1))
            if params is None:
                broken.append(Broken(name, m.group(0)))
            else:
                found.append((m.start(), {"tool": name, "params": params, "raw": m.group(0)}))
        for m in single.finditer(text or ""):
            found.append((m.start(), {"tool": name, "params": {}, "raw": m.group(0)}))
        opened = len(re.findall(rf"<{name}\b", text or "", re.I))
        closed = len(paired.findall(text or "")) + len(single.findall(text or ""))
        if opened > closed:
            broken.append(Broken(name, f"<{name}…", "the tag was not closed"))
    found.sort(key=lambda x: x[0])
    return [c for _, c in found], broken


def strip_calls(text: str, tools: Iterable[str]) -> str:
    out = text or ""
    for name in tools:
        paired, single = _rx(name)
        out = single.sub("", paired.sub("", out))
    return out


def repair_words(broken: List[Broken]) -> str:
    """What the model is told when a tag could not be read (once)."""
    lines = ["Some tool tags in your reply could not be read, so they were not run:"]
    for b in broken[:6]:
        tool = REGISTRY.get(b.tool)
        example = json.dumps(tool.example) if tool else "{…}"
        lines.append(f"- <{b.tool}>: {b.why}. Write it exactly like "
                     f"<{b.tool}>{example}</{b.tool}>")
    lines.append("Write the tags again correctly, or answer without them.")
    return "\n".join(lines)


# ── The documentation, by tier ──────────────────────────────────────────

def signature(tool: Tool) -> str:
    return f"<{tool.name}>{json.dumps(tool.example, ensure_ascii=False)}</{tool.name}>"


def doc(tool_names: Iterable[str], tier: str, title: str = "TOOLS",
        full_block: str = "") -> str:
    """The tools' documentation for a model of ``tier``.

    small: one line each; mid: the line and what comes back; large and
    frontier: ``full_block`` when given (the block sent before A.5), else
    each tool's full description."""
    tools = [REGISTRY[n] for n in tool_names if n in REGISTRY]
    if not tools:
        return ""
    if tier in (model_tier.LARGE, model_tier.FRONTIER) and full_block:
        return full_block
    head = (f"=== {title} ===\nWrite a tag exactly as shown; the app runs it and sends "
            "the result back. Use them only when you need them.")
    lines = [head]
    for t in tools:
        if tier == model_tier.SMALL:
            lines.append(f"{signature(t)}  {t.short}")
        elif tier == model_tier.MID:
            lines.append(f"{signature(t)}\n  → {t.short}")
        else:
            lines.append(f"{signature(t)}\n  → {t.full or t.short}")
    return "\n".join(lines)


# ── Caps ────────────────────────────────────────────────────────────────

#: Calls run in one round, by tier; any more are answered "not run".
CALLS_PER_ROUND = {model_tier.SMALL: 3, model_tier.MID: 6, model_tier.LARGE: 10,
                   model_tier.FRONTIER: 12}


def calls_per_round(tier: str) -> int:
    return CALLS_PER_ROUND.get(tier, 6)
