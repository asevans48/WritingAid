"""S.21 (21 Dec): rewording, word suggestions and speech to the standard
(``docs/publishing/pieces/372-…``; the batch's rules in brief 366).

Nine requests that give back the writer's own words changed: the Rephrase
window, its "who speaks" requests and its chat turn, passage pick, word
suggestions and world words, adaptation, and the two passes that make a
text ready to be spoken (Read Aloud, the audio export). Two switches in
``prompt_mends``, both in ``OFF`` until S.23 measures them:

* ``rules_rewording``: each request's system prompt read from the bank
  (registered there word for word) and the house rules after it, once: the
  rules for a rewrite (``"rephrase"``) where the answer is the writer's text
  rewritten (the window, its chat turn, adaptation), ``"lines"`` where the
  app reads the answer line by line (who speaks, passage pick, word
  suggestions, world words) and for speech, which gives the writer's text
  back marked for the voice: "do not invent story facts", never "say so",
  and no do-not-write list or spelling rule that would invite the model to
  change the writer's words. Speech's format line moves after the text, and
  a line of the app's own instructions given back in a reply is never read
  aloud (:func:`spoken`);
* ``kind_rewording``: the app's own lines in the kind's words (passage
  pick's "the passage a writer means in their chapter", word suggestions'
  "It appears 8 times in this chapter"). A Novel's words never change.

With both off every request is letter for letter what it was, and every
reply is read as it was. The same ways as ``world_kind`` (S.20), through
``prompt_standard``. No Qt here.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Iterable, Optional, Tuple

from src.ai import prompt_mends
from src.ai import prompt_standard as ps

WORDS = "kind_rewording"
RULES = "rules_rewording"
#: The house rules' task where the app reads the answer line by line, or
#: takes the writer's text back from it (speech).
LINES = "lines"
#: The rules for a rewrite of the writer's text.
REWRITE = "rephrase"

# ── The prompts written for these requests, moved here word for word ───

#: The Rephrase window's "who speaks" (``rephrase_dialog._detect_speaker_for_rephrase``).
SPEAKER_SYSTEM = ps.register("rephrase.speaker", (
    "Read the passage and determine which character is speaking or "
    "thinking near the bracketed text. Base your answer ONLY on the text. "
    "The speaker may be a minor character.\n\n"
    "Respond:\nCHARACTER: <name>\nREASON: <evidence>"
))
#: Its second request, for a speaker the project does not know.
INFER_SYSTEM = ps.register("rephrase.infer", "You are a literary analyst. Be concise.")
#: Each quoted line's speaker (``rephrase_dialog._detect_multi_speaker_attributions``).
LINES_SYSTEM = ps.register("rephrase.lines", (
    "You map each quoted line to its speaker using ONLY "
    "evidence in the passage. Be conservative — if a line "
    "is genuinely ambiguous, mark it 'unknown' rather than "
    "guessing. The output is consumed by another model and "
    "must follow the format exactly.\n\n"
    "OUTPUT FORMAT — one block per quoted line, in order:\n"
    "  LINE 1: <full line text>\n"
    "  SPEAKER: <name or 'unknown'>\n"
    "  EVIDENCE: <one short phrase from the passage that "
    "ties this line to this speaker, or 'inferred from "
    "alternation' / 'inferred from action beat' / "
    "'unclear'>\n\n"
    "  LINE 2: …\n"
    "  …"))

#: World words (``world_word_dialog._ThesaurusPipelineWorker._generate_suggestions``):
#: its head, the speaker's lines when the speaker is found by the model, its rules.
WORLD_WORD_HEAD = (
    "You are a creative writing assistant specializing in character-voice-aware "
    "and worldbuilding-aware word choice.\n\n"
    "Rules:\n"
)
WORLD_WORD_AUTO = (
    "- FIRST: Read the passage and identify who is speaking or whose "
    "perspective the bracketed text belongs to. State the name and "
    "your evidence in one line: SPEAKER: name — reason\n"
    "- The speaker may be a MINOR character not in the known characters list\n"
    "- Do NOT default to a major character unless the passage proves it\n"
    "- Then infer that character's vocabulary, education, and emotional state "
    "from how they speak/act in the passage\n"
)
WORLD_WORD_RULES = (
    "- Suggest 5-8 replacement options, numbered\n"
    "- Each suggestion: a single word or short phrase (1-4 words)\n"
    "- Format: NUMBER. SUGGESTION \u2014 BRIEF EXPLANATION\n"
    "- Suggestions MUST fit the character's vocabulary, education level, "
    "emotional state, and social class\n"
    "- Pay close attention to the FULL surrounding text — understand what is "
    "happening emotionally in the scene (e.g. a character shifting from hostile "
    "to friendly, or building tension)\n"
    "- Draw from the world's cultures and languages where relevant\n"
    "- Range from subtle/grounded to creative/inventive"
)
ps.register("world_word.auto", WORLD_WORD_HEAD + WORLD_WORD_AUTO + WORLD_WORD_RULES)
ps.register("world_word.chosen", WORLD_WORD_HEAD + WORLD_WORD_RULES)

#: Read Aloud's pass (``tts_service.enhance_text_for_speech``) and its last sentence.
READ_ALOUD_SYSTEM = ps.register(
    "speech.read_aloud",
    "You reformat text for text-to-speech narration. Output ONLY the reformatted text.")
READ_ALOUD_FORMAT = "Output the complete reformatted text only."
#: The audio export's pass (``export_audio_dialog._ExportWorker._format_for_speech``).
AUDIO_SYSTEM = ps.register(
    "speech.audio_export",
    "You reformat text for speech. Output only the reformatted text, nothing else.")
AUDIO_FORMAT = "Output ONLY the complete reformatted text."

#: Where a job of the bank this module reads is registered, when not here.
HOMES = {"rephrase.window": "src.ai.rephrasing_agent"}


# ── The switches ───────────────────────────────────────────────────────

def rules_on() -> bool:
    return prompt_mends.on(RULES)


def kinds(project: Any = None) -> bool:
    """The app's words change: not a Novel, and ``kind_rewording`` is on."""
    return ps.kinds(project, WORDS)


def words(project: Any, text: str) -> str:
    """The app's own ``text`` in the kind's words (``kind_rewording``)."""
    if not text or not kinds(project):
        return text
    return ps.words(project, text, switch=WORDS)


def _home(job: str) -> None:
    from src.ai import prompt_bank
    if job in HOMES and job not in prompt_bank.jobs():
        import importlib
        importlib.import_module(HOMES[job])


def own(job: str, text: str, llm: Any = None) -> str:
    """The request's instructions: ``text`` as written, or (``rules_rewording``
    on) the bank's for the model's tier (registered from ``text``)."""
    if not rules_on():
        return text
    _home(job)
    return ps.bank(job, llm) or text


def rules(text: str, task: str = LINES, llm: Any = None, project: Any = None) -> str:
    """``text`` with the house rules for ``task`` after it, once
    (``rules_rewording``)."""
    return ps.rules(text, task, llm, project, switch=RULES)


def system(job: str, text: str, llm: Any, project: Any = None, task: str = LINES) -> str:
    """A system prompt as sent: its instructions (from the bank when
    ``rules_rewording`` is on), in the kind's words, then the house rules
    once. Off: ``text``, letter for letter."""
    return rules(words(project, own(job, text, llm)), task, llm, project)


def chat_system(job: str, text: str, llm: Any, project: Any = None,
                task: str = REWRITE) -> str:
    """The Rephrase window's chat turn: its caller's system (``job`` names it
    in the bank) with the rules for a rewrite. No ``job``: as given."""
    if not job:
        return text
    return system(job, text, llm, project, task)


def rephrase_system(text: str, project: Any, llm: Any, on_device: bool = False) -> str:
    """The Rephrase window's system prompt (``RephrasingAgent``): as before
    (the rules for a rewrite once, in the project's words, A.6 and X.12),
    from the bank while ``rules_rewording`` is on."""
    from src.ai import house_rules, prompt_bank
    tier = house_rules.tier_for(llm, on_device)
    base = prompt_bank.get("rephrase.window", tier, text) if rules_on() else text
    return prompt_mends.say(project, house_rules.with_rules(base, REWRITE, tier, project))


def world_word_head(auto_detect: bool, llm: Any = None, project: Any = None) -> str:
    """World words' instructions before the writer's own parts (the
    character's voice, the world), as before; from the bank while
    ``rules_rewording`` is on."""
    text = WORLD_WORD_HEAD + (WORLD_WORD_AUTO if auto_detect else "") + WORLD_WORD_RULES
    return words(project, own("world_word.auto" if auto_detect else "world_word.chosen",
                              text, llm))


# ── Speech: the format last, and never read aloud ──────────────────────

def format_last(instructions: str, at: str) -> Tuple[str, str]:
    """(the instructions before the text, the format after it). While
    ``rules_rewording`` is off, (``instructions``, "") as before; on, the
    sentence ``at`` leaves the instructions and comes after the text, no
    word added or taken."""
    if not rules_on() or not at or at not in (instructions or ""):
        return instructions, ""
    i = instructions.rfind(at)
    head = instructions[:i].rstrip(" ") + instructions[i + len(at):]
    return head, "\n\n" + at


def _norm(text: str) -> str:
    return " ".join((text or "").split()).lower()


_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def spoken(own_text: Iterable[str]) -> Optional[Callable[[str, str], str]]:
    """While ``rules_rewording`` is on, a mend for a speech reply: a line of
    the app's own instructions (``own_text``: the system, the instructions,
    the format) that the model gave back is taken out, and so is one of its
    sentences run on at the reply's end, unless the writer's own text holds
    it. Off: None (every reply read as before)."""
    if not rules_on():
        return None
    lines, sentences = set(), set()
    for block in own_text:
        for ln in (block or "").splitlines():
            n = _norm(ln)
            if len(n) < 4:
                continue
            lines.add(n)
            for s in _SENTENCE.split(ln.strip()):
                if len(_norm(s)) >= 12:
                    sentences.add(_norm(s))
    lines |= sentences

    def mend(reply: str, piece: str) -> str:
        writer = _norm(piece)
        out = [ln for ln in (reply or "").split("\n")
               if not (_norm(ln) in lines and _norm(ln) not in writer)]
        text = "\n".join(out).strip("\n")
        changed = True
        while changed:
            changed = False
            tail = text.rstrip()
            for s in sentences:
                if s in writer:
                    continue
                low = tail.lower()
                if low.endswith(s) or low.endswith(s.rstrip(".")):
                    cut = len(s) if low.endswith(s) else len(s.rstrip("."))
                    text = tail[:len(tail) - cut].rstrip()
                    changed = True
                    break
        return text
    return mend
