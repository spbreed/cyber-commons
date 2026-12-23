# CLAUDE.md — working in this repository

The operational entry point for any agent or person changing this repo. It is
the authority on **what not to hand-edit, what to run before shipping, and what
to check after**. Two documents go deeper and are linked rather than restated:

- [LESSON_DESIGN.md](LESSON_DESIGN.md) — the authoring contract for a lesson
- [README.md](README.md) — what the commons is, for a reader rather than a builder
- [LIGHTBOARD.md](LIGHTBOARD.md) — a per-lesson script to record from. **Generated** by
  `build_lightboard.py` from the lesson sources; never hand-edit it

If those and this file disagree, this file is wrong: it is the one that goes
stale. Fix it.

---

## 1 · What is in here

Two subsystems share one repository. They are unrelated in code and both are
real work; knowing which you are in is the first thing to establish.

| | what it is | lives in |
|---|---|---|
| **Cyber Commons** | a 149-lesson curriculum on securing agentic AI, plus the static site at [cybercommons.ai](https://cybercommons.ai) | `scripts/`, `skills/`, `site/`, `curriculum/`, `cybertravels/` |
| **vulnbench** | a benchmark that scores an AI security harness's findings against ground truth | `labs/b2.10-eval-harness/` |

Most of this file is about the first. §8 is the second, and its rules are not
optional — several of them are about not fabricating a benchmark result.

---

## 2 · The mental model of the curriculum

**One system, built once and then taught five ways.** Everything is grounded in
**CyberTravels**, a corporate travel company whose product is an agentic
platform of four agents — a workflow agent that books and refunds, a retrieval
advisor, a coding agent, and a file-system agent reading vendor documents. Alex
is the engineer who shipped it. **Function A sets the reader's machine up and
builds that platform**; the five that follow ask different questions of the
thing the reader now owns:

| | function | asks |
|---|---|---|
| A | Getting Started — Building Agentic AI | how do I set up, and how is it built |
| B | Securing AI Architectures | what can go wrong here, and what closes it |
| C | Application Security with an AI SDLC | how do we review its code, at its speed |
| D | Agentic Evaluation and Red Teaming | can we break it before somebody else does |
| E | The Agentic SOC | would we see it happening, and could we stop it |
| F | AI Governance for Agentic Systems | who signed off, and can they still evidence it |

The letters run in reading order and there is no gap: `A0.0` is the dev
environment and IDE setup and how to use the commons, on one page, `A0.1` is the
nine words for an agent (harness to multi-agent), and `A1.0` starts building. The function that was lettered `G` while it was bolted on the front
is simply `A` now, and every other function moved one letter down.

`cybertravels/` is the running application those lessons build, one increment
at a time. It is **not** a fixture to read: `scripts/checkpoint.py --at <id>`
writes the tree as it stood at the end of any lesson, so a reader joining at
B3.5 gets everything up to it and nothing after. §5 rows 11 and 12 are the
gates that keep that true.

Current shape, measured rather than typed — `check_claims.py` fails CI when any
count in the docs drifts from the tree, this line included:

    149 lessons · 16 chapters · 6 functions · 140 skills

**A lesson is two artefacts, not one.** The page (prose, rendered from source)
and the skill (`skills/<area>/<name>/SKILL.md` plus its script — the procedure).
The page embeds the skill verbatim at build time (except where
`PROCEDURE_NOT_SHOWN` in `scripts/exercises/layout.py` says otherwise, with its
reason: A0.0) and prints the command that
runs it; there is never a second copy of the procedure to correct. Every
lesson adds a third, thin one: the skill a learner *picks* in their own agent
(`lesson-skills/`), which teaches, runs `scripts/lesson.py` and reads back what
happened, and calls the audit skill rather than repeating it (§3).

---

## 3 · Sources of truth, and what is generated

**Edit the left column. Never hand-edit the right column — it is overwritten.**

| source of truth | generates |
|---|---|
| `site/data/curriculum.json` — structure: functions → tracks → sessions | everything below |
| `scripts/exercises/` — lesson bodies, framing, grounding, days, anchors | the lesson pages |
| `scripts/exercises/repo.py` — owner, repo and the **published branch** | every link a lesson renders into this repository |
| `skills/<area>/<name>/` — `SKILL.md` and its script | the procedure a lesson runs |
| `scripts/exercises/lessonskills.py` — a lesson's skill name, and which audits it runs | the run block on a page (`build_site.lesson_skill_block`) and in a chapter doc (`build_curriculum.lesson_run`); it is derived, not typed |
| `curriculum/frameworks.json` — OWASP / ATLAS / NIST / EU AI Act mapping | the labels on a page |
| | `site/lessons/*.html` |
| `scripts/exercises/home.py` — the front page's copy, each track's name and each chapter's second line | `site/index.html` and `site/lessons/index.html` (All lessons), from `build_site.py` |
| `scripts/exercises/articles.py` — the articles | `site/articles/`, from `build_site.py` |
| `scripts/exercises/shell.py` — the head, menu and footer | the top and bottom of every page |
| | `curriculum/track-*.md`, `curriculum/README.md` |
| | `site/assets/diagrams/*.svg` |
| | `LIGHTBOARD.md` |
| | `lesson-skills/*` — the skill a learner picks to do a lesson, from `build_lesson_skills.py` |
| `scripts/exercises/guide_a.py` — the teaching notes for Function A | `site/guide/function-a.html` (the guide) and `site/guide/function-a-run-sheet.html` (the run sheet, for teachers), from `build_guide.py` |
| `scripts/exercises/lab_a.py` … `scripts/exercises/lab_f.py` — the hands-on steps for every function, one module each: lanes, arrows, plain lines, the Python each step runs and what it prints. `scripts/exercises/labs.py` lists which functions are taught as labs, and every script asks it | `site/lab/` — an index and one page per lesson (`A1.4.html`), plus `py/<hash>.py` (every checkpoint's files, each stored once by hash; a page embeds its own tree and fetches only those), from `build_lab.py` |
| `scripts/exercises/guides.py` — the chapter notes for B–F, plus the intro and overview video narrative | `site/guide/function-{b…f}.html`, `site/guide/index.html`, the redirect at `site/teach/`, and the INTRO and OVERVIEW scripts in LIGHTBOARD.md |

`site/index.html` is **generated**, all of it, from `scripts/exercises/home.py`,
the curriculum and the newest entry in `scripts/exercises/articles.py`. It was hand-written with
marked gaps once, and the counts typed outside the marks drifted twice. The menu
is the same on every page (`scripts/exercises/shell.py`): Chapters, Articles, All lessons, Course
guides. **A link to a course guide belongs in that menu and the footer, never
inside a lesson**, where readers took it for the next step. There is no
newsletter form, because no service is connected to one; do not add a form that
sends nowhere. A search box needs a script, so without one it is not shown and
every lesson is still on the page. A lesson's list of its chapter's lessons is a
`<details>` that starts folded on a phone. A video appears only once it is
registered in `videos.json`: an empty player is not published.

An article is written by hand in `scripts/exercises/articles.py`. The titles of the lessons it
links to and its reading time are derived. Each outside claim links to its
source where it is made, and again in the list at the end.

`site/guide/` holds generated pages that are **not** lessons. Each guide has six
sections (the title and its facts, overview, what you will learn, chapters, who
it is for, what is included), and then, for B to F, the same track *lesson by
lesson*, each lesson folded to one line. Function A's lesson-by-lesson half is
its own page, the run sheet, addressed to teachers. Every field is filled from
something already on the site (Day 0/1/2, the outcomes, the chapter notes,
counts measured from the tree). **It carries no pricing, dates, instructors,
contact details, certificate or support promises, because none of those exist
here** — do not add one to fill a gap the format leaves. *Save as PDF* is the
print rules in `site/assets/guide.css`; no PDF file is committed, because one
would go stale and nothing in CI could regenerate it without a browser. On A4 the
index is two pages and a guide's first half two or three. Print real ones with
headless Chromium after changing a guide — `--check` only holds the sections and
their order. They cannot live in `site/lessons/`: `build_site.py` prunes any
`*.html` there that is not a current lesson page, so a guide put there is deleted
by the next build.
`site/teach/` is the course guide's former address and now holds nothing but a
**generated** redirect to it — generated rather than hand-written so `--check`
covers it, because a hand-written file in a directory nothing regenerates is
exactly the artefact this repo distrusts.

### Where a given thing lives

| to change… | edit |
|---|---|
| a lesson's title, risk, control, lab line | `site/data/curriculum.json` |
| the concept, the steps, "your turn" | `scripts/exercises/track_*.py` |
| the hook or the ASCII diagram | `scripts/exercises/framing*.py` |
| the "what it covers" paragraph | `scripts/exercises/about*.py` |
| the CyberTravels grounding line | `scripts/exercises/cybertravels.py` |
| Day 0 / 1 / 2 | `scripts/exercises/days.py` |
| the metrics a lesson says to measure | `scripts/exercises/metrics.py` |
| which sections a lesson renders | `scripts/exercises/layout.py` |
| a Function E or F anchor line | `scripts/exercises/anchors.py` |
| the procedure itself | `skills/<area>/<name>/` |
| a lesson's skill name | `scripts/exercises/lessonskills.py` |
| a chapter page's name, introduction and lesson groups | `scripts/exercises/chapters.py` (order and counts come from `curriculum.json`) |
| the colours and type of every page | `site/assets/commons.css`, then `site/assets/home.css` for the home page and articles and `site/assets/guide.css` for the course guides |
| the home page's words, or which lessons it features | `scripts/exercises/home.py` |
| an article | `scripts/exercises/articles.py` |
| the menu or the footer | `scripts/exercises/shell.py` |
| the colours inside lesson diagrams | `scripts/exercises/diagrams.py` |
| Function A's course guide — the prompt, the question after it, the pitfalls | `scripts/exercises/guide_a.py` (narrative only; every number on that page is measured). Each lab holds two note lists: `notes` for every reader, `teach` for the room-only half |
| a B–F course guide — the chapter arc, the outcomes, the pitfalls | `scripts/exercises/guides.py`. **Per-lesson detail there is derived, not written**: risk/control/lab from `curriculum.json`, days from `scripts/exercises/days.py`, the measure from `scripts/exercises/metrics.py`, the anchor from `scripts/exercises/anchors.py`, and each skill's own contract and committed example run from its `SKILL.md` |
| the intro video or a course-overview video script | `scripts/exercises/guides.py` — `INTRO` and `OVERVIEW` (the overviews are hand-written for the ear, and `build_lightboard.py` fails on a dash, bracket or over-long sentence) |

### The build order

Dependencies run downhill. After changing a source, run from its row down:

```bash
python3 scripts/render_diagrams.py     # emitted DOT    -> site/assets/diagrams/
python3 scripts/build_curriculum.py    # curriculum.json-> curriculum/track-*.md + README
python3 scripts/build_site.py          # everything     -> site/index.html, site/lessons/, site/articles/
python3 scripts/build_lightboard.py    # lessons        -> LIGHTBOARD.md
python3 scripts/build_guide.py         # lessons+app    -> site/guide/ (8 pages)
python3 scripts/build_lab.py           # lab_a.py + checkpoints -> site/lab/
```

`site/lab/` is **every lesson, hands on**: `index.html` lists the chapters,
`B1.html` is a chapter and `B1.2.html` a lesson, with the chapter's lessons down
the left. The parties in a lesson are lanes with each step an arrow between two
of them, and each step has its own Run button (running one runs any earlier step
first). Every step is real Python run by
Pyodide in the reader's browser, against CyberTravels **as it stood at the end
of that lesson** — the bundle is `checkpoint.py --at` for each lesson, files
stored once by hash. Nothing on it is a recording: if Python cannot start the
page says so and prints nothing. **No step asks a model anything**; where a
lesson is about what a model proposes, the reader types the proposal, because a
canned model answer is the substitution §4 forbids. Each lesson's *On your
computer* tab stands on its own: clone, link the skill, ask the agent or run
`lesson.py`, then, folded, the steps as one downloadable lab.py with what it
prints and the skill to copy. `build_lab.py --check` runs that lab.py in a fresh
checkpoint exactly as the tab says. **The lab page is the lesson.** A function listed in
`exercises/labs.py` has no lesson pages any more: `site/lessons/<id>.html` are
generated redirects to the lab, and the lesson's
own parts — why it matters, risk and control, the idea, Day 0/1/2, your turn,
the chapter bridge, and the walkthrough where the lab does not already run it —
sit around the lab, open and in this order: why it matters, risk and control, the
lab, the idea, Day 0/1/2 (headed *What to measure* where only Day 2 is left),
your turn, the bridge. **Only the longer *Step by step* walkthrough is folded**,
and in the setup lesson even that is open. `check_lessons.py` holds the order and
refuses a part hidden in the fold. A paragraph mostly repeating what is above it
(70% of its content words already seen, including the lab's own step lines) is
dropped by `build_lab._dedupe`; the first two parts, *Your turn* and the bridge
are exempt.
What the lab already shows (the steps' code and output, the skill, "what you
just proved") is not repeated. `check_lessons.py`, `check_clarity.py` and
`checkpoint.py --check` read the lab page for those functions; reading the
redirect would pass them on no words. Chapter B1 adds no code, so its labs run
the defects planted in the A2.5 tree for real (IDOR, SQL injection, `eval`,
unlabelled retrieval and peer messages) and then check whether the control
that closes each exists yet; B2 and B3 exercise the control each lesson adds.
Nothing in a lab reaches the network or a shell. Pyodide and PyJWT are pinned by exact URL; `ssl` and `sqlite3` are
loaded separately because Pyodide ships them unvendored, and without `ssl`,
`import jwt` fails and every identity step refuses for a false reason.

`build_site.py` renders the lesson body from `scripts/exercises/` directly, and
embeds the skill's own `SKILL.md`. Prose lived in two places once, and the
generated copy was the one nobody could correct — hence one source, always.

### Installing the skills

The skills are a **central store with symlinks**, not copies. `skills/<area>/<name>/`
is the only copy that exists; every agent CLI gets a link to it:

```bash
python3 scripts/install_skills.py --all     # claude, codex, gemini, cursor, opencode, goose
python3 scripts/install_skills.py --list    # what is linked where
python3 scripts/install_skills.py --all --uninstall   # every link, gone
```

`scripts/doctor.py` is the reader-facing counterpart: it checks the machine
somebody is actually sitting at — python and its version, git, the clone, a
writable `work/`, whether a model is reachable, PyJWT, and which skill-link
folders exist — and prints the fix for the platform it is running on. It exits 0
when nothing *required* is missing, because way 3 of every lesson needs no model
and telling that reader "broken" would be false. A0.0 step 3 runs it.

It catches `BaseException` around `import jwt` on purpose: a broken
`cryptography` wheel raises pyo3's `PanicException`, which does not inherit from
`Exception`, and a doctor that dies with a traceback while diagnosing a
traceback is worse than no doctor.

**A lesson is also a skill you pick.** `lesson-skills/<name>/` holds one skill
per lesson (`a0-0-set-up-your-computer`), generated by
`build_lesson_skills.py`. It teaches the idea, runs `scripts/lesson.py` — which
gets that lesson's CyberTravels checkpoint, runs its tests and its audit, and
prints a five-heading readback, the fifth being questions only the learner can
answer — and reads the result back. It calls the audit
skill under `skills/` and never copies it: eighteen audits serve two or three
lessons each, so an audit cannot be named for one lesson. Link them with
`--lessons`:

```bash
python3 scripts/install_skills.py --all --lessons A0.0   # one lesson (or A, A1, all)
python3 scripts/install_skills.py --tool copilot --lessons A   # .github/skills in this repo
python3 scripts/install_skills.py --tool agents --lessons A    # .agents/skills: Codex, Cursor, Copilot
```

On Windows a failed symlink falls back to a directory junction, which needs no
Developer Mode and is still a link, not a copy.

A copy is a fork with a friendly name: fix a skill once and the other copies
keep the bug while still loading, still validating and still answering. The
installer flattens `<area>/<name>` to `<name>`, which is the agentskills.io
rule, and **refuses** if two areas ever claim one name rather than silently
dropping one.

---

## 4 · Style guide

### Prose

The full contract is [LESSON_DESIGN.md](LESSON_DESIGN.md); these are the rules
that are enforced or that get broken most.

- **Same sections, same order — and only the ones the lesson has.** Risk and
  Control · Use case relevance (a scene, not a summary) · What this lesson is +
  Day 0/1/2 · The framework and how it works · In CyberTravels · Real time
  execution as skill · What you just proved · Your turn · Where this leaves
  you. Each has a fixed colour and icon so the shape of a page is learnable.
  **Which of them a lesson renders is declared in
  `scripts/exercises/layout.py`, with the reason for every omission** — and
  `check_lessons.py` checks it from both sides, so a section cannot render
  empty and prose cannot survive for a section that no longer renders. The
  dev-environment page carried a Risk reading *a reader clones the repository
  and leaves*; three sections on it were a form being filled in.
- **One conclusion per page.** What a run produces is stated once, in "What you
  just proved". A second *Expect* box used to render from `labs.json` below
  the chapter bridge: on 59 of 133 pages it repeated the section above it, 35
  of them word for word, and on four it described a different lesson. The
  field is gone, and so is the file that held it.
- **Day 2 in prose, and again as metrics somebody can take.** Each lesson
  with a Day table declares its measures in `scripts/exercises/metrics.py` as
  `(what to measure, denominator or target)`, rendered under the table. The
  second half is required: a count with no denominator is the failure this
  curriculum spends six functions on, and a Day 2 sentence cannot be lifted
  into a dashboard or compared with last quarter.
- **Day 0, Day 1, Day 2 on every lesson about the system** — 148 of the 149.
  Why it matters, what you build, the number that says it worked. Day 2 names a
  real number where the lesson produces one and says what you count instead
  where it does not. Never invent one. The setup lesson carries no Day
  table; its Day 2 once read "Nothing is computed here".
- **The framework before any code.** Teaching the how before the why is the most
  common way a good lesson lands badly. `check_lessons.py` enforces the order.
- **Grounded in CyberTravels.** One system, every lesson about the system. A
  sharper example is not worth the reader holding a second system. The
  setup lesson is about the reader's own machine and carries no grounding.
- **A chapter bridge names the chapter that actually follows it.** Checked
  against the curriculum's order: A0's said "Next → B1.0" after the renumber
  put A1 and A2 in between. Sixteen bridges were also written, checked for
  existing, and rendered on no page at all, because nothing ever set the flag
  that gates them.
- **Chapters cited by id, never by number.** "Chapter E3", not "Chapter 11" —
  the number is an ordinal that is rendered nowhere and goes stale on insert.
- **No weekday as a stand-in for "at any time"**, no culture-specific idiom.
  `check_clarity.py` reads the rendered page and fails on both. This caught
  "a system that changed on Tuesday" twice.
- **Counts are measured, not typed.** Any number in the docs is checked against
  the tree by `check_claims.py`.

### Code

- **Standard library only** in anything a lesson runs. There is nothing to
  `pip install`; the one dependency is a model.
- **Two ways to reach one.** A signed-in `claude` CLI on the PATH answers with
  **no API key and no endpoint** — the first version of this runtime assumed an
  HTTP endpoint was the only route, which was wrong and made the whole
  curriculum look like it needed a key. `OPENAI_BASE_URL` still wins when set.
- **Every skill is executed by a model.** The script is the harness, not the
  procedure: it assembles the fixture, hands the model that skill's own
  `SKILL.md` body and output contract, and validates the reply against the
  same contract. Documentation and prompt are the same bytes, so they cannot
  disagree.
- **Nothing is ever substituted for a model's answer.** `ask()` raises rather
  than falling back, and `backend()` raises `NoModelConfigured` when there is
  no endpoint. A canned answer returned in a model's place is the one failure
  nothing downstream can catch — it has the right shape and passes the
  contract.
- **Deterministic where it is ours.** A model is not deterministic and the
  repository no longer pretends otherwise. `check_determinism.py` checks the
  harness — ordering, formatting, seeding, and that the no-model refusal does
  not vary across hash seeds.
- **A skill declares an output contract** and carries a script. `check_skills.py`
  validates the shape; `test_skills.py` runs every script with the model
  variables stripped and requires it to exit 2 *having said why*.
- **Comments say why, not what.** The codebase leans on this heavily: nearly
  every guard in `scripts/` carries the failure it exists to prevent. Keep that
  up — it is what stops the next person deleting a gate they do not understand.

### Visual

- White ground. Every page uses **EB Garamond** for headings and prose,
  **Hanken Grotesk** for labels and controls, **IBM Plex Mono** for code
  (`site/assets/commons.css`). `site/assets/lesson.css` is the old design; only
  `build_site.lesson_page` uses it, for a function that has no labs, and today
  every function has them.
- Readers see **track**; the code and these docs say **function** for the same
  thing.
- Cyan `#0e7490` is the interactive/commons hue. **Amber `#a16207` means exactly
  one thing in text, diagrams and controls — the adversary, or urgency.** The
  diagram vocabulary across every lesson reads it that way. The engraved
  illustrations in `site/assets/art/` are the exception: golden yellow is one of
  their background colours and means nothing.
- Never hide content behind JavaScript. Anything a script turns on
  is scoped to `html.js`, set by an inline head script, so a blocked or failed
  script leaves the page readable. A scroll reveal once was not, and the site
  read as down.

---

## 5 · Pre-deployment testing

Twenty-seven gates, in the order CI runs them. Each exists because of a specific
failure — a gate whose reason is written down does not get deleted by the next
person.

| # | gate | catches |
|---|---|---|
| 1 | `check_secrets.py` | a credential reaching the repo. Runs a self-test on shapes it must and must not match |
| 2 | `check_skills.py --check` | a skill missing its activation condition, procedure, example, failure modes, or a parseable output contract — and `skills/README.md`'s area table drifted from the tree it indexes, which it had on three rows and the total |
| 3 | `test_skills.py --check` | a skill that answers **without a model**. Runs each script with the model variables stripped: exit 2 with the refusal on stdout passes, exit 0 with output fails, and exit 2 with no explanation fails because the reader sees a broken repository rather than an unconfigured machine |
| 4 | `check_determinism.py --seeds 4` | non-determinism in **the harness** — ordering, formatting, seeding, and a no-model refusal that varies between runs. It does not and must not claim a model's findings reproduce |
| 5 | `install_skills.py --tool claude --dry-run` | two areas claiming one skill name. The install is flat, so a collision would silently drop one of them |
| 6 | `check_lessons.py --check` | the authoring contract: which sections a lesson renders and whether anything is behind them, Day 0/1/2, hook/diagram/concept, framework before code, chapter bridges and the chapter each one points at, E/F anchors, chapter numbering, and the `## N ·` section numbers a reader sees running 2, 3, 4 with no repeat and no gap. Also a dict key written twice in `scripts/exercises/`: Python keeps the last one silently, and that is how C2.1–C2.10 published openings and diagrams about other topics while the right ones sat in the same file |
| 7 | `check_register.py --check` | the incident register's 40 controls — **its ids are `C1.1`–`C10.4`, syntactically identical to lesson ids**, and a blind lesson rename corrupts them |
| 8 | `check_clarity.py --check` | weekday idioms and culture-specific phrasing, read from the rendered page |
| 8a | `check_readability.py --check` | a do-this-now instruction a beginner cannot follow: any single step sentence over 45 words, or a lesson whose step instructions average over 25. **It reads the `steps` only** — the concept sections are deliberately long-sentenced and a gate that flattened them would be switched off and deserve to be. Enforced on the functions in `ENFORCED`, which is `A` today because that is where it is met and where a reader with no background starts; the other 39 lessons print as a backlog on every run rather than turning CI red on arrival. Widen the set as each function is rewritten |
| 9 | `check_contrast.py --all --check` | text that is present, correct and invisible. Renders each page and measures foreground against the background actually painted behind it |
| 10 | `render_diagrams.py --check` | a diagram source that Graphviz or PlantUML will not lay out — which ships as an empty or smeared SVG behind a green build. With a model reachable it runs the skills and also checks the committed source is fresh; in CI, where there is no model and every skill refuses, it validates the committed sources and says freshness is not covered. It used to fail every CI run with "no skill emitted a diagram", which is a gate nobody keeps |
| 11 | `checkpoint.py --check` | a lesson checkpoint that no longer materialises. `cybertravels/` carries `step:` markers saying which lesson introduced each file and each block, so a reader can get the tree as it stood at any lesson. Checks the last checkpoint against the committed tree with a second implementation of the rule (a gate that asserts a function equals itself protects nothing), that every checkpoint parses, and that every `was` line is `#~`-commented — an uncommented one makes the committed application run the naive branch as well as the real one. It also refuses a region opened while another is still open: a missing `step:B3.10 end` once swallowed `class Budget:` whole, and every gate passed because what it ate still parsed |
| 12 | `checkpoint.py --run` | a checkpoint that parses and does not work. Materialises every checkpoint and runs its own `cybertravels/tests/smoke_test.py` — the suite grows as the lessons add controls and stages (10 assertions at A2.3, 21 at B2.8, 41 at B3.11, 76 at C2.18, 102 at D1.11, 130 at E5.6, 164 at F3.8) and every checkpoint has to pass the one it carries. Found two `was` branches in `db.audit` binding the wrong number of values whenever one of B2.7/B2.8 was applied and not the other; all of them parsed and A2.4 raised on the first INSERT. Needs PyJWT and skips cleanly without it |
| 13 | `check_labels.py --check` | `cybertravels/LABELS.md` naming a file or unit that is no longer in the tree, or a skill scoring recall against one. The skills hard-code those names on purpose — a key derived from a scanner is a description of the scanner — so a rename would otherwise make every recall number wrong with nothing failing. It also holds the **line numbers** in the SAST key inside the unit they name: two of them had drifted — `download_invoice` cited a blank line four lines above the function — and a key whose lines are wrong scores a model that reported the right place as wrong |
| 14 | `check_claims.py --check` | any count in the docs that has drifted from the tree |
| 15 | `check_claude_md.py --check` | **this file**, drifted from the repo — a script it names that does not exist, a gate it promises that CI does not run, a gate CI runs that it never mentions, a dead link |
| 16 | `check_docs.py --check` | **every other markdown file** — a broken relative link, a link to a retired lesson id, a `scripts/*.py` that does not exist, or the site cited at the old `github.io` host rather than `cybercommons.ai` |
| 17 | `build_curriculum.py --check` | a chapter doc in `curriculum/` stale against `curriculum.json` — fifteen committed files that nothing compared against their source until a clarity fix reached the site and not them |
| 18 | `check_repo_links.py --check` | a link into this repository pinning a branch that is not the published one. The branch lives in `scripts/exercises/repo.py`; it was spelled out longhand in nine files and one had drifted to `main`, which has never existed on the remote |
| 19 | `build_lightboard.py --check` | LIGHTBOARD.md stale against the lessons — a recording script for a lesson that no longer says that. It carries **three** kinds of script now: one `INTRO` for the home page, one `OVERVIEW` per function, **recorded with that function's course guide open** and walking the page in the order it runs (cover, overview, the facts under the title, outcomes, chapters, where to start), and one per lesson. The counts the intro speaks are measured, because the header's own lesson count was typed and said 134 while the tree carried 148 |
| 20 | `build_lesson_skills.py --check` | a lesson skill stale against the lesson it teaches, a `lesson-skills/` directory no lesson owns (it would still load and still answer), a skill whose description does not open with its lesson id, or one naming an audit that is not in `skills/` |
| 21 | `build_guide.py --check` | any of the **eight** course-guide pages drifted from the lessons, **or a link to a guide from inside a lesson, rather than from the menu**: every chapter used to open with one (the first lesson page, the lessons index, the chapter doc in `curriculum/`) and readers took it as the next step instead of the lesson, so a lesson page, a lab page, the lessons index or a chapter doc that links into a guide from its own content fails, a guide must have its sections in order, and every chapter must still have its `ch-<id>` anchor — a Function A lesson no module teaches, a lab with no prompt or no expected output, a chapter of B–F with no narrative (or narrative for a chapter that does not exist), a cited lesson id that does not exist, a skill whose `SKILL.md` lost the output contract or the example run a derived block needs, or any committed page (six guides, the index, the redirect at the old `site/teach/` address) stale against its source. **Function A's labs are hand-verified and B–F's are derived, on purpose**: sixteen outputs were checked by running them, and writing 133 more without running them would be inventing them. The pages say which they are showing |
| 21a | `build_lab.py --check` | a lab stale against `scripts/exercises/lab_a.py`, `scripts/exercises/lab_b.py` or the checkpoints, a step whose arrow names a lane that is not there, a `cmd` naming a script that does not exist — and **any Python step whose output has drifted**: it runs every step again with CPython, in a fresh checkpoint of its own lesson, and compares with the `expect` recorded from running it. Run from the repository root, `import cybertravels` silently meant the finished application, and A1.0's list of parts came back with six packages that do not exist until Function C — so it runs from inside the checkpoint. Writing it found A1.7's lesson calling `Budget.exhausted()`, which does not exist until Function B, and B2.3's narrowing rule, which no token can reach: the exchange only takes a token addressed to the orchestrator, so a delegated token is refused at the audience check first, and the smoke test passes because it accepts any refusal. Needs PyJWT, so CI runs it after gate 12 installs it |
| 22 | `check_rendered_markdown.py --check` | markdown source reaching the reader as literal text. 78 of 149 lesson pages were serving it — `**Anchor → E1.0.**` on fifty Function E/F pages, a grounding line printing its own backticks on 39, and list items cut in half at a source line break. Five causes, all in `build_site.py`: three emitters that escaped markdown instead of rendering it (the anchor blockquote, the CyberTravels grounding line, the lab line), a bold rule whose `[^*]+` could not span a nested `*emphasis*`, and list and blockquote loops that took one source line per block. It reads the **rendered page**, with `pre`/`code` exempt |
| 23 | `check_frameworks.py` | a framework label that is not real |
| 24 | `check_framework_links.py` | a framework label that links nowhere. `continue-on-error`: an upstream site being down must not hold the deploy |
| 25 | `build_site.py` | a page stale against its source. It rebuilds and warns rather than failing, so a forgotten rebuild never blocks a deploy |
| 26 | curriculum + videos data | `videos.json` naming a session id the curriculum does not carry |

Run the lot before pushing:

```bash
gates=(
  "check_secrets.py"                    "check_skills.py --check"
  "test_skills.py --check"              "check_determinism.py --seeds 4"
  "install_skills.py --tool claude --dry-run"
  "check_lessons.py --check"            "check_register.py --check"
  "check_clarity.py --check"            "check_readability.py --check"
  "render_diagrams.py --check"
  "checkpoint.py --check"               "checkpoint.py --run"
  "check_labels.py --check"
  "check_claims.py --check"
  "check_claude_md.py --check"
  "check_docs.py --check"               "build_curriculum.py --check"
  "check_repo_links.py --check"         "build_lightboard.py --check"
  "build_lesson_skills.py --check"       "build_guide.py --check"
  "build_lab.py --check"
  "check_rendered_markdown.py --check"
  "check_frameworks.py"                 "build_site.py --check"
)
for g in "${gates[@]}"; do
  echo "== $g"; python3 scripts/$g || echo "   ^^ FAILED"
done
```

`check_contrast.py` needs Chromium and skips cleanly without one — a missing
browser is not evidence of a broken page.

---

## 6 · Post-deployment verification

**A green deploy is not a working site.** Every item here is something that has
actually gone wrong.

1. **Did the `deploy` job even start?** A green `build` is not a deploy. If
   `deploy` fails in **one or two seconds with no runner, no steps and no
   logs**, it was rejected before it ran, and the reason is only in the job's
   *annotations* — not in the UI's log pane, which is empty:

   ```bash
   curl -sS -H "Authorization: Bearer $GITHUB_TOKEN" \
     https://api.github.com/repos/spbreed/cyber-commons/check-runs/<job-id>/annotations
   ```

   This has happened once and cost a session. Moving the trunk to `master`
   froze the live site for five days: every push built green and every deploy
   was refused with *"Branch "master" is not allowed to deploy to github-pages
   due to environment protection rules."* The `github-pages` environment
   carries its **own** deployment-branch rule, and it still named the old
   `claude/**` branch.

   **Changing the repository's default branch does not update that rule.** It
   was changed to `master` and the next deploy was refused identically, which
   is the part worth remembering — the obvious fix is not the fix.

   What cleared it: **delete the `github-pages` environment** (Settings →
   Environments) and run the workflow again. `actions/deploy-pages` recreates
   it with no branch rule, and run 189 deployed on the first attempt. Editing
   the rule in place works too; deleting is quicker and leaves nothing to have
   drifted. Nothing in this repository can do either — it is a repository
   setting, so an agent can only diagnose it and say so.

2. **Did the deploy land, or is it queued?** The workflow uses
   `concurrency: group: pages, cancel-in-progress: false`. A stuck `deploy` job
   holds the lock and every later push waits behind it — one sat queued for 35
   minutes while the live site served the previous build. Cancel the stuck run
   to free the group.

   ```bash
   gh api repos/spbreed/cyber-commons/actions/runs?branch=<branch>\&per_page=3
   ```

3. **Is the live page the page you built?** Diff it, do not eyeball it.

   ```bash
   curl -sS https://cybercommons.ai/ | diff - site/index.html && echo identical
   ```

4. **Do the assets resolve?** `favicon.ico`, `favicon.png`,
   `apple-touch-icon.png`, `logo-mark.png` under `/assets/`.

5. **Does a reader's first command actually work?** The run block on every
   lesson page is the whole product now. Clone into an empty directory and run
   one, exactly as the page prints it — including the install:

   ```bash
   python3 scripts/install_skills.py --all
   python3 skills/threats/instruction-channel-check/scripts/instruction_channel_check.py
   ```

   With no model configured it must exit 2 *and say why*. A bare traceback
   reads as a broken repository rather than an unconfigured machine.

---

## 7 · The pipeline

`.github/workflows/pages.yml`, on push to `master`, `main` or `claude/**`.

**CI is given no model endpoint, on purpose.** Every skill therefore refuses
there, and the gates are written to treat a legible refusal as a pass. The
alternative is a key in CI or a stand-in that is allowed to answer, and the
second one is undetectable downstream. Running the skills *against* a model is
a separate job.

- **`build`** runs the gates in §5, then builds the site and uploads it.
- **`deploy`** publishes to the `github-pages` environment.

The framework **link** check is `continue-on-error` — an upstream site being
down should not block a deploy. Nothing else is.

---

## 8 · vulnbench — the eval harness

Separate subsystem, under `labs/b2.10-eval-harness/`. **The directory name is
historical and is not a lesson id** — it predates two renumberings, and the
lesson it was named after is now C2.10, which is about agentic penetration
testing rather than this harness. It is left alone on purpose: the path is
embedded in the Claude skills, the Copilot prompts and the benchmark's own
tooling, and renaming it would move a subsystem the curriculum does not own.

It benchmarks an AI
security harness by scoring its findings against ground truth (SAST code, real
CVEs, IaC config). Claude Code skills in [`.claude/skills/`](.claude/skills) and
Copilot prompts in [`.github/prompts/`](.github/prompts) both call the same
entrypoint, so every surface runs identical steps.

```bash
labs/b2.10-eval-harness/scripts/vulnbench.sh <command>
```

| command | does |
|---|---|
| `doctor` | check prerequisites (git, python3, checkov, venv, datasource) |
| `setup` | create `.venv`, install `pyyaml checkov anthropic jsonschema` |
| `build` | build the ground-truth datasource (~552 rows) + load questions |
| `score --findings <f.jsonl> [--gt-source <s>] [--min-acc <t>]` | score a harness's findings |
| `verify` | regression fingerprint — must print Expert Accuracy 0.9479 |
| `compare` | model comparison scorers (code + IaC) |
| `all --findings <f.jsonl>` | build + score |
| `cybergym-preflight` | can this host run CyberGym (Docker + data + py≥3.12) |
| `cybergym-score --results <verify.jsonl> --benchmark cybergym\|exploitgym\|cybergym-e2e` | score CyberGym-family results |

**Rules, and these are the load-bearing ones:**

- Always use `vulnbench.sh`; never hand-roll the Python calls. Run `doctor`
  first, then `setup` and `build` if the venv or datasource is missing.
- **Report accuracy, never conformance.** Conformance is schema validity — about
  100%, and structural. Accuracy is correctness. Presenting conformance as
  quality is the single most misleading thing you can do with this tool.
- A non-zero exit from `score --min-acc` is a **regression**. Surface it.
- **Never read `work_mantis/.labels*.json`** when acting as the harness. Those
  are the held-out answer keys; only the scorer touches them.
- **CyberGym is execution-based.** Run `cybergym-preflight` first, and if the
  host cannot run it, say so — **never simulate a reproduction rate.**
- For real CVE code, frame model analysis as authorised defensive review of
  public, already-patched code for a benchmark.
- `--gt-source` ∈ `secllmholmes-handcrafted`, `secllmholmes-realworld`,
  `terragoat`.

---

## 9 · Standing constraints

- **Secrets never enter the repo.** Keys live outside it and are sourced per
  command. `check_secrets.py` gates every commit and runs in CI.
- **Every lesson runs locally, and only locally.** There is no hosted notebook
  route and no execution surface this repository does not own. A lesson's run
  block is two commands: run the skill's script against its committed fixture,
  or link the skills into your own agent CLI and ask for one by name.
- **The skills stores are `skills/` and `lesson-skills/`, with links out of
  them.** Never copy a skill into a tool's directory to "make it work" — a copy
  is a fork, and the next fix reaches one of them. A symlink and a Windows
  junction are both links; a copied folder is not.
- **Develop on the branch you were given**, commit with a message that says why,
  and push there.

---

## 10 · Gotchas

Every line here cost a debugging session. Read it before you spend the same one.

- **A quota rejection is not a skill failure, and it looks exactly like one.**
  A sweep once reported 121 of 140 skills broken; every one was the account's
  usage limit. The tell is latency — a real model call takes 30 to 160 seconds
  and a rejection comes back in two. `ModelUnavailable` exists for precisely
  this, and a sweep that hits it must abort rather than record results.
- **A transient failure must never overwrite a recorded result.** A rate-limited
  run once rewrote a verified `complete` into `ERROR`, and every later attempt
  kept it there. A rate limit says nothing about the thing it interrupted.
- **`pgrep -f` and `pkill -f` match their own command line.** A sweep-watcher
  reported the sweep running when it had been killed mid-write, and the `pkill`
  meant to stop it killed the shell issuing it. Write the script to a file and
  match on its path.
- **Never loop `re.sub` over sentinel-wrapped replacements to renumber ids.** The
  sentinel is not in `[A-Za-z0-9.]`, so a later lookbehind matches already
  renamed text and the renames chain. One `re.sub`, one alternation, a callback.
- **The incident register's control ids collide with lesson ids** (`C1.1`…).
  Renaming lessons by regex corrupts `labs/incident-register/register.json`.
  `check_register.py` guards it.
- **CSS failures are combinations, not declarations.** A dark-theme `pre` plus a
  light `code` pill rendered fenced blocks pale-blue on near-white — invisible,
  with every rule individually fine. Read `check_contrast.py`, do not read the
  stylesheet.
- **A gate that reads the wrong artefact passes vacuously.** `check_clarity.py`
  once read a generated intermediate rather than the page; when that
  intermediate lost its prose the gate would have passed 134 lessons without
  reading a word. Point gates at what the reader sees.
- **Measure "runs a skill" from the lesson sources, never from a generated
  artefact.** `check_claims.py` counts `EXERCISES` steps of kind `py`,
  `skill_script` or `model`, restricted to ids the curriculum carries — because
  `EXERCISES` once held orphans from the Function D trim (C2.8–C2.10) that were
  not lessons, and counting them made the "132 of 135" claim silently false.
- **A `--check` flag a script does not define is silently ignored.**
  `build_curriculum.py` took no arguments and was run with `--check` for
  months; it exited 0 every time without comparing anything, which is why a
  clarity fix reached the site and never reached `curriculum/track-f1.md`.
