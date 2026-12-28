# Lessons learned

Corrections made once, so they are not made again. Each line is a rule and the turn that taught it. Read this before planning. A rule that holds across several turns can move into AGENTS.md.

- Answer every open question in a plan before approving it. Unanswered questions become silent defaults (Turn 02).
- Check the model name in the status line before every turn. OpenCode falls back to a free model when credit runs out (Turn 01b).
- A key-detection pattern must match the real key format, `sk-or-v1-` with its hyphens, and its test must not flag itself (Turn 01 plan review).
- A test that has never been seen failing proves nothing. Break the code on purpose once, watch the test fail, then restore it (Session 7, Turn 02 open item).
- Never paste a key into OpenCode or a chat. Keys go only into `.streamlit/secrets.toml` or the deployment's secrets settings (23 Dec).
- OpenCode keeps a separate model for Plan and Build. Check the model after every switch between them (Turn 05b).
- Run deliberate breaks one at a time. A restore that runs in the same batch can undo the break before the test runs (Turn 05).
- Reasoning models can spend the whole max_tokens budget thinking and return an empty answer. Control the reasoning effort and leave room for the answer (Turn 06 probe).
- Never run the coding agent on the app's key. The build turns spent the whole course key (Turn 06b).
- Free models answer 429 for a while and then work again. One probe proves little. Probe twice and plan for waits (Turn 06b).
- Changing any input on a Streamlit page restarts the script and ends a long trial running in it. Tell the user to leave the page alone (Turn 07).
- Free models fail in a new place on almost every run. Swapping one failing model at a time wastes hours. For a demo that must work, a cheap paid model on a key with a hard credit limit costs about a cent a trial (Turn 08).
- A free model's daily quota can end a turn in the middle of a deliberate break. After any interrupted turn, search for leftover breaks and run the full suite before trusting the result (Turn 10).
- Streamlit Community Cloud reruns app.py after a push but can keep imported modules from before. After a push that changes the package, reboot the app and check it (Turn 10).
