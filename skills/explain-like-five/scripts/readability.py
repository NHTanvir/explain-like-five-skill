#!/usr/bin/env python3
"""Score an explanation against an audience profile: FK grade, sentence length, jargon and identifiers."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_AUDIENCES = SCRIPT_DIR.parent / "audiences.json"
DEFAULT_JARGON = SCRIPT_DIR / "jargon.txt"
JARGON_POLICIES = ("ban", "explain", "allow")
SHORT_TEXT_WORDS = 30

FENCE_RE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.MULTILINE | re.DOTALL)
INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
URL_RE = re.compile(r"https?://\S+")
CAMEL_RE = re.compile(r"\b[a-z][a-z0-9]*[A-Z][A-Za-z0-9]*\b")
SNAKE_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b")
CALL_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_.]*\(\)")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")
SENTENCE_END_RE = re.compile(r"(?<=[.!?])[\"')\]”’]*\s+")
LIST_MARK_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+")
EXPLAIN_CUES = (
    " means ",
    " is a ",
    " is an ",
    " is like ",
    " are like ",
    " think of ",
    " kind of ",
    " called ",
    " which is ",
    " that is ",
    " in other words",
    "(",
    " — ",
    " - ",
    ": ",
)
NOT_IDENTIFIERS = {"iphone", "ipad", "ipod", "ebay", "macos", "ios", "youtube", "javascript"}


class InputError(Exception):
    """Bad input: unknown audience, unreadable file, empty text or invalid profile."""


def load_audiences(path: Path = DEFAULT_AUDIENCES) -> dict[str, dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read audiences file {path}: {exc}") from exc
    if not isinstance(data, list):
        raise InputError("audiences file must hold a JSON array")
    return {str(item["id"]): item for item in data}


def load_jargon(path: Path = DEFAULT_JARGON) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise InputError(f"cannot read jargon file {path}: {exc}") from exc
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def strip_code(text: str) -> tuple[str, int]:
    """Remove fenced code blocks and inline code; return prose and the number of fenced blocks."""
    blocks = len(FENCE_RE.findall(text))
    prose = FENCE_RE.sub("\n\n", text)
    prose = INLINE_CODE_RE.sub("code", prose)
    prose = URL_RE.sub("link", prose)
    return prose, blocks


def split_sentences(prose: str) -> list[str]:
    sentences: list[str] = []
    for para in re.split(r"\n\s*\n", prose):
        lines = [ln for ln in para.splitlines() if ln.strip()]
        units: list[str] = []
        for line in lines:
            if LIST_MARK_RE.match(line) or HEADING_RE.match(line) or not units:
                units.append(line)
            else:
                units[-1] += " " + line
        for unit in units:
            unit = HEADING_RE.sub("", LIST_MARK_RE.sub("", unit))
            unit = re.sub(r"[*_>|]", " ", unit)
            for part in SENTENCE_END_RE.split(unit):
                if WORD_RE.search(part):
                    sentences.append(part.strip())
    return sentences


def count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    if w.endswith("e") and not w.endswith(("le", "ee", "ye")):
        w = w[:-1]
    elif w.endswith("es") and not w.endswith(("ses", "zes", "ces", "ges", "xes", "shes", "ches")):
        w = w[:-2]
    elif w.endswith("ed") and not w.endswith(("ted", "ded")):
        w = w[:-2]
    groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(groups))


def fk_grade(words: int, sentences: int, syllables: int) -> float:
    if words == 0 or sentences == 0:
        return 0.0
    return 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59


def find_identifiers(text: str) -> list[str]:
    without_fences = FENCE_RE.sub(" ", text)
    hits: list[str] = []
    for match in INLINE_CODE_RE.finditer(without_fences):
        hits.append(f"`{match.group(1)}`")
    plain = URL_RE.sub(" ", INLINE_CODE_RE.sub(" ", without_fences))
    for regex in (CALL_RE, CAMEL_RE, SNAKE_RE):
        for match in regex.finditer(plain):
            token = match.group(0)
            if token.lower() not in NOT_IDENTIFIERS and token not in hits:
                hits.append(token)
    return hits


def find_jargon(sentences: list[str], terms: list[str]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    seen: set[str] = set()
    for term in terms:
        pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?:s|es)?(?![A-Za-z0-9])", re.IGNORECASE)
        for sentence in sentences:
            if term.lower() in seen:
                break
            if pattern.search(sentence):
                padded = f" {sentence.lower()} "
                explained = any(cue in padded for cue in EXPLAIN_CUES)
                hits.append({"term": term, "explained": explained})
                seen.add(term.lower())
    return hits


def score_text(
    text: str,
    audience: dict[str, Any],
    jargon_terms: list[str] | None = None,
    allow_terms: list[str] | None = None,
) -> dict[str, Any]:
    if not text.strip():
        raise InputError("text is empty")
    policy = audience.get("jargon", "allow")
    if policy not in JARGON_POLICIES:
        raise InputError(f"audience {audience.get('id')}: jargon must be one of {JARGON_POLICIES}")
    allowed = {t.lower() for t in allow_terms or []}
    terms = [t for t in (load_jargon() if jargon_terms is None else jargon_terms) if t.lower() not in allowed]
    allow_identifiers = bool(audience.get("allow_identifiers", policy == "allow"))

    prose, code_blocks = strip_code(text)
    sentences = split_sentences(prose)
    words = [w for s in sentences for w in WORD_RE.findall(s)]
    if not words:
        raise InputError("text has no words outside code blocks")
    syllables = sum(count_syllables(w) for w in words)
    grade = round(fk_grade(len(words), len(sentences), syllables), 1)
    avg = round(len(words) / len(sentences), 1)
    identifiers = find_identifiers(text)
    jargon = find_jargon(sentences, terms)

    reasons: list[str] = []
    target = audience.get("target_grade_max")
    if target is not None and grade > float(target):
        reasons.append(f"grade {grade} is above the target {target} for {audience['id']}")
    max_avg = audience.get("max_avg_sentence_words")
    if max_avg is not None and avg > float(max_avg):
        reasons.append(f"average sentence is {avg} words; the limit is {max_avg}")
    if policy == "ban" and jargon:
        reasons.append("banned jargon: " + ", ".join(h["term"] for h in jargon))
    if policy == "explain":
        unexplained = [h["term"] for h in jargon if not h["explained"]]
        if unexplained:
            reasons.append("jargon used without a plain explanation: " + ", ".join(unexplained))
    if not allow_identifiers:
        if identifiers:
            reasons.append("code identifiers in prose: " + ", ".join(identifiers))
        if code_blocks:
            reasons.append(f"{code_blocks} code block(s); this audience gets no code")

    notes: list[str] = []
    if len(words) < SHORT_TEXT_WORDS:
        notes.append(f"only {len(words)} words; the grade is rough for very short text")

    return {
        "audience": audience["id"],
        "grade": grade,
        "avg_sentence_words": avg,
        "words": len(words),
        "sentences": len(sentences),
        "jargon_hits": [h["term"] for h in jargon],
        "identifier_hits": identifiers,
        "pass": not reasons,
        "reasons": reasons,
        "notes": notes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check an explanation against an audience's reading level.")
    parser.add_argument("file", nargs="?", help="Markdown or text file to score; '-' reads stdin")
    parser.add_argument("--audience", "-a", help="audience id from audiences.json, e.g. age-10 or manager")
    parser.add_argument("--audiences", type=Path, default=DEFAULT_AUDIENCES, help="path to audiences.json")
    parser.add_argument("--jargon", type=Path, default=DEFAULT_JARGON, help="path to a jargon list, one term per line")
    parser.add_argument("--allow", action="append", default=[], help="term the user asked about; not counted as jargon")
    parser.add_argument("--list", action="store_true", help="list audience ids and exit")
    args = parser.parse_args(argv)
    try:
        audiences = load_audiences(args.audiences)
        if args.list:
            for aid, prof in audiences.items():
                print(f"{aid}\t{prof.get('label', '')}")
            return 0
        if not args.audience or not args.file:
            raise InputError("give --audience and a file (or '-' for stdin)")
        if args.audience not in audiences:
            raise InputError(f"unknown audience '{args.audience}'; known: {', '.join(audiences)}")
        if args.file == "-":
            text = sys.stdin.read()
        else:
            try:
                text = Path(args.file).read_text(encoding="utf-8")
            except OSError as exc:
                raise InputError(f"cannot read {args.file}: {exc}") from exc
        result = score_text(text, audiences[args.audience], load_jargon(args.jargon), args.allow)
    except InputError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
