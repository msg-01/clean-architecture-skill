# Project settings, state file and log format

## PROJECT.json (the only project-specific setting file; written in the setup chat)
| Field | Meaning |
|---|---|
| `name` | Project name |
| `mode` | `zip`: the chat edits the source folder, runs tests, delivers a zip. `blocks`: the chat writes Find/Replace blocks the owner applies by hand |
| `source` | Folder inside the work folder that holds the code (in blocks mode, copies of the owner's live files) |
| `version` | Optional `{"file": "...", "regex": "... (group 1 = the version)"}`. Slices may not change it; only a clean audit may |
| `test` | `null` (the owner tests by hand) or `{"command": "...", "pass_regex": "(\\d+) of (\\d+) tests pass", "needs_new_test": true, "timeout": 600}`. With a 2-group `pass_regex` the tool counts tests and demands one more than before; without it, exit code 0 is a pass |
| `setup_commands` | Commands each chat runs first (for example `pip install ...`) |
| `max_files` | Most program files one slice may change; tests do not count (default 5) |
| `test_file_patterns` | File names that count as tests |
| `ignore`, `ignore_top` | Names left out of copies, proofs and the zip (anywhere / only at the top of the source folder) |
| `allow_binary` | `true` lets a slice change images, office files and other non-text files (they are stored beside the patch) |
| `zip_prefix` | Name of the work folder and the zip (`<prefix>_after-<id>.zip`) |
| `protected` | Areas that always need the owner's OK first |
| `audit` | List of `{name, command, expect}` the audit chat runs; empty means no audit entries |
| `syntax_check` | In blocks mode, check the changed `.js`, `.gs`, `.py`, `.json` files parse (default true) |
| `code_map` | Optional `{"include": [...], "exclude": [...]}` for `code_map.py` |

## STATE.json (written by `slice.py`; do not edit by hand)
Top level: `schema`, `project`, `program_version`, `tests_total`, `slices`, `fingerprint` (a hash of every source file at the last delivery, so the owner's own edits are noticed), `overrides`, `decisions`.

Entry fields: `id`, `kind` (slice, review, audit), `title`, `batch`, `size` (small or big), `tags` (`structure` = also consult the architecture references), `deps` (ids that must be passed or overridden; for a review or audit, delivered is enough), `read` (`file:lines` ranges to read), `mockup` (an approved picture of the screen, or null), `protected`, `needs_owner`, `effort` (hint), `status`, plus `of` (review) and `bump` (audit); the tool fills `started`, `files_changed`, `log`, `zip`, `note`.

Status flow: `todo` -> `in_progress` -> `delivered` -> `passed` (owner returned the log) or `overridden` (owner said OVERRIDE) or `failed` (owner wrote FAIL, or a review or audit found problems). A `failed` entry is worked on before any `todo`.

## What `slice.py start` reads from the owner's TXT
- `SLICE: <id>` on the first line.
- `OWNER RESULT: <text>`: starts with FAIL means failed (the text is the note). Anything else, including the untouched "(not tested yet)", means he returned the log, so passed.
- `VERDICT: CLEAN` or `VERDICT: FIXES NEEDED` in review and audit reports. FIXES NEEDED sends the reviewed slice (or the audit itself) back to failed.
- Each line starting with `- ` under `== DECISIONS ==` is copied into `decisions` for all later chats.

## Slice log sections (template `logs/LOG_TEMPLATE.txt`)
PLAN, MOVES (one line per move), RESULT, NEW TEXT (user-facing text the owner should check), DECISIONS, TEST FOR OWNER (3 to 6 steps, plain words, one of them aimed at the likeliest mistake; in blocks mode say what to report back), OWNER RESULT, NEXT. `finish` refuses a log without PLAN, MOVES, RESULT, TEST FOR OWNER or the OWNER RESULT line.
