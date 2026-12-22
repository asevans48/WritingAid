"""The Tests tab's tests, in every tier (piece C.1; tests_tab.md T1 to T11).

``character_prompts`` holds the prompts, their parsers and the scan; this
module gathers the project's material for them, runs a test with a model or
without one, and keeps the model's readings.

* **The tier is found once, when a button is pressed** (T2): ``choice()``
  names the model the Character task would use (the session's choice from
  Change…, the Character setting, the General task's, the default model)
  **without building it**, so nothing loads a model to find out whether
  there is one. With no model the plain result is made at once.
* **One result, whoever made it** (T4): every test returns a result dict of
  the same shape (``kind``, ``by``: "scan", "you", "model" or "needs";
  ``model`` and its ``short`` name; ``items``; the passage's place and
  fingerprint), drawn by one card (``src/ui/tests_cards.py``). The ``kind``
  field is the test's key ("emotion", "personality", "voice", "test"; C.4 to
  C.10 add "who", "pov", "cold", "wants", "tone", "knows", "narration",
  "facts", "hook", "pace", "engage", "setups", "relation").
* **A model that fails** (won't load, no answer in time, unreadable) gives
  the plain result with one sentence why (T3): ``plain_for`` with
  ``notice``.
* **Stored** (``KEY`` in ``<project>.readiness.json``): a model's reading
  only, by chapter id, newest first, the last of each kind per model, at
  most ``MAX_PER_CHAPTER``; nothing until the first run with a model. Scans
  and "needs a model" cards are never stored (T9). Kept test lines go only
  into the character's notes (``keep_lines``).
* **Nothing private, nothing real** (F.7, F.9): a true story has no
  character tests (``offered``); a card never carries a character's secret.
  A test that reads the page, not a person (``PASSAGE_KINDS``: C.6's Cold
  read, C.8's Tone, C.15's Hook and opening, C.16's Pacing and tension, C.17's
  Reader engagement, C.18's Setups and payoffs), is offered there too.

No Qt.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp

KEY = "tests"
MAX_PER_CHAPTER = 20
READING_LIMIT_S = 180          # a reading (T3: 3 minutes)
LINE_LIMIT_S = 60              # a line (T3: 1 minute)

EMOTION, PERSONALITY, VOICE, TEST, INTERVIEW = "emotion", "personality", "voice", "test", \
    "interview"
ARC = "arc"                    # C.3: the Critique's Emotion report (a chapter, by scene)
WHO = "who"                    # C.4: Who said it? (``who_said_it``)
POV = "pov"                    # C.5: Whose head? (``whose_head``)
COLD = "cold"                  # C.6: Cold read (``cold_read``)
WANTS = "wants"                # C.7: Wants and subtext (``wants_subtext``)
TONE = "tone"                  # C.8: Tone (``passage_tone``)
KNOWS = "knows"                # C.9: Who knows what (``who_knows``; the whole chapter)
ALOUD = "aloud"                # C.13: Say it aloud (``say_aloud``; no model, ever)
SENSES = "senses"              # C.11: Senses (``senses``; never stored)
FACTS = "facts"                # C.14: Check against the facts (``facts_check``)
NARRATION = "narration"        # C.12: Whose narration? (``whose_narration``)
HOOK = "hook"                  # C.15: Hook and opening (``hook_opening``; 👁 Reader ▾)
PACE = "pace"                  # C.16: Pacing and tension (``passage_pace``; 👁 Reader ▾)
ENGAGE = "engage"              # C.17: Reader engagement (``reader_engagement``; 👁 Reader ▾)
SETUPS = "setups"              # C.18: Setups and payoffs (``setups_payoffs``; 👁 Reader ▾)
OBJECTIONS = "objections"      # Z.7: A reader who disagrees (``objections``; 👁 Reader ▾, forms that argue)
RELATION = "relation"          # C.10: how two characters see each other (``relations``; a character's page)
TITLES = {EMOTION: "Emotion", PERSONALITY: "Personality", VOICE: "Lines out of voice",
          TEST: "Test an emotion", INTERVIEW: "Interview", ARC: "Emotion arc",
          WHO: "Who said it?", POV: "Whose head?", COLD: "Cold read",
          WANTS: "Wants and subtext", TONE: "Tone", KNOWS: "Who knows what",
          ALOUD: "Say it aloud", SENSES: "Senses", FACTS: "Check against the facts",
          NARRATION: "Whose narration?", HOOK: "Hook and opening",
          PACE: "Pacing and tension", ENGAGE: "Reader engagement",
          SETUPS: "Setups and payoffs", RELATION: "How they see each other",
          OBJECTIONS: "A reader who disagrees"}
# Tests that read the page, not a person: offered in a true story too
# (tests_tab.md, *Kinds*: 📄 Passage ▾; C.8's Tone reads the passage's mood).
PASSAGE_KINDS = frozenset({COLD, TONE, ALOUD, SENSES, HOOK, PACE, ENGAGE, SETUPS,
                           OBJECTIONS})    # Z.7: an argued piece is a true story's
# Tests that use no model in any tier (C.13: the checks for the ear): the
# tier is not even asked, and the card is the scan's.
NO_MODEL = frozenset({ALOUD})
# Tests whose results are never kept, a model's included (C.11: Senses).
NOT_STORED = frozenset({SENSES})
# Kinds kept with a chapter's readings that are not the Tests tab's own cards.
NOT_CARDS = frozenset({ARC, RELATION})   # C.10: drawn on the character's page
# Tests whose scan's or writer's score is kept on Keep the score (C.4, C.12).
KEEP_SCORE = frozenset({WHO, NARRATION})
SCAN, YOU, MODEL, NEEDS = "scan", "you", "model", "needs"
NOTES_BY = "notes"             # the writer's own material laid out (T1.2)

NEEDS_MODEL = "needs a model"
NO_CHARACTERS = ("No character with a page in Story ▸ Characters is named here, so there is "
                 "no one to read.")
TRUE_STORY = ("The character tests are hidden in a true story: nothing here speaks as or "
              "reads a real person.")
SCAN_LINE = "A scan: a model reads this better."


# ── The model: named without being built (T2) ──────────────────────────

_SESSION: Dict[str, Any] = {"spec": None}       # Change…'s choice, for this session only


def set_session(spec: Optional[str]) -> None:
    """Change…: the model for this session (None: back to the settings)."""
    _SESSION["spec"] = (spec or None)


def session_spec() -> Optional[str]:
    return _SESSION["spec"]


def short_name(model: str) -> str:
    """"Cydonia 24B" from ``mlx-community/Cydonia-24B-v3.1-4bit``; "Skyfall
    31B" from ``darthcrawl/skyfall-31b-v4.2-mlx-4bit``; other names as they
    are, trimmed."""
    name = (model or "").strip()
    if not name:
        return ""
    if " on " in name:                                  # a server: "model on host"
        name = name.split(" on ", 1)[0]
    base = name.rstrip("/").rsplit("/", 1)[-1]
    tokens = [t for t in re.split(r"[-_\s]+", base) if t]
    size = next((t for t in tokens if re.fullmatch(r"\d+(?:\.\d+)?[bB]", t)), "")
    if size and tokens and tokens[0] != size:
        first = tokens[0]
        first = first if any(ch.isupper() for ch in first) else first.capitalize()
        return f"{first} {size[:-1]}B"
    return base if len(base) <= 28 else base[:27] + "…"


class Choice:
    """The model a test would use, named but not built."""

    def __init__(self, name: str, spec: str = "", source: str = ""):
        self.name, self.spec, self.source = name, spec, source

    @property
    def short(self) -> str:
        return short_name(self.name)

    def __repr__(self) -> str:
        return f"Choice({self.name!r}, {self.spec!r}, {self.source!r})"


def _spec_name(spec: str) -> str:
    try:
        from src.config.creativeos_config import parse_task_model_spec
        s = parse_task_model_spec(spec or "")
    except Exception:
        return ""
    kind = s.get("kind", "")
    if kind in ("hf", "mlx", "local"):
        return s.get("model_id", "")
    if kind == "trained":
        return s.get("name", "")
    if kind == "cloud":
        return s.get("model") or _cloud_model(s.get("provider", ""))
    if kind == "server":
        from src.ai import task_server
        return task_server.describe(s)
    return ""


def _cloud_model(provider: str) -> str:
    try:
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if not cfg.get_api_key(provider):
            return ""
        return cfg.get_model(provider) or provider
    except Exception:
        return ""


def _settings_choice() -> Optional[Choice]:
    """What ``task_llm.build_task_llm_override("character")`` and its
    fallbacks would build, by name only; for a project kept on the writer's
    own machines, never an online model (L.6)."""
    from src.ai import own_machines
    return own_machines.keep_choice(_settings_choice_as_set())


def _settings_choice_as_set() -> Optional[Choice]:
    try:
        from src.config.creativeos_config import get_creativeos_config
        cfg = get_creativeos_config()
        for key, source in (("model_for_character", "Character"),
                            ("model_for_general", "General")):
            spec = (cfg.get(key, "") or "").strip()
            if spec:
                name = _spec_name(spec)
                if name:
                    return Choice(name, spec, source)
    except Exception:
        pass
    try:
        from src.config.ai_config import get_ai_config
        cfg = get_ai_config()
        if cfg.is_ai_disabled():
            return None
        s = cfg.get_settings()
    except Exception:
        return None
    local = s.get("local_model_id", "")
    if s.get("prefer_local_model", False) and s.get("enable_local_models", False) and local:
        return Choice(local, "", "default")
    provider = s.get("default_llm", "claude")
    name = _cloud_model(provider)
    return Choice(name, "", "default") if name else None


def choice() -> Optional[Choice]:
    """The model the tests use now, or None (the plain tier)."""
    spec = session_spec()
    if spec:
        name = _spec_name(spec)
        if name:
            from src.ai import own_machines
            return own_machines.keep_choice(Choice(name, spec, "session"))
    return _settings_choice()


def build_llm(chosen: Optional[Choice]) -> Any:
    """The model itself (on a worker thread: building an on-device model
    loads it, and waits for it if a script holds it; M.1)."""
    from src.ai import task_llm
    if chosen is None:
        return None
    if chosen.source == "second" and chosen.spec:    # L.4: that model, never a stand-in
        return task_llm.build_llm_from_spec(chosen.spec, fallback=lambda: None,
                                            task="character")
    if chosen.source == "session" and chosen.spec:
        return task_llm.build_llm_from_spec(chosen.spec)
    if chosen.source == "home":                       # L.6: the model at home, for a kept project
        from src.ai import own_machines
        return own_machines.home_model()
    return (task_llm.build_task_llm_override("character")
            or task_llm._default_chain("character")())


def failed_to_build() -> str:
    from src.ai import task_llm
    return task_llm.no_model_message().split("\n\n")[0]


def downloaded_models() -> List[Tuple[str, str]]:
    """[(display name, spec)] of the catalogue's on-device models already in
    this computer's model cache (nothing is downloaded or loaded)."""
    try:
        from src.ui.model_picker_widget import get_available_models
        from src.ai.mlx_utils import can_use_mlx
        from huggingface_hub import scan_cache_dir
        have = {repo.repo_id for repo in scan_cache_dir().repos}
    except Exception:
        return []
    kind = "mlx" if can_use_mlx() else "hf"
    return [(m.display_name, f"{kind}:{m.model_id}") for m in get_available_models()
            if m.model_id in have]


def task_servers() -> List[Tuple[str, str]]:
    """[(display, spec)] of the task servers set in Settings (V.6)."""
    try:
        from src.config.creativeos_config import TASK_MODEL_KEYS, get_creativeos_config, \
            parse_task_model_spec
        from src.ai import task_server
        cfg = get_creativeos_config()
        out, seen = [], set()
        for key in TASK_MODEL_KEYS:
            spec = (cfg.get(key, "") or "").strip()
            if spec.startswith("server:") and spec not in seen:
                seen.add(spec)
                out.append((task_server.describe(parse_task_model_spec(spec)), spec))
        return out
    except Exception:
        return []


def use_for_character(spec: str) -> bool:
    """"Use for Character tasks": the session's model into the Character
    setting (``model_for_character``), never anything else."""
    if not spec:
        return False
    try:
        from src.config.creativeos_config import get_creativeos_config
        get_creativeos_config().set("model_for_character", spec)
        return True
    except Exception as e:
        print(f"[tests] the Character model was not saved: {e}")
        return False


def let_go_of_other_model() -> None:
    """Changing the model: the on-device one this process holds is let go
    first when it is idle (one model at a time, M.1; the next use loads the
    new one). Nothing happens if no on-device model was ever loaded."""
    import sys
    mlx = sys.modules.get("src.ai.mlx_utils")
    if mlx is None:
        return
    try:
        mlx._release_if_idle(True)
    except Exception as e:
        print(f"[tests] {e}")


# ── The project's material ─────────────────────────────────────────────

def offered(project: Any) -> bool:
    """The character tests are offered: not in a true story (F.9)."""
    try:
        from src.models import project_kind as pk
        return not pk.true_story(project)
    except Exception:
        return True


def characters(project: Any) -> List[Any]:
    return [c for c in (getattr(project, "characters", None) or []) if getattr(c, "name", "")]


def in_passage(project: Any, text: str) -> List[Any]:
    """The carded characters named or speaking in ``text``, in order."""
    return cp.named_in(text, characters(project))


def _texts(project: Any):
    try:
        from src.ai.character_analysis import _texts as texts
        return texts(project)
    except Exception:
        return []


def their_lines(project: Any, name: str, exclude: str = "", n: int = cp.LINES_FULL) -> List[str]:
    """Up to ``n`` of the character's spoken lines from the open project,
    spread across the chapters, never from ``exclude`` (the passage)."""
    try:
        from src.ai.character_analysis import _scan
    except Exception:
        return []
    names = tuple(c.name for c in characters(project))
    found: List[str] = []
    for _scope, _book, chapters in _texts(project):
        for _ch, text in chapters:
            if not text.strip():
                continue
            for line in _scan(text, {}, names)["lines"].get(name, []):
                if exclude and line in exclude:
                    continue
                found.append(line)
    return cp.spread(found, n)


def profiles(project: Any) -> Dict[str, Any]:
    try:
        from src.ai import dialogue_craft as dc
        return dc.speech_profiles(project, texts=[t for _s, _b, chs in _texts(project)
                                                  for _c, t in chs])
    except Exception:
        return {}


def voice_reading(profile: Any) -> str:
    """"How they sound" (the app's reading): their measured habits."""
    if profile is None or not getattr(profile, "measured", False):
        return ""
    try:
        from src.ai.character_analysis import _habits
        return _habits(profile) + "."
    except Exception:
        return ""


def known(project: Any, chapter: Any, names: Sequence[str]) -> str:
    """Facts from chapters before this one about these characters (the
    style sheet's, ``story_ledger``), or "(nothing recorded)"."""
    if project is None or chapter is None:
        return "(nothing recorded)"
    try:
        from src.ai import story_ledger
        scope, _ch = project.find_chapter_with_scope(chapter.id)
        facts = story_ledger.for_project(project, scope).before(chapter)
        return cp.known_lines(facts, names)
    except Exception:
        return "(nothing recorded)"


def is_compact(llm: Any) -> bool:
    from src.ai.chapter_analysis_agent import is_local_llm
    return bool(is_local_llm(llm))


# ── Results ────────────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def result(kind: str, by: str, passage: Optional[cp.Passage], chapter: Any = None,
           model: str = "", items: Any = None, **more: Any) -> Dict[str, Any]:
    """One result, the same shape whoever made it (T4)."""
    out = {"kind": kind, "by": by, "model": model, "short": short_name(model),
           "chapter_id": getattr(chapter, "id", "") or "",
           "title": getattr(chapter, "title", "") or (passage.title if passage else ""),
           "what": passage.what() if passage else "",
           "start": passage.start if passage else -1, "end": passage.end if passage else -1,
           "fingerprint": cp.fingerprint(passage.text) if passage else "",
           "at_cursor": bool(passage.at_cursor) if passage else False,
           "date": _now(), "items": items if items is not None else [],
           "dropped": 0, "not_read": [], "notice": ""}
    if by == MODEL:                                  # L.7: how the words were read
        from src.ai import context_budget
        read = context_budget.take_note().get("read")
        if read:
            out["read"] = read
    out.update(more)
    return out


def heading(res: Dict[str, Any]) -> str:
    """"Emotion · 3 paragraphs from “The Pier” · Cydonia 24B"."""
    bits = [res.get("test_title") or                 # C.16: "Pacing" for an article
            TITLES.get(res.get("kind", ""), res.get("kind", "").capitalize())]
    what = res.get("what") or ""
    if what:
        title = res.get("title") or ""
        bits.append(f"{what} from “{title}”" if title else what)
    elif res.get("about"):
        bits.append(res["about"])
    by = res.get("by")
    if by == SCAN:
        bits.append("Scan")
    elif by == YOU:
        bits.append("You")
    elif by == NOTES_BY:
        bits.append("Your notes")
    elif by == MODEL:
        bits.append(res.get("short") or res.get("model") or "the model")
    else:
        bits.append(NEEDS_MODEL.capitalize())
    if res.get("read"):                              # L.7: "read the first 1,500 and last…"
        bits.append(res["read"])
    return " · ".join(bits)


def _shift(item: Dict[str, Any], start: int) -> Dict[str, Any]:
    """Offsets in the passage → offsets in the chapter."""
    for a, b in (("start", "end"), ("held_start", "held_end")):
        if item.get(a, -1) is not None and item.get(a, -1) >= 0:
            item[a] += start
            item[b] += start
    return item


# ── Without a model (T1) ───────────────────────────────────────────────

def plain_emotion(project: Any, passage: cp.Passage, chapter: Any = None,
                  notice: str = "") -> Dict[str, Any]:
    """The scan (named as one), or the writer's notes when the scan has
    not earned its place (T6)."""
    chars = in_passage(project, passage.text)
    if not chars:
        return result(EMOTION, SCAN, passage, chapter, notice=notice, empty=NO_CHARACTERS)
    if not cp.scan_meets():
        return plain_personality(project, passage, chapter, notice=notice, kind=EMOTION)
    readings = {r.name: r for r in cp.scan_emotion(passage.text, [c.name for c in chars])}
    items = []
    for c in chars:
        r = readings.get(c.name)
        item = {"name": c.name, "emotion": r.emotion if r else "", "words": r.words() if r else [],
                "told": bool(r and r.told), "marks": r.marks() if r else "",
                "quote": "", "start": -1, "end": -1}
        if r and r.emotion:
            hit = next((h for h in r.hits if h.emotion == r.emotion), None)
            if hit is not None:
                item.update(quote=passage.text[hit.start:hit.end], start=passage.start + hit.start,
                            end=passage.start + hit.end)
        items.append(item)
    return result(EMOTION, SCAN, passage, chapter, items=items, notice=notice,
                  figure=cp.scan_figure())


def plain_personality(project: Any, passage: cp.Passage, chapter: Any = None,
                      notice: str = "", kind: str = PERSONALITY) -> Dict[str, Any]:
    """Each carded character's notes and their lines' measures (P.8's)."""
    chars = in_passage(project, passage.text)
    if not chars:
        return result(kind, NOTES_BY, passage, chapter, notice=notice, empty=NO_CHARACTERS)
    profs = profiles(project)
    items = []
    for c in chars:
        p = profs.get(c.name)
        measures = ""
        if p is not None and p.lines:
            measures = f"{len(p.lines)} line{'s' if len(p.lines) != 1 else ''} in the book"
            reading = voice_reading(p)
            if reading:
                measures += f": {reading[:-1]}"
        items.append({"name": c.name, "notes": cp.card_text(c) or "(no notes yet)",
                      "measures": measures or "no lines of dialogue found for them yet"})
    return result(kind, NOTES_BY, passage, chapter, items=items, notice=notice)


def _speakers(project: Any, passage: cp.Passage) -> Dict[str, List[Tuple[str, int]]]:
    """Speaker → [(line, offset in the passage)] for the carded characters."""
    from src.ai.dialogue_speakers import attribute_lines
    names = [c.name for c in characters(project)]
    out: Dict[str, List[Tuple[str, int]]] = {}
    for line in attribute_lines(passage.text, names):
        if line.speaker and line.certainty in ("tag", "beat", "likely"):
            out.setdefault(line.speaker, []).append((line.quote, line.start + 1))
    return out


def plain_voice(project: Any, passage: cp.Passage, chapter: Any = None,
                notice: str = "") -> Dict[str, Any]:
    """The lines furthest from each speaker's usual measures, as a scan."""
    speakers = _speakers(project, passage)
    if not speakers:
        return result(VOICE, SCAN, passage, chapter, notice=notice,
                      empty="No carded character speaks here, so there are no lines to check.")
    profs = profiles(project)
    items = []
    for name, lines in speakers.items():
        p = profs.get(name)
        if p is None or not p.measured:
            items.append({"name": name, "out": [], "note": "too few of their lines elsewhere to "
                          "compare (5 are needed)"})
            continue
        found = cp.voice_outliers([l for l, _o in lines], p, profs)
        out = []
        for line, why in found:
            at = next((o for l, o in lines if l == line), -1)
            out.append({"line": line, "why": why, "like": "",
                        "start": passage.start + at if at >= 0 else -1,
                        "end": passage.start + at + len(line) if at >= 0 else -1})
        items.append({"name": name, "out": out,
                      "note": "" if out else "every line is near their usual measures"})
    return result(VOICE, SCAN, passage, chapter, items=items, notice=notice,
                  figure="not yet measured on marked passages")


def needs_model(kind: str, project: Any, character: Any = None, chapter: Any = None,
                notice: str = "", about: str = "") -> Dict[str, Any]:
    """Test an emotion and the interview without a model: "needs a model",
    with the character's notes and six of their lines so the card helps."""
    items = []
    if character is not None:
        items.append({"name": character.name, "notes": cp.card_text(character) or "(no notes yet)",
                      "lines": their_lines(project, character.name, n=cp.LINES_COMPACT)})
    return result(kind, NEEDS, None, chapter, items=items, notice=notice, about=about)


def plain_for(kind: str, project: Any, passage: Optional[cp.Passage], chapter: Any = None,
              notice: str = "", character: Any = None, about: str = "",
              text: str = "") -> Dict[str, Any]:
    """The plain result of a test (T1). ``text``: the chapter as the editor
    has it now (C.4 reads the manuscript around the passage)."""
    if kind == WHO:
        from src.ai import who_said_it
        return who_said_it.plain_who(project, passage, chapter, notice, text=text)
    if kind == POV:
        from src.ai import whose_head
        return whose_head.plain_pov(project, passage, chapter, notice)
    if kind == COLD:
        from src.ai import cold_read
        return cold_read.plain_cold(project, passage, chapter, notice, text=text)
    if kind == WANTS:
        from src.ai import wants_subtext
        return wants_subtext.plain_wants(project, passage, chapter, notice)
    if kind == TONE:
        from src.ai import passage_tone
        return passage_tone.plain_tone(project, passage, chapter, notice)
    if kind == KNOWS:
        from src.ai import who_knows
        return who_knows.plain_knows(project, passage, chapter, notice, text=text)
    if kind == ALOUD:
        from src.ai import say_aloud
        return say_aloud.plain_aloud(project, passage, chapter, notice, text=text)
    if kind == SENSES:
        from src.ai import senses
        return senses.plain_senses(project, passage, chapter, notice)
    if kind == FACTS:
        from src.ai import facts_check
        return facts_check.plain_facts(project, passage, chapter, notice, text=text)
    if kind == NARRATION:
        from src.ai import whose_narration
        return whose_narration.plain_narration(project, passage, chapter, notice, text=text)
    if kind == HOOK:                                # C.15
        from src.ai import hook_opening
        return hook_opening.plain_hook(project, passage, chapter, notice, text=text)
    if kind == PACE:                                # C.16
        from src.ai import passage_pace
        return passage_pace.plain_pace(project, passage, chapter, notice, text=text)
    if kind == ENGAGE:                              # C.17
        from src.ai import reader_engagement
        return reader_engagement.plain_engage(project, passage, chapter, notice, text=text)
    if kind == SETUPS:                              # C.18
        from src.ai import setups_payoffs
        return setups_payoffs.plain_setups(project, passage, chapter, notice, text=text)
    if kind == OBJECTIONS:                          # Z.7
        from src.ai import objections
        return objections.plain(project, passage, chapter, notice, text=text)
    if kind == EMOTION:
        return plain_emotion(project, passage, chapter, notice)
    if kind == PERSONALITY:
        return plain_personality(project, passage, chapter, notice)
    if kind == VOICE:
        return plain_voice(project, passage, chapter, notice)
    return needs_model(kind, project, character, chapter, notice, about=about)


# ── With a model ───────────────────────────────────────────────────────

def _ask(llm: Any, kind: str, system: str, user: str) -> str:
    p = cp.PROMPTS[kind]
    from src.ai import context_budget as cb      # L.7: a passage too long for the model
    cb.take_note()
    user, read = cb.fit_numbered(llm, system, user, p.max_tokens)
    if read:
        cb.note_read(read)
    reply = llm.generate_text(prompt=user, system_prompt=system, max_tokens=p.max_tokens,
                              temperature=p.temperature, task_type=f"character_{kind}")
    return reply if isinstance(reply, str) else str(reply or "")


def model_name(llm: Any) -> str:
    from src.data import answer_scores
    return answer_scores.model_name(llm) or "the model"


def model_emotion(llm: Any, project: Any, passage: cp.Passage,
                  chapter: Any = None) -> Dict[str, Any]:
    """Prompt 1. Raises ``cp.Unreadable`` (and whatever the model raises)."""
    chars = in_passage(project, passage.text)
    if not chars:
        return plain_emotion(project, passage, chapter)
    compact = is_compact(llm)
    names = [c.name for c in chars][:cp.CARDS_COMPACT if compact else cp.CARDS_FULL]
    system, user = cp.emotion_prompt(cp.cards(chars, compact), known(project, chapter, names),
                                     passage.numbered(), compact=compact)
    got = cp.parse_emotion(_ask(llm, EMOTION, system, user), passage, names, compact)
    items = [_shift(dict(c), passage.start) for c in got["characters"]]
    return result(EMOTION, MODEL, passage, chapter, model=model_name(llm), items=items,
                  dropped=got["dropped"], not_read=got["not_read"], compact=compact)


def model_personality(llm: Any, project: Any, passage: cp.Passage,
                      chapter: Any = None) -> Dict[str, Any]:
    """Prompt 2."""
    chars = in_passage(project, passage.text)
    if not chars:
        return plain_personality(project, passage, chapter)
    compact = is_compact(llm)
    names = [c.name for c in chars][:cp.CARDS_COMPACT if compact else cp.CARDS_FULL]
    system, user = cp.personality_prompt(cp.cards(chars, compact), passage.numbered(), compact)
    got = cp.parse_personality(_ask(llm, PERSONALITY, system, user), passage, names, compact)
    items = []
    for c in got["characters"]:
        c = dict(c)
        c["traits"] = [_shift(dict(t), passage.start) for t in c["traits"]]
        if c.get("out"):
            c["out"] = _shift(dict(c["out"]), passage.start)
        items.append(c)
    return result(PERSONALITY, MODEL, passage, chapter, model=model_name(llm), items=items,
                  dropped=got["dropped"], not_read=got["not_read"], compact=compact)


def model_voice(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                task: Any = None) -> Dict[str, Any]:
    """Prompt 4, for each carded character who speaks here."""
    speakers = _speakers(project, passage)
    if not speakers:
        return plain_voice(project, passage, chapter)
    compact = is_compact(llm)
    items, dropped = [], 0
    for name, lines in speakers.items():
        if task is not None and getattr(task, "stopping", False):
            break
        usual = their_lines(project, name, exclude=passage.text,
                            n=cp.LINES_COMPACT if compact else cp.LINES_FULL)
        if len(usual) < 3:
            items.append({"name": name, "out": [], "note": "too few of their lines elsewhere "
                          "to compare"})
            continue
        to_check = [l for l, _o in lines]
        system, user = cp.voice_prompt(name, usual, to_check)
        got = cp.parse_voice(_ask(llm, VOICE, system, user), to_check, usual)
        dropped += got["dropped"]
        out = []
        for o in got["out"]:
            at = lines[o["number"] - 1][1]
            out.append({"line": o["line"], "why": o["why"], "like": o["like"],
                        "start": passage.start + at, "end": passage.start + at + len(o["line"])})
        items.append({"name": name, "out": out,
                      "note": "" if out else "every line sounds like them"})
    return result(VOICE, MODEL, passage, chapter, model=model_name(llm), items=items,
                  dropped=dropped, compact=compact)


def model_test(llm: Any, project: Any, character: Any, chapter: Any = None,
               emotion: str = "", situation: str = "") -> Dict[str, Any]:
    """Prompt 3: three lines in their voice (the model's, never the book's)."""
    compact = is_compact(llm)
    said = cp.situation_line(emotion, situation)
    from src.ai import prompt_mends as pm
    if pm.on("voice_tests"):                     # X.13b: on the voice block
        from src.ai import voice_block as vb
        scope, point = vb.point_of(project, chapter)
        block = vb.build(project, character, scope=scope, point=point, about=said,
                         compact=compact)
        system, user = vb.test_prompt(character, block, known(project, chapter,
                                                              [character.name]), said, compact)
    else:
        lines = their_lines(project, character.name,
                            n=cp.LINES_COMPACT if compact else cp.LINES_FULL)
        prof = profiles(project).get(character.name)
        system, user = cp.test_prompt(character.name, cp.card(character, compact), lines,
                                      voice_reading(prof),
                                      known(project, chapter, [character.name]), said, compact)
    got = cp.parse_test(_ask(llm, TEST, system, user))
    about = f"{character.name}: {cp.emotion_of(emotion) if emotion and not situation else 'a situation'}"
    return result(TEST, MODEL, None, chapter, model=model_name(llm),
                  items=[{"name": character.name, "situation": said, "lines": got["lines"],
                          "why": got["why"], "emotion": cp.emotion_of(emotion) if emotion else ""}],
                  about=about, compact=compact)


def model_who(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
              text: str = "") -> Dict[str, Any]:
    """Prompt 8 (C.4; ``who_said_it``)."""
    from src.ai import who_said_it
    return who_said_it.model_who(llm, project, passage, chapter, text=text)


def model_pov(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
              text: str = "") -> Dict[str, Any]:
    """Prompt 9 (C.5; ``whose_head``)."""
    from src.ai import whose_head
    return whose_head.model_pov(llm, project, passage, chapter, text=text)


def model_cold(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 10 (C.6; ``cold_read``): the passage and nothing else."""
    from src.ai import cold_read
    return cold_read.model_cold(llm, project, passage, chapter, text=text)


def model_wants(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                text: str = "") -> Dict[str, Any]:
    """Prompt 11 (C.7; ``wants_subtext``): what each speaker wants, says and
    leaves unsaid."""
    from src.ai import wants_subtext
    return wants_subtext.model_wants(llm, project, passage, chapter, text=text)


def model_tone(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 12 (C.8; ``passage_tone``): the passage's tone, blind to the
    planned one."""
    from src.ai import passage_tone
    return passage_tone.model_tone(llm, project, passage, chapter, text=text)


def model_knows(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                text: str = "") -> Dict[str, Any]:
    """Prompt 13 (C.9; ``who_knows``): what each character in the chapter
    knows, doesn't know and assumes."""
    from src.ai import who_knows
    return who_knows.model_knows(llm, project, passage, chapter, text=text)


def model_senses(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                 text: str = "") -> Dict[str, Any]:
    """Prompt 21 (C.11; ``senses``): the scan's sense words sorted into real
    senses and figures of speech."""
    from src.ai import senses
    return senses.model_senses(llm, project, passage, chapter, text=text)


def model_facts(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                text: str = "") -> Dict[str, Any]:
    """Prompt 16 (C.14; ``facts_check``): where the passage goes against the
    facts of the chapters before it and the character pages."""
    from src.ai import facts_check
    return facts_check.model_facts(llm, project, passage, chapter, text=text)


def model_narration(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                    text: str = "") -> Dict[str, Any]:
    """Prompt 15 (C.12; ``whose_narration``): whose telling each passage is."""
    from src.ai import whose_narration
    return whose_narration.model_narration(llm, project, passage, chapter, text=text)


def model_hook(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 17 (C.15; ``hook_opening``): what catches a reader in these
    lines, what they promise, the pull and where a reader waits."""
    from src.ai import hook_opening
    return hook_opening.model_hook(llm, project, passage, chapter, text=text)


def model_pace(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
               text: str = "") -> Dict[str, Any]:
    """Prompt 18 (C.16; ``passage_pace``): the tension paragraph by paragraph,
    with the pacing measures."""
    from src.ai import passage_pace
    return passage_pace.model_pace(llm, project, passage, chapter, text=text)


def model_engage(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                 text: str = "") -> Dict[str, Any]:
    """Prompt 19 (C.17; ``reader_engagement``): each paragraph held, drifted or
    skimmed, the best line, where the reader was lost, the pull."""
    from src.ai import reader_engagement
    return reader_engagement.model_engage(llm, project, passage, chapter, text=text)


def model_setups(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                 text: str = "") -> Dict[str, Any]:
    """Prompt 20 (C.18; ``setups_payoffs``): what the passage sets up and which
    earlier setups it pays off; the app then looks ahead."""
    from src.ai import setups_payoffs
    return setups_payoffs.model_setups(llm, project, passage, chapter, text=text)


def uses_model(kind: str, project: Any = None) -> bool:
    """Whether a test asks a model at all (T2 names one only then): never for
    ``NO_MODEL``; C.16's Pacing in an article (no tension reading)."""
    if kind in NO_MODEL:
        return False
    if kind == PACE:
        from src.ai import passage_pace
        return passage_pace.reads_tension(project)
    return True


def model_objections(llm: Any, project: Any, passage: Optional[cp.Passage], chapter: Any = None,
                     text: str = "") -> Dict[str, Any]:
    """Z.7 (``objections``): the strongest objections to an argued piece,
    each with whether it is answered and where."""
    from src.ai import objections
    return objections.model_objections(llm, project, passage, chapter, text=text)


RUNNERS: Dict[str, Callable[..., Dict[str, Any]]] = {
    EMOTION: model_emotion, PERSONALITY: model_personality, VOICE: model_voice,
    WHO: model_who, POV: model_pov, COLD: model_cold, WANTS: model_wants, TONE: model_tone,
    KNOWS: model_knows, SENSES: model_senses, FACTS: model_facts, NARRATION: model_narration,
    HOOK: model_hook, PACE: model_pace, ENGAGE: model_engage, SETUPS: model_setups,
    OBJECTIONS: model_objections}                  # Z.7


def why_failed(model: str, error: Any = None, timed_out: bool = False,
               unbuilt: bool = False) -> str:
    """T3's one sentence ("Cydonia 24B didn't answer in time: here is the scan")."""
    who = short_name(model) or "The model"
    if unbuilt:
        return f"{failed_to_build()} Here is what the app can show without it."
    if timed_out:
        return f"{who} didn't answer in time: here is what the app can show without it."
    if isinstance(error, cp.Unreadable):
        return f"{who}'s answer couldn't be read: here is what the app can show without it."
    text = str(error or "").strip().split("\n")[0][:140]
    return (f"{who} couldn't answer ({text}): here is what the app can show without it."
            if text else f"{who} couldn't answer: here is what the app can show without it.")


# ── Stored readings ────────────────────────────────────────────────────

def stored(project: Any, chapter_id: str) -> List[Dict[str, Any]]:
    """The chapter's kept readings, newest first ([] when none, or the file
    can't be read)."""
    if project is None or not chapter_id:
        return []
    try:
        from src.data.read_cache import own_copy
        from src.data import readiness_state as rs
        part = rs.view(project).get(KEY)
        got = part.get(chapter_id) if isinstance(part, dict) else None
        return [own_copy(r) for r in got if isinstance(r, dict)] if isinstance(got, list) else []
    except Exception:
        return []


def store(project: Any, res: Dict[str, Any], kept: bool = False) -> bool:
    """Keep a model's reading (never a scan's, T9): newest first, the last
    of each kind per model, at most ``MAX_PER_CHAPTER`` for the chapter.
    ``kept``: the writer pressed Keep the score (C.4), so a scan's or the
    writer's own score of Who said it? (or Whose narration?, C.12; ``KEEP_SCORE``)
    is kept too (the last of each)."""
    if project is None or not res.get("chapter_id") or res.get("kind") == TEST \
            or res.get("kind") in NOT_STORED:
        return False
    if res.get("by") != MODEL and not (kept and res.get("kind") in KEEP_SCORE
                                       and res.get("by") in (SCAN, YOU)):
        return False
    keep = {k: v for k, v in res.items() if k != "figure" and not k.startswith("_")}
    if kept:
        keep["kept"] = True
    cid = res["chapter_id"]
    try:
        from src.data import readiness_state as rs

        def change(data):
            part = data.get(KEY)
            if not isinstance(part, dict):
                part = data[KEY] = {}
            old = part.get(cid) if isinstance(part.get(cid), list) else []
            old = [r for r in old if isinstance(r, dict)]
            books = [r for r in old if r.get("book")     # L.5: the book's readings stay
                     or r.get("kind") == RELATION]         # C.10: so do a pair's
            old = [r for r in old if not r.get("book") and r.get("kind") != RELATION
                   and not (r.get("kind") == keep["kind"] and r.get("model") == keep["model"]
                            and r.get("by", MODEL) == keep.get("by", MODEL))]
            part[cid] = ([keep] + old)[:MAX_PER_CHAPTER] + books
        return bool(rs.update(project, change))
    except Exception as e:
        print(f"[tests] not kept: {e}")
        return False


def latest(project: Any, chapter_id: str, kind: str, text: str = "",
           start: int = -1, end: int = -1) -> Optional[Dict[str, Any]]:
    """The newest kept reading of ``kind`` for a chapter that is still
    current (``text``: the chapter as it is now) and, when ``start``/``end``
    are given, read the same words: the span it read covers them, or they
    cover at least half of it. None when there is none (C.3)."""
    for res in stored(project, chapter_id):
        if res.get("kind") != kind or res.get("by") != MODEL:
            continue
        if text and not is_current(res, text):
            continue
        if start >= 0 and end > start:
            a, b = res.get("start", -1), res.get("end", -1)
            if a is None or b is None or a < 0 or b <= a:
                continue
            covers = a <= start and b >= end
            inside = start <= a and b <= end and (b - a) * 2 >= (end - start)
            if not (covers or inside):
                continue
        return res
    return None


def is_current(res: Dict[str, Any], text: str) -> bool:
    """The words a result read are still where they were, unchanged."""
    a, b = res.get("start", -1), res.get("end", -1)
    if a is None or b is None or a < 0 or b < a:
        return True                              # it read no passage (a test of a voice)
    return cp.fingerprint((text or "")[a:b]) == res.get("fingerprint")


# ── Keep: the model's lines into the character's notes ─────────────────

def keep_lines(character: Any, res: Dict[str, Any]) -> str:
    """Add a test's three lines to the character's notes, marked as the
    model's. Returns what was added ("" when nothing was)."""
    items = res.get("items") or []
    if character is None or not items:
        return ""
    item = items[0]
    lines = item.get("lines") or []
    if not lines:
        return ""
    when = date.today().strftime("%d %b %Y").lstrip("0")
    what = item.get("emotion") or "a situation"
    head = (f"[{res.get('short') or res.get('model') or 'The model'}'s lines, not yours: "
            f"Test an emotion ({what}), {when}]")
    block = "\n".join([head] + [f"- {l}" for l in lines])
    notes = (getattr(character, "notes", "") or "").rstrip()
    character.notes = f"{notes}\n\n{block}" if notes else block
    try:
        character.updated_at = datetime.now()
    except Exception:
        pass
    return block


# ── Right · Not right (M.2, per model; scans under "scan") ─────────────

NOTES = {EMOTION: "emotion", PERSONALITY: "personality", VOICE: "voice", TEST: "test",
         ARC: "arc", WHO: "who", POV: "pov", COLD: "cold", WANTS: "wants", TONE: "tone",
         KNOWS: "knows", FACTS: "facts", NARRATION: "narration",
         HOOK: "opening",          # C.15: not F.6's "hook" (the Hook report's own notes)
         PACE: "pace",             # C.16
         ENGAGE: "engage",         # C.17
         SETUPS: "setups",         # C.18
         OBJECTIONS: "objections",  # Z.7: scored only (``model:``), a note until 4 in 5
         RELATION: "relation"}     # C.10


def check_for(res: Dict[str, Any], note: str = "") -> str:
    """The check a result's notes are counted under: ``model:<note>|<model>``,
    or ``model:<note>|scan`` for a scan's; C.13's findings under the ear
    check's own name (``note`` says which finding)."""
    from src.data import answer_scores
    if res.get("kind") == ALOUD:
        from src.ai import say_aloud
        return say_aloud.check_for(res, note)
    note = NOTES.get(res.get("kind", ""), res.get("kind", ""))
    who = "scan" if res.get("by") == SCAN else (res.get("model") or "")
    return answer_scores.model_check(note, who) if who else ""


def answer(project: Any, res: Dict[str, Any], right: bool, intended: bool = False,
           note: str = "") -> bool:
    """Right · Not right on a note; ``intended`` is C.5's **Meant** (the slip
    is there, and the writer meant it: counted as "intended", 4.3's own)."""
    from src.data import check_outcomes as co
    check = check_for(res, note)
    if not check or project is None:
        return False
    what = co.INTENDED if intended else (co.ACCEPTED if right else co.NOT_A_PROBLEM)
    return co.record(project, check, what)
