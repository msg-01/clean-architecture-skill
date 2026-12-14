#!/usr/bin/env python3
"""Builds and searches AI_WORKFLOW/CODE_MAP.txt, a line-numbered index of the project's code.

  python AI_WORKFLOW/tools/code_map.py build           # (re)writes CODE_MAP.txt
  python AI_WORKFLOW/tools/code_map.py find TERM ...   # case-insensitive search of the map
  python AI_WORKFLOW/tools/code_map.py big             # the biggest files: never open these whole

Reads AI_WORKFLOW/PROJECT.json: "source" (folder to index) and optional "code_map": {"include": [...], "exclude": [...]}.
Understands .py, .js/.gs/.mjs/.ts, .html (ids, scripts, functions inside <script>), .css, .sql.
A project can add its own section with AI_WORKFLOW/code_map_extra.py defining extra(add, root, cfg).
Never read CODE_MAP.txt whole. Search it, then read only the line range you need.
"""
import ast
import datetime
import fnmatch
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WF = os.path.dirname(HERE)
ROOT = os.path.dirname(WF)
OUT = os.path.join(WF, "CODE_MAP.txt")
SKIP_DIRS = {"__pycache__", "node_modules", ".git", ".work", "out", "patches", "venv", ".venv", "dist", "build"}
JS_EXT = (".js", ".gs", ".mjs", ".ts", ".jsx", ".tsx")
KEYWORDS = {"if", "for", "while", "switch", "catch", "function", "return", "else", "do", "with", "super"}


def cfg():
    p = os.path.join(WF, "PROJECT.json")
    c = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
    cm = c.get("code_map", {})
    return {"name": c.get("name", "Project"), "include": cm.get("include") or [c.get("source", ".")], "exclude": cm.get("exclude", []), "raw": c}


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def collect(c):
    out = []
    for inc in c["include"]:
        base = os.path.join(ROOT, inc)
        if os.path.isfile(base):
            out.append(base)
            continue
        for d, dirs, fs in os.walk(base):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not any(fnmatch.fnmatch(x, e) for e in c["exclude"]))
            for n in sorted(fs):
                if not any(fnmatch.fnmatch(n, e) for e in c["exclude"]):
                    out.append(os.path.join(d, n))
    return out


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def norm_route(p):
    return re.sub(r"<[^>]+>|\{[^}]+\}|:\w+", "<v>", p)


def norm_js(p):
    return re.sub(r"\$\{[^}]*\}", "<v>", p).split("?")[0].rstrip("/") or "/"


FN1 = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(")
FN2 = re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)")
FN3 = re.compile(r"^\s*(?:window|self|globalThis|exports|module\.exports)\.([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>)")
FN4 = re.compile(r"^\s*([A-Za-z_$][\w$]*)\s*:\s*(?:async\s*)?(?:function\b|\([^)]*\)\s*=>)")
FN5 = re.compile(r"^\s{2,}(?:async\s+)?([A-Za-z_$][\w$]*)\s*\([^)]*\)\s*\{\s*$")
CLS = re.compile(r"^\s*(?:export\s+)?class\s+([A-Za-z_$][\w$]*)")
SEL = re.compile(r"^([.#\[:*A-Za-z@][^{}/;]{0,110}?)\s*\{\s*$")


def js_hits(lines, offset=0):
    for i, line in enumerate(lines, 1):
        m = CLS.match(line)
        if m:
            yield offset + i, "class", m.group(1)
            continue
        for rx in (FN1, FN2, FN3, FN4, FN5):
            m = rx.match(line)
            if m and m.group(1) not in KEYWORDS:
                yield offset + i, "fn", m.group(1)
                break


def css_hits(lines, offset=0):
    for i, line in enumerate(lines, 1):
        m = SEL.match(line)
        if m and not line.startswith(("function", "if", "for")):
            yield offset + i, "css", m.group(1).strip()[:100]


def py_index(path, text, add, lits, modules):
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        add(f"  SYNTAX ERROR line {e.lineno}")
        return
    imps = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            root = (n.module or "").split(".")[-1] if n.level else (n.module or "").split(".")[0]
            if n.level and not n.module:
                imps.update(a.name for a in n.names)
            elif root in modules:
                imps.add(root)
        elif isinstance(n, ast.Import):
            imps.update(a.name.split(".")[0] for a in n.names if a.name.split(".")[0] in modules)
    if imps:
        add("  imports: " + ", ".join(sorted(imps)))
    verbs = ("route", "get", "post", "put", "delete", "patch")

    def visit(body, prefix=""):
        for n in body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                routed = False
                for d in n.decorator_list:
                    if isinstance(d, ast.Call) and getattr(d.func, "attr", "") in verbs and d.args and isinstance(d.args[0], ast.Constant):
                        p = d.args[0].value
                        meth = ["GET"]
                        for kw in d.keywords:
                            if kw.arg == "methods" and isinstance(kw.value, (ast.List, ast.Tuple)):
                                meth = [e.value for e in kw.value.elts if isinstance(e, ast.Constant)]
                        if d.func.attr != "route":
                            meth = [d.func.attr.upper()]
                        users = sorted(os.path.basename(q) for q, s in lits.items() if norm_route(str(p)) in s)
                        add(f"  L{n.lineno} route {'/'.join(meth)} {p} -> {n.name}" + (f"  used-by: {', '.join(users)}" if users else ""))
                        routed = True
                if not routed:
                    add(f"  L{n.lineno} def {prefix}{n.name}")
            elif isinstance(n, ast.ClassDef):
                add(f"  L{n.lineno} class {prefix}{n.name}")
                visit(n.body, prefix + n.name + ".")

    visit(tree.body)


def build():
    c = cfg()
    files = collect(c)
    texts = {f: read(f) for f in files if f.lower().endswith(JS_EXT + (".py", ".html", ".htm", ".css", ".sql"))}
    lits = {}
    for f, t in texts.items():
        if f.lower().endswith(JS_EXT + (".html", ".htm")):
            lits[f] = {norm_js(m.group(1)) for m in re.finditer(r"""["'`](/[A-Za-z0-9_\-/<>.${}()\[\]:]*)""", t) if len(m.group(1)) > 1}
    modules = {os.path.splitext(os.path.basename(f))[0] for f in files if f.endswith(".py")}
    lines = []
    add = lines.append
    add(f"# CODE MAP  {c['name']}  built {datetime.date.today()}")
    add("# Search with: python AI_WORKFLOW/tools/code_map.py find TERM. Do not read this file whole.")
    add("# L<line> is a line number in the file named above it. 'used-by' links a server route to browser files holding its exact path.")
    add("")
    sizes = sorted(((t.count("\n") + 1, f) for f, t in texts.items()), reverse=True)
    add("## BIGGEST FILES (never open whole; find the line range first)")
    for n, f in sizes[:12]:
        add(f"  {rel(f)}  {n} lines  about {len(texts[f]) // 4000}k tokens")
    add("")
    others = []
    for f in files:
        if f not in texts:
            others.append(f"{rel(f)} ({os.path.getsize(f) // 1024} KB)")
            continue
        t = texts[f]
        ls = t.split("\n")
        low = f.lower()
        add(f"{rel(f)} ({len(ls)} lines)")
        if low.endswith(".py"):
            py_index(f, t, add, lits, modules)
        elif low.endswith(JS_EXT):
            api = sorted(s for s in lits.get(f, ()) if s.startswith("/api/"))
            if api:
                add("  api: " + ", ".join(api))
            for n, kind, name in js_hits(ls):
                add(f"  L{n} {kind} {name}")
        elif low.endswith((".html", ".htm")):
            ids = re.findall(r"""\bid=["']([A-Za-z][\w\-:]*)["']""", t)
            scr = [os.path.basename(s).split("?")[0] for s in re.findall(r"""<script[^>]+src=["']([^"']+)""", t)]
            inc = re.findall(r"{%\s*(?:extends|include)\s+['\"]([^'\"]+)", t)
            api = sorted(s for s in lits.get(f, ()) if s.startswith("/api/"))
            if inc:
                add("  extends/includes: " + ", ".join(sorted(set(inc))))
            if scr:
                add("  scripts: " + ", ".join(scr))
            if api:
                add("  api: " + ", ".join(api))
            if ids:
                add("  ids: " + ", ".join(sorted(set(ids))[:60]) + (" ..." if len(set(ids)) > 60 else ""))
            region, start = None, 0
            for i, line in enumerate(ls, 1):
                low_l = line.lower()
                if region is None:
                    if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", low_l):
                        region, start = "js", i
                    elif "<style" in low_l:
                        region, start = "css", i
                    if region and ("</script>" in low_l or "</style>" in low_l):
                        region = None
                else:
                    if "</script>" in low_l or "</style>" in low_l:
                        region = None
                        continue
                    one = [line]
                    gen = js_hits(one, i - 1) if region == "js" else css_hits(one, i - 1)
                    for n, kind, name in gen:
                        add(f"  L{n} {kind} {name}")
        elif low.endswith(".css"):
            for i, line in enumerate(ls):
                if re.match(r"^/\*\s*[=\-]{3,}\s*$", line) and i + 1 < len(ls):
                    nxt = ls[i + 1].strip().strip("*/ ").strip()
                    if nxt and not re.match(r"^[=\-]+$", nxt):
                        add(f"  L{i + 2} section: {nxt[:90]}")
            for n, kind, name in css_hits(ls):
                add(f"  L{n} {name}")
        elif low.endswith(".sql"):
            for i, line in enumerate(ls, 1):
                m = re.match(r"\s*CREATE\s+(?:UNIQUE\s+)?(TABLE|INDEX|VIEW|TRIGGER)\s+(?:IF NOT EXISTS\s+)?([\w\".]+)", line, re.I)
                if m:
                    add(f"  L{i} {m.group(1).lower()} {m.group(2)}")
    add("")
    add("## OTHER FILES (not indexed): " + ", ".join(others[:80]) + (" ..." if len(others) > 80 else ""))
    extra = os.path.join(WF, "code_map_extra.py")
    if os.path.exists(extra):
        spec = importlib.util.spec_from_file_location("code_map_extra", extra)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        add("")
        mod.extra(add, ROOT, c["raw"])
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"CODE_MAP.txt written: {len(lines)} lines, {os.path.getsize(OUT) // 1024} KB. Search it, never read it whole.")


def find(terms):
    if not os.path.exists(OUT):
        build()
    shown, head, last = 0, "", ""
    for line in read(OUT).split("\n"):
        if line and not line.startswith(" ") and (not line.startswith("#") or line.startswith("##")):
            head = line
        if any(t.lower() in line.lower() for t in terms):
            if line.startswith(" ") and head and head != last:
                print(head)
                last = head
            print(line)
            shown += 1
            if shown >= 80:
                print("... more than 80 hits, narrow the term")
                return
    if not shown:
        print("no match")


def big():
    if not os.path.exists(OUT):
        build()
    on = False
    for line in read(OUT).split("\n"):
        if line.startswith("## BIGGEST"):
            on = True
        elif line.startswith("##"):
            on = False
        if on:
            print(line)


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["build"]:
            build()
        elif a[:1] == ["find"] and len(a) > 1:
            find(a[1:])
        elif a[:1] == ["big"]:
            big()
        else:
            print(__doc__)
    except BrokenPipeError:
        pass
