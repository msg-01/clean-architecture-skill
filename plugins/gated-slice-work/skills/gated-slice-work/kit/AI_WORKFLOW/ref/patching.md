# Patching: how a slice's change is made and proved

The rule in both modes: every edit lands exactly where intended, and old files + patch = new files, checked by the tool.

## Mode zip
1. `slice.py begin ID` keeps a pristine copy of the source folder in `.work/base` and marks the slice in progress.
2. Change the source folder with the exact-match edit tool (it fails unless the old text appears exactly once). If it fails, re-read the lines and fix the match; never use a looser match and never rewrite a whole file to get around it. If that tool is not available, use Python: read, `assert text.count(old) == 1`, replace, write.
3. Add the slice's test as a new test file, following the project's own test layout (the START.md shows one). It creates its own data.
4. Run the project's test command while you work.
5. `slice.py diff ID short_name` writes `patches/NN_ID_short_name.diff`, prints the changed files (more than `max_files` non-test files stops it), and proves the chain: a fresh copy of `.work/base` plus the diff must equal the source folder, byte for byte. Run it again after every later edit.
6. `slice.py finish ID` re-proves, runs the tests, checks the log, marks delivered, builds the zip.
Images and other non-text files stop the tool unless `allow_binary` is true; then they are stored in `patches/NN_ID_name_files/` and included in the proof. To rebuild an older tree: `patch -p1 -d <copy of the earlier folder> -i patches/NN_ID_name.diff`.

## Mode blocks
1. `slice.py begin ID`.
2. Read only the lines you need from the files (ask the owner for a specific part or a console script; never for a whole big file).
3. Write `blocks.json`: `[{"file": "Code.gs", "find": "exact text", "replace": "new text", "why": "short reason"}, ...]`. Blocks apply in order, each to the file as the previous block left it. Keep every Find short but unique; include enough neighbouring lines to match once.
4. `slice.py blocks ID blocks.json`. It checks that every Find matches exactly once (a file with Windows line endings is handled), that the changed `.js`, `.gs`, `.py` and `.json` files still parse, and the file limit. Only if all pass are the files changed, and `patches/NN_ID.blocks.md` is written for the owner: each block with Find and Replace in separate boxes. Run it again with an edited blocks file as often as needed; it always starts from the pristine copy.
5. `slice.py finish ID` proves base + blocks = the delivered files, runs the project's test command if there is one, checks the log, builds the zip, and copies `ID_blocks.md` for the owner.
6. The owner applies the blocks in his live system, tests, and reports back in the log. Files he changes by himself are noticed by `start` (the fingerprint), so he can also re-attach his live files in the next chat.

## Rules
- Only the source folder is patched. The log, STATE.json and PROGRESS.md are written by you and the tool.
- No half-patched tree reaches the owner: the zip is built only after the proof passes, and if a chat ends early he still has the previous zip.
