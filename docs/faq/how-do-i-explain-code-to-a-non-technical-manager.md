# How do I explain code to a non-technical manager?

Lead with what the code means for them, not how it works: what it changes for users, what it costs, what could go wrong and what you need from them. Then give one picture from their world (teams, budgets, supply chains), and stop.

With this skill installed, ask your agent:

```
explain this diff to my manager
```

The skill uses the `manager` profile: grade 9 or lower, sentences around 18 words, every technical term explained in the same sentence, and **no code or function names**. It checks the draft with:

```bash
python3 <skill-dir>/scripts/readability.py --audience manager draft.md
```

If the draft names `parseInvoice()` or includes a code block, the check fails with "code identifiers in prose", and the skill rewrites it as "the part that reads invoices".

The answer ends with "What I simplified:" so your manager knows which details were left out. For a VP or CFO, say so: the skill switches to `director` or `executive`, which lead with the decision and the risk.
