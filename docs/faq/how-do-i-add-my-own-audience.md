# How do I add my own audience to ELI5?

Add an entry to `skills/explain-like-five/audiences.json`. You do not need to touch `SKILL.md`.

```json
{
  "id": "my-cfo",
  "label": "our CFO",
  "target_grade_max": 10,
  "max_avg_sentence_words": 18,
  "jargon": "explain",
  "allow_identifiers": false,
  "analogy_domains": ["budgets", "audits", "forecasts"],
  "framing": "Cost, risk and the decision she owns. Never invent numbers."
}
```

Fields:

- `id`: lowercase letters, digits and dashes. This is what you pass to `--audience`.
- `label`: how the reader is described in prompts.
- `target_grade_max`: highest Flesch-Kincaid grade allowed, or `null` for no limit.
- `max_avg_sentence_words`: highest average sentence length.
- `jargon`: `ban` (no terms from `jargon.txt`), `explain` (terms must be explained in the same sentence) or `allow`.
- `allow_identifiers` (optional): `false` fails code names and code blocks. Defaults to `true` only when `jargon` is `allow`.
- `analogy_domains`: where the skill should take analogies from.
- `framing`: one or two sentences on angle and tone.

Then ask for it by name: "explain this outage to my-cfo". Check it works:

```bash
python3 <skill-dir>/scripts/readability.py --list
python3 <skill-dir>/scripts/readability.py --audience my-cfo draft.md
```

To flag extra words for your team, add them to `scripts/jargon.txt`, one per line.

If you add audiences to this repo itself, keep the list at 16 or fewer and add each id to the routing list in `SKILL.md`; the tests check both.
