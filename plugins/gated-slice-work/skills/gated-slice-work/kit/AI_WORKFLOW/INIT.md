# INIT: setting up a new project (the setup chat)

You are in the one-time setup chat. **Do no slice work here.** The result is a zip the owner uses for every later chat. Talk in plain, short words; explain any term with an example. Do not burn the owner's usage: sample files, never read big ones whole.

## What you need from the owner
The project (files or a zip) and this starter kit. Anything that describes the work he wants done: a roadmap, handoff, notes, an old chat export. If he has none, you will interview him.

## Steps
1. **Look, cheaply.** Unzip. List the project files with sizes (`find`, `wc -l`). Note the languages, any tests (look for `test*`, `package.json`, `Makefile`, `pytest.ini`), any version number, any handoff or notes. Do not read big files whole.
2. **Ask, in plain words, at most 8 questions** (use the question tool if you have one, otherwise a numbered list; give a recommended answer for each):
   - What is the project and what is it for? One or two lines.
   - How do changes reach you? **zip**: I change the files in my sandbox, run the tests, and give you a zip. **blocks**: I give you exact Find/Replace blocks, you apply them yourself in your live system and test there (typical for Google Apps Script or one big HTML file).
   - How is it tested? A command I can run (give it), or only you, by hand?
   - What must never be touched without your OK? (backup code, login rules, payments, deleting data, a database, anything.) These become the PROTECTED list.
   - Standing rules: language of the screens, short texts, how you like explanations, no comments in code, a design system, a style of code, anything you have corrected before.
   - Do new screens need your approval of a picture first?
   - How big may one slice be? Default: at most 5 program files.
   - What do you want done, and in what order? Or should I propose it from your notes? Is there anything you want last, in case time runs out?
3. **Write the project files** (templates are in `AI_WORKFLOW/templates/`, each marked with `<<...>>` to fill):
   - Put the project files in the source folder inside the work folder (zip mode: usually `src`, or keep its own name; blocks mode: the folder that holds copies of the owner's live files). Handoffs and notes go in `docs/`, read-only.
   - `AI_WORKFLOW/PROJECT.json` from `PROJECT.example.json` (zip) or `PROJECT.example.blocks.json` (blocks). Fields are explained in `ref/state-schema.md`.
   - `AI_WORKFLOW/START.md` from `START.template.md`.
   - `AI_WORKFLOW/ref/house-rules.md` from `house-rules.template.md`. Use his own words for his rules.
   - `AI_WORKFLOW/PROCEDURE.md` (the no-skill copy of the rules), `tools/`, `logs/` templates and the other `ref/` files are general: do not edit them. START.md must tell a chat without the skill to read PROCEDURE.md.
4. **Propose the slice list** as a short table: id, title, size, depends on, what the owner will see. Rules for a good list:
   - Every slice is one change the owner can see and test in 3 to 6 steps, within `max_files`.
   - The first slice is a tiny pilot.
   - `big` means it touches a protected area or can lose data or is hard to undo; add a `review` entry right after it (`kind: review`, `of: <id>`, `deps: [<id>]`).
   - Add an `audit` entry after each group only if the project has audit commands (a full test run, an accessibility check, a smoke test); put them in `PROJECT.json` under `audit`.
   - Anything the owner wants last goes last. Items that need his input get `needs_owner`.
   - Each entry's `read` lists where in his notes the detail is (`file:lines`) so a slice reads only that.
   **Wait for his OK or his changes before writing it.**
5. **Create the state.** Save the approved list as `slices.json` (fields: `id`, `title`, and optionally `kind`, `batch`, `size`, `tags`, `deps`, `read`, `mockup`, `protected`, `needs_owner`, `effort`, `of`, `bump`), then:
   ```
   python AI_WORKFLOW/tools/slice.py init-state slices.json
   python AI_WORKFLOW/tools/slice.py check
   python AI_WORKFLOW/tools/code_map.py build
   ```
   `init-state` runs the project's tests once to record the starting count; they must pass first. If they do not, tell the owner and stop.
6. **Deliver.** Build one zip named `<zip_prefix>_start.zip` with the folder `<zip_prefix>/` inside it holding the project, `AI_WORKFLOW/`, `docs/` and `patches/` (empty). Delete `.work/` and `slices.json` first. Send it, together with `AI_WORKFLOW/OWNER_GUIDE.txt` and `AI_WORKFLOW/START_PROMPT.txt`. Tell the owner in 3 lines how to start the first slice. Stop.

## Check before delivering
`slice.py check` says OK; `slice.py start` names the pilot slice; `START.md` and `house-rules.md` contain no `<<` placeholders; every protected area he named is in `PROJECT.json`.
