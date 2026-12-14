# START HERE (every chat reads this first)

<<One or two lines: what the project is.>> The owner works in **slices**: one small piece per chat, tested by him, logged in a TXT file. This file is the boot sheet. The rules are in the skill **gated-slice-work**. If you do not have that skill, read `AI_WORKFLOW/PROCEDURE.md` now: it is the same text. Either way, read `AI_WORKFLOW/ref/house-rules.md` before the first change.

## First commands
```
<<setup commands, for example pip install ...>>
python AI_WORKFLOW/tools/slice.py start            # add --log <owner's TXT> or --override if he gave one
python AI_WORKFLOW/tools/slice.py status           # one line per entry; read it only if you need the whole list
```
`start` names the next entry and prints what to read, what is protected and what the owner must decide. On STOP, tell the owner why in one or two lines and stop.

## Map of the zip
| Path | What |
|---|---|
| `<<source folder>>/` | <<the code; the only place you change>> |
| `AI_WORKFLOW/` | The kit: `PROJECT.json`, `STATE.json`, `logs/`, `ref/`, `tools/`, `CODE_MAP.txt` (search it with `code_map.py find TERM`, never read it whole) |
| `docs/` | <<the owner's notes and handoffs; slices read only the line ranges they list>> |
| `patches/` | One patch file per delivered slice |

## Facts you would otherwise have to find out
- <<how to run the tests, and what a good test file looks like (name one existing example)>>
- <<where the version lives, or "no version">>
- <<environment quirks: shell, packages, ports, long-running commands>>
- <<files you must never open whole, with their size>>
- <<how the owner tests: on which machine, with which data>>
- The owner may be on a plan with small usage limits. Spend it on the slice, not on reading.

## Reading budget for one slice
This file, the `slice.py start` output, the entry's `read` ranges, `ref/house-rules.md`, then only the code lines you will change.
