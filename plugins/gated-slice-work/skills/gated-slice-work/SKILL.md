---
name: gated-slice-work
description: Runs one small, gated work slice on any project that has AI_WORKFLOW/PROJECT.json, keeps a TXT log, and stops after delivering; also sets up a new project for this way of working. Use when the user attaches a project zip containing AI_WORKFLOW/, says "next slice", "start", "OVERRIDE", "approved", or asks to set up a project for slice work.
---

# Gated slice work

One slice per chat. Chats share state only through the zip: `AI_WORKFLOW/STATE.json`, `PROGRESS.md`, `logs/`. Talk to the owner in plain, short words and explain any term with an example. Never open a big file whole.

## Step 0: always first
1. Unzip what the owner attached. If his project has no `AI_WORKFLOW/` folder, it is a new project. The starter kit may be in this skill's own folder: run `find / -type d -path '*gated-slice-work*/kit/AI_WORKFLOW' 2>/dev/null | head -1`. If it prints a path, copy that folder next to his project (the work folder's top level). If not, tell him to attach the starter kit zip together with the project, and stop.
2. If `AI_WORKFLOW/PROJECT.json` is missing but `AI_WORKFLOW/INIT.md` exists, this project is not set up yet: read `INIT.md` and follow it instead of this file.
3. Read `AI_WORKFLOW/START.md` (the project's boot sheet). Always, even if you know this skill. Run the setup commands it lists.
4. `python AI_WORKFLOW/tools/slice.py start`, adding `--log <the owner's TXT file(s)>` if he attached any, or `--override` only if he wrote OVERRIDE. It runs gate 1 and names the next entry. On STOP, tell the owner the reason in one or two lines and stop.
5. The entry's `kind` decides the chat: `slice` (below), or `review` or `audit` (read the matching section of `AI_WORKFLOW/ref/chat-types.md`).

## Checklist (copy and tick)
```
- [ ] 1 Start gate passed (slice.py start)
- [ ] 2 Read only what the entry lists
- [ ] 3 Plan in plain words, written into the log (gate 3)
- [ ] 4 Scope and protected-area check (gates 2 and 4)
- [ ] 5 slice.py begin ID, then make the change (gate 5)
- [ ] 6 Tests (gate 6)
- [ ] 7 House-rules check (gate 7)
- [ ] 8 slice.py finish; send the files; stop (gate 8)
```
After steps 3, 5 and 6 write one line in the chat: `CHECKPOINT ID: <what is done>`. The owner sees only the chat, and a chat can end at the usage limit.

## The eight hard gates
**1. Start.** Stop if the zip, `STATE.json`, `PROJECT.json` or `START.md` is missing, the version differs from `STATE.json`, an entry is `in_progress`, or the last slice was delivered but the owner gave neither its TXT log nor "OVERRIDE". `slice.py start` checks this. OVERRIDE skips only the "was tested" check, never another gate; mention every overridden slice in the log. A FAIL in a returned log means fixing that slice first. If `start` reports files changed outside the workflow, the owner edited them himself: his version is the truth, say so in the log.

**2. Scope.** Stop and propose a split if the change needs more files than `max_files` in `PROJECT.json` (test files do not count), a new screen the house rules say needs an approved mockup first, or an answer only the owner can give (`needs_owner`, or anything the project's notes leave open). A question he left unanswered is not an approval.

**3. Plan.** Before the first change, write in the log and post in the chat, in simple words: what will be added, the effect, how it works. Small slice: post it and carry on. Big slice (`size: big`): post it and stop until the owner writes "approved".

**4. Protected areas.** Ask first, then wait, before touching anything `start` lists as PROTECTED, and always before anything that deletes or overwrites the owner's data. Say which area and what you would change.

**5. Patch.** `mode` in `PROJECT.json` decides:
- `zip`: begin with `slice.py begin ID`, change the source folder with exact-match edits (the text must match exactly once; if not, stop and re-read, never force it), then `slice.py diff ID short_name`. It writes `patches/NN_ID_name.diff` and proves old tree + patch = new tree.
- `blocks`: the owner applies changes by hand. Read only the lines you need from his files (ask for a specific part or a console script, never the whole file). Write `blocks.json`, a list of `{file, find, replace, why}`, then `slice.py blocks ID blocks.json`. Every Find must match exactly once and the result must parse, or nothing changes. Give him `NN_ID.blocks.md`: Find and Replace in separate boxes.
Never edit a test or a file outside the source folder to make something pass. A FAIL from the tool means the work is not delivered. Details: `AI_WORKFLOW/ref/patching.md`.

**6. Test.** If `PROJECT.json` has a test command: everything passes, and the slice adds at least one new test that creates its own data (a test that skips when data is missing proves nothing). Never edit, weaken or delete a test to get green. After two failed tries at a failure, stop and report it. If there is no test command, the owner's test is the check: write it with exact steps and say what to report back (for example console output). Do not run heavy suites in a slice; the audit chat does.

**7. House rules.** Read `AI_WORKFLOW/ref/house-rules.md` once. Follow it, and list in the log every new user-facing text the rules ask the owner to check.

**8. Delivery.** `slice.py finish ID` proves the change, runs the tests, checks the log, marks the slice delivered and builds the zip. Send the zip, the log (and in `blocks` mode `ID_blocks.md`) to the owner, give the summary below, then stop. "Delivered" becomes "done" only when the owner returns the log or says OVERRIDE.

## How to work cheaply
- Find code with `python AI_WORKFLOW/tools/code_map.py find TERM`, then read only that line range. `code_map.py big` lists the files never to open whole.
- If the house rules name an architecture advisor, consult its main file only; its detailed references only for entries tagged `structure`.
- A slice should fit in about 30 tool calls. If it will not, stop at a clean point and propose a split. Never deliver half-done work.
- Fill `logs/ID.txt` as you go (`begin` creates it). Its sections and the state file format are in `AI_WORKFLOW/ref/state-schema.md`.

## Final message to the owner (plain words, no recap of steps)
```
DONE: <id> <title>
What changed: <2 or 3 lines>
Your test: <3 to 6 steps, same as in the log>
Files: <the files you are sending>
Next: <id> <title> (<small or big>). Open a new chat, attach the zip and the TXT log, and write "start". To skip testing write OVERRIDE.
```
If anything is left over, say it in one line before "Next".
