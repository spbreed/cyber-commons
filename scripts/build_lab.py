#!/usr/bin/env python3
"""Function A as a hands-on lab: site/lab/index.html, where every step runs in
the reader's browser.

    python3 scripts/build_lab.py           # write the page and the Python bundle
    python3 scripts/build_lab.py --check   # fail if either is stale, or if any
                                           # step's output drifts from its lesson

Students said Function A was a lot of reading before anything ran. The lab is
the other way in. A page says why the lesson matters, shows the parties in it as
lanes with each step an arrow between two of them, lets the reader run each step,
and then explains the idea. The chapter's lessons are down the left.
Every step is real Python against the real CyberTravels code, run by Pyodide in
the browser, and the code a reader sees is editable.

**What makes it honest.** Each lesson runs against the tree *as it stood at the
end of that lesson* (`checkpoint.py --at`), shipped as a bundle of source files
this script writes. Nothing is a recording: if Python cannot start, the page
says so and shows no output. No step asks a model anything — where a lesson is
about what a model proposes, the reader types the proposal — because a canned
model answer is the substitution this repository refuses everywhere else.

**What the gate does.** `--check` runs every step again with CPython, isolated,
in a fresh checkpoint of its lesson, and compares the output with the `expect`
in `scripts/exercises/lab_a.py`. Writing that file found a real defect: A1.7's
lesson page told readers to call `Budget.exhausted()`, which does not exist
until Function B. Nothing had ever run the snippet at its own checkpoint.

**Without JavaScript** the page is a long, readable list of every lesson's
steps with their code and commands. The script only adds the player.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from exercises import chapters as CH                  # noqa: E402
from exercises import labs as LABS                    # noqa: E402
from exercises import lessonskills as LS              # noqa: E402
from exercises import repo as R                       # noqa: E402
from exercises.home import TRACKS                     # noqa: E402
from exercises.shell import page                      # noqa: E402

OUT = ROOT / "site" / "lab"
PAGE = OUT / "index.html"
# Each source file once, named by its hash. One bundle of every lesson's tree
# was 10 MB once all six functions were labs, and every page downloaded all of
# it to run one lesson; now a page fetches only its own tree, about 350 KB, and
# files shared between lessons are cached by the browser after the first.
PYDIR = OUT / "py"
OLD_BUNDLE = OUT / "cybertravels.json"
CUR = json.loads((ROOT / "site" / "data" / "curriculum.json").read_text(encoding="utf8"))
# The functions taught as labs, in curriculum order, and every lab in them.
FNS = [f for f in CUR["functions"] if f["id"] in LABS.MODULES]
LAB = LABS.load()
# Pinned: a version months old, so a CDN change cannot move the page under us.
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/"
# `ssl` and `sqlite3` are standard library that Pyodide ships separately:
# PyJWT imports `ssl` for its key-set client, and without it `import jwt` fails,
# identity.py falls back to "PyJWT is not installed", and every identity step
# refuses for a reason that is not true.
# PyJWT by exact wheel, not by name: installing by name asks PyPI's index which
# version is newest, so the same page could run different code next month.
PYJWT = ("https://files.pythonhosted.org/packages/79/84/0fdf9b18ba31d69877bd39"
         "c9cd6052b47f3761e9910c15de788e519f079f/PyJWT-2.9.0-py3-none-any.whl")
E = html.escape


def lessons() -> list[tuple[dict, dict]]:
    return [(t, s) for f in FNS for t in f["tracks"] for s in t["sessions"]]


# --------------------------------------------------------------------------- #
# The Python each lesson runs against
# --------------------------------------------------------------------------- #
def checkpoint(sid: str, dest: Path) -> Path:
    """The CyberTravels package as it stood at the end of `sid`, under dest."""
    pkg = dest / "cybertravels"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "checkpoint.py"),
                        "--at", sid, "--out", str(pkg)],
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"checkpoint {sid} failed:\n{r.stdout}{r.stderr}")
    return dest


def bundle() -> dict:
    """Every lesson's tree, with identical files stored once.

    Sixteen lessons resolve to seven distinct trees and most files repeat
    across them, so files are keyed by content hash and a tree is a map from
    path to hash. Only `.py` files ship: the browser runs code, and the data
    directory is created fresh by the code itself.
    """
    files: dict[str, str] = {}
    trees: dict[str, dict[str, str]] = {}
    by_lesson: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        for _t, s in lessons():
            root = checkpoint(s["id"], Path(tmp) / s["id"])
            tree = {}
            for f in sorted((root / "cybertravels").rglob("*.py")):
                src = f.read_text(encoding="utf8")
                h = hashlib.sha256(src.encode()).hexdigest()[:16]
                files[h] = src
                tree[f.relative_to(root).as_posix()] = h
            tid = hashlib.sha256(json.dumps(tree, sort_keys=True).encode()).hexdigest()[:10]
            trees[tid] = tree
            by_lesson[s["id"]] = tid
    return {"_note": "Generated by scripts/build_lab.py from checkpoint.py. "
                     "Do not edit.",
            "lessons": by_lesson, "trees": trees, "files": files}


# --------------------------------------------------------------------------- #
# Consistency, and running every step for real
# --------------------------------------------------------------------------- #
def shape_problems() -> list[str]:
    want = [s["id"] for _t, s in lessons()]
    bad = []
    if sorted(LAB) != sorted(want):
        bad.append(f"lab lessons {sorted(set(LAB) ^ set(want))} do not match the "
                   f"functions in exercises/labs.py")
    for sid, lab in LAB.items():
        actors = lab["actors"]
        if not 2 <= len(actors) <= 4:
            bad.append(f"{sid}: {len(actors)} lanes; the diagram holds two to four")
        for i, st in enumerate(lab["steps"], 1):
            if ("code" in st) == ("cmd" in st):
                bad.append(f"{sid} step {i}: needs exactly one of code or cmd")
            a, b, _ = st["arrow"]
            for x in (a, b):
                if x not in actors:
                    bad.append(f"{sid} step {i}: arrow names {x!r}, not a lane")
            if "code" in st and "expect" not in st:
                bad.append(f"{sid} step {i}: code with no recorded expect")
            for path in re.findall(r"\b((?:scripts|skills)/[\w./-]+\.py)\b",
                                   st.get("cmd", "")):
                if not (ROOT / path).exists():
                    bad.append(f"{sid} step {i}: {path} does not exist")
    for t in (t for f in FNS for t in f["tracks"]):
        ids = [s["id"] for s in t["sessions"]]
        starts = [g[2] for g in CH.CHAPTERS.get(t["id"], {}).get("groups", [])]
        if not starts:
            bad.append(f"{t['id']}: no entry in exercises/chapters.py")
        elif starts[0] != ids[0] or [x for x in ids if x in starts] != starts:
            bad.append(f"{t['id']}: chapters.py groups start at {starts}, which is "
                       f"not the chapter's own lessons in order from {ids[0]}")
    return bad


RUNNER = r"""
import contextlib, io, json, sys, traceback
LAB = __import__("exercises." + sys.argv[2], fromlist=["LAB"]).LAB
ns, out = {"__name__": "__lab__"}, []
for st in LAB[sys.argv[1]]["steps"]:
    if "code" not in st:
        continue
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(st["code"], "<step>", "exec"), ns)
    except BaseException:
        buf.write(traceback.format_exc(limit=-1))
    out.append(buf.getvalue())
print(json.dumps(out))
"""


def run_problems() -> list[str]:
    """Run every step with CPython in its lesson's own checkpoint.

    Isolated (-I) and from inside the checkpoint, so `import cybertravels`
    can only mean that tree: run from the repository root it silently imported
    the finished application instead, and A1.0's list of parts came back with
    six packages that do not exist until Function C.
    """
    try:
        import jwt  # noqa: F401
    except BaseException:  # noqa: BLE001 — a broken wheel raises PanicException
        return ["PyJWT is not importable, so the identity steps cannot run. "
                "pip install PyJWT (CI does, before this gate)"]
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        lab_dir = Path(tmp) / "exercises"
        lab_dir.mkdir()
        (lab_dir / "__init__.py").write_text("")
        for name in LABS.MODULES.values():
            (lab_dir / f"{name}.py").write_text(
                (ROOT / "scripts" / "exercises" / f"{name}.py").read_text(encoding="utf8"))
        for sid, lab in LAB.items():
            root = checkpoint(sid, Path(tmp) / "cp" / sid)
            env = {k: v for k, v in os.environ.items()
                   if not k.startswith(("CT_", "OPENAI", "ANTHROPIC"))}
            env["PYTHONPATH"] = f"{root}{os.pathsep}{tmp}"
            r = subprocess.run([sys.executable, "-c",
                                "import sys; sys.path[:0] = __import__('os')"
                                ".environ['PYTHONPATH'].split(__import__('os').pathsep);"
                                + RUNNER, sid, LABS.module_of(sid)],
                               cwd=root, env=env, capture_output=True, text=True)
            if r.returncode:
                bad.append(f"{sid}: runner failed\n{r.stderr[-600:]}")
                continue
            got = json.loads(r.stdout.strip().splitlines()[-1])
            steps = [st for st in lab["steps"] if "code" in st]
            for i, (st, out) in enumerate(zip(steps, got), 1):
                if out != st["expect"]:
                    bad.append(f"{sid} step {i} ({st['title']}): printed\n"
                               f"    {out!r}\n  expected\n    {st['expect']!r}")
            # The On your computer tab's route, run the way it tells the reader to: the
            # whole lab.py, next to the checkpoint, from that folder. Each step
            # passing alone does not prove the file does — a later step that
            # rebinds a name an earlier one needs would pass here and fail there.
            code = lab_py(lab)
            if code:
                # A fresh tree, as the reader gets: the step runner above has
                # already written its database into `root`, and memory steps
                # then printed every row twice.
                root = checkpoint(sid, Path(tmp) / "ide" / sid)
                (root / "lab.py").write_text(code, encoding="utf8")
                env2 = {k: v for k, v in env.items() if k != "PYTHONPATH"}
                r2 = subprocess.run([sys.executable, "lab.py"], cwd=root, env=env2,
                                    capture_output=True, text=True, timeout=300)
                want = "".join(st["expect"] for st in steps)
                if r2.returncode or r2.stdout != want:
                    bad.append(f"{sid}: lab.py, run as the On your computer tab says, "
                               f"{'failed' if r2.returncode else 'printed something else'}"
                               f"\n{(r2.stderr or r2.stdout)[-600:]}")
    return bad


# --------------------------------------------------------------------------- #
# The page
# --------------------------------------------------------------------------- #
# The look is site/assets/commons.css: one cached file rather than 220 lines of
# style repeated in 149 pages.
JS = r"""
(function(){
var PY = %(pyodide)s;
var pyodide = null, booting = null, data = null, nsFor = {}, mounted = {};
var status = document.querySelector(".pystate");
function say(state, text){ if(!status) return; status.dataset.state = state; status.textContent = text; }

function boot(){
  if (booting) return booting;
  say("loading", "Starting Python in your browser (about 12 MB, only the first time)...");
  booting = new Promise(function(res, rej){
    var s = document.createElement("script"); s.src = PY + "pyodide.js";
    s.onload = res; s.onerror = function(){ rej(new Error("could not load Pyodide from " + PY)); };
    document.head.appendChild(s);
  }).then(function(){ return loadPyodide({indexURL: PY}); })
    .then(function(p){ pyodide = p; return p.loadPackage(["sqlite3", "ssl", "micropip"]); })
    .then(function(){ return pyodide.runPythonAsync("import micropip\nawait micropip.install(" + JSON.stringify(%(pyjwt)s) + ")"); })
    .then(function(){
      var tree = JSON.parse(document.getElementById("tree").textContent), paths = Object.keys(tree);
      return Promise.all(paths.map(function(p){ return fetch("py/" + tree[p] + ".py").then(function(r){
        if (!r.ok) throw new Error("source file " + r.status); return r.text(); }); }))
        .then(function(texts){ data = {tree: {}}; paths.forEach(function(p, i){ data.tree[p] = texts[i]; }); });
    })
    .then(function(){
      pyodide.runPython([
        "import contextlib, io, sys, traceback",
        "def _lab_run(src, ns):",
        "    buf = io.StringIO()",
        "    try:",
        "        with contextlib.redirect_stdout(buf):",
        "            exec(compile(src, '<step>', 'exec'), ns)",
        "        return [buf.getvalue(), '']",
        "    except BaseException:",
        "        return [buf.getvalue(), traceback.format_exc(limit=-2)]",
        "def _lab_use(root):",
        "    for m in [m for m in sys.modules if m == 'cybertravels' or m.startswith('cybertravels.')]:",
        "        del sys.modules[m]",
        "    sys.path[:] = [p for p in sys.path if not p.startswith('/lab/')]",
        "    sys.path.insert(0, root)"
      ].join("\n"));
      say("ready", "Python is running in your browser. Nothing is installed on your computer.");
    })
    .catch(function(e){ var m = String(e.message || e).trim().split("\n").pop();
      say("failed", "Python could not start in this browser (" + m + "). Nothing ran. Use the On your computer tab instead.");
      booting = null; throw new Error(m); });
  return booting;
}

function mount(tid){
  var root = "/lab/" + tid;
  if (!mounted[tid]) {
    Object.keys(data.tree).forEach(function(path){
      var full = root + "/" + path, dir = full.slice(0, full.lastIndexOf("/"));
      pyodide.FS.mkdirTree(dir);
      pyodide.FS.writeFile(full, data.tree[path]);
    });
    mounted[tid] = true;
  }
  return root;
}

function fresh(sec){
  // A clean namespace and a clean database: the same state a reader gets by
  // starting Python again in a fresh checkpoint.
  var root = mount(sec.dataset.tree);
  pyodide.globals.get("_lab_use")(root);
  try { pyodide.FS.rmdir; pyodide.runPython("import shutil, os\nshutil.rmtree('" + root + "/cybertravels/data', ignore_errors=True)"); } catch(e) {}
  var ns = pyodide.globals.get("dict")();
  ns.set("__name__", "__lab__");
  nsFor[sec.id] = ns;
  return ns;
}

function runStep(sec, li){
  var out = li.querySelector(".out"), ta = li.querySelector("textarea");
  if (!ta) return Promise.resolve(true);
  out.hidden = false; out.classList.remove("err"); out.textContent = pyodide && data ? "Running..." : "Starting Python...";
  return boot().then(function(){
    if (sec.dataset.active !== "1") { fresh(sec); sec.dataset.active = "1";
      document.querySelectorAll("section.lab").forEach(function(o){ if(o!==sec) o.dataset.active = ""; }); }
    var ns = nsFor[sec.id] || fresh(sec);
    var t0 = performance.now();
    var r = pyodide.globals.get("_lab_run")(ta.value, ns).toJs();
    var ms = Math.round(performance.now() - t0);
    out.textContent = (r[0] || "") + (r[1] || "");
    if (!r[0] && !r[1]) out.textContent = "(ran, printed nothing)";
    out.classList.toggle("err", !!r[1]);
    li.querySelector(".note").textContent = r[1] ? "Python reported an error" : "Done in " + ms + " ms";
    return !r[1];
  }).catch(function(e){ out.classList.add("err"); out.textContent = "Python is not running, so nothing ran. " + e.message; return false; });
}

function setup(sec){
  var steps = [].slice.call(sec.querySelectorAll(".step")), rows = [].slice.call(sec.querySelectorAll(".arr"));
  var done = {}, busy = false;
  function lock(on){ busy = on; sec.querySelectorAll(".run,.reset").forEach(function(b){ b.disabled = on; }); }
  function mark(i, ok){ done[i] = ok; rows[i].classList.toggle("done", ok); }
  // Steps share one Python session, so step 3 may use a name step 1 made.
  // Running step 3 first raised NameError, which read as broken code; any
  // earlier step not yet run in this session is run first, in order.
  function exec(i){
    if (busy) return; lock(true);
    var chain = Promise.resolve(true);
    for (var k = 0; k <= i; k++) (function(k){
      chain = chain.then(function(ok){ if (!ok || (k < i && done[k])) return ok;
        return runStep(sec, steps[k]).then(function(r){ mark(k, r); return r; }); });
    })(k);
    chain.then(function(){ lock(false); }, function(){ lock(false); });
  }
  sec.querySelector(".reset").onclick = function(){ sec.dataset.active = ""; delete nsFor[sec.id]; done = {};
    rows.forEach(function(r){ r.classList.remove("done"); });
    sec.querySelectorAll(".cell textarea").forEach(function(t){ t.value = t.defaultValue; });
    sec.querySelectorAll(".out").forEach(function(o){ o.hidden = true; o.textContent = ""; o.classList.remove("err"); });
    sec.querySelectorAll(".note").forEach(function(o){ o.textContent = ""; }); };
  steps.forEach(function(li, k){ var b = li.querySelector(".run"), ta = li.querySelector("textarea");
    if (b) b.onclick = function(){ exec(k); };
    if (ta) ta.addEventListener("keydown", function(e){ if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); exec(k); } }); });
  sec.querySelectorAll(".tabs button").forEach(function(b){ b.onclick = function(){ sec.dataset.mode = b.dataset.m;
    sec.querySelectorAll(".tabs button").forEach(function(o){ o.setAttribute("aria-pressed", o === b); }); }; });
}

document.addEventListener("click", function(e){
  var dl = e.target.closest && e.target.closest(".ide .dl");
  if (dl) { var pre = dl.closest(".ide").querySelector(".labpy pre");
    var u = URL.createObjectURL(new Blob([pre.textContent], {type: "text/x-python"}));
    var a = document.createElement("a"); a.href = u; a.download = dl.dataset.name; document.body.appendChild(a);
    a.click(); a.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 1000); } });

function copyable(){
  document.querySelectorAll(".blk").forEach(function(b){
    var btn = document.createElement("button"); btn.className = "copy"; btn.type = "button"; btn.textContent = "Copy";
    btn.onclick = function(){ var t = b.querySelector("pre,textarea"); var v = t.value !== undefined ? t.value : t.textContent;
      (navigator.clipboard ? navigator.clipboard.writeText(v) : Promise.reject()).then(function(){ btn.textContent = "Copied"; },
        function(){ btn.textContent = "Select and copy"; }); setTimeout(function(){ btn.textContent = "Copy"; }, 1600); };
    // In a code cell the button sits beside Run: over the editor it covered
    // the end of the first line, which is the line a reader edits first.
    var acts = b.parentNode.querySelector(".acts");
    if (b.querySelector("textarea") && acts) { btn.className = "copy-code"; acts.insertBefore(btn, acts.querySelector(".note")); }
    else b.appendChild(btn);
  });
}

// A chapter's list can be taller than the screen: bring the current lesson into
// view by scrolling the list, never the page.
(function(){ var c = document.querySelector('.rail a[aria-current="page"]'), n = document.querySelector(".rail");
  if (c && n && n.scrollHeight > n.clientHeight) n.scrollTop = c.offsetTop - n.clientHeight / 3; })();

document.querySelectorAll("section.lab").forEach(setup);
copyable();
})();
"""


def arrow_row(i: int, st: dict, actors: list[str]) -> str:
    """One step as an arrow. Two grid columns a lane, so a lane's line sits on
    a column edge and a label can wrap inside the gap it belongs to."""
    a, b, label = st["arrow"]
    ia, ib, n = actors.index(a), actors.index(b), len(actors)
    text = f"{i + 1}. {E(label)}"
    if ia == ib:
        # A note to itself hangs off its own lane, inward from the last one.
        last = ia == n - 1
        lo = 2 * ia if last else 2 * ia + 2
        return (f'<div class="arr"><span class="self{" end" if last else ""}" '
                f'style="grid-column:{lo}/span 2">{text}</span></div>')
    lo, hi = sorted((2 * ia + 2, 2 * ib + 2))
    return (f'<div class="arr"><span class="{"r" if ib > ia else "l"}" '
            f'style="grid-column:{lo}/{hi}">{text}</span></div>')


def blk(text: str, cls: str = "") -> str:
    return f'<div class="blk {cls}"><pre>{E(text)}</pre></div>'


def step_html(sid: str, i: int, st: dict) -> str:
    say = "".join(f"<li>{E(x)}</li>" for x in st["say"])
    if "code" in st:
        rows = st["code"].rstrip().count("\n") + 2
        cell = (f'<div class="lbl">Python. Edit it if you like, then run it.</div>'
                f'<div class="blk"><textarea spellcheck="false" rows="{rows}" '
                f'aria-label="Python for step {i + 1}">{E(st["code"].rstrip())}</textarea></div>'
                f'<div class="acts"><button type="button" class="btn run">Run step {i + 1}</button>'
                f'<span class="note" role="status"></span></div>'
                f'<pre class="out" hidden tabindex="0" aria-label="Output of step {i + 1}"></pre>')
    else:
        cell = (f'<div class="lbl">A browser can’t do this step. Copy it into a '
                f'terminal in the folder you cloned.</div>{blk(st["cmd"], "cmd")}')
    return (f'<li class="step"><h3>{E(st["title"])}</h3>'
            f'<ul>{say}</ul><div class="cell">{cell}</div></li>')


def ide_html(sid: str, s: dict, lab: dict) -> str:
    """The route on the reader's own computer, complete on its own.

    It used to say "the same Python as the steps above" while its tab hid
    those steps, began at linking a skill with no clone before it, and told
    the reader to save lab.py by hand. Every command a reader needs is here in
    the order they type it, and `build_lab.py --check` runs that lab.py the way
    this says to. The four steps everybody needs are open; running the lab as a
    file and copying the skill are folded, because each is an alternative.
    """
    name = LS.skill_name(sid, s["title"])
    skill_md = (ROOT / "lesson-skills" / name / "SKILL.md").read_text(encoding="utf8")
    code = lab_py(lab)
    expect = "".join(st.get("expect", "") for st in lab["steps"] if "code" in st)
    audit = ""
    if audits := LS.audits_of(sid):
        links = ", ".join(f'<a href="{E(R.tree("skills/" + a))}">{E(a)}</a>'
                          for a, _s in audits)
        audit = (f" It calls the audit skill {links}, which needs a model. "
                 f"Your agent is one.")
    steps = [
        ("Get the code",
         "<p>You need git and Python 3.10 or newer. Do this once for every "
         "lesson. The last line checks your machine and tells you how to fix "
         "anything missing.</p>"
         + blk(f"git clone {R.CLONE}\ncd {R.NAME}\npython3 scripts/doctor.py\n")),
        ("Add this lesson to your AI tool",
         "<p>Works with Claude Code, Codex, Cursor, Gemini, Copilot and others. "
         "It links the lesson’s skill rather than copying it, so a fix reaches "
         "you on your next pull.</p>"
         + blk(f"python3 scripts/install_skills.py --all --lessons {sid}\n")),
        ("Ask your agent to do it",
         f"<p>Restart your agent in the <code>{R.NAME}</code> folder and type "
         f"<code>/{E(name)}</code>, or ask it to “do {sid}”.{audit}</p>"),
        ("No agent? Use the terminal",
         "<p>This runs the lesson’s tests, prints what they found, then asks "
         "you some questions.</p>" + blk(f"python3 scripts/lesson.py {sid}\n")),
    ]
    out = "".join(f"<li><h3>{h}</h3>{body}</li>" for h, body in steps)
    more = ""
    if code:
        more += (
            "<details><summary>Run the lab steps yourself, as one file</summary>"
            f"<p>Get the code as it stood at the end of {sid}, put "
            f"<code>lab.py</code> next to it, and run it.</p>"
            + blk(f"python3 scripts/checkpoint.py --at {sid} --out work/{sid}/cybertravels\n")
            + f'<p><button type="button" class="lk dl" data-name="lab.py">Download lab.py</button> '
              f"and save it in <code>work/{sid}/</code>, or copy it from here.</p>"
            + blk(code, "labpy") + blk(f"cd work/{sid}\npython3 lab.py\n")
            + "<p>It prints:</p>" + blk(expect, "expect") + "</details>")
    more += (
        "<details><summary>Copy the skill instead of linking it</summary>"
        f"<p>The skill is a folder with one <code>SKILL.md</code>. Paste it into "
        f"your tool’s skills folder as <code>{E(name)}/SKILL.md</code>.</p>"
        f"{blk(skill_md)}</details>")
    return f'<div class="ide"><ol class="todo">{out}</ol>{more}</div>'


def lab_py(lab: dict) -> str:
    """The lab's Python as one file — shared by the page and the check that runs it."""
    return "".join(f"# step {i}: {st['title']}\n{st['code']}\n"
                   for i, st in enumerate(lab["steps"], 1) if "code" in st)


def section(s: dict, tid: str) -> str:
    """The lab: the lanes, the steps to run, and the same thing on a computer."""
    sid, lab = s["id"], LAB[s["id"]]
    actors = lab["actors"]
    lanes = "".join(f'<b{" class=adv" if a == "Attacker" else ""}>{E(a)}</b>' for a in actors)
    rows = "".join(arrow_row(i, st, actors) for i, st in enumerate(lab["steps"]))
    steps = "".join(step_html(sid, i, st) for i, st in enumerate(lab["steps"]))
    return (f'<section class="lab" id="{sid}" data-tree="{tid}" data-mode="run" aria-label="Lab">'
            f'<div class="labh"><h2>Try it</h2>'
            f'<div class="tabs" role="group" aria-label="Where to run it">'
            f'<button type="button" data-m="run" aria-pressed="true">In your browser</button>'
            f'<button type="button" data-m="ide" aria-pressed="false">On your computer</button></div></div>'
            f'<div class="run-pane"><div class="flow" style="--n:{len(actors)}">'
            f'<div class="lanes">{lanes}</div>{rows}</div>'
            f'<ol class="steps todo">{steps}</ol>'
            f'<p class="pyline"><span class="pystate" role="status">Real Python, running in your '
            f'browser. The first run downloads about 12 MB.</span> '
            f'<button type="button" class="lk reset">Start again</button></p></div>'
            f'{ide_html(sid, s, lab)}</section>')


def lesson_parts(sid: str) -> dict[str, str]:
    """The lesson around the lab: {heading: html}, in the order it is read.

    It was one fold under the lab, closed until clicked, so the reason a lesson
    exists was the last thing anybody met. Now why it matters and the risk come
    first, the lab second and the idea after it, all open. Only the lesson's own
    longer walkthrough stays folded (see `lesson_main`).

    A paragraph whose words mostly repeat what is above it is still dropped
    (`_dedupe`). Only what the lab does not already show comes across;
    `build_site.lab_sections` decides that, next to the renderer it borrows from.
    """
    import build_site as BS
    entry = next(e for e in BS.flatten() if e["s"]["id"] == sid)
    lab, parts = LAB[sid], {}
    seen = _content(lab["goal"] + " " + " ".join(" ".join(st["say"]) for st in lab["steps"]))
    for head, body in BS.lab_sections(entry):
        # Four parts are never thinned. The first two open the page, so there
        # is nothing above for them to repeat; "Your turn" is an exercise and
        # reuses the lab's words on purpose, and dropping it left five lessons
        # with no task; the chapter's close lost its "what you can do now".
        if head in ("Why it matters", "Risk and control", "Your turn", "Where this leaves you"):
            seen |= _content(body)
        else:
            body = _dedupe(body, seen)
        # Section headings are h2, so the lesson's own sit one level under.
        body = re.sub(r"<(/?)h3\b", r"<\1h4", body)
        body = re.sub(r"<(/?)h2\b", r"<\1h3", body)
        # A walkthrough's headings are numbered for a page that also showed its
        # code. Here the code is the lab, so the numbers repeat or skip and some
        # headings have nothing left under them.
        body = re.sub(r"(<h[34]>)\d+ · ", r"\1", body)
        for h, up in (("h4", "h[34]"), ("h3", "h3")):
            body = re.sub(rf"<{h}>(?:(?!</{h}>).)*</{h}>\s*(?=<{up}>|$)", "", body, flags=re.S)
        if re.sub(r"<[^>]+>", "", body).strip():
            parts[head] = body
    return parts


def lesson_main(s: dict, tid: str) -> str:
    """The lesson in reading order, with the lab in the middle."""
    sid, parts = s["id"], lesson_parts(s["id"])
    out = [f'<h2>Why it matters</h2><div class="prose">{parts.pop("Why it matters")}</div>']
    if "Risk and control" in parts:
        parts.pop("Risk and control")
        out.append('<dl class="rc">' + "".join(
            f"<div><dt>The {k}</dt><dd>{E(s[k])}</dd></div>"
            for k in ("risk", "control") if s.get(k)) + "</dl>")
    out.append(section(s, tid))
    for head, body in parts.items():
        body = f'<div class="prose">{body}</div>'
        if head == "Step by step":
            # The setup lesson *is* its walkthrough, so there it is open.
            is_open = " open" if s.get("kind") == "setup" else ""
            out.append(f'<details class="lfold"{is_open}><summary>{head}</summary>{body}</details>')
        elif head.startswith("Day 0"):
            # Day 0 and Day 1 restate the lesson, so often only Day 2 is left:
            # call it what it then is, rather than promise three days.
            if "<b>Day 0" not in body and "<b>Day 1" not in body:
                head, body = "What to measure", body.replace("<b>Day 2, measure.</b> ", "")
            out.append(f'<h2 id="measure">{head}</h2>{body}')
        else:
            out.append(f"<h2>{E(head)}</h2>{body}")
    return "".join(out)


_STOP = set("the a an and or of to in is it its that this for on with as at by be "
            "are was were not no from what which who when how they them their there "
            "then than so but if into out up can may must will would has have had "
            "does do did your you our we his her one two all any each more most only "
            "also just very same such these those".split())


def _content(html_: str) -> set[str]:
    text = re.sub(r"<[^>]+>", " ", html.unescape(html_)).lower()
    return {w for w in re.findall(r"[a-z0-9']{4,}", text) if w not in _STOP}


def _dedupe(body: str, seen: set[str]) -> str:
    """Drop a paragraph or list item that mostly repeats what came before it.

    "Before it" includes the lab's own goal and step lines, because the reader
    has just read those. Exact matching found one repeat in 1,159 paragraphs;
    the repeats readers meant were restatements — the Day 0 line saying the
    hook again in other words — so this measures overlap of content words: 70%
    already seen, in a paragraph long enough to judge (six words or more), and
    it goes. A lead-in ending with a colon always stays, or the list after it
    would arrive with no introduction.
    """
    def keep(m):
        words = _content(m.group(0))
        lead_in = re.sub(r"<[^>]+>", "", m.group(0)).rstrip().endswith(":")
        if not lead_in and len(words) >= 6 and len(words & seen) / len(words) >= 0.7:
            return ""
        seen.update(words)
        return m.group(0)
    return re.sub(r"<p\b[^>]*>.*?</p>|<li\b[^>]*>.*?</li>", keep, body, flags=re.S)

def fn_of(t: dict) -> dict:
    return next(f for f in FNS if t in f["tracks"])


def track_name(f: dict) -> str:
    return TRACKS[f["id"]][0]


def rail(t: dict, current: str) -> str:
    # This chapter's lessons, not all of them: a list of every lesson put the
    # one being read off the bottom of the screen. A <details>, so it folds
    # with no script; the line after it closes it on a phone before first paint.
    items = "".join(
        f'<li><a href="{s["id"]}.html"{" aria-current=page" if s["id"] == current else ""}>'
        f'<span>{s["id"]}</span>{E(s["title"])}</a></li>' for s in t["sessions"])
    return (f'<details class="rail" open><summary>Lessons in this chapter</summary>'
            f'<p><a href="{t["id"]}.html">{CH.CHAPTERS[t["id"]]["name"]}</a></p>'
            f'<ol>{items}</ol></details>'
            '<script>if(matchMedia("(max-width:1000px)").matches)'
            'document.querySelector(".rail").open=false</script>')


def shell(title: str, desc: str, main: str, script: str = "") -> str:
    return page(title, desc, main, script=script, by="scripts/build_lab.py")


def count(n: int) -> str:
    return f"{n} lesson" + ("" if n == 1 else "s")


def index_page() -> str:
    """Every chapter under its track, each opening to its lessons.

    Old links pointed at `index.html#A1.4`; the one line of script below sends
    those to the lesson's own page.
    """
    tracks = []
    for f in FNS:
        img, alt, line = CH.TRACK_ART[f["id"]]
        rows = "".join(
            f'<li><a href="{t["id"]}.html"><span class="code">{t["id"]}</span>'
            f'<b>{CH.CHAPTERS[t["id"]]["name"]}</b><span class="n">{count(len(t["sessions"]))}</span>'
            f'<span class="d">{CH.CHAPTERS[t["id"]]["intro"]}</span></a></li>' for t in f["tracks"])
        tracks.append(f'<section class="track" id="track-{f["id"].lower()}">'
                      f'<img src="../assets/art/{img}.jpg" alt="{alt}" loading="lazy">'
                      f'<div><h2>{track_name(f)}</h2><p>{line}</p></div><ul>{rows}</ul></section>')
    n_ch = sum(len(f["tracks"]) for f in FNS)
    main = (f'<main id="main" class="wrap"><div class="phead"><h1>All {n_ch} chapters</h1>'
            f'<p class="deck">{len(LAB)} free lessons in {len(FNS)} tracks. Each one runs in your '
            f'browser, or on your own computer.</p></div>{"".join(tracks)}</main>')
    redirect = ('function go(){var h=decodeURIComponent(location.hash.slice(1));'
                'if(/^[A-F]\\d\\.\\d+$/.test(h))location.replace(h+".html");}'
                'go();window.addEventListener("hashchange",go);')
    return shell("All chapters | Cyber Commons",
                 "Every chapter of the Cyber Commons, with lessons that run in your browser.",
                 main, redirect)


def pager(kind: str, prev, nxt) -> str:
    """prev and nxt are (href, name) or None."""
    side = lambda word, x: (f'<a href="{x[0]}"><span>{word} {kind}</span>{x[1]}</a>'  # noqa: E731
                            if x else "<span></span>")
    return f'<nav class="pn" aria-label="{kind.capitalize()}s">{side("Previous", prev)}{side("Next", nxt)}</nav>'


def chapter_page(i: int) -> str:
    seq = [t for f in FNS for t in f["tracks"]]
    t = seq[i]
    c, f = CH.CHAPTERS[t["id"]], fn_of(t)
    img, alt, _ = CH.TRACK_ART[f["id"]]
    ids = [s["id"] for s in t["sessions"]]
    cuts = [ids.index(g[2]) for g in c["groups"]] + [len(ids)]
    groups = ""
    for (head, line, _first), a, b in zip(c["groups"], cuts, cuts[1:]):
        rows = "".join(
            f'<li><a href="{s["id"]}.html"><span class="code">{s["id"]}</span><b>{E(s["title"])}</b>'
            f'<span class="d">{E(LAB[s["id"]]["goal"])}</span></a></li>' for s in t["sessions"][a:b])
        groups += (f'<section class="grp"><div><h2>{head}</h2><p>{line}</p></div>'
                   f"<ul>{rows}</ul></section>")
    near = lambda k: ((f'{seq[k]["id"]}.html', CH.CHAPTERS[seq[k]["id"]]["name"])  # noqa: E731
                      if 0 <= k < len(seq) else None)
    main = (f'<main id="main" class="wrap"><p class="crumb"><a href="index.html#track-{f["id"].lower()}">'
            f'{track_name(f)}</a></p><div class="chead"><img src="../assets/art/{img}.jpg" alt="{alt}">'
            f'<div><h1>{c["name"]}</h1><p class="deck">{c["intro"]}</p>'
            f'<p><a class="btn" href="{ids[0]}.html">Start this chapter</a></p></div></div>'
            f'<dl class="facts"><div><dt>Chapter</dt><dd>{t["id"]}, {count(len(ids))}</dd></div>'
            f'<div><dt>For</dt><dd>{c["who"]}</dd></div><div><dt>You leave with</dt>'
            f'<dd>{c["leave"]}</dd></div></dl>{groups}{pager("chapter", near(i - 1), near(i + 1))}</main>')
    return shell(f'{html.unescape(c["name"])} | Cyber Commons',
                 f'Chapter {t["id"]}: {html.unescape(c["intro"])}', main)


def lesson_page(b: dict, i: int) -> str:
    seq = lessons()
    t, s = seq[i]
    near = lambda k: ((f'{seq[k][1]["id"]}.html', E(seq[k][1]["title"]))  # noqa: E731
                      if 0 <= k < len(seq) else None)
    tid = b["lessons"][s["id"]]
    main = (f'<div class="wrap lwrap">{rail(t, s["id"])}<main id="main" class="lmain">'
            f'<p class="crumb">Lesson {s["id"]}</p><h1>{E(s["title"])}</h1>'
            f'<p class="deck">{E(LAB[s["id"]]["goal"])}</p>{lesson_main(s, tid)}'
            f'{pager("lesson", near(i - 1), near(i + 1))}</main></div>'
            f'<script type="application/json" id="tree">'
            f'{json.dumps(b["trees"][tid], sort_keys=True)}</script>')
    js = JS % {"pyodide": json.dumps(PYODIDE), "pyjwt": json.dumps(PYJWT)}
    return shell(f"{s['title']}, lesson {s['id']} | Cyber Commons",
                 f"Lesson {s['id']}: {LAB[s['id']]['goal']}", main, js)


def render() -> dict[Path, str]:
    b = bundle()
    out = {PAGE: index_page()}
    for h, src in b["files"].items():
        out[PYDIR / f"{h}.py"] = src
    for i, t in enumerate(t for f in FNS for t in f["tracks"]):
        out[OUT / f"{t['id']}.html"] = chapter_page(i)
    for i, (_t, s) in enumerate(lessons()):
        out[OUT / f"{s['id']}.html"] = lesson_page(b, i)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="fail if the page or bundle is stale, or any step's output drifts")
    args = ap.parse_args()
    bad = shape_problems()
    if bad:
        print("lab_a.py does not hold together:\n  " + "\n  ".join(bad))
        return 1
    out = render()
    if args.check:
        stale = [p.relative_to(ROOT).as_posix() for p, t in out.items()
                 if not p.exists() or p.read_text(encoding="utf8") != t]
        stale += [f"{p.relative_to(ROOT).as_posix()} (no lesson owns it)"
                  for p in [*OUT.glob("*.html"), *PYDIR.glob("*.py"), OLD_BUNDLE]
                  if p.exists() and p not in out]
        drift = run_problems()
        for p in stale:
            print(f"stale: {p} — run python3 scripts/build_lab.py")
        for d in drift:
            print(f"drift: {d}")
        n = sum(1 for l in LAB.values() for st in l["steps"] if "code" in st)
        if stale or drift:
            return 1
        print(f"ok: the lab is current, and all {n} Python steps in "
              f"{len(LAB)} lessons print what they say, each at its own checkpoint, and so does every lesson's lab.py run as its On your computer tab says")
        return 0
    PYDIR.mkdir(parents=True, exist_ok=True)
    for p in [*OUT.glob("*.html"), *PYDIR.glob("*.py"), OLD_BUNDLE]:
        if p.exists() and p not in out:
            p.unlink()          # a page or file nothing references would still load
    for p, t in out.items():
        p.write_text(t, encoding="utf8")
    pages = sum(1 for p in out if p.suffix == ".html")
    print(f"wrote {pages} pages under {OUT.relative_to(ROOT)} and {len(out) - pages} "
          f"source files under {PYDIR.relative_to(ROOT)} for {len(LAB)} lessons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
