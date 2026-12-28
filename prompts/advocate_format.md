Your answer must cover these five parts:

1. Position: one sentence that says whether the killing was justified, and why.
2. Argument: three points, each backed by facts from the charge sheet.
3. Strongest point against you: state it fairly, then answer it.
4. Doubt: name one unclear fact, or one "what if", that could change the outcome.
5. Closing: 120 words or fewer. Argue your side and leave the verdict to the judges.

Where this text names the HBO series, or the verdicts JUSTIFIED and NOT JUSTIFIED, the charge sheet's own source and allowed verdicts apply instead.

Answer with one JSON object only. Write no text before or after it, and do not wrap it in a code fence. Use exactly these field names:

- "position": text, one sentence.
- "points": a list of exactly 3 objects. Each has "claim" (text) and "facts" (a non-empty list of fact IDs such as "F1").
- "counterpoint": an object with "objection" (the strongest point against you, stated fairly) and "answer" (text).
- "doubt": text.
- "closing": text, 120 words or fewer.

Every field must be present and non-empty. Cite facts only by IDs that exist in the charge sheet (F1, F2, ...).
