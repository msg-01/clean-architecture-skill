#!/usr/bin/env python3
"""Slice tool (general). Reads AI_WORKFLOW/PROJECT.json. Run from anywhere.

  slice.py check                                  validate PROJECT.json and STATE.json
  slice.py init-state SLICES.json [--tests-total N] [--force]   create STATE.json (setup chat)
  slice.py status                                 one line per entry
  slice.py start [--log FILE ...] [--override]    gate 1; names the next entry
  slice.py begin ID                               marks it in progress, keeps a pristine copy in .work/base
  slice.py diff ID short_name [--allow-more]      mode zip: writes patches/NN_ID_name.diff and proves it
  slice.py blocks ID BLOCKS.json [--allow-more]   mode blocks: applies Find/Replace blocks, each must match once
  slice.py finish ID [--no-new-test "why"] [--out DIR]   proves, tests, checks the log, builds the zip
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.dirname(HERE)
ROOT = os.path.dirname(WF)
STATE = os.path.join(WF, "STATE.json")
PROJ = os.path.join(WF, "PROJECT.json")
LOGS = os.path.join(WF, "logs")
PATCHES = os.path.join(ROOT, "patches")
WORK = os.path.join(ROOT, ".work")
DONE = ("passed", "overridden")
TOP_KEYS = ("schema", "project", "program_version", "tests_total")
REQUIRED_LOG = ("== PLAN", "== MOVES", "== RESULT", "== TEST FOR OWNER", "== OWNER RESULT")
DEFAULTS = {
    "name": "Project", "mode": "zip", "source": "src", "version": None, "test": None, "setup_commands": [],
    "max_files": 5, "test_file_patterns": ["test_*.py", "*_test.py", "*.test.js", "*.spec.js", "test_*.js"],
    "ignore": ["__pycache__", "node_modules", ".git", "*.pyc", ".work", "out", ".DS_Store"],
    "ignore_top": [], "allow_binary": False, "zip_prefix": "Project", "protected": [], "audit": [], "syntax_check": True,
}
_C = None


def stop(msg):
    print("STOP:", msg)
    sys.exit(2)


def C():
    global _C
    if _C is None:
        if not os.path.exists(PROJ):
            stop("no AI_WORKFLOW/PROJECT.json: this project is not set up yet. Run the setup chat (AI_WORKFLOW/INIT.md).")
        try:
            with open(PROJ, encoding="utf-8") as f:
                c = json.load(f)
        except ValueError as e:
            stop(f"PROJECT.json is not valid JSON: {e}")
        _C = dict(DEFAULTS)
        _C.update(c)
    return _C


def SRC():
    return os.path.join(ROOT, C()["source"])


def load():
    if not os.path.exists(STATE):
        stop("AI_WORKFLOW/STATE.json does not exist: the project is not set up yet. Run the setup chat (AI_WORKFLOW/INIT.md).")
    with open(STATE, encoding="utf-8") as f:
        return json.load(f)


def save(st):
    out = ["{"]
    for k in TOP_KEYS:
        out.append(f' "{k}": {json.dumps(st[k], ensure_ascii=False)},')
    out.append(' "slices": [')
    out.append(",\n".join("  " + json.dumps(s, ensure_ascii=False) for s in st["slices"]))
    out.append(" ],")
    out.append(f' "fingerprint": {json.dumps(st.get("fingerprint", {}), ensure_ascii=False, sort_keys=True)},')
    out.append(f' "overrides": {json.dumps(st["overrides"], ensure_ascii=False)},')
    out.append(f' "decisions": {json.dumps(st["decisions"], ensure_ascii=False)}')
    out.append("}")
    with open(STATE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


# ---------- files ----------
def ignored(name, top):
    c = C()
    return any(fnmatch.fnmatch(name, p) for p in c["ignore"]) or (top and name in c["ignore_top"])


def copy_tree(src, dst):
    def ig(d, names):
        top = os.path.abspath(d) == os.path.abspath(src)
        return [n for n in names if ignored(n, top)]
    shutil.copytree(src, dst, ignore=ig)


def files_of(root):
    out = []
    for d, dirs, fs in os.walk(root):
        top = os.path.abspath(d) == os.path.abspath(root)
        dirs[:] = [x for x in dirs if not ignored(x, top)]
        out += [os.path.relpath(os.path.join(d, n), root).replace(os.sep, "/") for n in fs if not ignored(n, top)]
    return sorted(out)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:16]


def fingerprint():
    s = SRC()
    return {r: sha(os.path.join(s, r)) for r in files_of(s)}


def is_test(rel):
    n = os.path.basename(rel)
    return any(fnmatch.fnmatch(n, p) for p in C()["test_file_patterns"])


def read_version(soft=False):
    v = C()["version"]
    if not v:
        return None
    p = os.path.join(ROOT, v["file"])
    if not os.path.exists(p):
        if soft:
            return None
        stop(f"version file not found: {v['file']}")
    with open(p, encoding="utf-8", errors="replace") as f:
        m = re.search(v["regex"], f.read())
    return m.group(1) if m else None


# ---------- logs and state helpers ----------
def parse_log(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        t = f.read()
    g = lambda rx: (re.search(rx, t, re.M).group(1).strip() if re.search(rx, t, re.M) else "")
    return g(r"^SLICE:\s*(\S+)"), g(r"^OWNER RESULT:\s*(.*)$"), g(r"^VERDICT:\s*(.*)$"), t


def decisions_from(text):
    m = re.search(r"^== DECISIONS ==\s*\n(.*?)(?=^== |\Z)", text, re.M | re.S)
    return [l[2:].strip() for l in m.group(1).split("\n") if l.startswith("- ") and len(l) > 4] if m else []


def validate_entries(entries):
    errs, seen = [], []
    for e in entries:
        i = e.get("id")
        if not i or not e.get("title"):
            errs.append(f"entry needs id and title: {e}")
            continue
        if i in seen:
            errs.append(f"duplicate id {i}")
        if e.get("kind", "slice") not in ("slice", "review", "audit"):
            errs.append(f"{i}: kind must be slice, review or audit")
        if e.get("size", "small") not in ("small", "big"):
            errs.append(f"{i}: size must be small or big")
        for d in e.get("deps", []):
            if d not in seen:
                errs.append(f"{i}: dependency {d} must exist and come earlier in the list")
        seen.append(i)
    return errs


def cmd_check(a):
    c = C()
    errs = []
    if c["mode"] not in ("zip", "blocks"):
        errs.append("mode must be zip or blocks")
    if not os.path.isdir(SRC()):
        errs.append(f"source folder not found: {c['source']}")
    for k in ("version",):
        if c[k]:
            try:
                re.compile(c[k]["regex"])
                if read_version(soft=True) is None:
                    errs.append("the version file or its regex finds no version")
            except (re.error, KeyError) as e:
                errs.append(f"version setting is wrong: {e}")
    if c["test"]:
        if "command" not in c["test"]:
            errs.append("test needs a command")
        if c["test"].get("pass_regex"):
            try:
                if re.compile(c["test"]["pass_regex"]).groups != 2:
                    errs.append("test.pass_regex needs exactly 2 groups: (passed) and (total)")
            except re.error as e:
                errs.append(f"test.pass_regex: {e}")
    if c["mode"] == "zip" and not (shutil.which("diff") and shutil.which("patch")):
        errs.append("zip mode needs the diff and patch programs")
    for f in ("START.md", os.path.join("ref", "house-rules.md"), "PROJECT.json"):
        p = os.path.join(WF, f)
        if not os.path.exists(p):
            errs.append(f"AI_WORKFLOW/{f} is missing")
        elif "<<" in open(p, encoding="utf-8", errors="replace").read():
            errs.append(f"AI_WORKFLOW/{f} still has a <<placeholder>> to fill in")
    if os.path.exists(STATE):
        st = load()
        errs += validate_entries(st["slices"])
    else:
        errs.append("STATE.json does not exist yet (slice.py init-state)")
    print("CHECK: " + ("OK" if not errs else "PROBLEMS"))
    for e in errs:
        print(" -", e)
    sys.exit(1 if errs else 0)


def run_tests():
    t = C()["test"]
    if not t:
        return None
    try:
        r = subprocess.run(t["command"], shell=True, cwd=ROOT, capture_output=True, text=True, timeout=t.get("timeout", 600))
    except subprocess.TimeoutExpired:
        return (False, None, None, "tests timed out")
    out = r.stdout + r.stderr
    rx = t.get("pass_regex")
    if rx:
        m = re.search(rx, out)
        if not m:
            return (False, None, None, out[-600:])
        p, tot = int(m.group(1)), int(m.group(2))
        return (p == tot and r.returncode == 0, p, tot, "" if p == tot else out[-600:])
    return (r.returncode == 0, None, None, out[-600:])


def cmd_init_state(a):
    c = C()
    if os.path.exists(STATE) and not a.force:
        stop("STATE.json already exists. Use --force only if the owner wants to start the list again.")
    with open(a.file, encoding="utf-8") as f:
        raw = json.load(f)
    errs = validate_entries(raw)
    if errs:
        stop("slice list problems: " + "; ".join(errs))
    entries = []
    for r in raw:
        e = {"id": r["id"], "kind": r.get("kind", "slice"), "title": r["title"], "batch": r.get("batch", ""),
             "size": r.get("size", "small"), "tags": r.get("tags", []), "deps": r.get("deps", []), "read": r.get("read", []),
             "mockup": r.get("mockup"), "protected": r.get("protected", []), "needs_owner": r.get("needs_owner"),
             "effort": r.get("effort", "medium"), "status": "todo"}
        for k in ("of", "bump"):
            if k in r:
                e[k] = r[k]
        entries.append(e)
    total = a.tests_total
    if total is None:
        res = run_tests()
        if res is None or res[2] is None:
            total = 0
        elif not res[0]:
            stop("the project's tests do not pass before any work starts: " + res[3])
        else:
            total = res[2]
    st = {"schema": 1, "project": c["name"], "program_version": read_version() or "", "tests_total": total,
          "slices": entries, "fingerprint": fingerprint(), "overrides": [], "decisions": []}
    save(st)
    prog = os.path.join(WF, "PROGRESS.md")
    if not os.path.exists(prog):
        with open(prog, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# {c['name']} progress ledger\n\nOne line is added by `slice.py finish` for each delivery. The real status of every entry is in STATE.json (`slice.py status`).\n\n| Date | Entry | Result | Files | Zip | Title |\n|---|---|---|---|---|---|\n")
    print(f"STATE.json written: {len(entries)} entries, tests_total {total}, {len(st['fingerprint'])} source files fingerprinted.")


def cmd_status(a):
    st = load()
    print(f"{st['project']}  version {st['program_version'] or '-'}  tests {st['tests_total']}")
    for s in st["slices"]:
        print(f"{s['id']:<8}{s['status']:<11}{s['size']:<6}{s['kind']:<7}{s['title'][:60]}")


def cmd_start(a):
    for p in (PROJ, STATE, os.path.join(WF, "START.md")):
        if not os.path.exists(p):
            stop(f"missing AI_WORKFLOW/{os.path.basename(p)}. " + ("Run the setup chat (AI_WORKFLOW/INIT.md)." if "STATE" in p or "PROJECT" in p else "Ask the owner for the right zip."))
    c = C()
    if not os.path.isdir(SRC()):
        stop(f"source folder {c['source']} not found in the zip")
    st = load()
    ids = {s["id"]: s for s in st["slices"]}
    v = read_version()
    if c["version"] and v != st["program_version"]:
        stop(f"the project says version {v} but STATE.json says {st['program_version']}. Wrong or mixed zip. Ask the owner.")
    stuck = [s["id"] for s in st["slices"] if s["status"] == "in_progress"]
    if stuck:
        stop(f"{', '.join(stuck)} is marked in progress. Read logs/{stuck[0]}.txt and ask the owner: resume it or restart it?")
    notes = []
    if a.override:
        for s in st["slices"]:
            if s["kind"] == "slice" and s["status"] == "delivered":
                s["status"], s["note"] = "overridden", "owner said OVERRIDE: not tested"
                st["overrides"].append({"slice": s["id"], "date": str(datetime.date.today()), "note": "not tested"})
                notes.append(f"{s['id']} marked overridden (not tested)")
    for path in a.log or []:
        if not os.path.exists(path):
            stop(f"log file not found: {path}")
        sid, res, ver, text = parse_log(path)
        s = ids.get(sid)
        if not s:
            stop(f"{path}: SLICE id {sid!r} is not in STATE.json")
        os.makedirs(LOGS, exist_ok=True)
        dest = os.path.join(LOGS, f"{sid}_owner.txt")
        if os.path.abspath(path) != os.path.abspath(dest):
            shutil.copyfile(path, dest)
        if s["status"] != "delivered":
            notes.append(f"{sid}: log read, status already {s['status']}, no change")
            continue
        if s["kind"] == "slice":
            if res.upper().startswith("FAIL"):
                s["status"], s["note"] = "failed", res
            else:
                s["status"] = "passed"
                s["note"] = res if res and "not tested" not in res.lower() else "owner returned the log, no problem noted"
            for d in decisions_from(text):
                if d not in [x["text"] for x in st["decisions"]]:
                    st["decisions"].append({"slice": sid, "date": str(datetime.date.today()), "text": d})
        else:
            s["status"] = "passed"
            if ver.upper().startswith("FIXES"):
                target = ids.get(s.get("of")) or s
                target["status"] = "failed"
                target["note"] = f"{sid} found problems: see logs/{sid}_owner.txt"
        notes.append(f"{sid}: {s['status']}" + (f" ({s['note']})" if s.get("note") else ""))
    save(st)
    fp = st.get("fingerprint") or {}
    if fp:
        now = fingerprint()
        ch = sorted(k for k in now if fp.get(k) != now[k]) + sorted(k for k in fp if k not in now)
        if ch:
            notes.append(f"FILES CHANGED OUTSIDE THE WORKFLOW since the last delivery ({len(ch)}): {', '.join(ch[:8])}{' ...' if len(ch) > 8 else ''}. Treat the owner's version as the truth and say so in the log.")
    for n in notes:
        print("NOTE:", n)
    cand = next((s for s in st["slices"] if s["status"] == "failed"), None) or next((s for s in st["slices"] if s["status"] == "todo"), None)
    if not cand:
        print("ALL ENTRIES ARE DONE. Tell the owner.")
        return
    if cand["kind"] == "slice":
        untested = [s["id"] for s in st["slices"] if s["kind"] == "slice" and s["status"] == "delivered"]
        if untested:
            stop(f"{', '.join(untested)} was delivered but not tested. Ask the owner to attach its TXT log, or say OVERRIDE.")
    for d in cand["deps"]:
        ok = DONE + (("delivered",) if cand["kind"] != "slice" else ())
        if ids[d]["status"] not in ok:
            stop(f"{cand['id']} needs {d} first, and {d} is {ids[d]['status']}.")
    print("GATE 1: PASS")
    print(f"PROJECT: {c['name']}  mode {c['mode']}  max {c['max_files']} files per slice")
    print(f"NEXT: {cand['id']}  ({cand['kind']}, {cand['size']})  {cand['title']}")
    if cand["status"] == "failed":
        print(f"FIX FIRST: {cand.get('note', '')}")
    print(f"batch {cand['batch']}  tags {cand['tags']}  effort {cand['effort']}  mockup {cand.get('mockup')}")
    print("READ ONLY THESE:", "; ".join(cand["read"]) or "nothing listed")
    prot = c["protected"] + cand["protected"]
    if prot:
        print("PROTECTED (ask the owner first):", "; ".join(prot))
    if cand["needs_owner"]:
        print("OWNER INPUT NEEDED BEFORE STARTING:", cand["needs_owner"])
    if cand["size"] == "big":
        print("BIG SLICE: stop after the plan and wait for the owner to say approved.")
    if "structure" in cand["tags"]:
        print("STRUCTURE SLICE: also load the full architecture guidance if the house rules name one; a review chat follows.")
    if st["decisions"]:
        print(f"DECISIONS on record ({len(st['decisions'])}, last 15 shown; all are in STATE.json):")
        for d in st["decisions"][-15:]:
            print(f"  - [{d['slice']}] {d['text'][:160]}")
    od = [s["id"] for s in st["slices"] if s["status"] == "overridden"]
    if od:
        print("UNTESTED (overridden) so far:", ", ".join(od), "(mention them in the log)")


def cmd_begin(a):
    st = load()
    s = next((x for x in st["slices"] if x["id"] == a.id), None)
    if not s:
        stop(f"unknown id {a.id}")
    if s["status"] not in ("todo", "failed"):
        stop(f"{a.id} is {s['status']}, not todo or failed")
    if any(x["status"] == "in_progress" for x in st["slices"]):
        stop("another entry is in progress")
    if os.path.exists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    copy_tree(SRC(), os.path.join(WORK, "base"))
    s["status"], s["started"] = "in_progress", str(datetime.date.today())
    save(st)
    os.makedirs(LOGS, exist_ok=True)
    log = os.path.join(LOGS, f"{a.id}.txt")
    tpl = os.path.join(LOGS, "LOG_TEMPLATE.txt" if s["kind"] == "slice" else "LOG_TEMPLATE_REVIEW.txt")
    if not os.path.exists(log) and os.path.exists(tpl):
        with open(tpl, encoding="utf-8") as f:
            t = f.read()
        for k, v in (("{id}", a.id), ("{title}", s["title"]), ("{size}", s["size"]), ("{date}", str(datetime.date.today()))):
            t = t.replace(k, v)
        with open(log, "w", encoding="utf-8", newline="\n") as f:
            f.write(t)
    how = "Edit the source folder now." if C()["mode"] == "zip" else "Read the lines you need, then write the Find/Replace blocks."
    print(f"BEGUN {a.id}. Pristine copy kept in .work/base. Log started at AI_WORKFLOW/logs/{a.id}.txt. {how}")


# ---------- zip mode: diff and proof ----------
def make_diff():
    base = os.path.join(WORK, "base")
    if not os.path.isdir(base):
        stop("no .work/base. Run begin first.")
    tmp = tempfile.mkdtemp()
    try:
        copy_tree(base, os.path.join(tmp, "a"))
        copy_tree(SRC(), os.path.join(tmp, "b"))
        r = subprocess.run(["diff", "-ruN", "a", "b"], cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout
        binaries = [(m.group(2), not os.path.exists(os.path.join(tmp, "b", m.group(2))))
                    for m in re.finditer(r"(?m)^Binary files a/(.*?) and b/(.*?) differ$", out)]
        out = re.sub(r"(?m)^Binary files a/.*? and b/.*? differ\n?", "", out)
        text, files = [], []
        for ch in re.split(r"(?m)^(?=diff -ruN )", out):
            m = re.match(r"diff -ruN a/(.*?) b/(.*)$", ch.split("\n")[0]) if ch.strip() else None
            if m:
                text.append(ch)
                files.append(m.group(2))
        return "".join(text), files, binaries
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def prove_diff(patch_path, files_dir):
    tmp = tempfile.mkdtemp()
    try:
        proof, cur = os.path.join(tmp, "proof"), os.path.join(tmp, "cur")
        copy_tree(os.path.join(WORK, "base"), proof)
        if os.path.getsize(patch_path) > 0:
            r = subprocess.run(["patch", "-p1", "-s", "-d", proof, "-i", patch_path], capture_output=True, text=True)
            if r.returncode != 0:
                return False, "patch did not apply: " + (r.stdout + r.stderr)[:400]
        if os.path.isdir(files_dir):
            for rel in files_of(files_dir):
                if rel == "_deleted.txt":
                    for line in open(os.path.join(files_dir, rel), encoding="utf-8").read().split("\n"):
                        if line.strip() and os.path.exists(os.path.join(proof, line.strip())):
                            os.remove(os.path.join(proof, line.strip()))
                    continue
                dst = os.path.join(proof, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(files_dir, rel), dst)
        copy_tree(SRC(), cur)
        d = subprocess.run(["diff", "-r", proof, cur], capture_output=True, text=True)
        if d.returncode != 0:
            return False, "rebuilt tree differs from the source folder: " + d.stdout[:300]
        return True, "chain proof PASS"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def next_number():
    if not os.path.isdir(PATCHES):
        return 1
    nums = [int(m.group(1)) for n in os.listdir(PATCHES) for m in [re.match(r"(\d\d)_", n)] if m]
    return (max(nums) + 1) if nums else 1


def remove_patches(sid):
    if not os.path.isdir(PATCHES):
        return
    for n in os.listdir(PATCHES):
        if re.match(r"\d\d_" + re.escape(sid) + r"(_.*)?\.(diff|blocks\.json|blocks\.md)$", n) or re.match(r"\d\d_" + re.escape(sid) + r"_.*_files$", n):
            p = os.path.join(PATCHES, n)
            shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)


def limit_check(files, allow_more):
    real = [f for f in files if not is_test(f)]
    print(f"changed files: {len(files)} total, {len(real)} not counting tests")
    for f in files:
        print("  ", f, "(test)" if is_test(f) else "")
    if len(real) > C()["max_files"] and not allow_more:
        stop(f"{len(real)} files changed, the limit is {C()['max_files']}. Split the slice, or the owner approves with --allow-more.")
    return real


def cmd_diff(a):
    if C()["mode"] != "zip":
        stop("this project uses blocks mode. Use the blocks command.")
    text, files, binaries = make_diff()
    allf = files + [b[0] for b in binaries]
    if not allf:
        stop("no changes found between .work/base and the source folder")
    if binaries and not C()["allow_binary"]:
        stop("a binary file changed (image, font, office file): " + ", ".join(b[0] for b in binaries) + ". Ask the owner; this project does not allow binary changes.")
    limit_check(allf, a.allow_more)
    os.makedirs(PATCHES, exist_ok=True)
    remove_patches(a.id)
    base = f"{next_number():02d}_{a.id}_{a.name}"
    path = os.path.join(PATCHES, base + ".diff")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    fdir = os.path.join(PATCHES, base + "_files")
    if binaries:
        os.makedirs(fdir)
        dels = []
        for rel, deleted in binaries:
            if deleted:
                dels.append(rel)
            else:
                dst = os.path.join(fdir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(SRC(), rel), dst)
        if dels:
            with open(os.path.join(fdir, "_deleted.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(dels) + "\n")
    ok, msg = prove_diff(path, fdir)
    print(("OK " if ok else "FAIL ") + msg + "  ->  patches/" + base + ".diff" + (f"  (+ {len(binaries)} binary file(s) in {base}_files)" if binaries else ""))
    if not ok:
        sys.exit(1)


# ---------- blocks mode ----------
def apply_blocks(blocks, root):
    touched = []
    for i, b in enumerate(blocks, 1):
        for k in ("file", "find", "replace"):
            if k not in b:
                return f"block {i}: missing '{k}'", touched
        f = os.path.join(root, b["file"])
        if not os.path.isfile(f):
            return f"block {i}: file {b['file']} not found", touched
        with open(f, encoding="utf-8", newline="") as fh:
            t = fh.read()
        find, rep = b["find"], b["replace"]
        if "\r\n" in t:
            find = find.replace("\r\n", "\n").replace("\n", "\r\n")
            rep = rep.replace("\r\n", "\n").replace("\n", "\r\n")
        n = t.count(find)
        if not find or n != 1:
            return f"block {i} ({b['file']}): the Find text matches {n} times, it must match exactly once: {b['find'][:70]!r}", touched
        with open(f, "w", encoding="utf-8", newline="") as fh:
            fh.write(t.replace(find, rep))
        if b["file"] not in touched:
            touched.append(b["file"])
    return None, touched


def syntax_error(path, rel):
    ext = os.path.splitext(rel)[1].lower()
    try:
        if ext in (".js", ".gs", ".mjs") and shutil.which("node"):
            tmp = path + ".check.js"
            shutil.copyfile(path, tmp)
            r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            os.remove(tmp)
            return r.stderr[:400] if r.returncode else None
        if ext == ".py":
            r = subprocess.run([sys.executable, "-m", "py_compile", path], capture_output=True, text=True)
            return r.stderr[:400] if r.returncode else None
        if ext == ".json":
            json.load(open(path, encoding="utf-8"))
    except ValueError as e:
        return str(e)
    return None


def fence(t):
    n = max([3] + [len(m) + 1 for m in re.findall(r"`+", t)])
    return "`" * n


def blocks_md(sid, title, blocks):
    out = [f"# {sid}: {title}", "", f"{len(blocks)} block(s). Apply them in this order. Each Find matches exactly once in the file as delivered.", ""]
    for i, b in enumerate(blocks, 1):
        out += [f"## Block {i} of {len(blocks)}: {b['file']}" + (f" - {b['why']}" if b.get("why") else ""), "", "Find:", ""]
        fe = fence(b["find"])
        out += [fe, b["find"], fe, "", "Replace with:", ""]
        fe = fence(b["replace"])
        out += [fe, b["replace"], fe, ""]
    return "\n".join(out)


def cmd_blocks(a):
    if C()["mode"] != "blocks":
        stop("this project uses zip mode. Use the diff command.")
    st = load()
    s = next((x for x in st["slices"] if x["id"] == a.id), None)
    if not s or s["status"] != "in_progress":
        stop(f"{a.id} is not in progress. Run begin first.")
    if not os.path.isdir(os.path.join(WORK, "base")):
        stop("no .work/base. Run begin first.")
    with open(a.file, encoding="utf-8") as f:
        blocks = json.load(f)
    tmp = tempfile.mkdtemp()
    try:
        cur = os.path.join(tmp, "cur")
        copy_tree(os.path.join(WORK, "base"), cur)
        err, touched = apply_blocks(blocks, cur)
        if err:
            stop(err + ". Nothing was changed.")
        if C()["syntax_check"]:
            for rel in touched:
                e = syntax_error(os.path.join(cur, rel), rel)
                if e:
                    stop(f"{rel} would not parse after the blocks: {e.strip()[:300]}. Nothing was changed.")
        limit_check(touched, a.allow_more)
        for rel in touched:
            shutil.copyfile(os.path.join(cur, rel), os.path.join(SRC(), rel))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(PATCHES, exist_ok=True)
    remove_patches(a.id)
    base = f"{next_number():02d}_{a.id}"
    with open(os.path.join(PATCHES, base + ".blocks.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(blocks, f, ensure_ascii=False, indent=1)
    with open(os.path.join(PATCHES, base + ".blocks.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(blocks_md(a.id, s["title"], blocks))
    ok, msg = prove_blocks(os.path.join(PATCHES, base + ".blocks.json"))
    print(("OK " if ok else "FAIL ") + msg + f"  ->  patches/{base}.blocks.md ({len(blocks)} blocks, {len(touched)} file(s))")
    if not ok:
        sys.exit(1)


def prove_blocks(json_path):
    tmp = tempfile.mkdtemp()
    try:
        proof, cur = os.path.join(tmp, "proof"), os.path.join(tmp, "cur")
        copy_tree(os.path.join(WORK, "base"), proof)
        err, _ = apply_blocks(json.load(open(json_path, encoding="utf-8")), proof)
        if err:
            return False, err
        copy_tree(SRC(), cur)
        d = subprocess.run(["diff", "-r", proof, cur], capture_output=True, text=True)
        return (d.returncode == 0), ("chain proof PASS" if d.returncode == 0 else "base + blocks differs from the source folder: " + d.stdout[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------- finish ----------
def find_patch(sid, pattern):
    for n in sorted(os.listdir(PATCHES)) if os.path.isdir(PATCHES) else []:
        if re.match(r"\d\d_" + re.escape(sid) + pattern + "$", n):
            return os.path.join(PATCHES, n)
    return None


def changed_now():
    base, cur = os.path.join(WORK, "base"), SRC()
    b = {r: sha(os.path.join(base, r)) for r in files_of(base)}
    c = {r: sha(os.path.join(cur, r)) for r in files_of(cur)}
    return sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))


def cmd_finish(a):
    st = load()
    c = C()
    s = next((x for x in st["slices"] if x["id"] == a.id), None)
    if not s or s["status"] != "in_progress":
        stop(f"{a.id} is not in progress")
    files = changed_now()
    if c["mode"] == "zip":
        patch = find_patch(a.id, r"(_.*)?\.diff")
        if files or s["kind"] == "slice":
            if not patch:
                stop("no patch file. Run diff first.")
            text, tfiles, binaries = make_diff()
            if open(patch, encoding="utf-8").read() != text or sorted(tfiles + [b[0] for b in binaries]) != files:
                stop("the source folder changed after the patch was written. Run diff again.")
            ok, msg = prove_diff(patch, patch[:-5] + "_files")
            if not ok:
                stop(msg)
            print(msg)
    else:
        patch = find_patch(a.id, r"\.blocks\.json")
        if files or s["kind"] == "slice":
            if not patch:
                stop("no blocks file. Run blocks first.")
            ok, msg = prove_blocks(patch)
            if not ok:
                stop(msg)
            print(msg)
    log = os.path.join(LOGS, f"{a.id}.txt")
    if not os.path.exists(log):
        stop(f"log missing: AI_WORKFLOW/logs/{a.id}.txt")
    lt = open(log, encoding="utf-8").read()
    if s["kind"] == "slice":
        miss = [h for h in REQUIRED_LOG if h not in lt] + ([] if re.search(r"^OWNER RESULT:", lt, re.M) else ["OWNER RESULT: line"])
    else:
        miss = [] if re.search(r"^VERDICT:\s*(CLEAN|FIXES NEEDED)", lt, re.M) else ["VERDICT: CLEAN or FIXES NEEDED"]
    if miss:
        stop("log is missing: " + ", ".join(miss))
    v = read_version() if c["version"] else None
    if c["version"]:
        if s["kind"] == "audit" and s.get("bump") and "VERDICT: CLEAN" in lt:
            if v != s["bump"]:
                stop(f"a clean audit must set the version to {s['bump']}; it is {v}")
            st["program_version"] = v
        elif v != st["program_version"]:
            stop(f"only a clean audit may change the version ({st['program_version']}), it is now {v}")
    res = run_tests()
    if res is not None:
        ok, passed, total, err = res
        if not ok:
            stop(f"tests failed ({passed} of {total} pass): {err}. Fix them. Never edit or remove a test to get green.")
        if total is not None:
            if s["kind"] == "slice" and c["test"].get("needs_new_test", True) and total < st["tests_total"] + 1 and not a.no_new_test:
                stop(f"tests are {total}, they were {st['tests_total']}. The slice must add a test that creates its own data (or use --no-new-test \"reason\" and put the reason in the log).")
            st["tests_total"] = max(total, st["tests_total"])
            print(f"tests: {passed} of {total} pass")
        else:
            print("tests: command passed (no count to compare)")
    else:
        print("tests: none configured; the owner's test is the check")
    real = [f for f in files if not is_test(f)]
    s["status"], s["files_changed"], s["log"] = "delivered", len(real), f"logs/{a.id}.txt"
    zip_name = f"{c['zip_prefix']}_after-{a.id}.zip"
    s["zip"] = zip_name
    if a.no_new_test:
        s["note"] = "no new test: " + a.no_new_test
    st["fingerprint"] = fingerprint()
    save(st)
    with open(os.path.join(WF, "PROGRESS.md"), "a", encoding="utf-8", newline="\n") as f:
        f.write(f"| {datetime.date.today()} | {a.id} | delivered | {len(real)} files | {zip_name} | {s['title']} |\n")
    out = a.out or ("/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.getcwd())
    os.makedirs(out, exist_ok=True)
    shutil.copyfile(log, os.path.join(out, f"{a.id}_log.txt"))
    if s["kind"] == "review":
        print(f"DELIVERED {a.id}: report only, {os.path.join(out, a.id + '_log.txt')}. Send it to the owner, then stop.")
        return
    extra = ""
    if c["mode"] == "blocks" and patch:
        md = patch.replace(".blocks.json", ".blocks.md")
        shutil.copyfile(md, os.path.join(out, f"{a.id}_blocks.md"))
        extra = f"  and  {os.path.join(out, a.id + '_blocks.md')}"
    zpath = os.path.join(out, zip_name)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for d, dirs, fs in os.walk(ROOT):
            dirs[:] = [x for x in dirs if not ignored(x, os.path.abspath(d) == ROOT)]
            for n in fs:
                if n.endswith(".zip") or ignored(n, False):
                    continue
                full = os.path.join(d, n)
                z.write(full, os.path.join(c["zip_prefix"], os.path.relpath(full, ROOT)))
    print(f"DELIVERED {a.id}: {zpath}  and  {os.path.join(out, a.id + '_log.txt')}{extra}")
    print("Send these files to the owner, then stop.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check").set_defaults(f=cmd_check)
    p = sp.add_parser("init-state")
    p.add_argument("file")
    p.add_argument("--tests-total", type=int)
    p.add_argument("--force", action="store_true")
    p.set_defaults(f=cmd_init_state)
    sp.add_parser("status").set_defaults(f=cmd_status)
    p = sp.add_parser("start")
    p.add_argument("--log", nargs="*")
    p.add_argument("--override", action="store_true")
    p.set_defaults(f=cmd_start)
    p = sp.add_parser("begin")
    p.add_argument("id")
    p.set_defaults(f=cmd_begin)
    p = sp.add_parser("diff")
    p.add_argument("id")
    p.add_argument("name")
    p.add_argument("--allow-more", action="store_true")
    p.set_defaults(f=cmd_diff)
    p = sp.add_parser("blocks")
    p.add_argument("id")
    p.add_argument("file")
    p.add_argument("--allow-more", action="store_true")
    p.set_defaults(f=cmd_blocks)
    p = sp.add_parser("finish")
    p.add_argument("id")
    p.add_argument("--no-new-test")
    p.add_argument("--out")
    p.set_defaults(f=cmd_finish)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
