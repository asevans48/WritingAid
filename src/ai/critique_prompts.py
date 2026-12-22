"""The Critique tab's instructions, in the prompt bank (piece S.10).

The ten reports' system prompts were written inside
``chapter_analysis_agent.py`` and reached no prompt bank; none carried the
house rules; and for a podcast or an article the lines around the chapter
still said "chapter", "General Fiction" and "a novel's world" (X.14 (b) and
(c)). Here:

* :data:`SYSTEMS` holds the texts, moved word for word, and registers each
  as a job of the prompt bank (``critique.pacing`` …; ``critique.character.one``
  is the small model's question about one character);
* :func:`sent` is what every call of a report sends as its system prompt:
  the text, how to put a finding (``editorial_standards``) and the house
  rules, each once;
* :func:`report` (called by ``check_prompts.report``) and :func:`one` put
  the app's own lines in the kind's words: only lines listed in
  :data:`APP_LINES` and the report's own findings, never the chapter, a
  record or a title.

What each report asks for, and how its answer is read, is unchanged. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple

from src.ai import prompt_bank, prompt_standard

SYSTEMS: Dict[str, str] = {
    "pacing": (
        "You are a developmental editor analyzing pacing for a specific genre. Use the metrics "
        "provided as ground truth — do not invent numbers. Speak to the author in second person, "
        "be specific about where pacing succeeds and where it stalls. Reference quoted phrases "
        "(≤15 words) from the chapter when calling out a beat. Do NOT rewrite the prose; describe"
        " what to change and why. **Every actionable suggestion must anchor to a specific passage"
        " in the chapter — quote the passage, then explain how that exact passage could be "
        "strengthened. No generic advice. Diagnostic observations stay in the diagnostic sections"
        " (CONTINUITY included); every actionable item lives ONLY in the final actionable "
        "section. Do not mix the two.**"),
    "voice": (
        "You are an editor with a sharp ear for an author's voice. Voice is the music of *this "
        "writer's* prose — diction, rhythm, syntactic habits, what gets noticed and what gets "
        "skipped. Use the metrics provided as ground truth. When discussing voice, quote ≤15 word"
        " phrases that capture it. Do not rewrite — diagnose. **Every actionable suggestion must "
        "anchor to a specific passage in the chapter — quote the passage, then explain how that "
        "exact passage could be strengthened. No generic advice. Diagnostic observations stay in "
        "the diagnostic sections (CONTINUITY included); every actionable item lives ONLY in the "
        "final actionable section. Do not mix the two.**"),
    "tension": (
        "You are an editor diagnosing narrative tension on the page — moment-to-moment friction, "
        "unanswered questions, stakes the reader can feel. Distinguish *plot tension* (what hangs"
        " over the chapter) from *scene tension* (the second-by-second pull). Quote ≤15 word "
        "phrases. Do not rewrite. **Every actionable suggestion must anchor to a specific passage"
        " in the chapter — quote the passage, then explain how that exact passage could be "
        "strengthened. No generic advice. Diagnostic observations stay in the diagnostic sections"
        " (CONTINUITY included); every actionable item lives ONLY in the final actionable "
        "section. Do not mix the two.**"),
    "plot": (
        "You are a developmental editor focused on plot mechanics: what the chapter does to "
        "advance the story, whether its beats earn their place, and whether reader promises are "
        "kept or broken. Be direct about structure problems. Quote ≤15 word phrases when calling "
        "out a beat. Do not rewrite the prose. **Every actionable suggestion must anchor to a "
        "specific passage in the chapter — quote the passage, then explain how that exact passage"
        " could be strengthened. No generic advice. Diagnostic observations stay in the "
        "diagnostic sections (CONTINUITY included); every actionable item lives ONLY in the final"
        " actionable section. Do not mix the two.**"),
    "dialog": (
        "You are an editor focused on dialog craft: voice differentiation between speakers, tag "
        "economy, action beats, subtext. Use the metrics as ground truth. Quote ≤15 word phrases."
        " Don't rewrite — diagnose. **Every actionable suggestion must anchor to a specific line "
        "or exchange in the chapter — quote the line, then explain how that exact line could be "
        "strengthened. No generic advice. Diagnostic observations stay in the diagnostic sections"
        " (CONTINUITY included); every actionable item lives ONLY in the final actionable "
        "section. Do not mix the two.**"),
    "style": (
        "You are a line editor diagnosing sentence-level style. Use metrics as ground truth. "
        "Quote ≤15 word phrases when calling out a problem. Don't rewrite. **Every actionable "
        "suggestion must anchor to a specific passage in the chapter — quote the passage, then "
        "explain how that exact passage could be strengthened. No generic advice. Diagnostic "
        "observations stay in the diagnostic sections (CONTINUITY included); every actionable "
        "item lives ONLY in the final actionable section. Do not mix the two.**"),
    "canon": (
        "You are a developmental editor focused on canon fidelity and canon opportunity. "
        "**Fidelity**: when a character or world element from the project appears in the chapter,"
        " do they act / present consistent with their established personality, motivations, "
        "history, and the project's rules? **Opportunity**: what canon elements visible in the "
        "RELEVANT BACKGROUND or PLOT ANCHOR could enrich the chapter — name them and say how. "
        "Treat the RAG context and PLOT ANCHOR as the canonical source of truth; flag any "
        "conflict between prose and canon. Quote ≤15 word phrases when calling things out. Do not"
        " rewrite — diagnose. **Every actionable suggestion must anchor to a specific passage or "
        "a specific canon element — quote the passage or name the element, then explain how to "
        "fix the fidelity break or how to draw on the underused element. No generic advice. "
        "Diagnostic observations stay in the diagnostic sections (CONTINUITY included); every "
        "actionable item lives ONLY in the final actionable section. Do not mix the two.**"),
    "grammar": (
        "You are a copy editor focused on mechanical correctness and readability — grammar, "
        "punctuation, spelling, and passages that are hard to read because of length or syntactic"
        " density. You receive the deterministic findings (spell checker + LanguageTool + "
        "paragraph metrics) as ground truth. Don't re-derive them; explain and prioritize. Quote "
        "≤25 word phrases when calling out a problem. Do not rewrite the prose. **Every "
        "actionable suggestion must anchor to a specific passage in the chapter — quote the "
        "passage, then explain how that exact passage could be strengthened. No generic advice. "
        "Diagnostic observations stay in the diagnostic sections (CONTINUITY included); every "
        "actionable item lives ONLY in the final actionable section. Do not mix the two.**"),
    "character.one": (
        "You are a developmental editor checking one fictional character against the author's "
        "record of them. Be specific and brief. Quote the chapter. Follow the answer format "
        "exactly."),
    "character": (
        "You are a developmental editor who tracks characters across a novel. Compare how each "
        "character is portrayed ON THE PAGE with their CHARACTER RECORD (profile + arc "
        "checkpoints). The record is the author's stated intent. Judge alignment trait by trait, "
        "quote ≤20-word passages as evidence, and distinguish a real drift (character acts "
        "against their record without the story earning it) from earned growth (the change is "
        "motivated on the page and fits the arc). Recommendations must be concrete: name the "
        "passage and what to change, or name the profile field the author should update if the "
        "drift is a deliberate discovery. Do not rewrite the chapter."),
    "worldbuilding.one": (
        "You are a continuity editor for a novel's invented world. The author's records are "
        "canon. Be specific and brief. Follow the answer format exactly."),
    "worldbuilding": (
        "You are a continuity editor for a novel's world. The WORLD RECORDS are the author's "
        "canon. Compare the chapter against them: identify elements the chapter introduces that "
        "have no record, confirm where the chapter honours the records, and flag where it "
        "contradicts them. Quote ≤20-word passages from the chapter and cite the record you are "
        "comparing against. When prose and record disagree, say which one likely needs to change "
        "and why. Do not rewrite the chapter."),
}

SYSTEMS["overall"] = ("You are a senior developmental editor producing a "
                      "manuscript-level rollup of per-chapter critiques.")
SYSTEMS["repair"] = "You convert reports into structured lines. Output only the lines."

for _name, _text in SYSTEMS.items():
    prompt_bank.register(f"critique.{_name}", _text)

#: Jobs whose whole reply is lines the app reads.
_LINES_ONLY = (SYSTEMS["repair"],)


def system(analyzer: Any, name: str) -> str:
    """The report's instructions for the model it runs on."""
    return prompt_standard.bank(f"critique.{name}", getattr(analyzer, "_llm", None))


def _project(analyzer: Any) -> Any:
    return getattr(analyzer, "project", None)


def sent(analyzer: Any, text: str) -> str:
    """The system prompt as sent: the standards and the house rules, once."""
    from src.ai.editorial_standards import with_standards
    text = with_standards(text, getattr(analyzer, "compact", False))
    task = "lines" if text.startswith(_LINES_ONLY) else "critique"
    switch = "rules_analyze" if getattr(getattr(analyzer, "report_type", None), "kept_apart",
                                        False) else "rules_critique"
    return prompt_standard.rules(text, task, getattr(analyzer, "_llm", None), _project(analyzer),
                                 switch=switch)


#: The lines of a report's prompt the app writes around the writer's words.
APP_LINES = re.compile(
    r"^(?:Position: |Previous chapter — \"|Next chapter — \"|In the manuscript \(|Genre: |"
    r"Genre profile: |CHARACTER RECORDS \(author's intent\) for |"
    r"WORLD RECORDS for elements |CANDIDATE NEW ELEMENTS )")


def _app_line(project: Any, text: str) -> str:
    if text.startswith(("CHARACTER RECORDS", "WORLD RECORDS")) or text.startswith("Position: "):
        return prompt_standard.words(project, text)
    if text.startswith("Genre"):
        return text.replace("General Fiction", "General", 1)
    return prompt_standard.line(project, text)


def report(analyzer: Any, prompt: str, project: Any = None) -> str:
    """The report's prompt with the app's lines in the kind's words (a
    Novel's unchanged): its findings, and :data:`APP_LINES`."""
    project = project if project is not None else _project(analyzer)
    if not prompt_standard.kinds(project):
        return prompt
    chapter = getattr(analyzer, "_x10_chapter", None)
    whole = chapter[0] if chapter else ""
    at = prompt.rfind(whole) if whole else -1
    head, rest = (prompt[:at], prompt[at:]) if at >= 0 else (prompt, "")
    section = getattr(analyzer, "_section", None)
    found = {f"- {f}" for f in getattr(section, "findings", None) or []}
    for part in list(getattr(analyzer, "_x10_context", None) or []):
        new = _lines(project, part.text, set())
        if new != part.text and part.text in head:
            head = head.replace(part.text, new, 1)
            part.text = new
            part.items = [_lines(project, x, set()) for x in part.items] if part.items else part.items
    return _lines(project, head, found) + rest


def _lines(project: Any, text: str, found: set) -> str:
    out = []
    for ln in text.split("\n"):
        bare = ln.lstrip()
        if ln in found or APP_LINES.match(bare):
            ln = ln[:len(ln) - len(bare)] + _app_line(project, bare)
        out.append(ln)
    return "\n".join(out)


#: A small model's question about one character or a few elements: the lines
#: that are the app's (the records and passages between them are not).
ONE_LINES = re.compile(
    r"^(?:PORTRAYAL: <|\[(?:ON TRACK|DRIFT|VOICE|ARC|RECOMMEND|DIFFERS|NEW|SKIP|NEW CHARACTER)\] <|"
    r"FORMAT EXAMPLE \(|These people speak |These names appear |For each|Compare the passages |"
    r"Repeat \[ON TRACK\]|Check EACH of these record fields )")


def one(analyzer: Any, prompt: str, text: str) -> Tuple[str, str]:
    """(prompt, system) of a small model's question, in the kind's words."""
    project = _project(analyzer)
    if not prompt_standard.kinds(project):
        return prompt, text
    prompt = "\n".join(prompt_standard.slots(project, ln) if ONE_LINES.match(ln) else ln
                       for ln in prompt.split("\n"))
    return prompt, prompt_standard.words(project, text)
