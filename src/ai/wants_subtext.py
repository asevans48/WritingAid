"""Wants and subtext (piece C.7; tests_tab.md T1 to T11; prompt 11).

In an exchange (the highlight, or the run of dialogue at the cursor), what
each speaker wants, what they say, and what they leave unsaid.

* **The exchange at the cursor** (``exchange_in``): the paragraphs with
  dialogue around the cursor, in its scene, with a short paragraph of
  narration between two of them kept in (a beat); it must be dialogue
  (``dialogue_craft.is_dialogue``). With none at the cursor the scene is
  read, as the other scene tests do.
* **Without a model (the writer's material, T1.2):** for each speaker, their
  goals from their page (the sheet's Want and Motivations) and the
  exchange's own measures from the text: their share of the words, the
  questions they ask that get no answer in the next line (the next speaker
  neither opens with an answer word nor takes up a word of the question, or
  no one else speaks), the times they change the subject (a reply of some
  length that shares no distinctive word with the line before and opens
  with no answer word), and lines that trail off (a dash or an ellipsis at
  the end). Said as "what the text shows; a model reads what they want".
  Not a scan: it judges nothing, so it has no Right · Not right and no bar
  (T6).
* **With a model:** prompt 11. One line per speaker (wants · says · leaves
  unsaid · tactic · gets it), the UNSAID quotes and the TURN with Go to,
  WANTS beside the goal in their notes ("this goes beside their goal: …"
  when the two share no distinctive word, plainly, not as a problem), and
  "everyone says what they want here: no subtext" when every speaker's
  SAYS shares a word with their WANTS and none leaves anything unsaid: a
  model's note with Right · Not right, as each speaker's line and the TURN
  are (``model:wants|<model>``).

Every result has ``character_tests.result``'s shape, kind ``"wants"``; its
``items`` are the quotes (``field`` "unanswered", "change", "trail",
"unsaid" or "turn", ``who``, ``quote``, ``start``/``end`` in the chapter,
``para``); ``speakers`` the per-speaker lines; ``silent`` the characters
named but not speaking. The goals are read from the character's page when
the card is drawn, never stored. Nothing changes the text; nothing without
a model is stored (T9); a model's reading is kept as C.1's. No Qt.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ai import character_prompts as cp
from src.ai import character_tests as ct

WANTS = "wants"
TEXT_SHOWS = "What the text shows; a model reads what they want."
NOT_AN_EXCHANGE = ("This is not an exchange: highlight a run of dialogue, or put the cursor "
                   "in one.")
NO_SPEAKERS = ("No one with a page in Story ▸ Characters speaks here, so there is no one to "
               "read.")
NO_SUBTEXT = "everyone says what they want here: no subtext"
NO_GOAL = "no goal in their notes"
BEAT_WORDS = 60                # a paragraph of narration this short between two lines stays in
SHORT_ANSWER = 4               # a reply to a question opening with a sentence this short answers it
SHOWN_EACH = 4                 # quotes shown per speaker and measure
# A reply that opens with one of these answers the line before, whatever it says next.
ANSWER_WORDS = frozenset("""yes yeah yep yup aye no nope nah not never maybe perhaps sure fine
okay ok because right certainly definitely absolutely probably possibly sometimes
always thank thanks good great agreed done""".split())
ANSWER_PHRASES = frozenset({"of course", "i don't know", "i dont know", "i do", "i don't",
                            "i did", "i didn't", "i will", "i won't", "i can", "i can't", "i am",
                            "i'm not", "it is", "it's not", "it isn't", "i was", "i wasn't",
                            "if you", "all right", "you have", "you do", "you are", "you did",
                            "you will", "you can", "that's right", "not yet", "i'm fine",
                            "i am fine"})
_QUOTE_RX = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
_WORD = re.compile(r"[A-Za-z][A-Za-z'’]*")
_TRAILS = ("—", "--", "–", "…", "...")


def _words(text: str) -> List[str]:
    return [w.lower().replace("’", "'") for w in _WORD.findall(text or "")]


# ── The exchange at the cursor ─────────────────────────────────────────

def exchange_in(text: str, pos: int, lo: int = 0, hi: int = -1) -> Optional[Tuple[int, int]]:
    """(start, end) in ``text`` of the run of dialogue paragraphs around
    ``pos``, inside ``lo``..``hi`` (the scene); a short paragraph of
    narration between two with dialogue stays in. None when the cursor is
    not in an exchange."""
    hi = len(text) if hi < 0 else hi
    paras: List[Tuple[int, int, str]] = []
    offset = lo
    for line in text[lo:hi].split("\n"):
        if line.strip():
            a = offset + line.index(line.strip()[0])
            paras.append((a, offset + len(line.rstrip()), line.strip()))
        offset += len(line) + 1
    if not paras:
        return None
    at = 0
    for i, (a, _b, _t) in enumerate(paras):
        if a <= pos:
            at = i

    def speaks(i: int) -> bool:
        return 0 <= i < len(paras) and bool(_QUOTE_RX.search(paras[i][2]))

    def beat(i: int) -> bool:
        return 0 <= i < len(paras) and not speaks(i) and len(_words(paras[i][2])) <= BEAT_WORDS

    if not speaks(at) and not (beat(at) and speaks(at - 1) and speaks(at + 1)):
        return None
    first = last = at
    while True:
        if speaks(first - 1):
            first -= 1
        elif beat(first - 1) and speaks(first - 2):
            first -= 2
        else:
            break
    while True:
        if speaks(last + 1):
            last += 1
        elif beat(last + 1) and speaks(last + 2):
            last += 2
        else:
            break
    while not speaks(first):                    # never open or close on a beat
        first += 1
    while not speaks(last):
        last -= 1
    a, b = paras[first][0], paras[last][1]
    from src.ai.dialogue_craft import is_dialogue
    return (a, b) if is_dialogue(text[a:b]) else None


# ── The exchange's measures (no model) ─────────────────────────────────

def _turns(passage: cp.Passage, names: Sequence[str]) -> List[Dict[str, Any]]:
    """Each speaker's turn: their lines in one paragraph, in order, with
    where they start and end in the passage."""
    from src.ai.dialogue_speakers import attribute_lines
    turns: List[Dict[str, Any]] = []
    for line in attribute_lines(passage.text, list(names)):
        who = line.speaker if line.certainty in ("tag", "beat", "likely") else ""
        start = line.start + 1                           # after the opening mark
        end = start + len(line.quote)
        last = turns[-1] if turns else None
        if last is not None and last["who"] == who and last["paragraph"] == line.paragraph:
            last["lines"].append((line.quote, start, end))
            last["text"] += " " + line.quote
            continue
        turns.append({"who": who, "paragraph": line.paragraph, "text": line.quote,
                      "lines": [(line.quote, start, end)]})
    return turns


_FIRST = re.compile(r"^[^.!?…]*[.!?…]*")


def _first_sentence(text: str) -> str:
    m = _FIRST.match((text or "").strip())
    return m.group(0).strip() if m else ""


def _opens_with_question(text: str) -> bool:
    return _first_sentence(text).endswith("?")


def _answers(turn: Dict[str, Any], after_question: bool = False) -> bool:
    """A reply that answers the line before whatever it says next: it opens
    with an answer word ("No", "Of course", "If you like"), or, after a
    question, with a short first line or sentence that is not itself a
    question ("At home.")."""
    text = turn["lines"][0][0] if turn.get("lines") else turn.get("text", "")
    words = _words(text)
    if not words:
        return False
    if words[0] in ANSWER_WORDS:
        return True
    if " ".join(words[:2]) in ANSWER_PHRASES or " ".join(words[:3]) in ANSWER_PHRASES:
        return True
    first = _first_sentence(text)
    return after_question and not first.endswith("?") and 0 < len(_words(first)) <= SHORT_ANSWER


def _question(turn: Dict[str, Any]) -> Optional[Tuple[str, int, int]]:
    """The turn's last line with a question in it, or None."""
    for quote, a, b in reversed(turn["lines"]):
        if "?" in quote:
            return quote, a, b
    return None


def measure(passage: cp.Passage, names: Sequence[str]) -> Dict[str, Any]:
    """The exchange's measures, per speaker: {"speakers": {name: {words,
    lines, asked}}, "findings": [{field, who, quote, start, end, para}]
    (offsets in the passage), "words": all spoken words, "untagged": lines
    whose speaker the text does not settle}."""
    turns = _turns(passage, names)
    per: Dict[str, Dict[str, Any]] = {}
    findings: List[Dict[str, Any]] = []
    total = untagged = 0

    def find(field: str, who: str, quote: str, a: int, b: int) -> None:
        findings.append({"field": field, "who": who, "quote": quote, "start": a, "end": b,
                         "para": passage.paragraph_at(a)})

    for i, turn in enumerate(turns):
        who = turn["who"]
        n = sum(len(_words(q)) for q, _a, _b in turn["lines"])
        total += n
        if not who:
            untagged += len(turn["lines"])
            continue
        me = per.setdefault(who, {"words": 0, "lines": 0, "asked": 0})
        me["words"] += n
        me["lines"] += len(turn["lines"])
        for quote, a, b in turn["lines"]:
            if quote.rstrip().rstrip(",;").endswith(_TRAILS):
                find("trail", who, quote, a, b)
        asked = _question(turn)
        nxt = turns[i + 1] if i + 1 < len(turns) else None
        if asked is not None:
            me["asked"] += 1
            if nxt is not None and nxt["who"] == who:
                find("unanswered", who, *asked)         # no one else speaks: no answer
            elif nxt is not None and nxt["who"] and not _answers(nxt, True):
                words = cp.distinctive(asked[0])
                if (words or _opens_with_question(nxt["lines"][0][0])) \
                        and not (words & cp.distinctive(nxt["text"])):
                    find("unanswered", who, *asked)
        prev = turns[i - 1] if i > 0 else None
        if prev is not None and prev["who"] and prev["who"] != who:
            mine, theirs = cp.distinctive(turn["text"]), cp.distinctive(prev["text"])
            own = next((t for t in reversed(turns[:i - 1]) if t["who"] == who), None)
            back = cp.distinctive(own["text"]) if own is not None else set()
            if mine and theirs and not (mine & theirs) and not (mine & back) \
                    and not _answers(turn, _question(prev) is not None):
                quote, a, b = turn["lines"][0]
                find("change", who, quote, a, b)
    return {"speakers": per, "findings": findings, "words": total, "untagged": untagged}


# ── Results ────────────────────────────────────────────────────────────

def _to_chapter(items: List[Dict[str, Any]], start: int) -> List[Dict[str, Any]]:
    out = []
    for i in items:
        i = dict(i)
        if i.get("start", -1) is not None and i.get("start", -1) >= 0:
            i["start"] += start
            i["end"] += start
        out.append(i)
    return out


def goal_of(project: Any, name: str) -> str:
    """The goals on a character's page, as the card shows them (read when
    the card is drawn): their Want, then "drives: <Motivations>"."""
    c = next((c for c in ct.characters(project) if c.name == name), None)
    if c is None:
        return ""
    want = (getattr(c, "want", "") or "").strip()
    drives = (getattr(c, "motivations", "") or "").strip()
    if want and drives:
        return f"{want}; drives: {drives}"
    return want or (f"drives: {drives}" if drives else "")


def plain_wants(project: Any, passage: cp.Passage, chapter: Any = None,
                notice: str = "") -> Dict[str, Any]:
    """The speakers' goals and the exchange's measures (T1.2), never empty."""
    from src.ai.dialogue_craft import is_dialogue
    named = ct.in_passage(project, passage.text)
    names = [c.name for c in ct.characters(project)]
    if not is_dialogue(passage.text):
        return ct.result(WANTS, ct.NOTES_BY, passage, chapter, notice=notice,
                         empty=NOT_AN_EXCHANGE, speakers=[],
                         silent=[c.name for c in named])
    got = measure(passage, names)
    order = [c.name for c in named if c.name in got["speakers"]]
    order += [n for n in got["speakers"] if n not in order]
    speakers = []
    for name in order:
        m = got["speakers"][name]
        share = round(100 * m["words"] / got["words"]) if got["words"] else 0
        speakers.append({"name": name, "words": m["words"], "share": share,
                         "lines": m["lines"], "asked": m["asked"]})
    silent = [c.name for c in named if c.name not in got["speakers"]]
    more = {}
    if not speakers:
        more["empty"] = NO_SPEAKERS
    return ct.result(WANTS, ct.NOTES_BY, passage, chapter, notice=notice,
                     items=_to_chapter(got["findings"], passage.start), speakers=speakers,
                     silent=silent, untagged=got["untagged"], **more)


# ── With a model ───────────────────────────────────────────────────────

def sent(passage: cp.Passage, compact: bool) -> Tuple[str, int, int]:
    """(numbered paragraphs sent, how many, how many left out)."""
    limit = cp.WANTS_PARAS_COMPACT if compact else cp.WANTS_PARAS_FULL
    paras = passage.paragraphs[:limit]
    numbered = "\n".join(f"[{n}] {p}" for n, (_o, p) in enumerate(paras, 1))
    return numbered, len(paras), len(passage.paragraphs) - len(paras)


def speaking_first(project: Any, passage: cp.Passage) -> List[Any]:
    """The characters in the exchange, those who speak first."""
    named = ct.in_passage(project, passage.text)
    spoke = set(measure(passage, [c.name for c in ct.characters(project)])["speakers"])
    return [c for c in named if c.name in spoke] + [c for c in named if c.name not in spoke]


def no_subtext(speakers: Sequence[Dict[str, Any]]) -> bool:
    """Every speaker's SAYS shares a word with their WANTS, and none leaves
    anything unsaid."""
    return bool(speakers) and all(
        s.get("says") and not s.get("unsaid") and cp.shares_words(s["says"], s["wants"])
        for s in speakers)


def read(llm: Any, characters: Sequence[Any], passage: cp.Passage,
         compact: bool) -> Dict[str, Any]:
    """Prompt 11 on an exchange (the app's and the scorer's): the speakers'
    readings and the turn (offsets in the passage). Raises ``cp.Unreadable``."""
    chosen = list(characters)[:cp.CARDS_COMPACT if compact else cp.CARDS_FULL]
    numbered, count, cut = sent(passage, compact)
    system, user = cp.wants_prompt(chosen, numbered, compact)
    got = cp.parse_wants(ct._ask(llm, WANTS, system, user), passage, [c.name for c in chosen],
                         compact, count=count)
    got["cut"] = cut
    got["asked"] = [c.name for c in chosen]
    return got


def model_wants(llm: Any, project: Any, passage: cp.Passage, chapter: Any = None,
                text: str = "") -> Dict[str, Any]:
    """Prompt 11. Raises ``cp.Unreadable`` (and whatever the model raises).
    Not an exchange, or no one with a page in it: the plain result, with no
    call."""
    from src.ai.dialogue_craft import is_dialogue
    chars = speaking_first(project, passage)
    if not chars or not is_dialogue(passage.text):
        return plain_wants(project, passage, chapter)
    compact = ct.is_compact(llm)
    got = read(llm, chars, passage, compact)
    items: List[Dict[str, Any]] = []
    speakers = []
    for s in got["speakers"]:
        line = {k: s[k] for k in ("name", "wants", "says", "unsaid", "tactic", "gets")}
        line["item"] = -1
        if s.get("quote"):
            line["item"] = len(items)
            items.append({"field": "unsaid", "who": s["name"], "quote": s["quote"],
                          "start": s["start"], "end": s["end"], "para": s["para"]})
        speakers.append(line)
    turn = None
    if got["turn"]:
        t = got["turn"]
        turn = {"who": t["who"], "para": t["para"], "item": len(items)}
        items.append({"field": "turn", "who": "", "quote": t["quote"], "start": t["start"],
                      "end": t["end"], "para": t["para"]})
    read_names = {s["name"] for s in speakers}
    spoke = set(measure(passage, got["asked"])["speakers"])
    not_read = [n for n in got["asked"] if n in spoke and n not in read_names]
    return ct.result(WANTS, ct.MODEL, passage, chapter, model=ct.model_name(llm),
                     items=_to_chapter(items, passage.start), compact=compact,
                     dropped=got["dropped"], unknown=got["unknown"], cut=got["cut"],
                     speakers=speakers, turn=turn, no_subtext=no_subtext(speakers),
                     not_read=not_read,
                     silent=[c.name for c in chars if c.name not in spoke])


# ── Words for the card ─────────────────────────────────────────────────

TACTIC_WORDS = {"ASK": "asks", "PRESS": "presses", "DEFLECT": "deflects",
                "CONCEDE": "concedes", "TEASE": "teases", "THREATEN": "threatens",
                "PLEAD": "pleads", "HIDE": "hides"}
GETS_WORDS = {"YES": "gets it", "NO": "doesn't get it", "PARTLY": "partly gets it",
              "UNCLEAR": "unclear whether they get it"}


def _lead(text: str) -> str:
    """A model's answer as the rest of a sentence ("Him to stay" → "him to stay")."""
    t = (text or "").strip().rstrip(".")
    if len(t) > 1 and t[0].isupper() and t[1].islower() and t.split()[0] not in ("I",) \
            and t.split()[0].lower() in ("him", "her", "them", "to", "the", "a", "an", "that",
                                         "his", "their", "nothing", "everything", "some",
                                         "more", "less", "out", "in", "for", "no", "not"):
        t = t[0].lower() + t[1:]
    return t


def speaker_line(s: Dict[str, Any]) -> str:
    """"Mara wants him to stay · says she doesn't care · leaves unsaid that
    she's afraid · deflects · doesn't get it"."""
    bits = [f"{s['name']} wants {_lead(s.get('wants', ''))}"]
    if s.get("says"):
        bits.append(f"says {_lead(s['says'])}")
    if s.get("unsaid"):
        bits.append(f"leaves unsaid {_lead(s['unsaid'])}")
    tactic = s.get("tactic") or "NONE"
    if tactic in TACTIC_WORDS:
        bits.append(TACTIC_WORDS[tactic])
    elif tactic.startswith(cp.OTHER):
        bits.append(tactic)
    gets = GETS_WORDS.get(s.get("gets") or "UNCLEAR")
    if gets:
        bits.append(gets)
    return " · ".join(bits)


def beside_goal(wants: str, goal: str) -> str:
    """WANTS beside the goal in their notes: "this goes beside their goal:
    …" when the two share no distinctive word, else "their goal: …"."""
    if not goal:
        return NO_GOAL
    if cp.shares_words(wants, goal):
        return f"their goal: {goal}"
    return f"this goes beside their goal: {goal}"
