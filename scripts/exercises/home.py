"""The home page and the All lessons page.

What is written here is the copy no generator can derive: each track's name and
sentence, each chapter's second line, and which lessons the front page picks
out. Every title, count and order comes from curriculum.json, and a lesson's one
line is its lab's own `goal`. The home page used to be a hand-written file with
marked gaps for the generated parts, and the typed counts outside the marks
drifted twice.

The search box, the track buttons and nothing else need a script; without one
they are not shown and every lesson is still on the page.
"""
from __future__ import annotations

import html

from exercises import articles, chapters as CH, shell

E = html.escape

# name, the short name on a filter button, who it is for
TRACKS = {
    "A": ("Build an agentic system", "Build", "Everyone. Start here whatever your job is."),
    "B": ("Architecture and infrastructure security", "Architecture",
          "Architects, and engineers shipping an agentic feature."),
    "C": ("Application security and the AI SDLC", "AppSec",
          "AppSec and product security engineers, penetration testers."),
    "D": ("Offensive security and evaluation", "Red team",
          "Red team operators, AI security researchers."),
    "E": ("Security operations", "Security operations",
          "SOC analysts, detection engineers, incident responders."),
    "F": ("Governance, risk and compliance", "Governance",
          "Risk owners, compliance teams, the CISO office."),
}

SUB = {
    "A0": "Your machine, how to use this, and the words for an agent",
    "A1": "From a loop to a running platform",
    "A2": "Making a demo into a system",
    "B1": "CyberTravels is the practice company you work on",
    "B2": "Securing the architecture, part one",
    "B3": "Securing the architecture, part two",
    "C2": "An agentic AppSec pipeline, before and after deploy",
    "D1": "From supply-chain risk to governance",
    "E1": "The sensors, and the agent-shaped hole in them",
    "E2": "The data lake, and rules mapped to MITRE",
    "E3": "Correlation, intelligence and the hunt",
    "E4": "From a conclusion to the actor stopped",
    "E5": "From stopped to back at target",
    "F1": "Risk and control",
    "F2": "Regulatory and compliance",
    "F3": "The CISO office",
}

JOBS = [("a", "I’m new to this", "Build your first agent"),
        ("b", "Architect or engineer", "Secure an AI system"),
        ("c", "AppSec or pentester", "Test code that agents write"),
        ("d", "Red teamer", "Attack agents, repeatably"),
        ("e", "SOC analyst or responder", "Detect, contain, recover"),
        ("f", "Risk, compliance or CISO", "Govern and prove it")]

# lesson, illustration, what the picture shows, one line
SIDE = [("B1.2", "hook", "A barbed fish hook on a line",
         "See how a traveller’s message can carry orders to an AI agent, with nothing marking it as untrusted."),
        ("E4.5", "lever", "An open knife switch",
         "Stopping a rogue agent has a right order: revoke its access first, then shut it down.")]
FOUR = [("B1.3", "envelope", "A sealed envelope",
         "Plant an instruction in a knowledge base and watch it reach the model beside an innocent question."),
        ("B1.4", "bottle", "A poison bottle with a skull on the label",
         "Memory trusts a note by its origin. Whoever writes the note gets to choose the origin."),
        ("E3.8", "swarm", "Many small spheres joined to one large one",
         "Each agent run looks normal alone. Compare them together and the pattern shows."),
        ("E2.6", "cage", "A canary in a birdcage",
         "Set bait that nothing legitimate reads. One touch is enough to raise the alarm.")]

# Day 0, 1 and 2, in the words of somebody who has not met them yet.
DAYS = [("Why it matters", "What goes wrong if you do nothing, and why this is worth an afternoon."),
        ("Something you built", "A working control, pipeline stage or detection, not a slide about one."),
        ("A number to track", "The measure that shows it worked, and still tells you so next quarter.")]

WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}


def count(n: int) -> str:
    return f"{n} lesson" + ("" if n == 1 else "s")


def problems(cur: dict) -> list[str]:
    """Copy for a track, chapter or lesson the curriculum does not carry, or none for one it does."""
    fns = {f["id"] for f in cur["functions"]}
    chs = {t["id"] for f in cur["functions"] for t in f["tracks"]}
    ids = {s["id"] for f in cur["functions"] for t in f["tracks"] for s in t["sessions"]}
    return ([f"home.py TRACKS and the curriculum disagree about {x}" for x in sorted(fns ^ set(TRACKS))]
            + [f"home.py SUB and the curriculum disagree about {x}" for x in sorted(chs ^ set(SUB))]
            + [f"home.py features {x[0]}, which is not a lesson" for x in SIDE + FOUR if x[0] not in ids])


HOME_JS = '''var q=document.getElementById("q"),out=document.querySelector(".found");
q.addEventListener("input",function(){var s=q.value.trim().toLowerCase(),n=0;
document.querySelectorAll(".htrack").forEach(function(t){var any=false;t.querySelectorAll("details").forEach(function(d){
var hit=0,c=d.querySelector("summary b").textContent.toLowerCase().indexOf(s)>=0;d.querySelectorAll(".lessons li").forEach(function(l){
var m=!s||c||l.textContent.toLowerCase().indexOf(s)>=0;l.hidden=!m;if(m)hit++});d.hidden=!!s&&!hit;d.open=!!s&&hit>0;if(hit){any=true;n+=hit}});t.hidden=!!s&&!any});
out.textContent=!s?"":n?n+(n===1?" lesson matches":" lessons match"):"No lessons match. Try a shorter word."});'''


def find(hint: str = "Try “identity” or “audit”") -> str:
    return (f'<div class="find"><label for="q">Find a lesson</label>'
            f'<input id="q" type="search" placeholder="{hint}"></div>')


def home_page(cur: dict) -> str:
    fns = cur["functions"]
    title = {s["id"]: s["title"] for f in fns for t in f["tracks"] for s in t["sessions"]}
    n, n_ch = len(title), sum(len(f["tracks"]) for f in fns)

    def card(x):
        return (f'<article><a href="lab/{x[0]}.html"><img src="assets/art/{x[1]}.jpg" alt="{x[2]}" loading="lazy">'
                f'<h3>{E(title[x[0]])}</h3><p>{x[3]}</p><p class="meta">Lesson {x[0]}</p></a></article>')

    tracks = ""
    for f in fns:
        img, alt, line = CH.TRACK_ART[f["id"]]
        name, _short, who = TRACKS[f["id"]]
        rows = "".join(
            f'<details id="{t["id"]}"><summary><span class="code">{t["id"]}</span>'
            f'<span><b>{CH.CHAPTERS[t["id"]]["name"]}</b><i>{SUB[t["id"]]}</i></span>'
            f'<span class="n">{count(len(t["sessions"]))}</span></summary>'
            f'<p class="more"><a href="lab/{t["id"]}.html">Go to the chapter page</a></p><ul class="lessons">'
            + "".join(f'<li><a href="lab/{s["id"]}.html"><span>{s["id"]}</span>{E(s["title"])}</a></li>'
                      for s in t["sessions"]) + "</ul></details>" for t in f["tracks"])
        tracks += (f'<section class="htrack" id="track-{f["id"].lower()}">'
                   f'<img src="assets/art/{img}.jpg" alt="{alt}" loading="lazy">'
                   f'<div><h3>{name}</h3><p class="about">{line}</p><p class="meta">For: {who}</p></div>'
                   f'<div class="chs">{rows}</div></section>')
    a = articles.ARTICLES[0]
    jobs = "".join(f'<li><a href="#track-{k}">{who}<span>{what}</span></a></li>' for k, who, what in JOBS)
    main = (
        '<main id="main" class="wrap">'
        '<p class="tag">Free cyber security training and writing, from a non-profit open to everyone</p>'
        f'<div class="front"><div class="side">{"".join(card(x) for x in SIDE)}</div>'
        f'<article class="lead"><a href="articles/{a["slug"]}.html"><img src="assets/art/{a["img"]}.jpg" alt="{a["alt"]}">'
        f'<p class="meta">{a["date"]}</p><h2>{a["title"]}</h2><p class="deck">{a["deck"]}</p>'
        f'<p class="meta">{a["by"]}</p></a></article>'
        '<aside class="start"><h2>Start learning</h2><p>Lessons run in your browser. No account, nothing to install.</p>'
        '<a class="btn" href="lab/A0.0.html">Start the first lesson</a>'
        f'<h3>Or start from your job</h3><ul class="jobs">{jobs}</ul></aside></div>'
        # #curriculum is the old page's anchor, and other people's links use it.
        f'<div class="sec" id="chapters"><div id="curriculum"><h2>All {n_ch} chapters</h2>'
        f'<p>{n} free lessons in {WORDS[len(fns)]} tracks. Open a chapter to see what’s inside.</p></div>{find()}</div>'
        f'<p class="found" role="status"></p>{tracks}'
        '<div class="sec"><div><h2>Attacks on AI agents, and how to catch them</h2>'
        f'<p>{WORDS[len(FOUR)].capitalize()} short labs to try first.</p></div></div>'
        f'<div class="four">{"".join(card(x) for x in FOUR)}</div>'
        '<div class="sec"><div><h2>What you get from every lesson</h2></div></div>'
        f'<div class="days">{"".join(f"<div><h3>{h}</h3><p>{p}</p></div>" for h, p in DAYS)}</div></main>')
    t = "Cyber Commons: free cyber security training and writing"
    d = f"Free, open cyber security training: {n_ch} chapters and {n} hands-on lessons on securing AI agents, plus articles."
    return shell.page(t, d, main, depth=0, css=("home",), script=HOME_JS, mast=True,
                      head=shell.social(t, d, "assets/logo-full.png"))


LIST_JS = '''var q=document.getElementById("q"),out=document.querySelector(".found"),
tabs=[].slice.call(document.querySelectorAll(".chips button")),f="";
function go(){var s=q.value.trim().toLowerCase(),n=0;document.querySelectorAll(".grp").forEach(function(g){var h=0,
c=g.querySelector("h2").textContent.toLowerCase().indexOf(s)>=0;g.querySelectorAll("li").forEach(function(l){
var m=(!f||g.dataset.t===f)&&(!s||c||l.textContent.toLowerCase().indexOf(s)>=0);l.hidden=!m;if(m)h++});g.hidden=!h;n+=h});
out.textContent=!s&&!f?"":n?n+(n===1?" lesson":" lessons"):"No lessons match. Try a shorter word"+(f?", or all tracks.":".")}
q.addEventListener("input",go);tabs.forEach(function(b){b.onclick=function(){f=b.dataset.f;
tabs.forEach(function(o){o.setAttribute("aria-pressed",o===b)});go()}});'''


def lessons_page(cur: dict, lab: dict) -> str:
    total, secs = 0, ""
    for f in cur["functions"]:
        for t in f["tracks"]:
            total += len(t["sessions"])
            rows = "".join(
                f'<li><a href="../lab/{s["id"]}.html"><span class="code">{s["id"]}</span><b>{E(s["title"])}</b>'
                f'<span class="d">{E(lab[s["id"]]["goal"])}</span></a></li>' for s in t["sessions"])
            secs += (f'<section class="grp" data-t="{f["id"]}" id="{t["id"]}"><div>'
                     f'<h2><a href="../lab/{t["id"]}.html">{CH.CHAPTERS[t["id"]]["name"]}</a></h2>'
                     f'<p>Chapter {t["id"]}, {count(len(t["sessions"]))}</p></div><ul>{rows}</ul></section>')
    tabs = ('<button type="button" data-f="" aria-pressed="true">All tracks</button>'
            + "".join(f'<button type="button" data-f="{k}" aria-pressed="false">{v[1]}</button>'
                      for k, v in TRACKS.items()))
    main = (f'<main id="main" class="wrap"><div class="phead"><h1>All lessons</h1><p class="deck">{total} free lessons.'
            '<span class="need-js"> Search for a topic, or choose a track.</span></p></div>'
            f'<div class="filter">{find()}<div class="chips" role="group" aria-label="Track">{tabs}</div></div>'
            f'<p class="found" role="status"></p>{secs}</main>')
    return shell.page("All lessons | Cyber Commons", f"All {total} Cyber Commons lessons, searchable by topic.",
                      main, here="All lessons", script=LIST_JS)
