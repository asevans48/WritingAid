"""Proofing engines for the manuscript editor: grammar + readability.

Grammar comes from two layers, merged:

  * **LanguageTool** (``language_tool_python``, needs Java). A full
    rule-based grammar checker: agreement, confused words (its/it's,
    could of), a/an, punctuation, repeated words, and thousands more.
    Started lazily on a background thread — the first start takes a
    few seconds, and the very first run downloads the LanguageTool
    server (~260 MB) into ``~/.cache/language_tool_python``. Rules that
    misfire on fiction (smart quotes, dialog spanning paragraphs) and
    its spelling rule (the editor's own speller handles spelling, with
    the project's names) are disabled, and a suggestion that only adds
    or takes away a comma is the writer's choice (S.1). With LanguageTool's n-gram data
    installed (Settings ▸ Writing Tools ▸ Language, ``lt_ngrams``) it also catches more
    confused words; without it, nothing changes.
  * **Built-in rules** — fast regex rules that always run, so grammar
    checking works without Java and catches a few things LanguageTool
    lets through ("Their going", double negatives).

Readability: Flesch-Kincaid grade level and Flesch reading ease.

No Qt here; the editor drives these from a worker thread.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import threading
from dataclasses import dataclass, field, replace
from functools import lru_cache
from typing import Dict, List, Optional, Tuple


# Characters people (and smart-quote / Word conversion) type for an
# apostrophe. Between two letters they all mean the same thing: "don‘t",
# "donʼt", "don´t" and "don`t" are "don't".
APOSTROPHE_LIKE = "’‘ʼ′´`"
_APOS_BETWEEN_LETTERS = re.compile(r"(?<=[A-Za-z])[" + re.escape(APOSTROPHE_LIKE) + r"](?=[A-Za-z])")


LT_JVM_OPTIONS = "-Xmx512m -XX:+UseSerialGC"


@contextlib.contextmanager
def _jvm_memory_cap():
    """Launch LanguageTool's JVM with a fixed heap. By default it grows to
    several GB on long texts, memory a large local model needs."""
    if "JAVA_TOOL_OPTIONS" in os.environ:   # the user's own settings win
        yield
        return
    os.environ["JAVA_TOOL_OPTIONS"] = LT_JVM_OPTIONS
    try:
        yield
    finally:
        os.environ.pop("JAVA_TOOL_OPTIONS", None)


def normalize_apostrophes(text: str) -> str:
    """Replace apostrophe look-alikes inside words with "'". One character
    for one character, so offsets into the original text stay valid."""
    return _APOS_BETWEEN_LETTERS.sub("'", text or "")


# One word, contractions and possessives included ("didn't", "Mara's").
# Use on normalize_apostrophes() text so every apostrophe style matches.
WORD_TOKEN_RX = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*")

# For spelling: accented Latin letters belong to the word ("Ántonia", "café",
# "naïve"), so a word is never cut at its accent and the rest reported.
LETTERS = "A-Za-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u017F"
SPELL_TOKEN_RX = re.compile(rf"[{LETTERS}]+(?:['’][{LETTERS}]+)*")


def unaccented(word: str) -> str:
    """The word with its accents removed (café → cafe)."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", word)
                   if not unicodedata.combining(c))


def word_tokens(text: str) -> List[str]:
    """Words in ``text`` with contractions kept whole, any apostrophe style."""
    return WORD_TOKEN_RX.findall(normalize_apostrophes(text or ""))


# Like WORD_TOKEN_RX but hyphenated compounds are one word too ("one-half",
# "well-known"; U+2011 non-breaking hyphen included). A single hyphen
# between letters joins; dashes ("--", "—", "–") never do. For counting
# and repetition (overuse, echoes, word counts) — spelling checks the parts.
COMPOUND_TOKEN_RX = re.compile(r"[A-Za-z]+(?:(?:'|-|\u2011)[A-Za-z]+)*")


def compound_tokens(text: str) -> List[str]:
    """Words with contractions and hyphenated compounds kept whole."""
    return COMPOUND_TOKEN_RX.findall(normalize_apostrophes(text or ""))


@dataclass
class GrammarIssue:
    start: int
    end: int
    text: str
    message: str
    suggestions: List[str] = field(default_factory=list)
    rule_id: str = ""
    source: str = "builtin"     # builtin | languagetool

    def as_tuple(self) -> Tuple[int, int, str, str, List[str]]:
        return (self.start, self.end, self.text, self.message, self.suggestions)


# ── LanguageTool ────────────────────────────────────────────────────

# Rules that produce noise in fiction manuscripts or duplicate the
# editor's own spell checker.
LT_DISABLED_RULES = {
    "MORFOLOGIK_RULE_EN_US",        # spelling — handled by the editor (knows project names)
    "EN_QUOTES",                    # straight vs smart quotes
    "EN_UNPAIRED_QUOTES",           # multi-paragraph dialog leaves quotes open
    "EN_UNPAIRED_BRACKETS",
    "DASH_RULE",                    # em-dash style preferences
    "PUNCTUATION_PARAGRAPH_END",    # dialog fragments, headings
    "WORD_CONTAINS_UNDERSCORE",
    "EN_DIACRITICS_REPLACE",
    "ARROWS",
}


# S.1 (28 Nov 2026, the writer's answer to P.5 (c)): a suggestion that only
# adds or takes away a comma ("At last, he said", "suggested, hopefully") is
# the writer's choice in fiction, as the model's commas are (``proofread``):
# not flagged. A stray space by a comma ("word , next") or a doubled comma is
# still flagged.
_DOUBLED = re.compile(r",\s*[,.;:!?]|[.;:!?]\s*,")


def comma_choice(text: str, start: int, end: int, suggestions: List[str]) -> bool:
    """LanguageTool's first suggestion for ``text[start:end]`` only adds or
    takes away commas: the writer's choice, not an error."""
    if not suggestions:
        return False
    original, first = text[start:end], suggestions[0]
    if original.count(",") == first.count(","):
        return False
    if _DOUBLED.search(original) or _DOUBLED.search(first):
        return False
    strip = lambda t: " ".join(t.replace(",", " ").split())   # noqa: E731
    return strip(original) == strip(first)


_EXIT_HOOKED: set = set()


def _close_at_exit(engine: "LanguageToolEngine") -> None:
    """Stop the Java server when this process ends. Without it, every app
    run, script and test run that started LanguageTool left a server
    running with no parent (found 25 November 2026: dozens of them)."""
    if id(engine) in _EXIT_HOOKED:
        return
    _EXIT_HOOKED.add(id(engine))
    import atexit
    atexit.register(engine.close)


class LanguageToolEngine:
    """Process-wide LanguageTool instance (the Java server is heavy)."""

    _instance: Optional["LanguageToolEngine"] = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self._tool = None
        self.status = "idle"        # idle | starting | ready | unavailable | failed
        self.detail = ""
        self._start_lock = threading.Lock()
        self._check_lock = threading.Lock()
        self.ngrams = False         # started with LanguageTool's n-gram data (P.6)
        self._restart = False       # the data was added or removed: start again

    @classmethod
    def get(cls) -> "LanguageToolEngine":
        with cls._lock:
            if cls._instance is None:
                cls._instance = LanguageToolEngine()
            return cls._instance

    @staticmethod
    def prerequisites() -> Tuple[bool, str]:
        try:
            import language_tool_python  # noqa: F401
        except Exception:
            return False, "language-tool-python is not installed"
        if not shutil.which("java"):
            return False, "Java is not installed (LanguageTool needs it)"
        return True, ""

    def request_restart(self) -> None:
        """Start again before the next check (the n-gram data changed)."""
        self._restart = True

    def _restart_if_requested(self) -> None:
        if not self._restart:
            return
        with self._check_lock:
            self._restart = False
            if self._tool is not None or self.status == "ready":
                self.close()

    def ensure_started(self) -> bool:
        """Start the server if needed. Blocking — call from a worker thread."""
        self._restart_if_requested()
        if self.status == "ready":
            return True
        if self.status in ("unavailable", "failed"):
            return False
        with self._start_lock:
            if self.status == "ready":
                return True
            ok, why = self.prerequisites()
            if not ok:
                self.status, self.detail = "unavailable", why
                return False
            self.status = "starting"
            try:
                from src.utils.lt_ngrams import start_language_tool
                with _jvm_memory_cap():
                    tool, self.ngrams = start_language_tool("en-US")
                try:
                    tool.disabled_rules.update(LT_DISABLED_RULES)
                except Exception:
                    pass
                self._tool = tool
                self.status, self.detail = "ready", ""
                _close_at_exit(self)
                return True
            except Exception as e:
                self.status, self.detail = "failed", str(e)
                print(f"[proofing] LanguageTool failed to start: {e}")
                return False

    def check(self, text: str) -> List[GrammarIssue]:
        """Check ``text``; [] when LanguageTool isn't running."""
        if not text.strip() or not self.ensure_started():
            return []
        original, text = text, normalize_apostrophes(text)
        with self._check_lock:
            try:
                matches = self._tool.check(text)
            except Exception as e:
                print(f"[proofing] LanguageTool check failed: {e}")
                return []
        out = []
        for m in matches:
            rule = getattr(m, "rule_id", "") or getattr(m, "ruleId", "")
            if rule in LT_DISABLED_RULES:
                continue
            offset = getattr(m, "offset", 0)
            length = getattr(m, "error_length", None) or getattr(m, "errorLength", 0) or 0
            if length <= 0:
                continue
            suggestions = list(getattr(m, "replacements", None) or [])[:5]
            if comma_choice(text, offset, offset + length, suggestions):
                continue                    # a comma is the writer's choice (S.1)
            out.append(GrammarIssue(
                offset, offset + length, original[offset:offset + length],
                getattr(m, "message", "") or "Possible grammar issue",
                suggestions, rule, "languagetool"))
        return out

    def close(self) -> None:
        if self._tool is not None:
            try:
                self._tool.close()
            except Exception:
                pass
        self._tool, self.status, self.ngrams = None, "idle", False

    def describe(self) -> str:
        return {
            "idle": "LanguageTool (starts on first check)",
            "starting": "LanguageTool starting…",
            "ready": "LanguageTool, with n-gram data" if self.ngrams else "LanguageTool",
            "unavailable": f"basic rules only — {self.detail}",
            "failed": f"basic rules only — LanguageTool failed: {self.detail}",
        }.get(self.status, self.status)


# ── Built-in rules ──────────────────────────────────────────────────

_AN_EXCEPTIONS = {"hour", "hours", "honest", "honestly", "honor", "honour", "honorable",
                  "heir", "heirs", "herb", "herbs", "hourly"}
_A_EXCEPTIONS_PREFIX = ("uni", "use", "usu", "uti", "ure", "eu", "one", "once", "ewe", "uk", "u.")
_LEGIT_REPEATS = {"had", "that", "is", "do", "very", "no", "bye", "ha", "knock", "so", "really"}
_ABBREVIATIONS = {"mr", "mrs", "ms", "dr", "st", "vs", "etc", "e.g", "i.e", "jr", "sr", "prof", "no"}

_CONTRACTION_FIX = {
    "dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "cant": "can't",
    "isnt": "isn't", "wasnt": "wasn't", "arent": "aren't", "werent": "weren't",
    "couldnt": "couldn't", "shouldnt": "shouldn't", "wouldnt": "wouldn't",
    "havent": "haven't", "hasnt": "hasn't", "hadnt": "hadn't", "im": "I'm",
    "ive": "I've", "youre": "you're", "theyre": "they're", "thats": "that's",
}


def _issue(m: "re.Match", message: str, suggestions: List[str], rule: str,
           group: int = 0) -> GrammarIssue:
    return GrammarIssue(m.start(group), m.end(group), m.group(group), message,
                        suggestions, rule, "builtin")


def _match_case(src: str, repl: str) -> str:
    return repl[:1].upper() + repl[1:] if src[:1].isupper() else repl


def builtin_grammar(text: str) -> List[GrammarIssue]:
    """Fast regex grammar rules. Precision over recall: each rule targets
    patterns that are almost always wrong in prose. Apostrophe look-alikes
    are normalised first; reported text is the original."""
    original = text or ""
    issues = _builtin_grammar(normalize_apostrophes(original))
    for i in issues:
        i.text = original[i.start:i.end]
    return issues


def _builtin_grammar(text: str) -> List[GrammarIssue]:
    issues: List[GrammarIssue] = []
    add = issues.append

    for m in re.finditer(r"\b(\w+)\s+(\1)\b", text, re.IGNORECASE):
        if m.group(1).lower() not in _LEGIT_REPEATS:
            add(_issue(m, f"Repeated word: '{m.group(1)}'", [m.group(1)], "REPEATED_WORD"))

    for m in re.finditer(r"\b([Aa])\s+([A-Za-z][\w'-]*)", text):
        nxt = m.group(2).lower()
        if nxt in ("a", "an"):
            continue  # "a a" is a repeated word, reported separately
        vowel_sound = ((nxt[0] in "aeiou" and not nxt.startswith(_A_EXCEPTIONS_PREFIX))
                       or nxt in _AN_EXCEPTIONS)
        if vowel_sound and m.group(2) != m.group(2).upper():
            add(GrammarIssue(m.start(1), m.end(1), m.group(1),
                             "Use 'an' before a word that starts with a vowel sound",
                             [_match_case(m.group(1), "an")], "A_VS_AN"))
    for m in re.finditer(r"\b([Aa]n)\s+([A-Za-z][\w'-]*)", text):
        nxt = m.group(2).lower()
        consonant_sound = ((nxt[0] not in "aeiou" and nxt not in _AN_EXCEPTIONS
                            and not nxt.startswith("hon"))
                           or nxt.startswith(_A_EXCEPTIONS_PREFIX))
        if consonant_sound and m.group(2) != m.group(2).upper():
            add(GrammarIssue(m.start(1), m.end(1), m.group(1),
                             "Use 'a' before a word that starts with a consonant sound",
                             [_match_case(m.group(1), "a")], "AN_VS_A"))

    confused = [
        (r"\b([Tt]heir)\s+(?:going|coming|leaving|not|gonna|trying|being|here|there)\b",
         "“Their” is possessive — did you mean “they're” (they are)?", "they're", "THEIR_THEYRE"),
        (r"\b([Tt]heir)\s+(?:is|are|was|were)\b",
         "Did you mean “there” (as in “there is”)?", "there", "THEIR_THERE"),
        (r"\b([Tt]here)\s+own\b", "Did you mean the possessive “their”?", "their", "THERE_THEIR"),
        (r"\b([Yy]our)\s+(?:welcome|going|not|being|doing|gonna|kidding)\b",
         "Did you mean “you're” (you are)?", "you're", "YOUR_YOURE"),
        (r"\b([Ii]ts)\s+(?:a|an|been|not|going|raining|snowing|time|okay|true|over|getting)\b",
         "Did you mean “it's” (it is / it has)?", "it's", "ITS_ITS"),
        (r"\b([Ii]t's)\s+own\b", "Possessive “its” has no apostrophe.", "its", "ITS_OWN"),
        (r"\b(?i:more|less|better|worse|rather|other|fewer|greater|smaller)\s+(then)\b",
         "Comparisons use “than”.", "than", "THEN_THAN"),
        (r"\b([Aa]lot)\b", "“A lot” is two words.", "a lot", "ALOT"),
        (r"\b([Ii]rregardless)\b", "Use “regardless”.", "regardless", "IRREGARDLESS"),
    ]
    for rx, msg, fix, rule in confused:
        for m in re.finditer(rx, text):
            add(_issue(m, msg, [_match_case(m.group(1), fix)], rule, 1))

    for m in re.finditer(r"\b((?:[Cc]ould|[Ww]ould|[Ss]hould|[Mm]ight|[Mm]ust)\s+of)\b", text):
        modal = m.group(1).split()[0]
        add(_issue(m, f"Use “{modal.lower()} have” (or “{modal.lower()}'ve”), not “of”.",
                   [f"{modal} have", f"{modal}'ve"], "MODAL_OF", 1))

    for m in re.finditer(
            r"\b(?:don't|dont|doesn't|doesnt|didn't|didnt|won't|can't|cant|isn't|ain't|"
            r"wasn't|weren't|never|haven't|hasn't)\s+(?:\w+\s+){0,2}?"
            r"(nothing|nobody|none|nowhere|no one|no)\b", text, re.IGNORECASE):
        add(_issue(m, "Double negative — fine in dialect dialog, otherwise use "
                      "“anything / anybody / any”.", [], "DOUBLE_NEGATIVE"))

    agreement = [
        (r"\b(I)\s+(has|is|does|doesn't)\b", {"has": "have", "is": "am", "does": "do",
                                            "doesn't": "don't"}),   # "I was not" is correct
        (r"(?<!\b[Ii]f )(?<!\b[Ww]ish )(?<!\b[Aa]s if )(?<!\b[Tt]hough )"
         r"\b([Hh]e|[Ss]he|[Ii]t)\s+(have|don't|dont|are|were|do)\b",
         {"have": "has", "don't": "doesn't", "dont": "doesn't", "are": "is",
          "were": "was", "do": "does"}),
        (r"\b([Tt]hey|[Ww]e|[Yy]ou)\s+(has|is|was|doesn't|does)\b",
         {"has": "have", "is": "are", "was": "were", "doesn't": "don't", "does": "do"}),
    ]
    for rx, fixes in agreement:
        for m in re.finditer(rx, text):
            verb = m.group(2)
            # "Do he…?" questions and "he do" dialect are rare enough;
            # "it do" etc. still read as agreement errors in narration.
            add(GrammarIssue(m.start(2), m.end(2), verb,
                             f"Subject–verb agreement: “{m.group(1)} {verb}”.",
                             [fixes.get(verb.lower(), verb)], "AGREEMENT"))

    for m in re.finditer(r"\b(dont|doesnt|didnt|cant|isnt|wasnt|arent|werent|couldnt|"
                         r"shouldnt|wouldnt|havent|hasnt|hadnt|youre|theyre|thats)\b",
                         text, re.IGNORECASE):
        fix = _CONTRACTION_FIX[m.group(1).lower()]
        add(_issue(m, "Missing apostrophe in contraction.", [_match_case(m.group(1), fix)],
                   "CONTRACTION_APOSTROPHE", 1))

    for m in re.finditer(r"(?<![\w'’])(i)(?![\w'’])", text):
        add(_issue(m, "The pronoun “I” is always capitalized.", ["I"], "LOWERCASE_I", 1))
    for m in re.finditer(r"(?<![\w'’])(i)(['’](?:m|ve|ll|d))\b", text):
        add(_issue(m, "The pronoun “I” is always capitalized.", ["I" + m.group(2)],
                   "LOWERCASE_I", 0))

    for m in re.finditer(r"(\b\w+)([.!?])\s+([a-z])", text):
        if m.group(1).lower() in _ABBREVIATIONS:
            continue
        if re.search(r"\.\w\.$", text[max(0, m.start(1) - 3):m.end(2)]):
            continue  # e.g. / i.e.
        add(GrammarIssue(m.start(3), m.end(3), m.group(3),
                         "Sentence should start with a capital letter.",
                         [m.group(3).upper()], "SENTENCE_CAPITAL"))

    for m in re.finditer(r"([,;])(?=[A-Za-z])", text):
        add(_issue(m, "Add a space after the punctuation.", [m.group(1) + " "], "SPACE_AFTER_PUNCT"))
    for m in re.finditer(r"(?<=[a-z])\.(?=[A-Z][a-z])", text):
        add(_issue(m, "Add a space after the period.", [". "], "SPACE_AFTER_PERIOD"))
    for m in re.finditer(r"(?<=\S)( {2,})(?=\S)", text):
        add(_issue(m, "Extra spaces.", [" "], "DOUBLE_SPACE", 1))
    for m in re.finditer(r"\s+([,.;:!?])(?!\S*\.\w)", text):
        if m.group(1) in ".!?" and text[m.end():m.end() + 2] in ("..", ".."):
            continue
        add(_issue(m, "No space before punctuation.", [m.group(1)], "SPACE_BEFORE_PUNCT"))
    return issues


def merge_issues(*groups: List[GrammarIssue]) -> List[GrammarIssue]:
    """Merge issue lists. An issue lying entirely inside one already kept
    (earlier groups first, longer spans first) is a duplicate and dropped;
    partially overlapping issues are different problems and both kept
    ("dont" contraction + "dont know nothing" double negative)."""
    out: List[GrammarIssue] = []
    for group in groups:
        for issue in sorted(group, key=lambda i: (i.start, -(i.end - i.start))):
            if any(o.start <= issue.start and issue.end <= o.end for o in out):
                continue
            out.append(issue)
    return sorted(out, key=lambda i: (i.start, -(i.end - i.start)))


# ── Readability ─────────────────────────────────────────────────────

_WORD_RX = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
_SENT_RX = re.compile(r"[.!?…]+[\"”’')\]]*(?=\s|$)")
_SYLLABLE_OVERRIDES = {
    "the": 1, "every": 2, "everything": 3, "everyone": 3, "business": 2, "people": 2,
    "different": 3, "evening": 2, "family": 3, "interesting": 4, "beautiful": 3,
    "area": 3, "idea": 3, "real": 1, "being": 2, "poem": 2, "quiet": 2, "science": 2,
    "fire": 1, "hour": 1, "our": 1, "naive": 2, "create": 2, "created": 3,
}


@lru_cache(maxsize=50000)                      # a word is counted once (SP.4)
def count_syllables(word: str) -> int:
    """English syllable estimate (vowel groups with common corrections)."""
    w = word.lower().replace("’", "'").split("'")[0]
    w = re.sub(r"[^a-z]", "", w)
    if not w:
        return 0
    if w in _SYLLABLE_OVERRIDES:
        return _SYLLABLE_OVERRIDES[w]
    if len(w) <= 3:
        return 1
    w2 = re.sub(r"(?:[^laeiouy]es|[^laeiouy]ed|[^laeiouy]e)$", lambda m: m.group(0)[0], w)
    w2 = re.sub(r"^y", "", w2)
    groups = re.findall(r"[aeiouy]+", w2)
    n = len(groups)
    if re.search(r"(?:ia|io|ua|eo|iu)", w2) and not re.search(r"(?:tion|sion|cious|tious)", w2):
        n += len(re.findall(r"(?:ia|io|ua|eo|iu)", w2))
    return max(1, n)


@dataclass
class Readability:
    words: int
    sentences: int
    syllables: int
    fk_grade: float
    reading_ease: float

    @property
    def ease_label(self) -> str:
        e = self.reading_ease
        for cap, label in ((30, "very difficult"), (50, "difficult"), (60, "fairly difficult"),
                           (70, "standard"), (80, "fairly easy"), (90, "easy")):
            if e < cap:
                return label
        return "very easy"

    @property
    def grade_label(self) -> str:
        g = self.fk_grade
        if g < 6:
            return "elementary"
        if g < 9:
            return "middle school"
        if g < 13:
            return "high school"
        if g < 16:
            return "college"
        return "graduate"


def readability(text: str) -> Optional[Readability]:
    """Flesch-Kincaid grade level and Flesch reading ease, or None when
    there's too little text for a meaningful score."""
    kept = _readability(text or "")
    return replace(kept) if kept is not None else None


@lru_cache(maxsize=4)                          # the same text is not counted twice (SP.4)
def _readability(text: str) -> Optional[Readability]:
    text = normalize_apostrophes(text or "")
    words = _WORD_RX.findall(text)
    if len(words) < 3:
        return None
    sentences = max(1, len(_SENT_RX.findall(text)) or 1)
    # Paragraphs without terminal punctuation (headings, dialog fragments)
    # still end a sentence.
    for para in re.split(r"\n+", text):
        p = para.strip()
        if p and not re.search(r"[.!?…][\"”’')\]]*$", p) and _WORD_RX.search(p):
            sentences += 1
    syllables = sum(count_syllables(w) for w in words)
    wps = len(words) / sentences
    spw = syllables / len(words)
    grade = 0.39 * wps + 11.8 * spw - 15.59
    ease = 206.835 - 1.015 * wps - 84.6 * spw
    return Readability(len(words), sentences, syllables,
                       round(max(0.0, grade), 1), round(max(0.0, min(100.0, ease)), 1))
