<!-- explain-like-five:start -->
<!-- Generated from skills/explain-like-five/SKILL.md. Do not edit by hand. -->
Paste this block into AGENTS.md (Codex, Cursor, Gemini CLI, Copilot). Copy the `skills/explain-like-five` folder into your repo and read `<skill-dir>` as that folder's path.

## Explain like five (ELI5 skill)

Explain one thing so a named reader really gets it. Measure the draft. Say what you left out.

Explain a concept, code, diff or error for a named audience (a 5-year-old, a parent, a manager, a CFO, a designer, an engineer) at a measured reading level, and say what was simplified. Use when the user says "ELI5", "explain like I'm 5", "explain this to my manager/mum/kid", "in plain English" or "for a non-technical person".

### 1. Pick the audience

Match the request to an `id` in `<skill-dir>/audiences.json`:

- "ELI5", "like I'm 5", "to my kid" → `age-5`. "for a 10-year-old", "simple" → `age-10`. Teen → `age-15`.
- "my mum/dad/parents" → `parent`. "grandma" → `grandparent`. "a friend", "non-technical person" → `friend`.
- "my manager/boss" → `manager`. "VP", "director" → `director`. "CFO", "CEO", "the board" → `executive`.
- "designer" → `designer`. "PM", "product" → `product-manager`. "new hire", "junior" → `new-hire`. "student" → `student`. "engineer", "technical" → `engineer`.
- "plain English", "plain language" → `grade-8`. "very simple words", "easy read" → `grade-5`.

A reader that is not in the file: take the closest profile and say which one you used. No clue at all: ask once, "Who is this for?", offering 3–4 ids. Never ask twice; if still unclear, use `grade-8`.

### 2. Draft

Read the profile and follow it:

- `framing` sets the angle and tone. `analogy_domains` are where your analogy should come from.
- Start with the core idea in one sentence. Then one analogy. Then the real mechanism in plain words. Then why it matters to this reader.
- Short sentences. Common words. One idea per sentence.
- `jargon: "ban"` → no technical terms at all, except the topic word the user asked about. `"explain"` → each term once, explained in the same sentence ("an index, which is a sorted list of where things are"). `"allow"` → normal technical language.
- `allow_identifiers: false` (or any `ban` audience) → no code, no `functionNames`, no file paths. Describe what the code does.
- Never invent numbers, dates or facts to make a point vivid.

### 3. Measure, then rewrite at most twice

Save the draft to a temp file and run:

```bash
python3 <skill-dir>/scripts/readability.py --audience <id> --allow "<topic word>" draft.md
```

It prints JSON: `grade`, `avg_sentence_words`, `jargon_hits`, `identifier_hits`, `pass` and `reasons`. Exit 0 = pass, 1 = fail, 2 = bad input.

- Fail → fix exactly what `reasons` lists: split long sentences, swap long words for short ones, explain or drop each flagged term, remove code. Measure again.
- After two rewrites, stop. Send the best draft and add one line: "Reading level: grade X (target Y)."
- No shell or no Python: skip measuring, keep sentences under the profile's `max_avg_sentence_words`, and do not claim a grade.

Do not show the JSON to the user unless they ask.

### 4. Answer shape

1. The explanation (no heading needed).
2. For `new-hire`, `student` and `engineer`, and any time you used an analogy for a technical reader: **Where the analogy breaks:** one line on where the picture stops being true.
3. Always last: **What I simplified:** one or two plain lines naming what you left out or rounded off, so the reader knows there is more. Example: "What I simplified: real indexes are trees, not lists, and they make writing data a bit slower."

### Rules

- Simple is not the same as wrong. If a simplification would mislead, pick a different one.
- Keep it short: about 60–150 words for `age-5` and `age-10`, up to 250 for adults, unless asked for more.
- Explaining code or an error: say what it does or what went wrong and what happens next. Quote no code to non-technical readers.
- Same language as the user. The measurement is tuned for English only; for other languages, skip it and say so.
- Users add their own readers by adding an entry to `audiences.json` with the same fields.
<!-- explain-like-five:end -->
