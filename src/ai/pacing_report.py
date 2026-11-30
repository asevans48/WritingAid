"""The pacing map in the Hook & retention report (piece G.5).

One part of F.6's report per video or episode, inside **Pacing, in
minutes**: the strip (drawn by the Critique from the figures this part
leaves in the narrative, ``pacing_map.token``; ``src/ui/pacing_map_ui.py``),
then each stretch longer than the limit with nothing new as a finding with
its quote (so the report's ↗ link goes there), then the marks along the
part as a plain list (what a screen reader reads, and what an export
keeps).

The findings are **measures, not issues, until scored** (decision 3):
an issue only when ``hook:still`` meets four in five, on the marked
scripts (``hook_retention.SCORES["still"]``) until the writer has answered
20 of them, then on the writer's own answers (M.2). Nothing is stored.
No model. No Qt.
"""

from __future__ import annotations

from typing import Any, List

from src.data import pacing_map as pm
from src.data import script_marks as sm

HEADING = "#### The pacing map"


def _issue(project: Any) -> bool:
    from src.ai import hook_retention as hr
    from src.data import answer_scores
    return answer_scores.is_issue(project, f"hook:{pm.FLAG}", hr.meets(pm.FLAG))


def _note(project: Any) -> str:
    from src.ai import hook_report
    return hook_report._measure_note(pm.FLAG, project)


def lines(section: Any, project: Any, m: "pm.Map") -> List[str]:
    """The map's lines for the narrative; its findings put in the section's
    lists as F.6's are (an issue, or "Measure: …")."""
    from src.models import project_kind as pk
    chapter = pk.word(project, "chapter")
    out = [f"{HEADING}, {sm.fmt_time(0)} to {sm.fmt_time(m.seconds)}", "", pm.token(m), "",
           f"_Marked along the {chapter}: {pm.marks_word(project, m.kind)}. A stretch of over "
           f"{sm.fmt_length(m.limit)} with {pm.what_counts(project, m.kind)} is listed "
           "(set in Prose Profile ▸ Length). Shaded under the strip: the stretches with no "
           "question, turn or reveal._", ""]
    issue = _issue(project)
    for st in m.still:
        text = pm.finding(project, m, st)
        if issue:
            out.append(f"- ⚠ {text}")
            section.minor_issues.append(text)
        else:
            out.append(f"- {text}{_note(project)}")
            section.findings.append(f"Measure: {text}")
    if not m.still:
        good = (f"No stretch of over {sm.fmt_length(m.limit)} with "
                f"{pm.what_counts(project, m.kind)}.")
        out.append(f"- ✅ {good}")
        section.strengths.append(good)
    if m.points:
        out += ["", f"Along the {chapter} ({len(m.points)} "
                    f"mark{'s' if len(m.points) != 1 else ''}):", ""]
        out += [f"- {pm.point_line(p)}" for p in m.points]
    return out


def add(section: Any, project: Any, text: str, res: Any) -> None:
    """Put the map into the report's Pacing part (a Video series or a
    Podcast; nothing for any other kind)."""
    if not pm.applies(project):
        return
    m = pm.build(project, text, getattr(res, "flat", None))
    if not m.seconds:
        return
    block = "\n".join(lines(section, project, m))
    narrative = section.narrative or ""
    at = narrative.find("### Pacing, in minutes")
    nxt = narrative.find("\n### ", at + 1) if at >= 0 else -1
    if nxt >= 0:
        section.narrative = narrative[:nxt].rstrip("\n") + "\n\n" + block + "\n" + narrative[nxt:]
    else:
        section.narrative = (narrative.rstrip("\n") + "\n\n" + block).strip()
    section.metrics = dict(section.metrics or {})
    section.metrics["still stretches"] = len(m.still)
