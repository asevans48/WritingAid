"""The Paper package (piece Z.14): a paper's title, authors, abstract,
keywords and acknowledgements, where an article has its Article package
(Publish ▸ Publishing, the list's first entry, "📦 Paper package").

For Academic writing only (``KINDS``), and for a whole paper: the package's
For list holds each paper, never its sections (``media_package.parts``).
Stored as every package document is, in ``<project>.submission.json``
(9.3's store), under the paper's own scope, and only when the writer opens
or changes a document.

* **Title:** the paper's name until the writer changes it (``FOLLOWS``).
* **Authors:** one a line, "Name, affiliation". Typed.
* **Abstract:** a template with a length line ("Length: 150 to 250 words",
  the writer's to change) and five prompts in square brackets, named by the
  paper's sections: what is known, the question, what was done, what was
  found, what it means. **Draft** with a model fills it from the paper;
  what the draft states that the paper does not hold is listed under **Not
  in the paper** (``not_in_reporting.missing``, no model) before the writer
  keeps it. The only document ever drafted.
* **Keywords:** four to six, a comma between. Typed.
* **Acknowledgements:** typed.

What is still a [bracketed] prompt is left out of Export Paper. Nothing
here reads the sources file. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from src.ai import prompt_standard

KINDS = ("academic",)
TITLE, AUTHORS, ABSTRACT, KEYWORDS, ACKS = ("paper_title", "paper_authors", "paper_abstract",
                                           "paper_keywords", "paper_acknowledgements")
DOCS = (TITLE, AUTHORS, ABSTRACT, KEYWORDS, ACKS)
LABELS = {TITLE: "Title", AUTHORS: "Authors", ABSTRACT: "Abstract", KEYWORDS: "Keywords",
          ACKS: "Acknowledgements"}
NOT_DRAFTED = frozenset({TITLE, AUTHORS, KEYWORDS, ACKS})
FOLLOWS = frozenset({TITLE})
NAME = "Paper package"
ABOUT = "Title, authors, abstract, keywords and acknowledgements, for each paper"
NOT_IN = "Not in the paper"

LOW, HIGH = 150, 250                  # an abstract's usual length, in words
LENGTH = re.compile(r"Length:\s*(\d{1,4})\s*(?:to|-|–)\s*(\d{1,4})\s*words", re.I)
_PROMPT = re.compile(r"\[[^\[\]]*\](?!\()")

# The five prompts, and the forms whose section each is drawn from (Z.11's).
PROMPTS: Tuple[Tuple[str, Tuple[str, ...]], ...] = (
    ("What is known", ("introduction", "literature")),
    ("The question", ("introduction", "essay")),
    ("What was done", ("methods",)),
    ("What was found", ("results", "literature")),
    ("What it means", ("discussion", "conclusion", "essay")),
)


def applies(project: Any) -> bool:
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) in KINDS
    except Exception:                                       # noqa: BLE001
        return False


def _mp():
    from src.ai import media_package
    return media_package


# ── The paper's sections ───────────────────────────────────────────────

def sections(p: Any) -> List[Tuple[Any, str, str]]:
    """(chapter, its title, its text) for each section of the paper, in
    order; part pages left out."""
    from src.export.compilation import is_part
    mp = _mp()
    out = []
    for n, ch, text in p.items:
        if is_part(ch):
            continue
        out.append((ch, mp.chapter_title(p.project, ch, n), text))
    return out


def _form_key(project: Any, chapter: Any) -> str:
    try:
        from src.data import part_forms
        form = part_forms.form_of(project, chapter)
        return form.key if form is not None else ""
    except Exception:                                       # noqa: BLE001
        return ""


def section_for(p: Any, forms: Tuple[str, ...]) -> str:
    """The title of the paper's first section with one of ``forms`` ("")."""
    for ch, title, _text in sections(p):
        if _form_key(p.project, ch) in forms:
            return title
    return ""


# ── Filled in without a model ───────────────────────────────────────────

def title_doc(p: Any) -> str:
    return p.title if p.title and p.title != "[Title]" else "[The paper's title]"


def authors_doc(p: Any) -> str:
    from src.ai import submission_package as sp
    name = ""
    try:
        name = sp.facts(p.project, p.ms_scope).get("byline") or ""
    except Exception:                                       # noqa: BLE001
        pass
    first = f"{name}, [affiliation]" if name else "[Name, affiliation]"
    return first + "\n[One author a line: Name, affiliation]"


def length_line(low: int = LOW, high: int = HIGH) -> str:
    return f"[Length: {low} to {high} words. Change the figures to your journal's limit.]"


def abstract_doc(p: Any) -> str:
    """The length line and the five prompts, each named by the section it
    is drawn from where the paper has one."""
    lines = [length_line()]
    for what, forms in PROMPTS:
        where = section_for(p, forms)
        lines.append(f"[{what}" + (f": from your {where}" if where else "") + "]")
    return "\n\n".join(lines)


def keywords_doc(p: Any) -> str:
    return "[Four to six keywords, a comma between]"


def acks_doc(p: Any) -> str:
    return "[Who helped, and who paid for the work. Leave this as it is for none.]"


TEMPLATES = {TITLE: title_doc, AUTHORS: authors_doc, ABSTRACT: abstract_doc,
             KEYWORDS: keywords_doc, ACKS: acks_doc}


def limits(text: str) -> Tuple[int, int]:
    """The abstract's length, from its length line (the writer may change
    the figures); 150 to 250 words when it has none."""
    m = LENGTH.search(text or "")
    if not m:
        return LOW, HIGH
    a, b = int(m.group(1)), int(m.group(2))
    return (min(a, b), max(a, b)) if max(a, b) > 0 else (LOW, HIGH)


def _length_of(text: str) -> str:
    """The length line as the writer has it ("" when there is none)."""
    m = re.search(r"^\s*\[?[^\n]*" + LENGTH.pattern + r"[^\n]*$", text or "", re.I | re.M)
    return m.group(0).strip() if m else ""


def notes(doc: str, project: Any, scope: Optional[str] = None) -> str:
    """The status line's first words for each document."""
    mp = _mp()
    p = mp.part(project, scope)
    what = mp._w(project, "manuscript")
    if doc == TITLE:
        return (f"Title: it follows the {what}'s name until you change it; Export ▸ Export "
                "Paper prints it on the first page.")
    if doc == AUTHORS:
        return "Authors: one a line, “Name, affiliation”; printed under the title."
    if doc == ABSTRACT:
        from src.data import submission_store as store
        text = store.text(project, scope, ABSTRACT)
        low, high = limits(text)
        n = len(strip_prompts(text).split())
        return (f"Abstract: {n} words of {low} to {high} (the length line is yours to "
                "change); Draft fills it from your paper, and lists under Not in the paper "
                "anything it states that the paper does not hold.")
    if doc == KEYWORDS:
        n = len(keywords(project, scope))
        return f"Keywords: {n} of four to six, a comma between."
    return f"Acknowledgements: printed after the last {mp._w(p.project, 'chapter')}."


# ── What the export uses ────────────────────────────────────────────────

def strip_prompts(text: str) -> str:
    from src.ai import article_package as ap
    return ap.strip_prompts(text)


def value(project: Any, scope: Optional[str], doc: str) -> str:
    """A document as the export writes it: the writer's or the model's text
    as stored; the title the writer hasn't changed as the paper's name now;
    nothing stored, the template. Prompts left out. Reading writes nothing."""
    from src.data import submission_store as store
    entry = store.document(project, scope, doc)
    text = entry.get("text") if isinstance(entry.get("text"), str) else ""
    mine = text.strip() and (store.is_edited(entry) or entry.get("source") in ("writer", "model"))
    if not mine and (doc in FOLLOWS or not text.strip()):
        text = TEMPLATES[doc](_mp().part(project, scope))
    return strip_prompts(text)


def authors(project: Any, scope: Optional[str]) -> List[str]:
    return [" ".join(line.split()) for line in value(project, scope, AUTHORS).splitlines()
            if line.strip()]


def keywords(project: Any, scope: Optional[str]) -> List[str]:
    out = []
    for k in re.split(r"[,;\n]", value(project, scope, KEYWORDS)):
        k = " ".join(k.split()).strip(" .")
        if k and k.lower() not in (x.lower() for x in out):
            out.append(k)
    return out


def abstract(project: Any, scope: Optional[str]) -> str:
    """The abstract's paragraphs as exported (no length line, no prompts)."""
    text = value(project, scope, ABSTRACT)
    return "\n\n".join(p.strip() for p in re.split(r"\n\s*\n", text)
                       if p.strip() and not LENGTH.search(p))


# ── With a model ─────────────────────────────────────────────────────────

JOB = "paper.abstract"
SYSTEM = prompt_standard.register(JOB, (
    "You help a writer with the abstract of an academic paper. You write only from the "
    "paper you are given: no finding, figure, name, date, method or source that is not in "
    "it, and no reference to anything outside it.\n"
    "An abstract says, in one paragraph, what is known, the question, what was done, what "
    "was found and what it means, in that order, in plain academic prose."))
FORMAT = ("Write the abstract: one paragraph of {low} to {high} words, and nothing else: no "
          "heading, no notes, no citations.")
WORD_TOKENS = 1.6                      # tokens a word, with room
MIN_WORDS = 40


def reply_tokens(high: int = HIGH) -> int:
    return int(high * WORD_TOKENS) + 40


def ends(text: str) -> str:
    """A section's first and last paragraphs (one, when it has one)."""
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text or "") if p.strip()
             and not p.strip().startswith("#")]
    if not paras:
        return ""
    if len(paras) == 1:
        return paras[0]
    return paras[0] + "\n[…]\n" + paras[-1]


def _cut(text: str, chars: int) -> str:
    if len(text) <= chars:
        return text
    half = max(40, chars // 2)
    return text[:half].rsplit(" ", 1)[0] + " […] " + text[-half:].split(" ", 1)[-1]


def build_prompt(p: Any, block: str, low: int, high: int, each: int = 4000) -> str:
    """The request: the kind's block, each section's first and last
    paragraphs under its title (each cut to ``each`` characters), the
    format last."""
    mp = _mp()
    word = mp._w(p.project, "chapter").upper()
    parts = []
    if block.strip():
        parts.append(block.strip())
    parts.append(f"THE PAPER: “{p.title}”.")
    for _ch, title, text in sections(p):
        got = ends(text)
        if got:
            parts.append(f"{word}: {title}\n{_cut(got, each)}")
    parts.append(FORMAT.format(low=low, high=high))
    return "\n\n".join(parts)


def _block(project: Any, p: Any) -> str:
    try:
        from src.ai.story_memory import prompt_block
        return prompt_block(project, p.text[:4000], limit=3) or ""      # the whole paper's
    except Exception:                                       # noqa: BLE001
        return ""


def request(llm: Any, project: Any, scope: Optional[str]) -> Dict[str, Any]:
    """{"system", "prompt", "low", "high", "paper"}: fitted to the model's
    window (the reply first), private values taken out."""
    from src.ai import context_budget, privacy
    from src.data import submission_store as store
    p = _mp().part(project, scope)
    low, high = limits(store.text(project, scope, ABSTRACT))
    system = prompt_standard.system(JOB, llm, "lines", "rules_abstract", project)
    block = _block(project, p)
    longest = max([len(ends(t)) for _c, _t, t in sections(p)] or [1])
    built, _size = context_budget.shrink_size(
        llm, lambda n: build_prompt(p, block, low, high, n), system, max(longest, 1),
        reply_tokens(high), least=200, actual=longest)
    private = privacy.terms(project) if project is not None else []
    if private:
        built = privacy.redact(built, private)
    return {"system": system, "prompt": built, "low": low, "high": high, "paper": p.text}


def not_in_paper(abstract_text: str, paper: str) -> List[Any]:
    """What the abstract states that the paper does not hold (no model)."""
    if not (abstract_text or "").strip() or not (paper or "").strip():
        return []
    from src.utils import not_in_reporting as nir
    try:
        return nir.missing(abstract_text, paper)
    except Exception as e:                                  # noqa: BLE001
        print(f"[paper] {e}")
        return []


def not_in_line(abstract_text: str, paper: str) -> str:
    """"Not in the paper: “42%” (a figure), …" ("" when nothing)."""
    from src.ai import reporting_check as rc
    rows = not_in_paper(abstract_text, paper)
    if not rows:
        return ""
    said: List[str] = []
    for w, what, _t in (rc.row(m) for m in rows):
        line = f"“{w}” ({what})"
        if line not in said:
            said.append(line)
    return f"{NOT_IN}: " + ", ".join(said) + "."


def draft(llm: Any, doc: str, project: Any, scope: Optional[str] = None) -> Dict[str, Any]:
    """{"text", "model", "fit", "room"}: the model's abstract under the
    writer's length line; "room" lists what it states that the paper does
    not hold. Raises for any other document, with no model, or when the
    reply is too short (the document is unchanged then)."""
    if doc != ABSTRACT:
        raise RuntimeError(f"the {LABELS.get(doc, doc).lower()} is not drafted by a model")
    if llm is None:
        raise RuntimeError("drafting needs a model")
    from src.ai import submission_package as sp
    from src.data import submission_store as store
    asked = request(llm, project, scope)
    reply = sp.generate(llm, asked["prompt"], reply_tokens(asked["high"]),
                        system=asked["system"])
    reply = " ".join((reply or "").split())
    if len(reply.split()) < MIN_WORDS:
        raise RuntimeError("the model's draft was too short to use")
    line = _length_of(store.text(project, scope, ABSTRACT)) or length_line()
    out = {"text": f"{line}\n\n{reply}", "model": str(getattr(llm, "model", "") or "model"),
           "fit": None}
    n = len(reply.split())
    bits = []
    missing = not_in_line(reply, asked["paper"])
    if missing:
        bits.append(missing)
    if n < asked["low"] or n > asked["high"]:
        bits.append(f"It is {n} words; your length line asks for {asked['low']} to "
                    f"{asked['high']}.")
    if bits:
        out["room"] = " ".join(bits)
    return out
