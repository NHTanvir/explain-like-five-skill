import readability
import score

AUD = readability.load_audiences()
CASE = {
    "id": "cache--parent",
    "concept": "a cache",
    "audience": "parent",
    "allow": ["cache"],
    "must_mention": ["copy|keep", "fast|quick"],
    "banned": ["TTL"],
    "min_words": 20,
    "max_words": 200,
}
GOOD = (
    "A cache is a spare copy of something you use a lot. Think of the milk you keep in the fridge door. "
    "You do not go to the shop each time you want a drink. The computer does the same thing. "
    "It keeps a copy close by, so the next time is quick.\n\n"
    "What I simplified: a cache can go out of date, and the computer has to check it."
)


def test_good_answer_passes():
    result = score.score_answer(GOOD, CASE, AUD)
    assert result["pass"], result["reasons"]


def test_score_requires_what_i_simplified_line():
    answer = GOOD.split("What I simplified")[0]
    result = score.score_answer(answer, CASE, AUD)
    assert not result["checks"]["what_i_simplified"]
    assert not result["pass"]


def test_simplified_line_accepts_bold_markdown():
    answer = GOOD.replace("What I simplified:", "**What I simplified:**")
    assert score.score_answer(answer, CASE, AUD)["checks"]["what_i_simplified"]


def test_score_banned_terms_fail():
    result = score.score_answer(GOOD + " Each copy has a TTL.", CASE, AUD)
    assert not result["checks"]["no_banned_terms"]
    assert "banned terms: TTL" in result["reasons"]


def test_must_mention_and_length():
    result = score.score_answer("A dog runs.\n\nWhat I simplified: dogs.", CASE, AUD)
    assert not result["checks"]["must_mention"]
    assert not result["checks"]["length"]


def test_cases_jsonl_schema():
    cases = score.load_cases()
    assert len(cases) == 30
    assert len({c["id"] for c in cases}) == 30
    assert len({c["concept"] for c in cases}) == 10
    for case in cases:
        assert case["audience"] in AUD
        assert case["min_words"] < case["max_words"]
        assert case["must_mention"]


def test_llm_assertions_use_injected_grader():
    seen = []

    def fake(prompt):
        seen.append(prompt)
        return "YES"

    result = score.llm_assertions(GOOD, CASE, fake)
    assert all(result.values())
    assert len(seen) == len(score.LLM_ASSERTIONS)


def test_score_cli_reports_missing_answers(tmp_path):
    assert score.main([str(tmp_path)]) == 1
