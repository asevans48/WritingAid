"""A reader who disagrees (piece Z.7; articles_and_papers.md, *Journalism*).

An op-ed stands or falls on whether it answers the reader who does not
agree. Z.6 says whether the outline has anything under "The other side";
this is the reading a model can give: the strongest objections to the
piece, at most :data:`MOST`, each with whether the piece answers it and the
sentence that does.

* :func:`offered`: the part's form argues (Op-ed, Column, Essay). Nothing
  else, and never a Novel, sees the entry.
* :func:`read`: one request (``character_tests``' runner for
  ``OBJECTIONS``): the kind's block with the form's sentence (Z.3), the
  part's text (fitted to the model), the format once, last. Private details
  are taken out (``privacy.redact``) before it is sent.
* :func:`parse`: the reply's blocks. A reply that cannot be read is no
  reading (``character_prompts.Unreadable``), never a guess; a fourth
  objection is dropped; a quoted sentence that is not in the text is
  dropped and the objection reads :data:`NOT_IN_WORDS`.
* :func:`plain`: with no model, the card says which setting to choose.

A model's reading is a note, shown as the model's, never a flag (decision
3): nothing is underlined, nothing counts in the scorecard, the Companion
does not repeat it. It is kept as the Tests tab keeps a model's reading
(``character_tests.store``: the readiness file, per model, with the words'
fingerprint, so a reading of older words shows as out of date), and the
writer's Right · Not right on it is counted under ``model:objections|<model>``
(``check_outcomes``, scored only). No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.ai import prompt_standard

KIND = "objections"
TITLE = "A reader who disagrees"
REVIEWER_TITLE = "A reviewer's objections"             # Z.16: a paper's section
#: Z.16: the paper's sections a reviewer's objections are offered for.
REVIEW_FORMS = ("introduction", "discussion", "conclusion", "essay")
MOST = 3
REPLY = 700
ANSWERED = {"yes": "Answered", "partly": "Partly answered", "no": "Not answered"}
NOT_IN_WORDS = "Not answered in the piece's own words"

JOB = "test.objections"
READER_LINE = ("You read an argued piece of writing (an op-ed, a column or an essay) as a "
               "well-informed reader who disagrees with it. You judge it; you never rewrite it.")
#: Z.16: the one line changed for a paper: a reviewer for a journal in this
#: field in place of a reader who disagrees.
REVIEWER_LINE = ("You read a section of an academic paper as a reviewer for a journal in this "
                 "field. You judge it; you never rewrite it.")
SYSTEM = prompt_standard.register(JOB, (
    READER_LINE + "\n"
    f"Give the strongest objections such a reader would raise, at most {MOST}, the strongest "
    "first, each in one sentence. For each, say whether the piece answers it: yes, partly or "
    "no. Where it answers yes or partly, copy the one sentence of the piece that answers it, "
    "word for word."))
FORMAT = ("Answer in these lines and nothing else, one block for each objection:\n"
          "OBJECTION: <the objection, in one sentence>\n"
          "ANSWERED: <yes, partly or no>\n"
          "WHERE: <the piece's own sentence that answers it, copied; or none>")


def for_paper(project: Any) -> bool:
    """Academic writing: the reading is a reviewer's (Z.16)."""
    try:
        from src.models import project_kind as pk
        return project is not None and pk.kind_of(project) == "academic"
    except Exception:                                       # noqa: BLE001
        return False


def offered(project: Any, chapter: Any) -> bool:
    """The part's form argues (Op-ed, Column, Essay); for a paper (Z.16),
    its form is Introduction, Discussion, Conclusion or Essay."""
    if project is None or chapter is None:
        return False
    try:
        from src.data import part_forms
        form = part_forms.form_of(project, chapter)
    except Exception:                                       # noqa: BLE001
        return False
    if form is None:
        return False
    if for_paper(project):
        return form.key in REVIEW_FORMS
    return bool(form.argues)


def title(project: Any = None) -> str:
    """"A reader who disagrees"; for a paper, "A reviewer's objections"."""
    return REVIEWER_TITLE if for_paper(project) else TITLE


# ── The request ────────────────────────────────────────────────────────

def system(llm: Any, project: Any) -> str:
    """The system prompt; for a paper (Z.16) with its first line a
    reviewer's, the rest as for an op-ed."""
    out = prompt_standard.system(JOB, llm, "lines", "rules_tests", project)
    if for_paper(project):
        out = out.replace(READER_LINE, REVIEWER_LINE, 1)
    return out


def prompt(project: Any, chapter: Any, text: str, block: str = "") -> str:
    """The request: what the app knows of the piece (the kind's block, the
    form's sentence in it), the piece, the format last. The label is the
    same for every kind (a label is never put in the kind's words)."""
    parts = []
    if block.strip():
        parts.append(block.strip())
    parts.append(f"THE PIECE:\n{text.strip()}")
    parts.append(FORMAT)
    return "\n\n".join(parts)


def _block(project: Any, chapter: Any, text: str) -> str:
    try:
        from src.ai.story_memory import prompt_block
        return prompt_block(project, text, limit=3, chapter=chapter) or ""
    except Exception:                                       # noqa: BLE001
        return ""


def request(llm: Any, project: Any, chapter: Any, text: str) -> Dict[str, Any]:
    """(the system prompt, the request, what was read): fitted to the model,
    private details taken out."""
    from src.ai import context_budget, privacy
    text = (text or "").replace("\r\n", "\n")
    sys_prompt = system(llm, project)
    block = _block(project, chapter, text)
    built, cap = context_budget.shrink_size(
        llm, lambda n: prompt(project, chapter, _cut(text, n), block), sys_prompt,
        max(len(text), 1), REPLY, least=2000, actual=len(text))
    private = privacy.terms(project) if project is not None else []
    if private:
        built = privacy.redact(built, private)
    read = ""
    if cap < len(text):
        words = len(text.split())
        half = len(text[:cap // 2].split())
        read = f"read the first {half:,} and last {half:,} of {words:,} words"
    return {"system": sys_prompt, "prompt": built, "read": read}


def _cut(text: str, chars: int) -> str:
    if len(text) <= chars:
        return text
    return text[:chars // 2] + "\n[…]\n" + text[-(chars // 2):]


# ── The reply ──────────────────────────────────────────────────────────

_FIELD = re.compile(r"^\s*[-*]?\s*\**(OBJECTION|ANSWERED|WHERE)\**\s*[:：]\s*(.*)$", re.I)


def parse(reply: str, text: str) -> Dict[str, Any]:
    """The objections in ``reply``, each placed in ``text``. Raises
    ``character_prompts.Unreadable`` when no whole objection can be read."""
    from src.ai import character_prompts as cp
    from src.ai.story_read import locate
    blocks: List[Dict[str, str]] = []
    cur: Dict[str, str] = {}
    for line in (reply or "").splitlines():
        m = _FIELD.match(line)
        if not m:
            continue
        key, value = m.group(1).lower(), m.group(2).strip()
        if key == "objection":
            if cur.get("objection"):
                blocks.append(cur)
            cur = {"objection": value}
        elif cur:
            cur[key] = value
    if cur.get("objection"):
        blocks.append(cur)
    items: List[Dict[str, Any]] = []
    dropped = 0
    for b in blocks:
        said = (b.get("answered") or "").strip().lower().strip(".*")
        answered = next((k for k in ANSWERED if said.startswith(k)), "")
        if not answered or not b.get("objection"):
            continue                              # cut or half a block: not read
        item: Dict[str, Any] = {"objection": b["objection"][:300], "answered": answered,
                                "quote": "", "start": -1, "end": -1}
        where = (b.get("where") or "").strip().strip('"“”').strip()
        if answered in ("yes", "partly") and where and where.lower() not in ("none", "n/a"):
            at = locate(text, where)
            if at is None:
                dropped += 1
                item["answered"], item["not_in_words"] = "no", True
            else:
                item.update(quote=text[at[0]:at[1]], start=at[0], end=at[1])
        elif answered in ("yes", "partly"):
            item["answered"], item["not_in_words"] = "no", True
        items.append(item)
    if not items:
        raise cp.Unreadable("no objection could be read")
    return {"items": items[:MOST], "dropped": dropped, "extra": max(0, len(items) - MOST)}


def words_for(item: Dict[str, Any]) -> str:
    """"Answered", "Partly answered", "Not answered", or :data:`NOT_IN_WORDS`."""
    if item.get("not_in_words"):
        return NOT_IN_WORDS
    return ANSWERED.get(item.get("answered", ""), "Not answered")


# ── The runner and the card with no model ─────────────────────────────

def model_objections(llm: Any, project: Any, passage: Any, chapter: Any = None,
                     text: str = "") -> Dict[str, Any]:
    """``character_tests.RUNNERS[OBJECTIONS]``: the whole part's reading.
    Raises ``character_prompts.Unreadable`` (and whatever the model raises);
    nothing is kept then."""
    from src.ai import character_tests as ct
    from src.ai import check_room
    whole = (passage.text if passage is not None else "") or text or \
        (getattr(chapter, "content", "") or "")
    asked_for = request(llm, project, chapter, whole)
    asked = check_room.ask(llm, asked_for["prompt"], asked_for["system"], REPLY,
                           temperature=0.3)
    reply = asked.text
    if asked.cut and "\n" in reply.strip():        # a cut last line is not a whole one
        reply = reply.strip().rsplit("\n", 1)[0]
    got = parse(reply, whole)
    shift = passage.start if passage is not None and passage.start > 0 else 0
    for it in got["items"]:
        if it["start"] >= 0:
            it["start"] += shift
            it["end"] += shift
    more = {"dropped": got["dropped"], "test_title": title(project)}
    if asked_for["read"]:
        more["read"] = asked_for["read"]
    if asked.line:
        more["cut"] = asked.line
    return ct.result(KIND, ct.MODEL, passage, chapter, model=ct.model_name(llm),
                     items=got["items"], **more)


def plain(project: Any, passage: Any, chapter: Any = None, notice: str = "",
          text: str = "") -> Dict[str, Any]:
    """No model: the entry says what it needs and which setting gives it."""
    from src.ai import character_tests as ct
    name = title(project)
    return ct.result(KIND, ct.NOTES_BY, passage, chapter, notice=notice, test_title=name,
                     empty=(f"{name} needs a model: it gives the strongest objections to the "
                            "piece and whether the piece answers each. Choose one with "
                            "Change… beside Model on this row, or for Character in "
                            "Settings ▸ Task Routing."))
