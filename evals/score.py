#!/usr/bin/env python3
"""Score generated answers against evals/cases.jsonl with deterministic checks and optional LLM assertions."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "explain-like-five" / "scripts"))

import readability  # noqa: E402

CASES = Path(__file__).resolve().parent / "cases.jsonl"
SIMPLIFIED_RE = re.compile(r"^\W*what i simplified\W*:", re.IGNORECASE | re.MULTILINE)
CASE_KEYS = {
    "id": str,
    "concept": str,
    "audience": str,
    "allow": list,
    "must_mention": list,
    "banned": list,
    "min_words": int,
    "max_words": int,
}
LLM_ASSERTIONS = (
    "Is the explanation factually correct about the core idea, with no statement that would mislead the reader?",
    "Does the 'What I simplified' line name something that was really simplified or left out?",
)


def load_cases(path: Path = CASES) -> list[dict[str, Any]]:
    cases = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        case = json.loads(line)
        for key, kind in CASE_KEYS.items():
            if not isinstance(case.get(key), kind):
                raise ValueError(f"{path}:{n}: '{key}' must be {kind.__name__}")
        cases.append(case)
    return cases


def _contains(text: str, term: str) -> bool:
    return re.search(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", text, re.IGNORECASE) is not None


def score_answer(answer: str, case: dict[str, Any], audiences: dict[str, dict[str, Any]]) -> dict[str, Any]:
    reasons: list[str] = []
    checks: dict[str, bool] = {}

    try:
        read = readability.score_text(answer, audiences[case["audience"]], allow_terms=case["allow"])
        checks["readability"] = bool(read["pass"])
        reasons += [f"readability: {r}" for r in read["reasons"]]
    except readability.InputError as exc:
        read = {}
        checks["readability"] = False
        reasons.append(f"readability: {exc}")

    checks["what_i_simplified"] = SIMPLIFIED_RE.search(answer) is not None
    if not checks["what_i_simplified"]:
        reasons.append("missing the 'What I simplified:' line")

    banned = [t for t in case["banned"] if _contains(answer, t)]
    checks["no_banned_terms"] = not banned
    if banned:
        reasons.append("banned terms: " + ", ".join(banned))

    missing = [m for m in case["must_mention"] if not any(_contains(answer, alt) for alt in m.split("|"))]
    checks["must_mention"] = not missing
    if missing:
        reasons.append("does not mention: " + "; ".join(missing))

    words = len(readability.WORD_RE.findall(answer))
    checks["length"] = case["min_words"] <= words <= case["max_words"]
    if not checks["length"]:
        reasons.append(f"{words} words; expected {case['min_words']}-{case['max_words']}")

    return {
        "id": case["id"],
        "pass": all(checks.values()),
        "checks": checks,
        "grade": read.get("grade"),
        "words": words,
        "reasons": reasons,
    }


def llm_assertions(answer: str, case: dict[str, Any], ask: Callable[[str], str]) -> dict[str, bool]:
    results = {}
    for question in LLM_ASSERTIONS:
        prompt = (
            f"Topic: {case['concept']}. Audience: {case['audience']}.\n\nAnswer to grade:\n{answer}\n\n"
            f"{question} Reply with only YES or NO."
        )
        results[question] = ask(prompt).strip().upper().startswith("YES")
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score answers in a folder (one <case id>.md per case).")
    parser.add_argument("answers", type=Path, help="folder with <case id>.md files, e.g. evals/out")
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--llm", action="store_true", help="also run LLM-graded assertions (needs API settings)")
    args = parser.parse_args(argv)

    audiences = readability.load_audiences()
    ask: Callable[[str], str] | None = None
    if args.llm:
        from run import chat, settings_from_env

        cfg = settings_from_env()
        ask = lambda prompt: chat(cfg, "You are a strict grader.", [{"role": "user", "content": prompt}])  # noqa: E731

    results = []
    for case in load_cases(args.cases):
        path = args.answers / f"{case['id']}.md"
        if not path.exists():
            results.append({"id": case["id"], "pass": False, "reasons": ["no answer file"]})
            continue
        answer = path.read_text(encoding="utf-8")
        result = score_answer(answer, case, audiences)
        if ask is not None:
            result["llm"] = llm_assertions(answer, case, ask)
            result["pass"] = result["pass"] and all(result["llm"].values())
        results.append(result)

    passed = sum(1 for r in results if r["pass"])
    print(json.dumps({"passed": passed, "total": len(results), "results": results}, indent=2))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
