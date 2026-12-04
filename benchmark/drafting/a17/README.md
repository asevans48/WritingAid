# A.17's measurements (4 Dec, no model)

The scripts read the public-domain novels the app keeps in
`~/.creativeos/corpus_downloads` and write nothing. Run them from the
repository as `venv/bin/python benchmark/drafting/a17/<script>.py`.

- `measure.py`: a passage's distance from its writer, by length, with
  `voice_groups.separation` and with the per-measure distance.
- `measure2.py`: the per-measure distance against the writer's text cut
  into passages of the same length (AUC by passage length). Sets
  `draft_voice.PASSAGE_WORDS`, `YOURS_BELOW`, `NOT_YOURS_FROM`.
- `measure3.py`: how many of the writer's own words the match needs.
  Sets `drafted_text.THIN_BELOW` and `ENOUGH_FROM`, and prints the spread
  floor (`draft_voice.SPREAD_FLOOR` is half of it).
- `tells.py`: how often `ai_tells` flags human prose.

The figures are in A.17's Outcome
(`docs/publishing/pieces/183-A.17-voice-for-a-draft.md`).
