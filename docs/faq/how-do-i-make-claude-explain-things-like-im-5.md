# How do I make Claude explain things like I'm 5?

Install the skill and say "ELI5":

```bash
npx skills add NHTanvir/explain-like-five-skill
```

```
ELI5 what a database index is
```

The skill picks the `age-5` profile: Flesch-Kincaid grade 2 or lower, about 8 words per sentence, no technical terms except the one you asked about, and analogies from toys, snacks, animals and the playground. It measures the draft and rewrites it up to twice until it passes.

Every answer ends with a line like:

> What I simplified: real indexes are trees, not lists.

That line is the difference from a plain "explain like I'm 5" prompt. The explanation stays very simple, and you still know what was left out.

Want something a bit older? Say "for a 10-year-old" (`age-10`) or "for a teenager" (`age-15`).
