"""The claims report in the Critique (piece F.8).

One report per chapter (an article, a part, an episode), run like the other
reports (Revise ▸ Critique ▸ Reports to run ▸ **Claims**, offered for a true
story only) and saved in the critique history. It lists every claim the
scan finds in the text and, for each, whether a source is attached:

* **Still open**: no source linked to its sentence and no answer;
* **Sourced**: the source's name, as the link carries it (F.7: the outside
  name, "Unnamed source" off the record; the sources list itself is never
  read here, so nothing private reaches a report, an export or a model);
* **Answered**: "Not a claim" or "Common knowledge" (``claims_answers``).

**The app never says a claim is true.** It says whether a source is
attached; the report says so at the top, and so does its export.

* **Without a model** (rule 1): the scan (``claim_checks``), which finds
  figures, dates, quotes, claims credited in the text, superlatives and
  named allegations; it says it is a scan.
* **With a model** (``build_critique_llm``, as every report; rule 2): one
  request with the sentences the scan did not flag and no source covers
  (their text only: never a source, never the sources list) asks which
  state a fact to source. Its picks are listed apart, marked as the
  model's. A model that fails leaves the scan whole.

The report kind is ``AnalysisKind.CLAIMS`` (``"claims"``), kept apart from
``ReportType`` (D.5) as F.6's is, so an older app never files a saved one
under a kind it knows. A Novel never runs it: the box is not shown. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai.analysis_reports import AnalysisKind, link_quotes
from src.ai.chapter_analysis_agent import (
    _ANALYZER_REGISTRY, _BaseAnalyzer, ReportSection, is_local_llm,
)
from src.utils import claim_checks as cc
from src.utils import claim_flags as cf

KIND = AnalysisKind.CLAIMS
LABEL = "Claims"
NOT_TRUE = ("The app never says whether a claim is true. It says whether a source is "
            "attached.")
MAX_SENTENCES, MAX_SENTENCES_LOCAL = 40, 20

SYSTEM = ("You are a fact-checker for a newspaper. You say which sentences state a "
          "specific fact that needs a source. You do not judge whether it is true.")


def applies(project: Any) -> bool:
    """Offered for this project: a true story."""
    return cf.applies(project)


def _w(project: Any, key: str, plural: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key, plural)
    except Exception:
        return key


# ── What the chapter holds ─────────────────────────────────────────────

def _links_by_sentence(chapter: Any) -> List[Tuple[str, str]]:
    """(the linked words, the source's outside name) for each link."""
    try:
        from src.data import source_links as sl
        return [(a.content, a.referenced_name or "a source") for a in sl.links_in(chapter)
                if (a.content or "").strip()]
    except Exception:
        return []


def claims(project: Any, chapter: Any, text: str) -> Dict[str, List[Dict[str, Any]]]:
    """Every claim in ``text``: {"open": [...], "sourced": [...], "answered":
    [...]}, each {"start", "end", "text", "sentence", "what", "source" or
    "answer"}, in reading order."""
    from src.ai import claims_answers
    links = _links_by_sentence(chapter) if chapter is not None else []
    answers = claims_answers.answers(project)
    out: Dict[str, List[Dict[str, Any]]] = {"open": [], "sourced": [], "answered": []}
    pos = 0
    from src.data import script_marks
    people = cf.people(project)          # G.19: a one-word People name, as on Write (F.9)
    for para in (text or "").split("\n"):
        spoken = script_marks.mask(project, para)
        for c in cc.find(spoken, people):
            s0, e0 = c.sentence
            entry = {"start": pos + c.start, "end": pos + c.end, "text": para[c.start:c.end],
                     "sentence": para[s0:e0], "what": list(c.what)}
            names = [name for words, name in links if cf.sourced(spoken, c, [words])]
            answer = answers.get(claims_answers.key_for(entry["text"]))
            if names:
                entry["source"] = ", ".join(dict.fromkeys(names))
                out["sourced"].append(entry)
            elif answer:
                entry["answer"] = answer
                out["answered"].append(entry)
            else:
                out["open"].append(entry)
        pos += len(para) + 1
    return out


def plain_pieces(project: Any, text: str, links: Sequence[str] = ()
                 ) -> List[Tuple[int, int, str]]:
    """The sentences the scan did not flag and no link covers, as (start,
    end, sentence) in ``text``: what the model is asked about."""
    from src.data import script_marks
    out: List[Tuple[int, int, str]] = []
    names = cf.people(project)                    # F.9: one-word names from People
    pos = 0
    for para in (text or "").split("\n"):
        spoken = script_marks.mask(project, para)
        for s, e in cc.plain_sentences(spoken, names):
            piece = cc.Claim(s, e, (s, e))
            if links and cf.sourced(spoken, piece, links):
                continue
            sentence = " ".join(spoken[s:e].split())
            if sentence:
                out.append((pos + s, pos + e, sentence))
        pos += len(para) + 1
    return out


# ── The model's reading ────────────────────────────────────────────────

_PICK = re.compile(r"^\s*\**\s*(\d{1,3})\s*[:.)\-–]\s*(.*)$", re.M)


def model_prompt(sentences: Sequence[str], compact: bool = False) -> str:
    limit = MAX_SENTENCES_LOCAL if compact else MAX_SENTENCES
    listed = "\n".join(f"{n}. {s[:300]}" for n, s in enumerate(sentences[:limit], 1))
    return ("These sentences are from a nonfiction piece. Which of them state a specific "
            "fact that a fact-checker would want a source for: an event, a number in "
            "words, who did or said what? Leave out opinions, common knowledge, and what "
            "the writer saw or did.\n\n"
            f"{listed}\n\n"
            "Answer with one line per sentence that needs a source, nothing else:\n"
            "<number>: <the fact, in under 12 words>\n"
            "If none does, answer NONE.")


def parse_model(reply: str, count: int) -> Dict[str, Any]:
    reply = reply or ""
    picks: List[int] = []
    why: Dict[int, str] = {}
    for m in _PICK.finditer(reply):
        n = int(m.group(1)) - 1
        if 0 <= n < count and n not in why:
            picks.append(n)
            why[n] = m.group(2).strip().strip('"“”')
    if not picks and "NONE" not in reply.upper():
        raise RuntimeError("the model's answer couldn't be read")
    return {"picks": picks, "why": why}


# The model's picks scored on the marked passages (``score_claims.py --model``,
# 28 Nov 2026, round 38b, the app closed): (right, picked). Far below four in
# five, so they stay a labelled list here and are never drawn on Write (F.8;
# F.15 says so in the report).
MODEL_SCORE = (7, 27)          # rerun 28 Nov (round 42b); was 7 of 26 on 27 Nov
MODEL_SCORE_LINE = (f"On marked passages {MODEL_SCORE[0]} of its {MODEL_SCORE[1]} picks were "
                    f"claims ({round(100 * MODEL_SCORE[0] / MODEL_SCORE[1])}%), so these are "
                    "suggestions to look at, never marked on Write.")


def ask_model(llm: Any, sentences: Sequence[str], compact: bool = False) -> Dict[str, Any]:
    limit = MAX_SENTENCES_LOCAL if compact else MAX_SENTENCES
    prompt = model_prompt(sentences, compact)
    reply = llm.generate_text(prompt, SYSTEM, max_tokens=400, temperature=0.1)
    reply = reply if isinstance(reply, str) else str(reply or "")
    if reply.startswith("Error generating text:"):
        raise RuntimeError(reply.split(":", 1)[1].strip())
    out = parse_model(reply, min(len(sentences), limit))
    out.update(prompt=prompt, system=SYSTEM, reply=reply)
    return out


#: X.10: the sentences are asked about in rounds of ``MAX_SENTENCES`` (20 on
#: a small model), at most this many, so a long piece is read to its end.
MOST_ROUNDS = 12


def ask_all(llm: Any, sentences: Sequence[str], compact: bool = False) -> Dict[str, Any]:
    """``ask_model`` over every sentence, a round at a time (before X.10 only
    the first 40, or 20, were asked about, silently). Picks are numbered in
    ``sentences``; ``read`` says how many were asked about and in how many
    requests. The first round's request is kept as ``prompt`` (the rated
    rows)."""
    limit = MAX_SENTENCES_LOCAL if compact else MAX_SENTENCES
    picks: List[int] = []
    why: Dict[int, str] = {}
    first: Dict[str, Any] = {}
    asked = 0
    rounds = 0
    for start in range(0, len(sentences), limit):
        if rounds >= MOST_ROUNDS:
            break
        part = list(sentences[start:start + limit])
        got = ask_model(llm, part, compact)
        rounds += 1
        asked += len(part)
        if not first:
            first = got
        for i in got["picks"]:
            picks.append(start + i)
            why[start + i] = got["why"].get(i, "")
    out = {"picks": picks, "why": why, "prompt": first.get("prompt", ""),
           "system": first.get("system", SYSTEM), "reply": first.get("reply", "")}
    total = len(sentences)
    out["read"] = (f"The model read the {asked:,} sentences the scan did not flag"
                   + (f" (of {total:,}; the rest were left out)" if asked < total else "")
                   + (f", in {rounds} requests" if rounds > 1 else "")
                   + ", not all of the text.")
    return out


# ── The report's text ──────────────────────────────────────────────────

def _quote(entry: Dict[str, Any]) -> str:
    s = " ".join(entry["sentence"].split())
    return f"“{s}”" if len(s) <= 220 else f"“{' '.join(entry['text'].split())}”"


def _what(entry: Dict[str, Any]) -> str:
    parts = [cc.WHAT_WORDS[w] for w in cc.ORDER if w in entry["what"]]
    if not parts:
        return "a claim"
    said = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return ("an " if said[0] in "aeiou" else "a ") + said


ANSWER_WORDS = {"not a claim": "Not a claim", "common knowledge": "Common knowledge"}


def fill(section: ReportSection, project: Any, found: Dict[str, List[Dict[str, Any]]],
         model: Optional[List[Tuple[str, str]]] = None, model_name: str = "") -> None:
    chapter = _w(project, "chapter")
    opened, sourced, answered = found["open"], found["sourced"], found["answered"]
    total = len(opened) + len(sourced) + len(answered)
    lines = [f"_{NOT_TRUE}_", "",
             f"_Found by a scan of this {chapter} for figures, dates, quotes, claims credited "
             f"in the text, superlatives and allegations against named people ({cc.score_words()}). "
             "A source linked anywhere in a sentence covers its claims (Write: highlight, "
             "right-click ▸ 🔗 Source)._", "",
             "[Copy the claims list](analysis:claims-copy:x) · "
             "[Export the claims list…](analysis:claims-export:x)", ""]
    lines.append(f"### Still open ({len(opened)})")
    for e in opened:
        text = f"{_quote(e)} — {_what(e)}, no source attached."
        lines.append(f"- {text}")
        (section.major_issues if cc.ALLEGATION in e["what"] else section.minor_issues).append(
            f"No source: {_quote(e)}")
    if not opened:
        lines.append("- None: every claim found has a source or an answer.")
    lines += ["", f"### Sourced ({len(sourced)})"]
    for e in sourced:
        lines.append(f"- {_quote(e)} — {e['source']}")
        section.strengths.append(f"Sourced to {e['source']}: {_quote(e)}")
    if not sourced:
        lines.append("- None yet.")
    if answered:
        lines += ["", f"### Answered ({len(answered)})"]
        for e in answered:
            lines.append(f"- {_quote(e)} — {ANSWER_WORDS.get(e['answer'], e['answer'])}")
    if model is not None:
        lines += ["", f"### Claims in plain sentences: the model's reading ({len(model)})",
                  "_One reader's view of the sentences the scan did not flag; check each. "
                  + MODEL_SCORE_LINE + "_"]
        from src.data import answer_scores                 # M.2: scored per model
        mine = answer_scores.model_line(project, "claim", model_name)
        if mine:
            lines.append(f"_{mine}_")
        issue = answer_scores.model_is_issue(project, "claim", model_name)
        for sentence, why in model:
            line = f"“{sentence}”" + (f" — {why}" if why else "")
            lines.append(f"- {line}")
            (section.minor_issues if issue else section.findings).append(
                f"The model: may need a source: “{sentence}”")
        if not model:
            lines.append("- None found.")
    section.narrative = "\n".join(lines).strip()
    section.metrics = {"claims": total, "sourced": len(sourced), "open": len(opened),
                       "answered": len(answered)}
    if model is not None:
        section.metrics["the model's"] = len(model)
        if model_name:
            section.metrics["model"] = model_name           # M.2: for Right · Not right
    summary = (f"{total} claim{'s' if total != 1 else ''}: {len(sourced)} sourced, "
               f"{len(opened)} still open" + (f", {len(answered)} answered" if answered else "")
               + ".")
    section.summary = summary


def export_text(project: Any, sections: Sequence[ReportSection], title: str = "") -> str:
    """The claims lists of a run, for an editor or a lawyer (Markdown, links
    taken out)."""
    import time
    name = title or getattr(project, "name", "") or "Claims"
    out = [f"# Claims: {name}", "", f"_{NOT_TRUE}_", "",
           f"Listed {time.strftime('%d %B %Y')}.", ""]
    for s in sections:
        body = s.narrative or ""
        body = re.sub(r"\s*\[↗\]\([^)]*\)", "", body)
        body = re.sub(r"\[([^\]]+)\]\((?:analysis|wa-goto|goto)[^)]*\)", "", body)
        body = "\n".join(l for l in body.split("\n")
                         if l.strip() not in ("", "·") and not l.startswith(f"_{NOT_TRUE}")
                         and not l.startswith("_Found by a scan"))
        out += [f"## {s.chapter_title}", "", s.summary or "", "", body.strip(), ""]
    return "\n".join(out).rstrip() + "\n"


# ── The report ─────────────────────────────────────────────────────────

class ClaimsAnalyzer(_BaseAnalyzer):
    report_type = KIND
    max_tokens = 400

    def run(self, text, chapter_title, chapter_index, genre, manuscript_context,
            rag_context, critique_context, llm) -> ReportSection:
        section = ReportSection(report_type=self.report_type, chapter_title=chapter_title,
                                chapter_index=chapter_index)
        chapter = self._find_chapter(chapter_title)
        found = claims(self.project, chapter, text)
        model = None
        pieces, verdict = [], {}
        if llm is not None:
            self.compact = is_local_llm(llm)
            self._section = section
            try:
                links = cf.stored_links(self.project, chapter) if chapter is not None else []
                pieces = plain_pieces(self.project, text, links)
                if pieces:
                    verdict = ask_all(llm, [p[2] for p in pieces], self.compact)   # X.10: every sentence
                    section.prompt, section.system_prompt = verdict["prompt"], verdict["system"]
                    self._record_call("Claims in plain sentences", "report", verdict["system"],
                                      verdict["prompt"], verdict["reply"])
                    model = [(pieces[i][2], verdict["why"].get(i, "")) for i in verdict["picks"]]
                else:
                    model = []
            except Exception as e:                    # the scan stays whole
                section.findings.append(f"(The model could not read the plain sentences: {e})")
        from src.data import answer_scores
        fill(section, self.project, found, model,
             answer_scores.model_name(llm) if model is not None else "")
        if llm is None:
            section.findings.append("No model is set up, so this is the scan alone. With a "
                                    "model, it also looks for claims in plain sentences.")
        if model is not None and verdict.get("read"):
            section.narrative += f"\n\n_{verdict['read']}_"      # X.10: what the model read
        if chapter is not None:
            section.narrative = link_quotes(section.narrative, chapter, text)
        return section


_ANALYZER_REGISTRY.setdefault(KIND, ClaimsAnalyzer)
