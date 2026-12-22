"""The preview's looks for a Video series, a Podcast, an Editorial series and
Journalism (piece E.8): each is the kind's own export, made by the code that
makes the file.

* **Script**, **Transcript**: ``script_export.chapters_for`` and
  ``manuscript_exporter.document_parts``, laid out with the figures of the
  Word file they go into (``WORD``, python-docx's own template);
* **Two columns** (a Video series, as the window that exports it is):
  ``two_column_export.to_html``;
* **Teleprompter**: ``prompter_export.to_html``, in its own colours. A
  browser shows its [pause] lines only when their box is ticked, and nothing
  remembers the tick, so they are not drawn;
* **Article**: ``article_export.build`` and ``to_html``, given only what may
  be said of a source (``article_sources.public_sources``).
* **Paper** (Z.17, Academic writing): ``paper_export``'s own parts
  (``title_of``, ``front_matter``, ``section_blocks``, ``back_matter``) and
  ``to_html``, on Letter paper with the Word file's figures
  (``standard_manuscript``): the title, authors, abstract and keywords on
  the first section's page, the acknowledgements and the references on the
  last's, the citations in the chosen style.

A guest sheet, a fact-check sheet, a shot list and captions are about a part,
or are not a page: they are no look.

``preview_pages`` adds these to its tables and is the only way in. No Qt.
"""

from __future__ import annotations

import html
import re
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ui import layout_words as words

SCRIPT, TRANSCRIPT, COLUMNS = "script", "transcript", "columns"
PROMPTER, ARTICLE = "prompter", "article"
PAPER = "paper"                   # Z.17: an Academic part, as Export Paper writes it
#: The Word file's figures, in points: the sides of the page past an inch,
#: the space after a paragraph, the lines' height, the heading and its space.
WORD = {"side": 18, "after": 10, "line": 1.15, "font": "Times New Roman", "size": 12,
        "head_font": "Calibri", "head": 14, "head_before": 24, "head_ink": "#365F91"}
SLOW_ROWS = 200                   # Qt lays a table out in one go: about 30 ms for these
PROMPTER_PX = 15                  # so that a line of 32 letters fits the least panel


def add_to(looks: Dict[str, Any], for_kind: Dict[str, Tuple[str, ...]], makers: Dict[str, Any],
           look: Any, print_key: str) -> None:
    """``preview_pages``' call line. Each kind keeps Printed page, last."""
    for key, name, tip, export in (
            (SCRIPT, words.LOOK_SCRIPT, words.LOOK_SCRIPT_TIP, "publisher"),
            (TRANSCRIPT, words.LOOK_TRANSCRIPT, words.LOOK_TRANSCRIPT_TIP, "publisher"),
            (COLUMNS, words.LOOK_COLUMNS, words.LOOK_COLUMNS_TIP, "columns"),
            (PROMPTER, words.LOOK_PROMPTER, words.LOOK_PROMPTER_TIP, "publisher"),
            (ARTICLE, words.LOOK_ARTICLE, words.LOOK_ARTICLE_TIP, "publisher"),
            (PAPER, words.LOOK_PAPER, words.LOOK_PAPER_TIP, "publisher")):     # Z.17
        looks[key] = look(key, name, False, tip, export)
    for_kind.update({"video_series": (SCRIPT, COLUMNS, PROMPTER, print_key),
                     "podcast": (TRANSCRIPT, PROMPTER, print_key),
                     "editorial_series": (ARTICLE, print_key), "journalism": (ARTICLE, print_key),
                     "academic": (PAPER, ARTICLE, print_key)})   # Z.17: Paper first
    makers.update({SCRIPT: _script, TRANSCRIPT: _script, COLUMNS: _columns, PROMPTER: _prompter,
                   ARTICLE: _article, PAPER: _paper})


def _as_typed(chapter: Any) -> Any:
    """The copy the page is made of, so that a part emptied by the writer is
    not read again from its file (``media_package.chapter_text`` would)."""
    if not (getattr(chapter, "content", "") or ""):
        for name in ("file_path", "folder_path"):
            if getattr(chapter, name, None):
                setattr(chapter, name, None)
    return chapter


def _styled(made: str, css: str) -> str:
    """The export's own page with the preview's rules after its own, and
    nothing in it that would be fetched."""
    from src.export import preview_pages as pp
    return pp._nothing_fetched(made.replace("</head>", f"<style>\n{css}</style></head>", 1))


# ── Script and Transcript: the Word file ───────────────────────────────

def _script(project: Any, scope: Optional[str], _ms: Any, index: int, chapter: Any) -> Any:
    from src.export import manuscript_exporter as me
    from src.export import preview_pages as pp
    from src.export import script_export as se
    chapter = _as_typed(chapter)
    what = se.entry(project) or se.SCRIPT
    said = se.chapters_for(project, SimpleNamespace(chapters=[chapter]), what)[0].content or ""
    body = ['<p class="top">&nbsp;</p>',
            f"<h1>{html.escape(me.document_heading(chapter, index), quote=False)}</h1>"]
    for part, text in me.document_parts(said):
        if part == me.CENTRED:
            body.append(f'<p class="centred">{pp._run(text, False, False)}</p>')
        else:
            body.append("<p>" + "".join(pp._run(*run) for run in me.inline_runs(text)) + "</p>")
    w = WORD
    css = (f"p {{ font-family: '{w['font']}'; font-size: {w['size']}px; line-height: {w['line'] * 100:g}%; "
           f"margin: 0px {w['side']}px {w['after']}px {w['side']}px; }}\n"
           "p.centred { text-align: center; }\n"
           f"h1 {{ font-family: '{w['head_font']}'; font-size: {w['head']}px; font-weight: bold; "
           f"color: {w['head_ink']}; margin: {w['head_before']}px {w['side']}px 0px {w['side']}px; }}\n"
           "p.top { font-size: 1px; line-height: 100%; margin: 0px; }\n")
    paras = me._paragraphs(said)
    text = getattr(chapter, "content", "") or ""
    anchors = pp._anchors(said, paras, [n + 2 for n in range(len(paras))], 1)
    if what == se.TRANSCRIPT:
        anchors = _from_transcript(project, text, said, anchors)
    return pp.Page(pp._document(css, "".join(body)), pp.Paper(*pp.LETTER, margin=72), None, anchors)


def _from_transcript(project: Any, text: str, said: str, anchors: List[int]) -> List[int]:
    """The script's lines from the transcript's: a line that held only a cue
    is not in it, and has the last one before it."""
    from src.data import script_marks as sm
    from src.export import preview_pages as pp
    kept = [a for line, a in zip(pp._lines(said), anchors) if line.strip()]
    out, at, n = [], 1, 0
    for line in pp._lines(text):
        if line.strip() and n < len(kept) and (
                not sm.CUE_RE.search(line) or sm.transcript_text(project, line).strip()):
            at, n = kept[n], n + 1
        out.append(at)
    return out


# ── Two columns ────────────────────────────────────────────────────────

def _columns(project: Any, _scope: Optional[str], _ms: Any, _index: int, chapter: Any) -> Any:
    from src.data import script_columns as sc
    from src.export import preview_pages as pp
    from src.export import two_column_export as tce
    text = "\n".join(pp._lines(getattr(chapter, "content", "") or ""))
    rows = sc.rows(project, text)
    shown = sc.has_cues(rows)
    made = tce.to_html(project, (getattr(chapter, "title", "") or "").strip() or "Two columns", rows)
    # The title, the summary (and the line for no cues), then the table: each
    # cell is a block, a heading's two columns are one.
    at = (2 if shown else 3) + (3 if shown else 2)
    where: List[Tuple[int, int]] = []             # (the row's end in the text, its block)
    for r in rows:
        where.append((r.end, at + 1))
        at += 2 if r.is_heading or not shown else 3
    out, pos, n, last = [], 0, 0, 0
    for line in text.split("\n"):
        while n < len(where) and pos > where[n][0]:
            n += 1
        if line.strip() and n < len(where) and pos >= rows[n].start:
            last = where[n][1]
        out.append(last)
        pos += len(line) + 1
    css = ("body { font-size: 12px; margin: 0px; padding: 0px; line-height: 115%; }\n"
           "h1 { font-size: 20px; }\nth, td { padding: 3px 5px; }\n")
    return pp.Page(_styled(made, css), None, None, out, slow=len(rows) > SLOW_ROWS)


# ── Teleprompter ───────────────────────────────────────────────────────

_CONTROLS = re.compile(r'<input type="checkbox".*?</label>', re.S)
_ROW = re.compile(r'<(?:p|div) class="(who|l|pause|gap)">')
_PAUSES = re.compile(r'<p class="pause">.*?</p>\n?')
_GROUND = re.compile(r"background:\s*(#[0-9a-fA-F]+);\s*color:\s*(#[0-9a-fA-F]+)")


def _prompter(project: Any, _scope: Optional[str], ms: Any, _index: int, chapter: Any) -> Any:
    from src.data import prompter as pr
    from src.export import preview_pages as pp
    from src.export import prompter_export as pe
    chapter = _as_typed(chapter)
    made = pe.to_html(project, [chapter], title=getattr(ms, "title", "") or "")
    colours, anchors = _GROUND.search(made), _prompted(project, getattr(chapter, "content", "") or "", made, pr)
    # What a browser's page has and a picture has not: the tick, sizes by the
    # window, the hiding of the pauses.
    made = _PAUSES.sub("", _CONTROLS.sub("", made))
    made = re.sub(r"clamp\([^)]*\)", f"{PROMPTER_PX}px", made)
    made = re.sub(r"#pauses[^{}]*\{[^{}]*\}|\.tick\{[^{}]*\}|padding:[^;{}]*v[wh][^;{}]*;?|\.gap\{[^{}]*\}",
                  "", made)
    made = made.replace('<div class="gap"></div>', '<p class="gap">&nbsp;</p>')
    return pp.Page(pp._nothing_fetched(made), None, None, anchors,
                   ground=colours.group(1) if colours else None,
                   ink=colours.group(2) if colours else None)


def _prompted(project: Any, text: str, made: str, pr: Any) -> List[int]:
    """Where each line of the script is: its first line on the prompter. Each
    paragraph's rows end with a gap but the last one's."""
    from src.export import preview_pages as pp
    firsts: List[Optional[int]] = []
    block, first = 0, None
    for what in _ROW.findall(made):
        if what == "gap":
            firsts.append(first)
            first, block = None, block + 1
        elif what != "pause":
            first = block if what == "l" and first is None else first
            block += 1
    firsts.append(first)
    lines = {p.line: at for p, at in zip(pr.paragraphs(project, text)[0], firsts)}
    out, at = [], 0
    for n in range(len(pp._lines(text))):
        at = at if lines.get(n) is None else lines[n]
        out.append(at)
    return out


# ── Article ────────────────────────────────────────────────────────────

ARTICLE_CSS = ("h1 { font-size: 24px; }\nh2 { font-size: 19px; }\nh3, h4, h5, h6 { font-size: 16px; }\n"
               "p.standfirst { font-size: 18px; font-style: italic; }\n"
               "p.byline { font-size: 13px; color: #555555; }\n"
               "aside p { font-size: 19px; font-weight: bold; margin: 12px 24px 12px 24px; }\n"
               "a { text-decoration: underline; }\n")


def _article(project: Any, scope: Optional[str], ms: Any, index: int, chapter: Any) -> Any:
    from src.ai import media_package as mp
    from src.data import article_sources
    from src.export import article_export as ae
    from src.export import preview_pages as pp
    chapter = _as_typed(chapter)
    art = ae.build(project, ms, scope, chapter, article_sources.public_sources(project))
    css = f"body {{ font-family: {pp.EBOOK_FONT}; font-size: {pp.EBOOK_SIZE}px; }}\n" + ARTICLE_CSS
    return pp.Page(_styled(ae.to_html(art), css), None, None,
                   _article_lines(getattr(chapter, "content", "") or "", art.blocks,
                                  mp.chapter_title(project, chapter, index)))


def _article_lines(text: str, blocks: Sequence[Any], title: str) -> List[int]:
    """Each line of the text is one block of the article, in order; a pull
    quote is put between two, and the part's title is not said again."""
    from src.export import article_export as ae
    from src.export import preview_pages as pp
    at = next((n for n, b in enumerate(blocks) if n and b.kind not in ("standfirst", "byline")), 0)
    out, last, first = [], 0, True
    for line in pp._lines(text):
        if line.strip():
            own = ae.body(line, title, 1) if first else [line]
            first = False
            while own and at < len(blocks) and blocks[at].kind == "pull":
                at += 1
            if own and at < len(blocks):
                last, at = at, at + 1
        out.append(last)
    return out


# ── Paper (Z.17) ───────────────────────────────────────────────────────

def _paper(project: Any, scope: Optional[str], ms: Any, index: int, chapter: Any) -> Any:
    """The section as Export Paper writes it: the front page before the
    first section, the acknowledgements and references after the last.
    The sections before this one are run through the same citer (on copies)
    so that numbers and the list are the export's; nothing is changed."""
    import copy
    from src.data import article_sources
    from src.export import article_export as ae
    from src.export import paper_export as pe
    from src.export import preview_pages as pp
    from src.export import standard_manuscript as sm
    from src.export.compilation import is_part
    chapter = _as_typed(chapter)
    sources = article_sources.public_sources(project)
    sections = [c for c in (getattr(ms, "chapters", None) or []) if not is_part(c)]
    ids = [getattr(c, "id", None) for c in sections]
    cid = getattr(chapter, "id", None)
    at = ids.index(cid) if cid in ids else len(ids)
    citer, used = pe._citer(project), []
    numbers = {getattr(c, "id", None): n for n, c in
               enumerate(getattr(ms, "chapters", None) or [], 1)}
    for before in sections[:at]:                  # numbers and the list as the export has them
        pe.section_blocks(project, _as_typed(copy.copy(before)), numbers.get(before.id, 1),
                          sources, used, citer)
    title = _title(project, chapter, index)
    mine = pe.section_blocks(project, chapter, index, sources, used, citer)
    first, last = at == 0, at >= len(ids) - 1
    if last:
        for after in sections[at + 1:]:          # (a part not yet in the list)
            pe.section_blocks(project, _as_typed(copy.copy(after)), numbers.get(after.id, 1),
                              sources, used, citer)
    paper = pe.Paper(pe.title_of(project, ms, scope), titled=first, parts=1)
    paper.front = pe.front_matter(project, scope) if first else []
    paper.sections = mine
    if last:
        paper.back = pe.back_matter(project, scope)
        paper.references = ae.reference_list(citer, used) if citer is not None else []
    pre = (1 if first else 0) + len(paper.front)
    indent = sm.INDENT.pt
    styles: Dict[int, str] = {}
    for n in range(1 if first else 0, pre):        # the front page: no first-line indent
        styles[n] = "text-indent: 0px"
    if first:
        styles[pre] = BREAK                          # the sections start a page (the Word file's)
    if paper.references:
        at_refs = pre + len(mine) + len(paper.back)
        styles[at_refs] = BREAK                      # the references start a page
        for n in range(at_refs + 1, at_refs + len(paper.references)):
            styles[n] = f"margin-left: {indent:g}px; text-indent: -{indent:g}px"   # hanging
    made = _styled_blocks(pe.to_html(paper), styles)
    css = _paper_css(sm)
    anchors = [a + pre for a in _section_lines(getattr(chapter, "content", "") or "", mine, title)]
    return pp.Page(_styled(made, css), pp.Paper(*pp.LETTER, margin=sm.MARGIN.pt), None, anchors)


def _title(project: Any, chapter: Any, index: int) -> str:
    from src.ai import media_package as mp
    return mp.chapter_title(project, chapter, index)


def _section_lines(text: str, blocks: Sequence[Any], title: str) -> List[int]:
    """Each line of the section's text is one of its blocks after its
    heading; its title said again on the first line is not drawn."""
    from src.export import article_export as ae
    from src.export import preview_pages as pp
    out, last, at, first = [], 0, 1, True
    for line in pp._lines(text):
        if line.strip():
            own = ae.body(line, title, 2) if first else [line]
            first = False
            if own and at < len(blocks):
                last, at = at, at + 1
        out.append(last)
    return out


_BLOCK = re.compile(r"^<(h[1-6]|p|li|blockquote|aside|hr)\b")
BREAK = "page-break-before: always"


def _styled_blocks(made: str, styles: Dict[int, str]) -> str:
    """``made`` with ``styles[n]`` on its block ``n`` (from 0, one a line as
    ``article_export.to_html`` writes them): a page break where the Word file
    has one, the references' hanging indent. Only tags are touched."""
    out, n = [], 0
    for line in made.split("\n"):
        m = _BLOCK.match(line)
        if m:
            if n in styles:
                tag = m.group(1)
                line = line.replace(f"<{tag}", f'<{tag} style="{styles[n]}"', 1)
            n += 1
        out.append(line)
    return "\n".join(out)


def _paper_css(sm: Any) -> str:
    """The Word file's figures: the font, its size, double spacing, the
    indent; headings bold, the top ones centred; the references hang."""
    size, indent = sm.SIZE.pt, sm.INDENT.pt
    return (f"body {{ font-family: '{sm.FONT}'; font-size: {size:g}px; }}\n"
            f"p, li {{ font-family: '{sm.FONT}'; font-size: {size:g}px; margin: 0px; "
            f"line-height: {sm.SPACING * 100:g}%; text-indent: {indent:g}px; }}\n"
            f"h1, h2 {{ font-family: '{sm.FONT}'; font-size: {size:g}px; font-weight: bold; "
            f"text-align: center; margin: 0px; line-height: {sm.SPACING * 100:g}%; }}\n"
            f"h3, h4, h5, h6 {{ font-family: '{sm.FONT}'; font-size: {size:g}px; "
            f"font-weight: bold; margin: 0px; line-height: {sm.SPACING * 100:g}%; }}\n"
            "p.byline { text-align: center; text-indent: 0px; color: #000000; }\n"
            f"blockquote p {{ margin-left: {indent:g}px; text-indent: 0px; }}\n"
            "a { text-decoration: underline; }\n")
