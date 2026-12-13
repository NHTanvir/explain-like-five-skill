import re
from pathlib import Path

import build_agents_block
import readability as r

SKILL = Path(r.__file__).resolve().parent.parent / "SKILL.md"
FIELDS = {"id", "label", "target_grade_max", "max_avg_sentence_words", "jargon", "analogy_domains", "framing"}
OPTIONAL = {"allow_identifiers"}


def test_audiences_schema_valid_and_ids_unique():
    import json

    data = json.loads(r.DEFAULT_AUDIENCES.read_text(encoding="utf-8"))
    ids = [a["id"] for a in data]
    assert len(ids) == len(set(ids))
    assert 10 <= len(data) <= 16
    for a in data:
        assert FIELDS <= set(a) <= FIELDS | OPTIONAL, a["id"]
        assert re.fullmatch(r"[a-z0-9-]+", a["id"])
        assert a["jargon"] in r.JARGON_POLICIES
        assert a["target_grade_max"] is None or isinstance(a["target_grade_max"], (int, float))
        assert isinstance(a["max_avg_sentence_words"], int)
        assert a["analogy_domains"] and all(isinstance(d, str) for d in a["analogy_domains"])
        assert a["framing"].strip()


def test_default_targets_match_plan():
    aud = r.load_audiences()
    assert (aud["age-5"]["target_grade_max"], aud["age-5"]["max_avg_sentence_words"], aud["age-5"]["jargon"]) == (
        2,
        8,
        "ban",
    )
    assert (aud["age-10"]["target_grade_max"], aud["age-10"]["max_avg_sentence_words"]) == (5, 12)
    assert aud["manager"]["allow_identifiers"] is False
    assert aud["engineer"]["target_grade_max"] is None


def test_skill_mentions_every_audience_id_or_fallback():
    text = SKILL.read_text(encoding="utf-8")
    for aid in r.load_audiences():
        assert f"`{aid}`" in text, aid


def test_skill_under_1000_tokens():
    text = SKILL.read_text(encoding="utf-8")
    estimate = max(len(text.split()) * 4 / 3, len(text) / 4)
    assert estimate <= 1000, estimate


def test_skill_frontmatter():
    text = SKILL.read_text(encoding="utf-8")
    assert text.startswith("---\nname: explain-like-five\ndescription: ")


def test_agents_block_up_to_date():
    assert build_agents_block.BLOCK.read_text(encoding="utf-8") == build_agents_block.build()


def test_jargon_list_has_no_duplicates():
    terms = [t.lower() for t in r.load_jargon()]
    assert len(terms) == len(set(terms))
