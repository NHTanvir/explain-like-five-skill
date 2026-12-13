# explain-like-five-skill: ELI5 explanations for any audience, with a measured reading level

Explain anything to a 5-year-old, a manager or your mum — at a reading level the skill measures — and say what was simplified.

```
npx skills add NHTanvir/explain-like-five-skill
# "ELI5 what a database index is"  ·  "explain this diff to my manager"
python3 <skill-dir>/scripts/readability.py --audience age-10 answer.md
```

## What it does

You ask your agent to explain something for a reader: "ELI5 recursion", "explain this error to my dad", "what does this PR mean for the CFO?". The skill:

1. **Picks the audience** from your words (`age-5`, `parent`, `manager`, `executive`, `engineer` and 11 more). If it can't tell, it asks once.
2. **Drafts** from that reader's profile: target reading level, sentence length, jargon rule, where to take analogies from, and what to lead with.
3. **Measures** the draft with `readability.py` (Flesch-Kincaid grade, average sentence length, jargon and code identifiers) and rewrites at most twice until it passes.
4. **Ends honestly** with a "What I simplified:" line, and for technical readers a "Where the analogy breaks:" line.

The answer shape, for `parent`:

> A cache is a spare copy of something you use a lot. Think of the milk you keep in the fridge door. You don't go to the shop each time you want a drink. The computer does the same thing: it keeps a copy close by, so the next time is quick.
>
> What I simplified: a cache can go out of date, and the computer has to check it now and then.

## Install

**Any agent that supports skills (`npx skills`):**

```bash
npx skills add NHTanvir/explain-like-five-skill
```

**Claude Code plugin:**

```
/plugin marketplace add NHTanvir/explain-like-five-skill
/plugin install explain-like-five@explain-like-five-skill
```

**Claude Code by hand:**

```bash
git clone https://github.com/NHTanvir/explain-like-five-skill
cp -r explain-like-five-skill/skills/explain-like-five ~/.claude/skills/
```

**Codex, Cursor, Gemini CLI, Copilot:** copy `skills/explain-like-five/` into your repo and paste [`dist/AGENTS.block.md`](dist/AGENTS.block.md) into your `AGENTS.md` (or the agent's rules file). Read `<skill-dir>` as that folder's path.

The measuring step needs Python 3.11+ and nothing else. Without Python the skill still works; it just doesn't claim a grade.

## The readability checker

```bash
python3 skills/explain-like-five/scripts/readability.py --audience manager --allow "load balancer" draft.md
python3 skills/explain-like-five/scripts/readability.py --list
```

For the text "Our latency went up after the deploy because the cache missed. What I simplified: not much." with `--audience manager`, it prints:

```json
{
  "audience": "manager",
  "grade": 4.5,
  "avg_sentence_words": 8.0,
  "words": 16,
  "sentences": 2,
  "jargon_hits": ["cache", "latency"],
  "identifier_hits": [],
  "pass": false,
  "reasons": ["jargon used without a plain explanation: cache, latency"],
  "notes": ["only 16 words; the grade is rough for very short text"]
}
```

Exit code `0` = pass, `1` = fail, `2` = bad input (unknown audience, missing file, empty text).

How it scores:

- Code blocks, inline code and links are removed before the grade is computed.
- The grade is the standard Flesch-Kincaid formula with a simple vowel-group syllable counter. It is a guide, not an exact science, and it is noisy under about 30 words (the output says so).
- Jargon comes from `scripts/jargon.txt`. `ban` audiences fail on any hit. `explain` audiences pass when the same sentence explains the term ("a cache, which is a saved copy…"). `--allow` exempts the word the user asked about.
- Code identifiers (`camelCase`, `snake_case`, `call()`, anything in backticks) and code blocks fail for audiences with `allow_identifiers: false`.

## Audiences

| id | target grade | avg sentence words | jargon |
| --- | --- | --- | --- |
| `age-5` | 2 | 8 | ban |
| `age-10`, `grade-5` | 5 | 12 | ban |
| `age-15`, `grade-8` | 8 | 15–16 | explain |
| `parent`, `grandparent`, `friend` | 7 | 14–15 | ban |
| `manager`, `director` | 9 | 18 | explain, no code |
| `executive`, `designer`, `product-manager` | 10 | 18 | explain, no code |
| `new-hire`, `student` | 12 | 20 | explain |
| `engineer` | none | 25 | allow |

Add your own by appending to `skills/explain-like-five/audiences.json`:

```json
{"id": "my-cfo", "label": "our CFO", "target_grade_max": 10, "max_avg_sentence_words": 18,
 "jargon": "explain", "allow_identifiers": false,
 "analogy_domains": ["budgets", "audits"], "framing": "Cost, risk and the decision she owns."}
```

See [How do I add my own audience to ELI5?](docs/faq/how-do-i-add-my-own-audience.md)

## Evals

`evals/cases.jsonl` holds 30 cases: 10 concepts (database index, recursion, API, merge conflict, cache, DNS, encryption, 404 error, memory leak, load balancer) × 3 audiences (`age-5`, `parent`, `manager`). Code checks each answer for: readability pass, the "What I simplified:" line, banned terms, must-mention ideas and a word range.

```bash
export EVAL_PROVIDER=anthropic   # or openai (any OpenAI-compatible endpoint via OPENAI_BASE_URL)
export EVAL_MODEL=<model name>
export ANTHROPIC_API_KEY=...
python3 evals/run.py                      # writes evals/out/<case>.md, with the measure-and-rewrite loop
python3 evals/score.py evals/out          # deterministic checks
python3 evals/score.py evals/out --llm    # plus two LLM-graded yes/no checks
```

Results: **not yet run.** No model scores are published for v0.1. CI runs only the unit tests and never calls an API.

## Compared with DreambigOu/ELI5

[DreambigOu/ELI5](https://github.com/DreambigOu/ELI5) is a Claude Code skill that explains a topic, code or error for a named audience by adapting vocabulary, analogies, tone, depth and framing. This project builds on its audience idea and changes how fit and honesty are handled.

| | explain-like-five-skill | DreambigOu/ELI5 |
| --- | --- | --- |
| Audience fit | measured: FK grade, sentence length, jargon, identifiers | left to the prompt |
| What was simplified | always stated in a closing line | its `SKILL.md` prefers 80% accuracy and does not say what was cut |
| Audiences | data in `audiences.json`; add your own | built into its `SKILL.md` |
| Agents | `npx skills`, Claude Code plugin, `AGENTS.md` block | Claude Code (`cp -r` install) |
| Evals | 30 cases, deterministic checks, optional LLM checks | 3 cases (12 assertions) graded by Claude |
| License | MIT, named holder | MIT; its open issue notes the LICENSE names no holder |

Use ELI5 if you only use Claude Code and want its original prompt. More in [docs/vs-eli5.md](docs/vs-eli5.md).

## FAQ

- [How do I explain code to a non-technical manager?](docs/faq/how-do-i-explain-code-to-a-non-technical-manager.md)
- [How do I make Claude explain things like I'm 5?](docs/faq/how-do-i-make-claude-explain-things-like-im-5.md)
- [What reading level should a kids' explanation be?](docs/faq/what-reading-level-should-a-kids-explanation-be.md)
- [How do I explain a technical error to my parents?](docs/faq/how-do-i-explain-a-technical-error-to-my-parents.md)
- [How do I add my own audience to ELI5?](docs/faq/how-do-i-add-my-own-audience.md)

## Development

```bash
uv sync --locked
uv run pytest -q
uv run ruff check . && uv run mypy
python3 scripts/build_agents_block.py   # run after editing SKILL.md
```

## Limits

- English only. Flesch-Kincaid is an English formula.
- The grade is a guide. A low grade does not prove an explanation is correct; the "What I simplified" line and your own review still matter.
- Audience detection is rule-based from your words. There is no extra model call.

## License

MIT © 2026 NHTanvir
