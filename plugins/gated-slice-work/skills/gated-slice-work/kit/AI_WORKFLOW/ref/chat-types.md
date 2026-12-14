# Chat types

`slice.py start` prints the entry's `kind`. A **slice** follows the skill. The others are below. All begin with Step 0 of the skill.

## Review (`kind: review`, id R-<slice>)
A second look at a risky slice by a chat that did not write it. **Read-only: change no project file.**
1. `slice.py begin R-ID`. Read `logs/<ID>.txt` and the patch (`patches/NN_<ID>_*.diff` or `.blocks.md`).
2. If the house rules name an architecture advisor, load it fully, with its reference files (this is the one chat that reads them).
3. Check in this order: protected areas touched only as the owner approved; data-loss risks (anything that can delete or overwrite); dependencies and structure; tests that really test (not edited to pass, own data, would fail if the feature broke); the house rules; leftovers.
4. Write the report into `logs/R-ID.txt` from `LOG_TEMPLATE_REVIEW.txt`: findings most serious first with file and line, why it matters, a fix in one line. End with `VERDICT: CLEAN` or `VERDICT: FIXES NEEDED`.
5. `slice.py finish R-ID` sends the report only. Tell the owner the verdict in one line; he gives the report to the next chat together with the slice log.

## Audit (`kind: audit`)
Runs at the end of a group of slices; checks the whole project, adds no features. Only exists if `PROJECT.json` has `audit` commands.
1. `slice.py begin AUDn`. Run each command in `PROJECT.json` `audit` (long ones detached: `setsid nohup ... > run.log 2>&1 &`, then poll with a short `tail` every 60 to 90 seconds; never run two runs that share ports at once). Compare with each `expect`.
2. Look at the screens or outputs the group changed (take the list from `PROGRESS.md` and the logs).
3. All good and the entry has `bump`: set the version to it in the version file (`PROJECT.json` `version`), then `slice.py diff AUDn version_bump` (or `blocks`).
4. Report in `logs/AUDn.txt` (numbers only; anything odd). `VERDICT: CLEAN` or `VERDICT: FIXES NEEDED` with the list; on FIXES NEEDED change no version.
5. `slice.py finish AUDn`. With FIXES NEEDED the owner returns the report; the next chat marks the audit failed, fixes the listed items (small, same gates), re-runs only what failed and finishes AUDn again.

## Mockup (only if the house rules say a new screen needs an approved picture first)
1. Draw the proposed screen as a plain HTML page, render it to a PNG (more than one if the project has several languages or themes), and look at it.
2. Send the pictures with one line on what each part does, ask for his OK, and stop. Build nothing else in that chat.
3. Save the files under `docs/mockups/`. After his OK, record "mockup X approved" in the log under DECISIONS; later slices name it in `mockup`.

## Fix after a FAIL
`start` shows `FIX FIRST: <the owner's note>`. Work on that entry again with the same gates (`begin` accepts a failed entry). Read the owner's log first (`logs/<id>_owner.txt`). The fix may not widen the slice.
