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

**S.1 (28 Nov 2026, the writer's answer to F.6 (b)):** Editorial series
and Journalism are offered the opening and ending parts (the lede and the
kicker), unticked to start (``project_kind.CHECKS``: no ``reports_on``).
Every finding there is a **measure, never an issue**: the flags were
scored on scripts, not articles, and are scored from the writer's own
answers from M.2 on. No model is asked for an article.

**M.2 (28 Nov 2026): scored from the writer's answers.** Each measure and
issue the scan lists, and each of the model's notes, has **Right** · **Not
right** in the Critique (``src/ui/answer_scores_ui.py``). A flag's place
follows the writer's own figure once it has 20 answers
(``answer_scores.is_issue``: four in five right is an issue, below a
measure); until then, the samples'. A model's note is a note until that
model has 20 answers at four in five (``answer_scores.model_is_issue``);
its name is kept in the report's metrics (``"model"``) for the links.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.ai import hook_retention as hr
from src.data import answer_scores
from src.ai import analysis_words
from src.ai.analysis_reports import AnalysisKind, link_quotes
from src.ai.chapter_analysis_agent import (
    _ANALYZER_REGISTRY, _BaseAnalyzer, ReportSection, is_local_llm,
)

KIND = AnalysisKind.HOOK
LABEL = "Hook and retention"

SYSTEM = analysis_words.SYSTEMS["hook"]        # S.11: in the prompt bank


ARTICLE_KINDS = frozenset({"editorial_series", "journalism"})


def for_article(project: Any) -> bool:
    """An Editorial series or Journalism: the lede and the kicker only (S.1)."""
    try:
        from src.models import project_kind as pk
        return pk.kind_of(project) in ARTICLE_KINDS
    except Exception:
        return False


def for_paper(project: Any) -> bool:
    """Academic writing: the report is the paper's Form (Z.16), with no lede
    or kicker."""
    from src.utils import paper_checks
    return paper_checks.for_paper(project)


def applies(project: Any) -> bool:
    """Offered for this project: a Video series or a Podcast; and (S.1) an
    Editorial series or Journalism, its opening and ending as measures; and
    (Z.16) Academic writing, as Form."""
    from src.data import script_marks
    return script_marks.applies(project) or for_article(project) or for_paper(project)


def _w(project: Any, key: str, plural: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key, plural)
    except Exception:
        return {"chapter": "episode", "audience": "listener"}.get(key, key)


# ── The scan, as the report's text ─────────────────────────────────────

def _q(text: str) -> str:
    return f"“{text}”"


def _measure_note(name: str, project: Any = None) -> str:
    mine = answer_scores.verdict_words(project, f"hook:{name}") if project is not None else ""
    if mine:                                   # M.2: the writer's own figure decides
        return f" _(A measure, not an issue: {mine}.)_"
    return f" _(A measure, not an issue: {hr.why(name)}.)_"


def _on(project: Any) -> frozenset:
    """The flags shown as issues: four in five on the samples, or (M.2) in
    the writer's own answers once there are 20."""
    return frozenset(n for n in hr.FLAGS
                     if answer_scores.is_issue(project, f"hook:{n}", hr.meets(n)))


def flag_of(text: str) -> str:
    """The flag a line of this report is (M.2: its Right · Not right are
    counted under ``hook:<flag>``); "" for any other line. Read from the
    words ``fill`` and ``fill_article`` write, so a saved report works too."""
    t = (text or "").strip()
    if t.startswith("Measure: "):
        t = t[9:]
    if t.startswith("No question, turn or reveal in the first"):
        return "no_hook"
    if t.startswith("Nothing in the first") and " will get" in t:
        return "no_promise"
    if (t.startswith("The last") and "don't use the opening" in t) \
            or t.startswith("The ending doesn't come back to the lede"):
        return "not_kept"
    if "with no question, turn or reveal, from" in t:
        return "flat"
    if t.startswith("Nothing in the last") and "gives a reason to" in t:
        return "no_forward"
    if t.startswith("Nothing in the first") and " a way in " in t:
        return "no_way_in"
    if t.startswith("No sign-off and nothing pointing on"):
        return "no_close"
    from src.data import pacing_map                    # G.5: the pacing map's findings
    if pacing_map.is_finding(t):
        return pacing_map.FLAG
    return ""


def fill_article(section: ReportSection, project: Any, res: "hr.Result") -> None:
    """An article's lede and kicker (S.1): the opening and ending parts,
    every finding a measure, never an issue."""
    who = _w(project, "audience")
    flagged = set(res.flags)
    note = (" _(A measure, not an issue: measured on scripts, not on articles; your own "
            "answers will score it.)_")
    lines: List[str] = [
        f"_A scan of the opening (the lede, the first {res.opening_words} words) and the "
        "ending (the kicker). Each finding here is a measure to look at, not an issue._", ""]

    def measure(text: str, name: str = "") -> None:
        if name and answer_scores.meets(project, f"hook:{name}"):   # M.2: earned its place
            lines.append(f"- ⚠ {text}")
            section.minor_issues.append(text)
            return
        lines.append(f"- {text}{note}")
        section.findings.append(f"Measure: {text}")

    def good(text: str) -> None:
        lines.append(f"- ✅ {text}")
        section.strengths.append(text)

    lines.append(f"### The lede (the first {res.opening_words} words)")
    if res.hook is not None:
        what = {"question": "a question", "turn": "a turn", "reveal": "a reveal",
                "promise": "a promise of what's coming"}.get(res.hook.what, "a hook")
        good(f"Opens on {what}: {_q(res.hook.quote)}")
    elif "no_hook" in flagged:
        measure(f"No question, turn or reveal in the first {res.opening_words} words.",
                "no_hook")
    if res.promise is not None:
        good(f"Says what the {who} will get: {_q(res.promise.quote)}")
    elif "no_promise" in flagged:
        measure(f"Nothing in the first {res.opening_words} words says what the {who} will get.",
                "no_promise")
    lines.append("")
    lines.append("### The kicker (the ending)")
    if res.ending:
        lines.append(f"- Ends on: {_q(res.ending)}")
    if res.promise_words:
        if res.returned:
            good("The ending comes back to the lede's words: " + ", ".join(res.returned) + ".")
        else:
            measure("The ending doesn't come back to the lede's words ("
                    + ", ".join(res.promise_words[:5]) + ").", "not_kept")
    section.narrative = "\n".join(lines).strip()
    section.metrics = {"lede words": res.opening_words,
                       "opens on": res.hook.what if res.hook else "none"}
    n = len(section.findings)
    section.summary = (f"{n} measure{'s' if n != 1 else ''} to look at in the lede and the "
                       "kicker." if n else "The lede and the kicker: nothing to look at.")


def add_form(section: ReportSection, project: Any, chapter: Any, text: str) -> None:
    """Z.6: for a part with a form, its measures (``form_measures``) under
    the lede's and the kicker's parts: sentences in the report, never flags
    (nothing added to the findings, the metrics or the scorecard). A part
    with no form: nothing changes."""
    try:
        from src.utils import form_measures as fm
        extra = fm.lines(project, chapter, text)
    except Exception as e:                                  # noqa: BLE001
        print(f"[hook report] the form's measures: {e}")
        return
    if extra:
        section.narrative = ((section.narrative or "") + "\n\n" + "\n".join(extra)).strip()


def fill(section: ReportSection, project: Any, res: "hr.Result") -> None:
    """The scan's findings as the report's narrative and lists."""
    if for_article(project):                 # S.1: the lede and the kicker, measures only
        fill_article(section, project, res)
        return
    on = _on(project)                                   # M.2: the writer's figure, then the samples'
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
            lines.append(f"- {text}{_measure_note(name, project)}")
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
    summarise(section, res)


def summarise(section: ReportSection, res: "hr.Result") -> None:
    """The report's one line (again after G.5's map adds to the lists)."""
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
            f"HOOK: YES or NO — <would a {who} keep going after the first {hr.OPENING_SECONDS} seconds, and "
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
    system = analysis_words.system("hook", llm, project)
    reply = llm.generate_text(prompt, system, max_tokens=200, temperature=0.2)
    reply = reply if isinstance(reply, str) else str(reply or "")
    if reply.startswith("Error generating text:"):
        raise RuntimeError(reply.split(":", 1)[1].strip())
    out = parse_model(reply)
    out.update(prompt=prompt, system=system, reply=reply)
    return out


# The model's answers scored on the marked scripts (``score_hook_checks.py
# --model``, 28 Nov 2026, round 38b, the app closed): (right, answered).
# F.15: an answer that meets four in five (decision 3) is an issue when it
# says no; one below is shown as one reader's view only. M.2: the samples
# no longer decide; the writer's answers per model do (``add_model``).
MODEL_SCORES = {"hook": (11, 15), "kept": (9, 11)}


def model_meets(answer: str) -> bool:
    right, made = MODEL_SCORES.get(answer, (0, 0))
    return made > 0 and right / made >= 0.8


def model_score_line() -> str:
    h, k = MODEL_SCORES["hook"], MODEL_SCORES["kept"]
    return (f"_On the marked scripts the model's hook answer was right {h[0]} times in {h[1]} "
            f"({round(100 * h[0] / h[1])}%) and its kept-promise answer {k[0]} in {k[1]} "
            f"({round(100 * k[0] / k[1])}%). A \"no\" from the model is a note, not an issue, "
            "until your own answers score it (M.2: 20 answers, four in five right)._")


def add_model(section: ReportSection, project: Any, verdict: Dict[str, Any],
              model: str = "") -> None:
    """The model's reading. M.2: its "no" is a note until this model's
    notes of that kind have 20 of the writer's answers at four in five."""
    lines = ["", "### The model's reading (one reader's view)", model_score_line()]
    for note in ("hook", "kept"):
        mine = answer_scores.model_line(project, note, model)
        if mine:
            lines.append(f"_{mine}_")
    if model:
        section.metrics = dict(section.metrics or {})
        section.metrics["model"] = model
    if verdict.get("hook") is not None:
        lines.append(f"- Hook: {'yes' if verdict['hook'] else 'no'} — {verdict['hook_why']}")
        if verdict["hook"] is False:
            (section.major_issues if answer_scores.model_is_issue(project, "hook", model)
             else section.findings).append(f"The model: no hook — {verdict['hook_why']}")
    if verdict.get("promise"):
        lines.append(f"- What the opening promises: {verdict['promise']}")
    if verdict.get("kept") is not None:
        word = "partly" if verdict.get("partly") else ("yes" if verdict["kept"] else "no")
        lines.append(f"- Kept by the ending: {word} — {verdict['kept_why']}")
        if verdict["kept"] is False:
            (section.major_issues if answer_scores.model_is_issue(project, "kept", model)
             else section.findings).append(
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
        if for_paper(self.project):                # Z.16: the paper's Form, no lede or kicker
            from src.utils import paper_checks
            paper_checks.fill(section, self.project, chapter, self.manuscript)
            return section
        prev, nxt = self._neighbours(chapter, chapter_index)
        res = hr.analyze(self.project, text, chapter_id=getattr(chapter, "id", "") or "",
                         has_previous=prev, has_next=nxt)
        fill(section, self.project, res)
        if for_article(self.project):              # Z.6: the form's measures, under the two
            add_form(section, self.project, chapter, text)
        if not for_article(self.project):          # G.5: the pacing map, in Pacing
            from src.ai import pacing_report
            pacing_report.add(section, self.project, text, res)
            summarise(section, res)
        if for_article(self.project):
            pass                                   # S.1: measures only; no model for an article
        elif llm is None:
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
                add_model(section, self.project, verdict, answer_scores.model_name(llm))
            except Exception as e:                    # the scan stays whole
                section.findings.append(f"(The model could not judge the hook: {e})")
        if chapter is not None:
            section.narrative = link_quotes(section.narrative, chapter, text)
        return section


_ANALYZER_REGISTRY.setdefault(KIND, HookAnalyzer)
