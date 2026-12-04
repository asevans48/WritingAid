"""Web research from the chat (piece A.3, 2 Dec).

The writer: "Can we add a tool that the chat can call to help with web
research. Users can provide public pages or request information which
would pull the page and build up the world, encyclopedia, characters or
other information. Once pulled, the AI should provide a summary and how
this tool can make use of the information".

Two tags, run as the chat's other lookups are (``project_lookup``):

* ``<fetch_page>{"url": "https://…", "part": 1}</fetch_page>``: a public
  page's title and text (scripts, styles and menus left out), in parts
  sized to the model's room (``manuscript_tools.part_chars``).
* ``<web_search>{"query": "…"}</web_search>``: Wikipedia's public search
  (no key, no account): the best matches with their address and a line
  each, to fetch next.

They only read. What the model then suggests adding to the project (a
place, a character, an Encyclopedia entry) goes through the chat's own
actions (``create_*``, ``update_element``, ``add_encyclopedia_entry``),
which the writer asks for and can undo.

**Kept to:**

* only ``http``/``https`` addresses on the public internet: never this
  computer or the home network (``own_machines.is_home_address``);
* a page of at most :data:`MAX_BYTES`, text or HTML only, :data:`TIMEOUT`
  seconds;
* a project kept on the writer's own machines (L.6) gets no web tools at
  all, and a call is refused with words;
* the request names the app generically, never the writer (no name, no
  address, no project in it).
"""

from __future__ import annotations

import html
import json
import re
import threading
import urllib.parse
from html.parser import HTMLParser
from typing import Any, Callable, Dict, List, Optional, Tuple

TAGS = ("fetch_page", "web_search")
MAX_BYTES = 2_000_000
TIMEOUT = 15
AGENT = "WritingAid/1.0 (research tool)"
SEARCH = "https://en.wikipedia.org/w/api.php"
RESULTS = 6

_local = threading.local()            # per chat run: pages already read
_fetcher: Optional[Callable[[str], Tuple[str, str, bytes]]] = None   # tests' stand-in


def set_fetcher(fn: Optional[Callable[[str], Tuple[str, str, bytes]]]) -> None:
    """Replace the network (tests): ``fn(url) -> (final url, content type,
    body)``; None puts the network back."""
    global _fetcher
    _fetcher = fn


def _get(url: str) -> Tuple[str, str, bytes]:
    if _fetcher is not None:
        return _fetcher(url)
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": AGENT,
                                               "Accept": "text/html,text/plain,application/json"})
    opener = urllib.request.build_opener(_CheckedRedirects())   # A.5: every hop checked first
    with opener.open(req, timeout=TIMEOUT) as r:                 # noqa: S310 (checked above)
        body = r.read(MAX_BYTES + 1)
        return r.geturl(), r.headers.get("Content-Type", ""), body


def _redirect_handler():
    import urllib.request

    class Checked(urllib.request.HTTPRedirectHandler):
        """A redirect is followed only to a public address (A.5): before,
        it was followed first and its end checked after."""
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            why = check_url(newurl)
            if why:
                raise ValueError(f"the page sent the request elsewhere: {why}")
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    return Checked


def _CheckedRedirects():                                           # noqa: N802
    return _redirect_handler()()


# ── Which addresses ──────────────────────────────────────────────────────

def check_url(url: str) -> str:
    """"" when ``url`` may be fetched, else why not."""
    url = (url or "").strip()
    parts = urllib.parse.urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return "only a public web address (http:// or https://) can be read"
    try:
        from src.ai.own_machines import is_home_address
        if is_home_address(url):
            return "that address is on this computer or your own network, not the public web"
    except Exception:
        pass
    return ""


def _kept(project: Any) -> bool:
    try:
        from src.ai import own_machines
        return own_machines.kept(project)
    except Exception:
        return False


KEPT_WORDS = ("Web research is off for this project: it is kept on your own machines "
              "(Prose Profile ▸ Keep this project on my own machines).")


# ── A page as text ───────────────────────────────────────────────────────

class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "footer", "header", "aside", "form", "svg",
            "button", "iframe"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section",
             "article", "blockquote", "dd", "dt", "pre", "table"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: List[str] = []
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in self.BLOCK:
            self.out.append("\n")
        if tag in ("h1", "h2", "h3") and not self._skip:
            self.out.append("## ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.out.append(data)


def page_text(body: bytes, content_type: str = "text/html") -> Tuple[str, str]:
    """(title, text) of a page: HTML without its scripts, styles and
    menus, or plain text as it is."""
    charset = "utf-8"
    m = re.search(r"charset=([\w-]+)", content_type or "", re.I)
    if m:
        charset = m.group(1)
    raw = body.decode(charset, errors="replace")
    if "html" not in (content_type or "").lower() and not re.search(r"<html|<body|<p\b", raw[:2000], re.I):
        return "", re.sub(r"\n{3,}", "\n\n", raw).strip()
    p = _Text()
    try:
        p.feed(raw)
    except Exception:
        pass
    text = "".join(p.out)
    lines = [" ".join(line.split()) for line in text.splitlines()]
    text = "\n".join(line for line in lines if line)
    text = re.sub(r"\n(## )?\n", "\n", text)
    return html.unescape(" ".join(p.title.split())), text.strip()


# ── The tools ────────────────────────────────────────────────────────────

def _pages() -> Dict[str, Tuple[str, str]]:
    if not hasattr(_local, "pages"):
        _local.pages = {}
    return _local.pages


def forget_pages() -> None:
    """A new chat run reads afresh."""
    _local.pages = {}


def handle_fetch_page(params: Dict[str, Any], project: Any,
                      rag_search: Optional[Callable] = None) -> str:
    if _kept(project):
        return f"(fetch_page: {KEPT_WORDS})"
    url = str(params.get("url") or params.get("address") or params.get("link") or "").strip()
    why = check_url(url)
    if why:
        return f"(fetch_page: {why}: {url or 'no address given'})"
    pages = _pages()
    if url not in pages:
        try:
            final, ctype, body = _get(url)
        except Exception as e:
            return f"(fetch_page: the page could not be read: {type(e).__name__}: {str(e)[:120]})"
        if check_url(final):
            return "(fetch_page: the page sent the request to an address that is not public)"
        if len(body) > MAX_BYTES:
            return f"(fetch_page: the page is larger than {MAX_BYTES // 1_000_000} MB)"
        if ctype and not re.search(r"text/|html|json|xml", ctype, re.I):
            return f"(fetch_page: not a page of text ({ctype.split(';')[0]}))"
        pages[url] = page_text(body, ctype or "text/html")
    title, text = pages[url]
    if not text:
        return f"(fetch_page: {url} has no readable text)"
    from src.ai.manuscript_tools import _parts, part_chars
    parts = _parts(text, part_chars())
    try:
        part = int(params.get("part") or 1)
    except (TypeError, ValueError):
        part = 1
    part = min(max(1, part), len(parts))
    head = (f"PAGE: {title or url}\nAddress: {url}\nPart {part} of {len(parts)} · "
            f"{len(text.split()):,} words in all")
    tail = (f'\n(Next: <fetch_page>{{"url": "{url}", "part": {part + 1}}}</fetch_page>)'
            if part < len(parts) else "\n(End of the page.)")
    return f"{head}\n{parts[part - 1]}{tail}"


def handle_web_search(params: Dict[str, Any], project: Any,
                      rag_search: Optional[Callable] = None) -> str:
    if _kept(project):
        return f"(web_search: {KEPT_WORDS})"
    query = str(params.get("query") or params.get("q") or "").strip()
    if not query:
        return "(web_search: missing 'query')"
    from src.ai import privacy                       # A.5: a private value never searched for
    if privacy.carries(query, privacy.terms(project)):
        return ("(web_search: not searched: the words hold something private to this project. "
                "Search with general words only.)")
    url = SEARCH + "?" + urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": query, "format": "json",
        "srlimit": RESULTS, "utf8": 1})
    try:
        _final, _ctype, body = _get(url)
        data = json.loads(body.decode("utf-8", errors="replace"))
        hits = data.get("query", {}).get("search", []) or []
    except Exception as e:
        return f"(web_search: the search did not answer: {type(e).__name__})"
    if not hits:
        return f"(web_search: nothing found for '{query}')"
    lines = [f"WEB SEARCH (Wikipedia) for '{query}':"]
    for h in hits[:RESULTS]:
        title = h.get("title", "")
        link = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
        snippet = html.unescape(re.sub(r"<[^>]+>", "", h.get("snippet", "")))
        lines.append(f"- {title}: {link}\n    {' '.join(snippet.split())}")
    lines.append('Read one with <fetch_page>{"url": "<address>"}</fetch_page>.')
    return "\n".join(lines)


HANDLERS = {"fetch_page": handle_fetch_page, "web_search": handle_web_search}


# ── When to offer it, and the rules ──────────────────────────────────────

URL = re.compile(r"https?://[^\s<>\"']+", re.I)
WANTS = re.compile(
    r"\b(research|look (?:it |this |that )?up|find out|search (?:the )?(?:web|online|internet)|"
    r"on the web|online|internet|wikipedia|web ?page|website|article about|real[- ]world|"
    r"history of|historical(?:ly)?|what (?:was|were|is|are) (?:the )?real|according to)\b",
    re.IGNORECASE)


def wanted(message: str) -> bool:
    """The message gives a page or asks for information from outside."""
    return bool(URL.search(message or "") or WANTS.search(message or ""))


def prompt_block(project: Any = None) -> str:
    """The tools and the rules (or why they are off)."""
    if _kept(project):
        return f"=== WEB RESEARCH ===\n{KEPT_WORDS} Say so if the writer asks for it."
    return """=== WEB RESEARCH TOOLS ===
<web_search>{"query": "Victorian lighthouse keepers"}</web_search>
  → Wikipedia's best matches, each with its address and a line. Then read the one you need.
<fetch_page>{"url": "https://…", "part": 1}</fetch_page>
  → A public page's text (a long page in parts; each part ends with the tag for the next).
  Read every address the writer gives you this way before you answer about it.

RULES FOR WEB RESEARCH
1. Put only general words in a search: never the writer's manuscript text, characters' private details, readers' names or anything marked private.
2. Read before you summarise. Never describe a page you did not fetch; if a page cannot be read, say so and give the address.
3. Your reply has two parts:
   SUMMARY — what the page(s) say that matters for this project, in a few short paragraphs, with the address of each source.
   HOW TO USE IT — where each piece belongs in this project: World (a place, faction, culture, myth, technology, historical event, flora or fauna), Characters (a new character, or details for an existing one), the Encyclopedia (a reference entry), the plot (an event or a tension), or the Prose Profile (period words, voice). One line each, naming the screen and what you would add.
4. Offer to add them; add nothing until the writer asks. Then use the project actions (<create_place>, <create_character>, <update_element>, <add_encyclopedia_entry> …), keeping the source's address in the entry, and keeping facts from the page separate from your own inventions.
5. Real-world facts are reference, not story canon: when they differ from the project's own material, the project wins; point out the difference.
6. Quote briefly; never copy a whole page into the project."""
