# Changelog

## [Unreleased]

## [0.1.0]

### Added

- `explain-like-five` skill: picks an audience from the prompt, drafts, measures, rewrites at most twice and ends with "What I simplified:".
- `audiences.json` with 16 built-in readers, from `age-5` to `executive` and `engineer`. Add your own without editing the skill.
- `readability.py`: Flesch-Kincaid grade, average sentence length, jargon and code-identifier checks, with pass/fail JSON and exit codes.
- `jargon.txt`: common technical terms flagged for non-technical readers.
- Evals: 30 cases (10 concepts × 3 audiences), deterministic scoring, optional LLM-graded checks and a generator for Anthropic or OpenAI-compatible APIs.
- Claude Code plugin manifest and a generated `AGENTS.md` block for Codex, Cursor, Gemini CLI and Copilot.
