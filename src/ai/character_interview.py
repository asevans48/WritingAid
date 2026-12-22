"""The character interview (piece C.2; character_prompts.md, prompt 5).

The app's chat in a mode of its own, **Interview**: the writer talks with
one character, as they are at the end of a chosen part. This module holds
everything but the screen (``src/ui/interview_chat.py``):

* **The points** (``points``): the end of the manuscript first, then each
  part in order. Only what is known by then reaches the prompt
  (``known_facts``): the style sheet's facts (``story_ledger``) from the
  parts up to and including the chosen one, and, in a later book of a
  series (G.16), the earlier books' (``book_order.earlier``). A later fact
  never reaches the model.
* **The prompt** (``material``, ``ask``): prompt 5 from
  ``character_prompts``, in character, or out of it for a question that
  starts "OOC:". The model is the Tests tab's (``character_tests.choice``,
  ``build_llm``): the Character task model, or this session's Change….
* **After each answer** (``check``): the fact check, no model.
* **Save to their page** (``save_to_page``): into the character's notes
  only, marked "from an interview, <date>, <model>".
* **Kept** (``KEY`` in ``<project>.readiness.json``): each interview per
  character, newest first, at most ``MAX_KEPT``; the screen asks once
  before an older one is dropped. Nothing is stored until a model has
  answered. Nothing here reaches the sheet's other fields, story memory or
  a chapter.
* **Nothing real, nothing private** (F.9, F.7): no interview in a true
  story (``character_tests.offered``); the card never carries the secret.

No Qt.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

KEY = "interviews"
MAX_KEPT = 20
END = "end"                      # the point "the end of the manuscript"
HISTORY_TURNS = 8                # earlier answers the model is given
NEEDS_MODEL = ("An interview needs a model: choose one in Settings ▸ Character, or Change… "
               "here.")
NOT_THE_STORY = ("Answers are the model's guess at how they would speak. They are not the "
                 "story.")
FAILED = "Error generating text:"


# ── The points in the story ────────────────────────────────────────────

def _manuscript(project: Any, scope: Optional[str]):
    try:
        return project.get_manuscript_for(scope)
    except Exception:
        return getattr(project, "manuscript", None)


def chapters(project: Any, scope: Optional[str]) -> List[Any]:
    ms = _manuscript(project, scope)
    return list(getattr(ms, "chapters", None) or [])


def book_word(project: Any, scope: Optional[str]) -> str:
    """"book" for a Novel, the kind's word for the manuscript otherwise."""
    try:
        from src.data import book_order
        return book_order.word(project, scope)
    except Exception:
        return "book"


def part_word(project: Any, scope: Optional[str]) -> str:
    try:
        from src.models import project_kind as pk
        with pk.as_manuscript(project, scope):
            return pk.word(project, "chapter")
    except Exception:
        return "chapter"


def points(project: Any, scope: Optional[str]) -> List[Tuple[str, str]]:
    """[(key, label)]: the end of the manuscript first ("the book"), then
    each part in order ("2. The Pier")."""
    out = [(END, f"the {book_word(project, scope)}")]
    for n, ch in enumerate(chapters(project, scope), 1):
        title = (getattr(ch, "title", "") or "").strip() or f"{part_word(project, scope)} {n}"
        out.append((ch.id, f"{n}. {title}"))
    return out


def point_words(project: Any, scope: Optional[str], point: str) -> str:
    """The point as the prompt says it: "the book “The Pier”", "chapter 2,
    “The Pier”"."""
    if point and point != END:
        for n, ch in enumerate(chapters(project, scope), 1):
            if ch.id == point:
                title = (getattr(ch, "title", "") or "").strip()
                word = part_word(project, scope)
                return f"{word} {n}" + (f", “{title}”" if title else "")
    ms = _manuscript(project, scope)
    title = (getattr(ms, "title", "") or "").strip()
    return f"the {book_word(project, scope)}" + (f" “{title}”" if title else "")


def point_title(project: Any, scope: Optional[str], point: str) -> str:
    """The part's title for "Tell me what happened in …": the chosen part,
    or the last one."""
    chs = chapters(project, scope)
    if point and point != END:
        chs = [c for c in chs if c.id == point] or chs
    else:
        chs = chs[-1:]
    return ((getattr(chs[-1], "title", "") or "").strip()) if chs else ""


# ── What they know by then ─────────────────────────────────────────────

def known_facts(project: Any, scope: Optional[str], point: str = END) -> List[Dict[str, Any]]:
    """The style sheet's facts up to the end of ``point`` (all of them at
    the end of the manuscript), the earlier books' first; in book order."""
    out: List[Dict[str, Any]] = []
    try:
        from src.ai import story_ledger
        from src.data import book_order
        for earlier in book_order.earlier(project, scope):
            out.extend(story_ledger.for_project(project, earlier).all_facts())
        ledger = story_ledger.for_project(project, scope)
        for ch in ledger.chapters:
            out.extend(ledger.facts_of(ch))
            if point and point != END and ch.id == point:
                break
    except Exception as e:
        print(f"[interview] facts not read: {e}")
    return out


def sheet_facts(character: Any) -> List[Dict[str, Any]]:
    """The sheet's own facts for the fact check (never sent to a model):
    their physical description and backstory, a sentence each."""
    out = []
    for attr, where in (("physical_description", "their page"), ("backstory", "their page")):
        text = (getattr(character, attr, "") or "").strip()
        for sentence in cp._sentences_of(text):
            out.append({"subject": character.name, "fact": sentence, "chapter": where})
    return out


def material(project: Any, character: Any, scope: Optional[str], point: str,
             compact: bool = False, about: str = "") -> Dict[str, Any]:
    """What prompt 5 is given: the card, their lines, how they sound, what
    they know by the point (only by then). X.13b: with ``voice_upto`` the
    lines and the reading come only from up to the point; with
    ``voice_block`` the voice block for the question ``about``
    (``m["block"]``)."""
    from src.ai import prompt_mends as pm
    name = character.name
    n = cp.LINES_COMPACT if compact else cp.LINES_FULL
    block = None
    if pm.on("voice_block"):
        from src.ai import voice_block as vb
        block = vb.build(project, character, scope=scope, point=point, about=about,
                         compact=compact, n=vb.LINES_SHORT if compact else n)
        lines, reading = list(block.lines), block.sound_text()
    elif pm.on("voice_upto") and point and point != END:
        lines, reading = _lines_upto(project, character, scope, point, n)
    else:
        lines = ct.their_lines(project, name, n=n)
        reading = ct.voice_reading(ct.profiles(project).get(name))
    facts = known_facts(project, scope, point)
    try:                         # C.9: only what they were there for, or were told
        from src.ai import who_knows
        facts = who_knows.known_to(project, name, facts)
    except Exception as e:
        print(f"[interview] who was there not read: {e}")
    out = {"name": name, "point": point_words(project, scope, point),
           "card": cp.card_text(character, compact) or "(no notes yet)",
           "lines": lines, "voice": reading,
           "known": cp.interview_known(facts, name, compact), "compact": compact}
    if block is not None:
        out["block"] = block
    return out


def _lines_upto(project: Any, character: Any, scope: Optional[str], point: str,
                n: int) -> Tuple[List[str], str]:
    """V1 alone (``voice_upto`` on, ``voice_block`` off): today's spread of
    lines and reading, from the chapters up to the point only."""
    from src.ai import dialogue_craft as dc
    from src.ai import voice_block as vb
    chapters = vb.readable_chapters(project, scope, point)
    found = vb.lines_upto(project, [character.name], scope, point, chapters)
    lines = cp.spread([l for _k, l in found.get(character.name, [])], n)
    try:
        prof = dc.speech_profiles(project, texts=[t for _k, t in chapters]).get(character.name)
    except Exception:
        prof = None
    return lines, ct.voice_reading(prof)


def system_for(m: Dict[str, Any], ooc: bool = False) -> str:
    if m.get("block") is not None:
        from src.ai import voice_block as vb
        build_vb = vb.interview_ooc_system if ooc else vb.interview_system
        return build_vb(m["name"], m["point"], vb.interview_parts(m["block"], you=not ooc),
                        m["known"])
    build = cp.interview_ooc_system if ooc else cp.interview_system
    return build(m["name"], m["point"], m["card"], m["lines"], m["voice"], m["known"])


def about_for(turns: Sequence[Dict[str, Any]], question: str) -> str:
    """What the lines are chosen for: the question, or for an OOC: question
    the last question asked in character (so it is shown what that answer
    was shown)."""
    if not cp.is_ooc(question):
        return question
    for t in reversed(list(turns or [])):
        if t.get("answer") and not t.get("ooc") and not t.get("failed"):
            return t.get("question", "")
    return ""


def history_for(turns: Sequence[Dict[str, Any]], ooc: bool) -> List[Dict[str, str]]:
    """The conversation as the chat keeps it: the writer's questions as the
    user's turns. An in-character answer is not given the out-of-character
    asides; nothing that failed is given."""
    out: List[Dict[str, str]] = []
    for t in turns:
        if not t.get("answer") or t.get("failed") or t.get("plain"):
            continue
        if t.get("ooc") and not ooc:
            continue
        q = cp.ooc_question(t["question"]) if t.get("ooc") else t["question"]
        out += [{"role": "user", "content": q}, {"role": "assistant", "content": t["answer"]}]
    return out[-2 * HISTORY_TURNS:]


def ask(llm: Any, project: Any, character: Any, scope: Optional[str], point: str,
        turns: Sequence[Dict[str, Any]], question: str) -> Dict[str, Any]:
    """One answer (on the worker thread). Raises ``cp.Unreadable`` or what
    the model raises; a model's "Error generating text" is raised too."""
    compact = ct.is_compact(llm)
    m = material(project, character, scope, point, compact, about=about_for(turns, question))
    ooc = cp.is_ooc(question)
    p = cp.PROMPTS["interview"]
    asked = cp.ooc_question(question) if ooc else question
    from src.ai import chat_fit                 # L.7: shortened only when it does not fit
    from src.ai import people_kind              # S.18: the bank and the house rules, once
    said = people_kind.interview(system_for(m, ooc), m["name"], m["point"], ooc, llm, project)
    system, history = chat_fit.fit_history(llm, asked, said, history_for(turns, ooc),
                                           p.max_tokens, "interview")
    if ooc:
        reply = llm.generate_text(prompt=asked,
                                  system_prompt=system, max_tokens=p.max_tokens,
                                  temperature=p.temperature, task_type="character_interview",
                                  conversation_history=history)
        answer, against, generation = _answer(reply, character), [], ""
    else:
        from src.ai.sampling import controller as _tuned   # T.6: an answer in their voice: today's settings unless the writer's tick is on and its entry is
        from src.ai.sampling import voice_goal as _vg
        with _tuned.writing("spoken", llm, project=project, temperature=p.temperature,
                            prompt=asked, max_tokens=p.max_tokens, kind="spoken",
                            voice=lambda: _vg.spoken_target(project, character, scope,
                                                            point)) as _w:
            reply = llm.generate_text(prompt=asked,
                                      system_prompt=system, max_tokens=p.max_tokens,
                                      temperature=_w.temperature,
                                      task_type="character_interview",
                                      conversation_history=history)
            answer = _answer(reply, character)
            against = check(project, character, scope, point, answer)
            _w.done(answer, against=len(against))
        generation = _w.generation
    model = ct.model_name(llm)
    out = {"question": question, "answer": answer, "ooc": ooc, "model": model,
           "short": ct.short_name(model), "date": _now(), "compact": compact,
           "against": against}
    if generation:                              # T.6: only while logged; never kept with the turn
        out["_generation"] = generation
    fitted = chat_fit.take_lines("interview")
    if fitted:                                  # L.7: only when the request was shortened
        out["fitted"] = " ".join(fitted)
    return out


def _answer(reply: Any, character: Any) -> str:
    reply = reply if isinstance(reply, str) else str(reply or "")
    if reply.startswith(FAILED):
        raise RuntimeError(reply[len(FAILED):].strip() or "no answer")
    return cp.parse_interview(reply, character.name)


def check(project: Any, character: Any, scope: Optional[str], point: str,
          answer: str) -> List[Dict[str, Any]]:
    """The fact check: what the answer goes against, among the facts known
    by the point and the sheet's (no model)."""
    facts = cp.about_them(known_facts(project, scope, point), character.name)
    return cp.fact_check(answer, facts + sheet_facts(character), character.name)


# ── Save to their page ─────────────────────────────────────────────────

def save_to_page(character: Any, turn: Dict[str, Any], when: Optional[date] = None) -> str:
    """The answer into the character's notes (only there), marked "from an
    interview, <date>, <model>". Returns what was added ("" for nothing)."""
    answer = (turn.get("answer") or "").strip()
    if character is None or not answer:
        return ""
    day = (when or date.today()).strftime("%d %b %Y").lstrip("0")
    who = turn.get("short") or turn.get("model") or "the model"
    question = cp.ooc_question(turn.get("question", ""))
    head = f"[From an interview, {day}, {who}" + (f": “{question}”]" if question else "]")
    block = f"{head}\n{answer}"
    notes = (getattr(character, "notes", "") or "").rstrip()
    character.notes = f"{notes}\n\n{block}" if notes else block
    return block


# ── Kept interviews ────────────────────────────────────────────────────

def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def new(character: Any, scope: Optional[str], point: str, point_label: str = "") -> Dict[str, Any]:
    return {"id": uuid.uuid4().hex[:12], "character_id": getattr(character, "id", "") or "",
            "name": character.name, "scope": scope, "point": point or END,
            "point_label": point_label, "started": _now(), "updated": "", "turns": []}


def _part(data: Dict[str, Any]) -> Dict[str, Any]:
    part = data.get(KEY)
    if not isinstance(part, dict):
        part = data[KEY] = {}
    return part


def stored(project: Any, character_id: str) -> List[Dict[str, Any]]:
    """The character's kept interviews, newest first ([] when none, or the
    file can't be read)."""
    if project is None or not character_id:
        return []
    try:
        from src.data import readiness_state as rs
        part = rs.load(project).get(KEY)
        got = part.get(character_id) if isinstance(part, dict) else None
        return [i for i in got if isinstance(i, dict) and i.get("id")] \
            if isinstance(got, list) else []
    except Exception:
        return []


def would_drop(project: Any, interview: Dict[str, Any]) -> int:
    """How many older interviews keeping this one would drop."""
    kept = stored(project, interview.get("character_id", ""))
    if any(i.get("id") == interview.get("id") for i in kept):
        return 0
    return max(0, len(kept) + 1 - MAX_KEPT)


def keep(project: Any, interview: Dict[str, Any], allow_drop: bool = True) -> bool:
    """Keep the interview (replacing its older copy), newest first, at most
    ``MAX_KEPT`` for the character. With ``allow_drop`` False, an interview
    that would drop an older one is not kept."""
    cid = interview.get("character_id") or ""
    if project is None or not cid or not any(t.get("answer") and not t.get("plain")
                                              for t in interview.get("turns", [])):
        return False
    if not allow_drop and would_drop(project, interview):
        return False
    interview["updated"] = _now()
    keep_it = {k: v for k, v in interview.items() if not k.startswith("_")}
    try:
        from src.data import readiness_state as rs

        def change(data):
            part = _part(data)
            old = part.get(cid) if isinstance(part.get(cid), list) else []
            old = [i for i in old if isinstance(i, dict) and i.get("id") != keep_it["id"]]
            part[cid] = ([keep_it] + old)[:MAX_KEPT]
        return bool(rs.update(project, change))
    except Exception as e:
        print(f"[interview] not kept: {e}")
        return False


def delete(project: Any, character_id: str, interview_id: str) -> bool:
    if project is None or not character_id or not interview_id:
        return False
    try:
        from src.data import readiness_state as rs
        found = {"any": False}

        def change(data):
            part = _part(data)
            old = part.get(character_id) if isinstance(part.get(character_id), list) else []
            new_list = [i for i in old if not (isinstance(i, dict) and i.get("id") == interview_id)]
            found["any"] = len(new_list) != len(old)
            if new_list:
                part[character_id] = new_list
            else:
                part.pop(character_id, None)
        return bool(rs.update(project, change)) and found["any"]
    except Exception as e:
        print(f"[interview] not deleted: {e}")
        return False


def describe(interview: Dict[str, Any]) -> str:
    """"28 Nov, at the end of 2. The Pier, Cydonia 24B: What do you want most?"."""
    when = interview.get("updated") or interview.get("started") or ""
    try:
        when = datetime.strptime(when, "%Y-%m-%d %H:%M").strftime("%d %b %H:%M").lstrip("0")
    except ValueError:
        pass
    turns = [t for t in interview.get("turns", []) if t.get("answer")]
    first = next((t.get("question", "") for t in turns), "")
    model = next((t.get("short") for t in reversed(turns) if t.get("short")), "")
    bits = [when, f"at the end of {interview.get('point_label') or 'the book'}"]
    if model:
        bits.append(model)
    text = ", ".join(b for b in bits if b)
    if first:
        first = first if len(first) <= 40 else first[:39] + "…"
        text += f": {first}"
    return text
