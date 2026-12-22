"""The Emotion report in the Critique (piece C.3; README decision 21).

Revise ▸ Critique ▸ Reports to run gains **Emotion**, a tick box offered
**unticked** for every kind (hidden in a true story: nothing here reads a
real person, F.9). Until the writer ticks it no Critique, readiness result
or cache key changes; the tick is remembered per project (``ticked``,
``remember_tick``: ``<project>.readiness.json`` ▸ ``"emotion_report"``,
``true`` only, written only when the writer changes the tick).

Ticked, it runs prompt 6 (``character_prompts.arc_prompt``) on each
chapter by scene (the scene outline's scenes, with the scene markers) with
the **Character** model (Settings ▸ Character, or the session's choice from
the Tests tab's Change…; with neither, the Critique's own model, as every
task falls back). The report shows:

* **the arc:** per character, one strip of the chapter's scenes with each
  beat's emotion and strength (drawn by ``emotion_report_ui.draw``), then
  the same beats as a list (for a screen reader), each quote with its ↗
  Go to link;
* **the model's notes** (jump, no reaction, told, flat, against the notes),
  each with Right · Not right, counted per model as ``model:arc|<model>``
  (M.2). A note counts as an issue only once that model's notes have 20
  answers at four in five (``answer_scores.model_is_issue``);
* **without a model, or when it fails** (T1, T3): C.1's scan on each scene,
  named as one, and the feelings it finds named in the narration ("told"),
  which are a scan's notes (``model:arc|scan``), never issues.

The model's reading of a chapter is kept with C.1's readings (kind
``"arc"``, ``character_tests.store``), so the Critique's **Whole
manuscript** row can join the chapters' arcs for each character across the
book (``book_arcs``); a scan is never stored (T9). The report itself goes
into the critique history under D.5's ``analyses`` like every report kind
of its sort (``AnalysisKind.EMOTION``, ``"emotion_arc"``). No Qt.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any, Dict, List, Optional, Sequence, Tuple
from urllib.parse import quote as _url

from src.ai import character_prompts as cp
from src.ai import character_tests as ct
from src.ai.analysis_reports import AnalysisKind, link_quotes
from src.ai.chapter_analysis_agent import _ANALYZER_REGISTRY, _BaseAnalyzer, ReportSection
from src.data import answer_scores

KIND = AnalysisKind.EMOTION
LABEL = "Emotion"
NOTE = "arc"                                   # M.2's note: ``model:arc|<model>``
TICK_KEY = "emotion_report"
MODEL_PREFIX = "The model's emotion note"      # a list line scored for the model
SCAN_PREFIX = "A scan's note"                  # a list line scored for the scan
TOKEN = "emotion-arc"
MAJOR = (cp.JUMP, cp.NO_REACTION, cp.AGAINST)  # issues, once the model has earned it
BOOK_CHARACTERS = 6


def _w(project: Any, key: str = "chapter", plural: bool = False) -> str:
    try:
        from src.models import project_kind as pk
        return pk.word(project, key, plural)
    except Exception:
        return key + ("s" if plural else "")


def offered(project: Any) -> bool:
    """Offered for every kind, except a true story (F.9)."""
    return project is not None and ct.offered(project)


# ── The tick, remembered per project ──────────────────────────────────

def ticked(project: Any) -> bool:
    """The project's remembered tick; False when none is stored (every
    project to start) or the file can't be read."""
    if project is None:
        return False
    try:
        from src.data import readiness_state as rs
        return rs.view(project).get(TICK_KEY) is True
    except Exception as e:
        print(f"[emotion] tick unreadable: {e}")
        return False


def remember_tick(project: Any, on: bool) -> bool:
    """Keep the writer's tick. Nothing is written when it is unchanged; an
    untick takes the key away again, so the file is as it was."""
    if project is None:
        return False
    on = bool(on)
    if ticked(project) == on:
        return True
    from src.data import readiness_state as rs

    def change(data):                            # every other key is kept
        if on:
            data[TICK_KEY] = True
        else:
            data.pop(TICK_KEY, None)
    try:
        return bool(rs.update(project, change))
    except Exception as e:
        print(f"[emotion] tick not saved: {e}")
        return False


# ── The chapter, by scene ──────────────────────────────────────────────

def scenes_of(project: Any, chapter: Any, text: str) -> List[Tuple[int, int]]:
    """The scene outline's scenes (7.1, with the scene markers of 7.4):
    [(start, end)] in the chapter's text."""
    from src.ai import reverse_outline as ro
    marks: List[int] = []
    cid = getattr(chapter, "id", "") or ""
    if cid and project is not None:
        try:
            from src.data import scene_marks
            marks = scene_marks.offsets(project, cid, text)
        except Exception:
            marks = []
    return [(s.start, s.end) for s in ro.outline(text, (), marks)] or [(0, len(text))]


def _pov(chapter: Any) -> str:
    plan = getattr(chapter, "planning", None)
    return (getattr(plan, "pov_character", "") or "").strip() if plan is not None else ""


def _passage(chapter: Any, text: str) -> cp.Passage:
    return cp.Passage(text, 0, title=getattr(chapter, "title", "") or "")


def _result(by: str, project: Any, chapter: Any, text: str, scenes, **more) -> Dict[str, Any]:
    res = ct.result(ct.ARC, by, _passage(chapter, text), chapter, **more)
    res["what"] = f"the whole {_w(project)}"
    res["scenes"] = [[a, b] for a, b in scenes]
    res["pov"] = _pov(chapter)
    return res


def plain_arc(project: Any, chapter: Any, text: str, notice: str = "") -> Dict[str, Any]:
    """The plain tier (T1): C.1's scan on each scene, or, if the scan has not
    earned its place (T6), who is in each scene from the writer's notes."""
    scenes = scenes_of(project, chapter, text)
    chars = ct.in_passage(project, text)
    if not chars:
        return _result(ct.SCAN, project, chapter, text, scenes, notice=notice,
                       empty=ct.NO_CHARACTERS)
    if not cp.scan_meets():
        return _result(ct.NOTES_BY, project, chapter, text, scenes, notice=notice,
                       items=[{"name": c.name, "notes": cp.card_text(c) or "(no notes yet)"}
                              for c in chars])
    got = cp.scan_arc(text, scenes, [c.name for c in chars])
    return _result(ct.SCAN, project, chapter, text, scenes, notice=notice, items=got["beats"],
                   told=got["told"], figure=cp.scan_figure())


def _ask(llm: Any, system: str, user: str) -> str:
    p = cp.PROMPTS["arc"]
    reply = llm.generate_text(prompt=user, system_prompt=system, max_tokens=p.max_tokens,
                              temperature=p.temperature, task_type="character_arc")
    reply = reply if isinstance(reply, str) else str(reply or "")
    if reply.startswith("Error generating text:"):
        raise RuntimeError(reply.split(":", 1)[1].strip())
    return reply


def model_arc(llm: Any, project: Any, chapter: Any, text: str) -> Dict[str, Any]:
    """Prompt 6 on the chapter by scene. Raises ``cp.Unreadable`` (and
    whatever the model raises); the caller gives the scan with why (T3)."""
    scenes = scenes_of(project, chapter, text)
    chars = ct.in_passage(project, text)
    if not chars:
        return plain_arc(project, chapter, text)
    compact = ct.is_compact(llm)
    chosen = cp.arc_characters(chars, _pov(chapter), compact)
    names = [c.name for c in chosen]
    cards, known = cp.cards(chosen, compact), ct.known(project, chapter, names)
    bodies = [text[a:b] for a, b in scenes]
    if OLD_WAY:
        system, user = cp.arc_prompt(cards, known, bodies, compact)
        reply, read, line = _ask(llm, system, user), "", ""
    else:
        system, user, read = _fitted(llm, cards, known, bodies, compact)
        from src.ai import check_room
        p = cp.PROMPTS["arc"]
        asked = check_room.ask(llm, user, system, p.max_tokens, temperature=p.temperature,
                               task_type="character_arc")
        reply, line = asked.text, asked.line
        if asked.cut and "\n" in reply.strip():   # a cut last line is not a whole one
            reply = reply.strip().rsplit("\n", 1)[0]
    try:
        got = cp.parse_arc(reply, text, scenes, names, compact)
    except cp.Unreadable as e:
        from src.ai import check_room
        raise cp.Unreadable(check_room.with_line(
            str(e), check_room.read_line(read),
            line or check_room.reply_line(llm, cp.PROMPTS["arc"].max_tokens, user,
                                          system))) from e
    res = _result(ct.MODEL, project, chapter, text, scenes, model=ct.model_name(llm),
                  items=got["beats"], issues=got["issues"], dropped=got["dropped"],
                  compact=compact)
    if read:
        res["read"] = read
    if line:
        res["cut"] = line
    res["_call"] = (system, user, reply)
    return res


#: X2: the request before X.10 (every scene whole; refused by a small model).
OLD_WAY = False


def _keep_ends(body: str, n: int) -> str:
    """A scene's opening two thirds and close third of ``n`` words."""
    words = (body or "").split()
    if len(words) <= n:
        return " ".join(words)
    head = max(1, (n * 2) // 3)
    return " ".join(words[:head]) + " … " + " ".join(words[-(n - head):]) if n > head else \
        " ".join(words[:head]) + " …"


def _fitted(llm: Any, cards: str, known: str, bodies: List[str], compact: bool):
    """(system, user, what was read) for the arc, fitted to the model (X.10,
    B12): when the chapter does not fit, every scene keeps its opening and
    its close, so each scene still has its beats; a request that fits is
    sent as before."""
    from src.ai import context_budget
    whole = max((len(b.split()) for b in bodies), default=0)
    longest = min(whole, cp.ARC_SCENE_WORDS) if compact else whole
    system = cp.arc_prompt(cards, known, bodies, compact)[0]
    p = cp.PROMPTS["arc"]
    user, cap = context_budget.shrink_size(
        llm, lambda n: cp.arc_prompt(cards, known, [_keep_ends(b, n) if n < longest else b
                                                    for b in bodies], compact)[1],
        system, longest, p.max_tokens, least=60)
    read = ""
    cap = min(cap, longest)
    if cap < whole:                      # the compact form's 600 words a scene, too
        total = sum(len(b.split()) for b in bodies)
        sent = sum(min(len(b.split()), cap) for b in bodies)
        read = (f"read each scene's opening and close, {sent:,} of the text's "
                f"{total:,} words")
    return system, user, read


def character_llm(llm: Any) -> Any:
    """The Character model when the writer chose one (Settings ▸ Character,
    or the session's from Change…); else the Critique's own (the fallback
    every task has). Built here, on the critique's worker thread."""
    try:
        chosen = ct.choice()
    except Exception:
        chosen = None
    if chosen is not None and chosen.source in ("session", "Character"):
        try:
            built = ct.build_llm(chosen)
        except Exception as e:
            print(f"[emotion] the Character model could not be built: {e}")
            built = None
        if built is not None:
            return built
    return llm


# ── The report ─────────────────────────────────────────────────────────

def _q(text: str) -> str:
    return f"“{' '.join((text or '').split())}”"


def token(beats: Sequence[Dict[str, Any]], count: int) -> str:
    """The strip's figures, in the narrative as an HTML comment (drawn by
    ``emotion_report_ui.draw``; a saved report is drawn the same way)."""
    cells = ",".join(f"{b['scene']}:{_url(str(b.get('emotion', '')), safe='')}:"
                     f"{'' if b.get('strength') is None else b['strength']}" for b in beats)
    return f"<!-- {TOKEN} n={count} cells={cells} -->"


def _order(res: Dict[str, Any]) -> List[str]:
    """The characters in the report's order: the point of view first, then
    by their first beat."""
    names: "OrderedDict[str, None]" = OrderedDict()
    pov = (res.get("pov") or "").lower()
    beats = sorted(res.get("items") or [], key=lambda b: b.get("scene", 0))
    for b in beats:
        if pov and b.get("name", "").lower() == pov:
            names[b["name"]] = None
    for b in beats:
        names.setdefault(b.get("name", ""), None)
    return [n for n in names if n]


def issue_text(item: Dict[str, Any]) -> str:
    where = f", scene {item['scene']}" if item.get("scene") else ""
    quote = f": {_q(item['quote'])}" if item.get("quote") else ""
    why = item.get("why") or cp.ISSUE_WORDS.get(item.get("kind", ""), "")
    return f"{MODEL_PREFIX} ({item.get('kind', '')}): {item.get('name', '')}{where}{quote} — {why}"


def told_text(item: Dict[str, Any]) -> str:
    return (f"{SCAN_PREFIX} (told): {item['name']}'s {item['emotion']} is named in scene "
            f"{item['scene']}: {_q(item['quote'])}")


def fill(section: ReportSection, project: Any, res: Dict[str, Any]) -> None:
    """A result (the model's or the scan's) as the report's narrative,
    lists, metrics and summary."""
    by = res.get("by")
    model = res.get("model") or ""
    short = res.get("short") or ct.short_name(model) or "the model"
    count = len(res.get("scenes") or []) or 1
    lines: List[str] = []
    if res.get("notice"):
        lines += [f"_{res['notice']}_", ""]
    if by == ct.MODEL:
        lines.append(f"_Read scene by scene by {short}. Each note below is the model's, one "
                     "reader's view: it counts toward readiness only once your answers to this "
                     "model's notes reach 20, four in five right._")
        mine = answer_scores.model_line(project, NOTE, model)
        if mine:
            lines.append(f"_{mine}_")
    elif by == ct.SCAN:
        lines.append(f"_{ct.SCAN_LINE} ({res.get('figure') or cp.scan_figure()}.) It names the "
                     "words that suggest each feeling, scene by scene. Strength, what changes "
                     "and what goes unanswered: a model reads this._")
    if res.get("empty"):
        lines.append(res["empty"])
    if by == ct.NOTES_BY:
        lines += ["", "The scan is not shown (it has not measured well enough on the marked "
                  "passages); here are your notes on the characters in this "
                  f"{_w(project)}:"]
        lines += [f"- **{it['name']}**: {it.get('notes', '')}" for it in res.get("items") or []]
    beats = [b for b in res.get("items") or [] if isinstance(b, dict) and "scene" in b]
    order = _order(res)
    if beats:
        lines += ["", "### The arc"]
        pov = (res.get("pov") or "").lower()
        for name in order:
            mine_ = sorted((b for b in beats if b.get("name") == name), key=lambda b: b["scene"])
            lines += ["", f"**{name}**" + (" (the point of view)" if name.lower() == pov else ""),
                      token(mine_, count)]
            for b in mine_:
                if b.get("strength") is not None:
                    felt = f"{b['emotion']}, {b['strength']} of 5"
                elif b.get("words"):
                    felt = f"{b['emotion']} (the words: {', '.join(b['words'])})"
                else:
                    felt = b["emotion"]
                lines.append(f"- Scene {b['scene']}: {felt}"
                             + (f": {_q(b['quote'])}" if b.get("quote") else ""))
    section.metrics = {"scenes": count, "characters": len(order)}
    if by == ct.MODEL:
        section.metrics["model"] = model
        issues = res.get("issues") or []
        lines += ["", f"### What {short} noticed"]
        if not issues:
            lines.append("- No jumps, missed reactions, told feelings, flat stretches or lines "
                         "against the notes.")
        counts = answer_scores.model_is_issue(project, NOTE, model)
        for it in issues:
            text = issue_text(it)
            where = f", scene {it['scene']}" if it.get("scene") else ""
            quote = f": {_q(it['quote'])}" if it.get("quote") else ""
            lines.append(f"- {it.get('kind', '').capitalize()} · {it.get('name', '')}{where}"
                         f"{quote} — {it.get('why') or cp.ISSUE_WORDS.get(it.get('kind'), '')}")
            if counts:
                (section.major_issues if it.get("kind") in MAJOR
                 else section.minor_issues).append(text)
            else:
                section.findings.append(text)
        if res.get("dropped"):
            n = res["dropped"]
            lines.append(f"- _{n} of the model's quote{'s were' if n != 1 else ' was'} not in "
                         f"the {_w(project)} and left out._")
    elif by == ct.SCAN and res.get("told"):
        lines += ["", "### Told, not shown (a scan's notes)"]
        for it in res["told"]:
            lines.append(f"- {it['name']}, scene {it['scene']}: {_q(it['quote'])} "
                         f"(the word “{it['word']}”)")
            section.findings.append(told_text(it))
    if res.get("read") or res.get("cut"):          # X.10: what the model was given
        from src.ai import check_room
        lines += ["", "_" + " ".join(x for x in (check_room.read_line(res.get("read", "")),
                                                 res.get("cut", "")) if x) + "_"]
    section.narrative = "\n".join(lines).strip()
    _summarise(section, res, order, beats, short)


def _summarise(section, res, order, beats, short) -> None:
    if not beats:
        section.summary = (res.get("empty") or res.get("notice")
                           or "Nothing to read: no feelings found in the scenes.")
        return
    arcs = []
    for name in order[:3]:
        line = cp.arc_line(sorted((b for b in beats if b.get("name") == name),
                                  key=lambda b: b["scene"]))
        arcs.append(f"{name}: {line}")
    who = f"{short}'s reading" if res.get("by") == ct.MODEL else "A scan"
    notes = len(res.get("issues") or []) if res.get("by") == ct.MODEL else len(res.get("told") or [])
    summary = (f"{who}, {len(res.get('scenes') or [])} scene(s): " + "; ".join(arcs)
               + (f"; {notes} note{'s' if notes != 1 else ''}." if notes else "."))
    section.summary = summary if len(summary) <= 220 else summary[:219].rstrip() + "…"


class EmotionAnalyzer(_BaseAnalyzer):
    report_type = KIND
    max_tokens = cp.READING_TOKENS

    def run(self, text, chapter_title, chapter_index, genre, manuscript_context,
            rag_context, critique_context, llm) -> ReportSection:
        section = ReportSection(report_type=self.report_type, chapter_title=chapter_title,
                                chapter_index=chapter_index)
        self._section = section
        chapter = self._find_chapter(chapter_title)
        project = self.project
        text = (text or "").replace("\r\n", "\n")
        if project is not None and not offered(project):
            section.summary = ct.TRUE_STORY
            return section
        use = character_llm(llm)
        if use is None:
            res = plain_arc(project, chapter, text)
        else:
            self.compact = ct.is_compact(use)
            name = ct.model_name(use)
            try:
                res = model_arc(use, project, chapter, text)
                call = res.pop("_call", None)
                if call:
                    section.prompt, section.system_prompt = call[1], call[0]
                    self._record_call("Emotion arc", "report", call[0], call[1], call[2])
                if project is not None and res.get("by") == ct.MODEL:
                    ct.store(project, res)
            except Exception as e:                         # T3: the scan, with why
                res = plain_arc(project, chapter, text, notice=ct.why_failed(name, e))
        fill(section, project, res)
        if chapter is not None:
            section.narrative = link_quotes(section.narrative, chapter, text)
        return section


_ANALYZER_REGISTRY.setdefault(KIND, EmotionAnalyzer)


# ── The book: each character's arc across the chapters ─────────────────

_SCANS: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()


def _scan_of(project: Any, chapter: Any, text: str) -> Dict[str, Any]:
    names = [c.name for c in ct.in_passage(project, text)]
    key = cp.fingerprint(text) + "|" + "|".join(names)
    if key not in _SCANS:
        scenes = scenes_of(project, chapter, text)
        _SCANS[key] = cp.scan_arc(text, scenes, names) if names and cp.scan_meets() \
            else {"beats": [], "told": []}
        if len(_SCANS) > 200:
            _SCANS.popitem(last=False)
    return _SCANS[key]


def book_arcs(project: Any, scope: Optional[str] = None) -> Dict[str, List[Dict[str, Any]]]:
    """{character: [{chapter_id, number, title, beats, by}]} across the
    manuscript's chapters, in order: the model's kept reading where it is
    current, else the scan. The characters seen in the most chapters first,
    up to six."""
    out: Dict[str, List[Dict[str, Any]]] = {}
    if project is None or not offered(project):
        return out
    for got_scope, _name, chapters in ct._texts(project):
        if got_scope != scope:
            continue
        for n, (ch, text) in enumerate(chapters, 1):
            if not (text or "").strip():
                continue
            kept = ct.latest(project, getattr(ch, "id", ""), ct.ARC, text)
            if kept is not None and kept.get("fingerprint") == cp.fingerprint(text):
                # (the whole chapter, unchanged: words added at its end count too)
                beats, by = kept.get("items") or [], kept.get("short") or ct.MODEL
            else:
                beats, by = _scan_of(project, ch, text)["beats"], ct.SCAN
            per: Dict[str, List[Dict[str, Any]]] = {}
            for b in beats:
                per.setdefault(b.get("name", ""), []).append(b)
            for name, mine in per.items():
                if name:
                    out.setdefault(name, []).append({
                        "chapter_id": getattr(ch, "id", ""),
                        "number": getattr(ch, "number", n) or n,
                        "title": getattr(ch, "title", "") or "", "by": by,
                        "beats": sorted(mine, key=lambda b: b.get("scene", 0))})
    ranked = sorted(out, key=lambda k: -len(out[k]))[:BOOK_CHARACTERS]
    return {k: out[k] for k in ranked}
