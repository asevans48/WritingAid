"""One beat's request, sent the way the tier writes (piece A.40, 4 Dec).

* :func:`ask` — the beat request sent with a :class:`draft_way.Way`:
  today's request as it was, or **continuing** (the writer's pages just
  before the beat given as the model's own last turn, so it carries on
  from them), with the way's sampling settings where the model takes
  them (``llm.sampling``, read by the server and on-device clients only
  when set: with no way, every request is byte for byte as before).
* :func:`copied` — runs of :data:`COPY_WORDS` words or more a draft
  shares with the writer's text it was given: a version that copies is
  quoting, not closer, and is not chosen.
* :func:`overused` — the words the drafts use far more often than the
  writer does, never a name or a word of the story's own: the "barred"
  list a way may name in its requests.
* :func:`furthest` and :func:`write_again` — the sentences furthest from
  the writer's habits, each written afresh in its gap (never "fixed":
  the model is given the sentences around the gap).

No Qt.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

COPY_WORDS = 8
CONTINUE_NOTE = ("\n\nTHE WAY TO WRITE IT: the pages just before this beat are given next as "
                 "text you have already written. Carry on from their last line into the beat "
                 "marked WRITE THIS, in the same voice. Write only the new text.")
CARRY_ON = ("Carry on from the last line, into the beat marked WRITE THIS. Only the new text; "
            "never repeat what is already written.")


def _words(text: str) -> List[str]:
    return re.findall(r"[a-z’']+", (text or "").lower())


def ask(llm: Any, prompt: str, system: str, way: Any, *, prior: str = "",
        temperature: float = 0.7, max_tokens: int = 900) -> Tuple[str, Dict[str, Any]]:
    """(the reply, what was sent: the frame used and the settings)."""
    sampling = way.sampling() if way is not None else {}
    frame = getattr(way, "frame", "today")
    sent: Dict[str, Any] = {"way": getattr(way, "name", "today"), "frame": "today",
                            "sampling": dict(sampling)}
    from src.ai import model_room
    target = model_room.inner(llm)                          # past a counter, to the client
    had = getattr(target, "sampling", None)
    if sampling:
        try:
            target.sampling = dict(sampling)
        except Exception:                                   # noqa: BLE001
            sent["sampling"] = {}
    try:
        if frame == "continue" and (prior or "").strip():
            sent["frame"] = "continue"
            history = [{"role": "user", "content": prompt + CONTINUE_NOTE},
                       {"role": "assistant", "content": prior.strip()}]
            out = llm.generate_text(CARRY_ON, system_prompt=system, temperature=temperature,
                                    max_tokens=max_tokens, conversation_history=history) or ""
            from src.ai import model_room
            out = model_room._seam(prior.strip(), out)
        else:
            out = llm.generate_text(prompt, system_prompt=system, temperature=temperature,
                                    max_tokens=max_tokens) or ""
    finally:
        if sampling:
            try:
                if had is None:
                    del target.sampling
                else:
                    target.sampling = had
            except Exception:                               # noqa: BLE001
                pass
    return out, sent


def copied(text: str, source: str, n: int = COPY_WORDS) -> List[str]:
    """The runs of ``n`` words or more ``text`` shares with ``source``."""
    a, b = _words(text), _words(source)
    if len(a) < n or len(b) < n:
        return []
    have = {tuple(b[i:i + n]) for i in range(len(b) - n + 1)}
    out: List[str] = []
    i = 0
    while i <= len(a) - n:
        if tuple(a[i:i + n]) in have:
            j = i + n
            while j < len(a) and tuple(a[j - n + 1:j + 1]) in have:
                j += 1
            out.append(" ".join(a[i:j]))
            i = j
        else:
            i += 1
    return out


_COMMON = set("""the a an and or but of to in on at by for from with as is was were be been it
he she they his her their them him i you we my me our this that there then than so not no
had has have do did said into out up down over just like when what who which while""".split())


def overused(drafts: str, own: str, story_terms: Iterable[str] = (), *, most: int = 30,
             times: float = 3.0, at_least: int = 3) -> List[str]:
    """Words the drafts use ``times`` as often as the writer, or more."""
    d, o = Counter(_words(drafts)), Counter(_words(own))
    nd, no = max(1, sum(d.values())), max(1, sum(o.values()))
    skip = {w.lower() for t in story_terms for w in _words(t)} | _COMMON
    names = {w.lower() for s in _sentences(drafts + " " + own)       # capitalised mid-sentence
             for w in re.findall(r"[A-Za-z’']+", s)[1:] if w[:1].isupper()}
    out = []
    for w, k in d.most_common():
        if k < at_least or w in skip or w in names or len(w) < 4:
            continue
        rate_d, rate_o = k / nd, (o.get(w, 0) + 0.5) / no
        if rate_d >= times * rate_o:
            out.append(w)
        if len(out) >= most:
            break
    return out


def barred_note(words: Sequence[str]) -> str:
    if not words:
        return ""
    return ("\n\nWORDS THIS WRITER DOES NOT USE (never write them): " + ", ".join(words) + ".")


def barred_hits(text: str, words: Sequence[str]) -> int:
    have = Counter(_words(text))
    return sum(have.get(w, 0) for w in words)


def _sentences(text: str) -> List[str]:
    return [s for s in re.split(r"(?<=[.!?…])\s+", text or "") if s.strip()]


def furthest(text: str, own: str, barred: Sequence[str] = (), k: int = 3) -> List[int]:
    """The ``k`` sentences furthest from the writer's habits: length far
    from the writer's, and words the writer does not use."""
    sents = _sentences(text)
    lens = [len(s.split()) for s in _sentences(own)] or [15]
    mean = sum(lens) / len(lens)
    sd = (sum((x - mean) ** 2 for x in lens) / len(lens)) ** 0.5 or 1.0
    scored = [(abs(len(s.split()) - mean) / sd + 1.5 * barred_hits(s, barred), i)
              for i, s in enumerate(sents)]
    return [i for _score, i in sorted(scored, reverse=True)[:k] if _score > 1.0]


def write_again(llm: Any, text: str, own: str, system: str, *, barred: Sequence[str] = (),
                temperature: float = 0.8) -> Tuple[str, int]:
    """(the passage with its furthest sentences written afresh, requests)."""
    sents = _sentences(text)
    picks = furthest(text, own, barred)
    n = 0
    for i in picks:
        before = " ".join(sents[max(0, i - 3):i])
        after = " ".join(sents[i + 1:i + 3])
        prompt = (f"{before} [GAP] {after}\n\nWrite the one sentence that fills [GAP], in the "
                  "same voice, saying what the passage needs there. Only the sentence."
                  + barred_note(barred))
        try:
            new = (llm.generate_text(prompt, system_prompt=system, temperature=temperature,
                                     max_tokens=120) or "").strip().strip('"“”')
        except Exception as e:                              # noqa: BLE001
            print(f"[draft ask] again: {e}")
            new = ""
        n += 1
        new = _sentences(new)[0] if _sentences(new) else ""
        if new and not new.startswith("Error generating text:") and len(new.split()) <= 60:
            sents[i] = new
    # Sentences joined back with the paragraph breaks kept where they were.
    out, k = [], 0
    for para in re.split(r"\n\s*\n", text):
        m = len(_sentences(para))
        out.append(" ".join(sents[k:k + m]))
        k += m
    return "\n\n".join(p for p in out if p.strip()), n


def _tail(text: str, words: int) -> str:
    w = (text or "").split()
    return " ".join(w[-words:]) if len(w) > words else (text or "").strip()


def prior_pages(own_before: str, running: str, words: int = 700) -> str:
    """What the model carries on from: the end of the writer's own chapter
    before (their words, the voice), then the chapter so far once it has
    begun (the story's place). Text a model wrote is never put in the
    writer's part."""
    own = _tail(own_before, words if not running.strip() else words // 2)
    so_far = _tail(running, words // 2) if running.strip() else ""
    return (own + ("\n\n" + so_far if so_far else "")).strip()
