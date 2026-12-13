# explain-like-five-skill vs DreambigOu/ELI5

[DreambigOu/ELI5](https://github.com/DreambigOu/ELI5) is a Claude Code skill that explains a topic, code or error for a named audience (ages 5–40+, grade levels, job roles, family) by adapting vocabulary, analogies, tone, depth and framing. The idea of explaining for a *named* audience comes from there, and it is a good idea. This project keeps it and changes four things.

## 1. Fit is measured

ELI5 leaves audience fit to the prompt. Here, `readability.py` scores each draft: Flesch-Kincaid grade, average sentence length, jargon hits and code identifiers, against the audience's targets. The skill rewrites at most twice until it passes. If it still fails, the answer says the grade and the target.

## 2. Simplification is stated

ELI5's `SKILL.md` says: "Getting the core idea across at 80% accuracy is better than a 100% accurate explanation". Nothing tells the reader what was simplified or where an analogy breaks. Here, every answer ends with "What I simplified:", and technical readers also get "Where the analogy breaks:". The explanation stays just as simple; the reader just knows there is more.

## 3. Audiences are data

ELI5's audiences live inside a 1,253-word `SKILL.md`, so adding "my CFO" means editing the skill. Here, audiences are entries in `audiences.json` with a target grade, sentence length, jargon rule, analogy domains and framing. Add one line of JSON and the skill and the checker both pick it up.

## 4. Any agent, more evals

ELI5 installs with `cp -r ELI5/skills/eli5 ~/.claude/skills/eli5`. This skill installs with `npx skills add`, as a Claude Code plugin, or as a generated `AGENTS.md` block for Codex, Cursor, Gemini CLI and Copilot.

ELI5 has 3 eval cases (12 assertions) graded by Claude through the Claude Code CLI. This project has 30 cases checked by code (readability, banned terms, the "What I simplified" line, must-mention ideas, length), with optional LLM-graded checks against any Anthropic or OpenAI-compatible endpoint. Model results are not yet run.

## When to use which

- Use **explain-like-five-skill** when the explanation must really fit the reader and be honest about what it left out, in any agent.
- Use **ELI5** when you only use Claude Code and want its original prompt.
