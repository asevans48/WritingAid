"""A.3 (2 Dec): web research from the chat. A public page or a search is
read, summarised, and what is useful is offered for World, Characters or
the Encyclopedia. A stand-in for the network: no test reaches it."""

import json
import os
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import web_research as wr
from src.ai import project_lookup as pl

PAGE = b"""<html><head><title>Lighthouse keepers - History</title>
<style>body{color:red}</style><script>var x = 1;</script></head>
<body><nav>Home | About</nav><h1>Lighthouse keepers</h1>
<p>Keepers trimmed the <b>wicks</b> every four hours &amp; logged the weather.</p>
<p>Many lived with their families on isolated rocks.</p>
<footer>Copyright</footer></body></html>"""


@pytest.fixture
def net(monkeypatch):
    asked = []

    def fetch(url):
        asked.append(url)
        if "api.php" in url:
            return url, "application/json", json.dumps({"query": {"search": [
                {"title": "Lighthouse keeper",
                 "snippet": "A <span>lighthouse keeper</span> tends the light"},
                {"title": "Eddystone Lighthouse", "snippet": "Off Plymouth"}]}}).encode()
        if url.endswith("/image.png"):
            return url, "image/png", b"\x89PNG"
        if url.endswith("/away"):
            return "http://192.168.1.20/inside", "text/html", b"<p>x</p>"
        return url, "text/html; charset=utf-8", PAGE
    wr.set_fetcher(fetch)
    wr.forget_pages()
    monkeypatch.setattr(wr, "_kept", lambda project: False)
    yield asked
    wr.set_fetcher(None)
    wr.forget_pages()


def test_a_page_is_read_as_text_without_scripts_or_menus(net):
    out = wr.handle_fetch_page({"url": "https://example.org/keepers"}, None)
    assert out.startswith("PAGE: Lighthouse keepers - History\nAddress: https://example.org/keepers")
    assert "trimmed the wicks every four hours & logged the weather." in out
    assert "var x" not in out and "color:red" not in out and "Home | About" not in out
    assert "Copyright" not in out and "(End of the page.)" in out
    wr.handle_fetch_page({"url": "https://example.org/keepers", "part": 1}, None)
    assert net == ["https://example.org/keepers"]                    # read once a run


def test_only_public_pages_of_text(net):
    for url, why in (("file:///etc/passwd", "only a public web address"),
                     ("http://localhost:8000/", "this computer or your own network"),
                     ("http://192.168.1.50/admin", "this computer or your own network"),
                     ("https://example.org/image.png", "not a page of text"),
                     ("https://example.org/away", "not public")):
        assert why in wr.handle_fetch_page({"url": url}, None), url
    assert "192.168.1.50" not in " ".join(net)                       # never asked


def test_a_search_gives_addresses_to_read(net):
    out = wr.handle_web_search({"query": "lighthouse keepers"}, None)
    assert out.startswith("WEB SEARCH (Wikipedia) for 'lighthouse keepers':")
    assert "https://en.wikipedia.org/wiki/Lighthouse_keeper" in out
    assert "<span>" not in out and "<fetch_page>" in out
    assert "srsearch=lighthouse+keepers" in net[0]


def test_a_project_kept_on_your_machines_gets_no_web(net, monkeypatch):
    monkeypatch.setattr(wr, "_kept", lambda project: True)
    assert "kept on your own machines" in wr.handle_fetch_page({"url": "https://example.org"}, None)
    assert "kept on your own machines" in wr.handle_web_search({"query": "x"}, None)
    assert "<fetch_page>" not in wr.prompt_block(None)
    assert net == []


def test_when_the_tools_go_and_their_rules():
    assert wr.wanted("Read https://example.org/keepers and tell me what fits")
    assert wr.wanted("Can you research Victorian lighthouse keepers?")
    assert wr.wanted("What was the real history of the Eddystone light?")
    assert not wr.wanted("Make this paragraph tighter")
    block = wr.prompt_block(NS())
    assert "SUMMARY" in block and "HOW TO USE IT" in block
    assert "never the writer's manuscript text" in block
    assert "<add_encyclopedia_entry>" in block and "add nothing until the writer asks" in block


def test_the_lookup_loop_runs_the_web_tags(net):
    calls = pl.extract_lookup_calls('<web_search>{"query": "keepers"}</web_search>\n'
                                    '<fetch_page>{"url": "https://example.org/k"}</fetch_page>')
    assert [c["tool"] for c in calls] == ["web_search", "fetch_page"]
    got = pl.dispatch_lookups(calls, None)
    assert got[0]["result"].startswith("WEB SEARCH") and got[1]["result"].startswith("PAGE:")
    assert pl.strip_lookup_calls('Here.<fetch_page>{"url": "https://e.org"}</fetch_page>') \
        .strip() == "Here."


def test_a_research_run_reads_then_summarises(net):
    class Fake:
        context_tokens = 32_000

        def __init__(self):
            self.replies = ['<fetch_page>{"url": "https://example.org/keepers"}</fetch_page>',
                            "SUMMARY — Keepers trimmed wicks (https://example.org/keepers).\n"
                            "HOW TO USE IT — Encyclopedia: an entry on keepers' duties."]
            self.prompts = []

        def generate_text(self, prompt="", **kw):
            self.prompts.append(prompt)
            return self.replies.pop(0)
    llm = Fake()
    reply, log = pl.run_with_lookups(llm, "Read https://example.org/keepers", "system", None)
    assert reply.startswith("SUMMARY") and "HOW TO USE IT" in reply
    assert "trimmed the wicks" in llm.prompts[1]


# ── Into the Encyclopedia, with Undo ─────────────────────────────────

def _project():
    from src.models.project import Manuscript, WriterProject
    return WriterProject(name="N", manuscript=Manuscript(title="N"))


def test_an_encyclopedia_entry_from_research_with_undo():
    from src.ai import chat_reach as cr
    p = _project()
    before = list(p.worldbuilding.custom_encyclopedia)
    ch = cr.add_encyclopedia_entry(p, {
        "title": "Lighthouse keepers", "category": "History",
        "summary": "Who kept the lights.", "description": "They trimmed wicks.",
        "tags": ["lighthouse", "Victorian"], "source": "https://example.org/keepers"})
    entry = p.worldbuilding.custom_encyclopedia[-1]
    assert entry["title"] == "Lighthouse keepers" and entry["tags"] == "lighthouse, Victorian"
    assert entry["source"] == "https://example.org/keepers"
    assert "Source: https://example.org/keepers" in entry["description"]
    assert all(isinstance(v, str) for v in entry.values())          # as the project stores them
    assert "added under History" in ch.note and ch.changed == "world"
    again = cr.add_encyclopedia_entry(p, {"title": "lighthouse keepers", "summary": "Newer."})
    assert len(p.worldbuilding.custom_encyclopedia) == len(before) + 1 and "updated" in again.note
    again.undo()
    ch.undo()
    assert p.worldbuilding.custom_encyclopedia == before
    assert "needs a title" in cr.add_encyclopedia_entry(p, {}).note
    from src.ai import chat_actions
    found, _clean = chat_actions.extract_actions(
        'Added.<add_encyclopedia_entry>{"title": "T"}</add_encyclopedia_entry>')
    assert found == [("add_encyclopedia_entry", {"title": "T"})]
