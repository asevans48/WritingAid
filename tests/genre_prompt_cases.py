"""A.50: the prompts a project with no genre card gets, built the same way
before and after the piece (tests/fixtures/genre_prompts_before.json was
made from this before A.50 changed any prompt). Made-up text only."""

from src.models.project import Chapter, Manuscript, ProseProfile, WriterProject

TEXT = ("The house stood at the end of the lane. Mara waited by the gate. "
        "\"You came back,\" said Tom. She did not answer him.\n\n"
        "Rain fell on the slates. Somewhere a door closed, and the dog began to bark. "
        "She counted the windows twice and found one more than she remembered.\n\n") * 6
GENRES = ("", "mystery")


def project(genre: str = "") -> WriterProject:
    p = WriterProject(name="Case", manuscript=Manuscript(title="Case"))
    p.prose_profile = ProseProfile(genre=genre)
    p.manuscript.chapters = [Chapter(id="c1", number=1, title="One", content=TEXT)]
    return p


def four_prompts(p: WriterProject, genre_text: str) -> dict:
    from src.ai import chapter_analysis_agent as caa
    genre = caa.resolve_genre_profile(genre_text)
    out = {}
    for cls in (caa.PacingAnalyzer, caa.VoiceAnalyzer, caa.TensionAnalyzer, caa.StyleAnalyzer):
        a = cls(project=p, manuscript=p.manuscript)
        section = a.run(TEXT, "One", 1, genre, "", "", None, None)
        prompt, system = a._build_prompt(TEXT, section, genre, "", "", None)
        out[cls.__name__] = [prompt, system]
    return out


def passage_prompt(p: WriterProject, compact: bool = False) -> str:
    from src.ai import passage_critique as pc
    start = TEXT.find("Rain")
    end = TEXT.find("bark.") + 5
    ctx = pc.build_context(p, p.manuscript.chapters[0], TEXT, start, end, compact=compact)
    return pc.build_prompt(ctx)


def all_prompts(genre_text: str) -> dict:
    p = project(genre_text)
    return {"four": four_prompts(p, genre_text), "passage": passage_prompt(p),
            "passage_compact": passage_prompt(p, compact=True)}
