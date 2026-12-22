"""Claims too much (piece Z.16; articles_and_papers.md, *The sixth kind*).

A style check, the kind ``"overclaim"``: words that state more than
evidence can ("proves", "undoubtedly", "clearly", "obviously", "it is well
known that", "always" or "never" before a finding) and hedges stacked two
deep ("may possibly", "could perhaps suggest"). Each with a message and no
automatic fix: the writer decides what the evidence allows.

* Never inside a quotation (another writer's words are theirs).
* Starts **on** for Academic writing (``project_kind.CHECKS`` ▸
  ``style_on``), off for every other kind; offered, unticked, where a
  true story is (:func:`offered`, the claims check's rule), and never for a
  Novel (hidden in the menu, and :func:`split` drops it there).
* Scored on the invented academic passages in
  ``benchmark/nonfiction/overclaim.json`` (:func:`score`): a pattern that
  flags wrongly more than once in 1,000 words is dropped (:data:`DROPPED`).

No Qt, no model.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

KIND = "overclaim"
LABEL = "Claims too much"

_NEG = re.compile(r"\b(?:not|never|cannot|no|nor|n't|yet to be|hardly|rarely)\W+(?:\w+\W+){0,2}$",
                  re.I)


@dataclass
class Pattern:
    name: str
    rx: "re.Pattern[str]"
    message: str
    keep: Optional[Callable[[str, "re.Match[str]"], bool]] = None   # False: not a claim here


def _not_negated(text: str, m: "re.Match[str]") -> bool:
    return not _NEG.search(text[max(0, m.start() - 40):m.start()])


_CLEAR_NEXT = re.compile(r"\s+(?:visible|defined|marked|labell?ed|separated|distinguished|"
                         r"stated|written|described|set out|identified|delineated|legible|"
                         r"audible|seen|displayed|shown in|indicated|explained|"
                         r"specified|organi[sz]ed|structured|readable)\b", re.I)
_CLEAR_BEFORE = re.compile(r"\b(?:more|less|most|least|as|so|very|how|quite|fairly|"
                           r"be|been|is|are|was|were|and|or|to|state|stated|explain|explained|"
                           r"describe|described|write|written|set out|label|labelled|"
                           r"labeled|define|defined|report|reported)\s+$", re.I)


def _clearly_claims(text: str, m: "re.Match[str]") -> bool:
    """"clearly" as a claim ("clearly shows", "Clearly, …"), not as a manner
    ("clearly visible", "stated clearly", "explained more clearly")."""
    if _CLEAR_NEXT.match(text, m.end()):
        return False
    if _CLEAR_BEFORE.search(text[max(0, m.start() - 30):m.start()]):
        return False
    return True


_FINDING = (r"(?:leads?|led|causes?|caused|results?\s+in|increases?|increased|decreases?|"
            r"decreased|reduces?|reduced|improves?|improved|predicts?|predicted|produces?|"
            r"produced|affects?|affected|holds?|held|occurs?|occurred|works?|worked|fails?|"
            r"failed|explains?|explained|determines?|determined|raises?|raised|lowers?|"
            r"lowered|outperforms?|outperformed|benefits?|harms?)")

PATTERNS: Tuple[Pattern, ...] = (
    Pattern("proves",
            re.compile(r"\b(?:prove[sd]?\s+(?:that|the|our|this|these|its|their|beyond)\b"
                       r"|(?:is|are|was|were|been|be)\s+(?:now\s+|thus\s+|therefore\s+)?proven\b"
                       r"|proven\s+(?:to|that|beyond)\b)", re.I),
            "“Prove” claims more than a study can show: say what the evidence supports "
            "(“shows”, “suggests”, “is consistent with”).", _not_negated),
    Pattern("undoubtedly",
            re.compile(r"\b(?:undoubtedly|indubitably|unquestionably|without (?:a |any )?doubt|"
                       r"beyond (?:any|all) doubt)\b", re.I),
            "Leaves no room for doubt the evidence may not rule out: say how strong it is "
            "instead."),
    Pattern("clearly",
            re.compile(r"\bclearly\b", re.I),
            "“Clearly” asks the reader to agree rather than showing why: give the evidence, "
            "or let the figure speak.", _clearly_claims),
    Pattern("obviously",
            re.compile(r"\b(?:obviously|self-evidently)\b", re.I),
            "What is obvious to you may not be to a reviewer: say why it follows."),
    Pattern("well_known",
            re.compile(r"\b(?:it is|it's|as is)\s+(?:well[- ]known|well[- ]established|"
                       r"common knowledge|widely accepted|generally accepted)(?:\s+that)?\b",
                       re.I),
            "“Well known” to whom? Cite the work that shows it."),
    Pattern("always_never",
            re.compile(r"\b(?:always|never|invariably)\s+(?:\w+ly\s+)?" + _FINDING + r"\b", re.I),
            "“Always” or “never” before a finding claims every case: say what was found, in "
            "how many."),
    Pattern("stacked_hedge",
            re.compile(r"\b(?:(?:may|might|could|can)\s+(?:possibly|perhaps|potentially|"
                       r"conceivably|plausibly)|(?:possibly|perhaps|potentially)\s+(?:may|might|"
                       r"could))\b", re.I),
            "Two hedges where one will do (“may possibly” → “may”): one says the doubt."),
)

#: Patterns dropped for flagging wrongly more than once in 1,000 words on the
#: benchmark's invented academic passages (:func:`score`, step 3). Measured
#: 21 Dec 2026: none (the figures are in Z.16's Outcome).
DROPPED: Set[str] = set()

_QUOTE = re.compile(r"“[^”\n]*”|\"[^\"\n]*\"|‘[^’\n]{3,}’|(?<!\w)'[^'\n]{3,}'(?!\w)")


def _blank_quotes(text: str) -> str:
    """``text`` with every quotation blanked (same length)."""
    return _QUOTE.sub(lambda m: " " * len(m.group(0)), text or "")


@dataclass
class Found:
    pattern: str
    start: int
    end: int
    text: str
    message: str


def find(text: str) -> List[Found]:
    """Each place in ``text`` that claims too much, outside quotations, in
    order. A pattern in :data:`DROPPED` finds nothing."""
    plain = _blank_quotes(text)
    out: List[Found] = []
    for p in PATTERNS:
        if p.name in DROPPED:
            continue
        for m in p.rx.finditer(plain):
            if p.keep is not None and not p.keep(plain, m):
                continue
            out.append(Found(p.name, m.start(), m.end(), text[m.start():m.end()], p.message))
    out.sort(key=lambda f: (f.start, f.end))
    return out


def analyze(text: str, _sentences: Any, kinds: Iterable[str], add: Callable[[Any], None],
            _document: Optional[str] = None) -> None:
    """``style_checks._analyze``'s hook: the issues of one paragraph."""
    if KIND not in set(kinds):
        return
    from src.utils.style_checks import StyleIssue
    for f in find(text):
        add(StyleIssue(KIND, f.start, f.end, f.text, f.message, suggestions=[]))


# ── Where it is offered ────────────────────────────────────────────────

def offered(project: Any) -> bool:
    """A true story (the claims check's rule: every Editorial series,
    Journalism and Academic writing, and a true-story video, podcast or
    novel); never a made-up Novel."""
    if project is None:
        return False
    try:
        from src.data import source_links
        return bool(source_links.applies(project))
    except Exception:                                       # noqa: BLE001
        return False


def split(rules: Any, kinds: Iterable[str]) -> Set[str]:
    """The ticked kinds, without this one where it is not offered."""
    kinds = set(kinds)
    if KIND in kinds and not offered(getattr(rules, "project", None)):
        kinds.discard(KIND)
    return kinds


def show_in_menu(chapter_editor: Any, actions: Dict[str, Any]) -> None:
    """✓ Checks ▾ ▸ Style checks ▸ Claims too much: hidden where not offered."""
    act = actions.get(KIND)
    if act is not None:
        act.setVisible(offered(getattr(chapter_editor, "project", None)))


# ── The score (step 3) ─────────────────────────────────────────────────

BENCHMARK = Path(__file__).resolve().parents[2] / "benchmark" / "nonfiction" / "overclaim.json"


def benchmark() -> List[Dict[str, Any]]:
    """The invented passages: {"text", "meant": [the words a reader would
    want flagged]}."""
    try:
        return list(json.loads(BENCHMARK.read_text(encoding="utf-8")).get("passages") or [])
    except (OSError, ValueError):
        return []


def score(passages: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """{"words", "patterns": {name: {"right", "wrong", "wrong_per_1000"}},
    "drop": [names over one wrong in 1,000 words], "missed": [meant words no
    pattern found]}, every pattern counted (``DROPPED`` is not applied here).
    A flag is right when it falls on words the passage marks as meant."""
    passages = benchmark() if passages is None else passages
    words = sum(len(p.get("text", "").split()) for p in passages)
    table: Dict[str, Dict[str, Any]] = {p.name: {"right": 0, "wrong": []} for p in PATTERNS}
    missed: List[str] = []
    for psg in passages:
        text = psg.get("text", "")
        spans: List[Tuple[int, int, str]] = []
        for x in psg.get("meant") or []:
            at = text.find(x)
            if at >= 0:
                spans.append((at, at + len(x), x))
        hit: Set[str] = set()
        plain = _blank_quotes(text)
        for p in PATTERNS:
            for m in p.rx.finditer(plain):
                if p.keep is not None and not p.keep(plain, m):
                    continue
                match = next((x for s, e, x in spans if s < m.end() and m.start() < e), None)
                if match is None:
                    table[p.name]["wrong"].append(text[max(0, m.start() - 30):m.end() + 30])
                else:
                    table[p.name]["right"] += 1
                    hit.add(match)
        for _s, _e, x in spans:
            if x not in hit:
                missed.append(x)
    out: Dict[str, Any] = {"words": words, "patterns": {}, "drop": [], "missed": missed}
    for name, t in table.items():
        per = round(1000 * len(t["wrong"]) / words, 2) if words else 0.0
        out["patterns"][name] = {"right": t["right"], "wrong": t["wrong"],
                                 "wrong_per_1000": per}
        if per > 1.0:
            out["drop"].append(name)
    return out
