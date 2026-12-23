"""Articles: what each one says, and the pages they become.

Written by hand, because an article is an argument and not a fact about the
tree. The two things that are facts are derived: the title of every lesson an
article links to (so a rename reaches it, and a dead id fails the build), and
how long it takes to read.

A second article is another entry in ARTICLES and its own body function.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from exercises import shell

CUR = json.loads((Path(__file__).resolve().parents[2] / "site" / "data" / "curriculum.json").read_text())
TITLES = {s["id"]: s["title"] for f in CUR["functions"] for t in f["tracks"] for s in t["sessions"]}
WPM = 230

# ------------------------------------------------------ predictions for 2027

S = {'gib':'https://www.group-ib.com/media-center/press-releases/ai-agent-financial-data-breach/',
     'cisa':'https://www.cisa.gov/news-events/alerts/2026/11/30/defending-against-malicious-use-agentic-offensive-frameworks',
     'fbi':'https://www.ic3.gov/PSA/2026/PSA261205',
     'zf':'https://www.zerofox.com/2027-predictions/',
     'eset':'https://www.eset.com/blog/en/research/predictions-2027/',
     'cp':'https://blog.checkpoint.com/security/check-points-cybersecurity-predictions-2027-security-at-machine-speed-and-the-ten-shifts-cisos-and-boards-must-prepare-for/',
     'str':'https://www.straiker.ai/blog/smartloader-clones-oura-ring-mcp-to-deploy-supply-chain-attack',
     'vc':'https://www.vulncheck.com/blog/state-of-exploitation-1h-2026',
     'vc2':'https://www.vulncheck.com/blog/vulnerability-and-exploitation-risks-of-ai',
     'cra':'https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act',
     'crar':'https://digital-strategy.ec.europa.eu/en/policies/cra-reporting',
     'aia':'https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai',
     'pq':'https://www.encryptionconsulting.com/nsa-pqc-advisory-cnsa-2-0-2027-deadline/'}
def a(k, x):
    return f'<a href="{S[k]}">{x}</a>'


def test(conf, right, *ls):
    return f'<div class="test"><p><b>Confidence:</b> {conf}</p><p><b>We were right if</b> {right}</p><p><b>Get ready:</b> '+', '.join(f'<a href="../lab/{l}.html">{html.escape(TITLES[l])}</a>' for l in ls)+'</p></div>'

P = [
('AI agents will run intrusions as a matter of routine',f'''<p>In December, Group-IB described an AI agent that {a('gib','spent 54 hours inside a financial company')} and reached 15.6 million records. Group-IB counted 54 financial organizations reached by AI-driven intrusions between August and early December, against one in the first half of the year. Its definition of “reached” is broad and includes partial and unverified access, but the direction is hard to miss.</p>
<p>Governments are seeing it too. CISA says it has {a('cisa','“observed and responded to numerous incidents”')} involving these tools in the United States, and the {a('fbi','FBI issued its own warning')} on December 5. ZeroFox expects agentic AI to become {a('zf','a routine part of intrusion campaigns')} in 2027. We agree.</p>
<p>For defenders, the change is pace. An agent doesn’t stop for the night, so a response plan that waits for a morning meeting has already lost.</p>''',
 test('High','national cyber agencies report agent-run intrusions in 2027 as an ordinary category, not a novelty.','E3.4','E4.3')),
('Ransomware will set a record, mostly without full autonomy',f'''<p>Expect at least one headline about ransomware that ran from start to finish without a person. Don’t plan your year around it. ESET’s researchers think fully autonomous AI ransomware is {a('eset','“unlikely to become the norm in 2027”')}, with AI speeding up single stages of familiar attacks instead.</p>
<p>The familiar attacks are bad enough. ZeroFox tracked {a('zf','about 718 ransomware and extortion incidents a month')} through October 2026, up from about 573 a month in 2025, and expects 2027 to be higher again.</p>''',
 test('High on volume, medium on autonomy','2027 incident counts beat 2026, and most cases still show people making the key decisions.','E4.2','F3.8')),
('Some attackers will change your data instead of locking it',f'''<p>Good backups have made locked files easier to survive. Check Point predicts that ransomware groups will respond by {a('cp','going after the integrity of data')}: quietly altering financial records, product specifications and the knowledge bases that feed AI systems.</p>
<p>This is the prediction we would most like to get wrong. A backup of altered data restores perfectly, and it’s still wrong. If an AI agent reads that data and acts on it, the damage spreads before anyone opens the file.</p>''',
 test('Medium','at least one major public incident in 2027 turns on altered records, not stolen or encrypted ones.','B1.4','B2.8')),
('AI agents will be managed like staff',f'''<p>A new employee gets a name, a manager, limited access and a leaving date. Too many AI agents get a shared key and no owner. Check Point expects organizations to start treating autonomous agents as {a('cp','a new category of insider risk')}, and ZeroFox expects attacks on enterprise agents and their credentials to {a('zf','rise faster')}.</p>
<p>The fix is ordinary identity work, applied to something new. List every agent. Give each one its own identity and a named owner. Remove its access on the day it’s retired.</p>''',
 test('High','“who owns this agent?” becomes a standard audit question by the end of the year.','B2.1','F1.2','F1.9')),
('A poisoned agent plugin will cause a major breach',f'''<p>Agents get their abilities from plugins, often through servers that speak the Model Context Protocol (MCP). In February 2026, Straiker found {a('str','a trojanized copy of an Oura Ring MCP server')} submitted to legitimate registries. Anyone who installed it got software that steals passwords.</p>
<p>We have watched this happen with browser extensions and open-source packages. Agent plugins carry an extra danger, because the agent may already hold the keys to your email, code and customer records.</p>''',
 test('Medium','a widely reported 2027 breach is traced to a malicious or hijacked agent plugin.','C2.18','D1.1','B3.1')),
('Choosing what to fix will matter more than finding it',f'''<p>AI is now good at finding flaws. That doesn’t mean attackers use them all. VulnCheck looked at 1,061 vulnerabilities found with AI help and could confirm that {a('vc','only 14, or 1.3%, had been exploited')}. That roughly matches the rate for all vulnerabilities in the first half of 2026.</p>
<p>The few that matter are moving faster, though. The median time from publication to VulnCheck’s list of known exploited vulnerabilities {a('vc2','fell from 120 days to 80')}. Teams that patch in order of severity score will drown. Teams that ask “can anyone reach this, and is anyone using it?” will cope.</p>''',
 test('High','the number of published flaws keeps climbing while the share exploited stays in low single digits.','C2.4','C2.5','C2.15')),
('Deadlines will move budgets that warnings couldn’t',f'''<p>Three dates are already set, and each one turns good advice into a requirement.</p>
<table><tr><th scope="row">January 1</th><td>New purchases for US national security systems {a('pq','must support CNSA 2.0')}, the NSA’s set of quantum-resistant algorithms.</td></tr>
<tr><th scope="row">December 2</th><td>EU rules for {a('aia','high-risk AI systems')} begin to apply. AI built into some regulated products has until August 2028.</td></tr>
<tr><th scope="row">December 11</th><td>The main duties of the {a('cra','EU Cyber Resilience Act')} apply to hardware and software sold in the EU.</td></tr></table>
<p>Part of the Cyber Resilience Act is already live. Since September 11, 2026, manufacturers have had to {a('crar','give early warning within 24 hours')} of learning that a flaw in their product is being actively exploited, with a full notification within 72. If you sell to anyone covered by these rules, expect their questions to reach you well before December.</p>''',
 test('High on the dates, medium on the budgets','suppliers outside the EU and US government start seeing these requirements in ordinary contracts.','F2.1','F2.6','E5.6')),
]

SOURCES = [('gib','Group-IB, on the 54-hour intrusion, December 10, 2026'),
    ('cisa','CISA alert on agentic offensive frameworks, revised December 15, 2026'),
    ('fbi','FBI public service announcement, December 5, 2026'),
    ('zf','ZeroFox, 2027 predictions'),
    ('eset','ESET Research, 2027 predictions, December 10, 2026'),
    ('cp','Check Point, 2027 predictions, December 14, 2026'),
    ('str','Straiker, on the Oura Ring MCP server, February 5, 2026'),
    ('vc','VulnCheck, State of Exploitation, first half of 2026'),
    ('vc2','VulnCheck, on AI and vulnerability risk, October 22, 2026'),
    ('pq','Encryption Consulting, on the NSA advisory and CNSA 2.0, December 3, 2026'),
    ('aia','European Commission, AI Act'),
    ('cra','European Commission, Cyber Resilience Act'),
    ('crar','European Commission, CRA reporting obligations')]


def predictions_2027() -> str:
    toc = "".join(f'<li><a href="#p{i}">{x[0]}</a></li>' for i, x in enumerate(P, 1))
    secs = "".join(f'<h2 id="p{i}">{i}. {x[0]}</h2>{x[1]}{x[2]}' for i, x in enumerate(P, 1))
    return f'''<p>In 2026, AI agents stopped being a thing security teams read about and became a thing they had to respond to. That shapes most of what we expect next year.</p>
<p>Predictions are easy to make and easy to forget, so each of ours comes with a confidence level and a test. Come back in December 2027 and mark our work. Each one also links to free lessons, so you can prepare for it now.</p>
<ol class="toc">{toc}</ol>
{secs}
<h2>If you only do three things in January</h2>
<ol class="do"><li><b>List your AI agents.</b> Write down what each one can reach and who owns it.</li><li><b>Rehearse a restore, then check the data.</b> Confirm the records are right, not only that the files open.</li><li><b>Switch an agent off.</b> Revoke its access in a drill and time how long it takes.</li></ol>
<p>None of these needs a new product. If you want a guided way in, <a href="../lab/A0.0.html">start with the first lesson</a>. It’s free and runs in your browser.</p>'''


# ---------------------------------------------------------------- the pages

ARTICLES = [
    {"slug": "predictions-2027", "title": "Our Top Predictions for Cyber Security in 2027",
     "deck": "Intruders that run themselves, agents that need an ID badge, and three dates "
             "already on the calendar.",
     "date": "December 22, 2026", "by": "Cyber Commons",
     "img": "armillary", "wide": "armillary-wide",
     "alt": "An engraved armillary sphere on a teal sky crossed by a network of points",
     "body": predictions_2027, "sources": SOURCES,
     "note": "Several of these are security vendors, who have products to sell. We’ve used "
             "their counts as indications, not settled fact."},
]


def minutes(x: dict) -> int:
    return max(1, round(len(re.sub(r"<[^>]+>", " ", x["body"]()).split()) / WPM))


def article_page(x: dict) -> str:
    src = "".join(f"<li>{a(k, t)}</li>" for k, t in x["sources"])
    main = (f'<main id="main" class="wrap"><article><div class="head"><h1>{x["title"]}</h1>'
            f'<p class="deck">{x["deck"]}</p><p class="meta">{x["by"]}, {x["date"]}. '
            f'{minutes(x)} minute read.</p></div>'
            f'<div class="plate"><img src="../assets/art/{x["wide"]}.jpg" alt="{x["alt"]}"></div>'
            f'<div class="body">{x["body"]()}</div>'
            f'<div class="src"><h2>Sources</h2><p>{x["note"]}</p><ul>{src}</ul></div></article></main>')
    return shell.page(f'{x["title"]} | Cyber Commons', x["deck"], main, here="Articles", css=("home",),
                      head=shell.social(x["title"], x["deck"], f'assets/art/{x["wide"]}.jpg',
                                        f'articles/{x["slug"]}.html'))


def index_page() -> str:
    rows = "".join(
        f'<article class="feat"><a href="{x["slug"]}.html"><img src="../assets/art/{x["img"]}.jpg" alt="{x["alt"]}">'
        f'<div><p class="meta">{x["date"]}</p><h2>{x["title"]}</h2><p class="deck">{x["deck"]}</p>'
        f'<p class="meta">{x["by"]}. {minutes(x)} minute read.</p></div></a></article>' for x in ARTICLES)
    return shell.page("Articles | Cyber Commons", "Articles on cyber security from Cyber Commons.",
                      f'<main id="main" class="wrap"><div class="phead"><h1>Articles</h1></div>{rows}</main>',
                      here="Articles", css=("home",))


def render() -> dict[str, str]:
    """File name under site/articles/ -> page."""
    return {"index.html": index_page(), **{f'{x["slug"]}.html': article_page(x) for x in ARTICLES}}
