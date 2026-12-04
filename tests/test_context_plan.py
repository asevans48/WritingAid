"""A.7 (3 Dec): the context by the model's tier and the message, the
critique's whole chapter on large models, and two rules checked after the
reply. Fakes only."""

import os
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.ai import context_plan as cp, model_tier as mt, reply_checks as rc
from src.ai.llm_client import LLMProvider

ROOT = Path(__file__).resolve().parent.parent


def test_todays_amounts_are_the_mid_tiers():
    assert cp.Plan(mt.MID).count(25) == 25
    assert cp.Plan(mt.SMALL).count(25) == 12 and cp.Plan(mt.SMALL).count(1) == 1
    assert cp.Plan(mt.LARGE).count(8000) == 16000
    assert cp.Plan(mt.FRONTIER).count(20) == 60


def test_what_the_message_names_comes_first():
    people = [NS(name="Ana"), NS(name="Mara Vell"), NS(name="Tobin"), NS(name="Al")]
    plan = cp.Plan(mt.SMALL, "What would Tobin say to mara vell?")
    assert [p.name for p in plan.named_first(people)] == ["Mara Vell", "Tobin", "Ana", "Al"]
    assert [p.name for p in cp.Plan(mt.SMALL, "").named_first(people)][0] == "Ana"
    assert [p.name for p in cp.Plan(mt.SMALL, "Albatross").named_first(people)][0] == "Ana"


def test_the_chats_tier_is_read_without_building_the_model(monkeypatch):
    from src.ai import chat_preview
    monkeypatch.setattr(chat_preview, "tier_for", lambda mode: mt.SMALL)
    assert cp.for_chat("general", "hi").tier == mt.SMALL
    monkeypatch.setattr(chat_preview, "tier_for", lambda mode: mt.NONE)
    assert cp.for_chat("general").tier == mt.MID                   # nothing sent: as before


def test_a_small_models_share_of_the_prompt_budgets():
    from src.ai import chat_room
    assert cp.room_scale(mt.SMALL, 1.0) == 0.5 and cp.room_scale(mt.MID, 1.0) == 1.0
    assert chat_room.grow(0.5, 8000)[0] == 4000                    # it was never under 1
    assert chat_room.chars(15000, 0.5) == 7500


class Fake:
    def __init__(self, provider, model, context):
        self.provider, self.model, self.context_tokens = provider, model, context
        self.server_url = "http://10.9.9.9:4000/v1"


def test_the_critique_reads_the_whole_chapter_on_large_and_frontier():
    assert cp.excerpt_words(Fake(LLMProvider.CLAUDE, "claude-opus-4-7", 200_000), 2500) == 12000
    assert cp.excerpt_words(Fake(LLMProvider.SERVER, "gpt-oss-120b", 131_072), 2500) == 12000
    assert cp.excerpt_words(Fake(LLMProvider.MLX_LOCAL, "gemma-4-31b", 32768), 2500) == 2500
    tight = cp.excerpt_words(Fake(LLMProvider.CLAUDE, "claude-opus-4-7", 16384), 2500)
    assert 2500 <= tight < 12000                                    # kept to its room
    assert cp.excerpt_words(None, 2500) == 2500


# ── Checked after the reply ──────────────────────────────────────────

def test_the_do_not_write_list_is_checked(monkeypatch):
    from src.data import prose_extras
    monkeypatch.setattr(prose_extras, "broken",
                        lambda pp, text: [("suddenly", 2)] if "suddenly" in text else [])
    out = rc.notes(NS(prose_profile=object()), "Suddenly she ran. Then suddenly stopped.")
    assert out == ["Note: the reply uses “suddenly” (2), on your do-not-write list."]
    assert rc.under("Fine.", NS(prose_profile=object())) == "Fine."


def test_a_chapter_cited_but_not_read_is_noted():
    log = [{"round": 1, "calls": [{"tool": "manuscript_map", "params": {}}]},
           {"round": 2, "calls": [{"tool": "read_chapter", "params": {"ref": "Ch3"}}]}]
    reply = "The key is in Ch 3, and lost again in chapter 7."
    assert rc.notes(NS(prose_profile=None), reply, log) == [
        "Note: the reply cites Ch 7, which it did not read in full this time."]
    assert rc.notes(NS(prose_profile=None), reply, None) == []      # not a reading run


def test_the_chats_gathering_goes_through_the_plan():
    src = (ROOT / "src/ui/main_window.py").read_text(encoding="utf-8")
    body = src.split("    def _build_chat_context")[1].split("\n    def ")[0]
    assert "context_plan.for_chat(mode, user_message)" in body
    for old in ("fp.events[:25]", "ch.content[:8000]", "all_chapters[:20]",
                "prev_ch.content[-500:]", "wb.factions[:8]", "project.characters[:char_limit]"):
        assert old not in body, old
    assert "reply_checks.under(display_response" in src
