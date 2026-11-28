"""The Hook & retention report in the Critique (piece F.6).

One report per video or episode, run like the other reports (Revise ▸
Critique ▸ Reports to run ▸ **Hook & Retention**, offered for Video series
and Podcast only) and saved in the critique history. Its parts:

* **The opening**, **The promise kept**, **Pacing** (in minutes),
  **Between** videos or episodes, and **The ending**, from the scan in
  ``hook_retention`` (no model; rule 1). A flag that met four in five on
  the marked scripts is listed as an issue; the others are measures, and
  the report says so (rule 4).
* **With a model** (``build_critique_llm``, as every report; rule 2) one
  more request judges the hook and whether the ending keeps the opening's
  promise, with the project's story promises (Story ▸ Plot ▸ Promises, the
  promises report's own list) beside them. Its answer is marked as the
  model's. A model that fails leaves the scan whole.

The report kind is ``AnalysisKind.HOOK`` (``"hook_retention"``), kept apart
from ``ReportType`` (D.5), so an older app never files a saved one under a
kind it knows. A Novel never runs it: the box is not shown and
``with_hook`` adds it only for these kinds. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.ai import hook_retention as hr
from src.ai.analysis_reports import AnalysisKind, link_quotes
from src.ai.chapter_analysis_agent import (
    _ANALYZER_REGISTRY, _BaseAnalyzer, ReportSection, is_local_llm,
)

KIND = AnalysisKind.HOOK
LABEL = "Hook and retention"

SYSTEM = ("You are an editor of video and podcast scripts. You judge what a viewer or "
          "listener hears, not how it reads. You are honest and specific.")


def applies(project: Any) -> bool:
    """Offered for this project: a Video series or a Podcast."""
    from src.data import script_marks
    return script_marks.applies(project)


def _w(project: Any, key: str, plural: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key, plural)
    except Exception:
        return {"chapter": "episode", "audience": "listener"}.get(key, key)


# ── The scan, as the report's text ─────────────────────────────────────

def _q(text: str) -> str:
    return f"“{text}”"


def _measure_note(name: str) -> str:
    return f" _(A measure, not an issue: {hr.why(name)}.)_"


def fill(section: ReportSection, project: Any, res: "hr.Result") -> None:
    """The scan's findings as the report's narrative and lists."""
    on = hr.flags_on()
    chapter, chapters = _w(project, "chapter"), _w(project, "chapter", True)
    who = _w(project, "audience")
    flagged = set(res.flags)
    lines: List[str] = [
        f"_A scan of what is heard (cues, speaker labels and headings left out), at "
        f"{hr.pace(project)} words a minute: about {hr.fmt(res.seconds)} in all. Marked ⚠ "
        "are the findings that were right four times in five on marked scripts; the "
        "others are measures to look at._", ""]

    def issue(name: str, text: str, major: bool = True) -> None:
        if name in on:
            lines.append(f"- ⚠ {text}")
            (section.major_issues if major else section.minor_issues).append(text)
        else:
            lines.append(f"- {text}{_measure_note(name)}")
            section.findings.append(f"Measure: {text}")

    def good(text: str) -> None:
        lines.append(f"- ✅ {text}")
        section.strengths.append(text)

    # The opening.
    lines.append(f"### The opening (the first {hr.OPENING_SECONDS} seconds, "
                 f"about {res.opening_words} words)")
    if res.hook is not None:
        what = {"question": "a question", "turn": "a turn", "reveal": "a reveal",
                "promise": "a promise of what's coming"}.get(res.hook.what, "a hook")
        good(f"Hook at {hr.fmt(res.hook.seconds)}, {what}: {_q(res.hook.quote)}")
    elif "no_hook" in flagged:
        issue("no_hook", f"No question, turn or reveal in the first {hr.OPENING_SECONDS} "
                         f"seconds: a {who} decides in the first half minute.")
    if res.promise is not None:
        good(f"Promise at {hr.fmt(res.promise.seconds)}: {_q(res.promise.quote)}")
    elif "no_promise" in flagged:
        issue("no_promise", f"Nothing in the first {hr.OPENING_SECONDS} seconds says what "
                            f"the {who} will get from this {chapter}.", major=False)
    lines.append("")

    # The promise kept.
    lines.append("### The promise kept")
    if res.promise_words:
        if res.returned:
            good(f"The last {hr.ENDING_SECONDS} seconds come back to the opening's words: "
                 + ", ".join(res.returned) + ".")
        else:
            issue("not_kept", f"The last {hr.ENDING_SECONDS} seconds don't use the opening "
                              "promise's words (" + ", ".join(res.promise_words[:5]) + ").")
    else:
        lines.append("- No promise or opening question to keep.")
    lines.append("")

    # Pacing.
    lines.append("### Pacing, in minutes")
    scan = [st for st in res.flat if not st.tension]
    for st in scan:
        issue("flat", f"{hr.fmt(st.start)}–{hr.fmt(st.end)} ({hr.fmt_span(st.end - st.start)}) "
                      f"with no question, turn or reveal, from {_q(st.quote)}")
    if not scan:
        good(f"No stretch of over {hr.fmt_span(hr.FLAT_SECONDS)} without a question, turn or "
             "reveal.")
    for st in res.flat:
        if st.tension:
            text = (f"{hr.fmt(st.start)}–{hr.fmt(st.end)}: {st.quote} rated low in tension "
                    "(the tension curve, the model's ratings).")
            lines.append(f"- {text}")
            section.findings.append(text)
    if len(res.scenes) > 1:
        bits = []
        for sc in res.scenes:
            t = f" (tension {sc.tension} of 5)" if sc.tension is not None else ""
            bits.append(f"{sc.number}: {hr.fmt(sc.start)}–{hr.fmt(sc.end)}{t}")
        lines.append("- Scenes: " + " · ".join(bits))
    lines.append("")

    # Between parts.
    lines.append(f"### Between {chapters}")
    if res.has_next:
        if res.forward is not None:
            good(f"Ends pointing on, at {hr.fmt(res.forward.seconds)}: {_q(res.forward.quote)}")
        else:
            issue("no_forward", f"Nothing in the last {hr.ENDING_SECONDS} seconds gives a "
                                f"reason to {'watch' if who == 'viewer' else 'hear'} the next "
                                f"{chapter}.")
    else:
        lines.append(f"- The last {chapter} here: pointing on is optional.")
    if res.has_previous:
        if res.way_in is not None:
            good(f"A way in for someone new, at {hr.fmt(res.way_in.seconds)}: "
                 f"{_q(res.way_in.quote)}")
        else:
            issue("no_way_in", f"Nothing in the first {hr.OPENING_SECONDS} seconds gives a "
                               f"new {who} a way in (a line on where the story is).",
                  major=False)
    else:
        lines.append(f"- The first {chapter}: no way in is needed.")
    lines.append("")

    # The ending.
    lines.append("### The ending")
    if res.close is not None:
        good(f"A close at {hr.fmt(res.close.seconds)}: {_q(res.close.quote)}")
    elif res.forward is not None:
        lines.append(f"- Ends on a line pointing on: {_q(res.forward.quote)}")
    else:
        issue("no_close", f"No sign-off and nothing pointing on: it stops at {_q(res.ending)}",
              major=False)
    if res.cta is not None:
        lines.append(f"- Call to action at {hr.fmt(res.cta.seconds)}: {_q(res.cta.quote)}")
    else:
        lines.append(f"- No call to action. Add one only if you want the {who} to do "
                     "something (subscribe, follow, a link).")
    section.narrative = "\n".join(lines).strip()
    section.metrics = {"runtime": hr.fmt(res.seconds),
                       "first hook": hr.fmt(res.hook.seconds) if res.hook else "none",
                       "flat stretches": len(scan)}
    problems = section.major_issues + section.minor_issues
    if problems:
        summary = (f"{len(problems)} thing{'s' if len(problems) != 1 else ''} to look at: "
                   + "; ".join(problems))
    else:
        summary = ((f"A hook at {hr.fmt(res.hook.seconds)}" if res.hook else "Nothing flagged")
                   + (f"; {len(section.findings)} measure(s) to look at." if section.findings
                      else "; nothing flagged by the scan."))
    section.summary = summary if len(summary) <= 220 else summary[:219].rstrip() + "…"


# ── The model's judgement ──────────────────────────────────────────────

_LINE = re.compile(r"^\s*\**\s*(HOOK|PROMISE|KEPT)\**\s*:\s*(.+)$", re.I | re.M)


def model_prompt(project: Any, text: str, promises: List[dict], compact: bool = False) -> str:
    spoken = hr.heard(project, text)
    words = spoken.split()
    n = max(1, hr.pace(project) * hr.OPENING_SECONDS // 60)
    opening = " ".join(words[:n])
    ending = " ".join(words[-n:]) if len(words) > n else ""
    who = _w(project, "audience")
    listed = "\n".join(f"- {p.get('title', '')}: {p.get('description', '')}"[:200]
                       for p in (promises or [])[: 6 if compact else 12])
    return (f"THE FIRST {hr.OPENING_SECONDS} SECONDS (what the {who} hears):\n{opening}\n\n"
            + (f"THE LAST {hr.ENDING_SECONDS} SECONDS:\n{ending}\n\n" if ending else "")
            + (f"THE STORY'S PROMISES (from the writer's plan):\n{listed}\n\n" if listed else "")
            + "Answer exactly these three lines, nothing else:\n"
            f"HOOK: YES or NO — <would a {who} keep going after the first 30 seconds, and "
            "why? under 20 words>\n"
            f"PROMISE: <what the opening promises the {who}, under 15 words, or NONE>\n"
            "KEPT: YES, PARTLY or NO — <does the ending keep that promise? under 20 words>")


def parse_model(reply: str) -> Dict[str, Any]:
    found = {k.upper(): v.strip() for k, v in _LINE.findall(reply or "")}
    if "HOOK" not in found:
        raise RuntimeError("the model's answer couldn't be read")

    def yes(v: str) -> Optional[bool]:
        v = (v or "").strip().upper()
        if v.startswith("YES"):
            return True
        if v.startswith("NO") and not v.startswith("NONE"):
            return False
        if v.startswith("PARTLY"):
            return True
        return None

    def why(v: str) -> str:
        return re.sub(r"^(YES|NO|PARTLY)\W*", "", v or "", flags=re.I).strip()

    promise = found.get("PROMISE", "").strip().strip('"“”')
    return {"hook": yes(found["HOOK"]), "hook_why": why(found["HOOK"]),
            "promise": "" if promise.upper() == "NONE" else promise,
            "kept": yes(found.get("KEPT", "")), "kept_why": why(found.get("KEPT", "")),
            "partly": found.get("KEPT", "").strip().upper().startswith("PARTLY")}


def ask_model(llm: Any, project: Any, text: str, promises: List[dict],
              compact: bool = False) -> Dict[str, Any]:
    prompt = model_prompt(project, text, promises, compact)
    reply = llm.generate_text(prompt, SYSTEM, max_tokens=200, temperature=0.2)
    reply = reply if isinstance(reply, str) else str(reply or "")
    if reply.startswith("Error generating text:"):
        raise RuntimeError(reply.split(":", 1)[1].strip())
    out = parse_model(reply)
    out.update(prompt=prompt, system=SYSTEM, reply=reply)
    return out


# The model's answers scored on the marked scripts (``score_hook_checks.py
# --model``, 28 Nov 2026, round 38b, the app closed): (right, answered).
# F.15: an answer that meets four in five (decision 3) is an issue when it
# says no; one below is shown as one reader's view only.
MODEL_SCORES = {"hook": (11, 15), "kept": (9, 11)}


def model_meets(answer: str) -> bool:
    right, made = MODEL_SCORES.get(answer, (0, 0))
    return made > 0 and right / made >= 0.8


def model_score_line() -> str:
    h, k = MODEL_SCORES["hook"], MODEL_SCORES["kept"]
    return (f"_On the marked scripts the model's hook answer was right {h[0]} times in {h[1]} "
            f"({round(100 * h[0] / h[1])}%: below four in five, so a \"no\" is a note, not an "
            f"issue) and its kept-promise answer {k[0]} in {k[1]} "
            f"({round(100 * k[0] / k[1])}%)._")


def add_model(section: ReportSection, project: Any, verdict: Dict[str, Any]) -> None:
    lines = ["", "### The model's reading (one reader's view)", model_score_line()]
    if verdict.get("hook") is not None:
        lines.append(f"- Hook: {'yes' if verdict['hook'] else 'no'} — {verdict['hook_why']}")
        if verdict["hook"] is False:
            (section.major_issues if model_meets("hook") else section.findings).append(
                f"The model: no hook — {verdict['hook_why']}")
    if verdict.get("promise"):
        lines.append(f"- What the opening promises: {verdict['promise']}")
    if verdict.get("kept") is not None:
        word = "partly" if verdict.get("partly") else ("yes" if verdict["kept"] else "no")
        lines.append(f"- Kept by the ending: {word} — {verdict['kept_why']}")
        if verdict["kept"] is False:
            (section.major_issues if model_meets("kept") else section.findings).append(
                f"The model: the ending doesn't keep the promise — {verdict['kept_why']}")
    section.narrative = (section.narrative + "\n" + "\n".join(lines)).strip()


# ── The report ─────────────────────────────────────────────────────────

class HookAnalyzer(_BaseAnalyzer):
    report_type = KIND
    max_tokens = 200

    def _neighbours(self, chapter: Any, chapter_index: int):
        chapters = list(getattr(self.manuscript, "chapters", None) or [])
        at = next((i for i, c in enumerate(chapters) if c is chapter), None)
        if at is None:
            at = chapter_index if 0 <= chapter_index < len(chapters) else None
        if at is None:
            return False, False
        return at > 0, at < len(chapters) - 1

    def run(self, text, chapter_title, chapter_index, genre, manuscript_context,
            rag_context, critique_context, llm) -> ReportSection:
        section = ReportSection(report_type=self.report_type, chapter_title=chapter_title,
                                chapter_index=chapter_index)
        chapter = self._find_chapter(chapter_title)
        prev, nxt = self._neighbours(chapter, chapter_index)
        res = hr.analyze(self.project, text, chapter_id=getattr(chapter, "id", "") or "",
                         has_previous=prev, has_next=nxt)
        fill(section, self.project, res)
        if llm is None:
            section.findings.append("No model is set up, so this is the scan alone. With a "
                                    "model, it also judges the hook and the promise.")
        else:
            self.compact = is_local_llm(llm)
            self._section = section
            try:
                from src.ai.chat_actions import promise_check_inputs
                promises = promise_check_inputs(self.project)[0] if self.project else []
                verdict = ask_model(llm, self.project, text, promises, self.compact)
                section.prompt, section.system_prompt = verdict["prompt"], verdict["system"]
                self._record_call("Hook and promise", "report", verdict["system"],
                                  verdict["prompt"], verdict["reply"])
                add_model(section, self.project, verdict)
            except Exception as e:                    # the scan stays whole
                section.findings.append(f"(The model could not judge the hook: {e})")
        if chapter is not None:
            section.narrative = link_quotes(section.narrative, chapter, text)
        return section


_ANALYZER_REGISTRY.setdefault(KIND, HookAnalyzer)
