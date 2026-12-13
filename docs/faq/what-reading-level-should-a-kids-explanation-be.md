# What reading level should a kids' explanation be?

A common rule of thumb is to write a little below the child's school grade, with short sentences and everyday words. This skill's defaults are:

| Audience | Flesch-Kincaid grade (max) | Average words per sentence (max) | Technical terms |
| --- | --- | --- | --- |
| `age-5` | 2 | 8 | none |
| `age-10` | 5 | 12 | none |
| `age-15` | 8 | 16 | allowed if explained |

These are starting points, not research findings. Change them in `audiences.json` if they do not suit your child or class.

Keep in mind:

- A 5-year-old usually listens rather than reads. The grade is a proxy for "short words, short sentences".
- Flesch-Kincaid only counts syllables and sentence length. It cannot tell if an explanation makes sense. The skill also bans jargon for young readers and always says what it simplified.
- The grade is noisy for very short texts (under about 30 words), and the checker says so in its `notes`.

Check any text yourself:

```bash
python3 <skill-dir>/scripts/readability.py --audience age-10 story.md
```
