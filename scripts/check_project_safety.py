"""Safety check for a real project: does it open, save and reopen with
nothing lost?

    venv/bin/python scripts/check_project_safety.py "/path/to/Book.writerproj"

The project is never written to. Its text and data files (not audio, video
or images) are copied to a temporary folder and everything runs on the copy.
The original is hashed before and after to prove it was not touched.

It then opens the app's main window on the copy (in a separate process,
with a scratch home folder, no model and no dialogs), opens every
manuscript's first chapter with its side panels and every main screen,
saves from the window, and checks the copy is unchanged
(scripts/check_project_screens.py). Add --no-screens to leave this out.

The files kept beside the project (``<project>.kind.json``,
``.sources.json``, ``.submission.json``, ``.final_sweep.json``,
``.improve_notes.json``, ``.readers.json``, ``.readiness.json``, ``.private.json``,
``.jobs.json``, ``.found.json``, ``.plots.json``, ``.studios.json``) are read, loaded as the app
loads them, and must come through open and save unchanged; the
``<project>_video_studio`` folder is listed (never read) and must be left
as it was. A project of any kind (Novel, Video series, Podcast, Editorial
series, Journalism) is checked the same way.

Only names, counts and checksums are printed — never the writing itself,
a source's private details or a person's fields — and nothing is sent to a
model.

To watch the app's own stores (settings, ratings, trained-model lists) across
a change, record them before and compare after:

    venv/bin/python scripts/check_project_safety.py --stores-record before.json
    ...make the change, run the app...
    venv/bin/python scripts/check_project_safety.py --stores-compare before.json

The comparison fails if a store disappears, a setting is removed, or a
database table has fewer rows. Values are never printed.

Exit code 0 = safe, 1 = something would be lost or changed.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Large media the project model never reads; left out of the copy.
SKIP_SUFFIXES = {".wav", ".mp3", ".mp4", ".mov", ".m4a", ".png", ".jpg", ".jpeg", ".gif",
                 ".webp", ".docx", ".pdf", ".epub", ".zip", ".tmp", ".safetensors", ".bin"}
SKIP_DIRS = {"_checkpoints", "images", "generated_images", "__pycache__"}


def _wanted(path: Path, root: Path) -> bool:
    rel = path.relative_to(root)
    if any(part in SKIP_DIRS or part.startswith("_SNAPSHOT") or part.endswith("_video_studio")
           for part in rel.parts[:-1]):
        return False
    return path.suffix.lower() not in SKIP_SUFFIXES and not path.name.startswith("~")


def snapshot(root: Path) -> Dict[str, Tuple[int, str]]:
    """relative path → (size, sha1) for every text/data file under root."""
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and _wanted(p, root):
            data = p.read_bytes()
            out[str(p.relative_to(root))] = (len(data), hashlib.sha1(data).hexdigest())
    return out


def copy_project(src_dir: Path, dest_dir: Path) -> int:
    n = 0
    for p in src_dir.rglob("*"):
        if p.is_file() and _wanted(p, src_dir):
            target = dest_dir / p.relative_to(src_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            n += 1
    return n


def _h(value: Any) -> str:
    return hashlib.sha1(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()[:12]


def describe(project) -> Dict[str, Any]:
    """Everything a writer created, as counts and checksums."""
    dump = project.model_dump(mode="json")
    out: Dict[str, Any] = {"manuscripts": {}}
    for scope, ms in project.iter_manuscripts():
        chapters = {}
        for ch in ms.chapters:
            chapters[ch.id] = {
                "number": ch.number, "title": ch.title,
                "text": hashlib.sha1((ch.content or "").encode()).hexdigest()[:12],
                "words": len((ch.content or "").split()),
                "revisions": [r.revision_number for r in ch.revisions],
                "active_revision": ch.active_revision_number,
                "annotations": len(ch.annotations),
                "planning": _h(ch.planning.model_dump(mode="json")),
            }
        out["manuscripts"][scope or "main"] = chapters
    skip = {"manuscript", "subprojects", "updated_at", "project_path", "schema_version"}
    out["sections"] = {k: _h(v) for k, v in dump.items() if k not in skip}
    out["subprojects"] = [sp.get("name") for sp in dump.get("subprojects", [])]
    from src.models import subproject_plots                  # J.5: each own plot
    for sid, held in sorted(subproject_plots.entries(project).items()):
        if held["plot"] is not None:
            out["sections"][f"plot of {sid}"] = _h([held["shared"],
                                                    held["plot"].model_dump(mode="json")])
    from src.models import subproject_studios                # B.1: which card is in which Studio
    for scope, st in subproject_studios.every(project):
        if scope != "main":
            out["sections"][f"Studio of {scope}"] = _h(sorted(c.id for c in st.scenes))
    return out


def _keys(obj: Any, prefix: str = "", depth: int = 0) -> set:
    """Field names in a project file (structure only, to spot dropped fields)."""
    found = set()
    if isinstance(obj, dict) and depth < 4:
        for k, v in obj.items():
            found.add(f"{prefix}{k}")
            found |= _keys(v, f"{prefix}{k}.", depth + 1)
    elif isinstance(obj, list) and obj and depth < 4:
        found |= _keys(obj[0], f"{prefix}[].", depth + 1)
    return found


def compare_descriptions(first: Dict[str, Any], second: Dict[str, Any]) -> List[str]:
    """What differs between two ``describe`` results, as problems."""
    problems = []
    for scope, chapters in first["manuscripts"].items():
        other = second["manuscripts"].get(scope)
        if other is None:
            problems.append(f"manuscript '{scope}' is missing after save and reopen")
            continue
        for cid, ch in chapters.items():
            if cid not in other:
                problems.append(f"chapter {ch['number']} of '{scope}' is missing after reopen")
            elif other[cid] != ch:
                what = [k for k in ch if other[cid].get(k) != ch[k]]
                problems.append(f"chapter {ch['number']} of '{scope}' differs after reopen: {what}")
    for name, digest in first["sections"].items():
        if second["sections"].get(name) != digest:
            problems.append(f"section '{name}' differs after save and reopen")
    if first["subprojects"] != second["subprojects"]:
        problems.append("the list of novellas differs after save and reopen")
    return problems


def diff_snapshots(before, after) -> Dict[str, List[str]]:
    return {
        "deleted": sorted(set(before) - set(after)),
        "added": sorted(set(after) - set(before)),
        "changed": sorted(k for k in before if k in after and before[k][1] != after[k][1]),
        "shrunk": sorted(k for k in before if k in after and after[k][0] < before[k][0]),
    }


def check(project_file: Path, screens: bool = False) -> bool:
    from src.models.project import WriterProject

    src_dir = project_file.parent
    problems: List[str] = []
    notes: List[str] = []

    print(f"Project: {project_file.name}")
    original_before = snapshot(src_dir)
    studio_before = video_studio_listing(project_file)
    if studio_before:
        print(f"  the Video Studio folder: {len(studio_before)} file(s), listed (media are "
              "never read or copied)")
    print(f"  {len(original_before)} text and data files in the original (media not counted)")

    with tempfile.TemporaryDirectory(prefix="project_safety_") as tmp:
        work = Path(tmp) / "copy"
        copy_project(src_dir, work)
        copy_file = work / project_file.name
        raw_before = json.loads(copy_file.read_text(encoding="utf-8"))
        at_copy = snapshot(work)

        # 1. Open.
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            project = WriterProject.load_project(str(copy_file))
        after_open = snapshot(work)
        d = diff_snapshots(at_copy, after_open)
        if d["deleted"]:
            problems.append(f"opening deleted {len(d['deleted'])} file(s): {d['deleted'][:5]}")
        if d["changed"] or d["added"]:
            notes.append(f"opening repaired or migrated the project "
                         f"({len(d['changed'])} file(s) rewritten, {len(d['added'])} added)")
        first = describe(project)
        total_ch = sum(len(c) for c in first["manuscripts"].values())
        total_words = sum(ch["words"] for c in first["manuscripts"].values() for ch in c.values())
        print(f"  opened: {len(first['manuscripts'])} manuscript(s), {total_ch} chapters, "
              f"{total_words:,} words, {len(project.characters)} characters")
        empty = [f"{scope}/{ch['number']}" for scope, c in first["manuscripts"].items()
                 for ch in c.values() if ch["words"] == 0]
        if empty:
            notes.append(f"{len(empty)} chapter(s) have no text: {empty[:8]}")

        # 2. Save with no changes.
        with contextlib.redirect_stdout(log):
            project.save_project(str(copy_file))
        after_save = snapshot(work)
        d = diff_snapshots(after_open, after_save)
        if d["deleted"]:
            problems.append(f"saving deleted {len(d['deleted'])} file(s): {d['deleted'][:5]}")
        prose_changed = [k for k in d["changed"] if "revision_" in k]
        if prose_changed:
            problems.append(f"saving without edits changed {len(prose_changed)} chapter file(s): "
                            f"{prose_changed[:5]}")
        shrunk = [k for k in d["shrunk"] if k.endswith(".md")]
        if shrunk:
            problems.append(f"saving made {len(shrunk)} text file(s) smaller: {shrunk[:5]}")

        # 3. Field names kept.
        raw_after = json.loads(copy_file.read_text(encoding="utf-8"))
        lost = sorted(_keys(raw_before) - _keys(raw_after))
        if lost:
            problems.append(f"saving dropped {len(lost)} field(s) from the project file: {lost[:8]}")

        # 4. Open again and compare.
        with contextlib.redirect_stdout(log):
            again = WriterProject.load_project(str(copy_file))
        problems += compare_descriptions(first, describe(again))

        # 5. Every revision file is still there with its text.
        for scope, ms in again.iter_manuscripts():
            for ch in ms.chapters:
                for rev in ch.revisions:
                    if rev.file_path and rev.file_path in at_copy:
                        now = after_save.get(rev.file_path)
                        if now is None:
                            problems.append(f"revision file gone: {rev.file_path}")
                        elif now[1] != at_copy[rev.file_path][1] and rev.file_path not in prose_changed:
                            problems.append(f"revision file changed: {rev.file_path}")

        # 6. Files kept beside the project still load.
        again.project_path = str(copy_file)
        for label, loader in (("Companion state", _load_companion),
                              ("critique history", _load_critique_history)):
            try:
                loader(again)
            except Exception as e:
                problems.append(f"{label} did not load: {e}")

        # 6b. Phase F's side files (kind.json, sources.json, …): each reads,
        #     loads in the app as stored, and open and save left it as it was.
        #     Only names, keys and counts are printed: never a source's
        #     private details (F.7) or a person's fields (F.9).
        side_lines, side_problems = check_side_files(again, at_copy, snapshot(work), work)
        for line in side_lines:
            print(f"  {line}")
        problems += side_problems
        problems += _studios_check(again, raw_after)         # B.1

        # 7. The main screens open on the copy, and the window saves it
        #    unchanged (in its own process, with a scratch home folder).
        if screens:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import check_project_screens
            screen_problems, screen_notes = check_project_screens.check(copy_file)
            problems += screen_problems
            notes += screen_notes

        out = log.getvalue().strip()
        if out:
            notes.append("messages while loading and saving: "
                         + " | ".join(line.strip() for line in out.splitlines()[:6]))

    # 8. The original was not touched.
    if snapshot(src_dir) != original_before or video_studio_listing(project_file) != studio_before:
        problems.append("THE ORIGINAL PROJECT CHANGED DURING THE CHECK")
    else:
        print("  original untouched")

    for n in notes:
        print(f"  note: {n}")
    for p in problems:
        print(f"  PROBLEM: {p}")
    print("  RESULT: " + ("safe — opens, saves and reopens with nothing lost"
                          if not problems else f"{len(problems)} problem(s)"))
    return not problems


# The files beside a project that phase F and the pieces before it added
# (named the R.7 way: "<project>.<kind>.json"), with the app's own loader and
# what may be said about each one. A file that is not there is fine.
SIDE_FILES = (
    ("kind", "kind.json (kind, pace, targets, series, people, events, videos, "
             "manuscript kinds, adapted from, the voice's speaker, transcripts, "
             "the series' book order, part forms and lengths)"),
    ("sources", "sources.json (the sources list, F.7)"),
    ("submission", "submission.json (packages, standfirst, byline, date)"),
    ("final_sweep", "final_sweep.json (the final sweep's record, 9.1)"),
    ("improve_notes", "improve_notes.json (the Improve window's notes)"),
    ("readers", "readers.json (readers' comments, G.17)"),
    ("readiness", "readiness.json (the scorecard's results)"),
    ("private", "private.json (Keep this project on my own machines, L.6)"),
    ("jobs", "jobs.json (the book check's jobs, L.5's read for the Tests tab, P.7's "
             "reader's eye and C.10's relationship reads: how each stands, 8.1b)"),
    ("subprojects", "subprojects.json (the sidebar's groups of subprojects, J.4)"),
    ("found", "found.json (the writer's marks on what the search found, X.5)"),
    ("plots", "plots.json (each subproject's own plot, J.5)"),
    ("studios", "studios.json (each subproject's own Studio: which cards, its look; B.1)"),
    ("changes", "changes.json (the points of change the writer marked, PC.5)"),
    ("interviews", "interviews.json (interviews brought in for sources, private; Z.9)"),
)


def _side_loader(name: str):
    if name == "kind":
        from src.data import runtime
        return runtime.load
    if name == "sources":
        from src.data import sources_store
        return sources_store.load
    if name == "submission":
        from src.data import submission_store
        return submission_store.load
    if name == "final_sweep":
        from src.data import sweep_record
        return sweep_record.load
    if name == "improve_notes":
        from src.data import improve_notes
        return improve_notes.load
    if name == "readers":
        from src.data import reader_notes
        return reader_notes.load
    if name == "private":
        from src.ai import own_machines
        return own_machines.load
    if name == "jobs":
        from src.data import job_store
        return job_store.load
    if name == "subprojects":
        from src.data import subproject_store
        return subproject_store.load
    if name == "found":                                      # X.5
        from src.ai.retrieval import marks
        return marks.project
    if name == "plots":                                      # J.5
        from src.data import plot_store
        return plot_store.load
    if name == "studios":                                    # B.1
        from src.data import studio_store
        return studio_store.load
    if name == "changes":                                    # PC.5
        from src.data import change_store
        return change_store.load
    if name == "interviews":                                 # Z.9
        from src.data import interviews
        return interviews.load
    from src.data import readiness_state
    return readiness_state.load


def _side_summary(name: str, data: Dict[str, Any]) -> str:
    """Keys and counts only: no value a writer typed is printed."""
    if name == "found":                                      # X.5: counts only, no items
        nf = data.get("not_for") if isinstance(data.get("not_for"), list) else []
        sf = data.get("should_find") if isinstance(data.get("should_find"), list) else []
        return f"{len(nf)} not for a task, {len(sf)} that should have been found"
    if name == "plots":                                      # J.5: counts only
        from src.data import plot_store
        return plot_store.summary(data)
    if name == "changes":                                    # PC.5: counts only
        from src.data import change_store
        return change_store.summary(data)
    if name == "interviews":                                 # Z.9: counts only, private
        from src.data import interviews
        return interviews.summary(data)
    if name == "studios":                                    # B.1: counts only
        from src.data import studio_links, studio_store
        out = [studio_store.summary(data), studio_links.summary(data)]   # B.8's links (B.11)
        for key, words in (("copied", "copied card(s)"),               # B.7 (B.11)
                           ("sources", "card(s) reading another part")):  # B.4 (B.11)
            if isinstance(data.get(key), dict) and data[key]:
                out.append(f"{len(data[key])} {words}")
        if isinstance(data.get("offer"), dict) and data["offer"].get("hidden") is True:
            out.append("the video series offer hidden")                  # B.6 (B.11)
        return ", ".join(x for x in out if x)
    if name == "subprojects":                                # J.4
        items = data.get("groups") if isinstance(data.get("groups"), list) else []
        from src.data import plot_links                      # J.7: counts only
        links = plot_links.summary(data)
        from src.data import timeline_links                  # J.8: counts only
        joins = timeline_links.summary(data)
        added = data.get("added") if isinstance(data.get("added"), list) else []   # J.12
        reads = data.get("reads") if isinstance(data.get("reads"), dict) else {}  # J.10 (J.14)
        changed = sum(1 for v in reads.values() if isinstance(v, dict) and (v.get("on") or v.get("off")))
        return f"{len(items)} group(s)" + (f", {links}" if links else "") + (
            f", {joins}" if joins else "") + (
            f", Reads from changed in {changed} subproject(s)" if changed else "") + (
            f", {len(added)} project(s) added" if added else "") + "".join(
            f", {k}" for k in sorted(data)
            if k not in ("version", "groups", "plot_links", "timeline", "added", "reads"))
    if name == "sources":
        items = data.get("sources") if isinstance(data.get("sources"), list) else []
        return f"{len(items)} source(s)"
    if name == "kind":
        parts = []
        for key in sorted(k for k in data if k != "format_version"):
            v = data[key]
            parts.append(f"{key} ({len(v)})" if isinstance(v, (dict, list)) else key)
        return ", ".join(parts) or "empty"
    if name == "readers":                                    # G.17: counts only, no names
        return _readers_summary(data)
    if name == "private":                                    # L.6: the tick only
        others = len([k for k in data if k not in ("own_machines", "format_version")])
        return (("kept on your own machines: no online model is asked"
                 if data.get("own_machines") is True else "not kept on your own machines")
                + (f"; {others} other part(s) kept unread" if others else ""))
    if name == "jobs":                                       # 8.1b: states only
        jobs = [j for j in (data.get("jobs") or []) if isinstance(j, dict)]
        states: Dict[str, int] = {}
        for j in jobs:
            states[str(j.get("state") or "?")] = states.get(str(j.get("state") or "?"), 0) + 1
        kinds = sorted({str(j.get("kind") or "book_check") for j in jobs})   # L.5: two kinds
        return f"{len(jobs)} job(s)" + (": " + ", ".join(f"{n} {s}" for s, n in
                                                         sorted(states.items())) if jobs else "") \
            + (f" ({', '.join(kinds)})" if len(kinds) > 1 else "")
    keys = sorted(k for k in data if k != "format_version")
    line = f"{len(keys)} top-level part(s)"
    if name == "readiness" and isinstance(data.get("outcomes"), dict):
        line += "; " + _answers_summary(data["outcomes"])
    return line


def _answers_summary(outcomes: Dict[str, Any]) -> str:
    """4.3's and M.2's answer counts: how many checks, per kind, models and
    trials (counts only; no text is stored there)."""
    kinds: Dict[str, int] = {}
    models, trials = set(), 0
    from src.data import check_outcomes
    unread = [c for c in outcomes if not check_outcomes.is_check(str(c))]   # G.19
    outcomes = {c: e for c, e in outcomes.items() if check_outcomes.is_check(str(c))}
    for check, entry in outcomes.items():
        if not isinstance(entry, dict):
            continue
        if any(isinstance(entry.get(k), int) and entry.get(k) for k in
               ("accepted", "not_a_problem", "intended", "skipped")):
            kinds["novel"] = kinds.get("novel", 0) + 1
        trials += isinstance(entry.get("trial"), dict)
        by = entry.get("kinds")
        if isinstance(by, dict):
            for kind, sub in by.items():
                if isinstance(sub, dict):
                    kinds[kind] = kinds.get(kind, 0) + 1
                    trials += isinstance(sub.get("trial"), dict)
        if str(check).startswith("model:"):
            models.add(str(check).partition("|")[2])
    per = ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())) or "none"
    return (f"answers counted for {len(outcomes)} check(s) ({per})"
            + (f", {len(models)} model(s)" if models else "")
            + (f", {trials} on trial" if trials else "")
            + (f"; {len(unread)} kept unread (not a check: a list sent to the card)"
               if unread else ""))


def _guest_line(project) -> str:
    """G.7: how many guest sheets the packages keep (counts only)."""
    try:
        from src.data import guest_sheet, submission_store
        data = submission_store.load(project)
    except Exception:
        return ""
    docs = set(guest_sheet.DOCS.values())
    parts = list((data.get("manuscripts") or {}).values()) + \
        list((data.get("chapters") or {}).values() if isinstance(data.get("chapters"), dict)
             else [])
    sheets = [d for part in parts if isinstance(part, dict)
              for k, d in part.items() if k in docs and isinstance(d, dict)
              and (d.get("text") or "").strip()]
    if not sheets:
        return ""
    guests = sum(len(guest_sheet.parse(d.get("text") or "").guests) for d in sheets)
    kept = sum(len(d.get("versions") or []) for d in sheets)
    return (f"guest sheets: {len(sheets)} (with {guests} guest(s)); "
            f"{kept} earlier version(s) kept")


def _readers_summary(data: Dict[str, Any]) -> str:
    """G.17: "3 import(s); 14 note(s) from 2 reader(s) (5 suggested change(s), 1 accepted,
    1 declined; 2 dismissed)". No reader's name or words are printed."""
    from src.data import reader_notes as rn
    ms = data.get("manuscripts") if isinstance(data.get("manuscripts"), dict) else {}
    notes = [n for scope in ms for _c, n in rn.every_note(data, None if scope == rn.MAIN
                                                          else scope)]
    imports = data.get("imports") if isinstance(data.get("imports"), list) else []
    readers = {str(n.get("reader") or "") for n in notes}
    changes = [n for n in notes if n.get("kind") == rn.CHANGE]
    done = {s: sum(1 for n in changes if n.get("state") == s) for s in (rn.ACCEPTED, rn.DECLINED)}
    gone = sum(1 for n in notes if n.get("dismissed"))
    return (f"{len(imports)} import(s); {len(notes)} note(s) from {len(readers)} reader(s)"
            + (f" ({len(changes)} suggested change(s), {done[rn.ACCEPTED]} accepted, "
               f"{done[rn.DECLINED]} declined)" if changes else "")
            + (f"; {gone} dismissed" if gone else ""))


def _transcript_line(project) -> str:
    """G.8: "transcripts: 2 part(s) brought in (1 with the ear checks on)"."""
    try:
        from src.data import transcript_import
        stored = transcript_import.stored(project)
    except Exception:
        return ""
    if not stored:
        return ""
    entries = [v for v in stored.values() if isinstance(v, dict)]
    ear = sum(1 for v in entries if v.get("ear") is True)
    have = {ch.id for _s, ms in project.iter_manuscripts() for ch in ms.chapters}
    gone = sum(1 for k in stored if k not in have)
    line = (f"transcripts: {len(entries)} part(s) brought in"
            + (f" ({ear} with the ear checks on)" if ear else ""))
    if gone:
        line += f"; {gone} kept unread (a part no longer here)"
    return line


def _series_line(project) -> str:
    """G.16: "book order: The Pier → Ash Road (2 in the series)" (kind.json's
    ``book_order``, only once the writer sets one)."""
    try:
        from src.data import book_order
        stored = book_order.stored(project)
        order = book_order.order(project)
    except Exception:
        return ""
    if not stored:
        return ""
    if not order:
        return f"book order: {len(stored)} kept, fewer than two still here (not in use)"
    line = (f"book order: {' → '.join(project.scope_label(s) for s in order)} "
            f"({len(order)} in the series)")
    gone = len(stored) - len(order)
    if gone > 0:
        line += f"; {gone} kept unread (a novella no longer here)"
    return line


def _quote_line(project) -> str:
    """G.9: "quote states: 3 set (2 checked, 1 approved)" (the quote ledger's
    states in kind.json, only once the writer sets one)."""
    try:
        from src.data import quote_ledger
        stored = quote_ledger.states(project)
    except Exception:
        return ""
    if not stored:
        return ""
    checked = sum(1 for v in stored.values() if v == quote_ledger.CHECKED)
    return (f"quote states: {len(stored)} set ({checked} checked, "
            f"{len(stored) - checked} approved)")


def _reply_line(project) -> str:
    """G.10: "right of reply: 3 requests for comment for 2 people;
    corrections: 2 in 1 part" (People's Asked for comment in kind.json, an
    article's Corrections in submission.json; only once used)."""
    bits = []
    try:
        from src.data import right_of_reply
        people, n = right_of_reply.counts(project)
        if n:
            bits.append(f"right of reply: {n} request{'s' if n != 1 else ''} for comment for "
                        f"{people} {'person' if people == 1 else 'people'}")
    except Exception:
        pass
    try:
        from src.data import corrections
        from src.data import submission_store as store
        fixed = parts = 0
        held = store.load(project).get(store.CHAPTERS)
        for cid in held if isinstance(held, dict) else ():
            k = len(corrections.parse(corrections.stored_text(project, cid)))
            if k:
                fixed, parts = fixed + k, parts + 1
        if fixed:
            bits.append(f"corrections: {fixed} in {parts} part{'s' if parts != 1 else ''}")
    except Exception:
        pass
    return "; ".join(bits)


def _variants_line(project) -> str:
    """G.11: "title variants: one marked to use in 2 documents (Headline,
    Standfirst)" (the ``"use"`` key in submission.json; only once marked)."""
    try:
        from src.ai import media_package as mp
        from src.data import submission_store as store
        data = store.load(project)
    except Exception:
        return ""
    parts = list((data.get("manuscripts") or {}).values()) + \
        list((data.get(store.CHAPTERS) or {}).values()
             if isinstance(data.get(store.CHAPTERS), dict) else [])
    marked = [k for part in parts if isinstance(part, dict)
              for k, d in part.items() if isinstance(d, dict) and isinstance(d.get("use"), dict)]
    if not marked:
        return ""
    names = ", ".join(dict.fromkeys(mp.label(k) for k in marked))
    n = len(marked)
    return f"title variants: one marked to use in {n} document{'s' if n != 1 else ''} ({names})"


def _across_line(project) -> str:
    """G.12: the model's notes across formats kept with the readiness
    results, and the answers remembered (Not right, Meant, Not a spoiler)."""
    try:
        from src.data import readiness_state as rs
        data = rs.load(project)
    except Exception:
        return ""
    notes = 0
    for per in (data.get("manuscripts") or {}).values() if isinstance(
            data.get("manuscripts"), dict) else []:
        for ch in ((per or {}).get("chapters") or {}).values() if isinstance(per, dict) else []:
            for r in ((ch or {}).get("results") or {}).values() if isinstance(ch, dict) else []:
                if isinstance(r, dict) and isinstance(r.get("notes"), list):
                    notes += len(r["notes"])
    d = data.get("dismissed") if isinstance(data.get("dismissed"), dict) else {}
    answered = sum(1 for k in d if str(k).startswith(("across:", "pair:", "spoiler:")))
    if not notes and not answered:
        return ""
    return (f"across formats: {notes} model note(s) kept with the results, "
            f"{answered} answer(s) remembered")


def _tests_line(project) -> str:
    """C.1: the Tests tab's kept readings (a model's only, per chapter)."""
    try:
        from src.data import readiness_state as rs
        part = rs.load(project).get("tests")
    except Exception:
        return ""
    if not isinstance(part, dict):
        return ""
    every = [r for v in part.values() if isinstance(v, list) for r in v if isinstance(r, dict)]
    # C.4: a scan's or the writer's score, kept only on Keep the score.
    scores = [r for r in every if r.get("by") in ("scan", "you")]
    readings = [r for r in every if r.get("by") not in ("scan", "you")]
    if not every:
        return ""
    chapters = len([v for v in part.values() if isinstance(v, list) and v])
    if not readings:
        n = len(scores)
        return (f"Tests tab: {n} score{'s' if n != 1 else ''} kept for {chapters} chapter(s) "
                f"({', '.join(sorted({str(r.get('kind', '')) for r in scores}))})")
    kinds = sorted({str(r.get("kind", "")) for r in readings})
    models = {str(r.get("model", "")) for r in readings}
    n = len(readings)
    line = (f"Tests tab: {n} reading{'s' if n != 1 else ''} kept for {len(part)} chapter(s) "
            f"({', '.join(kinds)}; {len(models)} model(s))")
    second = len([r for r in readings if r.get("second")])   # L.4: Ask another model ▾
    if second:
        line += f"; {second} second reading{'s' if second != 1 else ''}"
    book = len([r for r in readings if r.get("book")])       # L.5: read for the Tests tab
    if book:
        line += f"; {book} read for the Tests tab by the book's job"
    pairs = [r for r in readings if r.get("kind") == "relation"]   # C.10: how they see each other
    if pairs:
        n_pairs = len({tuple(sorted(r.get("pair") or [])) for r in pairs})
        line += (f"; {len(pairs)} relationship reading{'s' if len(pairs) != 1 else ''} "
                 f"({n_pairs} pair{'s' if n_pairs != 1 else ''})")
    if scores:
        line += (f"; {len(scores)} score{'s' if len(scores) != 1 else ''} kept "
                 f"({', '.join(sorted({str(r.get('kind', '')) for r in scores}))})")
    return line


def _reader_line(project) -> str:
    """P.7: the Reader's eye readings kept per chapter (any model)."""
    try:
        from src.data import readiness_state as rs
        part = rs.load(project).get("reader")
    except Exception:
        return ""
    if not isinstance(part, dict):
        return ""
    rows = [r for per in part.values() if isinstance(per, dict)
            for v in per.values() if isinstance(v, list) for r in v if isinstance(r, dict)]
    if not rows:
        return ""
    chapters = sum(1 for per in part.values() if isinstance(per, dict)
                   for v in per.values() if isinstance(v, list) and v)
    models = {str(r.get("model", "")) for r in rows}
    return (f"Reader's eye: {len(rows)} reading{'s' if len(rows) != 1 else ''} kept for "
            f"{chapters} chapter(s) in {len(part)} manuscript(s) ({len(models)} model(s))")


def _interviews_line(project) -> str:
    """C.2: the kept character interviews (per character, the newest 20)."""
    try:
        from src.data import readiness_state as rs
        part = rs.load(project).get("interviews")
    except Exception:
        return ""
    if not isinstance(part, dict):
        return ""
    kept = [i for v in part.values() if isinstance(v, list) for i in v if isinstance(i, dict)]
    if not kept:
        return ""
    answers = sum(1 for i in kept for t in (i.get("turns") or [])
                  if isinstance(t, dict) and t.get("answer"))
    return (f"Interviews: {len(kept)} kept for {len(part)} character(s), "
            f"{answers} answer(s)")


def _emotion_line(project) -> str:
    """C.3: the Critique's Emotion report ticked for this project (its arcs
    are among the Tests tab's readings, kind "arc")."""
    try:
        from src.data import readiness_state as rs
        on = rs.load(project).get("emotion_report") is True
    except Exception:
        return ""
    return "Critique: the Emotion report is ticked" if on else ""


def _studios_check(project, raw_project: Dict[str, Any]) -> List[str]:
    """B.1: every card in exactly one Studio, and the merge holds as many
    cards, lines and decks as the project file. Counts only."""
    from src.data import studio_store
    from src.models import subproject_studios
    held = subproject_studios.every(project)
    if not held:
        return []
    found = studio_store.problems(project, raw_project)
    own = sum(1 for scope, _st in held if scope != "main")
    print(f"  Studios: {len(held)} ({own} of their own)"
          + ("; every card in one Studio" if not found else ""))
    return found


def check_side_files(project, at_copy: Dict[str, Tuple[int, str]],
                     after_save: Dict[str, Tuple[int, str]], work: Path) -> Tuple[List[str], List[str]]:
    """(lines to print, problems) for the side files of ``project`` (on the
    copy). Read-only apart from the copy itself."""
    from src.data.state_files import own_path
    lines, problems = [], []
    for name, about in SIDE_FILES:
        path = own_path(project, name, name)
        rel = str(path.relative_to(work)) if path.is_relative_to(work) else path.name
        if not path.exists():
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            problems.append(f"{about.split(' ')[0]} cannot be read ({type(e).__name__}): "
                            "the app would set it aside and start it again")
            continue
        if not isinstance(raw, dict):
            problems.append(f"{about.split(' ')[0]} is not a JSON object")
            continue
        try:
            newer = int(raw.get("format_version", raw.get("version", 1) if name in ("subprojects", "plots", "studios", "changes")
                                else 1)) > 1
        except (TypeError, ValueError):
            newer = True
        try:
            loaded = _side_loader(name)(project)
        except Exception as e:
            problems.append(f"{about.split(' ')[0]} did not load in the app: {type(e).__name__}")
            continue
        kept = all(loaded.get(k) == v for k, v in raw.items() if k != "format_version") \
            if isinstance(loaded, dict) else False
        if not kept:
            problems.append(f"{about.split(' ')[0]} loads with parts missing or changed")
        if rel in at_copy and after_save.get(rel) != at_copy[rel]:
            problems.append(f"{about.split(' ')[0]} changed when the project was opened and saved")
        lines.append(f"{about.split(' ')[0]}: {_side_summary(name, raw)}"
                     + ("; from a newer app (read, never written)" if newer else ""))
    from src.models import project_kind as pk
    pk.forget(project)
    stored = pk.stored_manuscript_kinds(project)             # G.1: each manuscript's own kind
    if stored:
        shown = pk.manuscript_kinds(project)
        line = ("manuscript kinds: " + ", ".join(
            ("main" if scope is None else "1 novella") + " " + pk.label(k)
            for scope, k in shown.items()) if shown else "manuscript kinds: none in use")
        kept = len(stored) - len(shown)
        if kept:
            line += f"; {kept} kept unread (a newer app's kind, or a novella no longer here)"
        lines.append(line)
    from src.data import adapted_from                        # G.2: links between parts
    links = adapted_from.stored(project)
    if links:
        n = sum(len(v) for v in links.values() if isinstance(v, dict))
        live = adapted_from.all_links(project)
        line = (f"adapted from: {len(live)} link(s) in use, "
                f"{len({l.adaptation for l in live})} part(s) adapted")
        if n - len(live) > 0:
            line += f"; {n - len(live)} kept unread (a part no longer here)"
        lines.append(line)
    try:                                                     # G.13: whose lines the spoken voice reads
        from src.data import runtime
        who = runtime.load(project).get("voice_speaker")
    except Exception:
        who = None
    if isinstance(who, str) and who.strip():
        lines.append(f"voice: the spoken voice read for {who.strip().upper()}")
    try:                                                     # G.6: the talk-time note's share
        from src.data import runtime
        share = runtime.load(project).get("talk_share")
    except Exception:
        share = None
    if isinstance(share, (int, float)) and not isinstance(share, bool) and share:
        lines.append(f"talk time: a note when one voice has over {int(share)}%")
    try:                                                     # G.5: the pacing map's limit
        from src.data import runtime
        limits = runtime.load(project).get("pacing_limit")
    except Exception:
        limits = None
    if isinstance(limits, dict):
        for k, v in sorted(limits.items()):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                lines.append(f"pacing map: a finding after {int(v)} s with nothing new "
                             f"({pk.label(k) if k in pk.KINDS else k})")
    line = _guest_line(project)                              # G.7: guest sheets
    if line:
        lines.append(line)
    line = _across_line(project)                             # G.12: notes across formats
    if line:
        lines.append(line)
    line = _transcript_line(project)                         # G.8: parts from a transcript
    if line:
        lines.append(line)
    line = _series_line(project)                             # G.16: the series' book order
    if line:
        lines.append(line)
    line = _quote_line(project)                              # G.9: the quote ledger's states
    if line:
        lines.append(line)
    line = _reply_line(project)                              # G.10: right of reply, corrections
    if line:
        lines.append(line)
    line = _variants_line(project)                           # G.11: the variant marked to use
    if line:
        lines.append(line)
    line = _tests_line(project)                              # C.1: the Tests tab's readings
    if line:
        lines.append(line)
    line = _interviews_line(project)                         # C.2: the kept interviews
    if line:
        lines.append(line)
    line = _reader_line(project)                             # P.7: the Reader's eye readings
    if line:
        lines.append(line)
    line = _emotion_line(project)                            # C.3: the Emotion report's tick
    if line:
        lines.append(line)
    try:                                                     # Z.1: each part's form and length
        from src.data import part_forms, runtime
        line, bad = part_forms.check(runtime.load(project))
    except Exception:
        line, bad = "", []
    if line:
        lines.append(line)
    problems += bad
    kind = pk.stored_kind(project)
    if kind:
        lines.insert(0, f"kind: {pk.label(kind) if kind in pk.KINDS else kind + ' (from a newer app)'}"
                     + (", a true story" if pk.true_story(project) else ""))
    return lines, problems


def video_studio_listing(project_file: Path) -> Dict[str, Tuple[int, int]]:
    """The ``<project>_video_studio`` folder as names, sizes and times (its
    files are media and are never read or copied)."""
    folder = project_file.parent / f"{project_file.stem}_video_studio"
    out: Dict[str, Tuple[int, int]] = {}
    if folder.is_dir():
        for p in folder.rglob("*"):
            if p.is_file():
                st = p.stat()
                out[str(p.relative_to(folder))] = (st.st_size, st.st_mtime_ns)
    return out


def _load_companion(project):
    from src.data import companion_state
    companion_state.load(project)


def _load_critique_history(project):
    from src.data import critique_history
    critique_history.load(project)


STORE_DIRS = (Path.home() / ".creativeos", Path.home() / ".writer_platform")


# K.1: the two settings files that hold keys. Only how many keys a file
# holds is recorded (never a key), and whether they moved to the keychain.
SETTINGS_FILES = ("config.json", "ai_config.json")


def _key_counts(data: Dict[str, Any], path: Path) -> Dict[str, Any]:
    from src.config import key_store
    moved = data.get(key_store.MOVED)
    if moved is None and path.name == "ai_config.json":
        try:
            cos = json.loads((path.parent.parent / ".creativeos" / "config.json")
                             .read_text(encoding="utf-8"))
            moved = cos.get(key_store.MOVED)
        except Exception:
            moved = None
    backups = sorted(q.name for q in path.parent.glob(f"{path.stem}{key_store.BACKUP_MARK}*"))
    return {"keys_in_file": key_store.keys_in(data), "keys_moved": bool(moved),
            "key_backups": backups}


def store_notes(before: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
    """K.1: what is not a problem but worth a line: keys that moved to the
    keychain, and the copy of the file kept beside it."""
    notes = []
    for name, was in before.items():
        now = after.get(name) or {}
        lost = int(was.get("keys_in_file", 0) or 0) - int(now.get("keys_in_file", 0) or 0)
        if lost > 0 and now.get("keys_moved"):
            new = sorted(set(now.get("key_backups", [])) - set(was.get("key_backups", [])))
            notes.append(f"{name}: {lost} key(s) moved to the keychain"
                         + (f" (the file as it was: {new[-1]}, beside it)" if new else ""))
    return notes


def stores() -> Dict[str, Any]:
    """Shape of every settings file and database the app keeps for the user:
    setting names and row counts only."""
    import sqlite3
    out: Dict[str, Any] = {}
    for base in STORE_DIRS:
        if not base.is_dir():
            continue
        for p in sorted(base.glob("*")) + sorted((base / "companion").glob("*.json")):
            if not p.is_file():
                continue
            name = str(p).replace(str(Path.home()), "~")
            if p.suffix == ".json":
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    out[name] = {"kind": "json", "keys": sorted(_keys(data)),
                                 "items": len(data) if isinstance(data, (list, dict)) else 1}
                    if isinstance(data, dict) and p.name in SETTINGS_FILES:
                        out[name].update(_key_counts(data, p))
                except Exception as e:
                    out[name] = {"kind": "unreadable", "error": str(e)[:80]}
            elif p.suffix == ".db":
                try:
                    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
                    tables = [r[0] for r in con.execute(
                        "select name from sqlite_master where type='table'")]
                    out[name] = {"kind": "db", "rows": {
                        t: con.execute(f'select count(*) from "{t}"').fetchone()[0]
                        for t in tables if not t.startswith("sqlite_")}}
                    con.close()
                except Exception as e:
                    out[name] = {"kind": "unreadable", "error": str(e)[:80]}
    return out


def compare_stores(before: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
    problems = []
    for name, was in before.items():
        now = after.get(name)
        if now is None:
            problems.append(f"{name} is gone")
        elif now["kind"] == "unreadable" and was["kind"] != "unreadable":
            problems.append(f"{name} can no longer be read")
        elif was["kind"] == "json" and now["kind"] == "json":
            gone = int(was.get("keys_in_file", 0) or 0) - int(now.get("keys_in_file", 0) or 0)
            if gone > 0 and not now.get("keys_moved"):
                problems.append(f"{name}: {gone} key(s) gone from the file and not moved "
                                "to the keychain")
            lost = sorted(set(was["keys"]) - set(now["keys"]))
            if lost:
                problems.append(f"{name} lost {len(lost)} setting(s): {lost[:6]}")
            if now["items"] < was["items"]:
                problems.append(f"{name} has fewer entries ({was['items']} → {now['items']})")
        elif was["kind"] == "db" and now["kind"] == "db":
            for table, n in was["rows"].items():
                m = now["rows"].get(table)
                if m is None:
                    problems.append(f"{name}: table {table} is gone")
                elif m < n:
                    problems.append(f"{name}: table {table} has fewer rows ({n} → {m})")
    return problems


def main(argv: List[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    if argv[0] == "--stores-record" and len(argv) == 2:
        data = stores()
        Path(argv[1]).write_text(json.dumps(data, indent=1), encoding="utf-8")
        print(f"Recorded {len(data)} store(s) to {argv[1]}")
        return 0
    if argv[0] == "--stores-compare" and len(argv) == 2:
        before, after = json.loads(Path(argv[1]).read_text(encoding="utf-8")), stores()
        problems = compare_stores(before, after)
        for n in store_notes(before, after):
            print(f"  {n}")
        for p in problems:
            print(f"  PROBLEM: {p}")
        print("RESULT: " + ("stores intact" if not problems else f"{len(problems)} problem(s)"))
        return 1 if problems else 0
    screens = "--no-screens" not in argv
    argv = [a for a in argv if a != "--no-screens"]
    ok = True
    for arg in argv:
        path = Path(arg).expanduser()
        if not path.is_file():
            print(f"Not found: {path}")
            ok = False
            continue
        ok = check(path, screens=screens) and ok
        print()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
