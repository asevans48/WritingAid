"""One builder per task (piece X.1).

Each :class:`Task` drives the task's real code path, as far as a test can
without a screen, to the request it sends, on the invented big project
(``big_project.py``), with the sweep's recording model. When a screen
builds the request, the builder drives the function the screen calls and
says which in ``via``.

A task names:

* ``files``: the ``src`` files whose request it drives (the test that
  nothing escapes reads them);
* ``setting``: the model setting it uses (``model_for_*``), or how it
  finds its model;
* ``marks``: two or three strings from its instructions and its format
  that must be whole in what was sent (one tuple, or one per tier);
* ``need``: the reply, in tokens, the task needs for this input (the
  words it asks for, the number of items), worked out here from the
  input and not from the code's own figure;
* ``about``: the words the task is asked about, which must all be read
  or the result must say so;
* ``reply``: the fake model's answer, shaped for the task's parser.

The sweep (``sweep.py``) runs each in every case. No Qt here unless a
builder says so.
"""

from __future__ import annotations

import contextlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple, Union

#: Words to tokens, for a task's need: English prose runs about 1.35
#: tokens a word on the models the app has met (context_budget's notes).
PER_WORD = 1.35


def tokens_for(words: float, extra: int = 0) -> int:
    return int(math.ceil(words * PER_WORD)) + extra


@dataclass
class Task:
    name: str
    area: str                                  #: drafting · critique · chat · studio
    files: Tuple[str, ...]
    run: Callable[[Any, Any], Any]
    marks: Union[Tuple[str, ...], Dict[str, Tuple[str, ...]]] = ()
    need: Union[int, Callable[[Any], int]] = 0
    about: Optional[Callable[[Any], str]] = None
    reply: Any = "NONE"
    setting: str = ""
    via: str = ""
    searches: bool = False
    ceilings: str = ""

    def marks_for(self, case: Tuple[int, int, str]) -> Tuple[str, ...]:
        m = self.marks
        if isinstance(m, dict):
            # X.11: "large@8192" — the marks of the tier a model on that
            # window is held to (chat_parts.tier_held), where it differs.
            held = m.get(f"{case[2]}@{case[0]}")
            if held is not None:
                return tuple(held)
            if case[2] == "frontier" and "frontier" not in m:   # X.14: Frontier reads Large's
                held = m.get(f"large@{case[0]}")
                if held is None and case[0] < 8192:
                    held = m.get("large@8192")
                if held is not None:
                    return tuple(held)
                return tuple(m.get("large", m.get("*", ())))
            return tuple(m.get(case[2], m.get("*", ())))
        return tuple(m)

    def need_for(self, big: Any, case: Tuple[int, int, str]) -> int:
        n = self.need
        if callable(n):
            import inspect
            two = len(inspect.signature(n).parameters) >= 2
            return int(n(big, case[2]) if two else n(big))
        return int(n or 0)

    def about_for(self, big: Any) -> str:
        return self.about(big) if self.about else ""


TASKS: Dict[str, Task] = {}


def task(name: str, area: str, files: Sequence[str], **kw: Any):
    """Register the decorated builder as a task."""
    def wrap(fn: Callable[[Any, Any], Any]) -> Callable[[Any, Any], Any]:
        if name in TASKS:
            raise ValueError(f"two builders for {name}")
        TASKS[name] = Task(name, area, tuple(files), fn, **kw)
        return fn
    return wrap


@contextlib.contextmanager
def patched(*triples: Tuple[Any, str, Any]) -> Iterator[None]:
    """Set attributes for the length of a run, then put them back exactly:
    a class's own entry as it was stored (a ``staticmethod`` stays one),
    and one it only inherited, or never had, removed again."""
    old = []
    for obj, name, value in triples:
        own = vars(obj) if isinstance(obj, type) else getattr(obj, "__dict__", None)
        if isinstance(obj, type):
            had = name in own
            was = own.get(name)
        else:
            had = hasattr(obj, name)
            was = getattr(obj, name, None)
        old.append((obj, name, was, had))
        setattr(obj, name, value)
    try:
        yield
    finally:
        for obj, name, value, had in reversed(old):
            if had:
                setattr(obj, name, value)
            else:
                delattr(obj, name)


def lines_reply(word: str, n: int = 40, why: str = "it reads well") -> str:
    """"1. WORD — why" for n items (the judges' format)."""
    return "\n".join(f"{i}. {word} — {why}" for i in range(1, n + 1))


def tier_of(llm: Any) -> str:
    from src.ai import model_tier
    return model_tier.tier_of(llm)


def compact(llm: Any) -> bool:
    from src.ai.model_profile import is_compact
    return is_compact(llm)


def _sentences(text: str, n: int) -> List[str]:
    import re
    return [s for s in re.split(r"(?<=[.!?\"])\s+", text) if len(s.split()) > 4][:n]


# ═════════════════════════ Critique and checks ═════════════════════════

def _flag_items(big: Any, n: int = 30) -> List[Dict[str, Any]]:
    out = []
    for i, s in enumerate(_sentences(big.long.content, n)):
        w = s.split()[2].strip('",.?')
        out.append({"key": f"style:{i}:{w}", "text": w, "sentence": s, "detail": "adverb"})
    return out


def _flag(category: str):
    def run(llm: Any, big: Any) -> Any:
        from src.ai import flag_judge
        with flag_judge._LOCK:
            flag_judge._CACHE.clear()
        return flag_judge.judge(llm, category, _flag_items(big),
                                context=flag_judge.spelling_context(big.project))
    return run


for _cat in ("style", "grammar", "spelling"):
    task(f"flag judge: {_cat}", "critique", ["src/ai/flag_judge.py"],
         setting="model_for_writing (word_suggest.get_llm)",
         marks=("Answer one line per item, in order, nothing else:",),
         need=lambda big: tokens_for(30 * 12, 30 * 6),
         reply=lines_reply("KEEP", 30))(_flag(_cat))


@task("repetition judge", "critique", ["src/ai/repetition_judge.py"],
      setting="model_for_writing (word_suggest.get_llm)",
      marks=("Answer one line per item, in order, nothing else:", "1. FLAG — <why it weakens"),
      need=lambda big: tokens_for(25 * 15, 25 * 6), reply=lines_reply("OK", 25))
def _repetition(llm: Any, big: Any) -> Any:
    from src.ai import repetition_judge as rj
    items = []
    for i, w in enumerate(["lantern", "ledger", "grey", "tide", "harbour"] * 5):
        sents = [s for s in _sentences(big.long.content, 400) if w in s][:4] or ["The " + w + "."]
        items.append({"key": f"w:{w}{i}", "text": w, "count": 9, "sentences": sents})
    with patched((rj, "cached_verdicts", lambda items: {})):
        return rj.judge(llm, items)


@task("readiness judge", "critique", ["src/ai/readiness_judge.py"],
      setting="model_for_critique (the book check's model)",
      marks=("Answer one line per item, in order, nothing else:", "1. REAL —"),
      need=lambda big, tier: tokens_for(20 * 12, 20 * 6) if tier == "small" else
      tokens_for(40 * 12, 40 * 6), reply=lines_reply("REAL", 40))
def _readiness_judge(llm: Any, big: Any) -> Any:
    from types import SimpleNamespace as NS
    from src.ai import readiness_judge as rj
    text = big.long.content
    items = []
    for i, s in enumerate(_sentences(text, 40)):
        at = text.find(s)
        items.append(NS(verdict=None, start=at, end=at + len(s), chapter_id="", text=s,
                        reason="A long sentence the scan flagged for its length.", key="",
                        note=""))
    spec = NS(weight=1, label="Sentence length")
    n = rj.judge_stage(llm, "style", [(spec, NS(items=items))], text,
                       context=rj.voice_block(big.project, None), compact=compact(llm))
    return n


def _whole(number: int = 7):
    """``about``: the whole of a chapter (the 12,000-word one by default)."""
    return lambda big: big.chapter(number).content


def _digest_reply(prompt: str, system: Any = None, n: int = 0) -> str:
    """A reverse-outline reply whose quotes are in the chapter sent."""
    body = prompt.split(":\n", 1)[-1]
    sents = _sentences(body, 12)
    q = lambda i: " ".join(sents[min(i, len(sents) - 1)].split()[:7]).strip('"') if sents else ""
    return "\n".join([f'SCENE | Mara Penhallow | the ledger is found | the debt is known | "{q(0)}"',
                      f'SCENE | Jonah Trevail | the boat is lost | NONE | "{q(4)}"',
                      f'SETUP | the key will open the Weir House | "{q(2)}"',
                      f'PAYOFF | the promise at Greywater | "{q(6)}"',
                      'CHANGE | Mara | trusts her brother less',
                      f'READER | 3 | a quiet middle | "{q(8)}"'])


def prepare(big: Any) -> None:
    """Stores the tasks read beside the project: a digest of every chapter
    (as the book check keeps them) and the story so far of each. Made with
    a stand-in model, once per project."""
    from src.ai import chapter_digest, story_so_far
    from src.models import project_kind as pk

    class _Stand:
        model, context_tokens = "stand-in", 0

        def generate_text(self, prompt, system_prompt=None, **kw):
            return _digest_reply(prompt)
    stand = _Stand()
    for scope, sp in ((None, None), (big.podcast.id, big.podcast), (big.series.id, big.series)):
        with pk.as_manuscript(big.project, scope):
            chapters = (sp.manuscript if sp else big.project.get_main_manuscript()).chapters
            digests = chapter_digest.for_project(big.project, scope)
            for ch in chapters:
                try:
                    digests.ensure(stand, ch, ch.content)
                except Exception as e:                # noqa: BLE001
                    print(f"[fits] digest of {ch.id}: {e}")
    store = story_so_far.store_for(big.project)
    for ch in big.novel:
        store.put(ch, big.digests.get(ch.id, "") or "Things happen.", story_so_far.MODEL)
    store.save()


@task("proofread", "critique", ["src/ai/proofread.py"],
      setting="model_for_proofread", about=_whole(),
      marks=("Proofread the text below. List only definite errors",
             "\"wrong words\" -> \"corrected words\" | what is wrong, under 8 words"),
      need=lambda big: 0, reply="NONE")
def _proofread(llm: Any, big: Any) -> Any:
    from src.ai import proofread
    from src.utils import proof_store
    proof_store.clear()
    return proofread.proofread_text(llm, big.long.content, compact=compact(llm),
                                    names=[c.name for c in big.project.characters])


@task("reader's eye", "critique", ["src/ai/reader_eye.py"], setting="model_for_critique",
      about=_whole(), need=lambda big: tokens_for(450),
      marks=("You are an attentive first reader", "Give 1-4 items per section. Quote the "
             "chapter exactly."))
def _reader_eye(llm: Any, big: Any) -> Any:
    from src.ai import reader_eye
    return reader_eye.read_chapter(llm, big.project, big.long, big.long.content)


@task("scene tension", "critique", ["src/ai/scene_tension.py"], setting="model_for_critique",
      about=_whole(), need=lambda big: 30 * 8 + 20,
      marks=("rating the tension of each scene", "Each line is: TENSION | scene number | "
             "1 to 5 | why, under 12 words"),
      reply=lambda p, s, n: "\n".join(f"TENSION | {i} | 3 | steady" for i in range(1, 9)))
def _tension(llm: Any, big: Any) -> Any:
    from src.ai import scene_tension
    return scene_tension.rate_chapter(llm, big.long, big.long.content, compact=compact(llm))


@task("story check", "critique", ["src/ai/story_read.py"], setting="model_for_critique",
      about=_whole(), need=lambda big: tokens_for(600), reply="NONE",
      marks=("reading one chapter of a novel for problems that would stop a reader",
             "FACT | name | the fact, under 15 words |"))
def _story_read(llm: Any, big: Any) -> Any:
    from src.ai import story_read
    return story_read.read_chapter(llm, big.project, big.long, big.long.content,
                                   compact=compact(llm))


@task("chapter digest", "critique", ["src/ai/chapter_digest.py"], setting="model_for_critique",
      about=_whole(), need=lambda big: tokens_for(45 * 12), reply=_digest_reply,
      marks=("making a reverse outline", "READER | 1 to 5 | why, under 20 words |"))
def _digest(llm: Any, big: Any) -> Any:
    from src.ai import chapter_digest
    return chapter_digest.read_chapter(llm, big.long, big.long.content, compact=compact(llm))


@task("relationships", "critique", ["src/ai/relations.py"], setting="model_for_characters",
      about=_whole(), need=lambda big: tokens_for(400),
      marks=("reading how two characters see each other", "AGAINST: <name> | <what goes "
             "against the notes, under 20 words>"))
def _relations(llm: Any, big: Any) -> Any:
    from src.ai import relations
    return relations.read_chapter(llm, big.project, big.long, big.long.content,
                                  big.project.characters[0].name, big.project.characters[1].name)


@task("emotional arc", "critique", ["src/ai/emotion_report.py"], setting="model_for_characters",
      about=_whole(), need=lambda big: tokens_for(500),
      marks=("reading a chapter for its emotional arc", "Quote only words that are in the "
             "chapter."))
def _arc(llm: Any, big: Any) -> Any:
    from src.ai import emotion_report
    return emotion_report.model_arc(llm, big.project, big.long, big.long.content)


def _report_stub() -> Any:
    from types import SimpleNamespace as NS
    return NS(info={}, chapters=[], book_results={}, opening_results={})


@task("editorial letter", "critique", ["src/ai/editorial_letter.py", "src/ai/check_room.py"],
      setting="model_for_critique", need=lambda big: tokens_for(700),
      marks=("writing a manuscript evaluation", "CANNOT | what, under 20 words"))
def _letter(llm: Any, big: Any) -> Any:
    from src.ai import editorial_letter
    return editorial_letter.write(llm, big.project, None, _report_stub(), save=False)


def _ctx(big: Any, llm: Any, chapter: Any, opening: bool = False) -> Any:
    from src.ai.readiness import CheckContext
    return CheckContext(big.project, None, chapter, chapter.content, is_opening=opening,
                        route="", genre="", llm=llm)


@task("loose threads", "critique", ["src/ai/readiness_checks/editor.py"],
      setting="model_for_critique (the book check)", need=lambda big: tokens_for(29 * 20),
      marks=("Which of these setups does the rest of the outline never pay off",
             "number | what a reader is left waiting for, under 20 words"), reply="NONE")
def _loose(llm: Any, big: Any) -> Any:
    from src.ai.readiness_checks import editor
    return editor.loose_threads(_ctx(big, llm, big.novel[-1]))


@task("opening hook", "critique", ["src/ai/readiness_checks/opening.py"],
      setting="model_for_critique (the book check)", need=lambda big: 120,
      marks=("Answer exactly these lines, nothing else:", "QUOTE: <the sentence where"),
      reply="HOOK: YES — a question\nINCIDENT: YES — it happens\nQUOTE: NONE")
def _opening(llm: Any, big: Any) -> Any:
    from src.ai.readiness_checks import opening
    return opening.hook(_ctx(big, llm, big.novel[0], opening=True))


@task("story so far", "critique", ["src/ai/story_so_far.py"], setting="model_for_writing",
      about=_whole(), need=lambda big: tokens_for(200),
      reply="Mara Penhallow found the ledger.",
      marks=("You summarise a writer's chapter for their own notes.",
             "Plain sentences only, no heading."))
def _so_far(llm: Any, big: Any) -> Any:
    from src.ai import story_so_far
    store = story_so_far.Store(str(big.folder / "so_far_scratch.json"))
    return story_so_far.summary(big.project, big.long, llm, store, again=True)


@task("personality snapshot", "chat", ["src/ai/personality_assessor.py"],
      setting="model_for_characters", about=_whole(), need=lambda big: tokens_for(300),
      marks=("You are a literary character analyst.", "FULL ASSESSMENT: a 2-3 paragraph"))
def _personality(llm: Any, big: Any) -> Any:
    from src.ai.personality_assessor import assess_personality
    c = big.project.characters[0]
    return assess_personality(c, big.long.content, big.long.id, big.long.number, big.long.title,
                              llm, [{"chapter_number": i, "chapter_title": "x",
                                     "traits_active": ["brave"], "emotional_state": "calm"}
                                    for i in range(1, 7)])


@task("story memory: decisions", "chat", ["src/ai/story_memory.py"],
      setting="the chat's model", need=lambda big: 150, reply="NONE",
      about=lambda big: "We decided: Mara never returns to the Weir House. "
      + big.chat[-2]["content"],
      marks=("You keep a fiction writer's story bible.", "If they settled nothing, answer NONE."))
def _decisions(llm: Any, big: Any) -> Any:
    from src.ai import story_memory
    return story_memory.extract_decisions(llm, "We decided: Mara never returns to the Weir "
                                          "House. " + big.chat[-2]["content"],
                                          big.chat[-1]["content"])


# ── The critique reports (the Critique tab and the Analyze window) ──

def _report(kind_name: str, which: str = "novel"):
    def run(llm: Any, big: Any) -> Any:
        from src.ai import analysis_reports, claims_report, hook_report  # noqa: F401 (register)
        from src.ai.chapter_analysis_agent import (CritiqueOrchestrator, ReportType,
                                                   resolve_genre_profile)
        from src.models import project_kind as pk
        kind = ReportType[kind_name] if kind_name in ReportType.__members__ else \
            analysis_reports.AnalysisKind[kind_name]
        ch, ms = (big.long, None) if which == "novel" else \
            (big.podcast.manuscript.chapters[2], big.podcast.id)
        orch = CritiqueOrchestrator(primary_llm=llm, project=big.project)
        # the claims report links each quoted sentence back to the chapter
        # after the reply (12 s on this chapter): nothing to do with the request
        links = (claims_report, "link_quotes", lambda narrative, *_a: narrative)
        with pk.as_manuscript(big.project, ms), patched(*([links] if kind_name == "CLAIMS"
                                                          else [])):
            return orch.run_chapter(chapter_text=ch.content, chapter_title=ch.title,
                                    chapter_index=ch.number - 1, report_types=[kind],
                                    genre=resolve_genre_profile("default"),
                                    manuscript_context=big.story_so_far,
                                    critique_context=None)
    return run


for _rt in ("PACING", "VOICE", "TENSION", "PLOT", "DIALOG", "STYLE", "CANON", "GRAMMAR",
            "CHARACTER", "WORLDBUILDING"):
    task(f"critique: {_rt.lower()}", "critique", ["src/ai/chapter_analysis_agent.py"],
         setting="model_for_critique", about=_whole(), need=lambda big: tokens_for(700),
         via="CritiqueOrchestrator.run_chapter (the Critique tab's worker)")(_report(_rt))

for _ak, _files, _which in (
        ("PROMISES", ["src/ai/analysis_reports.py", "src/ai/chapter_analysis_agent.py"], "novel"),
        ("PROSE_FIT", ["src/ai/analysis_reports.py"], "novel"),
        ("CHARACTER_CHECK", ["src/ai/analysis_reports.py"], "novel"),
        ("PLOT_PLAN", ["src/ai/analysis_reports.py"], "novel"),
        ("HINTS", ["src/ai/analysis_reports.py"], "novel"),
        ("HOOK", ["src/ai/hook_report.py"], "podcast"),
        ("CLAIMS", ["src/ai/claims_report.py"], "novel")):
    task(f"analyze: {_ak.lower()}", "critique", _files, setting="model_for_critique",
         about=_whole() if _which == "novel" else
         (lambda big: big.podcast.manuscript.chapters[2].content),
         # claims: a line of under 12 words for each sentence that needs a source,
         # about a third of the forty it is shown
         need=(lambda big: tokens_for(14 * 14)) if _ak == "CLAIMS" else
         (lambda big: tokens_for(500)),
         via="CritiqueOrchestrator.run_chapter (the Analyze window's worker)")(
        _report(_ak, _which))


@task("critique: overall summary", "critique", ["src/ai/chapter_analysis_agent.py"],
      setting="model_for_critique", need=lambda big: tokens_for(450),
      marks=("producing a manuscript-level rollup", "Recommends a prioritized revision pass."),
      via="CritiqueOrchestrator._build_overall_summary, on a report of eight chapters")
def _overall(llm: Any, big: Any) -> Any:
    from src.ai.chapter_analysis_agent import (ChapterReport, CritiqueOrchestrator,
                                               CritiqueReport, ReportSection, ReportType,
                                               resolve_genre_profile)
    report = CritiqueReport(chapters=[], genre=resolve_genre_profile("default"), has_llm=True)
    for ch in big.novel[:8]:
        cr = ChapterReport(chapter_title=ch.title, chapter_index=ch.number - 1,
                           word_count=len(ch.content.split()))
        for rt in list(ReportType)[:10]:
            cr.sections.append(ReportSection(report_type=rt, chapter_title=ch.title,
                                             summary=big.report[:600],
                                             major_issues=[big.report[600:900]] * 2))
        report.chapters.append(cr)
    orch = CritiqueOrchestrator(primary_llm=llm, project=big.project)
    return orch._build_overall_summary(report)


@task("promise check", "critique", ["src/ai/chapter_analysis_agent.py",
                                     "src/ai/promise_fit.py"],
      setting="model_for_critique", about=_whole(), need=lambda big: tokens_for(600),
      via="PromiseChecker.check_chapter (the Analyze window's Promises)")
def _promise(llm: Any, big: Any) -> Any:
    from src.ai.chapter_analysis_agent import PromiseChecker
    p = big.project
    promises = [{"type": x.promise_type, "title": x.title, "description": x.description}
                for x in p.story_planning.promises]
    chars = [{"name": c.name, "personality": c.personality, "backstory": c.backstory}
             for c in p.characters]
    return PromiseChecker(llm).check_chapter(big.long.content, big.long.title, promises, chars,
                                             p.story_planning.main_plot, big.story_so_far)


# ── The companion, overly descriptive and the passage critique ──────

def _paragraphs(big: Any, n: int = 12) -> Dict[int, str]:
    paras = [p for p in big.long.content.split("\n\n") if len(p.split()) > 20]
    return {i: p for i, p in enumerate(paras[:n])}


@task("companion: judge notes", "critique", ["src/ai/companion.py"],
      setting="the companion's model (model_for_critique)",
      need=lambda big: tokens_for(5 * 25), reply="NONE")     # a few notes of under 25 words
def _judge_notes(llm: Any, big: Any) -> Any:
    from src.ai import companion
    with companion._LOCK:
        companion._JUDGE_CACHE.clear()
    paras = _paragraphs(big)
    notes = [companion.Note("pov", f"Point of view may slip in paragraph {i}.", i, p[:60])
             for i, p in paras.items()]
    return companion.judge_notes(llm, paras, notes,
                                 companion.judge_context(big.project, big.long, big.long.content))


@task("companion: reader pass", "critique", ["src/ai/companion.py"],
      setting="the companion's model (model_for_critique)", about=_whole(),
      need=lambda big: tokens_for(450))
def _reader_pass(llm: Any, big: Any) -> Any:
    from src.ai import companion
    return companion.reader_pass(llm, big.project, big.long, big.long.content,
                                 compact=compact(llm))


def _candidates(big: Any, n: int = 40) -> List[Dict[str, Any]]:
    return [{"label": f"Long sentence in paragraph {i}", "excerpt": p[:200], "paragraph": i,
             "sentence": p.split(". ")[0], "kind": "style"}
            for i, p in _paragraphs(big, n).items()]


@task("companion: three fixes", "critique", ["src/ai/companion.py"],
      setting="the companion's model (model_for_critique)",
      need=lambda big: tokens_for(3 * 15, 3 * 6),
      marks=("Pick the THREE that would most improve the chapter",
             "PICK <number> — <why it matters, under 15 words>"),
      reply="PICK 1 — it slows the opening\nPICK 2 — unclear\nPICK 3 — repeats")
def _three_fixes(llm: Any, big: Any) -> Any:
    from src.ai import companion
    return companion.three_fixes(llm, _candidates(big), big.story_so_far[:3000])


@task("companion: fix options", "critique", ["src/ai/companion.py"],
      setting="the companion's model (model_for_writing)",
      about=lambda big: _candidates(big, 6)[3]["sentence"],
      need=lambda big: tokens_for(3 * 120), reply="NONE")
def _fix_options(llm: Any, big: Any) -> Any:
    from src.ai import companion
    c = _candidates(big, 6)[3]
    fix = companion.Fix(c["label"], "it slows the scene", c["excerpt"], c["paragraph"],
                        c["sentence"], "style")
    return companion.suggest_fix_options(llm, big.project, big.long, big.long.content, fix,
                                         compact=compact(llm))


def _passage_ctx(llm: Any, big: Any, words: int = 400) -> Any:
    from src.ai import passage_critique as pc
    text = big.long.content
    passage = big.passage(words, 7)
    return pc.build_context(big.project, big.long, text, 0, len(passage),
                            compact=compact(llm))


@task("passage critique", "critique", ["src/ai/passage_critique.py", "src/ai/passage_fit.py"],
      setting="model_for_critique", about=lambda big: big.passage(400, 7),
      need=lambda big: tokens_for(400 * 3 + 300), reply="NONE",
      via="passage_critique.build_context and critique_passage (Critique this passage)")
def _passage_critique(llm: Any, big: Any) -> Any:
    from src.ai import passage_critique as pc
    return pc.critique_passage(llm, _passage_ctx(llm, big))


@task("overly descriptive: passage", "critique", ["src/ai/overdescription.py",
                                                 "src/ai/overdesc_fit.py"],
      setting="model_for_critique", about=lambda big: big.passage(400, 7),
      need=lambda big: tokens_for(300), reply="NONE")
def _over_passage(llm: Any, big: Any) -> Any:
    from src.ai import overdescription as od
    return od.review_passage(llm, _passage_ctx(llm, big), compact=compact(llm))


@task("overly descriptive: chapter", "critique", ["src/ai/overdescription.py"],
      setting="model_for_critique", need=lambda big: tokens_for(300), reply="NONE")
def _over_chapter(llm: Any, big: Any) -> Any:
    from src.ai import overdescription as od
    return od.review_chapter(big.long.content, llm, compact=compact(llm))


@task("overly descriptive: expand", "critique", ["src/ai/overdescription.py"],
      setting="model_for_writing", need=lambda big: tokens_for(3 * 80), reply="NONE")
def _over_expand(llm: Any, big: Any) -> Any:
    from src.ai import overdescription as od
    ctx = _passage_ctx(llm, big)
    s = _sentences(ctx.passage, 3)[1]
    at = ctx.passage.find(s)
    flag = od.Flag(start=at, end=at + len(s), text=s, reason="It tells the feeling rather "
                   "than showing it.", verdict="over")
    return od.expand_more(llm, ctx, flag)


# ── The Tests tab, the characters and the voice ─────────────────────

def _cpassage(big: Any, words: int = 600) -> Any:
    from src.ai import character_prompts as cp
    text = big.passage(words, 7)
    paras, at = [], 0
    for para in text.split("\n\n"):
        paras.append((at, para))
        at += len(para) + 2
    return cp.Passage(text, 0, False, big.long.title, paragraphs=paras)


def _tests_tab(module: str, fn: str):
    def run(llm: Any, big: Any) -> Any:
        import importlib
        return getattr(importlib.import_module(f"src.ai.{module}"), fn)(
            llm, big.project, _cpassage(big), big.long)
    return run


for _m, _fn in (("passage_pace", "model_pace"), ("who_knows", "model_knows"),
                ("passage_tone", "model_tone"), ("whose_head", "model_pov"),
                ("reader_engagement", "model_engage"), ("hook_opening", "model_hook"),
                ("setups_payoffs", "model_setups"), ("facts_check", "model_facts"),
                ("wants_subtext", "model_wants"), ("senses", "model_senses"),
                ("cold_read", "model_cold"), ("character_tests", "model_emotion"),
                ("character_tests", "model_personality"), ("character_tests", "model_voice"),
                ("who_said_it", "model_who"), ("whose_narration", "model_narration"),
                ("objections", "model_objections")):          # Z.7: A reader who disagrees
    task(f"tests tab: {_fn[6:]}", "critique", ["src/ai/character_tests.py"],
         setting="model_for_characters (the Tests tab's model)",
         # senses, voice, who and narration read chosen lines, not the passage, by design
         about=None if _fn in ("model_senses", "model_voice", "model_who", "model_narration")
         else (lambda big: big.passage(600, 7)), need=lambda big: tokens_for(350),
         via=f"{_m}.{_fn} (the Tests tab's worker)")(_tests_tab(_m, _fn))


@task("tests tab: character test", "critique", ["src/ai/character_tests.py"],
      setting="model_for_characters", need=lambda big: tokens_for(3 * 30 + 25),  # 3 lines, WHY
      via="character_tests.model_test (the Tests tab, a character)")
def _char_test(llm: Any, big: Any) -> Any:
    from src.ai import character_tests
    return character_tests.model_test(llm, big.project, big.project.characters[0], big.long)


@task("character interview", "chat", ["src/ai/character_interview.py"],
      setting="model_for_characters", need=lambda big: tokens_for(150))   # one spoken answer
def _interview(llm: Any, big: Any) -> Any:
    from src.ai import character_interview
    turns = [{"q": t["content"][:300], "a": big.chat[i + 1]["content"][:600]}
             for i, t in enumerate(big.chat[:-1:2])][:12]
    return character_interview.ask(llm, big.project, big.project.characters[0], None,
                                   big.chapter(20).id, turns,
                                   "What did you hide at the Weir House, and why?")


@task("character arc", "chat", ["src/ai/character_analysis.py"],
      setting="model_for_characters", need=lambda big: tokens_for(250), reply="It changes.")
def _describe_arc(llm: Any, big: Any) -> Any:
    from src.ai import character_analysis
    return character_analysis.describe_arc(big.project, big.project.characters[0], llm)


for _k, _w in (("synopsis", 550), ("query", 350), ("blurb", 200)):
    task(f"submission package: {_k}", "critique", ["src/ai/submission_package.py"],
         setting="model_for_writing", need=(lambda w: lambda big: tokens_for(w))(_w),
         reply="A story about the Lantern Coast.")(
        (lambda k: lambda llm, big: __import__("src.ai.submission_package", fromlist=["x"])
         .draft(llm, k, big.project))(_k))


def _article(big: Any):
    """Z.8: the Editorial series' first article, as the Article package
    shows it (its manuscript the one in use)."""
    from src.models import project_kind as pk
    ch = big.series.manuscript.chapters[0]
    return pk.as_manuscript(big.project, big.series.id), f"chapter:{ch.id}"


@task("article package: headlines", "critique", ["src/ai/article_drafts.py"],
      setting="model_for_writing (word_suggest.get_llm, the standfirst's)",
      need=lambda big: tokens_for(5 * 15), reply="Harbour Notes: the quay at low tide",
      marks=("You suggest headlines for a writer's article.", "Write 5 headlines, one to a line"))
def _headlines(llm: Any, big: Any) -> Any:
    from src.ai import article_drafts
    held, scope = _article(big)
    with held:
        return article_drafts.suggest(llm, big.project, scope)


@task("article package: pitch", "critique", ["src/ai/article_drafts.py"],
      setting="model_for_writing (word_suggest.get_llm, the standfirst's)",
      need=lambda big: tokens_for(150),
      reply="STORY: The quay is closing.\nWHY NOW: The vote is on Tuesday.",
      marks=("You help a writer pitch an article to an editor.", "STORY: <the story in one"))
def _pitch(llm: Any, big: Any) -> Any:
    from src.ai import article_drafts
    held, scope = _article(big)
    with held:
        return article_drafts.draft_pitch(llm, big.project, scope)


@task("paper package: abstract", "critique", ["src/ai/paper_package.py"],
      setting="model_for_writing (word_suggest.get_llm, the standfirst's)",
      need=lambda big: tokens_for(250),
      reply=" ".join(["The quay was studied over three summers."] * 8),
      marks=("You help a writer with the abstract of an academic paper.",
             "Write the abstract: one paragraph of"))
def _abstract(llm: Any, big: Any) -> Any:
    """Z.14: the Editorial series' whole manuscript read as a paper (the
    request does not ask the kind)."""
    from src.ai import paper_package
    from src.models import project_kind as pk
    with pk.as_manuscript(big.project, big.series.id):
        return paper_package.draft(llm, paper_package.ABSTRACT, big.project, big.series.id)


@task("open promises", "critique", ["src/ai/callbacks.py", "src/ai/submission_package.py"],
      setting="model_for_writing (submission_package.generate)",
      about=lambda big: "\n\n".join(c.content[-400:] for c in big.podcast.manuscript.chapters[:5]),
      need=lambda big: tokens_for(5 * 30), reply="NONE")
def _open_promises(llm: Any, big: Any) -> Any:
    from src.ai import callbacks
    ch = big.podcast.manuscript.chapters[-1]
    said = callbacks.said_before(big.project, big.podcast.id, ch, ch.content)
    return callbacks.ask_model(llm, big.project, said, ch.content)


@task("series recap", "critique", ["src/ai/series_recap.py", "src/ai/submission_package.py"],
      setting="model_for_writing", need=lambda big: tokens_for(250), reply="Last time…")
def _recap(llm: Any, big: Any) -> Any:
    from src.ai import series_recap
    from src.data import book_order
    book_order.set_order(big.project, [None, big.podcast.id, big.series.id])
    return series_recap.draft(llm, big.project, big.series.id)


@task("adaptation", "drafting", ["src/ai/adaptation.py", "src/ai/submission_package.py"],
      setting="model_for_writing (adaptation.get_llm)",
      about=lambda big: big.long.content, need=lambda big: tokens_for(1200),
      reply="A scene, adapted.")
def _adaptation(llm: Any, big: Any) -> Any:
    from src.ai import adaptation
    return adaptation.draft(llm, big.project, big.podcast.id, [big.long.id])


@task("world check", "chat", ["src/ai/world_check.py", "src/ui/world_check_chat.py"],
      setting="model_for_worldbuilding", need=lambda big: tokens_for(120),
      reply='{"conflict": false, "why": "consistent"}',
      via="world_check.model_items, each sent by world_check.ask as "
          "world_check_chat._start_model's worker sends them (X.3)")
def _world_check(llm: Any, big: Any) -> Any:
    from src.ai import world_check as wc
    return [wc.ask(llm, item, "fits") for item in wc.model_items(big.project, big.novel)[:3]]


@task("cross-manuscript continuity", "critique", ["src/ai/continuity_analysis.py"],
      setting="model_for_critique", need=lambda big: tokens_for(500), reply="NONE")
def _continuity(llm: Any, big: Any) -> Any:
    import copy
    from src.ai.continuity_analysis import ContinuityAnalyzer
    # Its reading with no model (about 4 s on this project) does not depend
    # on the model, so it is done once per project and replayed in each case.
    real = ContinuityAnalyzer._deterministic

    def once(self, section):
        kept = getattr(big, "_continuity_reading", None)
        if kept is None:
            real(self, section)
            mine = {k: v for k, v in self.__dict__.items() if k not in ("llm", "project")}
            kept = big._continuity_reading = copy.deepcopy((mine, section.__dict__))
        self.__dict__.update(copy.deepcopy(kept[0]))
        section.__dict__.update(copy.deepcopy(kept[1]))
    with patched((ContinuityAnalyzer, "_deterministic", once)):
        return ContinuityAnalyzer(big.project, llm).run()


@task("voice reading", "critique", ["src/ai/voice_profile.py"],
      setting="model_for_critique (voice_profile)", need=lambda big: tokens_for(250),
      about=lambda big: __import__("src.ai.voice_profile", fromlist=["x"]).voice_sample(
          big.project))
def _voice_read(llm: Any, big: Any) -> Any:
    from src.ai import voice_profile
    return voice_profile.read_voice(llm, voice_profile.voice_sample(big.project),
                                    compact=compact(llm))


@task("voice naming", "critique", ["src/ai/voice_naming.py"],
      setting="the voice model (voice_naming.model_if_ready)", need=lambda big: 60,
      reply="NAME: Salt and lantern\nWHY: plain")
def _voice_name(llm: Any, big: Any) -> Any:
    from src.ai import voice_naming as vn
    samples = [big.chapter(n).content[:4000] for n in (2, 5, 9, 14)]
    return vn.ask(llm, vn.naming_prompt(samples, compact=compact(llm)), wait=0)


@task("word suggestions", "drafting", ["src/ai/word_suggest.py"],
      setting="model_for_writing (word_suggest.get_llm)", need=lambda big: tokens_for(8 * 3),
      reply="1. dim\n2. faint\n3. wan")
def _words(llm: Any, big: Any) -> Any:
    from src.ai import word_suggest as ws
    para = big.long.content.split("\n\n")[3]
    w = para.split()[3]
    at = para.find(w)
    return ws.suggest(llm, w.strip('",.?'), ws.sentence_around(para, at, at + len(w)), 8)


@task("passage pick", "drafting", ["src/ai/passage_pick.py"],
      setting="the chat's model", about=lambda big: big.long.content,
      need=lambda big: 60, reply='"By evening the tide had"')
def _pick(llm: Any, big: Any) -> Any:
    from src.ai import passage_pick
    return passage_pick.ask(llm, big.long.content, "Rewrite the bit where the ledger is "
                            "found, near the start.", big.project)


# ═════════════════════════ Drafting and revising ═══════════════════════

BEAT_WORDS = 400
N_BEATS = 8
DRAFTED = 4               #: the chapter drafted (the voice is measured on those before)


def _prose_reply(words: int = 300):
    """A writing model's reply: prose, each beat marked when asked."""
    def reply(prompt: str, system: Any = None, n: int = 0) -> str:
        import re
        body = ("The tide turned at Greywater and Mara Penhallow carried the lantern down the "
                "stair. ") * max(1, words // 14)
        marks = re.findall(r"\[\[beat (\d+)\]\]", prompt or "")
        if marks:
            return "\n\n".join(f"[[beat {m}]]\n{body}" for m in dict.fromkeys(marks))
        return body
    return reply


def _beats(big: Any) -> List[Dict[str, Any]]:
    names = [c.name for c in big.project.characters]
    return [{"id": f"x{i}", "text": f"Beat {i + 1}: {names[i % 6].split()[0]} at the quay",
             "description": "Something is found and something is lost. " * 3,
             "people": [names[i % 6], names[(i + 1) % 6]], "place": "Greywater",
             "time": "night", "marks": ["complicates"], "words": BEAT_WORDS,
             "payoff": i == N_BEATS - 1, "outcome": "", "leaves": "the lantern lit"}
            for i in range(N_BEATS)]


#: The payoff the writer agrees in a drafting session: the writer's own words,
#: kept in the session beside the project, not the app's (S.15; the standard's
#: ``material`` counts them as the project's).
PAYOFF = {"turns": "Mara goes from trusting the ledger to knowing it lies",
          "moment": "she reads the last page", "pays": "the debt in chapter 7",
          "opens": "who wrote it"}


def _draft_session(big: Any, chapter: Any, agreed: bool = True) -> Any:
    from src.ai import draft_session as ds
    store = ds.Sessions(big.path)
    s = store.start(big.project, chapter)
    if agreed:
        s.agree_payoff(dict(PAYOFF))
        s.agree_outline(_beats(big))
        s.approve("Write it")
    return s


def _brief(big: Any, chapter: Any, llm: Any) -> Any:
    from src.ai.draft_brief import brief_for
    return brief_for(big.project, chapter, large=tier_of(llm) in ("large", "frontier"))


@task("draft: beat", "drafting", ["src/ai/draft_engine.py", "src/ai/model_room.py"],
      setting="model_for_writing (the chat's Write mode)", reply=_prose_reply(BEAT_WORDS),
      need=lambda big: tokens_for(BEAT_WORDS),
      via="draft_engine.Engine.run (the chat's drafting worker), one version a beat")
def _draft_beat(llm: Any, big: Any) -> Any:
    from src.ai import draft_engine as de
    ch = big.chapter(DRAFTED)
    return de.Engine(big.project, ch, _draft_session(big, ch), llm=llm, tier=tier_of(llm),
                     versions=1).run()


@task("draft: outline", "drafting", ["src/ai/draft_engine.py"],
      setting="model_for_writing", need=lambda big: tokens_for(N_BEATS * 120),
      reply=lambda p, s, n: json.dumps({"beats": _beats_reply()}))
def _outline(llm: Any, big: Any) -> Any:
    from src.ai import draft_engine as de
    ch = big.chapter(DRAFTED)
    s = _draft_session(big, ch, agreed=False)
    return de.outline(llm, _brief(big, ch, llm), s, tier=tier_of(llm))


def _beats_reply() -> List[Dict[str, Any]]:
    return [{"text": f"Beat {i}", "description": "Mara finds the ledger.", "people":
             ["Mara Penhallow"], "place": "Greywater", "time": "night", "words": 400}
            for i in range(1, 9)]


@task("draft: sharpen", "drafting", ["src/ai/draft_engine.py"], setting="model_for_writing",
      need=lambda big: tokens_for(40), reply="A sharper sentence.")
def _sharpen(llm: Any, big: Any) -> Any:
    from src.ai import draft_engine as de
    ch = big.chapter(DRAFTED)
    eng = de.Engine(big.project, ch, _draft_session(big, ch), llm=llm, tier=tier_of(llm),
                    versions=1)
    flat = " ".join(["It was a nice day and things were good.", "She felt sad about it.",
                     "Everything was fine and nothing was wrong."] * 6)
    return eng.sharpen(0, flat + "\n\n" + big.passage(BEAT_WORDS, 3))


@task("draft: mend", "drafting", ["src/ai/draft_engine.py"], setting="model_for_writing",
      need=lambda big: tokens_for(BEAT_WORDS), reply=_prose_reply(BEAT_WORDS),
      about=lambda big: big.passage(BEAT_WORDS, 3))
def _mend(llm: Any, big: Any) -> Any:
    from src.ai import draft_engine as de
    ch = big.chapter(DRAFTED)
    eng = de.Engine(big.project, ch, _draft_session(big, ch), llm=llm, tier=tier_of(llm),
                    versions=1)
    from src.ai import draft_checks as dc
    v = de.Version(text=big.passage(BEAT_WORDS, 3),
                   findings=[dc.Finding("name", dc.FIX, "Zebedee", "Zebedee is not in the "
                                        "project: use a name the project has.")])
    return eng.revise(0, v)


@task("draft: ideas for the chapter", "drafting", ["src/ai/draft_ideas.py"],
      setting="model_for_writing", need=lambda big: tokens_for(5 * 60),
      reply=json.dumps({"ideas": []}))
def _ideas(llm: Any, big: Any) -> Any:
    from src.ai import draft_ideas
    ch = big.chapter(DRAFTED)
    return draft_ideas.for_chapter(llm, _brief(big, ch, llm), _draft_session(big, ch, False),
                                   tier=tier_of(llm))


@task("draft: ideas for the story", "drafting", ["src/ai/draft_ideas.py"],
      setting="model_for_writing", need=lambda big: tokens_for(3 * 60),
      reply=json.dumps({"ideas": []}))
def _story_ideas(llm: Any, big: Any) -> Any:
    from src.ai import draft_ideas
    ch = big.chapter(DRAFTED)
    return draft_ideas.for_story(big.project, ch, llm, _draft_session(big, ch, False),
                                 tier=tier_of(llm))


@task("draft: interview", "drafting", ["src/ai/draft_interview.py"],
      setting="model_for_writing", need=lambda big: tokens_for(250),
      reply=json.dumps({"questions": []}))
def _draft_interview(llm: Any, big: Any) -> Any:
    from src.ai import draft_interview as di
    ch = big.chapter(DRAFTED)
    iv = di.Interview(_brief(big, ch, llm), _draft_session(big, ch, False), tier=tier_of(llm))
    r = iv.next_round(llm)
    iv.read("Mara finds the ledger and Jonah lies about it; it ends at the quay. " * 4, llm)
    return r


@task("draft: way (write again)", "drafting", ["src/ai/draft_ask.py"],
      # one sentence a request, around the [GAP], by design: no passage to read whole
      setting="model_for_writing", need=lambda big: tokens_for(60),
      reply=_prose_reply(BEAT_WORDS))
def _write_again(llm: Any, big: Any) -> Any:
    from src.ai import draft_ask, draft_prompts
    own = "\n\n".join(c.content for c in big.novel[:6])
    system = draft_prompts.system("draft.beat", tier_of(llm), big.project, task="long_form")
    return draft_ask.write_again(llm, big.passage(BEAT_WORDS, 30), own, system,
                                 barred=["suddenly"])


@task("beat questions", "drafting", ["src/ai/beat_questions.py"],
      setting="model_for_writing", need=lambda big: tokens_for(3 * 25),
      reply="1. Who holds the lantern?\n2. Where is Jonah?\n3. What is lost?")
def _beat_q(llm: Any, big: Any) -> Any:
    from src.ai import beat_questions
    return beat_questions.ask(llm, _beats(big)[2], 3, N_BEATS, context=big.story_so_far)


@task("beat reshape", "drafting", ["src/ai/beat_reshape.py"], setting="model_for_writing",
      need=lambda big: tokens_for(150), reply=json.dumps({"kind": "none"}))
def _reshape(llm: Any, big: Any) -> Any:
    from src.ai import beat_reshape
    return beat_reshape.read(llm, _beats(big)[2], 3, "Make Jonah arrive first and take the "
                             "lantern; then Mara follows him down.")


@task("beat seams", "drafting", ["src/ai/beat_seams.py"], setting="model_for_writing",
      need=lambda big: tokens_for(250), reply=_prose_reply(200))
def _seams(llm: Any, big: Any) -> Any:
    from src.ai import beat_seams
    a, b = big.passage(400, 12), big.passage(400, 13)
    whole = a + "\n\n" + b
    seams = beat_seams.find(whole, [a, b])
    seam = seams[0] if seams else beat_seams.Seam(0, len(a) - 300, len(a) + 300,
                                                   whole[len(a) - 300:len(a) + 300])
    return beat_seams.smooth(llm, seam, context=big.story_so_far)


@task("beat talk", "drafting", ["src/ai/beat_talk.py", "src/ai/talk.py"],
      setting="model_for_writing", need=lambda big: tokens_for(200),
      reply=json.dumps({"step": "ask", "question": "Who holds the lantern?"}))
def _beat_talk(llm: Any, big: Any) -> Any:
    from src.ai import beat_talk, talk
    turns = [talk.Turn("writer" if i % 2 == 0 else "model", t["content"])
             for i, t in enumerate(big.chat[-12:])]
    return beat_talk.step(llm, _beats(big)[2], 3, N_BEATS, big.story_so_far, turns, most=6)


@task("scene moment", "drafting", ["src/ai/scene_brief.py"], setting="model_for_writing",
      need=lambda big: tokens_for(80), reply="Mara stands at the quay with the lantern.",
      about=lambda big: big.long.content[-6000:])
def _moment(llm: Any, big: Any) -> Any:
    from src.ai import scene_brief
    return scene_brief.moment_summary(llm, big.long, big.long.content, ["Mara Penhallow"],
                                      refresh=True)


@task("plan from what was told", "drafting", ["src/ai/plan_told.py"],
      setting="model_for_writing", need=lambda big: tokens_for(N_BEATS * 40),
      reply=json.dumps({"beats": []}), about=lambda big: big.passage(500, 20))
def _plan_told(llm: Any, big: Any) -> Any:
    from src.ai import plan_told
    from src.models import project_kind as pk
    label = f"{pk.word(big.project, 'chapter', capital=True)} 31"   # the app's (S.15): host.word()
    return plan_told.read(llm, big.passage(500, 20), label,
                          known=[c.name for c in big.project.characters],
                          tier=tier_of(llm), story=big.story_so_far)


def _notes(big: Any, chapter: Any, n: int = 8) -> List[Any]:
    from src.ai import revise_notes as rn
    out = []
    for s in _sentences(chapter.content, 80)[::10][:n]:
        out.append(rn.from_writer(f'Make this plainer: "{s}"', chapter.content))
    return out


@task("revise: chapter", "drafting", ["src/ai/revise_engine.py"],
      setting="model_for_writing", need=lambda big: tokens_for(250),
      reply=lambda p, s, n: p.split("THE PASSAGE:\n", 1)[-1][:2000])
def _revise(llm: Any, big: Any) -> Any:
    from src.ai import revise_engine as re_, revise_notes as rn, revise_session as rs
    ch = big.long
    notes = _notes(big, ch)
    st = rs.Sessions(big.path)
    s = st.start(ch)
    s.set_notes(notes, rn.text_hash(ch.content))
    s.set_plan([x.id for x in notes if x.located])
    s.approve("Revise it")
    return re_.Engine(big.project, ch, s, llm=llm, tier=tier_of(llm), versions=1).run()


@task("revise: notes from a report", "drafting", ["src/ai/revise_notes.py"],
      setting="model_for_writing", need=lambda big: tokens_for(10 * 40),
      reply="NONE", about=lambda big: big.report)
def _revise_notes(llm: Any, big: Any) -> Any:
    from src.ai import revise_notes as rn
    return rn.by_model(llm, big.report * 6, big.long.content, tier_of(llm), project=big.project)


@task("revise: talk", "drafting", ["src/ai/revise_talk.py"], setting="model_for_writing",
      need=lambda big: tokens_for(80), reply="It slows the scene; keep the lantern.")
def _revise_talk(llm: Any, big: Any) -> Any:
    from src.ai import revise_talk as rt
    notes = _notes(big, big.long)
    t = rt.Talk(notes, tier=tier_of(llm), text=big.long.content, project=big.project)
    return t.answer(notes[0], "Why does this matter, and what would you keep?", llm)


def _ref(big: Any, words: int = 220) -> Any:
    from src.ai import passage_ref as pr
    text = big.long.content
    passage = big.passage(words, 7)
    return pr.at(text, 0, len(passage), "place")


for _kind, _need in (("rephrase", 220 * 3), ("revise", 220), ("suggest", 300)):
    task(f"passage: {_kind}", "drafting", ["src/ai/passage_work.py"],
         setting="model_for_writing", need=(lambda n: lambda big: tokens_for(n))(_need),
         reply=_prose_reply(220), about=lambda big: big.passage(220, 7))(
        (lambda k: lambda llm, big: __import__("src.ai.passage_work", fromlist=["x"]).run(
            big.project, big.long, _ref(big), k, "plainer", llm=llm, tier=tier_of(llm),
            text=big.long.content))(_kind))


@task("rephrase: chat turn", "drafting", ["src/ai/rewrite_chat.py"],
      setting="model_for_writing", need=lambda big: tokens_for(300),
      reply="REPLY: Here it is.\nVERSION: The tide turned.")
def _rewrite_chat(llm: Any, big: Any) -> Any:
    from src.ai import rewrite_chat as rc
    passage = big.passage(300, 7)
    versions = [(f"Option {i}", passage[:900]) for i in range(6)]
    turns = [rc.ChatTurn(role="author" if i % 2 == 0 else "editor", text=t["content"])
             for i, t in enumerate(big.chat[-10:])]
    context = [("Scene", big.long.content[:3000]), ("Characters", big.project.ai_summary
                                                      .character_summary)]
    from src.ai.rephrasing_agent import RephrasingAgent      # S.23b: the window's own, as it sends
    return rc.chat_turn(llm, system=RephrasingAgent.REPHRASE_SYSTEM,
                        context=context, passage=passage, versions=versions, turns=turns,
                        message="Make the second one plainer.",
                        job="rephrase.window")      # S.21: the window's, as the window says


#: The system line this builder gave until S.23b, an invented one: the stored
#: copies of X.9 to X.13 (``tests/data/x9_requests_before.json`` and the
#: like) were made with it (round 297).
CHAT_TURN_SYSTEM_BEFORE = "You help a writer choose and refine rewrites."


@contextlib.contextmanager
def as_recorded(name: str) -> Iterator[None]:
    """Give task ``name``'s builder the input it had when the stored copies
    were made, so a copy still proves the app sends what it sent: the chat
    turn's builder its line from before S.23b (nothing else differs)."""
    if name != "rephrase: chat turn":
        yield
        return
    from src.ai.rephrasing_agent import RephrasingAgent
    now = RephrasingAgent.REPHRASE_SYSTEM
    RephrasingAgent.REPHRASE_SYSTEM = CHAT_TURN_SYSTEM_BEFORE
    try:
        yield
    finally:
        RephrasingAgent.REPHRASE_SYSTEM = now


# ═════════════════════════ The chat, the plot, the world ═══════════════

_APP: Any = None      #: the Qt application, held for as long as the sweep runs


def _qapp() -> Any:
    global _APP
    from PyQt6.QtWidgets import QApplication
    _APP = QApplication.instance() or QApplication([])
    return _APP


#: The writer's questions to the chats (S.16: the standard's ``material`` counts
#: them as the writer's words, with :data:`ASKED`).
CHAT_ASKS = (("general", "What does Odile want from Mara at the Weir House?"),
             ("chapter_focus", "Does this chapter's middle drag? What would you cut?"),
             ("plot", "Where should the ledger reveal go in act two?"),
             ("worldbuilding", "How does the Quay Watch police the salt trade?"),
             ("writer", "Write the next beat: Mara opens the ledger at the quay."))
for _mode, _msg in CHAT_ASKS:
    task(f"chat: {_mode}", "chat", ["src/ui/main_window.py", "src/ai/project_lookup.py",
                                    "src/ai/chat_fit.py"],
         setting={"writer": "model_for_rephrase (Write mode)", "chapter_focus":
                  "model_for_plot", "plot": "model_for_plot"}.get(_mode, "model_for_general"),
         need=lambda big: tokens_for(400), searches=True,
         reply="Here is what the project says.",
         via="MainWindow._build_chat_context on a stand-in, then ChatWorker.run in this "
             "thread")(
        (lambda m, q: lambda llm, big: (_qapp(), __import__(
            "tests.fits.chat_stand", fromlist=["x"]).ask(llm, big, m, q))[1])(_mode, _msg))


def _lookup_reply(prompt: str, system: Any = None, n: int = 0) -> str:
    """The first answer asks the project (the search tools); later ones answer."""
    if n == 1:
        return ('<lookup_character>{"name": "Odile Kitto"}</lookup_character>\n'
                '<lookup_worldbuilding>{"query": "salt trade"}</lookup_worldbuilding>\n'
                '<search_project>{"query": "the ledger at the Weir House"}</search_project>')
    return "Odile wants the ledger back."


@task("chat: search tools", "chat", ["src/ai/project_lookup.py", "src/ui/main_window.py"],
      setting="model_for_general", need=lambda big: tokens_for(400), searches=True,
      reply=_lookup_reply,
      via="ChatWorker.run with run_with_lookups: the model asks, the project answers")
def _chat_lookups(llm: Any, big: Any) -> Any:
    from tests.fits import chat_stand
    _qapp()
    return chat_stand.ask(llm, big, "general", "What does Odile want from Mara, and what does "
                          "the salt trade have to do with it?")


@task("research brief", "chat", ["src/ai/research_agent.py"],
      setting="model_for_research", need=lambda big: tokens_for(450), searches=True,
      reply="BRIEF: the salt trade.")
def _research(llm: Any, big: Any) -> Any:
    from src.ai.research_agent import ResearchAgent
    from tests.fits import chat_stand
    ctx = chat_stand.context(big, big.chapter(12), "writer", "Write the next beat at the quay.")
    return ResearchAgent(llm).research("Write the next beat: Mara opens the ledger at the quay.",
                                       ctx)


@task("search summary (older index)", "chat", ["src/ai/rag_system.py"],
      setting="the index's own model", need=lambda big: tokens_for(250), searches=True,
      reply="A summary.")
def _rag_summary(llm: Any, big: Any) -> Any:
    from src.ai.rag_system import RAGSystem
    return RAGSystem(big.project, llm).summarize_context("the ledger at the Weir House", 8)


LF_ASK = "Write this chapter in full from its plan."          #: the writer's instructions


@task("older long-form writer: plan", "drafting", ["src/ai/long_form_writer_agent.py"],
      setting="model_for_writing (LongFormWriterWorker)", need=lambda big: tokens_for(900),
      reply=lambda p, s, n: json.dumps({"chapter_synopsis": "x", "plot_points": [
          {"title": f"Beat {i}", "description": "Mara at the quay.", "target_words": 350}
          for i in range(6)]}),
      via="LongFormWriterAgent.plan_chapter (MainWindow's LongFormWriterWorker)")
def _lf_plan(llm: Any, big: Any) -> Any:
    from src.ai.long_form_writer_agent import LongFormWriterAgent
    return LongFormWriterAgent(llm, big.project).plan_chapter(
        big.chapter(12), LF_ASK,
        existing_text=big.chapter(12).content)


@task("older long-form writer: write", "drafting",
      ["src/ai/long_form_writer_agent.py", "src/ai/project_lookup.py"],
      setting="model_for_writing (LongFormWriterWorker)", need=lambda big: tokens_for(350),
      reply=_prose_reply(350), searches=True,
      via="LongFormWriterAgent.execute_plan on a plan of six beats")
def _lf_write(llm: Any, big: Any) -> Any:
    from src.ai.long_form_writer_agent import (ChapterWritingPlan, LongFormWriterAgent,
                                               WritingPlotPoint)
    agent = LongFormWriterAgent(llm, big.project)
    plan = ChapterWritingPlan(chapter_title=big.chapter(12).title,
                              plot_points=[WritingPlotPoint(title=f"Beat {i}",
                                                            description="Mara at the quay.")
                                           for i in range(6)])
    return agent.execute_plan(plan, prior_text=big.chapter(11).content)


@task("world: strengthen a field", "chat", ["src/ai/field_synthesizer.py"],
      setting="model_for_worldbuilding (field_synthesizer.get_llm_client)",
      need=lambda big: tokens_for(4 * 20), reply="The guild keeps the lanterns.",  # 2-4 sentences
      searches=True,
      via="field_synthesizer.synthesize_field (Strengthen, Analyze and enrich)")
def _synth(llm: Any, big: Any) -> Any:
    from src.ai.field_synthesizer import synthesize_field
    f = big.project.worldbuilding.factions[0]
    evidence = "\n".join(_sentences(big.long.content, 60))
    return synthesize_field(f.name, "faction", "description", evidence,
                            big.project.worldbuilding.history, f.description, llm_client=llm)


@task("world: character profile", "chat", ["src/ai/field_synthesizer.py"],
      setting="model_for_characters", need=lambda big: tokens_for(300),
      reply="PERSONALITY: Guarded and kind.\nPHYSICAL: Tall.\nBACKSTORY: Grew up at the quay.\nBASELINE: weary",
      via="field_synthesizer.synthesize_character_profile (not reached from a screen today)")
def _synth_char(llm: Any, big: Any) -> Any:
    from src.ai.field_synthesizer import synthesize_character_profile
    c = big.project.characters[0]
    return synthesize_character_profile(c.name, [(big.long.title, x) for x in
                                                 _sentences(big.long.content, 200)],
                                        big.project.worldbuilding.history, {}, llm_client=llm)


@task("rephrase window", "drafting", ["src/ai/rephrasing_agent.py", "src/ai/rephrase_fit.py"],
      setting="model_for_rephrase", need=lambda big: tokens_for(220 * 4),
      reply=lambda p, s, n: "\n".join(f"{i}. The tide turned at Greywater." for i in range(1, 5)),
      about=lambda big: big.passage(220, 7),
      via="RephrasingAgent.rephrase (the Rephrase window's worker)")
def _rephrase_window(llm: Any, big: Any) -> Any:
    from src.ai.rephrasing_agent import RephraseStyle, RephrasingAgent
    agent = RephrasingAgent(llm_client=llm, project=big.project)
    return agent.rephrase(big.passage(220, 7), styles=list(RephraseStyle)[:4],
                          context=big.long.content[:6000], num_options=4)


def _rephrase_stand(llm: Any, big: Any) -> Any:
    from src.ui.rephrase_dialog import RephraseDialog
    from types import SimpleNamespace as NS
    passage = big.passage(220, 7)
    meths = {n: getattr(RephraseDialog, n) for n in (
        "_detect_speaker_for_rephrase", "_detect_multi_speaker_attributions",
        "_build_character_context_from_obj", "_get_or_build_llm") if hasattr(RephraseDialog, n)}

    def rest(self: Any, name: str) -> Any:
        # S.23b: what else the dialog's own lines reach for once a real
        # model names a speaker (its voice fields, its lines of dialogue).
        got = getattr(RephraseDialog, name)              # AttributeError as before
        return got.__get__(self) if callable(got) and not isinstance(got, type) else got
    meths["__getattr__"] = rest
    s = type("Stand", (), meths)()
    s.agent = NS(llm_client=llm)
    s.chapter_content, s.original_text = big.long.content, passage
    s.surrounding_before, s.surrounding_after = "", big.long.content[len(passage):][:2000]
    s.project = big.project
    s.detect_status_label = NS(setText=lambda *_a: None, setVisible=lambda *_a: None)
    return s


@task("rephrase window: who speaks", "drafting", ["src/ui/rephrase_dialog.py"],
      setting="model_for_rephrase", need=lambda big: tokens_for(100),
      reply="Mara Penhallow: plain, wary.",
      via="RephraseDialog._detect_speaker_for_rephrase and _detect_multi_speaker_"
          "attributions on a stand-in dialog")
def _speaker(llm: Any, big: Any) -> Any:
    s = _rephrase_stand(llm, big)
    return (s._detect_speaker_for_rephrase(), s._detect_multi_speaker_attributions())


# ── The Video Studio (S.9: X.1 (a), B (f)) ───────────────────────────

_SCENE = {"name": "The lamp goes out", "description": "Mara sees the dark.",
          "prompt": "A dark harbour stair, lamplight failing.", "character_refs": ["Mara"]}
_ACTION = {"name": "Mara lifts the lantern", "description": "She raises it.",
           "character_refs": ["Mara"], "location_refs": [], "scenery_details": "wet stone",
           "prose_excerpt": ""}


def _scenes_reply(prompt: str, system: Any, n: int) -> str:
    import re as _re
    m = _re.search(r"Produce (\d+) scenes", prompt)
    k = int(m.group(1)) if m else max(1, len(_re.findall(
        r"^  \d+\. ", prompt.split("For each beat, produce", 1)[0], _re.M)))
    return json.dumps({"scenes": [dict(_SCENE, name=f"Scene {i}") for i in range(k)]})


def _studio_said(result: Any) -> str:
    """The result with the lines the Studio shows after it."""
    from src.video_studio import studio_requests
    return f"{result!r}"[:400] + " " + " ".join(studio_requests.take_lines())


def _studio_rag(big: Any) -> Any:
    from src.ai.retrieval import index
    return index.for_project(big.project)


def _studio_card(big: Any) -> Any:
    from src.video_studio.models import Scene
    ch = big.chapter(9)
    return Scene(name="The bell on the quay", description=" ".join(ch.content.split()[:60]),
                 prompt="A drowned harbour stair at dusk, a woman with a lantern.",
                 chapter_id=ch.id, character_refs=[c.name for c in big.project.characters[:4]])


_DIRECTOR = "src/video_studio/ai_director.py"
_REQUESTS = "src/video_studio/studio_requests.py"
_STUDIO_MODEL = "the Studio's model (the window's llm provider)"


@task("studio: fill from a chapter", "studio", [_DIRECTOR, _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: 12 * 230, about=lambda big: big.long.content, reply=_scenes_reply,
      searches=True, via="ai_director.generate_scenes_for_chapter, twelve scenes from the prose",
      marks=("You are a video-storyboard director. Given a chapter", "Output schema (JSON):",
             "Each scene needs:", '"character_refs": ["...", "..."]'))
def _studio_fill(llm: Any, big: Any) -> Any:
    from src.video_studio import ai_director as ad
    return _studio_said(len(ad.generate_scenes_for_chapter(
        big.long, big.project, llm=llm, rag_system=_studio_rag(big), scene_count=12,
        prefer_planned_beats=False)))


@task("studio: fill from the plan", "studio", [_DIRECTOR, _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: 20 * 230, about=lambda big: big.long.content, reply=_scenes_reply,
      searches=True, via="ai_director.generate_scenes_for_chapter, twenty planned beats",
      marks=("The writer has already planned the scenes", "Output schema (JSON):",
             "For each beat, produce:", '"character_refs": ["...", "..."]'))
def _studio_beats(llm: Any, big: Any) -> Any:
    from src.models.project import StoryEvent
    from src.video_studio import ai_director as ad
    ch = big.long
    was = ch.planning.events
    ch.planning.events = [StoryEvent(id=f"sb{i}", text=f"Beat {i} at the quay",
                                     description="The tide turns and someone speaks.", order=i)
                          for i in range(20)]
    try:
        return _studio_said(len(ad.generate_scenes_for_chapter(
            ch, big.project, llm=llm, rag_system=_studio_rag(big))))
    finally:
        ch.planning.events = was


@task("studio: rewrite a card", "studio", [_DIRECTOR, _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: tokens_for(180), reply=json.dumps(_SCENE), searches=True,
      via="ai_director.rewrite_scene (the card's Ask AI to improve)",
      marks=("You refine a single scene description", "Instruction from author: Make it night.",
             "Return JSON only."))
def _studio_rewrite(llm: Any, big: Any) -> Any:
    from src.video_studio import ai_director as ad
    return _studio_said(ad.rewrite_scene(_studio_card(big), big.chapter(9), big.project, llm,
                                         _studio_rag(big), "Make it night.").name)


@task("studio: a card's actions", "studio", [_DIRECTOR, _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: 8 * 190, about=lambda big: big.long.content,
      reply=json.dumps({"actions": [_ACTION] * 4}), searches=True,
      via="ai_director.extract_actions_from_scene (the card's AI extract)",
      marks=("breaking ONE scene", "Output schema (JSON):", "prose_excerpt: VERBATIM"))
def _studio_actions(llm: Any, big: Any) -> Any:
    from src.video_studio import ai_director as ad
    return _studio_said(len(ad.extract_actions_from_scene(
        _studio_card(big), big.long.content, big.project, llm, _studio_rag(big))))


@task("studio: enrich an action", "studio", [_DIRECTOR, _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: tokens_for(200), reply=json.dumps(_ACTION), searches=True,
      via="ai_director.enrich_action_with_graphrag (the action's AI: enrich)",
      marks=("enriching ONE action's", "Output schema (JSON):", "Return an enriched description"))
def _studio_enrich(llm: Any, big: Any) -> Any:
    from src.video_studio import ai_director as ad
    from src.video_studio.models import SceneAction
    card = _studio_card(big)
    act = SceneAction(name="She lifts the lantern", description="Mara lifts it.",
                      character_refs=card.character_refs, prose_excerpt=big.passage(120, 9))
    return _studio_said(ad.enrich_action_with_graphrag(act, card, big.project, llm,
                                                       _studio_rag(big)))


def _studio_prompt(big: Any) -> str:
    from src.video_studio import ai_director as ad
    return big.passage(700, 9) + "\n\n" + ad._summarize_characters(
        big.project, [c.name for c in big.project.characters[:3]])


for _target in ("image", "video"):
    @task(f"studio: refine the prompt ({_target})", "studio", [_DIRECTOR, _REQUESTS],
          setting=_STUDIO_MODEL, need=lambda big: tokens_for(220), about=_studio_prompt,
          reply="A dark harbour stair.", via="ai_director.refine_visual_prompt",
          marks=("You are an expert at writing prompts", "SOURCE DETAIL:"))
    def _studio_refine(llm: Any, big: Any, target: str = _target) -> Any:
        from src.video_studio import ai_director as ad
        return _studio_said(ad.refine_visual_prompt(_studio_prompt(big), target, llm))


@task("studio: find the passage", "studio",
      ["src/ui/video_studio/chapter_text_picker.py", _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: tokens_for(350), about=lambda big: big.long.content, reply="NONE",
      via="chapter_text_picker._ask_llm_to_find_passage (Find the scene in the chapter)",
      marks=("You are a story editor pinpointing", "output exactly: NONE",
             "Return the exact prose passage"))
def _studio_passage(llm: Any, big: Any) -> Any:
    from src.ui.video_studio import chapter_text_picker as ctp
    return _studio_said(ctp._ask_llm_to_find_passage(llm, _studio_card(big), big.long.content))


@task("studio: action summary", "studio",
      ["src/ui/video_studio/chapter_text_picker.py", _REQUESTS], setting=_STUDIO_MODEL,
      need=lambda big: tokens_for(90), about=lambda big: big.long.content,
      reply="Mara lifts the lantern.",
      via="chapter_text_picker._ask_llm_for_action_summary (the chosen text's summary)",
      marks=("You write 2-3 sentence scene-action summaries", "Summarize as scene action."))
def _studio_summary(llm: Any, big: Any) -> Any:
    from src.ui.video_studio import chapter_text_picker as ctp
    return _studio_said(ctp._ask_llm_for_action_summary(llm, big.long.content))


@task("studio: card chat", "studio", ["src/ui/video_studio/conversation_panel.py", _REQUESTS],
      setting=_STUDIO_MODEL, need=lambda big: tokens_for(260), reply="Keep it wide.",
      via="conversation_panel._ConversationWorker, the thirtieth turn, on a stand-in panel",
      marks=("You are an AI creative director", "RULES:", "wrap it in triple backticks"))
def _studio_chat(llm: Any, big: Any) -> Any:
    from types import SimpleNamespace as NS
    from src.ui.video_studio.conversation_panel import (
        CreativeConversationPanel, _ConversationWorker)
    from src.video_studio import ai_director as ad
    ctx = {"name": "The bell", "description": big.passage(60, 9), "prompt": big.passage(80, 9),
           "character_details": ad._summarize_characters(big.project),
           "setting_details": big.passage(300, 8), "style": "Ink and wash",
           "source_prose": big.passage(200, 9)}
    system = CreativeConversationPanel._build_system_prompt(
        NS(_context=ctx, _context_mode="scene"))
    turns = [dict(t) for t in big.chat[-29:]]
    while turns and turns[-1]["role"] == "user":
        turns.pop()
    w = _ConversationWorker(lambda: llm, turns + [
        {"role": "user", "content": "Make the light colder, and keep Mara in the frame."}], system)
    w.run()
    return " ".join(w.lines)


@task("studio: slide assistant", "studio", ["src/ui/video_studio/slide_agent_panel.py",
                                            _REQUESTS],
      setting=_STUDIO_MODEL, need=600, reply="Done.",
      via="slide_agent_panel._AgentWorker, a deck of ninety slides and six earlier turns",
      marks=("You are a slide-deck editing assistant", "add_title_card",
             "answer WITHOUT a JSON block"))
def _studio_slides(llm: Any, big: Any) -> Any:
    from src.ui.video_studio.slide_agent_panel import _AgentWorker
    from src.video_studio import slide_agent
    from src.video_studio.models import SlideDeckProject, SlideGroup, SlidePage
    deck = SlideDeckProject(name="The Tape, slides")
    for g in range(9):
        group = SlideGroup(name=f"Part {g + 1}")
        for i in range(10):
            page = SlidePage(label=f"The quay at dusk, view {g * 10 + i + 1}",
                             duration_seconds=4.0, group_id=group.id)
            group.page_ids.append(page.id)
            deck.pages.append(page)
        deck.groups.append(group)
    hist = ""
    for t in big.chat[-6:]:
        hist += f"\n{'User' if t['role'] == 'user' else 'Assistant'}: {t['content']}"
    prompt = (hist + "\nUser: Caption slide 2 'The alley'.").strip()
    w = _AgentWorker(lambda: llm, prompt, slide_agent.build_agent_system_prompt(deck))
    w.run()
    return " ".join(w.lines)


@task("studio: export tip", "studio", ["src/ui/video_studio/slide_editor_dialog.py", _REQUESTS],
      setting=_STUDIO_MODEL, need=lambda big: tokens_for(80), reply="Aim for 80 MB.",
      via="SlideEditorDialog._maybe_llm_recommend on a stand-in dialog",
      marks=("You are helping polish a narrated slide-deck video.", "Be concise."))
def _studio_tip(llm: Any, big: Any) -> Any:
    from types import SimpleNamespace as NS
    from src.ui.video_studio.slide_editor_dialog import SlideEditorDialog
    return SlideEditorDialog._maybe_llm_recommend(
        NS(_llm_provider=llm, _deck=NS(groups=[1, 2, 3])), 90.0, 60.0)


# ── The last screens: plot tab, chapter planner, word, canon, chats, export ──

PLOT_Q = "Where does the harbour subplot stall, and what should happen in chapter 13?"
PLANNER_ASK = "What is missing from this chapter's middle?"
#: S.16: what the writer asks in the sweep's chats, the Plot tab, the planner and
#: the older long-form writer: the writer's words, never the app's (the batch's
#: rule 12; ``standard.material`` counts them as the project's).
ASKED = tuple(m for _m, m in CHAT_ASKS) + (PLOT_Q, PLANNER_ASK, LF_ASK)


@task("plot tab: discuss", "chat", ["src/ui/plot/plot_manager.py", "src/ai/plot_ask.py"],
      setting="model_for_plot", need=lambda big: tokens_for(600),
      reply="The harbour subplot stalls after chapter 9.",
      via="plot_manager._ask_plot_ai with MainWindow._build_plot_ai_context (the Plot tab's "
          "Discuss box)")
def _plot_discuss(llm: Any, big: Any) -> Any:
    from src.ai import task_llm
    from src.ui.plot import plot_manager as pm
    from tests.fits import chat_stand
    s = chat_stand.stand(big, big.chapter(12))
    ctx = s._build_plot_ai_context(PLOT_Q)
    if s._rag_system is not None:
        big._rag_system = s._rag_system
    history = [dict(t) for t in big.chat[-20:]]
    with patched((task_llm, "build_task_llm_override", lambda *a, **k: llm)):
        reply = pm._ask_plot_ai(PLOT_Q, history, ctx)
    # with the lines the Plot tab shows after the answer (_ai_on_done: chat_fit's "plot")
    from src.ai import chat_fit
    return "\n".join([reply] + chat_fit.take_lines("plot"))


class _SyncThreads:
    """``threading`` as the planner uses it, run in this thread."""

    class Thread:
        def __init__(self, target=None, daemon=None, **_kw):
            self._target = target

        def start(self):
            self._target()


@task("chapter planner: chat", "chat", ["src/ui/manuscript_editor.py",
                                        "src/ui/chapter_planner_widget.py"],
      setting="model_for_plot (task_model.chosen('plot'))", need=lambda big: tokens_for(600),
      reply="Add a beat where Mara reads the ledger.",
      about=lambda big: big.chapter(12).content,
      via="ChapterPlannerWidget._send_chat_message, its handler "
          "ChapterEditor._handle_planner_ai_request and context "
          "ChapterEditor._get_planner_context (Qt)")
def _planner_chat(llm: Any, big: Any) -> Any:
    from src.ai import task_model
    from src.ui import chapter_planner_widget as cpw
    from src.ui.manuscript_editor import ChapterEditor
    from tests.fits import chat_stand
    _qapp()
    ch = big.chapter(12)
    meths = {n: getattr(ChapterEditor, n) for n in (
        "_get_planner_context", "_handle_planner_ai_request", "_find_main_window",
        "_handle_local_model_request") if hasattr(ChapterEditor, n)}
    ed = type("EditorStand", (), meths)()
    ed.chapter, ed.project, ed._llm_client = ch, big.project, None
    ed._cached_main_window = chat_stand.stand(big, ch)
    w = cpw.ChapterPlannerWidget()
    got: List[Any] = []
    try:
        w.set_ai_handler(ed._handle_planner_ai_request)
        w.set_context_provider(ed._get_planner_context)
        w.set_chapter_content_provider(lambda: ch.content)
        w._ai_history = [dict(t) for t in big.chat[-12:]]
        from src.ai import chat_fit       # the reply, and the lines the planner shows after it
        w._ai_response_ready.connect(lambda r: got.append(
            "\n".join([r] + list(chat_fit._lines.get("planner", [])))))
        w.chat_input.setPlainText(PLANNER_ASK)
        with patched((cpw, "threading", _SyncThreads),
                     (task_model, "chosen", lambda *a, **k: llm)):
            w._send_chat_message()
    finally:
        w.deleteLater()
    return got[-1] if got else ""


@task("word suggestions: world words", "drafting", ["src/ui/world_word_dialog.py"],
      setting="model_for_rephrase (the World Word window's model)",
      need=lambda big: tokens_for(250),
      reply="SPEAKER: Mara Penhallow — she speaks\n1. brine — salt\n2. swell — sea",
      via="world_word_dialog._ThesaurusPipelineWorker._generate_suggestions (auto speaker)")
def _world_words(llm: Any, big: Any) -> Any:
    from src.ui.world_word_dialog import _ThesaurusPipelineWorker
    passage = big.passage(300, 7)
    words = passage.split()
    pick = words[len(words) // 2]
    passage = passage.replace(f" {pick} ", f" [{pick}] ", 1)
    chars = "\n".join(f"- {c.name}: {c.personality[:120]}" for c in big.project.characters)
    w = _ThesaurusPipelineWorker(llm, pick, passage, chars,
                                 [c.name for c in big.project.characters],
                                 big.project.worldbuilding.history[:1500], "", chapter_number=7)
    return w._generate_suggestions(None, None)


@task("canon: fill an element", "chat", ["src/ui/canon_add_dialog.py",
                                         "src/ai/canon_from_critique.py"],
      setting="model_for_characters / model_for_worldbuilding",
      need=lambda big: tokens_for(350),
      reply="DESCRIPTION: A quay of black stone.\nNOTES: Busy at dawn.",
      via="canon_add_dialog.CanonAddDialog.fill_with_ai's worker, replayed: "
          "canon_from_critique.build_prompt and the same generate_text call")
def _canon_fill(llm: Any, big: Any) -> Any:
    from src.ai import canon_from_critique as cc
    name = big.project.characters[0].name
    found = cc.passages(big.project, name)
    prompt = cc.build_prompt("character", name, found, "literary",
                             cc.known_names(big.project, "character"), "")
    reply = llm.generate_text(prompt, cc.system_for(big.project, llm), max_tokens=700,
                              temperature=0.4)
    return cc.parse_reply("character", reply)


@task("chats: compact", "chat", ["src/ui/chat_sessions_ui.py", "src/ai/chat_sessions.py",
                          "src/ai/compact_fit.py"],
      setting="model_for_general", need=lambda big: tokens_for(300),
      reply="Mara and the editor talked about the quay and the ledger.",
      via="chat_sessions_ui._summariser, as compact_now's worker calls chat_sessions.compact")
def _chats_compact(llm: Any, big: Any) -> Any:
    from src.ai import chat_sessions as cs, task_model
    from src.ui import chat_sessions_ui as ui
    with patched((task_model, "for_task", lambda *a, **k: llm)):
        summarise = ui._summariser()
        out, n, how = cs.compact([dict(t) for t in big.chat], summarise)
    return {"turns": out, "folded": n, "how": how}


@task("summary export: plot", "packages", ["src/export/summary_exporter.py"],
      setting="the Export Summary window's model", need=lambda big: tokens_for(200),
      reply="Mara keeps the harbour's ledger.",
      about=lambda big: _plot_text(big),
      via="ProjectSummarizer(AI_CLOUD).summarize, as SummaryExporter calls it for the plot")
def _summary_export(llm: Any, big: Any) -> Any:
    from src.export.summary_exporter import ProjectSummarizer, SummarizationMethod
    s = ProjectSummarizer(SummarizationMethod.AI_CLOUD)
    s.set_llm_client(llm)
    return s.summarize(_plot_text(big), 200, "main plot description")


def _plot_text(big: Any) -> str:
    return big.project.story_planning.main_plot



@task("read aloud: prepare for speech", "drafting", ["src/services/tts_service.py"],
      setting="the default model (Settings ▸ AI), when “improve read-aloud” is on",
      need=lambda big: tokens_for(len(big.long.content.split())),
      reply=lambda p, s, n: "The tide turned at Greywater.",
      about=lambda big: big.long.content,
      via="tts_service.enhance_text_for_speech, as Read Aloud calls it with the whole "
          "open chapter when nothing is selected")
def _read_aloud(llm: Any, big: Any) -> Any:
    from src.ai import llm_client
    from src.config import ai_config
    from src.services.tts_service import enhance_text_for_speech
    with patched((llm_client, "LLMClient", lambda *a, **k: llm),
                 (ai_config.AIConfig, "get_api_key", lambda self, p: "fits")):
        return enhance_text_for_speech(big.long.content, "")



@task("audio export: format for speech", "drafting", ["src/ui/export_audio_dialog.py"],
      setting="the default model (Settings ▸ AI), when “Format text for speech” is ticked",
      need=lambda big: tokens_for(len(_spoken_chunk(big).split())),
      reply=lambda p, s, n: p.split("\n\n", 1)[1],
      about=lambda big: _spoken_chunk(big),
      via="_ExportWorker._format_for_speech, for the longest piece an engine is given (the "
          "system voice's 5,000 characters)")
def _audio_export(llm: Any, big: Any) -> Any:
    from src.ai import llm_client
    from src.config import ai_config
    from src.ui.export_audio_dialog import _ExportWorker
    with patched((llm_client, "LLMClient", lambda *a, **k: llm),
                 (ai_config.AIConfig, "get_api_key", lambda self, p: "fits")):
        worker = _ExportWorker([], "system", "default", "", True, True)
        return worker._format_for_speech(_spoken_chunk(big))


def _spoken_chunk(big: Any) -> str:
    from src.ui.enhanced_text_editor import strip_markdown
    from src.ui.export_audio_dialog import _chunk_text
    return _chunk_text(strip_markdown(big.long.content), max_chars=5000)[0]



# ═════════════════ Files that send a request no builder drives ═════════════

#: Each with its reason. The test that nothing escapes fails on a file that
#: calls ``generate_text(`` and is neither driven by a builder nor here.
EXCLUDED: Dict[str, str] = {
    # the client and its wrappers: they pass a caller's request through
    "src/ai/llm_client.py": "the client itself; every builder's request passes through it",
    "src/ai/own_machines.py": "passes a request to the writer's other machine unchanged",
    "src/ai/task_server.py": "passes a request to a task's own server, or its fallback, unchanged",
    "src/ai/second_reading.py": "a wrapper that turns a model's error into an exception; the "
                                "critique builders' requests pass through it",
    "src/ai/book_check_job.py": "a wrapper that counts requests for the book check's progress; "
                                "the readiness and story check builders drive the requests",
    # never built in the app
    "src/ai/agent_suite.py": "AgentSuite is never constructed anywhere in the app (only "
                             "looked for by the model-delete clean-up), so its requests "
                             "cannot be sent",
    "src/ai/worldbuilding_agent.py": "reached only through AgentSuite, which the app never builds",
    "src/ui/another_way.py": "Show another way sends the chat's own request once more, already "
                             "fitted by the chat builders (the same prompt, history and length)",
    # pictures and training, not text for the writer
    "src/ai/image_generation_agent.py": "asks for a picture's prompt words, not text for the "
                                        "writer; the picture tools are outside phase X",
    "src/ui/dataset_curation_window.py": "the training tool's data curation, outside phase X "
                                         "(right_context.md: the writing tasks)",
    "src/ai/model_builder_agent.py": "the training tool's model builder, outside phase X",
    "src/data/corpus_adapters.py": "the training tool's corpus import, outside phase X",
}


# ═════════════════ Marks: strings from each task's instructions ═════════════

#: Two strings from the instructions and the format each task sends, read at a
#: million-token context at each tier (so nothing is cut) and checked at every
#: size: a mark missing from a smaller case is an instruction the fitting cut.
#: Tasks marked where they are registered are not repeated here.
MARKS: Dict[str, Any] = {
    'critique: pacing': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', '(MAJOR = load-bearing problem; MINOR = within tolerance,'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', '(MAJOR = load-bearing problem; MINOR = within tolerance,'), 'small': ('Genre: General Fiction — Balanced prose — varied rhythm, mix', '(MAJOR = load-bearing problem; MINOR = within tolerance,')},
    'critique: voice': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'small': ('Genre: General Fiction — Balanced prose — varied rhythm, mix', 'item if you cannot name a specific passage.')},
    'critique: tension': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'small': ('Genre: General Fiction — Balanced prose — varied rhythm, mix', 'item if you cannot name a specific passage.')},
    'critique: plot': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'small': ('item if you cannot name a specific passage.',)},
    'critique: dialog': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'small': ('Write a dialog report with these sections:', 'item if you cannot name a specific passage.')},
    'critique: style': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'small': ('Genre: General Fiction — Balanced prose — varied rhythm, mix', 'item if you cannot name a specific passage.')},
    'critique: canon': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage or canon element.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage or canon element.'), 'small': ('item if you cannot name a specific passage or canon element.',)},
    'critique: grammar': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'item if you cannot name a specific passage.'), 'small': ('DETERMINISTIC FINDINGS (treat as ground truth):', 'item if you cannot name a specific passage.')},
    'critique: character': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', '- [RECOMMEND] <Name> — <concrete action>'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', '- [RECOMMEND] <Name> — <concrete action>'), 'small': ('[VOICE] Mostly fits: "I would not presume, my lady." matches',)},
    'critique: worldbuilding': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', '- [RECOMMEND] <concrete action>'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', '- [RECOMMEND] <concrete action>'), 'small': ('FORMAT EXAMPLE (made-up elements, not from this book):', '[DIFFERS] Vorrel Span — page: "collapsed years ago"; record:')},
    'analyze: promises': ('You are a continuity editor ensuring consistency in storytel', '- Summary: [2-3 sentence summary of findings]'),
    'analyze: prose_fit': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'Name 2-3 published authors whose style this prose most resem'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'Name 2-3 published authors whose style this prose most resem'), 'small': ('Name 2-3 published authors whose style this prose most resem',)},
    'analyze: character_check': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'Provide 2-3 specific, actionable suggestions for improving c'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'Provide 2-3 specific, actionable suggestions for improving c'), 'small': ('CHARACTER PROFILES (reference only — use these to check cons', 'Provide 2-3 specific, actionable suggestions for improving c')},
    'analyze: plot_plan': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'Check whether this chapter works toward fulfilling any story'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'Check whether this chapter works toward fulfilling any story'), 'small': ('STORY PLAN (reference only — use to check alignment):', 'Check whether this chapter works toward fulfilling any story')},
    'analyze: hints': {'large': ('HOW TO PUT A FINDING (professional editing standards; they a', 'The single change most likely to lift this chapter, in two o'), 'mid': ('HOW TO PUT A FINDING (professional editing standards; they a', 'The single change most likely to lift this chapter, in two o'), 'small': ('The single change most likely to lift this chapter, in two o',)},
    'analyze: hook': ('You are an editor of video and podcast scripts. You judge wh', 'Answer exactly these three lines, nothing else:'),
    'analyze: claims': ('You are a fact-checker for a newspaper. You say which senten', 'Answer with one line per sentence that needs a source, nothi'),
    'promise check': ('You are a continuity editor ensuring consistency in storytel', '- Summary: [2-3 sentence summary of findings]'),
    'companion: judge notes': ('You are a quiet, precise writing companion. You only speak u', 'Write nothing else. If everything is fine, write only: NONE'),
    'companion: reader pass': ('Read it as a reader would and answer in exactly these sectio',),
    'companion: fix options': ("THE AUTHOR'S STYLE SHEET (their own rules — respect them):", 'Answer in exactly this format:'),
    'passage critique': ('HOW TO PUT A FINDING (professional editing standards; they a', '<a complete rewrite — rebuilt sentence by sentence: new stru'),
    'overly descriptive: passage': ("THE AUTHOR'S STYLE SHEET (their own rules — respect them):", 'VERDICT: overly descriptive | fine'),
    'overly descriptive: chapter': {'large': ('=== THE CHAPTER (look here for other statements too) ===', 'VERDICT: overly descriptive | fine'), 'mid': ('=== THE CHAPTER (look here for other statements too) ===', 'VERDICT: overly descriptive | fine'), 'small': ('Answer in exactly this format, one block per sentence:', 'VERDICT: overly descriptive | fine')},
    'overly descriptive: expand': ("THE AUTHOR'S STYLE SHEET (their own rules — respect them):", 'VERDICT: overly descriptive | fine'),
    'tests tab: pace': ('THE PASSAGE (paragraphs numbered):', 'SHAPE: BUILDS, FALLS, FLAT, WAVES or SPIKES'),
    'tests tab: knows': ("THE WRITER'S OWN NOTES ON WHO KNOWS WHAT:", "(KNOWS, DOESN'T KNOW and ASSUMES as many times as needed, up"),
    'tests tab: tone': ('THE PASSAGE (paragraphs numbered):', 'The list: tense, ominous, eerie, bleak, melancholy, wistful,'),
    'tests tab: pov': ('THE PASSAGE (paragraphs numbered):', 'If there are none, write: SLIP: NONE'),
    'tests tab: engage': {'large': ('THE PASSAGE (paragraphs numbered):', '(one LOST ME line for each, up to 3, or LOST ME: NONE)'), 'mid': ('THE PASSAGE (paragraphs numbered):', '(one LOST ME line for each, up to 3, or LOST ME: NONE)'), 'small': ('THE PASSAGE (paragraphs numbered):', '(one LOST ME line, or LOST ME: NONE)')},
    'tests tab: objections': ('You read an argued piece of writing (an op-ed, a column or an',
                              'WHERE: <the piece'),                        # Z.7
    'tests tab: hook': ('THE LINES (paragraphs numbered):', 'Answer in these lines, and nothing else:'),
    'tests tab: setups': ('THE PASSAGE (paragraphs numbered):', 'If there are none, write SETUP: NONE and PAYOFF: NONE.'),
    'tests tab: facts': ('THE PASSAGE (paragraphs numbered):',),
    'tests tab: wants': ('THE EXCHANGE (paragraphs numbered):', 'GETS IT: YES, NO, PARTLY or UNCLEAR'),
    'tests tab: senses': ('One line each, and nothing else:', '<number> | SIGHT, SOUND, SMELL, TASTE, TOUCH or FIGURE'),
    'tests tab: cold': {'large': ('THE PASSAGE (paragraphs numbered):', '(one UNCLEAR line for each, or UNCLEAR: NONE)'), 'mid': ('THE PASSAGE (paragraphs numbered):', '(one UNCLEAR line for each, or UNCLEAR: NONE)'), 'small': ('THE PASSAGE (paragraphs numbered):', '(at most three UNCLEAR lines, or UNCLEAR: NONE)')},
    'tests tab: emotion': {'large': ('WHAT IS KNOWN BEFORE THIS PASSAGE:', 'character feels, write FELT: flat | 0 and SHOWN BY: NONE. A'), 'mid': ('WHAT IS KNOWN BEFORE THIS PASSAGE:', 'character feels, write FELT: flat | 0 and SHOWN BY: NONE. A'), 'small': ('THE PASSAGE (paragraphs numbered):', 'character feels, write FELT: flat | 0 and SHOWN BY: NONE. A')},
    'tests tab: personality': {'large': ('THE PASSAGE (paragraphs numbered):', '- <trait>: "<exact words>" [<paragraph>]'), 'mid': ('THE PASSAGE (paragraphs numbered):', '- <trait>: "<exact words>" [<paragraph>]'), 'small': ('THE PASSAGE (paragraphs numbered):', 'TRAITS: <up to two traits this passage shows, one or two wor')},
    'tests tab: who': {'large': ('LINES WITH THE NAMES REMOVED (numbered):', 'For each numbered line, one line exactly like this, and noth'), 'mid': ('LINES WITH THE NAMES REMOVED (numbered):', 'For each numbered line, one line exactly like this, and noth'), 'small': ('LINES WITH THE NAMES REMOVED (numbered):', 'LINE: <number> | <name exactly as listed, or UNSURE>')},
    'tests tab: narration': {'large': ('THE NARRATORS AND HOW THEY TELL IT (narration from their oth', 'For each numbered passage, one line, and nothing else:'), 'mid': ('THE NARRATORS AND HOW THEY TELL IT (narration from their oth', 'For each numbered passage, one line, and nothing else:'), 'small': ('THE NARRATORS AND HOW THEY TELL IT (narration from their oth', "PASSAGE: <number> | <narrator's name exactly as listed, or U")},
    'tests tab: character test': {'large': ('Spoken words only: no actions, no narration, no quotation ma',), 'mid': ('Spoken words only: no actions, no narration, no quotation ma',), 'small': ('Write exactly three lines, each on its own line starting "LI', 'Spoken words only: no actions, no narration, no quotation ma')},
    'character arc': ('TURNS: <the moments that change them, with a short quote eac',),
    'submission package: synopsis': ("THE AUTHOR'S FILLED-IN TEMPLATE (facts from their plan; [bra",),
    'submission package: query': ("THE AUTHOR'S FILLED-IN TEMPLATE (facts from their plan; [bra",),
    'submission package: blurb': ("THE AUTHOR'S FILLED-IN TEMPLATE (facts from their plan; [bra",),
    'open promises': ('PROMISE | <part number> | "<the exact words from that part>"',),
    'series recap': ("THE MODEL'S EARLIER OUTLINE OF THOSE CHAPTERS (scenes, in or",),
    'adaptation': ('Adapt this scene of a Novel into part of a Podcast episode:',),
    'cross-manuscript continuity': ('FORMAT EXAMPLE (made-up, not from these books):',),
    'voice reading': ('You are a literary editor with a sharp ear. You describe an', 'HABIT: <one deliberate habit of this author that a mechanica'),
    'voice naming': ('Passages written in one voice:',),
    'word suggestions': ('You are a precise line editor. You suggest words that fit a',),
    # X.12: the format is said once, last in the request
    'draft: beat': ('Write beat 1 now, as prose only (no title, heading, notes or summary before or after), and stop where it ends.',),
    'draft: outline': ('You outline one chapter for a writer, beat by beat. You writ', 'THE BEATS THE PLAN HAS (keep each, in order, with its title'),
    'draft: sharpen': ("You rewrite one sentence of a writer's draft so it belongs", 'Write the sentence only.'),
    'draft: mend': {'large': ("You revise one passage of a writer's draft. Mend each thing",), 'mid': ("You revise one passage of a writer's draft. Mend each thing", '- Write any tag or format exactly as shown.'), 'small': ("You revise one passage of a writer's draft. Mend each thing", '- Write any tag or format exactly as shown.')},
    'draft: ideas for the chapter': ('Anything new an idea would add (a person, a place, a past ev', 'subtext: a line of subtext (what a person will not say)'),
    'draft: ideas for the story': ('Anything new an idea would add (a person, a place, a past ev', 'For each, one idea for what could be done about it in or aft'),
    'draft: interview': {'large': ('Reply with this JSON block and nothing else:', 'payoff_pays: What set that up: something earlier in this or'), 'mid': ('Reply with this JSON block and nothing else:',), 'small': ('Reply with this JSON block and nothing else:',)},
    'draft: way (write again)': ("You draft fiction for a writer, in the writer's voice", 'Only the sentence.'),
    'beat questions': ('You help a writer plan one beat of their chapter by asking w', 'Return JSON only: {"questions": ["…?"]}'),
    'beat reshape': ("You read a writer's reply about one beat of their chapter's", 'Return JSON only: {"change": "none|minor|major|delete", "tit'),
    'beat seams': ("You join two passages of a writer's chapter so they read as",),
    'scene moment': ('TEXT LEADING UP TO THE PASSAGE:',),
    'plan from what was told': {'large': ('Return JSON only, in this shape:',), 'mid': ("You turn a writer's own account of one chapter into its plan", 'Return JSON only, in this shape:'), 'small': ("You turn a writer's own account of one chapter into its plan", 'Return JSON only, in this shape:')},
    'revise: chapter': {'large': ('- Add no new person, place, thing or fact. If a note cannot', '=== THE PASSAGE (revise this) ==='), 'mid': ('- Write any tag or format exactly as shown.', '=== THE PASSAGE (revise this) ==='), 'small': ('- Write any tag or format exactly as shown.', '=== THE PASSAGE (revise this) ===')},
    'revise: notes from a report': {'mid': ('- Write any tag or format exactly as shown.',), 'small': ('- Write any tag or format exactly as shown.',)},
    'revise: talk': {'mid': ('- Write any tag or format exactly as shown.',), 'small': ('- Write any tag or format exactly as shown.',)},
    'passage: rephrase': {'large': ('The text before and after the passage is shown, marked not', 'Write 3 versions, each under its own "=== VERSION n ===" lin', 'The shape (not the words):\n=== VERSION 1 ==='), 'mid': ('The text before and after the passage is shown, marked not', 'Write 3 versions, each under its own "=== VERSION n ===" lin', 'The shape (not the words):\n=== VERSION 1 ==='), 'small': ('The text before and after is shown so each version reads on', 'Write 3 versions, each under its own "=== VERSION n ===" lin', 'The shape (not the words):\n=== VERSION 1 ===')},
    'passage: revise': {'large': ('- Add no new person, place, thing or fact. If a note cannot',), 'mid': ('- Write any tag or format exactly as shown.',), 'small': ('- Write any tag or format exactly as shown.',)},
    'passage: suggest': ('HOW TO PUT A FINDING (professional editing standards; they a', '<a complete rewrite — rebuilt sentence by sentence: new stru'),
    'rephrase: chat turn': ('You are a skilled editor helping an author rephrase their writing.',
                            '<the whole rewritten passage>'),
    # X.11: a Large model on 4,096 or 8,192 is held to the shorter wording
    # (chat_parts.tier_held); its marks are that wording's.
    'chat: general': {'large': ('You are a helpful creative writing assistant integrated into',), 'large@4096': ('This message does not ask to add anything, so no tags are gi', '- Write any tag or format exactly as shown.'), 'large@8192': ('This message does not ask to add anything, so no tags are gi', '- Write any tag or format exactly as shown.'), 'mid': ('TAGS, each with every field it takes:', '- Write any tag or format exactly as shown.'), 'small': ('This message does not ask to add anything, so no tags are gi', '- Write any tag or format exactly as shown.')},
    # X.13: a small model is given each mode's short version (chat_short); its
    # marks are that version's first and last rules.
    'chat: chapter_focus': {'large': ('=== TWO DISTINCT CONTEXT SOURCES — DO NOT CONFUSE THEM ===',), 'mid': ('=== TWO DISTINCT CONTEXT SOURCES — DO NOT CONFUSE THEM ===',), 'small': ('You answer the writer\'s question about the CURRENT CHAPTER', 'Never two blocks in one reply'), 'large@4096': ('You answer the writer\'s question about the CURRENT CHAPTER', 'Never two blocks in one reply'), 'large@8192': ('You answer the writer\'s question about the CURRENT CHAPTER', 'Never two blocks in one reply')},
    'chat: plot': {'large': ('=== TWO DISTINCT CONTEXT SOURCES — DO NOT CONFUSE THEM ===',), 'mid': ('=== TWO DISTINCT CONTEXT SOURCES — DO NOT CONFUSE THEM ===', '- Write any tag or format exactly as shown.'), 'small': ('You are a story-structure consultant talking the writer through', '- Write any tag or format exactly as shown.'), 'large@4096': ('You are a story-structure consultant talking the writer through', '- Write any tag or format exactly as shown.'), 'large@8192': ('You are a story-structure consultant talking the writer through', '- Write any tag or format exactly as shown.')},
    'chat: worldbuilding': {'large': ('=== TWO DISTINCT CONTEXT SOURCES — DO NOT CONFUSE THEM ===',), 'mid': ('=== TWO DISTINCT CONTEXT SOURCES — DO NOT CONFUSE THEM ===', '- Write any tag or format exactly as shown.'), 'small': ('You are a worldbuilding consultant helping the writer', '- Write any tag or format exactly as shown.'), 'large@4096': ('You are a worldbuilding consultant helping the writer', '- Write any tag or format exactly as shown.'), 'large@8192': ('You are a worldbuilding consultant helping the writer', '- Write any tag or format exactly as shown.')},
    # X.11: the research brief's lookup instructions follow the model's tier (as
    # the chat's do), so a small or mid model's mark is the short form's heading.
    'chat: writer': {'large': ('OUTPUT FORMAT — emit EXACTLY this structure, nothing else (n', '<lookup_encyclopedia>{"query": "medieval blacksmith forge la'), 'mid': ('OUTPUT FORMAT — emit EXACTLY this structure, nothing else (n', '=== LOOKUP TOOLS ===\nWrite a tag exactly as shown; the app'), 'small': ('OUTPUT FORMAT — emit EXACTLY this structure, nothing else (n', '=== LOOKUP TOOLS ===\nWrite a tag exactly as shown; the app')},
    'chat: search tools': {'large': ('You are a helpful creative writing assistant integrated into',), 'large@4096': ('This message does not ask to add anything, so no tags are gi', '- Write any tag or format exactly as shown.'), 'large@8192': ('This message does not ask to add anything, so no tags are gi', '- Write any tag or format exactly as shown.'), 'mid': ('TAGS, each with every field it takes:', '- Write any tag or format exactly as shown.'), 'small': ('This message does not ask to add anything, so no tags are gi', '- Write any tag or format exactly as shown.')},
    'research brief': {'large': ('OUTPUT FORMAT — emit EXACTLY this structure, nothing else (n', '<lookup_encyclopedia>{"query": "medieval blacksmith forge la'), 'mid': ('OUTPUT FORMAT — emit EXACTLY this structure, nothing else (n', '=== LOOKUP TOOLS ===\nWrite a tag exactly as shown; the app'), 'small': ('OUTPUT FORMAT — emit EXACTLY this structure, nothing else (n', '=== LOOKUP TOOLS ===\nWrite a tag exactly as shown; the app')},
    'search summary (older index)': ('You are helping a writer by summarizing relevant context fro',),
    'older long-form writer: plan': ('You are a senior fiction editor planning a chapter rewrite f', '"tone_note": "anything specific to this beat\'s mood",'),
    'older long-form writer: write': ('You are a long-form fiction writer drafting one scene-beat o', 'IMMEDIATELY-PRIOR PROSE (continue this voice; do not repeat'),
    'world: strengthen a field': ('- If encyclopedia reference is provided, use it to add conte', 'ENCYCLOPEDIA REFERENCE (for grounding, not overriding):'),
    'world: character profile': ('- If no evidence exists for a field, write NONE.', 'ENCYCLOPEDIA (for grounding only):'),
    'rephrase window': ('You are a skilled editor helping an author rephrase their wr', 'EXPLANATION: [brief explanation]'),
    'rephrase window: who speaks': ('Known characters (reference only):',),
    'plot tab: discuss': {'large': ('USE EACH CONTEXT BLOCK (skipping any of these blocks is a fa', '--- full text of currently open chapter ---'), 'mid': ('USE EACH CONTEXT BLOCK (skipping any of these blocks is a fa', '--- full text of currently open chapter ---'), 'small': ('Names in a block come from the CHARACTERS list', '--- full text of currently open chapter ---')},   # X.13: a small model's short prompt
    'chapter planner: chat': ('MAIN CHARACTERS (full roster):', '- Cap at 3 theme suggestions per reply (themes earn their sp'),
    'word suggestions: world words': ('You are a creative writing assistant specializing in charact', 'SCENE CONTEXT (read carefully for emotional tone and what is'),
    'canon: fill an element': ('Answer with exactly these lines, each on one line, nothing e', 'MOTIVATIONS: <what drives them>'),
    'chats: compact': ('You summarise conversations. Be concise and specific. Use na',),
    'summary export: plot': ('You are a skilled editor who creates concise, informative su',),
}

for _name, _marks in MARKS.items():
    if not TASKS[_name].marks:
        TASKS[_name].marks = _marks
