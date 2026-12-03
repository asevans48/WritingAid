"""When the chat changes the project, a list of the changes shows in the
chat (2 Dec)."""

from pathlib import Path

from src.ai import change_review as cr

ROOT = Path(__file__).resolve().parent.parent


def test_every_change_in_one_list():
    out = cr.review([("character", "Mara Vell"), ("faction_updated", "the Salt Court")],
                    ["World ▸ Encyclopedia: “Lighthouse keepers” added under History.",
                     "Story outline updated: climax"])
    assert out.splitlines() == [
        "Changes made (4):",
        "• Created character: Mara Vell",
        "• Updated faction: the Salt Court",
        "• World ▸ Encyclopedia: “Lighthouse keepers” added under History.",
        "• Story outline updated: climax"]


def test_what_was_not_done_is_listed_apart():
    out = cr.review([], ["Planner for Night 3: to-do “tides” added.",
                         "No chapter is open. Nothing was changed.",
                         "Delete the faction “Salt Court”: no, kept."])
    assert out.splitlines() == [
        "Changes made (1):", "• Planner for Night 3: to-do “tides” added.",
        "Not changed:", "• No chapter is open. Nothing was changed.",
        "• Delete the faction “Salt Court”: no, kept."]
    assert cr.review([], ["I can't do that. Nothing was changed."]).startswith("No changes made.")


def test_nothing_listed_when_nothing_happened():
    assert cr.review() == ""
    assert cr.under("A plain answer.") == "A plain answer."
    assert cr.under("Done.", [("place", "The Pier")]) == \
        "Done.\n\nChanges made (1):\n• Created place: The Pier"


def test_every_path_that_changes_the_project_shows_the_list():
    mw = (ROOT / "src/ui/main_window.py").read_text(encoding="utf-8")
    assert "change_review.under(display_response, created_elements, action_notes)" in mw
    assert "change_review.review(created_elements)" in mw             # writer mode
    assert '"\\n".join(f"✓ {n}" for n in action_notes)' not in mw
    reach = (ROOT / "src/ui/chat_reach_ui.py").read_text(encoding="utf-8")
    assert "change_review.review((), notes)" in reach                 # a typed request
