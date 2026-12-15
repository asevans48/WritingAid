"""Where the beats of a chapter meet, and smoothing them (piece A.55, 6 Dec).

The writer: "users may ask the tool to improve transitions between beats
but we should try to ensure these are as good as possible." The requests
already ask each beat to begin where the last words leave off and to end
where its moment ends (``beat_draft.seam_part``); this is the asking
afterwards: "improve the transitions".

* :func:`find` — each join between two beats in the chapter's text as it
  is now: the last paragraph of one beat and the first of the next,
  side by side. A join the writer has changed is not found, so it is
  never touched.
* :func:`smooth` — one join written again by the model, keeping every
  event, name and line of dialogue; None when the answer lost one, is
  empty, or is far longer or shorter.

No Qt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional, Sequence

_QUOTE = re.compile(r"[“\"]([^”\"]{2,})[”\"]")
_NAME = re.compile(r"(?<![.!?]\s)(?<!^)\b([A-Z][a-z’']+(?:\s+[A-Z][a-z’']+)*)")


@dataclass
class Seam:
    index: int          # the join after beat ``index`` (0-based)
    start: int          # in the chapter's text
    end: int
    text: str


def _paras(text: str) -> List[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]


def find(text: str, beat_texts: Sequence[str]) -> List[Seam]:
    """The joins still as the beats left them."""
    out: List[Seam] = []
    at = 0
    for k in range(len(beat_texts) - 1):
        a, b = _paras(beat_texts[k]), _paras(beat_texts[k + 1])
        if not a or not b:
            continue
        last, first = a[-1], b[0]
        i = text.find(last, at)
        if i < 0:
            continue
        j = i + len(last)
        gap = re.match(r"\s*", text[j:])
        j2 = j + (gap.end() if gap else 0)
        if not text.startswith(first, j2):
            continue
        end = j2 + len(first)
        out.append(Seam(k, i, end, text[i:end]))
        at = i + len(last)
    return out


def _names(text: str) -> set:
    out = set()
    for sent in re.split(r"(?<=[.!?”])\s+", text):
        words = sent.split()
        for w in words[1:]:
            w = w.strip(".,;:!?“”\"'’()")
            if w[:1].isupper() and w[1:].islower() and len(w) > 2:
                out.add(w)
    return out


def _quotes(text: str) -> List[str]:
    return [q.strip().rstrip(",.").strip() for q in _QUOTE.findall(text)]


def keeps(old: str, new: str) -> bool:
    """Every line of dialogue and every name of ``old`` is in ``new``, and
    it is neither far shorter nor far longer."""
    if not new.strip():
        return False
    flat = " ".join(new.split())
    if any(" ".join(q.split()) not in flat for q in _quotes(old)):
        return False
    if any(n not in new for n in _names(old)):
        return False
    a, b = len(old.split()), len(new.split())
    return 0.6 * a <= b <= 1.6 * a + 10


def prompt_for(seam: Seam, context: str = "", project: Any = None) -> str:
    from src.ai import prompt_mends as pm
    what = pm.what_is_written(project)
    return ((context + "\n\n" if context else "")
            + pm.say(project, "Two paragraphs where one beat of a chapter ends and the next "
                              "begins. Make the "
              "move from one to the other read as one piece of " + what + ": the second "
              "follows from "
              "the first, with no recap, no jump the reader cannot follow, and no summing up "
              "at the end of the first.\n\n")
            + f"THE JOIN:\n{seam.text}\n\n"
            + "Write the join again: the same two paragraphs (or one, if they read better as "
              "one), keeping every event, every name and every line of dialogue word for "
              f"word; change as little as you need. Write the {what} only.")


def smooth(llm: Any, seam: Seam, context: str = "", private: Sequence[str] = (),
           project: Any = None) -> Optional[str]:
    """The join written again, or None (no model, or the answer lost
    something)."""
    if llm is None:
        return None
    from src.ai import beat_prompts
    p = prompt_for(seam, context, project)
    if private:
        from src.ai import privacy
        p = privacy.redact(p, private)
    try:
        new = llm.generate_text(p, system_prompt=beat_prompts.system("beat.seams", llm, project),
                                temperature=0.4,
                                max_tokens=max(400, len(seam.text.split()) * 3)) or ""
    except Exception as e:                                  # noqa: BLE001
        print(f"[beat seams] {e}")
        return None
    from src.ai.output_sanitizer import strip_meta_tokens
    new = strip_meta_tokens(new).strip().strip("`").strip()
    if new.startswith("Error generating text:"):
        return None
    return new if keeps(seam.text, new) else None
