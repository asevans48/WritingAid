"""Finding by meaning, the writer's choice (piece X.7):
``src/ai/retrieval/meaning.py`` and Settings' row (``src/ui/meaning_row.py``).

With a fake embedder (a fixed, deterministic function), never a model:
Off is exactly X.6's search and fetches, loads and writes nothing; an
unchanged item is embedded once across two runs, a changed one again; an
embedder failing mid-way leaves a working word search and a store that
reads; private text never reaches the embedder; fusion on hand-worked
ranks; the store is in the scratch folder, never in a project; with the
setting Off nothing heavy is imported. Invented text only.
"""

from __future__ import annotations

import http.server
import json
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pytest

from src.ai.retrieval import meaning, rank
from src.ai.retrieval.query import Query
from src.ai.semantic_search import DocumentChunk, SemanticSearchEngine

ROOT = Path(__file__).resolve().parents[1]

#: The words each place of the fake's vector stands for (a fixed "meaning").
CONCEPTS = [("river", "ford", "crossing", "water"), ("treaty", "agree", "pact", "oath", "swear", "swore"),
            ("bell", "toll", "chime"), ("salt", "brine"), ("guild", "oarmasters", "rowers")]


class Fake(meaning.Embedder):
    """Each text as its concepts present, plus one place for everything
    else; records every text it is given."""

    def __init__(self, name="fake-embedder", fail_on_call=0, gate=None):
        self.name = name
        self.seen = []
        self.calls = 0
        self.fail_on_call = fail_on_call
        self.gate = gate

    def embed(self, texts, query=False):
        self.calls += 1
        if self.gate is not None:
            self.gate.wait(10)
        if self.fail_on_call and self.calls >= self.fail_on_call:
            raise ConnectionError("the stand-in did not answer")
        self.seen.extend(texts)
        out = np.zeros((len(texts), len(CONCEPTS) + 1), dtype=np.float32)
        for i, t in enumerate(texts):
            low = t.lower()
            for j, words in enumerate(CONCEPTS):
                out[i, j] = sum(low.count(w) for w in words)
            out[i, -1] = 0.1
        return out


ITEMS = [("place", "ford", "The Ford", "Where the road meets the water and carts wade across."),
         ("historical_event", "pact", "The Accord of Stones", "Both houses swore an oath at the crossing."),
         ("place", "harbour", "Greywater", "A harbour of lanterns and salt."),
         ("faction", "oar", "The Oar Guild", "The rowers who own the river boats."),
         ("myth", "bell", "The Drowned Bell", "A bell that tolls under the sea.")]

KINDS = ["place", "historical_event", "faction", "myth", "character"]


def _rag(items=ITEMS, project=None):
    """The project's index (``EnhancedRAGSystem``) holding ``items`` only."""
    from src.ai.enhanced_rag import EnhancedRAGSystem
    rag = EnhancedRAGSystem(project=project)
    for kind, sid, name, text in items:
        rag.search_engine.index_document(DocumentChunk(
            id=f"{kind}_{sid}", content=text, source_type=kind, source_name=name,
            source_id=sid, metadata={}))
    rag._indexed = True
    return rag


def _project(tmp_path, name="Invented.writerproj"):
    return NS(project_path=str(tmp_path / "proj" / name))


def _choose(fake):
    meaning.use(fake)


# ── fusion, by hand ───────────────────────────────────────────────────

def test_fusion_on_hand_worked_ranks():
    # words a, b, c; meaning c, a, d; k = 60:
    # a: 1/61 + 1/62 = 0.032522   b: 1/62 = 0.016129
    # c: 1/63 + 1/61 = 0.032266   d: 1/63 = 0.015873
    got = meaning.fuse(["a", "b", "c"], ["c", "a", "d"])
    assert [g[0] for g in got] == ["a", "c", "b", "d"]
    assert [round(g[1], 6) for g in got] == [0.032522, 0.032266, 0.016129, 0.015873]
    assert [(g[2], g[3]) for g in got] == [(1, 2), (3, 1), (2, 0), (0, 3)]


def test_a_tie_keeps_the_word_order():
    # a: 1/61 + 1/62; b: 1/62 + 1/61: equal, so the words' first stays first
    assert [g[0] for g in meaning.fuse(["a", "b"], ["b", "a"])] == ["a", "b"]


def test_nearest_is_one_product_best_first():
    idx = meaning.MeaningIndex(model="m", pkey="")
    idx.cids = ["x", "y", "z"]
    idx.matrix = meaning._unit([[1, 0], [0.6, 0.8], [0, 1]])
    got = meaning.nearest(idx, meaning._unit([0, 1])[0], k=2)
    assert [c for c, _s in got] == ["z", "y"]
    assert got[0][1] == pytest.approx(1.0) and got[1][1] == pytest.approx(0.8)
    assert meaning.nearest(idx, meaning._unit([0, 1])[0], k=5, allow=lambda c: c != "z")[0][0] == "y"


# ── Off ───────────────────────────────────────────────────────────────

def test_off_until_chosen_and_nothing_is_built(tmp_path, monkeypatch):
    assert not meaning.on() and meaning.current() is None
    built = []
    monkeypatch.setattr(meaning, "embedder_for", lambda spec: built.append(spec))
    rag = _rag(project=_project(tmp_path))
    from src.ai.retrieval import gather
    order, parts = gather._pool(rag, Query(text="river crossing"), ["place"], "chat")
    assert built == [] and not hasattr(rag, "_x7_meaning")
    assert not (tmp_path / "meaning").exists()
    for p in parts.values():
        assert not set(p) & set(meaning.PART_KEYS)


@pytest.fixture(scope="module")
def bench(tmp_path_factory):
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])     # noqa: F841
    from tests.fits.env import isolated
    from tests.retrieval import runners
    folder = tmp_path_factory.mktemp("meaning")
    with isolated(folder / "settings"):
        b = runners.Bench(folder / "bench")
        with b.library_on():
            yield b


def _searches(bench):
    from src.ai import retrieval
    from tests.retrieval.cases import CASES
    rag = bench.rag_window
    for c in CASES:
        if c.task in ("chat", "lookup") and c.query:
            yield c.name, lambda c=c: retrieval.find(
                bench.big.project, c.task, retrieval.build(c.task, message=c.query,
                                                           project=bench.big.project, rag=rag),
                rag=rag)


def test_off_the_search_is_exactly_x6s(bench, monkeypatch, tmp_path):
    """With the setting Off, every chat and search-tool case gives what X.6's
    search gives with the meaning step taken out altogether."""
    from src.ai.retrieval import gather
    real = gather._by_meaning
    for name, run in _searches(bench):
        monkeypatch.setattr(gather, "_by_meaning", lambda rag, q, kinds, order, parts: order)
        before = run()
        monkeypatch.setattr(gather, "_by_meaning", real)
        after = run()
        assert [(i.id, i.text, i.score, i.parts) for i in after.items] == \
            [(i.id, i.text, i.score, i.parts) for i in before.items], name
    assert not hasattr(bench.rag_window, "_x7_meaning")
    assert not (tmp_path / "meaning").exists()


def test_with_a_model_the_order_is_fused_and_the_parts_kept(bench, tmp_path):
    from src.ai import retrieval
    fake = Fake()
    _choose(fake)
    meaning.SYNC = True
    try:
        rag = bench.rag_window
        f = retrieval.find(bench.big.project, "chat",
                           retrieval.build("chat", message="What did they agree at the river?",
                                           project=bench.big.project, rag=rag), rag=rag)
    finally:
        meaning.SYNC = False
    assert f.items
    for it in f.items:
        assert {"words", "score", *rank.PART_KEYS, *meaning.PART_KEYS} <= set(it.parts)
        assert it.parts["fused"] > 0
    assert any(it.parts["meaning_rank"] for it in f.items)
    # the vectors are kept in the scratch store, never beside the project
    assert list((tmp_path / "meaning").rglob("*.npz"))
    project_dir = Path(bench.big.project.project_path).parent
    assert not [p for p in project_dir.rglob("*.npz")]


# ── the store ─────────────────────────────────────────────────────────

def test_an_unchanged_item_is_embedded_once_across_two_runs_a_changed_one_again(tmp_path):
    project = _project(tmp_path)
    first = Fake()
    assert meaning.build(_rag(project=project), project, first)
    assert len(first.seen) == len(ITEMS)
    meaning._reset_for_tests()                     # as if the app had closed

    second = Fake()
    assert meaning.build(_rag(project=project), project, second)
    assert second.seen == []                       # every vector read from the store

    changed = list(ITEMS)
    changed[2] = ("place", "harbour", "Greywater", "A harbour of lanterns, salt and brine.")
    third = Fake()
    assert meaning.build(_rag(changed, project=project), project, third)
    assert len(third.seen) == 1 and "brine" in third.seen[0]


def test_the_store_is_in_the_scratch_folder_never_in_a_project(tmp_path):
    project = _project(tmp_path)
    (tmp_path / "proj").mkdir()
    assert meaning.build(_rag(project=project), project, Fake())
    files = list((tmp_path / "meaning").rglob("*"))
    assert [f for f in files if f.suffix == ".npz"]
    assert list((tmp_path / "proj").iterdir()) == []
    assert meaning.store_root() == tmp_path / "meaning"
    # nothing in a file name says which project or model it is
    for f in files:
        assert "Invented" not in str(f) and "fake" not in f.name


def test_a_project_not_yet_saved_keeps_its_vectors_in_memory_only(tmp_path):
    assert meaning.build(_rag(project=NS(project_path="")), NS(project_path=""), Fake())
    assert not (tmp_path / "meaning").exists()


def test_the_embedder_failing_midway_leaves_words_and_a_store_that_reads(tmp_path, monkeypatch):
    monkeypatch.setattr(meaning, "BATCH", 2)
    project = _project(tmp_path)
    told = []
    meaning.set_notifier(told.append)
    try:
        fake = Fake(fail_on_call=2)                # the second batch does not answer
        _choose(fake)
        rag = _rag(project=project)
        assert not meaning.build(rag, project, fake)
        kept = meaning.load_store(fake.name, meaning.project_key(project))
        assert len(kept) == 2                      # the first batch, whole
        assert not list((tmp_path / "meaning").rglob("*.tmp*"))
        # the search goes on by words, and it is said once
        from src.ai.retrieval import gather
        meaning.SYNC = True
        for _ in range(3):
            order, parts = gather._pool(rag, Query(text="river crossing"), KINDS, "chat")
            assert order and all("fused" not in p for p in parts.values())
        assert len(told) == 1
    finally:
        meaning.SYNC = False
        meaning.set_notifier(None)


def test_an_unreadable_store_is_set_aside_not_emptied(tmp_path):
    project = _project(tmp_path)
    fake = Fake()
    path = meaning.store_path(fake.name, meaning.project_key(project))
    path.parent.mkdir(parents=True)
    path.write_bytes(b"not vectors")
    assert meaning.load_store(fake.name, meaning.project_key(project)) == {}
    assert [p for p in path.parent.iterdir() if ".unreadable-" in p.name]


def test_forget_deletes_a_models_vectors_or_one_projects_entry(tmp_path):
    a, b = _project(tmp_path, "A.writerproj"), _project(tmp_path, "B.writerproj")
    fake = Fake()
    meaning.build(_rag(project=a), a, fake)
    meaning.build(_rag(project=b), b, fake)
    assert meaning.forget(model=fake.name, project=a)
    assert not meaning.store_path(fake.name, meaning.project_key(a)).exists()
    assert meaning.store_path(fake.name, meaning.project_key(b)).exists()
    assert meaning.forget(model=fake.name)
    assert not meaning.model_dir(fake.name).exists()


# ── private details ───────────────────────────────────────────────────

def test_private_text_never_reaches_the_embedder(tmp_path, monkeypatch):
    from src.ai import privacy
    monkeypatch.setattr(privacy, "terms", lambda project: ["Mirela Voss"])
    items = ITEMS + [("character", "src", "The Source", "Met Mirela Voss by the ford at night.")]
    project = _project(tmp_path)
    fake = Fake()
    _choose(fake)
    meaning.SYNC = True
    try:
        rag = _rag(items, project=project)
        meaning.join(rag, "What did Mirela Voss see at the ford?", None, [], {})
    finally:
        meaning.SYNC = False
    assert fake.seen and not any("mirela" in t.lower() or "voss" in t.lower() for t in fake.seen)


# ── the background ────────────────────────────────────────────────────

def test_embedded_in_the_background_and_words_alone_until_it_is_done(tmp_path):
    from src.ai.retrieval import gather
    gate = threading.Event()
    fake = Fake(gate=gate)
    _choose(fake)
    project = _project(tmp_path)
    rag = _rag(project=project)
    q = Query(text="the treaty")
    words, _p = gather._pool(rag, q, KINDS, "chat")          # starts the background run
    assert getattr(rag, "_x7_meaning").thread is not None
    assert getattr(rag, "_x7_meaning").thread is not threading.current_thread()
    again, parts = gather._pool(rag, q, KINDS, "chat")
    assert [r.source_id for r in again] == [r.source_id for r in words]
    assert all("fused" not in p for p in parts.values())
    gate.set()
    assert meaning.wait(rag, 10)
    fused, parts = gather._pool(rag, Query(text="what did they swear"), KINDS, "chat")
    # "swear" shares no word with the pact's... but its meaning (oath) does
    assert any(r.source_id == "pact" for r in fused)


def test_meaning_finds_what_shares_no_word(tmp_path):
    from src.ai.retrieval import gather
    rag = _rag(project=_project(tmp_path))
    q = Query(text="the oarmasters")                 # no item holds the word
    plain, _ = gather._pool(rag, q, ["faction", "place"], "chat")
    assert "oar" not in [r.source_id for r in plain]
    _choose(Fake())
    meaning.SYNC = True
    try:
        fused, parts = gather._pool(rag, q, ["faction", "place"], "chat")
    finally:
        meaning.SYNC = False
    assert [r.source_id for r in fused][0] == "oar"
    assert all(r.source_type in ("faction", "place") for r in fused)
    assert parts["faction:oar"]["meaning_rank"] == 1 and parts["faction:oar"]["bm25"] == 0.0


# ── the routes ────────────────────────────────────────────────────────

def test_no_online_provider_is_ever_an_embedder():
    assert meaning.embedder_for("cloud:claude") is None
    assert meaning.embedder_for("cloud:openai:text-embedding-3-small") is None
    assert meaning.embedder_for("") is None
    assert isinstance(meaning.embedder_for("server:http://127.0.0.1:9/v1|embed"),
                      meaning.ServerEmbedder)
    local = meaning.embedder_for("hf:invented/small-embedder")
    assert isinstance(local, meaning.LocalEmbedder) and local._model is None   # nothing loaded


def test_a_model_on_this_computer_is_one_already_there(tmp_path):
    hub = tmp_path / "hf_hub"
    emb = hub / "models--invented--mini-embed" / "snapshots" / "abc"
    emb.mkdir(parents=True)
    (emb / "modules.json").write_text("[]")
    chat = hub / "models--invented--chat-7b" / "snapshots" / "def"
    chat.mkdir(parents=True)
    (chat / "config.json").write_text("{}")
    assert meaning.local_models() == ["invented/mini-embed"]


class _Stand(http.server.BaseHTTPRequestHandler):
    asked = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        _Stand.asked.append((self.path, body))
        data = [{"index": i, "embedding": [1.0, float(len(t))]} for i, t in enumerate(body["input"])]
        out = json.dumps({"data": data}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def test_the_servers_route_asks_embeddings_one_batch_a_request():
    server = http.server.HTTPServer(("127.0.0.1", 0), _Stand)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/v1"
        e = meaning.embedder_for(f"server:{url}|invented-embed")
        vecs = meaning.embed(["one", "two", "three"], e, batch=2)
    finally:
        server.shutdown()
        server.server_close()
        t.join(5)
    assert vecs.shape == (3, 2)
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0)
    assert [p for p, _b in _Stand.asked] == ["/v1/embeddings", "/v1/embeddings"]
    assert _Stand.asked[0][1] == {"model": "invented-embed", "input": ["one", "two"]}


def test_nothing_heavy_is_imported_when_off(tmp_path):
    code = (
        "import sys\n"
        "from types import SimpleNamespace as NS\n"
        "from src.ai.semantic_search import DocumentChunk, SemanticSearchEngine\n"
        "from src.ai.retrieval import gather, meaning\n"
        "from src.ai.retrieval.query import Query\n"
        "from src.ai.enhanced_rag import EnhancedRAGSystem\n"
        "rag = EnhancedRAGSystem(project=None)\n"
        "rag.search_engine.index_document(DocumentChunk(id='place_a', content='a ford',"
        " source_type='place', source_name='Ford', source_id='a', metadata={}))\n"
        "rag._indexed = True\n"
        "gather._pool(rag, Query(text='ford'), ['place'], 'chat')\n"
        "assert not meaning.on()\n"
        "print(sorted(m for m in ('torch', 'transformers', 'mlx', 'mlx.core', 'sentence_transformers')"
        " if m in sys.modules))\n"
        "print(meaning.store_root().exists())\n")
    env = {"HOME": str(tmp_path), "PATH": "/usr/bin:/bin", "QT_QPA_PLATFORM": "offscreen",
           "WRITINGAID_NO_KEYCHAIN": "1"}
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True,
                         text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    lines = out.stdout.strip().splitlines()
    assert lines[-2] == "[]" and lines[-1] == "False"


# ── Settings ▸ Task Routing ───────────────────────────────────────────

class _Cfg(dict):
    def get(self, key, default=None):
        return dict.get(self, key, default)


_APP = []      #: the application kept for this file's widgets (tests may drop theirs)


def _form():
    from PyQt6.QtWidgets import QApplication, QFormLayout, QWidget
    _APP[:] = [QApplication.instance() or QApplication([])]
    w = QWidget()
    form = QFormLayout()
    w.setLayout(form)
    return w, form


def test_the_row_is_always_shown_and_off_until_chosen():
    """X.7b (the writer, 15 Dec): the row is always there, Off at the start,
    and Settings saved with nothing chosen writes nothing (it was hidden
    until the gate passed: X.7)."""
    w, form = _form()
    dialog = NS()
    from src.ui import meaning_row
    assert not meaning.GATE_PASSED          # measured 15 Dec: the gate failed (MEASURED)
    combo = meaning_row.add(dialog, form, _Cfg())
    assert combo is not None and form.rowCount() == 1
    assert combo.currentData() == ""
    updates = {}
    meaning_row.save(dialog, updates, _Cfg())
    assert updates == {}


def test_the_row_offers_off_this_computer_and_the_writers_server_only(monkeypatch, tmp_path):
    from src.ui import meaning_row
    from src.ai import server_profiles
    monkeypatch.setattr(meaning, "SHOW_ROW", True)
    monkeypatch.setattr(meaning, "local_models", lambda: ["invented/mini-embed"])
    snap = tmp_path / "hf_hub" / "models--invented--mini-embed" / "snapshots" / "abc"
    snap.mkdir(parents=True)                       # X.7b: offered only once its files say
    (snap / "modules.json").write_text("[]")       # the app's loader runs it right
    monkeypatch.setattr(server_profiles, "_all", lambda: {
        "http://10.0.0.9:4000/v1": {"route": "completions", "listed": ["embed-small"]}})
    monkeypatch.setattr(server_profiles, "models_of",
                        lambda url: ["embed-small", "an-invented-embedding-model-with-a-long-name"])
    w, form = _form()
    dialog = NS()
    combo = meaning_row.add(dialog, form, _Cfg())
    words = [combo.itemText(i) for i in range(combo.count())]
    values = [combo.itemData(i) for i in range(combo.count())]
    assert words[0] == "Off" and values[0] == ""
    assert "hf:invented/mini-embed" in values
    assert any(v.startswith("server:http://10.0.0.9:4000/v1") for v in values)
    assert not any(v.startswith("cloud:") for v in values)
    assert combo.toolTip().startswith("Search by meaning")
    assert form.rowCount() == 1
    combo.ensurePolished()
    assert combo.sizeHint().width() < 360          # fits beside its label at 1024 × 600


def test_the_setting_is_written_only_once_chosen_and_leaving_a_model_deletes_its_vectors(
        monkeypatch, tmp_path):
    from src.ui import meaning_row
    monkeypatch.setattr(meaning, "SHOW_ROW", True)
    monkeypatch.setattr(meaning, "local_models", lambda: ["invented/mini-embed"])
    w, form = _form()
    dialog = NS()
    meaning_row.add(dialog, form, _Cfg())
    updates = {}
    meaning_row.save(dialog, updates, _Cfg())
    assert updates == {}                                     # Off, never chosen: nothing

    project = _project(tmp_path)
    fake = Fake(name="hf:invented/mini-embed")
    meaning.build(_rag(project=project), project, fake)
    assert meaning.model_dir(fake.name).exists()
    cfg = _Cfg({meaning.SETTING: "hf:invented/mini-embed"})
    w2, form2 = _form()
    dialog2 = NS()
    combo = meaning_row.add(dialog2, form2, cfg)
    assert combo.currentData() == "hf:invented/mini-embed"
    combo.setCurrentIndex(0)                                 # back to Off
    updates = {}
    meaning_row.save(dialog2, updates, cfg)
    assert updates == {meaning.SETTING: ""}
    assert not meaning.model_dir(fake.name).exists()
