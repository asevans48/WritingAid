"""A.6 (3 Dec): the prompt bank (a version per tier) and the house rules.
Fake models only."""

import os
import re
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import chat_short, house_rules as hr, model_tier as mt, prompt_bank as pb

chat_short.register()          # S.8: as main_window does when read; a test run alone needs it

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module", autouse=True)
def _one_app():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture(scope="module")
def chat_prompts():
    from src.ui.main_window import ChatWorker, OUTLINE_SYSTEM_PROMPT, WRITER_SYSTEM_PROMPT
    return ChatWorker.SYSTEM_PROMPTS, WRITER_SYSTEM_PROMPT, OUTLINE_SYSTEM_PROMPT


def test_a_tier_takes_its_own_version_else_the_nearest_smaller(monkeypatch):
    monkeypatch.setattr(pb, "_BANK", {})
    pb.register("job", "the old one", {mt.SMALL: "small", mt.LARGE: "large"})
    assert pb.get("job", mt.SMALL) == "small"
    assert pb.get("job", mt.MID) == "small"                       # the nearest smaller
    assert pb.get("job", mt.FRONTIER) == "large"
    assert pb.get("job", mt.NONE) == "the old one"
    assert pb.get("missing", mt.SMALL, "fallback") == "fallback"
    assert pb.which("job", mt.MID) == mt.SMALL


def test_the_chats_prompts_by_tier_and_write_modes(chat_prompts):
    prompts, writer, outline = chat_prompts
    assert pb.chat_system("general", mt.SMALL) == pb.GENERAL_SMALL
    assert pb.chat_system("general", mt.MID) == pb.GENERAL_MID
    assert pb.chat_system("general", mt.LARGE) == prompts["general"]
    assert pb.chat_system("general", mt.FRONTIER) == prompts["general"]
    assert pb.chat_system("plot", mt.MID) == prompts["plot"]          # its own, unchanged
    from src.ai import chat_short                                     # X.13: a small model's
    assert pb.chat_system("plot", mt.SMALL) == chat_short.short("chat.plot")   # short one
    assert pb.chat_system("writer", mt.MID) == writer
    assert pb.chat_system("writer", mt.MID, "outline") == outline


def test_the_preview_shows_the_prompt_that_is_sent(chat_prompts, monkeypatch):
    from src.ai import chat_preview
    _prompts, writer, outline = chat_prompts
    monkeypatch.setattr(chat_preview, "tier_for", lambda mode: mt.MID)
    assert chat_preview.system("writer", {}) == writer            # it showed another before
    assert chat_preview.system("writer", {"writer_output_mode": "outline"}) == outline
    assert chat_preview.system("general", {}) == pb.GENERAL_MID


def test_the_small_prompt_is_short_and_every_tag_it_names_is_run():
    assert len(pb.GENERAL_SMALL) < 3500
    src = (ROOT / "src/ui/main_window.py").read_text(encoding="utf-8")
    handled = set(re.findall(r"<(create_\w+)>\\s\*", src))
    named = set(re.findall(r"<(create_\w+)>", pb.GENERAL_SMALL)) | \
        set(re.findall(r"<(create_\w+)>", pb.GENERAL_MID))
    assert named and named <= handled, named - handled
    assert "<merge_elements>" in pb.GENERAL_MID and "<merge_elements>" not in pb.GENERAL_SMALL
    assert "Add or Skip" not in pb.GENERAL_SMALL + pb.GENERAL_MID


# ── House rules ──────────────────────────────────────────────────────

def test_short_rules_for_small_models_and_full_for_frontier():
    small = hr.lines("chat", mt.SMALL, NS(prose_profile=None))
    full = hr.lines("chat", mt.FRONTIER, NS(prose_profile=None))
    assert "Do not invent story facts. If the project does not say, say so." in small
    assert any(line.startswith("Do not invent story facts: names") for line in full)
    assert sum(len(x) for x in small) < sum(len(x) for x in full)
    assert not any("a note for the writer" in x for x in hr.lines("chat", mt.FRONTIER))
    assert any("a note for the writer" in x for x in hr.lines("critique", mt.FRONTIER))


def test_the_writers_spelling_and_do_not_write_list(monkeypatch):
    from src.utils import spelling_varieties as sv
    from src.data import prose_extras
    monkeypatch.setattr(sv, "current", lambda: {"british": True, "period": False})
    monkeypatch.setattr(prose_extras, "rules", lambda pp: ["suddenly", "very"])
    got = hr.lines("chat", mt.MID, NS(prose_profile=object()))
    assert "Use British spelling (colour, realise, travelled)." in got
    assert "Never write these (the writer's do-not-write list): suddenly; very." in got
    assert not any("British" in x for x in hr.lines("critique", mt.MID, NS(prose_profile=None)))


def test_the_kinds_words_for_another_kind(tmp_path):
    from scripts import kind_samples as ks
    pod = ks.build("podcast", tmp_path / "pod")
    got = hr.lines("chat", mt.MID, pod)
    # X.12: the line says the project's words without the Novel's ("chapter")
    assert any(line.startswith("This project calls each part “episode”") for line in got)
    assert not any("chapter" in line for line in got)
    assert hr.with_rules("Prompt.", "chat", mt.MID, pod).count("=== HOUSE RULES ===") == 1
    once = hr.with_rules("Prompt.", "chat", mt.MID, pod)
    assert hr.with_rules(once, "chat", mt.MID, pod) == once


def test_the_rephrase_prompt_carries_the_rules():
    from src.ai.rephrasing_agent import RephrasingAgent
    agent = RephrasingAgent(llm_client=None, use_local_model=True)
    assert "=== HOUSE RULES ===" in agent.REPHRASE_SYSTEM
    assert "=== HOUSE RULES ===" not in RephrasingAgent.REPHRASE_SYSTEM    # the class's own kept
    assert agent.REPHRASE_SYSTEM.startswith(RephrasingAgent.REPHRASE_SYSTEM.rstrip())


def test_a_small_model_gets_the_tags_only_when_asked_to_add():
    # A.9: measured, a 7B model added a plot event to every scene it wrote
    assert pb.chat_system("general", mt.SMALL, "", "Add a character: Ilse, a pilot.") == pb.GENERAL_SMALL
    plain = pb.chat_system("general", mt.SMALL, "", "Write two sentences where the lamp fails.")
    assert "<create_" not in plain and plain.startswith(pb.GENERAL_SMALL.split("TAGS")[0].strip()[:60])
    assert pb.chat_system("general", mt.SMALL) == pb.GENERAL_SMALL          # no message: as before
    assert pb.chat_system("general", mt.MID, "", "Write a line.") == pb.GENERAL_MID


def test_the_passage_critique_carries_its_rules():
    # A.9 (b): measured kept on each tier, so its rules are now sent
    from src.ai import passage_critique as pc
    seen = []

    class Fake:
        model = "fake"

        def generate_text(self, prompt, system_prompt=None, *a, **k):
            seen.append(system_prompt or "")
            return "WHAT WORKS:\n- Clear.\n\nSUGGESTION 1 (tightened):\nThe sea went dark.\nWHY: shorter."

    pc.critique_passage(Fake(), pc.PassageContext(passage="The sea went grey at dusk."))
    first = seen[0]
    assert first.startswith(pc.SYSTEM_PROMPT) and "=== HOUSE RULES ===" in first
    assert "Quote the manuscript word for word" in first      # a judging rule, short wording
    assert first.count("=== HOUSE RULES ===") == 1
