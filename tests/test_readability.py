import json
import subprocess
import sys
from pathlib import Path

import pytest
import readability as r

SCRIPT = Path(r.__file__)
AUD = r.load_audiences()


def test_syllable_counts():
    words = {"cat": 1, "table": 2, "requires": 2, "complicated": 4, "information": 4, "understanding": 4, "make": 1}
    for word, expected in words.items():
        assert r.count_syllables(word) == expected, word


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("The cat sat on the mat.", -1.45),
        ("Understanding complicated information requires concentration.", 28.84),
    ],
)
def test_fk_grade_known_passages(text, expected):
    result = r.score_text(text, AUD["engineer"], jargon_terms=[])
    assert abs(result["grade"] - expected) <= 0.5


def test_fk_formula():
    assert r.fk_grade(100, 5, 150) == pytest.approx(0.39 * 20 + 11.8 * 1.5 - 15.59)
    assert r.fk_grade(0, 0, 0) == 0.0


def test_code_blocks_ignored_in_scoring():
    plain = "A list keeps things in order. You can add to the end."
    with_code = plain + "\n\n```python\nextraordinarily_complicated_identifier = instantiate_everything()\n```\n"
    a = r.score_text(plain, AUD["engineer"], jargon_terms=[])
    b = r.score_text(with_code, AUD["engineer"], jargon_terms=[])
    assert a["grade"] == b["grade"]
    assert a["words"] == b["words"]


def test_sentence_split_lists_and_headings():
    text = "# Title here\n\n- first item\n- second item\n\nOne sentence. Two sentence!"
    assert len(r.split_sentences(text)) == 5


def test_identifier_detection_camel_snake_backticks():
    text = "Call getUserName and read user_id, then run `npm test` and save()."
    hits = r.find_identifiers(text)
    assert "getUserName" in hits
    assert "user_id" in hits
    assert "`npm test`" in hits
    assert "save()" in hits
    assert r.find_identifiers("I bought an iPhone on eBay.") == []


def test_jargon_hits_for_ban_policy():
    result = r.score_text(
        "The cache keeps a copy. The API sends it back.", AUD["age-10"], jargon_terms=["cache", "API"]
    )
    assert result["jargon_hits"] == ["cache", "API"]
    assert not result["pass"]
    assert any("banned jargon" in reason for reason in result["reasons"])


def test_allow_terms_exempt_topic_word():
    result = r.score_text(
        "A cache keeps a copy close by. Then it is fast.", AUD["age-10"], jargon_terms=["cache"], allow_terms=["cache"]
    )
    assert result["jargon_hits"] == []


def test_explain_policy_accepts_explained_terms():
    text = "The app uses a cache, which is a saved copy of data. That makes pages load fast."
    assert r.score_text(text, AUD["manager"], jargon_terms=["cache"])["pass"]
    bare = "The cache is stale so pages break."
    assert not r.score_text(bare, AUD["manager"], jargon_terms=["cache"])["pass"]


def test_pass_and_fail_reasons():
    easy = "A dog can run. It is fun. We play in the sun."
    assert r.score_text(easy, AUD["age-5"], jargon_terms=[])["pass"]
    hard = (
        "Contemporary distributed infrastructure necessitates sophisticated orchestration "
        "methodologies alongside comprehensive observability instrumentation for organizations."
    )
    result = r.score_text(hard, AUD["age-5"], jargon_terms=[])
    assert not result["pass"]
    assert any("above the target" in reason for reason in result["reasons"])
    assert any("average sentence" in reason for reason in result["reasons"])


def test_manager_rejects_identifiers_and_code():
    result = r.score_text("We fixed parseDate.\n\n```\nx = 1\n```", AUD["manager"], jargon_terms=[])
    assert not result["pass"]
    assert result["identifier_hits"] == ["parseDate"]


def test_empty_text_is_input_error():
    with pytest.raises(r.InputError):
        r.score_text("   ", AUD["age-5"])


def run_cli(*args, stdin=""):
    return subprocess.run([sys.executable, str(SCRIPT), *args], input=stdin, capture_output=True, text=True)


def test_cli_pass_fail_exit_codes():
    ok = run_cli("--audience", "age-5", "-", stdin="A dog can run. It is fun.")
    assert ok.returncode == 0
    assert json.loads(ok.stdout)["pass"] is True
    bad = run_cli(
        "--audience", "age-5", "-", stdin="Comprehensive organizational methodologies necessitate sophistication."
    )
    assert bad.returncode == 1


def test_bad_audience_id_exits_2():
    proc = run_cli("--audience", "martian", "-", stdin="Hello there.")
    assert proc.returncode == 2
    assert "unknown audience" in proc.stderr


def test_missing_file_exits_2(tmp_path):
    assert run_cli("--audience", "age-5", str(tmp_path / "nope.md")).returncode == 2


def test_cli_list():
    proc = run_cli("--list")
    assert proc.returncode == 0
    assert "manager" in proc.stdout
