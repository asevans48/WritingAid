"""A request to outline or draft a chapter, read from a chat message (piece A.24, 4 Dec).

:func:`detect` is in ``chat_actions.detect_intent``'s family. It must
name the act (outline, draft, write) and the target (chapter 7, the next
chapter, this chapter, the rest of the story): "draft chapter 7", "write
the next chapter for me", "outline chapter 3 with me". A question ("how
do I outline a chapter?") is not one, nor a request the older paths
already answer ("redo the outline for this chapter from the text").

Returns ``{"kind": "draft", "target": "chapter_outline" | "chapter_draft"
| "story_outline", "chapter": "7" | "next" | "this" | "<title>"}``. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

_NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
              "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "first": 1,
              "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7,
              "eighth": 8, "ninth": 9, "tenth": 10}
_UNIT = r"(?:chapter|part|episode|section)"
_ACT = r"(?P<act>outline|draft|write|plan)"
# "Given the outline", and since the writer's second report (6 Dec) "given
# the chapter outline", "using the chapter's plan", "according to the
# outline for this chapter", "with the beats in the planner".
_PREFACE = (r"(?:given|using|from|following|with|based\s+on|according\s+to|working\s+from|"
            r"going\s+by)\s+(?:the|my|its|this|our)\s+"
            r"(?:(?:chapter(?:['’]s)?|planner(?:['’]s)?|planned)\s+)?"
            r"(?:outline|plan|beats|notes|planner)"
            r"(?:\s+(?:for|of|in)\s+(?:this|the|my)\s+(?:chapter|planner))?")
_POLITE = r"(?:(?:please|now|then|ok|okay|let'?s|let\s+us|help\s+me|i\s+want\s+to|i'?d\s+like\s+(?:you\s+)?to|" \
          r"can\s+you|could\s+you|would\s+you|will\s+you|shall\s+we|we\s+should|go\s+ahead\s+and|" \
          + _PREFACE + r")[\s,]+)*"
_TARGET = (r"(?P<target>(?:the\s+)?rest\s+of\s+the\s+(?:story|book|novel|plot)|"
           r"(?:the\s+)?(?:next|following|coming)\s+" + _UNIT + r"|"
           r"(?:this|the\s+current|the\s+open|my\s+current|(?:the|this)\s+(?:whole|full|entire)|"
           r"the(?=\s+" + _UNIT + r"\s*(?:$|[.!,]|\s+(?:for|from|using|with|based|beat|now|"
           r"please|in\s+full))))\s+" + _UNIT + r"|"
           + _UNIT + r"\s+(?P<num>\d{1,3}|[a-z]+)\b|"
           r"(?:the\s+)?(?P<ord>first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth)\s+"
           + _UNIT + r")")
_REQUEST = re.compile(r"^\s*" + _POLITE + _ACT + r"\s+(?:out\s+)?(?:a\s+draft\s+of\s+|an?\s+outline\s+for\s+|"
                      r"an?\s+outline\s+of\s+)?" + _TARGET
                      + r"(?P<rest>.*)$", re.I | re.S)
_QUESTION = re.compile(r"^\s*(?:how|what|why|when|where|which|who|should|is|are|do|does|did|"
                       r"can\s+i|could\s+i|is\s+it)\b", re.I)
_ABILITY = re.compile(r"^\s*(?:can|could)\s+you\s+(?:outline|draft|write|plan)\s+"
                      r"(?:chapters|books|stories|novels|outlines|drafts)\b", re.I)
_OLD_PATH = re.compile(r"\b(?:from|using|based\s+on)\s+(?:the\s+|its\s+|my\s+)?(?:text|prose|"
                       r"plan|outline|beats|draft)\b", re.I)
_NOT = re.compile(r"\b(?:don'?t|do\s+not|never|not\s+yet|no\s+need)\b", re.I)


_UNITS = ("chapter", "section", "episode")
#: Real words a slip of "chapter" would be taken for.
_REAL = {"charter", "chatter", "chapel", "chapters"}
_TAIL = re.compile(r"(?i)^\s*(?:\d{1,3}|[a-z]+)?\s*(?:for\s+me|with\s+me|please|now|next)?"
                   r"\s*[.!]?\s*$")


def _one_slip(a: str, b: str) -> bool:
    """``a`` is ``b`` with one letter wrong, missing, extra or two swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        if len(diff) == 1:
            return True
        return (len(diff) == 2 and diff[1] == diff[0] + 1
                and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def mend_slip(message: str) -> str:
    """A.38: "draft chaoter 8" read as "draft chapter 8": a word one slip
    from the unit, right after the act, when only a number (and "for me",
    "please") follows it."""
    m = re.match(r"(?i)^(\s*" + _POLITE + _ACT + r"\s+(?:the\s+next\s+|this\s+|the\s+)?)"
                 r"(?P<word>[a-z]+)(?P<tail>.*)$", message or "", re.S)
    if not m:
        return message
    word = m.group("word").lower()
    if word in _UNITS or word in _REAL or len(word) < 5 or not _TAIL.match(m.group("tail")):
        return message
    for unit in _UNITS:
        if _one_slip(word, unit):
            return m.group(1) + unit + m.group("tail")
    return message


# A.61 (8 Dec): a draft asked for again, or a new one: "redo the draft of
# chapter 7", "rewrite this chapter", "write a new draft", "write a draft".
_OF = (r"(?:\s+(?:of|for)\s+(?P<target>(?:this|the\s+current|the\s+open|my|the)\s+" + _UNIT
       + r"|" + _UNIT + r"\s+(?P<num>\d{1,3}|[a-z]+)\b))?")
_AGAIN = re.compile(
    r"^\s*" + _POLITE + r"(?:"
    r"(?P<redo>redo|rewrite|re-?draft|re-?write)\s+(?:(?:the|my|this)\s+)?draft" + _OF + r"|"
    r"(?P<redo2>redo|rewrite|re-?draft|re-?write)\s+(?P<target2>(?:this|the\s+current|the\s+open|"
    r"my|the)\s+" + _UNIT + r"|" + _UNIT + r"\s+(?P<num2>\d{1,3}|[a-z]+)\b)|"
    r"(?:write|draft|start|make|do)\s+(?:(?:a|an|the)\s+(?P<new>new|fresh|another|second|clean)?|(?P<new2>another)\s*)"
    r"\s*draft" + _OF.replace("target>", "target3>").replace("num>", "num3>") + r")"
    r"\s*(?:for\s+me|now|please)?\s*[.!]?\s*$", re.I)


def _again(text: str) -> Optional[Dict[str, Any]]:
    m = _AGAIN.match(text)
    if not m:
        return None
    num = m.group("num") or m.group("num2") or m.group("num3")
    if num:
        n = num.lower()
        ref = n if n.isdigit() else (str(_NUM_WORDS[n]) if n in _NUM_WORDS else "")
        if not ref:
            return None
    else:
        ref = "this"
    out: Dict[str, Any] = {"kind": "draft", "target": "chapter_draft", "chapter": ref}
    if m.group("redo") or m.group("redo2"):
        out["choice"] = "redo"
    elif m.group("new") or m.group("new2"):
        out["choice"] = "new"
    return out


def detect(message: str) -> Optional[Dict[str, Any]]:
    text = mend_slip((message or "").strip())
    if not text or len(text) > 300 or "\n" in text.strip():
        return None
    if _ABILITY.match(text) or _NOT.search(text):
        return None
    if _QUESTION.match(text) and not re.match(r"^\s*(?:can|could|would|will)\s+you\b", text, re.I):
        return None
    again = _again(text)                              # A.61
    if again is not None:
        return again
    m = _REQUEST.match(text)
    if not m:
        # "given the outline for this chapter, please write it": "it" is the
        # chapter only after such an opening
        if re.match(r"(?i)^\s*" + _PREFACE + r"[\s,]+" + _POLITE + r"(?:write|draft)\s+it\s*"
                    r"(?:out|now|please|in\s+full)?\s*[.!]?\s*$", text):
            out: Dict[str, Any] = {"kind": "draft", "target": "chapter_draft", "chapter": "this"}
            return out
        return None
    rest = m.group("rest") or ""
    if re.match(r"\s*['’]s\b", rest) or re.match(r"(?i)\s*(?:summary|description|title|notes?)\b", rest):
        return None                                  # "write chapter 7's summary"
    act = m.group("act").lower()
    old = _OLD_PATH.search(rest)
    if old and not (act in ("write", "draft") and re.search(r"(?i)\b(?:plan|outline|beats)\b",
                                                         old.group(0))):
        return None                 # "write chapter 8 from the outline" is drafting (6 Dec)
    if re.search(r"\?\s*$", text) and re.search(r"(?i)\bhow\b", rest):
        return None
    target_words = m.group("target").lower()
    if "rest of the" in target_words:
        return {"kind": "draft", "target": "story_outline", "chapter": ""}
    if m.group("num"):
        n = m.group("num").lower()
        if n.isdigit():
            ref = n
        elif n in _NUM_WORDS:
            ref = str(_NUM_WORDS[n])
        else:
            return None
    elif m.group("ord"):
        ref = str(_NUM_WORDS[m.group("ord").lower()])
    elif re.search(r"\b(?:next|following|coming)\b", target_words):
        ref = "next"
    else:
        ref = "this"
    target = "chapter_outline" if act in ("outline", "plan") else "chapter_draft"
    out = {"kind": "draft", "target": target, "chapter": ref}
    if re.search(r"(?i)\b(?:with|together\s+with)\s+me\b|\btogether\b", rest):
        out["together"] = True          # 6 Dec: worked through together, not beat by beat
    return out


def chapter_for(project: Any, ref: str, open_chapter: Any = None) -> Any:
    """The chapter ``ref`` names: a number, "this" (the open one), "next"
    (the first after the open one, or the first with no text)."""
    from src.ai import plan_changes
    from src.data.drafted_text import _chapters
    chapters = _chapters(project)
    if ref == "this":
        return open_chapter
    if ref == "next":
        if open_chapter is not None and open_chapter in chapters:
            i = chapters.index(open_chapter)
            return chapters[i + 1] if i + 1 < len(chapters) else None
        return next((c for c in chapters if not (c.content or "").strip()), None)
    return plan_changes.chapter_by_ref(project, ref)
