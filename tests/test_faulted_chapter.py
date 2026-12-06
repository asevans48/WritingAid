"""A.27 (4 Dec): chapter 5 of the made-up project with faults planted."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drafting_project as dp  # noqa: E402


def _paras(text):
    return re.split(r"\n\s*\n", text)


def test_the_faulted_chapter_differs_in_exactly_the_planted_paragraphs():
    before, after = _paras(dp.chapter_text(5)), _paras(dp.faulted_chapter())
    assert len(before) == len(after)
    changed = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
    assert changed == {f["paragraph"] for f in dp.PLANTED}
    assert len(dp.PLANTED) == 8 and len(changed) == 8


def test_one_fault_alone_changes_one_paragraph():
    one = _paras(dp.faulted_chapter(which=["tense"]))
    whole = _paras(dp.chapter_text(5))
    assert sum(a != b for a, b in zip(one, whole)) == 1


def test_each_note_quotes_text_in_the_faulted_chapter():
    text = dp.faulted_chapter()
    for f in dp.PLANTED:
        assert f["quote"] in text, f["kind"]
        assert f["quote"] in f["faulted"]
        assert len(f["quote"].split()) <= 25
        assert f["problem"] and f["fix"]
        assert f["quote"] not in dp.original_paragraph(f), f["kind"]


def test_the_faults_are_what_they_say():
    by = {f["kind"]: f for f in dp.PLANTED}
    assert len(re.findall(r"\bgreat\b", by["repeated_word"]["faulted"])) == 6
    assert "a wave of dread washed over" in by["stock_phrase"]["faulted"]
    assert "blows" in by["tense"]["faulted"] and "It is the month" in by["tense"]["faulted"]
    assert len(re.findall(r"\b(he|she) \w+ \w+ly\b", by["dialogue_tags"]["faulted"])) >= 4
    assert "fourteen" in by["fact"]["faulted"]
    david = next(c for c in dp._characters() if c.id == "david")
    assert "Seventeen" in david.physical_description
    assert len(re.findall(r"\b\w+ly\b|\bvery\b", by["adverbs"]["faulted"])) >= 7


def test_the_two_seams():
    seams = [f for f in dp.PLANTED if f.get("seam")]
    assert {f["kind"] for f in seams} == {"summary", "restates"}
    text = _paras(dp.faulted_chapter())
    summary = next(f for f in seams if f["kind"] == "summary")
    # the next paragraph opens on "he", the boy the summary names
    assert text[summary["paragraph"] + 1] == summary["after"]
    assert " says he" in summary["after"] and "Ransome" in summary["faulted"]
    restates = next(f for f in seams if f["kind"] == "restates")
    assert restates["after"].startswith("But ")
    assert restates["faulted"].index(restates["quote"]) < restates["faulted"].index("But ")


def test_the_report_reads_back_unchanged():
    from src.ai.critique_parts import section_from_dict, section_to_dict
    report = dp.critique_report()
    ch = report.chapters[0]
    for s in ch.sections:
        again = section_from_dict(section_to_dict(s), ch.chapter_title, ch.chapter_index)
        assert section_to_dict(again) == section_to_dict(s)
    narrative = "\n".join(s.narrative for s in ch.sections)
    assert narrative.count("• Passage:") == 10          # eight planted, two not found
    assert narrative.count("**[MAJOR]**") + narrative.count("**[MINOR]**") == 11
    majors = [m for s in ch.sections for m in s.major_issues]
    assert any("fourteen" in m for m in majors)


def test_the_report_holds_notes_that_cannot_be_found():
    text = dp.faulted_chapter()
    other = {n["kind"]: n for n in dp.OTHER_NOTES}
    assert other["not_there"]["quote"] not in text
    mis = other["misquoted"]["quote"]
    assert mis not in text
    # misquoted by a few words: most of its words are in one sentence of the chapter
    words = set(mis.lower().split())
    best = max(re.split(r"(?<=[.;])\s+", text.replace("\n", " ")),
               key=lambda s: len(words & set(s.lower().split())))
    assert len(words & set(best.lower().split())) >= len(words) - 4
    assert other["whole"]["quote"] == ""


def test_a_project_built_without_faulted_is_unchanged(tmp_path):
    a = dp.build(tmp_path / "a")
    b = dp.build(tmp_path / "b", faulted=True)
    assert a.manuscript.chapters[4].content == dp.chapter_text(5)
    assert b.manuscript.chapters[4].content == dp.faulted_chapter()
    fa = (tmp_path / "a" / "Shaws.writerproj").read_bytes()
    c = dp.build(tmp_path / "c")
    fc = (tmp_path / "c" / "Shaws.writerproj").read_bytes()
    # the same build twice gives the same file but for the save times
    strip = lambda raw: re.sub(rb'"\d{4}-\d\d-\d\dT[\d:.]+"', b'""', raw)
    fc = fc.replace(str(tmp_path / "c").encode(), str(tmp_path / "a").encode())
    assert strip(fa) == strip(fc)
