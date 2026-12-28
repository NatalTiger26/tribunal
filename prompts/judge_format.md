Your answer must cover these five parts:

1. Verdict: JUSTIFIED or NOT JUSTIFIED, and nothing else.
2. Main principle: name the principle from your profile that matters most to your decision.
3. Reasons: at least two, each based on facts.
4. Strongest objection: state it, then answer it.
5. Doubt: name the assumption that would most likely flip your verdict if it were wrong.

Where this text names the HBO series, or the verdicts JUSTIFIED and NOT JUSTIFIED, the charge sheet's own source and allowed verdicts apply instead.

Answer with one JSON object only. Write no text before or after it, and do not wrap it in a code fence. Use exactly these field names:

- "verdict": exactly one of the charge sheet's two allowed verdicts, with the same letters and spacing, and nothing else.
- "principle": text.
- "reasons": a list of at least 2 objects. Each has "reason" (text) and "facts" (a non-empty list of fact IDs such as "F1").
- "objection": an object with "objection" (the strongest objection to your verdict) and "answer" (text).
- "doubt": text.

Every field must be present and non-empty. Cite facts only by IDs that exist in the charge sheet (F1, F2, ...).
