"""The Article export (piece F.12): one part, a whole series, or a
compilation of an Editorial series or Journalism project, for the web and
newsletters, in **Markdown, HTML and Word**.

For an Editorial series and Journalism the Export menu's Publisher Ready
becomes **Export Article** (F.0 §3, answered: each kind's export takes
Publisher Ready's place, so no menu grows; ``script_export.FOR_KIND``).

What it writes:

* the **headline** (the part's title, or the one marked to use in the
  package's Headline, G.11), the **standfirst** (the one marked), and the
  **byline and date** (``article_package``: the Article package's documents,
  with what is still a [bracketed] prompt left out);
* the text with its **headings** (subheads one level under the headline),
  **links** (Markdown ``[words](address)`` and bare web addresses),
  **quotations** (``>`` lines) and lists kept, and its italics and bold;
* the writer's **pull quotes**, each after the paragraph that holds it;
* a published part's **corrections** (G.10), at the end of the part under
  "Corrections", newest first, only when it has any
  (``src/data/corrections.py``; nothing is added for a part with none, so
  its export is as before);
* the **sources**: a source with a web address is a link on the words it is
  attached to, and every source the text uses is listed at the end
  ("Sources"), with only what may leave the computer;
* no manuscript formatting: no title page, no double spacing, no running
  header, no page breaks.

**Privacy.** This module never reads the sources list. The caller hands it
``sources``: {source id: the public fields and the list's line}, made by
``src/data/article_sources.py`` from F.7's public fields only. It reads no
claims list (F.8) and nothing from ``<project>.kind.json`` (F.9's people and
timeline). The chapters are read, never changed.

No Qt.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.utils.markdown_editor import (MarkdownStyle, get_line_style, inline_runs,
                                       is_scene_break, strip_markdown)

ARTICLE = "article"
FORMATS = {"md": "Markdown (*.md)", "html": "Web page (*.html)", "docx": "Word (*.docx)"}
LINK = re.compile(r"\[([^\[\]\n]+)\]\(\s*<?([^()\s<>]+)>?\s*\)")
URL = re.compile(r"(?<![\w/@])((?:https?://|www\.)[^\s<>()\[\]\"]*[^\s<>()\[\]\".,;:!?'”’])")
BULLET = re.compile(r"^[-*+•]\s+(.*)$")
NUMBERED = re.compile(r"^\d{1,3}[.)]\s+(.*)$")
_LEVEL = {MarkdownStyle.TITLE: 1, MarkdownStyle.HEADING_1: 1, MarkdownStyle.HEADING_2: 2,
          MarkdownStyle.HEADING_3: 3, MarkdownStyle.HEADING_4: 4}


@dataclass
class Block:
    """One piece of the article: "h" (a heading, ``level``), "standfirst",
    "byline", "p", "quote", "pull", "li" (``ordered``), "break", "source",
    "correction" (G.10)."""
    kind: str
    text: str = ""
    level: int = 0
    ordered: bool = False


@dataclass
class Article:
    title: str
    blocks: List[Block] = field(default_factory=list)
    parts: int = 0                         # how many parts (chapters) it holds


# ── Inline text: italics, bold and links ────────────────────────────────

def safe_href(address: str) -> Optional[str]:
    """A web or mail address as a link's target; None for anything else
    (a link never runs script)."""
    a = (address or "").strip()
    low = a.lower()
    if low.startswith(("http://", "https://", "mailto:")):
        return a
    if low.startswith("www."):
        return "https://" + a
    return None


def _plain_runs(text: str, bold: bool = False, italic: bool = False) -> list:
    out = []
    last = 0
    for m in URL.finditer(text):
        if m.start() > last:
            out += [(c, b or bold, i or italic, None) for c, b, i in inline_runs(text[last:m.start()])]
        out.append((m.group(1), bold, italic, safe_href(m.group(1))))
        last = m.end()
    if last < len(text):
        out += [(c, b or bold, i or italic, None) for c, b, i in inline_runs(text[last:])]
    return out


def runs(text: str) -> list:
    """[(text, bold, italic, link or None)] from the editor's Markdown."""
    out = []
    last = 0
    for m in LINK.finditer(text or ""):
        out += _plain_runs(text[last:m.start()])
        href = safe_href(m.group(2))
        if href is None:                    # not a web link: kept as it was written
            out += _plain_runs(m.group(0))
        else:
            out += [(c, b, i, href) for c, b, i in inline_runs(m.group(1))]
        last = m.end()
    out += _plain_runs((text or "")[last:])
    return [r for r in out if r[0]]


def plain(text: str) -> str:
    return "".join(r[0] for r in runs(text))


def _norm(text: str) -> str:
    t = strip_markdown(plain(text))
    for a, b in (("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"), ("—", "-"), ("–", "-")):
        t = t.replace(a, b)
    return " ".join(t.lower().split())


# ── The text of one part ────────────────────────────────────────────────

def _href_text(address: str) -> str:
    return address.replace(" ", "%20").replace("(", "%28").replace(")", "%29")


def with_source_links(text: str, chapter: Any, sources: Dict[str, Dict[str, str]],
                      used: List[str]) -> str:
    """The text with a link on the words of each source that has a web
    address (a copy: the chapter is not changed). Every source the text
    uses goes into ``used``, in order of first use."""
    from src.data import source_links as sl
    spans = []
    for a in sl.links_in(chapter):
        src = sources.get(getattr(a, "referenced_id", "") or "")
        if src is None:
            continue
        where = sl.find(text, a.content, a.line_number)
        if where is None:
            continue
        spans.append((where[0], where[1], safe_href(src.get("address") or ""), a.referenced_id))
    for _s, _e, _h, sid in sorted(spans, key=lambda x: x[0]):
        if sid not in used:
            used.append(sid)
    existing = [(m.start(), m.end()) for m in LINK.finditer(text)]
    taken: List[tuple] = []
    for s, e, href, _sid in sorted(spans, key=lambda x: -x[0]):
        words = text[s:e]
        if not href or not words.strip() or "\n" in words or "[" in words or "]" in words:
            continue
        if any(s < te and ts < e for ts, te in taken + existing):
            continue
        text = f"{text[:s]}[{words}]({_href_text(href)}){text[e:]}"
        taken.append((s, e))
    return text


def body(text: str, title: str, offset: int) -> List[Block]:
    """The text as blocks: each line a paragraph, heading, quotation,
    list item or scene break. A first "# " line that repeats the title is
    not repeated."""
    out: List[Block] = []
    first = True
    for raw in (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if is_scene_break(line):
            out.append(Block("break"))
        else:
            style, content = get_line_style(line)
            if style != MarkdownStyle.NORMAL:
                if not (first and style == MarkdownStyle.TITLE and _norm(content) == _norm(title)):
                    out.append(Block("h", content.strip(), min(6, _LEVEL[style] + offset)))
            elif line.startswith(">"):
                out.append(Block("quote", line.lstrip(">").strip()))
            elif BULLET.match(line):
                out.append(Block("li", BULLET.match(line).group(1)))
            elif NUMBERED.match(line):
                out.append(Block("li", NUMBERED.match(line).group(1), ordered=True))
            else:
                out.append(Block("p", line))
        first = False
    return out


def place_pull_quotes(blocks: List[Block], quotes: List[str]) -> List[Block]:
    """Each pull quote after the paragraph that holds its words; one not
    found goes between paragraphs, spread through the text."""
    if not quotes:
        return blocks
    paras = [i for i, b in enumerate(blocks) if b.kind in ("p", "quote", "li")]
    after: Dict[int, List[str]] = {}
    lost = []
    for q in quotes:
        nq = _norm(q)
        hit = next((i for i in paras if nq and nq in _norm(blocks[i].text)), None)
        if hit is None:
            lost.append(q)
        else:
            after.setdefault(hit, []).append(q)
    end = len(blocks) - 1
    for k, q in enumerate(lost):
        at = paras[min(len(paras) - 1, (k + 1) * len(paras) // (len(lost) + 1))] if paras else end
        after.setdefault(at, []).append(q)
    out: List[Block] = []
    if end < 0:
        return [Block("pull", q) for q in quotes]
    for i, b in enumerate(blocks):
        out.append(b)
        out += [Block("pull", q) for q in after.get(i, [])]
    return out


# ── Building the article ────────────────────────────────────────────────

def _byline_line(project: Any, scope: Optional[str]) -> str:
    from src.ai import article_package as ap
    return " · ".join(x for x in (ap.value(project, scope, ap.BYLINE),
                                  ap.value(project, scope, ap.DATE)) if x)


def _header(project: Any, scope: Optional[str], title: str, level: int,
            above: str = "") -> List[Block]:
    """Headline, standfirst, and the byline and date (left out when they
    are the same as the line above them, in a series)."""
    from src.ai import article_package as ap
    out = [Block("h", title, level)]
    stand = ap.value(project, scope, ap.STANDFIRST)
    if stand:
        out.append(Block("standfirst", " ".join(stand.split())))
    line = _byline_line(project, scope)
    if line and line != above:
        out.append(Block("byline", line))
    return out


def _part(project: Any, ch: Any, number: int, level: int, sources, used, above: str,
          citer: Any = None) -> List[Block]:
    from src.ai import article_package as ap
    from src.ai import media_package as mp
    from src.data import submission_store as store
    scope = store.chapter_scope(ch.id)
    title = mp.chapter_title(project, ch, number)
    text = mp.chapter_text(project, ch)
    if citer is not None:                              # Z.13: a paper's marks in its style
        text = citer.text(ch, text)
    text = with_source_links(text, ch, sources, used)
    blocks = body(text, title, level)
    blocks = place_pull_quotes(blocks, ap.pull_quotes(project, scope))
    head = ap.headline(project, scope, title)          # G.11: the headline marked to use
    return _header(project, scope, head, level, above) + blocks + _corrections(project, ch,
                                                                               level)


def _corrections(project: Any, ch: Any, level: int) -> List[Block]:
    """G.10: the part's corrections, newest first, under "Corrections" ([]
    when it has none)."""
    from src.data import corrections
    items = corrections.for_part(project, getattr(ch, "id", ""))
    if not items:
        return []
    return [Block("h", corrections.LABEL, level + 1)] + [
        Block("correction", corrections.line(c)) for c in items]


def build(project: Any, manuscript: Any, scope: Optional[str] = None, chapter: Any = None,
          sources: Optional[Dict[str, Dict[str, str]]] = None) -> Article:
    """One part (``chapter``), a whole series (``manuscript``, its
    ``scope``), or a F.14 compilation (``manuscript`` is a ``Compilation``,
    each part page a series)."""
    from src.ai import article_package as ap
    from src.export.compilation import is_part, parts_of
    sources = sources or {}
    used: List[str] = []
    citer = _citer(project, scope, chapter)            # Z.13: None but for a paper
    chapters = list(getattr(manuscript, "chapters", None) or [])
    if chapter is not None:
        number = next((i for i, c in enumerate(chapters, 1) if c.id == chapter.id), 1)
        from src.ai import media_package as mp
        from src.data import submission_store as store
        art = Article(ap.headline(project, store.chapter_scope(chapter.id),
                                  mp.chapter_title(project, chapter, number)), parts=1)
        art.blocks = _part(project, chapter, number, 1, sources, used, "", citer)
    elif parts_of(manuscript):
        art = Article(getattr(manuscript, "title", "") or "Untitled")
        top = _byline_line(project, None)
        art.blocks = [Block("h", art.title, 1)] + ([Block("byline", top)] if top else [])
        n = 0
        for item in chapters:
            if is_part(item):
                art.blocks += _header(project, item.scope,
                                      ap.headline(project, item.scope, item.title), 2, top)
                n = 0
                continue
            n += 1
            art.parts += 1
            art.blocks += _part(project, item, n, 3, sources, used, top, citer)
    else:
        title = (getattr(manuscript, "title", "") or "").strip() or \
            getattr(project, "name", "") or "Untitled"
        art = Article(ap.headline(project, scope, title))
        title = art.title
        art.blocks = _header(project, scope, title, 1)
        top = _byline_line(project, scope)
        for n, ch in enumerate(chapters, 1):
            art.parts += 1
            art.blocks += _part(project, ch, n, 2, sources, used, top, citer)
        art.blocks = place_pull_quotes(art.blocks, ap.pull_quotes(project, scope))
    if citer is not None:                              # Z.13: the list in the paper's style
        art.blocks += reference_list(citer, used)
        return art
    lines = [sources[s]["line"] for s in used if (sources.get(s) or {}).get("line")]
    if lines:
        art.blocks.append(Block("h", "Sources", 2))
        art.blocks += [Block("source", ln, ordered=True) for ln in lines]
    return art


def _citer(project: Any, scope: Optional[str], chapter: Any) -> Any:
    """Z.13: a ``citations.Citer`` when what is exported is a paper (Academic
    writing), else None, so an article's export is what it was."""
    try:
        from src.models import project_kind as pk
        if chapter is not None:
            from src.data import part_forms
            kind = part_forms.kind_of_part(project, chapter)
        else:
            kind = pk.kind_of(project, scope)
        if kind != "academic":
            return None
        from src.data import citations
        return citations.Citer(project)
    except Exception as e:                             # an export never fails here
        print(f"[article] citations: {e}")
        return None


def reference_list(citer: Any, used: List[str]) -> List[Block]:
    """The paper's reference list under its style's heading (what was
    cited, and any other reference linked in the text); a line saying how
    many marks have no reference, when some have none."""
    from src.data import citations
    heading, entries = citer.listing(also=used)
    out: List[Block] = []
    if entries:
        out.append(Block("h", heading, 2))
        out += [Block("p", e) for e in entries]         # IEEE's numbers are in its entries
    note = citations.loose_words(len(citer.loose))
    if note:
        out.append(Block("p", note))
    return out


# ── Writing it out ──────────────────────────────────────────────────────

def _is_list(b: Block) -> bool:
    return b.kind in ("li", "source")


def to_markdown(art: Article) -> str:
    out: List[str] = []
    prev: Optional[Block] = None
    n = 0
    for b in art.blocks:
        if b.kind == "h":
            piece = "#" * max(1, b.level) + " " + b.text
        elif b.kind == "standfirst":
            piece = f"*{b.text}*" if "*" not in b.text and "_" not in b.text else b.text
        elif b.kind == "quote":
            piece = "> " + b.text
        elif b.kind == "pull":
            piece = f"> **{b.text}**" if "*" not in b.text else "> " + b.text
        elif b.kind == "break":
            piece = "* * *"
        elif _is_list(b):
            n = n + 1 if prev is not None and _is_list(prev) and prev.kind == b.kind else 1
            piece = (f"{n}. " if b.ordered else "- ") + b.text
        else:
            piece = b.text
        if out:
            out.append("\n" if prev is not None and _is_list(prev) and _is_list(b)
                       and prev.kind == b.kind else "\n\n")
        out.append(piece)
        prev = b
    return "".join(out) + "\n"


def _html_inline(text: str) -> str:
    out = []
    for chunk, bold, italic, href in runs(text):
        piece = html.escape(chunk, quote=False)
        if italic:
            piece = f"<em>{piece}</em>"
        if bold:
            piece = f"<strong>{piece}</strong>"
        if href:
            piece = f'<a href="{html.escape(href, quote=True)}">{piece}</a>'
        out.append(piece)
    return "".join(out)


def to_html(art: Article) -> str:
    lines = ["<!DOCTYPE html>", "<html>", "<head>", '<meta charset="utf-8">',
             f"<title>{html.escape(plain(art.title), quote=False)}</title>", "</head>",
             "<body>", "<article>"]
    open_list = ""
    for b in art.blocks:
        want = ("ol" if b.ordered else "ul") if _is_list(b) else ""
        if open_list and want != open_list:
            lines.append(f"</{open_list}>")
            open_list = ""
        if want and not open_list:
            lines.append(f'<{want} class="sources">' if b.kind == "source" else f"<{want}>")
            open_list = want
        t = _html_inline(b.text)
        if b.kind == "h":
            lv = min(6, max(1, b.level))
            lines.append(f"<h{lv}>{t}</h{lv}>")
        elif b.kind == "standfirst":
            lines.append(f'<p class="standfirst">{t}</p>')
        elif b.kind == "byline":
            lines.append(f'<p class="byline">{t}</p>')
        elif b.kind == "quote":
            lines.append(f"<blockquote><p>{t}</p></blockquote>")
        elif b.kind == "pull":
            lines.append(f'<aside class="pull-quote"><p>{t}</p></aside>')
        elif b.kind == "correction":                   # G.10
            lines.append(f'<p class="correction">{t}</p>')
        elif b.kind == "break":
            lines.append("<hr>")
        elif want:
            lines.append(f"<li>{t}</li>")
        else:
            lines.append(f"<p>{t}</p>")
    if open_list:
        lines.append(f"</{open_list}>")
    lines += ["</article>", "</body>", "</html>"]
    return "\n".join(lines) + "\n"


def _docx_link(paragraph: Any, text: str, href: str, bold: bool, italic: bool) -> None:
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    r_id = paragraph.part.relate_to(href, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    props = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    props.append(color)
    under = OxmlElement("w:u")
    under.set(qn("w:val"), "single")
    props.append(under)
    for on, tag in ((bold, "w:b"), (italic, "w:i")):
        if on:
            props.append(OxmlElement(tag))
    run.append(props)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


def _docx_runs(paragraph: Any, text: str, italic_all: bool = False) -> None:
    for chunk, bold, italic, href in runs(text):
        if href:
            _docx_link(paragraph, chunk, href, bold, italic or italic_all)
            continue
        run = paragraph.add_run(chunk)
        if bold:
            run.bold = True
        if italic or italic_all:
            run.italic = True


def _styled(doc: Any, style: str) -> Any:
    try:
        return doc.add_paragraph(style=style)
    except KeyError:
        return doc.add_paragraph()


def write_docx(art: Article, path: str) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    doc = Document()
    doc.core_properties.title = plain(art.title)
    for b in art.blocks:
        if b.kind == "h":
            p = doc.add_heading("", min(9, max(1, b.level)))
            _docx_runs(p, b.text)
        elif b.kind == "standfirst":
            _docx_runs(_styled(doc, "Subtitle"), b.text)
        elif b.kind == "quote":
            _docx_runs(_styled(doc, "Quote"), b.text)
        elif b.kind == "pull":
            _docx_runs(_styled(doc, "Intense Quote"), b.text)
        elif b.kind == "break":
            doc.add_paragraph("* * *").alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif _is_list(b):
            _docx_runs(_styled(doc, "List Number" if b.ordered else "List Bullet"), b.text)
        else:
            _docx_runs(doc.add_paragraph(), b.text)
    doc.save(path)


def export(project: Any, manuscript: Any, path: str, fmt: str, scope: Optional[str] = None,
           chapter: Any = None, sources: Optional[Dict[str, Dict[str, str]]] = None) -> bool:
    """Write the article to ``path`` as ``fmt`` ("md", "html", "docx").
    False when there is nothing to write."""
    fmt = (fmt or "").lower()
    if fmt not in FORMATS:
        return False
    art = build(project, manuscript, scope, chapter, sources)
    if not art.parts:
        return False
    if fmt == "docx":
        write_docx(art, path)
    else:
        text = to_markdown(art) if fmt == "md" else to_html(art)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    return True
