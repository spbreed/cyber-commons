#!/usr/bin/env python3
"""Render the Track A course guide to site/guide/function-a.html.

    python3 scripts/build_guide.py            # write the page
    python3 scripts/build_guide.py --check    # fail if it has drifted

**Two readers.** Somebody working through Track A alone, and somebody
running it for a room. It was built as a trainer guide and is now both, which
was a content change rather than a retitle: every lab's notes are split into
what both readers need and a room-only half rendered in its own block, so a
solo reader can skip the instructions to project things and a trainer can
still find them.

**Why this is generated.** A guide repeats facts that live in the lesson
sources — how many lessons there are, what each lab prints, which ceiling
fires at what number — and a hand-written draft of this one reached review
with three of them already wrong: fifteen lessons when there were sixteen,
"seven to nine components" after A1.0 had settled on nine, and A2.4's output
accuracy at 0.600 after the scorer was corrected to 0.400. This page is read
standing in front of a class, or alone with nobody to catch the error, so a
stale number here is worse than a stale number in a design document.

So the narrative lives in `scripts/exercises/guide_a.py` and **every number is
measured here**: lesson titles, Risk and Control and the lab line come from
`curriculum.json`; the component count from the architecture-map skill's own
fixture; the tool table from `cybertravels/config.TOOL_POLICY`; the span kinds
by reading the calls in `cybertravels/`; the ceilings from `config` and
`a2a/protocol`; A2.4's six numbers by calling the skill's own scoring
functions; the reading volume by counting the lesson prose.
`{placeholders}` in an expected output are filled from that measurement, and
**an unknown placeholder is an error** rather than a silent gap — which is the
mechanism that stops a number here going stale again.

The page is written to `site/guide/` rather than `site/lessons/`, because
`build_site.py` prunes any `*.html` in `site/lessons/` that is not a current
lesson page. A guide put there would be deleted by the next build. A generated
one-line redirect stays at the page's former `site/teach/` address, because a
link that has been handed to somebody should not start 404ing.
"""
from __future__ import annotations

import argparse
import ast
import html
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from build_site import COPY_JS, VIDEOS, md_to_html, video_block  # noqa: E402
from exercises.repo import BRANCH                         # noqa: E402
from exercises import guide_a as T                              # noqa: E402
from exercises import guides as G                               # noqa: E402
from exercises import EXERCISES                                 # noqa: E402
from exercises.days import DAYS, FUNCTION_DAYS                  # noqa: E402
from exercises.metrics import METRICS                           # noqa: E402
from exercises.anchors import ANCHORS                           # noqa: E402
from exercises.lessonskills import audits_of                    # noqa: E402
from exercises import chapters as CH, shell                     # noqa: E402
from exercises.home import TRACKS, count                        # noqa: E402

CUR = json.loads((ROOT / "site" / "data" / "curriculum.json").read_text())
GUIDE = ROOT / "site" / "guide"
OUT = GUIDE / "function-a.html"
# The run sheet for running Track A in a room, split off the brochure.
RUNSHEET = GUIDE / "function-a-run-sheet.html"
# Where the Track A page used to live. A generated stub redirects from it.
MOVED = ROOT / "site" / "teach" / "function-a.html"

# Track A's guide is hand-authored per lab, because every one of its sixteen
# labs was run and the printed result copied into `guide_a.py`. B to F are 133
# lessons: hand-verifying that many outputs is not something this file can
# honestly claim, and a plausible-looking invented one is the exact failure the
# curriculum is about. So those five are built from derived facts plus the
# chapter narrative in `guides.py`, and the page says which it is showing.
AUTHORED = "A"


# ------------------------------------------------------------------ the tree

def sessions() -> dict[str, dict]:
    return {s["id"]: s for f in CUR["functions"] for t in f["tracks"]
            for s in t["sessions"]}


def load(rel: str):
    """Import a module by path, for the skill scripts and the application.

    These are not importable packages — the skills live under `skills/<area>/`
    with no `__init__.py` anywhere — so a path import is the only route. None
    of them does work at import time; `announce_backend()` is inside `main()`.
    """
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def functions() -> dict[str, dict]:
    """Every function, with its chapters and lesson ids, in reading order."""
    out = {}
    for f in CUR["functions"]:
        out[f["id"]] = {
            "title": f["title"],
            "chapters": [(t["id"], t["title"],
                          [x["id"] for x in t["sessions"]]) for t in f["tracks"]],
            "ids": [x["id"] for t in f["tracks"] for x in t["sessions"]],
        }
    return out


# ------------------------------------------------- what a skill says it prints

def skill_md(ref: str) -> str:
    return (ROOT / "skills" / ref / "SKILL.md").read_text()


def contract_keys(ref: str) -> list[str]:
    """The top-level field names a skill's output contract requires.

    Read from the `## Output contract` block in its own SKILL.md, which is the
    same bytes the skill's script validates the model's reply against — so this
    cannot describe a contract the skill does not enforce. All 140 skills carry
    one; `check_skills.py` is the gate that keeps that true.
    """
    m = re.search(r"^## Output contract\s*$(.*?)(?=^## |\Z)", skill_md(ref),
                  re.S | re.M)
    if not m:
        return []
    block = re.search(r"```(?:json)?\n(.*?)```", m.group(1), re.S)
    if not block:
        return []
    # Depth-1 keys only. The contracts nest, and listing a nested field beside
    # a top-level one would misdescribe the shape.
    keys, depth = [], 0
    for line in block.group(1).splitlines():
        stripped = line.strip()
        if depth == 1:
            k = re.match(r'"([^"]+)"\s*:', stripped)
            if k:
                keys.append(k.group(1))
        depth += line.count("{") + line.count("[")
        depth -= line.count("}") + line.count("]")
    return keys


def example_run(ref: str) -> str:
    """The skill's own committed example output.

    Its SKILL.md says this is "the opening lines of a real run", it is rendered
    on the lesson page, and CI checks the file — so it is a maintained artefact
    rather than a transcription that can quietly rot. It is what the B-F guides
    show in place of the hand-verified output Track A's guide carries.
    """
    m = re.search(r"^## Example\s*$(.*?)(?=^## |\Z)", skill_md(ref),
                  re.S | re.M)
    if not m:
        return ""
    blocks = re.findall(r"```[a-z]*\n(.*?)```", m.group(1), re.S)
    # The last fenced block in an Example section is the output; an earlier one
    # is the input fixture where a skill shows both.
    return blocks[-1].rstrip() if blocks else ""


def int_const(rel: str, name: str) -> int:
    """Read a module-level integer constant without importing the module.

    `cybertravels/a2a/protocol.py` opens with `from .. import config`, which a
    path import cannot satisfy — there is no parent package when the file is
    loaded by location. The ceiling is a literal, so parsing is both enough
    and stricter: a `MAX_HOPS` that stopped being a literal would fail here
    rather than quietly report whatever the expression evaluated to.
    """
    tree = ast.parse((ROOT / rel).read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, int):
                return node.value.value
            raise SystemExit(f"build_guide.py: {rel}:{name} is no "
                             f"longer an integer literal")
    raise SystemExit(f"build_guide.py: {rel} has no {name}")


def span_kinds() -> list[str]:
    """Every span kind the application can emit, read from the call sites.

    Counted from the calls rather than from a list in `observability.py`,
    because there is no such list: `span()` takes the kind as a string and the
    helpers below it each pass their own. A hand-maintained count would drift
    the first time a lesson added a stage, which is how "eleven span kinds"
    got written down while the tree had twelve.
    """
    seen = []
    for py in sorted((ROOT / "cybertravels").rglob("*.py")):
        if "__pycache__" in py.parts:
            continue
        for m in re.finditer(r"\.span\(\s*[\"']([a-z_]+)[\"']", py.read_text()):
            if m.group(1) not in seen:
                seen.append(m.group(1))
    return seen


READING_WPM = 180      # the rate the page states beside the figure it derives


def reading_volume(fid: str = "A") -> tuple[int, int]:
    """(words, minutes) of one function's prose, from the lesson sources.

    A self-study reader needs a figure the taught duration does not give them:
    "about four hours" is a facilitated session, and somebody working alone
    wants to know how much of it is reading. Commands and table rows are
    stripped, because typing a command is not reading a sentence, and the rate
    is printed next to the number so it is a derivation rather than a claim.
    """
    ids = [s for s in sessions() if s.startswith(fid)]
    total = 0
    for sid in ids:
        ex = EXERCISES.get(sid) or {}
        for key in ("hook", "concept", "steps", "challenge"):
            v = ex.get(key)
            items = [v] if isinstance(v, str) else (v or [])
            for item in items:
                for part in (item if isinstance(item, (list, tuple)) else [item]):
                    if not isinstance(part, str):
                        continue
                    t = re.sub(r"```.*?```", " ", part, flags=re.S)
                    t = re.sub(r"^\s*\|.*$", " ", t, flags=re.M)
                    total += len(t.split())
    return f"{total:,}", round(total / READING_WPM)


def measure() -> dict[str, object]:
    """Every number the guide quotes, taken from the thing that produces it."""
    arch = load("skills/architecture/agentic-architecture-map/scripts/"
                "agentic_architecture_map.py")
    blast = load("skills/architecture/blast-radius-review/scripts/"
                 "blast_radius_review.py")
    audit = load("skills/threats/audit-answerability-check/scripts/"
                 "audit_answerability_check.py")
    score = load("skills/research/agent-eval-scoring/scripts/"
                 "agent_eval_scoring.py")
    cfg = load("cybertravels/config.py")

    comp = arch.COMPONENTS
    pol = cfg.TOOL_POLICY
    irrev = [k for k, v in blast.ACTIONS.items() if not v["reversible"]]
    extern = [k for k in irrev if blast.ACTIONS[k]["external"]]
    tca, oa = score.tool_call_accuracy(), score.output_accuracy()
    spans = span_kinds()
    words, minutes = reading_volume("A")

    def names(xs):
        xs = [f"`{x}`" for x in xs]
        return ", ".join(xs[:-1]) + " and " + xs[-1] if len(xs) > 1 else xs[0]

    return {
        "components": len(comp),
        "present": sum(1 for v in comp.values() if v[2]),
        "absent": names([k for k, v in comp.items() if not v[2]]),
        "tools": len(pol),
        "internal": sum(1 for v in pol.values()
                        if v["audience"] == cfg.AUD_INTERNAL_MCP),
        "vendor": sum(1 for v in pol.values()
                      if v["audience"] == cfg.AUD_VENDOR_MCP),
        "high_risk": sum(1 for v in pol.values() if v["high_risk"]),
        "high_risk_names": names([k for k, v in pol.items() if v["high_risk"]]),
        "words": words, "reading_minutes": minutes,
        "reading_wpm": READING_WPM,
        "max_steps": cfg.MAX_STEPS,
        "max_calls": cfg.MAX_TOOL_CALLS,
        "max_per_target": cfg.MAX_CALLS_PER_TARGET,
        "max_hops": int_const("cybertravels/a2a/protocol.py", "MAX_HOPS"),
        "a20_questions": len(audit.QUESTIONS),
        "spans": len(spans),
        "span_list": ", ".join(f"`{s}`" for s in spans),
        # Three decimal places, because that is how the skill prints them
        # (`f"{...:.3f}"`). A guide saying 0.4 beside a run saying 0.400 reads
        # as two different numbers to somebody comparing them under pressure.
        "exact": f"{tca['exact']:.3f}", "name_only": f"{tca['name_only']:.3f}",
        "order_ignored": f"{tca['order_ignored']:.3f}", "n": tca["n"],
        "accuracy": f"{oa['accuracy']:.3f}", "correct": oa["correct"],
        "incorrect": oa["incorrect"], "unscoreable": oa["unscoreable"],
        "irreversible": len(irrev), "irreversible_names": names(irrev),
        "external": len(extern), "external_names": names(extern),
        "cast": {k: v for k, v in getattr(cfg, "USERS", {}).items()},
    }


def fill(text: str, facts: dict) -> str:
    """Substitute {placeholders} from the measurements, loudly.

    `str.format` would raise KeyError with no context. A course guide that
    half-renders is worse than one that refuses to build, so the unknown name
    and the sentence it is in both go into the message.
    """
    def one(m):
        key = m.group(1)
        if key not in facts:
            raise SystemExit(
                f"build_guide.py: no measurement named {{{key}}}, in:\n"
                f"  {text[:160]}\n"
                f"  known: {', '.join(sorted(k for k in facts if k != 'cast'))}")
        return str(facts[key])
    return re.sub(r"\{([a-z_0-9]+)\}", one, text)


# ------------------------------------------------------------------- the page

# A guide is a chapter page's layout with more in it: the track's illustration,
# facts under it, then sections with their name on the left. The eleven hues and
# icons the run sheet used to carry are gone with the lesson pages that taught
# them; a heading is enough to find a section by.

def sec(key: str, title: str, body: str, sub: str = "") -> str:
    subhtml = f'<p class="sub">{sub}</p>' if sub else ""
    return f'<section id="{key}"><h2>{html.escape(title)}</h2>{subhtml}{body}</section>'


def lhref(sid: str) -> str:
    """Where a guide sends a reader for lesson `sid`.

    Function A's lessons are read on their hands-on lab pages; the old lesson
    addresses only forward there, and a guide that linked through a redirect
    would make every click a two-step one.
    """
    from exercises.labs import has_lab
    return f"../lab/{sid}.html" if has_lab(sid) else f"../lessons/{sid}.html"


def lesson_link(sid: str, ses: dict, short: bool = False) -> str:
    """A link to a lesson page. `short` gives the id alone.

    The titles here run to fourteen words, so the schedule's lesson column —
    five of them in one cell — rendered as a paragraph rather than a list. The
    title moves to the link's tooltip, and the lab block below carries it in
    full, so nothing is lost and the table is scannable.
    """
    s = ses.get(sid)
    if short:
        t = f' title="{html.escape(s["title"])}"' if s else ""
        return f'<a href="{lhref(sid)}"{t}>{html.escape(sid)}</a>'
    label = f"{sid} — {s['title']}" if s else sid
    return f'<a href="{lhref(sid)}">{html.escape(label)}</a>'


def table(headers: list[str], rows: list[list[str]]) -> str:
    """A table in the markup the mobile stacking rules are written against.

    `data-h` on every cell is required, not decorative: under 760px the CSS
    hides `thead` and stacks each row, labelling each cell from that attribute.
    A table emitted without it stacks into unlabelled values — nine cells in a
    column with nothing saying which is the risk and which the control.
    """
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = []
    for r in rows:
        tds = "".join(
            f'<td data-h="{html.escape(headers[n] if n < len(headers) else "")}">'
            f'{c}</td>' for n, c in enumerate(r))
        body.append(f"<tr>{tds}</tr>")
    return (f'<div class="tw"><table class="md"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def md(text: str) -> str:
    return md_to_html(text)


def inline(text: str) -> str:
    """Inline markdown only — for a table cell, where <p> would break the row."""
    out = md_to_html(text)
    return re.sub(r"</?p>", "", out).strip()


def glance(ses: dict, facts: dict) -> str:
    """How to work through it: the part of "at a glance" the brochure lacks.

    The lesson count, duration, audience and prerequisites moved into the
    brochure above it. They are not repeated here: one
    statement per page, and the second copy is the one that goes stale.
    """
    rows = [
        ["On your own", inline(T.COURSE["solo"])],
        ["With a room", inline(T.COURSE["room"])],
        ["What you build",
         'The CyberTravels agentic platform — '
         f'{facts["present"]} of the {facts["components"]} agent components, '
         f'{facts["tools"]} tools behind two MCP servers, and the controls '
         'between a model\'s suggestion and a real action'],
        ["The one sentence to hold",
         f'<b>{html.escape(T.COURSE["board"])}</b>'],
    ]
    mod = table(
        ["Time", "Module", "Lessons", "You leave with"],
        [[m[0], f"<b>{html.escape(m[1])}</b>",
          " · ".join(lesson_link(x, ses, short=True) for x in m[2]) or "—",
          inline(m[3]) or "—"] for m in T.MODULES])
    short = (md("**Half the time?** " + T.COURSE["short"])
             + room("", [T.COURSE["short_room"]]))
    ways = table(
        ["Way", "What it does", "Needs a model?", "Use it for"],
        [[inline(f"**{w[0]}**"), inline(w[1]), inline(w[2]), inline(w[3])]
         for w in T.WAYS])
    return (rows_table(rows) + '<h3>The four hours</h3>' + mod + short
            + '<h3>Three ways to do any lesson</h3>'
            + '<p>Every lesson can be done three ways. Way 1 is the '
              'default; the other two matter because a machine with no model '
              'configured can still do every lesson, and because "what '
              'actually changed?" is the question that comes up most.</p>'
            + ways)


def rows_table(rows: list[list[str]]) -> str:
    """A two-column key/value table — no thead, so each row labels itself."""
    body = "".join(f'<tr><th>{html.escape(k)}</th><td>{v}</td></tr>'
                   for k, v in rows)
    return f'<div class="tw"><table class="md kv"><tbody>{body}</tbody></table></div>'


def room(title: str, items: list[str]) -> str:
    """A block only somebody running this for other people needs.

    Rendered separately rather than mixed into the prose, because "project the
    component table" is noise to a solo reader and the page is now written for
    both. An empty list renders nothing at all.
    """
    items = [i for i in items if i]
    if not items:
        return ""
    body = ("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>"
            if len(items) > 1 else md(items[0]))
    # The label is "For a room" alone unless the title adds something a
    # reader cannot see from where the block sits. A lab block's title is its
    # lesson id, which is in the heading six lines above it.
    suffix = f' · {html.escape(title)}' if title else ""
    return (f'<div class="room"><p class="rl">For a room{suffix}</p>'
            f'{body}</div>')


def prework() -> str:
    out = [md("Whoever you are, this is the part that blocks everything else: "
              "a machine that cannot run a lesson is the one failure that "
              "stops a reader entirely."),
           "<ul>"
           + "".join(f"<li>{inline(i)}</li>" for i in T.PREWORK_SOLO)
           + "</ul>"]
    for when, items in T.PREWORK_ROOM.items():
        out.append(room(when, items))
    return "".join(out)


def cast(facts: dict) -> str:
    """The three people every example uses, from config plus the teaching note."""
    rows = []
    for who, note in T.CAST_NOTE.items():
        u = facts["cast"].get(who) or {}
        role = u.get("role", "")
        rows.append([f"<b>{html.escape(who.title())}</b>",
                     f"<code>{html.escape(role)}</code>" if role else "—",
                     inline(note)])
    return table(["Who", "Role", "And so"], rows)


def labs(ses: dict, facts: dict) -> str:
    """One block per lesson: key idea, the prompt, expected output, debrief."""
    out = []
    for mod in T.MODULES:
        window, name, ids, _ = mod
        if not ids:
            continue      # Framing has its own section; a break has no lab
        out.append(f'<h3 id="m-{slug(name)}">{html.escape(window)} · '
                   f'{html.escape(name)}</h3>')
        if name in T.MODULE_INTRO:
            out.append(md(T.MODULE_INTRO[name]))
        if name == "Setup and the nine words":
            out.append(md("Paste this once at the start, so Claude knows how "
                          "to behave for the whole course:"))
            out.append(f'<pre><code class="language-text">'
                       f'{html.escape(T.OPENER_PROMPT)}</code></pre>')
        if name == "Build the agent core":
            out.append(cast(facts))
        for sid in ids:
            out.append(lab_block(sid, ses, facts))
    return "".join(out)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def lesson_open(sid: str, title: str, note: str) -> str:
    """A lesson in the run sheet, folded to one line.

    Thirty-nine of them open made a page nobody could find a lesson in. It is a
    <details>, so it opens with no script; printing the full guide opens them
    all first (GUIDE_JS), and a link to `#B1.4` opens that one.
    """
    return (f'<details class="tl" id="{sid}"><summary><span class="code">{html.escape(sid)}</span>'
            f'<b>{html.escape(title)}</b><span class="n">{note}</span></summary><div class="tb">')


def lesson_close(sid: str) -> str:
    return f'<p><a href="{lhref(sid)}">Open lesson {html.escape(sid)}</a></p></div></details>'


def lab_block(sid: str, ses: dict, facts: dict) -> str:
    lab = T.LABS[sid]
    s = ses[sid]
    p = [lesson_open(sid, s["title"], f'{lab["minutes"]} min')]

    if s.get("risk") or s.get("control"):
        p.append('<div class="rc">')
        if s.get("risk"):
            p.append('<div class="risk"><div class="lab">Risk</div>'
                     f'<p>{html.escape(s["risk"])}</p></div>')
        if s.get("control"):
            p.append('<div class="ctrl"><div class="lab">Control</div>'
                     f'<p>{html.escape(s["control"])}</p></div>')
        p.append('</div>')

    p.append('<h4>Key idea</h4>' + md(fill(lab["idea"], facts)))
    p.append('<h4>Prompt to Claude</h4>'
             f'<pre><code class="language-text">'
             f'{html.escape(fill(lab["prompt"], facts))}</code></pre>')
    p.append('<h4>Expected output</h4>'
             '<div class="expected">' + md(fill(lab["expect"], facts)) + '</div>')
    for note in lab["notes"]:
        p.append(md(fill(note, facts)))
    p.append(room("", [fill(n, facts) for n in lab["teach"]]))
    q, a = lab["debrief"]
    # "Debrief" is a trainer's word. Alone, the same question is the thing you
    # answer before moving on, which is why it is labelled for both and the
    # no-single-answer line no longer says "the discussion".
    p.append('<div class="debrief"><div class="dl">Answer this before moving '
             'on</div>'
             + md(fill(q, facts))
             + (md("**Answer.** " + fill(a, facts)) if a else
                md("*No single right answer — having one of your own is the "
                   "point.*"))
             + '</div>')
    if s.get("lab"):
        p.append(md(f"**Lab.** {s['lab']}"))
    p.append(lesson_close(sid))
    return "".join(p)


# ------------------------------------------- the derived lesson block, B to F

def overview_video(fid: str) -> str:
    """The track's overview recording, once there is one.

    Its script is in LIGHTBOARD.md under `### OVERVIEW {fid}`. Registering the
    recording in videos.json publishes it here with nobody editing the page.
    Until then there is nothing: an empty player saying "not recorded yet" was
    the first thing on every guide.
    """
    key = f"overview-{fid.lower()}"
    if not VIDEOS.get(key):
        return ""
    return (f'<section class="grp noprint" id="video"><div><h2>Watch</h2></div>'
            f'{video_block(key, TRACKS[fid][0] + " — course overview")}</section>')


def fold(summary_html: str, body_html: str) -> str:
    """A block the reader may open and is not made to read.

    `build_site.fold_html` is the lesson-page version; it escapes its summary
    and takes (kind, source) pairs. This one takes markup, because the summary
    names a skill in `<code>`.

    `<details>` needs no script, so a blocked one cannot make the content
    unreachable — which is the project's standing rule and the reason the
    example runs are foldable rather than behind a toggle.
    """
    return (f'<details class="fold"><summary>{summary_html}</summary>'
            f'<div class="foldbody">{body_html}</div></details>')


def run_cmd(script: str) -> str:
    """The command a reader types to run one audit against its fixture."""
    return f"python3 skills/{script}"


def duplicates(a: str | None, b: str | None) -> bool:
    """Is `a` saying the same thing as `b`, ignoring punctuation and case?

    Not a similarity score. It catches the exact case that exists in the tree —
    the same sentence authored into `curriculum.json` and `days.py` — and
    nothing else, because a fuzzy match here would silently drop a Day line
    that genuinely added something.
    """
    def norm(x):
        # Parenthesised lesson cross-references come off first. A Control often
        # reads "Provenance at ingress (B2.6) and default-deny (B3.1)" where
        # the Day 1 beside it is the same sentence without the ids — which is
        # a repeat to a reader even though the strings differ. The Control is
        # the richer of the two and is the one kept.
        x = re.sub(r"\(\s*[A-F]\d+\.\d+\s*\)", "", x or "")
        x = re.sub(r"[^a-z0-9 ]", "", x.lower())
        # Collapse runs of spaces last. Removing a cross-reference leaves two
        # spaces where it was, and "ingress  and" is not a substring of
        # "ingress and" — which is why the first version of this matched
        # nothing on the lessons it was written for.
        return re.sub(r"\s+", " ", x).strip()
    na, nb = norm(a), norm(b)
    return bool(na) and bool(nb) and (na == nb or na in nb or nb in na)


def derived_lab(sid: str, ses: dict) -> str:
    """One lesson, built entirely from the tree.

    Nothing in here is typed by hand anywhere. Risk, Control and the lab line
    come from `curriculum.json`; Day 0/1/2 from `days.py`; the measure from
    `metrics.py`; the anchor from `anchors.py`; and the skill, its run command,
    its contract fields and its example output from the skill itself.

    There is deliberately no "expected output" heading, which Track A's
    guide has. That one is a hand-verified transcription of a run, and claiming
    133 more of them would be inventing them. What this shows instead is the
    skill's own committed example run, labelled as that.
    """
    s = ses[sid]
    audits = audits_of(sid)
    n = len(audits)
    p = [lesson_open(sid, s["title"], f'{n} skill{"s" if n > 1 else ""}' if n else "")]

    if s.get("risk") or s.get("control"):
        p.append('<div class="rc">')
        if s.get("risk"):
            p.append('<div class="risk"><div class="lab">Risk</div>'
                     f'<p>{html.escape(s["risk"])}</p></div>')
        if s.get("control"):
            p.append('<div class="ctrl"><div class="lab">Control</div>'
                     f'<p>{html.escape(s["control"])}</p></div>')
        p.append('</div>')

    # Day 0 and Day 1 are longer-form versions of Risk and Control, and on
    # some lessons they are the *same sentence*: B1.2's Day 1 and its Control
    # are both "Provenance at ingress and default-deny on the tool call. The
    # system prompt is not a control." Printing both is the one-conclusion rule
    # broken inside a single block, so a cell that repeats what is directly
    # above it is dropped rather than rendered twice.
    #
    # Day 2 is left out of the table on every lesson: `metrics.py` carries the
    # same fact with its denominator, which the house rules require, and that
    # is what the Measure line below renders.
    day = DAYS.get(sid) or ()
    d0, d1 = (tuple(day) + ("", ""))[:2]
    d0 = "" if duplicates(d0, s.get("risk")) else d0
    d1 = "" if duplicates(d1, s.get("control")) else d1
    if d0 or d1:
        cols, cells = [], []
        if d0:
            cols.append("Day 0 — why it matters"); cells.append(inline(d0))
        if d1:
            cols.append("Day 1 — what you do"); cells.append(inline(d1))
        p.append(table(cols, [cells]))
    measures = METRICS.get(sid) or []
    if measures:
        p.append('<p class="tmeas"><b>Day 2 — measure.</b> '
                 + "; ".join(f"{inline(what)} <i>({inline(den)})</i>"
                             for what, den in measures) + '</p>')

    if s.get("lab"):
        p.append(md(f"**The lab.** {s['lab']}"))

    for ref, script in audits:
        name = ref.split("/")[-1]
        keys = contract_keys(ref)
        ex = example_run(ref)
        p.append(f'<h4>Run it — <code>{html.escape(name)}</code></h4>')
        p.append(f'<pre><code class="language-bash">'
                 f'{html.escape(run_cmd(script))}</code></pre>')
        if keys:
            p.append('<p class="tcontract"><b>Its output contract requires</b> '
                     + ", ".join(f"<code>{html.escape(k)}</code>" for k in keys)
                     + '. The script validates the reply against these, so a '
                       'run that answers in the wrong shape fails rather than '
                       'passing quietly.</p>')
        if ex:
            p.append(fold(
                f"What <code>{html.escape(name)}</code> prints — its own "
                f"committed example run",
                f'<pre><code>{html.escape(ex)}</code></pre>'))

    if anchor := ANCHORS.get(sid):
        p.append(f'<blockquote class="anchor">{inline(anchor.strip())}'
                 f'</blockquote>')
    p.append(lesson_close(sid))
    return "".join(p)


def derived_chapters(fid: str, fns: dict, ses: dict) -> str:
    """Every chapter of one function: its narrative, then its lessons."""
    out = []
    narr = G.FUNCTIONS[fid]["chapters"]
    for cid, ctitle, ids in fns[fid]["chapters"]:
        out.append(f'<h3 id="c-{cid}">{html.escape(cid)} — '
                   f'{html.escape(ctitle)}</h3>')
        ch = narr.get(cid) or {}
        if ch.get("intro"):
            out.append(md(ch["intro"]))
        out.append(room("", [ch.get("teach", "")]))
        for sid in ids:
            out.append(derived_lab(sid, ses))
    return "".join(out)


# --------------------------------------------------------- shared, A to F

# Track A is sixteen lessons in about four hours. That is the only measured
# pace this curriculum has, so every other track's estimate is derived from
# it and the page prints the arithmetic — a guide that asserts "about nine
# hours" with nothing behind it states a number a reader cannot check.
PACE_LESSONS, PACE_HOURS = 16, 4


def taught_estimate(n: int) -> str:
    hours = n * PACE_HOURS / PACE_LESSONS
    return (f"about {hours:.0f}&nbsp;hours at Track A's pace "
            f"({PACE_LESSONS} lessons in {PACE_HOURS} hours, so "
            f"{PACE_HOURS * 60 // PACE_LESSONS} minutes a lesson including "
            f"breaks)")


def capstone(facts: dict) -> str:
    out = ["<ol>"]
    for item in T.CAPSTONE:
        out.append(f"<li>{inline(fill(item, facts))}</li>")
    out.append("</ol>")
    out.append(room("", T.CAPSTONE_ROOM))
    out.append("<h3>What a good answer to each contains</h3>")
    out.append(md("Check your own three answers against this, or mark "
                  "somebody else's. An answer that misses a name but gets the "
                  "*order* right is the better answer."))
    out.append(table(["The question", "What a good answer contains"],
                     [[f"<b>{html.escape(q)}</b>", inline(a)]
                      for q, a in T.CAPSTONE_GUIDE]))
    return "".join(out)


def quick_check() -> str:
    rows = [[f"{i}. {inline(q)}", inline(a)]
            for i, (q, a) in enumerate(T.QUICK_CHECK, 1)]
    return table(["Question", "Answer"], rows)


def handover(ses: dict) -> str:
    return table(["What you built", "Attacked in", "By"],
                 [[inline(w), lesson_link(sid, ses), inline(how)]
                  for w, sid, how in T.HANDOVER])


def roles(ses: dict) -> str:
    return ('<p>Track A is the shared floor. After it, a reader goes '
            'wherever their job is:</p><ul>'
            + "".join(f"<li>For {html.escape(who)} — {lesson_link(sid, ses)}</li>"
                      for who, sid in T.ROLE_STARTS)
            + "</ul>")


def failures() -> str:
    return table(["What you see", "Why", "Fix"],
                 [[inline(a), inline(b), inline(c)] for a, b, c in T.FAILURES])


def pitfalls() -> str:
    """Each pitfall, what to do about it, and the room-only addition if any.

    The third column is empty on half the rows and that is correct — three of
    these are the same mistake whether you are alone or facilitating, and
    inventing a trainer action for them would be padding.
    """
    return table(["Pitfall", "What to do", "If you are running it for a room"],
                 [[f"<b>{inline(a)}</b>", inline(b), inline(c) if c else "—"]
                  for a, b, c in T.PITFALLS])


def framing() -> str:
    """Module 0, which has no lesson of its own.

    A taught session gets this in the first fifteen minutes from the person at
    the front. A solo reader got nothing — the schedule listed a module with
    no lessons and no content, which reads as a gap rather than as the idea
    the other fifteen lessons hang off.
    """
    return "".join(md(x) for x in T.FRAMING)


def prompts() -> str:
    return table(["When", "Prompt"],
                 [[inline(a), f"<code>{html.escape(b)}</code>"]
                  for a, b in T.PROMPT_BANK])


def glossary() -> str:
    return table(["Term", "In one line"],
                 [[f"<b>{inline(a)}</b>", inline(b)] for a, b in T.GLOSSARY])


# ----------------------------------------------------- the brochure format
#
# The guides open as a brochure — cover, overview, highlights, what you will
# learn, curriculum, who it is for, what is included, and a call to action —
# because that is the shape a person deciding whether to spend the hours
# expects, and the long run sheet that follows is for somebody who has decided.
#
# **Every field is filled from something that already exists.** A brochure for
# a paid cohort carries a fee, dates, instructors, a contact address, a
# certificate and promised support. None of those is true of this curriculum or
# present anywhere in it, so none of them is here, and nothing has been written
# to fill the gap they leave. What stands in their place is what the site
# already states: Day 0/1/2 for the problem, the solution and the measure; the
# outcomes for what you will learn; the chapter notes for the curriculum; the
# counts measured from the tree for the highlights.

def first_sentences(text: str, n: int = 2) -> str:
    """The first `n` sentences of a paragraph, cut at a sentence end.

    Markdown is left in, because it is rendered afterwards. The split needs
    whitespace after the stop, which keeps "E3.1–E3.4" in one piece.
    """
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return " ".join(parts[:n])


def taught_hours(n: int) -> str:
    return f"about {n * PACE_HOURS / PACE_LESSONS:.0f} hours"


def profile(fid: str, ses: dict) -> dict:
    """Everything a function's brochure says, gathered once from its sources."""
    fn = functions()[fid]
    fd = FUNCTION_DAYS.get(fid) or {}
    ids = fn["ids"]
    words, minutes = reading_volume(fid)
    skills = {ref for sid in ids for ref, _ in audits_of(sid)}
    if fid == AUTHORED:
        outcomes_, board = T.OUTCOMES, T.COURSE["board"]
        taught = T.COURSE["duration"].replace(" taught", "")
        prereq = inline(T.COURSE["prereq"])
        entry = "A0.0"
    else:
        nar = G.FUNCTIONS[fid]
        outcomes_, board, entry = nar["outcomes"], nar["board"], nar["entry"]
        taught = taught_hours(len(ids))
        prereq = (f'Track A, which builds the system this track is about '
                  f'— at minimum {lesson_link("A0.0", ses, True)} and '
                  f'{lesson_link("A1.0", ses, True)}')
    return {"fid": fid, "title": fn["title"], "chapters": fn["chapters"],
            "ids": ids, "who": fd.get("who", ""),
            "who_short": fd.get("who_short", ""), "day0": fd.get("day0", ""),
            "day1": fd.get("day1", ""), "day2": fd.get("day2", ""),
            "lessons": len(ids), "n_chapters": len(fn["chapters"]),
            "skills": len(skills), "minutes": minutes, "words": words,
            "taught": taught, "outcomes": outcomes_, "board": board,
            "prereq": prereq, "entry": entry}


PDF = '<button type="button" class="btn alt" data-pdf="{mode}">{label}</button>'

# The buttons do nothing without a script, so CSS hides them without one; the
# browser's own Print makes the same PDF, because the print rules are CSS.
GUIDE_JS = """(function(){var R=document.documentElement;
document.querySelectorAll("[data-pdf]").forEach(function(b){b.onclick=function(){R.dataset.print=b.dataset.pdf;print()}});
addEventListener("beforeprint",function(){if(R.dataset.print==="full")document.querySelectorAll(".sheet details").forEach(function(d){
if(!d.open){d.dataset.shut="1";d.open=true}})});
addEventListener("afterprint",function(){delete R.dataset.print;document.querySelectorAll("[data-shut]").forEach(function(d){
d.open=false;delete d.dataset.shut})});
function go(){var t=document.getElementById(decodeURIComponent(location.hash.slice(1)));
if(t&&t.matches("details")){t.open=true;t.scrollIntoView()}}addEventListener("hashchange",go);go();
var all=document.querySelector(".openall");if(all)all.onclick=function(){var o=all.dataset.o!=="1";
document.querySelectorAll("details.tl").forEach(function(d){d.open=o});all.dataset.o=o?"1":"";
all.textContent=o?"Close all lessons":"Open all lessons"};})();"""


def guide_shell(title: str, desc: str, main: str, script: str = "") -> str:
    return shell.page(f"{title} | Cyber Commons", desc, f'<main id="main">{main}</main>'
                      + COPY_JS, here="Course guides", css=("guide",),
                      script=script + GUIDE_JS, by="scripts/build_guide.py")


def grp(ident: str, title: str, body: str, sub: str = "", cls: str = "") -> str:
    """One brochure section: its name on the left, what it says on the right."""
    return (f'<section class="grp{cls}" id="{ident}"><div><h2>{title}</h2>'
            f'{f"<p>{sub}</p>" if sub else ""}</div>{body}</section>')


def cols(items: list[tuple[str, str]], n: int) -> str:
    return (f'<div class="cols{n}">' + "".join(f"<div><h3>{h}</h3>{b}</div>" for h, b in items)
            + "</div>")


def ul(items: list[str]) -> str:
    return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def chapter_rows(prof: dict) -> str:
    """One row per chapter, each the beginning of that chapter in the guide.

    Track A's chapters have no narrative of their own, so a row carries what
    its modules say you leave with — which is in `guide_a.MODULES` already.
    B to F take the opening of the chapter note in `guides.py`.
    """
    fid, rows = prof["fid"], []
    for cid, _title, ids in prof["chapters"]:
        if fid == AUTHORED:
            leave = [m[3] for m in T.MODULES
                     if m[2] and set(m[2]) <= set(ids) and m[3]]
            blurb = "<b>You leave with:</b> " + "; ".join(inline(x) for x in leave) + "."
            more = f'<a href="{RUNSHEET.name}#labs">See it lesson by lesson</a>'
        else:
            intro = G.FUNCTIONS[fid]["chapters"].get(cid, {}).get("intro", "")
            blurb = inline(first_sentences(intro.split("\n\n")[0], 2))
            more = f'<a href="#c-{cid}">See it lesson by lesson</a>'
        rows.append(f'<li id="ch-{cid}"><a href="../lab/{cid}.html"><span class="code">{cid}</span>'
                    f'<b>{CH.CHAPTERS[cid]["name"]}</b><span class="n">{count(len(ids))}</span></a>'
                    f'<p class="d">{blurb}</p><p class="see noprint">{more}</p></li>')
    return f'<ul class="chl">{"".join(rows)}</ul>'


def brochure(fid: str, ses: dict) -> str:
    """One track's guide in six sections, no pricing, nothing invented."""
    P = profile(fid, ses)
    img, alt, _ = CH.TRACK_ART[fid]
    n_ch = P["n_chapters"]
    cover = (
        f'<div class="chead" id="cover"><img src="../assets/art/{img}.jpg" alt="{alt}"><div>'
        f'<p class="crumb"><a href="index.html">Course guides</a></p><h1>{TRACKS[fid][0]}</h1>'
        f'<p class="deck">{html.escape(P["board"])}</p><p class="acts noprint">'
        f'<a class="btn" href="{lhref(P["entry"])}">Start with lesson {P["entry"]}</a>'
        f'{PDF.format(mode="brochure", label="Save as PDF")}</p></div></div>'
        f'<dl class="facts"><div><dt>Length</dt><dd>{count(P["lessons"])} in {n_ch} '
        f'chapter{"" if n_ch == 1 else "s"}</dd></div><div><dt>Time</dt><dd>'
        f'{P["taught"][0].upper() + P["taught"][1:]} taught, or about {P["minutes"]} minutes of reading</dd></div>'
        f'<div><dt>Before you start</dt><dd>{P["prereq"]}</dd></div></dl>')
    guide_items = (
        [f'A prompt, the output it prints, and a question to answer for each of the {P["lessons"]} lessons',
         "Setup failures, in the order they happen"]
        if fid == AUTHORED else
        ["Each lesson’s risk, control, three days and measure, with its skill’s output "
         "contract and committed example run"])
    learn = "".join(
        f'<li><b>{inline(o)}</b><p>{inline(ev)}</p><p class="meta">Proved in '
        + " · ".join(lesson_link(x, ses, short=True) for x in ids) + "</p></li>"
        for o, ids, ev in P["outcomes"])
    return "".join([
        '<div class="wrap brochure">', cover, overview_video(fid),
        grp("overview", "Overview", cols([
            ("The problem", f'<p>{inline(P["day0"])}</p>'),
            ("The solution", f'<p>{inline(P["day1"])}</p>'),
            ("How you know it worked", f'<p>{inline(P["day2"])}</p>')], 3)),
        grp("learn", "What you’ll learn", f'<ol class="learn">{learn}</ol>',
            "Each one is something you can show, not only something you know."),
        grp("curriculum", "Chapters", chapter_rows(P)),
        grp("who", "Who it’s for", f'<p class="lead2">{inline(P["who"])}</p>'),
        grp("included", "What’s included", cols([
            ("Lessons and skills", ul([
                f'{P["lessons"]} lesson pages: the risk, the control, and the three days',
                f'{P["skills"]} skills you run on your own computer',
                "Nothing to install beyond Python and Git; the one thing you need is a model",
                "Every lesson can be done three ways"])),
            ("In this guide", ul(guide_items + [
                "A capstone, a quick check, and the pitfalls",
                "A prompt bank and a glossary",
                "Blocks for running it as a session"]))], 2)),
        "</div>"])


def sheet(intro: str, index: list, sections: list[str]) -> str:
    """The detailed half: its contents down the left, as a chapter's lessons are."""
    toc = "".join(f'<li><a href="#{k}">{html.escape(t)}</a></li>' for k, t in index)
    return ('<div class="wrap lwrap sheet" id="runsheet"><details class="rail" open>'
            f'<summary>In this section</summary><ol>{toc}</ol></details>'
            '<script>if(matchMedia("(max-width:1000px)").matches)'
            'document.querySelector(".rail").open=false</script>'
            f'<div class="lmain notes">{intro}{"".join(sections)}</div></div>')


def runsheet_open(fid: str) -> str:
    """What a reader is entitled to know before relying on the detail in a room."""
    return (md(f"**Use this on your own, or to run Function {fid} for other "
               f"people.** Everything here serves both; the shaded blocks "
               f"marked *For a room* are the only parts a solo reader can "
               f"skip.")
            + md("Every per-lesson fact below is **generated from the lesson "
                 "sources and the skills** — risk, control, the lab, Day "
                 "0/1/2, the measure, the command, and each skill's own "
                 "committed example run. Unlike [the Track A guide]"
                 "(function-a.html), it does not carry a hand-verified "
                 "transcript of every run: sixteen of those were checked by "
                 "running them, and writing 133 more without running them "
                 "would be making them up. **Trust the run over this "
                 "page**, and correct `scripts/exercises/guides.py`."))


INDEX = [
    ("glance", "How to work through it"),
    ("prework", "Before you start"),
    ("framing", "The idea the whole course hangs off"),
    ("labs", "The four hours, lab by lab"),
    ("capstone", "Capstone, and what a good answer contains"),
    ("check", "Quick check"),
    ("handover", "What Track B does to all of this"),
    ("pitfalls", "Pitfalls, and what to do"),
    ("failures", "Setup failures, in the order they happen"),
    ("prompts", "Prompt bank"),
    ("glossary", "Glossary"),
]


def page() -> str:
    """Track A's guide. Its run sheet is a page of its own, for teachers.

    The run sheet used to follow here, 35,000 words under a brochure, so a
    reader working alone scrolled past a room's timings, prompt bank and setup
    failures to find nothing addressed to them.
    """
    ses = sessions()
    teach = grp("teach", "Teaching this?", (
        "<div><p>The run sheet has the timings, the prompt for every lab and what it prints, "
        "a quick check, common pitfalls and a glossary.</p>"
        f'<p class="acts"><a class="btn alt" href="{RUNSHEET.name}">Open the run sheet</a></p></div>'),
        cls=" noprint")
    # Links into the run sheet were written as function-a.html#labs and the
    # like before it moved; they land on its new page, same anchor.
    moved = ("(function(){var h=location.hash.slice(1),k=" + json.dumps(["runsheet"] + [k for k, _ in INDEX])
             + ';if(k.indexOf(h)>=0||/^(lab|m)-/.test(h))location.replace("' + RUNSHEET.name + '#"+h);})();')
    return guide_shell(
        f"Course guide: {TRACKS['A'][0]}",
        f"{count(len(functions()['A']['ids']))}, what you will learn, and where to start.",
        brochure("A", ses) + f'<div class="wrap">{teach}</div>' + pager("A"), moved)


def runsheet_page() -> str:
    """Track A's run sheet: everything a teacher needs, on its own page."""
    ses, facts = sessions(), measure()
    intro = (md("**If you are teaching Track A, follow this page.** It is the "
                "whole session: timings, the prompt for every lab and what it "
                "prints, the questions to ask, and what to do when a machine "
                "fails. Learning on your own? Use the "
                "[lessons](../lab/A0.0.html) instead.")
             + md("Every number here is generated from the lesson sources and the "
                  "application. If a run disagrees with this page, **trust the "
                  "run** and correct `scripts/exercises/guide_a.py`."))
    body = sheet(intro, INDEX, [
        sec("glance", "How to work through it", glance(ses, facts)),
        sec("prework", "Before you start", prework()),
        sec("framing", "The idea the whole course hangs off", framing(),
            "Fifteen minutes before the first lesson. A taught session opens "
            "with this; alone, read it and move on."),
        sec("labs", "The four hours, lab by lab", OPEN_ALL + labs(ses, facts),
            "Key idea, the prompt to paste, what it prints, and the question "
            "to answer before moving on."),
        sec("capstone", "Capstone, and what a good answer contains",
            capstone(facts)),
        sec("check", "Quick check", quick_check(),
            "Eight questions. Cover the answer column, or use any three with "
            "a room."),
        sec("handover", "What Track B does to all of this",
            handover(ses) + roles(ses)),
        sec("pitfalls", "Pitfalls, and what to do", pitfalls()),
        sec("failures", "Setup failures, in the order they happen",
            failures()),
        sec("prompts", "Prompt bank", prompts()),
        sec("glossary", "Glossary", glossary()),
    ])
    return guide_shell(
        "Run sheet for teachers",
        "Running the first track for a room: timings, the prompt and expected output for "
        "every lab, the capstone, pitfalls and setup failures.",
        '<div class="wrap"><div class="phead"><p class="crumb"><a href="function-a.html">'
        f'Course guide: {TRACKS["A"][0]}</a></p><h1>Run sheet for teachers</h1><p class="acts noprint">'
        f'{PDF.format(mode="full", label="Save as PDF")}</p></div></div>' + body)


# ------------------------------------------------------- the B to F pages

def derived_glance(fid: str, fns: dict, ses: dict, facts: dict) -> str:
    """How to work through a function whose labs are derived."""
    fn, nar = fns[fid], G.FUNCTIONS[fid]
    rows = [
        ["On your own", inline(nar["solo"])],
        ["With a room", inline(nar["room"])],
        ["Splitting it up", "Anything over about four hours is normally "
                            "split across sittings, and the chapter "
                            "boundaries are the splits"],
        ["The one sentence to hold", f'<b>{html.escape(nar["board"])}</b>'],
    ]
    chaps = table(["Chapter", "Lessons", "What it does"],
                  [[f'<b><a href="#c-{cid}">{html.escape(cid)}</a></b> '
                    f'{html.escape(ct)}',
                    " · ".join(lesson_link(x, ses, short=True) for x in cids),
                    f'{len(cids)} lessons'] for cid, ct, cids in fn["chapters"]])
    short = (md("**Half the time?** " + nar["short"])
             + room("", [nar.get("short_room", "")]))
    ways = table(["Way", "What it does", "Needs a model?", "Use it for"],
                 [[inline(f"**{w[0]}**"), inline(w[1]), inline(w[2]),
                   inline(w[3])] for w in T.WAYS])
    return (rows_table(rows)
            + '<h3>The chapters</h3>' + chaps + short
            + '<h3>Three ways to do any lesson</h3>'
            + '<p>The same three as every track. Way 1 is the default; the '
              'other two matter because a machine with no model configured can '
              'still do every lesson, and because "what actually changed?" is '
              'the question that comes up most.</p>' + ways)


def derived_capstone(fid: str) -> str:
    nar = G.FUNCTIONS[fid]
    out = ["<ol>"]
    for item in nar["capstone"]:
        out.append(f"<li>{inline(item)}</li>")
    out.append("</ol>")
    out.append(room("", nar.get("capstone_room", [])))
    return "".join(out)


def derived_pitfalls(fid: str) -> str:
    return table(["Pitfall", "What to do", "If you are running it for a room"],
                 [[f"<b>{inline(a)}</b>", inline(b), inline(c) if c else "—"]
                  for a, b, c in G.FUNCTIONS[fid]["pitfalls"]])


def derived_check(fid: str) -> str:
    rows = [[f"{i}. {inline(q)}", inline(a)]
            for i, (q, a) in enumerate(G.FUNCTIONS[fid]["quick_check"], 1)]
    return table(["Question", "Answer"], rows)


def derived_handover(fid: str, ses: dict) -> str:
    return table(["What you built", "Goes on to", "Where it is taken apart"],
                 [[inline(w), lesson_link(sid, ses), inline(how)]
                  for w, sid, how in G.FUNCTIONS[fid]["handover"]])


def derived_prework(fid: str, ses: dict) -> str:
    """Pre-work for a function that is not the first one.

    Track A's pre-work installs a machine. These five assume that happened,
    so repeating it would be a second copy of A0.0 to keep in step. What they
    need instead is the checkpoint: the tree as it stood at the end of the
    previous function, which is the thing a reader joining mid-curriculum does
    not have.
    """
    first = functions()[fid]["ids"][0]
    items = [
        f'A working lab from Track A. If the doctor is clean you are ready: '
        f'`python3 scripts/doctor.py`, or `python scripts\\doctor.py` on '
        f'Windows.',
        f'The application as it stood when this track starts, which you do '
        f'not need to have built yourself: '
        f'`python3 scripts/checkpoint.py --at {first} --out work/{fid.lower()}` '
        f'writes the tree with everything taught up to here and nothing taught '
        f'after.',
        f'The skills linked into your agent: '
        f'`python3 scripts/install_skills.py --all --lessons {fid}`.',
        f'If you have not done Track A, read '
        f'{lesson_link("A0.1", ses)} first — the nine words are assumed '
        f'everywhere in this track.',
    ]
    return (md("This track is about a system Track A builds. You do not "
               "have to have built it — a checkpoint writes it for you — but "
               "you do need it on disk.")
            + "<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items)
            + "</ul>")


OPEN_ALL = '<p class="noprint"><button type="button" class="btn alt openall">Open all lessons</button></p>'

DERIVED_INDEX = [
    ("glance", "How to work through it"),
    ("prework", "Before you start"),
    ("framing", "The idea the whole course hangs off"),
    ("labs", "Chapter by chapter, lesson by lesson"),
    ("capstone", "Capstone"),
    ("check", "Quick check"),
    ("handover", "Where this goes next"),
    ("pitfalls", "Pitfalls, and what to do"),
    ("prompts", "Prompt bank"),
    ("glossary", "Glossary"),
]


def derived_page(fid: str) -> str:
    """One course guide for a function whose per-lesson detail is derived."""
    ses, fns, facts = sessions(), functions(), measure()
    fn, nar = fns[fid], G.FUNCTIONS[fid]
    detail = (
        '<div class="wrap sheethead"><h2>Lesson by lesson</h2><p class="deck">The detail behind this '
        'guide, for working through it alone or teaching it to others.</p><p class="acts noprint">'
        f'{PDF.format(mode="full", label="Save the full guide as PDF")}</p></div>'
        # The honesty note stays on the page, not only in the source: the
        # difference between a verified output and a skill's own example is
        # what a reader is entitled to know before relying on it in a room.
        + sheet(runsheet_open(fid), DERIVED_INDEX, [
            sec("glance", "How to work through it", derived_glance(fid, fns, ses, facts)),
            sec("prework", "Before you start", derived_prework(fid, ses)),
            sec("framing", "The idea the whole course hangs off",
                "".join(md(x) for x in nar["framing"]),
                "Read this before the first lesson. A taught session opens with "
                "it; alone, read it and move on."),
            sec("labs", "Chapter by chapter, lesson by lesson",
                OPEN_ALL + derived_chapters(fid, fns, ses),
                "Each lesson's risk, control, days, measure and skill — and, "
                "folded, what that skill prints."),
            sec("capstone", "Capstone", derived_capstone(fid)),
            sec("check", "Quick check", derived_check(fid),
                "Cover the answer column, or use any three with a room."),
            sec("handover", "Where this goes next", derived_handover(fid, ses)),
            sec("pitfalls", "Pitfalls, and what to do", derived_pitfalls(fid)),
            sec("prompts", "Prompt bank", prompts()),
            sec("glossary", "Glossary", glossary()),
        ]))
    n_ch = len(fn["chapters"])
    return guide_shell(
        f"Course guide: {TRACKS[fid][0]}",
        f"{count(len(fn['ids']))} in {n_ch} chapter{'' if n_ch == 1 else 's'}: every risk, control, "
        f"measure and skill, for studying alone or running it for a room.",
        brochure(fid, ses) + detail + pager(fid))


def pager(fid: str) -> str:
    """Previous and next track, so the six guides read as a sequence."""
    order = list(functions())
    i = order.index(fid)

    def side(k: int, word: str) -> str:
        if not 0 <= k < len(order):
            return "<span></span>"
        return (f'<a href="function-{order[k].lower()}.html"><span>{word} guide</span>'
                f'{TRACKS[order[k]][0]}</a>')
    return ('<div class="wrap noprint"><nav class="pn" aria-label="Guides">'
            f'{side(i - 1, "Previous")}{side(i + 1, "Next")}</nav></div>')


def index_page() -> str:
    """The six guides as cards, then what the commons as a whole is for.

    Filled from the site's own statements: the account of the problem and of
    what the tracks teach, the six blurbs, and counts measured from the tree.
    """
    ses, fns = sessions(), functions()
    profs = {fid: profile(fid, ses) for fid in fns}
    total = sum(p["lessons"] for p in profs.values())
    n_skills = len({ref for sid in ses for ref, _ in audits_of(sid)})
    cards = ""
    for fid, p in profs.items():
        img, alt, _ = CH.TRACK_ART[fid]
        n_ch = p["n_chapters"]
        cards += (f'<article><a href="function-{fid.lower()}.html">'
                  f'<img src="../assets/art/{img}.jpg" alt="{alt}" loading="lazy"><h2>{TRACKS[fid][0]}</h2>'
                  f'<p>{inline(G.INDEX_BLURB[fid])}</p><p class="meta">For: {TRACKS[fid][2]}</p>'
                  f'<p class="meta">{count(p["lessons"])}, {n_ch} chapter{"" if n_ch == 1 else "s"}</p></a></article>')
    main = "".join([
        '<div class="wrap brochure"><div class="phead" id="cover"><h1>Course guides</h1>'
        '<p class="deck">One guide for each track: what you’ll learn, how long it takes, and how to '
        f'teach it to a team.</p><p class="acts noprint">{PDF.format(mode="brochure", label="Save as PDF")}</p></div>'
        f'<div class="three" id="guides">{cards}</div>',
        grp("overview", "Overview", cols([
            ("The problem", '<p>Breakout time — how long it takes an '
             'attacker to get from first access to moving sideways — is now '
             '<b>29 minutes</b>. The fastest on record is <b>27 seconds</b>. Most '
             'security work is still done more slowly than that: architecture '
             'reviewed every few months, alerts read one at a time, controls '
             'checked once a year.</p>'),
            ("The solution", '<p>Six tracks. The first builds an agentic '
             'system, and the other five each take one part of a security '
             'organisation — architecture and infrastructure, application '
             'security, offensive security, the SOC and governance — and teach how '
             'that work changes when agents do it. You also learn how to secure '
             'the AI itself.</p>'),
            ("How you know it worked", '<p>Every lesson answers three '
             'questions in order: Day 0, why this is worth doing; Day 1, the thing '
             'you build; Day 2, the number that tells you next quarter that it '
             'still works.</p>')], 3)),
        grp("included", "What’s included", cols([
            ("Lessons and skills", ul([
                f"{total} lesson pages: the risk, the control, and the three days",
                f"{n_skills} skills you run on your own computer",
                "Every lesson can be done three ways"])),
            ("In each guide", ul([
                "Each lesson’s risk, control, three days and measure",
                "A capstone, a quick check, and the pitfalls",
                "A prompt bank, a glossary, and blocks for running it as a session"]))], 2)),
        "</div>"])
    return guide_shell("Course guides", f"A guide for each of the {len(fns)} tracks: {total} lessons, "
                       "for studying alone or running a session.", main)


# ------------------------------------------------------------------ the gate

def consistency(ses: dict) -> list[str]:
    """Checks that a lesson cannot be dropped from, or lost by, this guide."""
    bad = []
    fn_a = sorted(sid for sid in ses if sid.startswith("A"))
    scheduled = [sid for m in T.MODULES for sid in m[2]]

    for sid in scheduled:
        if sid not in ses:
            bad.append(f"MODULES schedules {sid}, which the curriculum does "
                       f"not carry")
    dupes = [x for x in set(scheduled) if scheduled.count(x) > 1]
    for sid in sorted(dupes):
        bad.append(f"MODULES schedules {sid} more than once")
    for sid in fn_a:
        if sid not in scheduled:
            bad.append(f"{sid} is a Track A lesson and no module teaches it")
        if sid not in T.LABS:
            bad.append(f"{sid} has no LABS entry — no prompt, no expected output")
    for sid in T.LABS:
        if sid not in ses:
            bad.append(f"LABS has {sid}, which the curriculum does not carry")

    # Every lesson id any guide links to must exist, wherever it is named. A
    # reader following a dead link mid-session has no way to recover, and a
    # rename is exactly what breaks one.
    cited = [sid for o in T.OUTCOMES for sid in o[1]]
    cited += [sid for _, sid, _ in T.HANDOVER]
    cited += [sid for _, sid in T.ROLE_STARTS]
    for fid, nar in G.FUNCTIONS.items():
        cited += [sid for o in nar["outcomes"] for sid in o[1]]
        cited += [sid for _, sid, _ in nar["handover"]]
        cited.append(nar["entry"])
    for sid in cited:
        if sid not in ses:
            bad.append(f"a cited lesson id does not exist: {sid}")

    # B to F: every track needs narrative, every chapter needs an entry,
    # and no narrative may name a chapter the curriculum does not carry. A
    # chapter with no entry renders as a bare heading over its lessons, which
    # is how the reader finds out the guide was not finished.
    fns = functions()
    for fid in fns:
        if fid == AUTHORED:
            continue
        if fid not in G.FUNCTIONS:
            bad.append(f"Function {fid} has no narrative in guides.py")
            continue
        chapters = {cid for cid, _, _ in fns[fid]["chapters"]}
        written = set(G.FUNCTIONS[fid]["chapters"])
        for cid in sorted(chapters - written):
            bad.append(f"{cid} is a chapter of Function {fid} and guides.py "
                       f"has no narrative for it")
        for cid in sorted(written - chapters):
            bad.append(f"guides.py has narrative for {cid}, which is not a "
                       f"chapter of Function {fid}")
    for fid in sorted(set(G.FUNCTIONS) - set(fns)):
        bad.append(f"guides.py has narrative for Function {fid}, which the "
                   f"curriculum does not carry")
    for fid in sorted(set(G.INDEX_BLURB) ^ set(fns)):
        bad.append(f"INDEX_BLURB and the curriculum disagree about Function "
                   f"{fid}")

    # A skill whose SKILL.md lost its contract or its example would render a
    # lesson block with the command and nothing about what it does.
    for fid in fns:
        if fid == AUTHORED:
            continue
        for sid in fns[fid]["ids"]:
            for ref, _ in audits_of(sid):
                if not contract_keys(ref):
                    bad.append(f"{sid}: skills/{ref} has no parseable output "
                               f"contract, so its guide block cannot say what "
                               f"the run must produce")
                if not example_run(ref):
                    bad.append(f"{sid}: skills/{ref} has no example run, so "
                               f"its guide block cannot say what it prints")
    return bad


def chapter_link_problems(want: dict) -> list[str]:
    """The guides are reached from the menu, and from nowhere inside a lesson.

    Every chapter used to open with a link to its place in the guide — the
    first lesson page, the lessons index heading, the chapter doc — and readers
    took it as the next step instead of the lesson in front of them. The guides
    are now linked from the menu and footer only, so this refuses a lesson page,
    a lab page, the lessons index or a chapter doc that links into one from its
    own content. It still
    checks every chapter has its `ch-<id>` anchor in its guide, because the home
    page and the guides' own curriculum cards rely on it.
    """
    bad = []
    pages = {f.name: t for f, t in want.items() if f.parent == GUIDE}
    for fid, fn in functions().items():
        for cid, _, _ in fn["chapters"]:
            if f'id="ch-{cid}"' not in pages.get(f"function-{fid.lower()}.html", ""):
                bad.append(f"chapter {cid} has no ch-{cid} anchor in its guide")
    into = re.compile(r'href="[^"]*guide/(?:function-[a-f]|index)[^"]*\.html')
    # The shared menu and footer carry one link to the guides, on every page.
    # That is where a reader looks for a different part of the site; inside the
    # lesson is where it was taken for the next step.
    furniture = re.compile(r"(?s)<header class=\"top.*?</header>|<footer>.*?</footer>")
    for d in ("lessons", "lab"):
        for f in sorted((ROOT / "site" / d).glob("*.html")):
            if into.search(furniture.sub("", f.read_text())):
                bad.append(f"site/{d}/{f.name} links to a course guide outside "
                           f"the menu and footer")
    for f in sorted((ROOT / "curriculum").glob("track-*.md")):
        if "cybercommons.ai/guide/" in f.read_text():
            bad.append(f"curriculum/{f.name} links to a course guide; the "
                       f"guides are linked from the site's menu only")
    return bad


GUIDE_SECTIONS = ["cover", "overview", "learn", "curriculum", "who", "included"]
INDEX_SECTIONS = ["cover", "guides", "overview", "included"]


def page_shape_problems(want: dict) -> list[str]:
    """Every guide has its sections, once each and in order.

    The brochure half prints on two or three A4 pages and the index on two.
    This does not count printed pages, which needs a browser CI cannot rely on;
    it stops a section being dropped or added without anybody noticing the PDF
    changed. After changing one, print it and look.
    """
    bad = []
    for f, text in want.items():
        if f.parent != GUIDE or f == RUNSHEET:
            continue
        need = INDEX_SECTIONS if f.name == "index.html" else GUIDE_SECTIONS
        got = [x for x in re.findall(r' id="([^"]+)"', text) if x in need]
        if got != need:
            bad.append(f"{f.name} has the sections {got}, and is meant to have {need}")
    return bad


def redirect_stub() -> str:
    """The page's former address, as a generated redirect rather than a 404.

    It is generated rather than hand-written so `--check` covers it: a
    hand-written file in a directory nothing regenerates is the category of
    artefact this repository distrusts. It carries a visible link as well as
    the meta refresh, because a refresh a browser blocks must still leave
    something clickable.
    """
    url = "../guide/function-a.html"
    return ('<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">'
            f'<meta http-equiv="refresh" content="0; url={url}">'
            f'<link rel="canonical" href="{url}">'
            '<title>This page has moved | Cyber Commons</title>'
            '<meta name="robots" content="noindex"></head><body>'
            f'<p>This page is now the <a href="{url}">course guide</a>.</p></body></html>\n')


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="non-zero exit if any committed page has drifted")
    a = ap.parse_args()

    problems = consistency(sessions())
    for p in problems:
        print(f"::error::course guide: {p}", file=sys.stderr)
    if problems:
        print(f"\n{len(problems)} problem(s) in scripts/exercises/")
        return 1

    want = {OUT: page(), RUNSHEET: runsheet_page(), MOVED: redirect_stub(),
            GUIDE / "index.html": index_page()}
    for fid in functions():
        if fid != AUTHORED:
            want[GUIDE / f"function-{fid.lower()}.html"] = derived_page(fid)

    stale = [f for f, text in want.items()
             if (f.read_text() if f.is_file() else "") != text]

    if a.check:
        links = chapter_link_problems(want) + page_shape_problems(want)
        for l in links:
            print(f"::error::course guide: {l}", file=sys.stderr)
        if links:
            return 1
        if stale:
            for f in stale:
                print(f"::error::{f.relative_to(ROOT)} is stale — run "
                      f"python3 scripts/build_guide.py", file=sys.stderr)
            return 1
        print(f"{len(want) - 1} course guide page(s) current "
              f"({len(T.LABS)} authored labs in Track A, "
              f"{sum(len(f['ids']) for k, f in functions().items() if k != AUTHORED)} "
              f"derived in B-F), and so is the redirect at the old address")
        return 0

    for f, text in want.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    for f in sorted(want, key=lambda x: str(x)):
        print(f"wrote {f.relative_to(ROOT)} — {len(want[f]):,} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
