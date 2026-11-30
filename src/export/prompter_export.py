"""Teleprompter and caption files (piece G.4), for Export Script and
Export Transcript.

Written from ``src/data/prompter.py`` (F.4's one parser underneath) on the
scripts as written, which are never changed:

* ``prompter_txt`` / ``prompter_txt_pauses``: the teleprompter as plain
  text (the second keeps a break, music or a sound as "[pause]");
* ``prompter_html``: the same in large type on a dark page, for a
  browser's full screen; a tick at the top shows the pauses;
* ``srt`` / ``vtt``: captions, estimated times (a ``NOTE`` in the .vtt
  says so).

Several parts (a whole season or series) follow one another: the
teleprompter puts each part's title between them, the captions run on.
No Qt.
"""

from __future__ import annotations

import html
from typing import Any, List, Sequence, Tuple

from src.data import prompter as pr

FORMATS = {
    "prompter_txt": ("Teleprompter (*.txt)", "txt"),
    "prompter_txt_pauses": ("Teleprompter, with [pause] (*.txt)", "txt"),
    "prompter_html": ("Teleprompter, full screen in a browser (*.html)", "html"),
    "srt": ("Captions, estimated times (*.srt)", "srt"),
    "vtt": ("Captions, estimated times (*.vtt)", "vtt"),
}
CAPTIONS = ("srt", "vtt")


def extension(fmt: str) -> str:
    return FORMATS[fmt][1]


def _parts(project: Any, chapters: Sequence[Any]) -> List[Tuple[str, str]]:
    """(title, script) for each part, part pages left out."""
    from src.export.compilation import is_part
    out = []
    for ch in chapters:
        if is_part(ch):
            continue
        title = (getattr(ch, "title", "") or "").strip() or str(len(out) + 1)
        out.append((title, getattr(ch, "content", "") or ""))
    return out


def _speakers(project: Any, parts) -> bool:
    names = []
    for _t, text in parts:
        for s in pr.speakers(pr.paragraphs(project, text)[0]):
            if s not in names:
                names.append(s)
    return len(names) > 1


def prompter_parts(project: Any, chapters: Sequence[Any], pauses: bool = False):
    """(title, rows) for each part (``prompter.prompter_rows``); the names
    follow the whole export (one speaker in every part: no names)."""
    parts = _parts(project, chapters)
    names = _speakers(project, parts)
    return [(t, pr.prompter_rows(project, text, pauses=pauses, names=names))
            for t, text in parts]


def to_text(project: Any, chapters: Sequence[Any], pauses: bool = False) -> str:
    parts = prompter_parts(project, chapters, pauses)
    blocks = []
    for title, rows in parts:
        head = [f"=== {title} ===", ""] if len(parts) > 1 else []
        blocks.append("\n".join(head + [t for _w, t in rows]))
    return "\n\n\n".join(blocks).rstrip("\n") + "\n"


_CLASS = {pr.NAME: "who", pr.LINE: "l", pr.PAUSE_ROW: "pause"}


def to_html(project: Any, chapters: Sequence[Any], title: str = "") -> str:
    """Large type on a dark page; a tick at the top shows the pauses."""
    esc = html.escape
    parts = prompter_parts(project, chapters, pauses=True)
    out = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           f"<title>{esc(title or 'Teleprompter')}</title>",
           "<style>html,body{background:#000;color:#f4f4f4;margin:0}"
           "body{font-family:Helvetica,Arial,sans-serif;font-size:clamp(28px,5.5vw,96px);"
           "line-height:1.35;padding:0 8vw}"
           "main{max-width:18em;margin:0 auto;padding:30vh 0 80vh}"
           "p{margin:0}.gap{height:1em}.who{color:#ffd54a;font-weight:bold}"
           ".pause{color:#888}h2{color:#9ad;font-size:.6em;margin:1.5em 0 .5em}"
           ".tick{position:absolute;top:.6em;font-size:16px;color:#aaa}"
           "#pauses:not(:checked)~main .pause{display:none}</style></head><body>",
           '<input type="checkbox" id="pauses" class="tick" style="left:.4em">'
           '<label for="pauses" class="tick" style="left:2em">Show [pause]</label>',
           "<main>"]
    for name, rows in parts:
        if len(parts) > 1:
            out.append(f'<h2 class="part">{esc(name)}</h2>')
        for what, text in rows:
            if what == pr.GAP:
                out.append('<div class="gap"></div>')
            else:
                out.append(f'<p class="{_CLASS[what]}">{esc(text)}</p>')
    out.append("</main></body></html>")
    return "\n".join(out) + "\n"


def done_line(project: Any, fmt: str) -> str:
    """The line the finished export says ("" for the other formats)."""
    if fmt in CAPTIONS:
        return "Captions exported. " + pr.estimate_note(project)
    if fmt in FORMATS:
        return "Teleprompter exported."
    return ""


def caption_text(project: Any, chapters: Sequence[Any], fmt: str) -> str:
    caps = pr.captions(project, [text for _t, text in _parts(project, chapters)])
    return pr.to_srt(caps) if fmt == "srt" else pr.to_vtt(caps, pr.estimate_note(project))


def export(project: Any, chapters: Sequence[Any], path: str, fmt: str, title: str = "") -> bool:
    """Write one of ``FORMATS`` to ``path``. False when nothing is said."""
    if fmt not in FORMATS or not any(text.strip() for _t, text in _parts(project, chapters)):
        return False
    if fmt in CAPTIONS:
        body = caption_text(project, chapters, fmt)
    elif fmt == "prompter_html":
        body = to_html(project, chapters, title)
    else:
        body = to_text(project, chapters, pauses=fmt == "prompter_txt_pauses")
    from src.data import safe_store
    safe_store.write_text(path, body)
    return True
