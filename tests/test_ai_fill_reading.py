"""B.10 (b), 17 Dec: AI fill's reader reads Gemma 4's slips (stored replies
of B.10's run, cut down; invented text)."""

from src.video_studio import ai_director as ad

DASH = '```json\n{\n  "scenes": [\n    {\n      - "name": "A",\n      "description": "a - \\"b\\""\n    }\n  ]\n}\n```'
LETTER = '{\n  "scenes": [\n    {\n      "name": "A",\n      "prompt": "x",\ns     "character_refs": []\n    }\n  ]\n}'
TWICE = ('```json\n{\n  "scenes": [\n    {"name": "A"}\n  ]\n}\n```\n\nWait, I see I only provided 1 '
         'scene. Let me complete it.\n\n```json\n{\n  "scenes": [\n    {"name": "A"},\n    {"name": "B"}\n  ]\n}\n```')


def test_a_dash_before_a_key_is_read():
    assert ad._safe_parse_json_object(DASH) == {"scenes": [{"name": "A", "description": 'a - "b"'}]}


def test_a_stray_letter_before_a_key_is_read():
    assert ad._safe_parse_json_object(LETTER)["scenes"][0]["character_refs"] == []


def test_the_last_of_two_blocks_is_taken():
    assert [s["name"] for s in ad._safe_parse_json_object(TWICE)["scenes"]] == ["A", "B"]


def test_good_json_and_junk_read_as_before():
    assert ad._safe_parse_json_object('{"a": "- \\"b"}') == {"a": '- "b'}
    assert ad._safe_parse_json_object('Here: {"a": 1} done') == {"a": 1}
    assert ad._safe_parse_json_object("no json here") is None
    assert ad._safe_parse_json_object('{"a": [1, 2,') is None          # cut off: still unread
