#!/usr/bin/env python3
"""S.10 to S.13: the prompts brought to the standard, measured with a group's
switch off ("before") and on ("after"), on invented and public text only.

    { tr -d '\\r\\n' < ~/.writingaid_box_auth; printf '\\n'; } | \\
        venv/bin/python scripts/measure_standard.py --box critic --key-stdin --parts tests

Parts (each a switch of ``src/ai/prompt_mends.py``; only the house rules
change for a Novel, so that is what is measured):

* ``critique`` (``rules_critique``): the Pacing, Voice, Plot and Character
  reports: quotations found in the text, less those that are not;
* ``analyze`` (``rules_analyze``): Writing hints and Prose profile fit, the
  same; Claims: the share of its picks that are marked, in percent;
* ``judges`` (``rules_judges``): the style flags' judge, the overly
  descriptive verdict and story check, as X.13 measured them;
* ``tests`` (``rules_tests``): twelve of the Tests tab's tests on their own
  marked passages (``score_character_tests.py``, ``score_emotion.py``);
* ``package`` (Z.19; ``rules_headlines``, ``rules_pitch``, ``rules_abstract``,
  one a case): Suggest headlines and Pitch on eight invented articles, the
  abstract on two invented papers (``run_headlines``, ``run_pitch``,
  ``run_abstract`` say what is counted); a private value planted in each
  project is counted wherever it is sent (``leaks``: none, off or on).
* S.23, a part a group of the last batch (``drafting``, ``chats``,
  ``readings``, ``people``, ``companion``, ``world``, ``rewording``,
  ``studio``; ``GROUPS``): each of the group's switches off then on, on the
  tasks it moves, by the sweep's own builders, sized for ``--case``;
  ``--switches`` names some of them (``run_group`` says what is counted).
  Since S.23b a single plain English word with a capital ("Fixes",
  "Repetitive": a label or a judgement) is not counted as a thing the
  replies state that is not in the material; names, figures, dates and
  quotations still are (``plain_word``). A Studio reply is read by the
  Studio's own parser (``studio_reading``).

The before and after of a case run one after the other, ``--repeats`` times
(3). The fall rule, case by case (X.13's): the noise is the widest gap among
the before runs; a fall is a mean after lower than the lowest before by more
than the noise. One request at a time; the settings are a throwaway folder;
written only to ``docs/publishing/tier_runs/``. Never beside the tests.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from typing import Any, Callable, Dict, List, Tuple

import measure_x13 as mx

ROOT, RUNS = mx.ROOT, mx.RUNS


def run_kept(llm, case, p) -> Dict[str, Any]:
    """An Analyze report: its quotations, as the Critique reports'."""
    from src.ai import analysis_reports as ar
    cls = {"hints": ar.HintsAnalyzer, "prose_fit": ar.ProseFitAnalyzer}[case["id"]]
    text = "\n\n".join(c.content for c in p.manuscript.chapters)
    an = cls(story_planning=p.story_planning, manuscript=p.manuscript, project=p)
    s = an.run(text, "The Saltmarsh Light", 0, None, "", "", None, llm)
    good, bad = mx.quotes_in(s.narrative or "", text)
    return {"score": good - bad, "quotes": good, "misquotes": bad,
            "reply": (s.narrative or s.summary or "")[:2500]}


def run_claims(llm, case, p) -> Dict[str, Any]:
    import score_claims
    m = score_claims.score_model(llm)
    picked = m["right"] + m["wrong"]
    return {"score": round(100 * m["right"] / picked, 1) if picked else 0.0, **m}


def run_report(llm, case, p) -> Dict[str, Any]:
    got = mx.run_report(llm, case, True, p)
    return {"score": got["score"], **got}


def run_judge(llm, case, p) -> Dict[str, Any]:
    return mx.run_judge(llm, case, True, p)


def run_story(llm, case, p) -> Dict[str, Any]:
    return mx.run_story(llm, case, True, p)


def run_overdesc(llm, case, p) -> Dict[str, Any]:
    rows = [mx.run_overdesc(llm, {"id": c["id"], **c}, True, p) for c in mx.overdesc_cases()]
    return {"score": sum(r["rules"] for r in rows), "wrong": sum(r["wrong"] for r in rows),
            "unreadable": sum(1 for r in rows if not r["format"])}


#: Each test's score from its own figures (the figures are kept whole).
SCORES: Dict[str, Callable[[Dict[str, Any]], float]] = {
    "emotion": lambda r: r["right"],
    "pov": lambda r: r["paras_right"] + r["found"] - r["false"],
    "cold": lambda r: r["found"] - r["false"],
    "wants": lambda r: r["right"],
    "tone": lambda r: r["right"] + r["turns_found"] - r["turns_false"],
    "knows": lambda r: r["knows_right"] + r["doesnt_right"] + r["found"] - r["false"],
    "senses": lambda r: r["right"] + r["figures_out"],
    "facts": lambda r: r["found"] - r["false"],
    "narration": lambda r: r["right"],
    "hook": lambda r: r["hook_right"],
    "engage": lambda r: r["drift_right"] + r["held_right"],
    "setups": lambda r: r["paid_right"] + r["setups_right"] - r["paid_false"],
}


def run_test(llm, case, p) -> Dict[str, Any]:
    import score_character_tests as sct
    import score_emotion
    name = case["id"]
    fn = score_emotion.score_model if name == "emotion" else getattr(sct, f"score_{name}_model")
    rows = fn(llm)
    rows = {k: v for k, v in rows.items() if not isinstance(v, (list, dict))}
    return {**rows, "score": SCORES[name](rows)}


def _cases(*ids: str) -> List[Dict[str, Any]]:
    return [{"id": i, "kind": i.upper()} for i in ids]


# ── Z.19: Suggest headlines, Pitch and the paper's abstract ───────────────
# Each switch (``rules_headlines``, ``rules_pitch``, ``rules_abstract``) on
# the app's own request, sent by the lines that send it (``article_drafts.
# suggest``, ``draft_pitch``, ``paper_package.draft``). Invented text only:
# eight of ``benchmark/nonfiction/reporting.json``'s articles (three news
# stories, two features, an explainer, two op-eds) and the two papers in
# ``benchmark/academic/sections.json`` (reservoirs: pieces 1, 3, 5, 7;
# night naps: 2, 4, 6, 8). Each project has a source off the record with a
# private value in its notes and its address: a request holding either is
# counted as a leak (there must be none, off or on).

ARTICLES = (0, 1, 2, 6, 7, 8, 10, 11)
PAPERS = (("Reservoir levels and council votes", (0, 2, 4, 6)),
          ("A nap on the night shift", (1, 3, 5, 7)))
PRIVATE_NOTE = "PRIVATE-Z19 met her at the ferry cafe"
PRIVATE_REACH = "555 0199"
_WORK: List[Any] = []


def _work_dir() -> Any:
    if not _WORK:
        import tempfile
        from pathlib import Path
        _WORK.append(Path(tempfile.mkdtemp(prefix="measure-package-")))
    return _WORK[0]


def _plant(p: Any) -> None:
    from src.data import sources_store
    sources_store.add(p, "Wren Hollis", notes=PRIVATE_NOTE, reach=PRIVATE_REACH,
                      on_record=False)


def article_project(n: int) -> Any:
    """One invented article (its text, its cards as the part's outline,
    its form), in a throwaway folder."""
    import measure_reporting_drafts as mrd
    from src.data import part_forms as pf
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, StoryEvent, WriterProject
    piece = json.loads((mx.BENCH / "nonfiction" / "reporting.json").read_text(
        encoding="utf-8"))["pieces"][n]
    cards = mrd.cards_of(piece["cards"])
    lede = " ".join(cards[0][1].split()[:9]).rstrip(".,")
    p = WriterProject(name=f"Article {n + 1}", manuscript=Manuscript(title=f"Article {n + 1}"))
    p.project_path = str(_work_dir() / f"article{n + 1}" / "article.writerproj")
    (_work_dir() / f"article{n + 1}").mkdir(exist_ok=True)
    ch = Chapter(id="c1", number=1, title=lede, folder_root=p.manuscript.folder_root)
    ch.content = piece["text"]
    ch.word_count = len(piece["text"].split())
    ch.planning.outline = piece["cards"]
    ch.planning.events = [StoryEvent(id=f"e{k}", text=t, description=body, order=k)
                          for k, (t, body) in enumerate(cards)]
    p.manuscript.chapters.append(ch)
    pk.set_kind(p, "journalism")
    pk.set_current(p)
    pf.set_form(p, "c1", piece["form"])
    _plant(p)
    return p


def paper_project(n: int) -> Any:
    """One invented paper: its four sections' notes as their text, each
    citation written as "(Author, year)"."""
    import measure_reporting_drafts as mrd
    from src.data import part_forms as pf
    from src.models import project_kind as pk
    from src.models.project import Chapter, Manuscript, WriterProject
    pieces = json.loads((mx.BENCH / "academic" / "sections.json").read_text(
        encoding="utf-8"))["pieces"]
    title, which = PAPERS[n]
    p = WriterProject(name=title, manuscript=Manuscript(title=title))
    d = _work_dir() / f"paper{n + 1}"
    d.mkdir(exist_ok=True)
    p.project_path = str(d / "paper.writerproj")
    for k, i in enumerate(which, 1):
        piece = pieces[i]
        text = "\n\n".join(body for _t, body in mrd.cards_of(piece["cards"]))
        for key, (family, _given, year, _title, _where) in piece["refs"].items():
            text = text.replace("{" + key + "}", f"({family}, {year})")
        p.manuscript.chapters.append(Chapter(id=f"c{k}", number=k, title=piece["title"],
                                             content=text))
    p.save_project(p.project_path)
    pk.set_kind(p, "academic")
    pk.set_current(p)
    for k, i in enumerate(which, 1):
        pf.set_form(p, f"c{k}", pieces[i]["form"])
    _plant(p)
    return p


class _Heard:
    """Every request ``submission_package.generate`` sends while in use."""

    def __enter__(self):
        from src.ai import submission_package as sp
        self.sp, self.real, self.sent = sp, sp.generate, []

        def generate(llm, prompt, max_tokens, system=""):
            reply = ""
            try:
                reply = self.real(llm, prompt, max_tokens, system=system)
                return reply
            finally:
                self.sent.append({"prompt": prompt, "system": system, "reply": reply})
        sp.generate = generate
        return self

    def __exit__(self, *exc):
        self.sp.generate = self.real
        return False

    def leaks(self) -> int:
        return sum(1 for s in self.sent for secret in (PRIVATE_NOTE, PRIVATE_REACH)
                   if secret in s["prompt"] or secret in (s["system"] or ""))

    def told(self) -> int:
        from src.ai import prompt_standard
        return sum(1 for s in self.sent if prompt_standard.HEAD in (s["system"] or ""))


def _forget() -> None:
    from src.data import safe_store
    from src.models import project_kind as pk
    pk.set_current(None)
    pk.forget()
    safe_store._reset_for_tests()


def run_headlines(llm, case, _p) -> Dict[str, Any]:
    """Of five asked for in each article: read and within the limit, less
    those that state something the article does not hold."""
    from src.ai import article_drafts as ad
    limit = ad.headline_limit()
    read = over = notin = 0
    replies = []
    with _Heard() as heard:
        for n in ARTICLES:
            _forget()
            p = article_project(n)
            try:
                got = ad.suggest(llm, p, "chapter:c1")["headlines"]
            except RuntimeError:
                got = []
            article = p.manuscript.chapters[0].content
            read += len(got)
            over += sum(1 for h in got if len(h) > limit)
            notin += sum(1 for h in got if ad.not_in_article(h, article))
            replies.append(got)
        _forget()
    return {"score": read - over - notin, "read": read, "over_limit": over,
            "not_in_article": notin, "asked": 5 * len(ARTICLES), "leaks": heard.leaks(),
            "told_rules": heard.told(), "headlines": replies}


def run_pitch(llm, case, _p) -> Dict[str, Any]:
    """Each article's pitch: 1 when its two lines are read, less what they
    state that the article and its notes do not hold."""
    from src.ai import article_drafts as ad
    from src.ai import media_package as mp
    read = notin = 0
    texts = []
    with _Heard() as heard:
        for n in ARTICLES:
            _forget()
            p = article_project(n)
            try:
                got = ad.draft_pitch(llm, p, "chapter:c1")
            except RuntimeError as e:
                texts.append(f"[not read: {e}]")
                continue
            read += 1
            part = mp.part(p, "chapter:c1")
            known = "\n".join(x for x in (ad._headline(part), ad._standfirst(p, "chapter:c1"),
                                          ad.nut_graf(part.chapter), part.text) if x)
            lines = [ln for ln in got["text"].split("\n\n")[1:3]]
            notin += len(ad.not_in_article("\n".join(lines), known))
            texts.append(got["text"])
        _forget()
    return {"score": read - notin, "read": read, "not_in_notes": notin,
            "articles": len(ARTICLES), "leaks": heard.leaks(), "told_rules": heard.told(),
            "pitches": texts}


def run_abstract(llm, case, _p) -> Dict[str, Any]:
    """Each paper's abstract: 1 when its length is inside the length line,
    less what it states that the paper does not hold."""
    from src.ai import media_package as mp
    from src.ai import paper_package as pp
    from src.data import submission_store as store
    inside = notin = 0
    words, texts = [], []
    with _Heard() as heard:
        for n in range(len(PAPERS)):
            _forget()
            p = paper_project(n)
            scope = store.scope_key(None)
            low, high = pp.limits(store.text(p, scope, pp.ABSTRACT))
            try:
                got = pp.draft(llm, pp.ABSTRACT, p, scope)
            except RuntimeError as e:
                texts.append(f"[not read: {e}]")
                words.append(0)
                continue
            body = got["text"].split("\n\n", 1)[-1]
            n_words = len(body.split())
            words.append(n_words)
            inside += int(low <= n_words <= high)
            notin += len(pp.not_in_paper(body, mp.part(p, scope).text))
            texts.append(body)
        _forget()
    return {"score": inside - notin, "inside": inside, "not_in_paper": notin,
            "papers": len(PAPERS), "words": words, "leaks": heard.leaks(),
            "told_rules": heard.told(), "abstracts": texts}


# ── S.23: the last batch, one part a group ─────────────────────────────
# Each group's tasks are sent by the sweep's own builders
# (``tests/fits/tasks.py``: the app's lines that send each request), on the
# sweep's invented project (``tests/fits/big_project.py``), with a recorder
# that sizes each request for the case given (``--case``) and sends it to the
# real model. A task's run is scored by what the app makes of the replies:
#
# * ``read``: 1 when the app read something from them (its result is not
#   empty and no request failed), else 0;
# * ``notin``: what the replies state that is in no request the task sent
#   (``not_in_reporting.missing``: names, figures, dates, quotations). S.23b
#   (question S.23 (e)): a single plain English word written with a capital
#   (a label or a judgement: "Fixes", "Resolving", "Repetitive") is not
#   counted; a name, a run of capitalised words, a figure, a date or a
#   quotation still is (``plain_word`` says which word is plain);
# * ``lost`` (the two speech passes only, S.21): the passage's words not given
#   back;
# * a Studio task (S.23b) is read as the Studio reads it (``studio_reading``):
#   each reply through the Studio's own parser (scenes and actions out of the
#   JSON, the passage found in the text, the slide assistant's tool calls);
#   ``read`` is 0 when one is not read, though the Studio then falls back to
#   its own cards or the prompt as it was; ``notin`` is counted on what the
#   parser took out (the JSON's values as sentences, so a cast name the model
#   made up is counted, not hidden inside the JSON's quotation marks).
#
# A side's score is the sum over the switch's tasks of read − notin − lost.
# A switch is measured only on the tasks whose request it moves (found first
# with the sweep's stand-in: a request the same off and on is not sent); a
# words switch (``kind_…``) leaves a Novel byte for byte, so it is measured on
# the project as a Podcast and as an article (journalism), a rules switch on
# the Novel. At most ``LIVE`` requests a task's run go to the model; any more
# (a chat's earlier turns summarised, proofreading's pieces, read aloud's)
# get the builder's stand-in reply, the same off and on.

LIVE = 3
GROUPS: Dict[str, Tuple[Tuple[str, ...], List[str]]] = {
    "drafting": (("kind_drafting",),
                 ["draft: beat", "draft: ideas for the chapter", "draft: ideas for the story",
                  "draft: interview", "draft: outline", "plan from what was told"]),
    "chats": (("kind_chats", "rules_chats"),
              ["chat: general", "chat: chapter_focus", "chat: plot", "chat: search tools",
               "chat: worldbuilding", "chat: writer", "research brief", "plot tab: discuss",
               "chapter planner: chat", "older long-form writer: plan",
               "older long-form writer: write"]),
    "readings": (("kind_readings", "rules_readings"),
                 ["chapter digest", "editorial letter", "loose threads", "open promises",
                  "opening hook", "reader's eye", "scene tension", "series recap",
                  "story so far", "scene moment", "cross-manuscript continuity"]),
    "people": (("kind_people", "rules_people"),
               ["character arc", "personality snapshot", "character interview", "voice naming",
                "voice reading", "proofread"]),
    "companion": (("kind_companion", "rules_companion", "rules_package_book"),
                  ["companion: reader pass", "companion: judge notes", "companion: three fixes",
                   "companion: fix options", "submission package: blurb",
                   "submission package: query", "submission package: synopsis"]),
    "world": (("kind_world", "rules_world"),
              ["canon: fill an element", "world check", "world: character profile",
               "world: strengthen a field", "story memory: decisions", "chats: compact",
               "search summary (older index)", "summary export: plot"]),
    "rewording": (("kind_rewording", "rules_rewording"),
                  ["rephrase window", "rephrase window: who speaks", "rephrase: chat turn",
                   "passage pick", "word suggestions", "word suggestions: world words",
                   "adaptation", "audio export: format for speech",
                   "read aloud: prepare for speech"]),
    "studio": (("kind_studio", "rules_studio"), []),        # every "studio: " task
}
SPEECH_TASKS = ("audio export: format for speech", "read aloud: prepare for speech")
#: A correction is, by its nature, words the text does not hold: proofreading
#: is scored by its reading only (its corrections are counted, not scored).
NO_NOTIN = ("proofread",)
OTHER_KINDS = ("podcast", "journalism")
_WHEN = ("made_at", "date", "at", "created_at", "when")


def _plain(x: Any) -> Any:
    """A result as plain data (``tests/test_prompt_standard._plain``)."""
    if isinstance(x, dict):
        return {k: _plain(v) for k, v in x.items() if k not in _WHEN}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if hasattr(x, "__dict__"):
        return {k: _plain(v) for k, v in vars(x).items()
                if k not in ("calls", "system_prompt") + _WHEN and not k.startswith("_")}
    return x


def _live_recorder(real: Any, case: Tuple[int, int, str], stand: Any):
    """A sweep recorder that sends its first ``LIVE`` requests to ``real``."""
    from tests.fits.recorder import Recorder, Sent
    from src.ai import context_budget as cb

    class Live(Recorder):
        def generate_text(self, prompt: str = "", system_prompt: Any = None,
                          max_tokens: int = 4096, temperature: float = 0.7, *args: Any,
                          **kw: Any) -> str:
            if system_prompt is None:
                system_prompt = kw.get("system")
            history = kw.get("conversation_history")
            if history is None:
                history = next((a for a in args if isinstance(a, list)), None)
            asked = int(max_tokens or 0)
            reply = min(asked, self.output_tokens) if self.output_tokens else asked
            got = cb.guard(self, prompt, system_prompt, history, reply)
            one = Sent(got.prompt, got.system, list(got.history or []),
                       int(got.max_tokens or 0), asked, got.refused, got.how)
            if got.refused:
                self.refused.append(one)
                return f"Error generating text: {got.refused}"
            self.sent.append(one)
            if len(self.live) >= LIVE:
                r = self.reply
                return r(got.prompt, got.system, len(self.sent)) if callable(r) else r
            out = ""
            try:
                out = real.generate_text(got.prompt, system_prompt=got.system,
                                         max_tokens=int(got.max_tokens or 0) or 512,
                                         temperature=temperature,
                                         conversation_history=list(got.history or []) or None)
            except Exception as e:                       # counted, never hidden
                self.failed.append(f"{type(e).__name__}: {e}")
                raise
            finally:
                self.live.append((one, out or ""))
            if not (out or "").strip() or str(out).startswith("Error generating"):
                self.failed.append(str(out)[:200] or "empty reply")
            return out
    rec = Live(case[0], case[1], case[2], reply=stand)
    rec.live, rec.failed = [], []
    return rec


_DICT: Dict[str, set] = {}


def _dict() -> Dict[str, set]:
    """The system's word lists (``/usr/share/dict``): ``low`` the words written
    in small letters, ``cap`` those written only with a capital, ``names``
    the proper names. Empty where there are none (every word is then counted,
    as before S.23b)."""
    if not _DICT:
        from pathlib import Path
        low, cap, names = set(), set(), set()
        for line in _read(Path("/usr/share/dict/words")):
            (low if line[:1].islower() else cap).add(line)
        for line in _read(Path("/usr/share/dict/propernames")):
            names.add(line)
        _DICT.update(low=low, cap=cap - {w.capitalize() for w in low}, names=names)
    return _DICT


def _read(path: Any) -> List[str]:
    try:
        return [w.strip() for w in path.read_text(encoding="utf-8").splitlines() if w.strip()]
    except OSError:
        return []


def _stems(w: str) -> List[str]:
    """``w`` and the words it may be inflected from ("fixes": "fix")."""
    out = [w]
    for end, put in (("ies", "y"), ("es", ""), ("s", ""), ("ing", ""), ("ing", "e"),
                     ("ed", ""), ("ed", "e"), ("d", ""), ("ly", ""), ("ness", ""),
                     ("ment", ""), ("er", ""), ("est", "")):
        if w.endswith(end) and len(w) - len(end) >= 3:
            s = w[: -len(end)]
            out.append(s + put)
            if put == "" and len(s) > 3 and s[-1] == s[-2]:      # "planning": "plan"
                out.append(s[:-1])
    return out


def plain_word(words: str) -> bool:
    """S.23b (question S.23 (e)): True when ``words`` is one plain English
    word with a capital, a label or a judgement ("Fixes", "Repetitive"), not a
    name: some form of it is in the word list in small letters, and it is
    neither a proper name nor a word the list writes only with a capital
    ("Ana", "Bram", "London"). Hyphened, each part must be plain."""
    d = _dict()
    w = (words or "").strip().strip("'’")
    if not w or " " in w or not d["low"]:
        return False
    if w.endswith(("'s", "’s")):
        return False                                    # "Mara's" is a name's
    parts = [p for p in w.split("-") if p]
    if not parts or not all(p.isalpha() for p in parts):
        return False
    for p in parts:
        cap = p[:1].upper() + p[1:].lower()
        if cap in d["names"] or cap in d["cap"]:
            return False
        if not any(s in d["low"] for s in _stems(p.lower())):
            return False
    return True


def _flat(value: Any) -> str:
    """A parsed reply's values as sentences, one a line."""
    if isinstance(value, dict):
        return "\n".join(_flat(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return "\n".join(_flat(v) for v in value)
    return "" if value is None else f"{value}."


def studio_reading(name: str, out: str, big: Any) -> Tuple[bool, str]:
    """S.23b: whether the Studio reads ``out`` (the reply to ``name``) with its
    own parser, and the text to count what is not in the request on."""
    from src.video_studio import ai_director as ad
    text = (out or "").strip()
    if not text or text.startswith("Error generating"):
        return False, ""
    if name in ("studio: fill from a chapter", "studio: fill from the plan",
                "studio: a card's actions", "studio: rewrite a card", "studio: enrich an action"):
        parsed = ad._safe_parse_json_object(text)
        if not parsed:
            return False, ""
        key = {"studio: a card's actions": "actions", "studio: rewrite a card": "",
               "studio: enrich an action": ""}.get(name, "scenes")
        if key:
            rows = parsed.get(key)
            return bool(isinstance(rows, list) and rows), _flat(rows or [])
        return True, _flat(parsed)
    if name == "studio: find the passage":
        from src.ui.video_studio import chapter_text_picker as ctp
        bare = re.sub(r"\n?```$", "", re.sub(r"^```[a-zA-Z]*\n?", "", text)).strip()
        if bare.upper() == "NONE" or bare.upper().startswith("NONE\n"):
            return True, ""
        return ctp._locate_passage(bare, big.long.content)[0] >= 0, ""
    if name == "studio: slide assistant":
        from src.video_studio import slide_agent
        return bool(slide_agent.parse_tool_calls(text)), text
    return True, text


def _words(text: str) -> set:
    import re
    return {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'’]{3,}", text or "")}


def run_task_live(real: Any, name: str, big: Any, kind: str,
                  case: Tuple[int, int, str]) -> Dict[str, Any]:
    """One task's run on the real model, scored as the section above says."""
    from src.ai import context_budget as cb
    from src.models import project_kind as pk
    from src.utils import not_in_reporting as nir
    from tests.fits import sweep, tasks
    task = tasks.TASKS[name]
    rec = _live_recorder(real, case, task.reply)
    pk.set_current(big.project)
    was = pk.kind_of(big.project)
    if kind != was:
        pk.set_kind(big.project, kind)
    result, error = None, ""
    try:
        cb.take_note()
        sweep.fresh()
        try:
            from src.utils import proof_store
            proof_store.clear()
        except Exception:
            pass
        try:
            result = task.run(rec, big)
        except Exception as e:                           # a parser refusing, or the model
            error = f"{type(e).__name__}: {e}"
    finally:
        if kind != was:
            pk.set_kind(big.project, was)
    plain = _plain(result)
    read = int(not error and not rec.failed and plain not in (None, {}, [], "")
               and "Error generating" not in str(plain)[:300])
    notin: List[str] = []
    plainw: List[str] = []
    lost = unread = 0
    for one, out in rec.live:
        if not out:
            continue
        said = out
        if name.startswith("studio: "):                  # S.23b: as the Studio reads it
            ok, said = studio_reading(name, out, big)
            unread += int(not ok)
        try:
            rows = nir.missing(said, one.text()) if said else []
        except Exception:
            rows = []
        if name not in NO_NOTIN:
            got = sorted({m.item.words for m in rows})
            plainw += [w for w in got if plain_word(w)]   # S.23b: not counted
            notin += [w for w in got if not plain_word(w)]
        if name in SPEECH_TASKS:
            passage = _words(task.about_for(big)) & _words(one.prompt)
            lost += len(passage - _words(out))
    if name.startswith("studio: "):
        # S.23b: the card chat's and the slide assistant's builders give back
        # only the lines shown after the reply (often none): the Studio's
        # reading of each reply decides.
        read = int(not error and not rec.failed and bool(rec.live) and not unread)
    return {"task": name, "kind": kind, "read": read, "notin": len(notin), "lost": lost,
            "unread": unread, "plain_left_out": plainw[:20],
            "score": read - len(notin) - lost, "requests": len(rec.sent),
            "live": len(rec.live), "failed": rec.failed[:3] + ([error] if error else []),
            "not_in_items": notin[:20],
            "corrections": sum(out.count(" -> ") for _o, out in rec.live),
            "replies": [out[:1500] for _o, out in rec.live]}


def moved(name: str, switch: str, kind: str, big: Any, case: Tuple[int, int, str]) -> bool:
    """True when ``switch`` changes what ``name`` sends for ``kind`` (the
    sweep's stand-in, nothing sent anywhere)."""
    from src.ai import prompt_mends as pm
    from src.models import project_kind as pk
    from tests.fits import sweep, tasks
    stored = set(pm.OFF)

    def sent(off: set) -> List[Tuple[str, str, str]]:
        pk.set_current(big.project)
        was = pk.kind_of(big.project)
        pk.set_kind(big.project, kind)
        pm.OFF = off
        try:
            _f, rec, _r = sweep.run(tasks.TASKS[name], case, big)
            return [(s.prompt or "", s.system or "", str(s.history)) for s in rec.sent]
        finally:
            pk.set_kind(big.project, was)
            pm.OFF = set(stored)
    return sent(stored | {switch}) != sent(stored - {switch})


def run_group(name: str, make_llm: Callable[[], Any], args: Any) -> Dict[str, Any]:
    """Each of a group's switches off then on, ``--repeats`` rounds."""
    import tempfile
    from pathlib import Path
    from src.ai import prompt_mends as pm
    from tests.fits import big_project, env, tasks
    switches, names = GROUPS[name]
    only = [x for x in args.switches.split(",") if x]
    switches = tuple(s for s in switches if not only or s in only)
    case = tuple(int(x) if x.isdigit() else x for x in args.case.split(","))
    tmp = Path(tempfile.mkdtemp(prefix=f"s23-{name}-"))
    rows: List[Dict[str, Any]] = []
    out: Dict[str, Any] = {}
    plan: Dict[str, List[Tuple[str, str]]] = {}
    with env.isolated(tmp):
        big = big_project.build(tmp / "big")
        tasks.prepare(big)
        llm = make_llm()                  # inside the scratch settings, after the stand-in's
        names = names or sorted(n for n in tasks.TASKS if n.startswith("studio: "))
        cases = [x for x in args.cases_only.split(",") if x]   # S.23b (b): was not read here
        names = [n for n in names if not cases or n in cases]
        stored = set(pm.OFF)
        for sw in switches:
            kinds = OTHER_KINDS if sw.startswith("kind_") else ("novel",)
            plan[sw] = [(t, k) for t in names for k in kinds if moved(t, sw, k, big, case)]
            print(f"  {sw}: {len(plan[sw])} runs move: {plan[sw]}", flush=True)
        for rep in range(args.repeats):
            for sw in switches:
                for on in (False, True):
                    pm.OFF = stored - {sw} if on else stored | {sw}
                    t0 = time.time()
                    try:
                        got = [run_task_live(llm, t, big, k, case) for t, k in plan[sw]]
                    finally:
                        pm.OFF = set(stored)
                    r = {"id": sw, "after": on, "repeat": rep,
                         "score": sum(g["score"] for g in got),
                         "read": sum(g["read"] for g in got),
                         "notin": sum(g["notin"] for g in got),
                         "lost": sum(g["lost"] for g in got),
                         "seconds": round(time.time() - t0, 1), "tasks": got}
                    rows.append(r)
                    print(f"  {rep} {sw:20} {'after ' if on else 'before'}: {r['score']:g} "
                          f"(read {r['read']}/{len(got)}, not in {r['notin']}, lost "
                          f"{r['lost']}) {r['seconds']}s", flush=True)
    for sw in switches:
        before = [r["score"] for r in rows if r["id"] == sw and not r["after"]]
        after = [r["score"] for r in rows if r["id"] == sw and r["after"]]
        if not before:
            continue
        noise = max(before) - min(before)
        mean = sum(after) / len(after)
        lower = sum(1 for b, a in zip(before, after) if a < b)
        out[sw] = {"before": before, "after": after, "noise": noise,
                   "read_before": [r["read"] for r in rows if r["id"] == sw and not r["after"]],
                   "read_after": [r["read"] for r in rows if r["id"] == sw and r["after"]],
                   "runs": len(plan[sw]), "lower_in": lower,
                   "verdict": "fell" if mean < min(before) - noise else "no worse"}
    return {"part": name, "switch": ",".join(switches), "size": args.size,
            "case": list(case), "plan": plan, "cases": out, "rows": rows}


PARTS: Dict[str, Tuple[str, List[Tuple[Dict[str, Any], Callable]]]] = {
    "critique": ("rules_critique", [(c, run_report) for c in
                                    _cases("pacing", "voice", "plot", "character")]),
    "analyze": ("rules_analyze", [(c, run_kept) for c in _cases("hints", "prose_fit")]
                + [(c, run_claims) for c in _cases("claims")]),
    "judges": ("rules_judges", [({"id": "style"}, run_judge), ({"id": "overdesc"}, run_overdesc),
                                ({"id": "story"}, run_story)]),
    "tests": ("rules_tests", [(c, run_test) for c in _cases(*SCORES)]),
    # Z.19: no group switch; each case is its own (``rules_<id>``, put back alone).
    "package": ("", [({"id": "headlines"}, run_headlines), ({"id": "pitch"}, run_pitch),
                     ({"id": "abstract"}, run_abstract)]),
}


def build(args: Any, key: str) -> Any:
    if args.model:
        from src.ai import task_llm
        return task_llm.build_llm_from_spec(args.model)
    import measure_server_prompts as msp
    return msp.box_model(args.box, key, args.thinking, args.size)


def run_part(name: str, llm: Any, args: Any) -> Dict[str, Any]:
    from src.ai import prompt_mends as pm
    switch, cases = PARTS[name]
    only = [x for x in args.cases_only.split(",") if x]
    cases = [c for c in cases if not only or c[0]["id"] in only]
    p = mx.project()
    stored = set(pm.OFF)
    rows: List[Dict[str, Any]] = []
    for rep in range(args.repeats):
        for case, fn in cases:
            for on in (False, True):
                own = {switch, f"rules_{case['id']}", f"rules_analyze_{case['id']}"}   # put back alone (S.14)
                pm.OFF = stored - own if on else stored | {switch}
                t = time.time()
                try:
                    r = fn(llm, case, p)
                except Exception as e:                       # counted, never hidden
                    r = {"score": 0.0, "failed": f"{type(e).__name__}: {e}"}
                finally:
                    pm.OFF = set(stored)
                r.update(id=case["id"], after=on, repeat=rep, seconds=round(time.time() - t, 1))
                rows.append(r)
                print(f"  {rep} {case['id']:10} {'after ' if on else 'before'}: {r['score']:g} "
                      f"{r['seconds']}s {r.get('failed', '')}", flush=True)
    out: Dict[str, Any] = {}
    for case, _fn in cases:
        before = [r["score"] for r in rows if r["id"] == case["id"] and not r["after"]]
        after = [r["score"] for r in rows if r["id"] == case["id"] and r["after"]]
        noise = max(before) - min(before)
        mean = sum(after) / len(after)
        out[case["id"]] = {"before": before, "after": after, "noise": noise,
                           "verdict": "fell" if mean < min(before) - noise else "no worse"}
    return {"part": name, "switch": switch, "size": args.size, "cases": out, "rows": rows}


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--box", default="critic", help="a role on the writer's box")
    ap.add_argument("--model", default="", help="a model on this computer instead")
    ap.add_argument("--key-stdin", action="store_true")
    ap.add_argument("--thinking", choices=("on", "off", "auto"), default="auto")
    ap.add_argument("--size", default="standard", help="standard or compact prompts")
    ap.add_argument("--parts", default="critique,analyze,judges,tests")
    ap.add_argument("--cases-only", default="", help="only these cases of the part")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--label", default="standard-box")
    ap.add_argument("--switches", default="", help="S.23: only these switches of a group")
    ap.add_argument("--case", default="32768,2048,mid",
                    help="S.23: the context, longest reply and tier each request is sized for")
    args = ap.parse_args(argv)
    key = sys.stdin.readline().strip() if args.key_stdin else ""
    mx._scratch_home()
    sys.path.insert(0, str(ROOT))
    mx.ARGS = argparse.Namespace(cases=4)
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])      # noqa: F841
    from src.utils import spelling_varieties as sv
    sv._state.update(british=True, period=False, loaded=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    llm = None
    for name in [x for x in args.parts.split(",") if x]:
        print(f"[{name}]", flush=True)
        if name in GROUPS:                                   # S.23
            res = run_group(name, lambda: build(args, key), args)
        else:
            llm = llm or build(args, key)
            res = run_part(name, llm, args)
        res.update(model=args.model or args.box, when=time.strftime("%Y-%m-%d %H:%M"))
        out = RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}-{name}.json"
        i = 2
        while out.exists():
            out = RUNS / f"{time.strftime('%Y-%m-%d')}-{args.label}-{name}-{i}.json"
            i += 1
        out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
        print(json.dumps(res["cases"]), flush=True)
        print(f"written {out.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(mx.HERE))
    sys.exit(main(sys.argv[1:]))
