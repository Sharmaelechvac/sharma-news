#!/usr/bin/env python3
"""Build the Sharma News static site (GitHub Pages, /docs) from the daily
finance briefing reports in ~/workspace/research_notes/. Legal briefings live
on the separate sharma-legal-briefing site; this hub links to them.

Photos: each edition's pictures come FROM the cited source articles
themselves (the article's lead / og:image, downloaded into docs/img/) —
see IMAGES below, keyed by date + slot ("lead" / "inline"). Editions or
slots with no IMAGES entry render with no <img> at all. Captions credit
the source publication, as Sanjay directed ("pull photos from the
articles you are citing").

Layout: the standing Sharma design system (~/workspace/DESIGN-RULES.md) —
navy/gold, kit display headings, Inter body at 18px, IBM Plex
Mono for numbers, flat white panels on #f4f6fb, full-color photos, no
emoji, no newspaper costume. Every finance edition page opens with an
"At a Glance" box + "Key Numbers" strip (both taken only from that
report's own summary), then each story shows headline + deck + Sharma
impact line, and the FULL original text on the story's OWN page —
clicking a headline or a photo opens that page (per Sanjay
2026-11-15: a click must go to a new page to read more). The Permit
News page is compiled from permits-source.json (see below)."""
import re, glob, html as ihtml, markdown, pathlib

ROOT = pathlib.Path(__file__).parent
DOCS = ROOT / "docs"
IMG = DOCS / "img"
NOTES = pathlib.Path.home() / "workspace" / "research_notes"
LEGAL_BASE = "https://sharmaelechvac.github.io/sharma-legal-briefing"

CSS = """
:root{--navy:#264387;--navy-d:#1a2f61;--gold:#F0A846;--ink:#1d2433;--mute:#5b6478;
--line:#dfe4ee;--tint:#f4f6fb;--paper:#ffffff}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--tint);color:var(--ink);
font-family:-apple-system,"SF Pro Text",Inter,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
font-size:18px;line-height:1.65}
h1,h2,h3,.headline,.item-head,.kicker,.secname,h2.sec,.glance h2,nav.main a,.top .ttl b,
.spotline,.cont{font-family:-apple-system,"SF Pro Display",Inter,"Segoe UI",Arial,sans-serif;font-weight:700}
a{color:var(--navy);text-decoration:underline;text-decoration-color:#b9c4dc;text-underline-offset:2px}
a:hover{color:var(--navy-d);text-decoration-color:var(--navy-d)}
.num,.kn b,.dateline{font-family:ui-monospace,"SF Mono",Menlo,Consolas,monospace;font-variant-numeric:tabular-nums}
/* ---------- header ---------- */
.top{background:#fff;border-bottom:3px solid var(--gold)}
.top .bar{max-width:1040px;margin:0 auto;padding:12px 16px;display:flex;align-items:center;
justify-content:space-between;gap:12px}
.top .brand{display:block;line-height:0}
.top img.logo{height:54px;width:auto}
.top .ttl{text-align:right;line-height:1.25}
.top .ttl b{display:block;font-size:19px;color:var(--navy-d);font-weight:700}
.top .ttl span{display:block;font-size:14px;color:var(--mute)}
nav.main{background:#fff;border-bottom:1px solid var(--line)}
nav.main .in{max-width:1040px;margin:0 auto;padding:0 8px;display:flex;overflow-x:auto;
-webkit-overflow-scrolling:touch;scrollbar-width:none}
nav.main .in::-webkit-scrollbar{display:none}
nav.main a{color:var(--navy);text-decoration:none;font-size:17px;font-weight:700;white-space:nowrap;
padding:13px 12px;display:flex;align-items:center;min-height:48px}
nav.main a:hover{color:var(--navy-d)}
nav.main a.on{color:var(--navy-d);border-bottom:3px solid var(--gold);padding-bottom:10px}
.wrap{max-width:1040px;margin:0 auto;padding:8px 16px 48px;background:#fff}
/* ---------- photos ---------- */
.photo{margin:10px 0 12px}
.photo img{width:100%;height:auto;display:block;background:var(--tint);border:1px solid var(--line)}
.photo figcaption{font-size:14px;color:var(--mute);margin-top:5px;line-height:1.45}
.photo .credit{display:block;font-size:13px;color:var(--mute);margin-top:1px}
.photo.small{max-width:430px}
.story .photo img{max-height:260px;object-fit:cover;object-position:top}
/* ---------- at a glance / key numbers ---------- */
.glance{background:var(--tint);border-left:3px solid var(--gold);padding:12px 16px 6px;margin:16px 0 14px}
.glance h2{font-size:14px;text-transform:uppercase;letter-spacing:.12em;color:var(--navy);
margin:0 0 6px;border:none;padding:0;font-weight:700}
.glance ul{margin:0 0 8px;padding-left:18px}
.glance li{margin:4px 0;font-size:17px}
.keynums{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));border:1px solid var(--line);
margin:0 0 18px}
.kn{padding:9px 12px;border-right:1px solid var(--line);border-bottom:1px solid var(--line);margin:0 -1px -1px 0}
.kn b{display:block;font-size:28px;line-height:1.15;color:var(--navy-d)}
.kn span{font-size:14px;color:var(--mute)}
/* ---------- front page ---------- */
.front{display:grid;grid-template-columns:1fr 1fr;gap:0;margin-top:18px;
border-bottom:1px solid var(--line);padding-bottom:18px}
.story{padding:0 20px}
.story:first-child{padding-left:0}
.story + .story{border-left:1px solid var(--line);padding-right:0}
.kicker{display:inline-block;font-size:14px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;
color:var(--navy);border-bottom:2px solid var(--gold);padding-bottom:2px}
.story .headline,.techfeature .headline{font-weight:700;color:var(--navy-d);
font-size:44px;line-height:1.12;margin:8px 0 10px}
.byline{font-size:14px;color:var(--mute);margin:0 0 6px}
.cont{font-size:17px;font-weight:700;color:var(--navy);display:inline-block;padding:10px 0}
/* ---------- index / archive ---------- */
h2.sec{font-size:30px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--navy);
border-bottom:2px solid var(--navy);padding-bottom:6px;margin:34px 0 0}
.arch{list-style:none;margin:0;padding:0}
.arch li{border-bottom:1px solid var(--line);padding:12px 0;overflow:hidden}
.arch li a{font-size:19px;font-weight:700;color:var(--navy-d);text-decoration:none}
.arch li a:hover{text-decoration:underline}
.arch .d{color:var(--mute);font-size:14px;letter-spacing:0;text-transform:none}
.arch p{margin:2px 0 0;color:#3a4255;font-size:17px}
.arch img.thumb{width:96px;height:64px;object-fit:cover;float:left;margin:3px 12px 4px 0;
background:var(--tint);border:1px solid var(--line)}
/* ---------- article pages ---------- */
article{overflow-wrap:break-word;padding-top:4px;max-width:72ch}
article h1{font-size:28px;line-height:1.2;color:var(--navy-d);margin:8px 0 10px}
article h2{font-size:30px;line-height:1.2;color:var(--navy-d);margin-top:32px;border-bottom:2px solid var(--gold);padding-bottom:6px}
article h3{font-size:22px;color:var(--ink);margin-top:24px}
article a{word-break:break-word}
article table{border-collapse:collapse;width:100%;display:block;overflow-x:auto;font-size:16px}
article th,article td{border:1px solid var(--line);padding:8px 11px;text-align:left;vertical-align:top}
article th{background:var(--tint);color:var(--navy-d)}
article code{background:var(--tint);padding:1px 5px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.88em}
article blockquote{border-left:3px solid var(--gold);margin:14px 0;padding:2px 14px;color:#3a4255}
.windowline{font-size:16px;color:var(--mute);border-bottom:1px solid var(--line);padding-bottom:8px}
.jump{position:sticky;top:0;z-index:6;background:#fff;border-bottom:1px solid var(--line);
display:flex;gap:0 16px;overflow-x:auto;white-space:nowrap;padding:0;margin:0 0 6px;scrollbar-width:none}
.jump::-webkit-scrollbar{display:none}
.jump a{color:var(--navy);text-decoration:none;font-size:15px;font-weight:600;padding:14px 0}
.jump a:hover{color:var(--navy-d);text-decoration:underline}
.item{border-bottom:1px solid var(--line);padding:12px 0 12px}
.item .item-head{font-size:26px;line-height:1.25;color:var(--navy-d);margin:2px 0 6px}
.item .deck{margin:0 0 6px;color:#3a4255;font-size:20px;line-height:1.5}
.item .impact{margin:0 0 4px;font-size:17px;background:#fff8ec;border-left:3px solid var(--gold);padding:6px 12px}
.item .impact b{color:var(--navy-d)}
.item-head a,.spotlight .item-head a,.headline a{color:inherit;text-decoration:none}
.item-head a:hover,.spotlight .item-head a:hover,.headline a:hover{text-decoration:underline}
a.photolink{display:block;text-decoration:none}
.storyhead{font-size:28px;line-height:1.2;color:var(--navy-d);margin:6px 0 10px}
details.full{margin-top:6px}
details.full summary{cursor:pointer;font-size:16px;font-weight:600;color:var(--navy);padding:12px 0}
details.full .fullbody{border-top:1px solid var(--line);padding-top:4px}
.sec-intro{color:#3a4255}
.totop{text-align:right;margin-top:22px}
.totop a{font-size:15px;font-weight:600;padding:10px 0;display:inline-block}
.secname{font-size:14px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--navy);
border-bottom:2px solid var(--navy);padding:6px 0;margin:12px 0 4px}
.spotlight{border:1px solid var(--line);border-top:3px solid var(--gold);padding:14px 18px 10px;margin:0 0 22px;background:#fff}
.spotlight .item-head{font-size:28px;line-height:1.25;color:var(--navy-d);margin:2px 0 6px}
.spotlight .makerline{font-size:16px;color:var(--mute);border-bottom:1px solid var(--line);padding-bottom:7px;margin:0 0 10px}
.spotlight .photo{max-width:560px}
.spotlight .deck{font-size:20px;line-height:1.5;color:#3a4255;margin:0 0 6px}
.techfeature{border-bottom:1px solid var(--line);padding:18px 0 18px;display:grid;
grid-template-columns:300px 1fr;column-gap:20px;align-items:start}
.techfeature .kicker{grid-column:1/-1;justify-self:start;margin-bottom:6px}
.techfeature .photolink{grid-row:2/6}
.techfeature.nophoto{grid-template-columns:1fr}
.techfeature .photo{margin:4px 0 0}
.techfeature .photo img{max-height:200px;object-fit:cover}
.techfeature .photo figcaption{display:none}
.spotline{font-size:17px;margin:0 0 6px}
.crumb{color:var(--mute);font-size:14px;margin:14px 0 6px}
.crumb a{padding:8px 0;display:inline-block}
footer{background:var(--navy-d);color:#cfd8ee;border-top:3px solid var(--gold);font-size:14px}
.pagehead{font-size:38px;line-height:1.15;color:var(--navy-d);margin:8px 0 10px}
table.data{border-collapse:collapse;width:100%;font-size:17px;margin:6px 0 10px}
table.data th,table.data td{border:1px solid var(--line);padding:10px 12px;text-align:left;vertical-align:top}
table.data th{background:var(--tint);color:var(--navy-d);
font-family:"-apple-system","SF Pro Display",Inter,"Segoe UI",sans-serif;font-weight:700;font-size:17px}
table.data td.n,table.data th.n{text-align:right;font-family:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace}
.tblwrap{overflow-x:auto}
footer .fin{max-width:1040px;margin:0 auto;padding:14px 16px 18px}
footer .fin b{color:#fff}
@media(max-width:760px){
body{font-size:17px}
.top img.logo{height:44px}
.top .ttl b{font-size:17px}
.top .ttl span{font-size:14px}
.front{grid-template-columns:1fr}
.story{padding:0}
.story + .story{border-left:none;border-top:1px solid var(--line);margin-top:16px;padding-top:14px}
.techfeature{grid-template-columns:1fr}
.techfeature .photolink{grid-row:auto}
.story .headline,.techfeature .headline{font-size:34px}
article h1,.storyhead{font-size:26px}
article h2{font-size:26px}
.item .item-head{font-size:24px}
.item .deck,.spotlight .deck{font-size:19px}
.spotlight .item-head{font-size:26px}
h2.sec{font-size:26px}
.pagehead{font-size:30px}
.kn b{font-size:24px}
table.data{font-size:16px}
.photo.small{max-width:none}
.story .photo img{max-height:200px}
}

/* ---------- NYT LOOK (Sanjay 2026-11-20: "Still blocky — mimic NYT") —
   Replaces the Home News v3 card look. New York Times style: flat white
   paper, black serif headlines (Georgia), hairline rules instead of
   cards/shadows/rounded corners, small sans kickers and bylines, photos
   square-cornered with small gray captions. Content unchanged. ---------- */
body{background:#fff;color:#121212}
.wrap{background:#fff;padding-top:10px}
nav.main{background:#fff;border-bottom:1px solid #121212}
nav.main a{border-radius:0;color:#121212}
nav.main a.on{background:none;color:#121212;border-bottom:3px solid #121212;box-shadow:none;padding-bottom:10px}
h1,h2,h3,.headline,.item-head,.storyhead,.pagehead,.glance h2,.kn b{
font-family:Georgia,"Times New Roman",Times,serif;color:#121212}
.kicker{display:inline-block;background:none;color:#121212;box-shadow:none;border-radius:0;
padding:0;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.glance{background:#fff;border:none;border-top:2px solid #121212;border-bottom:1px solid #DFDFDD;
border-radius:0;box-shadow:none;padding:14px 0 8px;margin:14px 0 16px}
.glance h2{font-family:-apple-system,"SF Pro Text",Inter,Arial,sans-serif;font-size:14px;
font-weight:700;text-transform:uppercase;letter-spacing:.08em}
.glance h2::after{display:none}
.keynums{gap:0;border:none;border-bottom:1px solid #DFDFDD}
.kn{background:#fff;border:none;border-right:1px solid #DFDFDD;border-radius:0;box-shadow:none;padding:10px 14px}
.kn:last-child{border-right:none}
.kn b{font-size:26px}
.kn span{color:#727272}
.front{grid-template-columns:1.55fr 1fr;gap:0;border-bottom:1px solid #DFDFDD;padding-bottom:20px;margin-top:16px}
@media(max-width:760px){.front{grid-template-columns:1fr}}
.story,.story:first-child,.story + .story,.techfeature{background:#fff;border:none;border-left:none;
border-radius:0;box-shadow:none;padding:0 20px;overflow:visible;display:block;margin:0}
.story:first-child{padding-left:0}
.story + .story{border-left:1px solid #DFDFDD;padding-right:0}
@media(max-width:760px){.story,.story:first-child,.story + .story{padding:0}
.story + .story{border-left:none;border-top:1px solid #DFDFDD;margin-top:16px;padding-top:14px}}
.story .kicker,.techfeature .kicker{margin:0}
.story .photolink,.techfeature .photolink{display:block}
.photo{margin:10px 0 12px}
.photo img,.story .photo img,.techfeature .photo img,.front .story:first-child .photo img{
border:none;border-radius:0;box-shadow:none;width:100%;height:auto;aspect-ratio:auto;
max-height:none;object-fit:initial;background:none}
.photo figcaption{padding:6px 0 0;font-size:12px;color:#727272;line-height:1.45}
.photo .credit{font-size:11px;color:#727272;text-transform:none}
.story .headline,.techfeature .headline{font-size:25px;line-height:1.2;letter-spacing:0;
margin:8px 0 8px;padding:0;display:block;-webkit-line-clamp:none;overflow:visible}
.front .story:first-child .headline{font-size:38px;line-height:1.12}
.headline a,.item-head a{color:#121212}
.byline,.spotline{padding:0;font-size:13px;color:#727272}
.byline{font-size:12px;text-transform:uppercase;letter-spacing:.04em}
.cont{display:inline-block;background:none;color:#121212;box-shadow:none;border-radius:0;
margin:8px 0 0;padding:8px 0;font-size:14px;font-weight:700;text-decoration:underline;
text-underline-offset:3px}
.cont:hover{color:#121212}
.techfeature{display:grid;grid-template-columns:300px 1fr;column-gap:20px;align-items:start;
padding:18px 0;margin-top:0;border-bottom:1px solid #DFDFDD}
@media(max-width:760px){.techfeature{grid-template-columns:1fr}}
.techfeature .photo{margin:4px 0 0}
.techfeature.nophoto{background:#fff;color:#121212;display:block}
.techfeature.nophoto .headline,.techfeature.nophoto .headline a{color:#121212}
.techfeature.nophoto .byline,.techfeature.nophoto .spotline{color:#727272}
.techfeature.nophoto .cont{background:none;color:#121212}
h2.sec,.pagehead{font-family:-apple-system,"SF Pro Text",Inter,Arial,sans-serif;font-size:15px;
font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#121212;
border-bottom:1px solid #121212;padding-bottom:6px}
h2.sec::after,.pagehead::after{display:none}
.arch li{background:#fff;border-bottom:1px solid #DFDFDD;border-radius:0;box-shadow:none;
padding:14px 0;margin-bottom:0}
.arch img.thumb{width:96px;height:72px;border:none;border-radius:0;margin:3px 12px 4px 0}
.arch li a{color:#121212;font-family:Georgia,"Times New Roman",Times,serif}
article{background:#fff;border-radius:0;box-shadow:none;padding:4px 0 28px;margin-top:6px}
article .photo img{border-radius:0}
.item{background:#fff;border-bottom:1px solid #DFDFDD;border-radius:0;box-shadow:none;
padding:18px 0;margin-top:0}
.item .item-head{font-size:26px;line-height:1.22}
.item .deck{color:#333}
.item .impact{background:#F7F7F5;border-left:2px solid #121212;border-radius:0;padding:8px 12px}
.item .impact b{color:#121212}
.spotlight{background:#fff;border:none;border-top:2px solid #121212;border-radius:0;
box-shadow:none;padding:14px 0 10px}
.jump{background:#fff;border-bottom:1px solid #DFDFDD}
.jump a{background:none;border:none;border-radius:0;box-shadow:none;padding:12px 0;margin:0 16px 0 0;
font-size:13px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:#121212}
.tblwrap{background:#fff;border-radius:0;box-shadow:none;padding:0}
table.data th{background:#F7F7F5;color:#121212}
.storyhead{font-size:32px;line-height:1.15}
a{color:#121212}
html[data-scheme="dark"] .story,html[data-scheme="dark"] .techfeature,
html[data-scheme="dark"] .item,html[data-scheme="dark"] .spotlight,
html[data-scheme="dark"] article,html[data-scheme="dark"] .glance,
html[data-scheme="dark"] .arch li,html[data-scheme="dark"] .kn{background:#fff}
html[data-scheme="dark"] .story .headline,html[data-scheme="dark"] .techfeature .headline,
html[data-scheme="dark"] .item .item-head,html[data-scheme="dark"] .storyhead{color:#121212}
/* ---------- NYT FRONT PAGE STRUCTURE (Sanjay 2026-11-20: "Copy the real
   NYT front page layout exactly") — blackletter masthead with double rule,
   lead story centered in a wide middle column, secondary stories in ruled
   side rails, glance and archives flowing in newspaper columns. Hub-only
   grid uses :has(> .front) so edition/story pages keep the article layout. */
.masthead{text-align:center;padding:20px 0 12px;border-bottom:4px double #121212;margin-bottom:6px}
.mast-name{font-family:"UnifrakturMaguntia",Georgia,"Times New Roman",serif;
font-size:68px;line-height:1;color:#121212}
.mast-tag{font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#555;margin-top:8px}
@media(max-width:760px){.mast-name{font-size:44px}}
nav.main{border-top:1px solid #DFDFDD}
nav.main .in{justify-content:center}
.wrap:has(> .front){display:grid;grid-template-columns:1fr 2.1fr 1.15fr;
grid-template-areas:"head head head" "left center right" "left center right2"
"glance glance glance";column-gap:0}
.wrap:has(> .front) > .masthead{grid-area:head}
.wrap:has(> .front) > .front{display:contents}
.wrap:has(> .front) > .glance{grid-area:glance}
.wrap:has(> .front) > h2.sec,.wrap:has(> .front) > .arch{grid-column:1 / -1}
.nyt-lead{grid-area:center;padding:2px 22px 0 !important;border:none !important;
display:flex !important;flex-direction:column;text-align:center}
.nyt-lead .kicker{align-self:center}
.nyt-lead .headline{order:1;font-size:44px !important;line-height:1.08 !important;margin:12px 0 10px}
.nyt-lead .byline{order:2}
.nyt-lead .photolink{order:3;margin-top:12px}
.nyt-lead .photo figcaption{text-align:left}
.nyt-lead .cont{order:4;align-self:center}
.wrap:has(> .front) > .front .story:not(.nyt-lead){grid-area:left;
padding-right:18px !important;border-right:1px solid #DFDFDD}
.wrap:has(> .front) > .front .story:not(.nyt-lead) .headline{font-size:23px;line-height:1.22}
.wrap:has(> .front) > .techfeature{grid-area:right;display:block;
padding-left:18px;border-left:1px solid #DFDFDD;border-bottom:none}
.wrap:has(> .front) > .techfeature .headline{font-size:20px;line-height:1.25}
.wrap:has(> .front) > .techfeature.nophoto{grid-area:right2}
@media(max-width:860px){
.wrap:has(> .front){grid-template-columns:1fr;
grid-template-areas:"head" "center" "left" "right" "right2" "glance"}
.nyt-lead{padding:0 !important}
.nyt-lead .headline{font-size:33px !important}
.wrap:has(> .front) > .front .story:not(.nyt-lead){padding-right:0 !important;
border-right:none;border-top:1px solid #DFDFDD;padding-top:14px;margin-top:6px}
.wrap:has(> .front) > .techfeature{padding-left:0;border-left:none;
border-top:1px solid #DFDFDD;padding-top:14px}}
.glance ul{columns:2;column-gap:36px}
@media(max-width:760px){.glance ul{columns:1}}
.arch{columns:3;column-gap:30px}
.arch li{break-inside:avoid}
@media(max-width:860px){.arch{columns:1}}
article{max-width:840px;margin-left:auto;margin-right:auto}
article h1{text-align:center;font-size:40px;line-height:1.12}
.crumb{text-align:center}
.jump{justify-content:center}
.jump a{margin:0 8px}
.sitehead .brand{justify-content:center;text-align:center;flex-direction:column;gap:8px}
.sitetitle{font-size:44px}
.pagenav{justify-content:center}
.frontmatter{text-align:center}
.frontmatter h1.headline{font-size:48px}
.frontmatter .coverage{margin:0 auto}
/* ---------- CONSISTENT THROUGHOUT (Sanjay 2026-11-20) — every page type
   carries the same NYT system: mini nameplate on section/story/archive
   pages, paper-white footer with double rule, black rules under section
   heads, centered serif page/story heads. ---------- */
.masthead--mini{padding:12px 0 8px;margin-bottom:4px}
.masthead--mini .mast-name{font-size:36px}
.masthead--mini .mast-tag{display:none}
footer{background:#fff;color:#555;border-top:4px double #121212}
footer .fin b{color:#121212}
article h2{border-bottom:1px solid #121212}
.storyhead{text-align:center;font-size:36px;line-height:1.12;color:#121212}
.pagehead{font-family:Georgia,"Times New Roman",Times,serif;text-align:center;
font-size:40px;text-transform:none;letter-spacing:0;color:#121212}
.secname{font-family:-apple-system,"SF Pro Text",Inter,Arial,sans-serif;font-size:15px;
font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#121212;
border-bottom:1px solid #121212;padding:6px 0;text-align:center}
.windowline{text-align:center;border-bottom:none;color:#727272}
.totop{text-align:center}
.totop a{color:#555;font-size:13px;text-transform:uppercase;letter-spacing:.06em}
details.full summary{color:#121212}
/* ---------- REFINEMENT — THE CLICK (Sanjay 2026-11-20: "more refined,
   especially when clicking") — story/edition pages read like an NYT
   article: narrow serif reading column, proper byline/caption small
   print, ruled full-text section, quiet link behaviour. ---------- */
article{max-width:720px}
article p,.item .deck,.deck,details.full .fullbody{font-family:Georgia,"Times New Roman",Times,serif;
font-size:18px;line-height:1.62;color:#333}
.storyhead{font-size:38px;letter-spacing:-.01em;margin-top:10px}
article h1{letter-spacing:-.01em}
.crumb{font-family:-apple-system,"SF Pro Text",Inter,Arial,sans-serif;font-size:12px;
text-transform:uppercase;letter-spacing:.06em;color:#727272}
.photo figcaption{font-size:12px;color:#727272;line-height:1.5}
.photo .credit{font-size:11px;color:#909090;display:block;margin-top:2px}
.item{padding:22px 0}
.item .impact{font-family:-apple-system,"SF Pro Text",Inter,Arial,sans-serif;font-size:16px;line-height:1.55}
.item-head a:hover,.headline a:hover,.arch li a:hover{text-decoration:underline;text-underline-offset:3px}
a{-webkit-tap-highlight-color:transparent}
details.full{margin-top:10px}
details.full summary{font-family:-apple-system,"SF Pro Text",Inter,Arial,sans-serif;
font-size:14px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#121212;
padding:14px 0;border-top:1px solid #DFDFDD;list-style:none}
details.full .fullbody{border-top:1px solid #DFDFDD;padding-top:10px}
::selection{background:#E8EEF7}
html{scroll-behavior:smooth}
.glance li{margin:0;padding:7px 0;border-bottom:1px solid #EDEDEB;font-size:16.5px;line-height:1.5}
.glance li:last-child{border-bottom:none}
.kn span{font-size:11px;text-transform:uppercase;letter-spacing:.06em}
"""

_EMOJI = re.compile("[\u2600-\u27BF\u2B50\u2B55\U0001F000-\U0001FAFF]\uFE0F?[ \u00a0]?")
def plain(s):
    """No emoji anywhere in the output (Sharma brand rule, 2026-11-15)."""
    return _EMOJI.sub("", s)

def plain_heading(title):
    """Plain labels only on news pages (DESIGN-RULES): no 'quarantined' or
    'honesty note' style section headings. The items under the heading and
    their in-text flags stay exactly as written in the report."""
    low = title.lower()
    if "quarantin" in low or "unverified" in low:
        return "Not confirmed — excluded from the confirmed items above"
    if "honesty note" in low:
        return "About the reporting window"
    return title

def shell(prefix, title, body, chip="", active=""):
    title, body = plain(title), plain(body)
    def on(key):
        return ' class="on"' if active == key else ""
    mast = "" if active == "home" else '<div class="masthead masthead--mini"><div class="mast-name">Sharma News</div></div>'
    return f"""<!DOCTYPE html>
<html lang="en" class="sk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex">
<meta name="theme-color" content="#264387">\n<meta name="color-scheme" content="light">\n<script>(function(){{try{{if(localStorage.getItem("sk-scheme")==="dark"){{var d=document.documentElement;d.setAttribute("data-scheme","dark");var m=document.querySelector('meta[name="theme-color"]');if(m)m.content=d.getAttribute("data-theme")==="track"?"#1C1C1E":"#1a2f61"}}}}catch(e){{}}}})()</script>
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="News">
<title>{title} — Sharma News</title>
<link rel="manifest" href="{prefix}manifest.webmanifest">
<link rel="apple-touch-icon" href="https://sharma-kit.sharma-crew.workers.dev/assets/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="https://sharma-kit.sharma-crew.workers.dev/assets/favicon-32.png">
<link rel="stylesheet" href="https://sharma-kit.sharma-crew.workers.dev/sharma-kit.css">
<link href="https://fonts.googleapis.com/css2?family=UnifrakturMaguntia&display=swap" rel="stylesheet">
<script src="https://sharma-kit.sharma-crew.workers.dev/sharma-kit.js" defer></script>
<style>{CSS}</style></head>
<body id="top" class="sk">
<header class="sk-header"><div class="sk-header__bar">
<div class="sk-header__lead"><a class="sk-header__logo" href="{prefix}index.html"><img src="https://sharma-kit.sharma-crew.workers.dev/assets/logo-white-header.png" alt="Sharma Electric &amp; HVAC" width="103" height="20"></a></div>
<div class="sk-header__title">Sharma News</div>
<div class="sk-header__trail"><a class="sk-header__btn" href="{prefix}more/" aria-label="More"><svg class="sk-icon"><use href="#i-more"/></svg></a></div>
</div></header>
<div class="sk-offline"></div>
<nav class="main"><div class="in">
<a href="{prefix}index.html"{on("home")}>Home</a>
<a href="{LEGAL_BASE}/">Legal</a>
<a href="{prefix}finance/index.html"{on("finance")}>Finance</a>
<a href="{prefix}finance/archive/index.html">Finance archive</a>
<a href="{prefix}tech/index.html"{on("tech")}>Tech</a>
<a href="{prefix}tech/archive/index.html">Tech archive</a>
<a href="{prefix}permits/index.html"{on("permits")}>Permit News</a>
</div></nav>
<div class="wrap">{mast}{body}</div>
<footer><div class="fin"><b>Sharma Electric &amp; HVAC</b> · Sharma News, updated daily at 5:00 AM ET. News summaries for the Sharma team. Not legal or financial advice.</div></footer>
<script>if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) {{ addEventListener("load", function(){{ navigator.serviceWorker.register("{prefix}sw.js?kit=https://sharma-kit.sharma-crew.workers.dev", {{ scope: "/sharma-news/" }}).catch(function(){{}}); }}); }}</script>
</body></html>"""
def md_to_html(md_text):
    html = markdown.markdown(md_text, extensions=["extra", "sane_lists"])
    def repl(m):
        url = m.group(1)
        return f'<a href="{url}" target="_blank" rel="noopener">{url}</a>'
    html = re.sub(r'(?<![=">])(https?://[^\s<\)\]]*[^\s<\)\]\.,;:])', repl, html)
    return html

# ---------- photos: pulled from the cited articles themselves ----------
# slot -> (file in docs/img/, alt, caption, credit). File must exist on
# disk or the slot renders empty — never a broken <img>.
IMAGES = {
 "home": {
  "legal": ("home-legal.jpg", "The U.S. Capitol dome at dusk with lit windows",
    "The U.S. Capitol at dusk — the Senate on Wednesday, Nov 18 cleared the BAAJA permitting bill's last 60-vote hurdle (final cloture 65–31), leaving only a simple-majority passage vote.",
    "Photo: Heatmap News"),
  "finance": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Wednesday, December 16: S&P 500 rose 1.17% to 6,974.08 and the Nasdaq 1.48% to 23,448.50 as chips surged 5.99% on Beijing\u2019s chip-export readout (no White House readout), the Dow snapped a five-day skid at 47,916.42, par yields rose (10-year 4.90%, 30-year 5.30%), retail sales were flat with the control group +0.7%, the NAHB December index fell to 24 \u2014 its lowest since April 2012 \u2014 MND\u2019s 30-year ticked to 7.25%, LME copper cash bounced to $11,637.00/t while COMEX front-month copper settled at a 52-week low, AAA Florida diesel fell a tenth straight day to $5.1392, Lennar missed after the close (adjusted EPS $0.79, margin 12.2%, Q1 guided to ~11%), and Caesarstone filed Chapter 11 in Delaware.",
    "Photo: Motley Fool"),
 },
 "2026-12-17": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Wednesday, December 16: stocks rebounded on chips \u2014 S&P 500 +1.17% to 6,974.08, Nasdaq +1.48% to 23,448.50, Dow +0.43% to 47,916.42, SOX +5.99% \u2014 after Beijing's readout said Trump is willing to export more chips (no White House readout), while par yields rose (10-year 4.90%, 30-year 5.30%), November retail sales were flat with the control group +0.7%, factory output fell 0.2%, the NAHB December index fell to 24, its lowest since April 2012, MND's 30-year ticked up to 7.25%, LME copper cash bounced to $11,637.00/t as COMEX front-month copper settled at a 52-week low of $5.2225/lb, AAA Florida diesel fell a tenth straight day to $5.1392, and Lennar missed after the close (adjusted EPS $0.79 vs ~$1.41 expected, margin 12.2%, Q1 guided to ~11%) as Caesarstone filed Chapter 11 in Delaware.",
    "Photo: Motley Fool"),
 },
 "2026-12-16": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Tuesday, December 15: stocks fell a second day \u2014 S&P 500 \u22121.30% to 6,893.46, its second close below 7,000, Dow \u22121.62% to 47,713.51 (fifth straight fall; 2026 gains gone), Nasdaq \u22120.87% to 23,106.43, VIX 25.40 \u2014 as headline PPI fell 0.1% on a 15.6% gasoline drop but core PPI rose 0.4% and Empire State prices paid jumped to 58.0, while the 10-year eased to 4.84%, MND's 30-year slipped 1 bp to 7.24%, LME copper cash fell to $11,510.50/t (three-month touched a one-year low), Nucor's $1,375/st stood, AAA Florida diesel fell a ninth straight day to $5.1570, Oracle rose 9.86% to $108.32 even as its 10-Q disclosed $13.3B of refundable prepayments, Nvidia fell to a new 2026 low at $119.22, builders fell 2\u20133.4% ahead of Lennar's print today, and the Trump\u2013Xi dinner ended with no truce extension announced.",
    "Photo: Motley Fool"),
 },
 "2026-12-15": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Monday, December 14: stocks fell \u2014 S&P 500 \u22121.15% to 6,984.58, its first close below 7,000 since Nov 20, Dow \u22121.01% to 48,499.55, Nasdaq \u22121.18% \u2014 as chips slid on the Nvidia China-licence letter (Nvidia \u22123.07% to $123.62, a 19-month low), while the 10-year eased to 4.86%, MND's 30-year held at 7.25%, LME copper cash broke below $12,000 to $11,696.00/t, Nucor raised HRC a 21st straight week to $1,375/st, AAA Florida diesel fell an eighth straight day to $5.1631, Oracle beat after the close (revenue $22.089B, EPS $2.04) and the G20 opened at Doral with no U.S. tariff rate set.",
    "Photo: Motley Fool"),
 },
 "2026-12-14": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Sunday, December 13 was a closed-market day: Friday's closes stand (S&P 500 7,066.17, Nasdaq 23,587.96, Dow 48,993.88, 10-year 4.88%, MND 30-year 7.25%) while Xi arrived in Miami for the G20 at Doral, Trump declined to confirm a trade-truce extension, futures reopened +0.3% to +0.5%, CME FedWatch firmed to 82.7% for a January hike, AAA Florida diesel fell a seventh straight day to $5.1840 and ICP's increase (up to +7.5%) takes effect today.",
    "Photo: Motley Fool"),
 },
 "2026-12-12": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Friday, December 11 was a partial bounce: the Nasdaq rose 1.09% to 23,587.96 and the S&P 500 rose 0.28% to 7,066.17 as chips rebounded (SOX +4.24%, Broadcom +8.72%), while the Dow slipped 0.31% to 48,993.88 and oil plunged ~6% (WTI $77.20, Brent $84.77) \u2014 the 10-year Treasury fell to 4.88%, MND's 30-year mortgage rate fell 8 bp to 7.25%, copper fell on both exchanges, Fed officials stayed hawkish and AAA Florida diesel fell to $5.2369.",
    "Photo: Motley Fool"),
 },
 "2026-12-11": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Thursday, December 10 was the reversal: the Dow plunged 1,586.58 points (\u22123.13%) to 49,148.59, the S&P 500 fell 2.91% to 7,046.57 and the VIX jumped to 26.23 after Nscale paused its West Virginia data centre for Anthropic over financing \u2014 while November CPI landed exactly on forecast (\u22120.1% m/m, +3.7% y/y), the 10-year Treasury held at 4.93%, MND's 30-year mortgage rate held at 7.33%, Freddie Mac rose to 7.23%, Nvidia fell 5.46% to $125.57 and AAA Florida diesel fell to $5.2609.",
    "Photo: Motley Fool"),
 },
 "2026-12-10": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Wednesday, December 9 was the Fed's day: a unanimous +25 bp hike to 4.00%–4.25% with a hawkish dot plot (median end-2027 4.625%) — and a market that shrugged: the 10-year rallied to 4.92%, the S&P 500 closed flat at 7,258.07 after erasing a 1.4% drop, prime repriced to 7.25%, existing-home sales printed a 16-year low, Nvidia's 10-Q landed clean after the close and builders rebounded 2–4%.",
    "Photo: Motley Fool"),
 },
 "2026-12-09": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Tuesday, December 8 snapped the two-day slide (Dow 50,738.80 +0.63%, S&P 500 7,257.08 +0.48%, Nasdaq 24,026.11 +0.84%, VIX 21.83) with Treasuries flat again (10-year 5.01%): Microsoft rose 3.99% to $476.88, Nvidia fell a fifth straight day to $129.86 (10-Q due today), builders fell 3–5% on Toll Brothers' call and NFIB optimism hit a two-year low at 95.2 — everything now waits on today's 2:00 PM ET FOMC decision and dot plot.",
    "Photo: Motley Fool"),
 },
 "2026-12-08": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Monday, December 7 was a second straight steep down day (Dow 50,420.61 −0.67%, S&P 500 7,222.54 −1.02%, Nasdaq 23,826.04 −1.49%, VIX 23.26) with Treasuries flat (10-year 5.01%): Nvidia fell another 5.72% to $130.87, Tesla 10.36% on the ended SpaceX merger talks, Anthropic 8.19%, and Toll Brothers missed after the close ($4.11 vs $4.88) and guided fiscal 2027 deliveries down to 8,500–9,500.",
    "Photo: Motley Fool"),
 },
 "2026-12-07": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Sunday, December 6 was a closed-market day with live edges: Friday's closes stand (Dow 50,760.79, S&P 500 7,297.07, 10-year 5.021%) while Sunday kept the Dec 9 hike priced at 100%, CENTCOM attributed Friday's F-16 loss to incorrect targeting by another U.S. aircraft, Bitcoin rebounded +7.78% to $46,428.74, AAA Florida diesel fell to $5.3423 and 23/5 trading launched at 9:00 PM ET.",
    "Photo: Motley Fool"),
 },
 "2026-12-06": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Saturday, December 5 was a closed-market day: Friday's closes stand (Dow 50,760.79, S&P 500 7,297.07, 10-year 5.021%) while Saturday's own prints — FedWatch at 95.6% for a +25 bp Dec 9 hike, Zillow's 30-year purchase rate at 7.31%, AAA Florida diesel at $5.3572 and Bitcoin's Saturday close at $43,078.71 — set up the FOMC week.",
    "Photo: Motley Fool"),
 },
 "2026-12-05": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Friday, December 4 was a two-shock session: November payrolls fell −6,000 against +85,000 expected with 78,000 revised away, and an OpenAI revenue report sparked an AI selloff (Nasdaq −2.37% to 24,186.78, semiconductors −6.40%, Nvidia −7.81%) — while the 10-year Treasury eased to 5.021% and MND's daily 30-year mortgage rate fell 7 bp to 7.37%.",
    "Photo: Motley Fool"),
 },
 "2026-12-04": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Thursday, December 3 was a wait-for-Friday session: the Dow fell −0.20% to 51,156.87, ending its seven-day winning streak, while the Nasdaq rose +0.34% to 24,773.02 on a +3.90% semiconductor surge, the 10-year Treasury held above 5% at 5.075% and Freddie Mac held the 30-year mortgage rate at 7.21%.",
    "Photo: Motley Fool"),
 },
 "2026-12-03": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Wednesday, December 2 was a rotation day: the Dow rose +0.63% to 51,257.32 (seventh straight gain) while the Nasdaq fell −0.45% to 24,689.01, the 10-year Treasury held above 5% at 5.076% and MND's daily 30-year mortgage rate rose 4 bp to 7.45%.",
    "Photo: Motley Fool"),
 },
 "2026-12-02": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Stocks rose Tuesday, December 1 (Nasdaq +1.31% to 24,800.05) while the 10-year Treasury jumped back above 5% (~5.05%), MND's daily 30-year mortgage rate rose 10 bp to 7.41% and builders fell a second straight day (Lennar −2.46%, PulteGroup −2.46%, D.R. Horton −2.35%).",
    "Photo: Motley Fool"),
 },
 "2026-12-01": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "November ended as the worst November since 2008 — S&P 500 −3.1% on the month, Nasdaq −3.8% — even as Monday's AI-led session rose (Nasdaq +1.45% to 24,479.21); builders fell 3–4% against the rally, copper settled at $5.4620/lb and steel rose a 19th straight week.",
    "Photo: Motley Fool"),
 },
 "2026-11-30": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "U.S. markets were closed Sunday, November 29 for the weekend, leaving Friday's closes as the standing prints (Dow 50,774.94, S&P 500 7,297.49) while OPEC+ held output targets, AAA fell an eleventh straight day and futures reopened modestly higher into Cyber Monday.",
    "Photo: Motley Fool"),
 },
 "2026-11-29": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "U.S. markets were closed Saturday, November 28 for the weekend, leaving Friday's closes as the standing prints (Dow 50,774.94, S&P 500 7,297.49) while the Fed blackout began and Black Friday's final online tally hit $13.1B.",
    "Photo: Motley Fool"),
 },
 "2026-11-28": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "Wall Street rallied in Friday's shortened session — Dow +1.18% to 50,774.94, S&P 500 +1.60%, Nasdaq +2.31% — capping the best week since April 2025, while Treasury yields rose and builders sat the rally out.",
    "Photo: Motley Fool"),
 },
 "2026-11-27": {
  "lead": ("2026-11-27-lead.jpg", "Wall Street trading floor",
    "U.S. markets were closed on Thursday, November 26 for Thanksgiving, leaving Wednesday's closes as the standing prints while futures firmed and global stocks rallied on the AI rebound.",
    "Photo: Motley Fool"),
 },
 "2026-11-26": {
  "lead": ("2026-11-26-lead.jpg", "Wall Street trading floor",
    "The Dow erased a 1,100-point intraday plunge on Wednesday, November 25 to close up 0.33% at 50,182.95, while the S&P 500 and Nasdaq closed lower after hot core PCE data.",
    "Photo: Motley Fool"),
  "inline": ("2026-11-26-inline.jpg", "New homes for sale",
    "New-home sales jumped 14.2% in October to a 701,000 annual rate — the highest of the year — as builders cut prices; the median fell 3.2% year-over-year to $391,300.",
    "Photo: Realtor.com"),
 },
 "2026-11-24": {
  "lead": ("2026-11-24-lead.jpg", "Nvidia CEO Jensen Huang",
    "Nvidia reinstated Jensen Huang as CEO on Monday, November 23 and the stock closed +31.48% at $165.05 — its best day since 2003 — snapping a seven-session losing streak as the S&P 500 rose 4.73% to 7,237.17.",
    "Photo: Reuters via CNN"),
 },
 "2026-11-23": {
  "lead": ("2026-11-23-lead.webp", "Mortgage rates chart, November 22, 2026",
    "Zillow's Sunday 30-year purchase average held at 7.18%, unchanged from Saturday — quoted money goes into Monday where Friday's panic bid left it, with Wednesday's PCE print the next test.",
    "Photo: Norada Real Estate (Zillow via Yahoo Finance)"),
 },
 "2026-11-21": {
  "lead": ("2026-11-20-lead.jpg", "Anthropic CEO Dario Amodei and President Daniela Amodei celebrate the company's IPO at Nasdaq",
    "Anthropic fell 8.5% to $88.91 on its second trading day, Friday, Nov 20 — touching $83.05, five cents above its $83 IPO price — as the S&P 500 fell 3.70% into correction.",
    "Photo: Reuters via New York Post"),
 },
 "2026-11-20": {
  "lead": ("2026-11-20-lead.jpg", "Anthropic CEO Dario Amodei and President Daniela Amodei celebrate the company's IPO at Nasdaq",
    "Anthropic's record $81.3 billion IPO — priced at $83, opened at $111.50, closed at $97.17 (+17.07%) — could not stem Thursday's rout: the S&P 500 fell 2.02% for a sixth straight day.",
    "Photo: Reuters via New York Post"),
  "inline": ("2026-11-20-inline.jpg", "A home for sale with a mortgage-rate backdrop",
    "Freddie Mac's weekly 30-year rate jumped 17 bp to 7.28% for the week ending November 19, ending four straight weekly declines.",
    "Photo: Realtor.com"),
 },
 "2026-11-19": {
  "lead": ("2026-11-19-lead.jpg", "New home construction",
    "October housing starts rose 9.9% to a 1.309 million pace, but single-family permits fell 8.7% to 772,000 — the lowest since January 2023.",
    "Photo: NAHB"),
  "inline": ("2026-11-19-inline.jpg", "A homeowner posting a for-sale sign in a front yard",
    "Pending home sales fell 4.7% in October to a record-low index of 63.0; the South fell 6.3% on the month.",
    "Photo: Getty Images via National Association of Realtors"),
 },
 "2026-11-11": {
  "lead": ("2026-11-11-lead.jpg", "Federal Reserve Governor Christopher Waller",
    "Fed Governor Christopher Waller, whose October-CPI trigger for a bigger December hike was met by the print.",
    "Photo: Reuters"),
  "inline": ("2026-11-11-inline.jpg", "Copper market",
    "Copper stayed near record levels, with China's import premium at record highs and nearby supply tight.",
    "Photo: Devdiscourse"),
 },
 "2026-11-12": {
  "lead": ("2026-11-12-lead.png", "Commodities wrap graphic, November 11, 2026",
    "The Nov 11 commodities wrap: copper settled higher on the day after a sharp fortnight's fall.",
    "Photo: The Edge"),
  "inline": ("2026-11-12-inline.jpg", "Local housing markets chart, November 2026",
    "A second look at local housing markets in November, from the housing coverage the briefing cites.",
    "Photo: Calculated Risk"),
 },
 "2026-11-13": {
  "lead": ("2026-11-13-lead.jpg", "A home for sale",
    "Existing-home sales fell 5.5% in October to 3.75 million a year — a 16-year low.",
    "Photo: Real Estate News"),
  "inline": ("2026-11-13-inline.jpg", "Copper",
    "Copper hit a four-month low on Nov 12, settling at $6.1825/lb on COMEX.",
    "Photo: Mining.com"),
 },
 "2026-11-14": {
  "lead": ("2026-11-14-lead.jpg", "Mortgage rates chart, November 13, 2026",
    "Mortgage rates jumped to 7.50% on Nov 13 — up 0.32 in three days.",
    "Photo: Mortgage News Daily"),
  "inline": ("2026-11-14-inline.jpg", "Construction materials",
    "Producer prices: construction materials and components are up 6.2% year-over-year.",
    "Photo: United States Real Estate Investor"),
 },
 "2026-11-15": {
  "lead": ("2026-11-15-lead.jpg", "Copper market update graphic, November 14, 2026",
    "Copper market update, Nov 14: COMEX at $6.05–6.08/lb and LME copper at its lowest since July.",
    "Photo: So OK Trading"),
  "inline": ("2026-11-15-inline.jpg", "U.S.–China trade",
    "The U.S. and China held their first trade-council meeting ahead of the Trump–Xi talks, discussing a “$30 billion-for-$30 billion” tariff-cut arrangement.",
    "Photo: Reuters"),
 },
}

def photo_html(entry, prefix, cls=""):
    if not entry:
        return ""
    fname, alt, caption, credit = entry
    if not (IMG / fname).exists():
        return ""
    return (f'<figure class="photo {cls}"><img src="{prefix}img/{fname}" alt="{alt}" loading="lazy">'
            f'<figcaption>{caption}<span class="credit">{credit}</span></figcaption></figure>')

# ---------- at-a-glance + key numbers (from each report's own summary) ----------
FIN_GLANCE = {
 "2026-12-17": [
   "Wednesday, December 16 was a chip-led rebound: S&P 500 6,974.08 (+80.62, +1.17%), Dow 47,916.42 (+202.91, +0.43%) \u2014 snapping a five-session losing streak \u2014 Nasdaq 23,448.50 (+342.07, +1.48%), back positive for 2026, Russell 2000 2,606.77 (+0.82%), VIX 23.77 (−6.42%), SOX 9,369.93 (+5.99%) after China's foreign ministry said Trump told Xi the U.S. is willing to export more chips; the White House issued no readout. Bonds went the other way: par 10-year 4.90% (+6 bp), 2-year 4.71% (+4 bp), 30-year 5.30% (+6 bp); dollar ~106.6, highest since March 2025; funds target 4.00%\u20134.25%, prime 7.25%.",
   "The data resolved hawkish: November retail sales flat (0.0% m/m, $748.7B, +6.2% y/y; October revised to +0.3%) but the GDP-feeding control group rose 0.7% vs 0.4% forecast, gas stations −5.3%, building-material dealers −0.1%; November industrial production fell 0.1% and factory output fell 0.2% against a forecast gain, capacity utilization 76.7%; flash December manufacturing PMI 52.2. FedWatch Wednesday reads held ~80\u201382% for a Jan 26\u201327 hike (late read 80.4% / 19.6% hold; March cumulative +50 bp 53.2%); futures price ~2.1 more hikes by Oct 2027.",
   "Housing was the day's story: NAHB December HMI fell to 24 (consensus 25), the lowest since April 2012 \u2014 current sales 26 (−2), expectations 30, buyer traffic 16; 42% of builders cutting prices (from 46%) at an average cut of 7% (from 6%, largest since Dec 2022), 64% offering incentives; South three-month average 24 (−3), West 19. NAHB forecasts a further decline in single-family construction in 2027. MND 30-year 7.25% (+1 bp), 15-year 6.85%, FHA 6.86%, VA 6.87%, jumbo 7.40%; MBA (w/e Dec 11): applications −0.9% a third straight week, purchase −16% y/y, contract rate 7.32% (from 7.35%); Freddie Mac 7.23% stands to today.",
   "Copper split: LME cash $11,637.00/t (+$126.50, +1.10%), three-month $11,700.00/t, stocks 341,700 t (+3,450), contango $63.00 (12th session); COMEX front-month December settled $5.2225/lb (−0.40%), a 52-week low. Lumber Jan27 closed ~$554.50 (CME's published Dec 15 settlement $554.00); Nucor HRC $1,375/st stands, no new letter; no new PVC or R-454B print. Oil rebounded on a surprise EIA draw and Gulf tanker attacks: WTI $78.34 (+2.97%), Brent $86.18 (+3.62%); EIA crude −2.074M bbl to 422.481M, gasoline +3.109M, distillate +0.637M. AAA Wednesday: U.S. regular $3.3793, U.S. diesel $5.1868; Florida regular $3.3140 (+0.03c), Florida diesel $5.1392 (−1.78c, tenth straight new low). Gold most-active Feb $3,638.80 (−2.66%), front silver $41.381 (−3.63%). Bitcoin $44,038.03 (−0.61%).",
   "Builders fell in the regular session \u2014 DHI $132.73 (−1.32%), PHM $114.70 (−1.23%), LEN $69.93 (−2.14%) \u2014 and Lennar then missed after the close: Q4 GAAP EPS $0.06, adjusted $0.79 vs ~$1.41\u20131.44 consensus, revenue $7.65B vs ~$8.71B expected, deliveries 19,448 (−16%), new orders 15,954 (−20%), average price $378,000, home-sales gross margin 12.2% (14.4% before $163M of impairments), Q1 FY27 guided to ~16,000 orders, ~15,500 deliveries and an ~11% margin at ~$350,000; shares fell ~6\u20139% after hours. Micron rose 7.87% to $801.79 on Apple's ~$8.5B memory commitment at its Manassas plant; Nvidia $123.28 (+3.41%) off a $118.25 intraday 52-week low; AMD $454.45 (+9.30%).",
   "Altos Florida unchanged a sixth straight read (page dated Thu Dec 17: $470,000 / 86,633 / MAI 30 / $246 per sq ft / median DOM 91 / 43% cut). Bankruptcy: Caesarstone filed Chapter 11 Wednesday (D. Del. 26-11994) after a ~$47.7M silica judgment \u2014 ~700 silica claims stayed, DIP commitment up to $35M from Klirmark ($15M on interim order), sale process while operating; no other U.S. construction filing dated Wednesday. Today, Thu Dec 17: November housing starts + Freddie Mac weekly, ECB and Bank of England decisions, Lutnick Senate testimony on export controls, Lennar call 11 AM ET, Micron after the close. Ahead: next NAHB Jan 19, 2027; D.R. Horton reports Jan 19; Section 301 comments due Jan 5; China truce expires Jan 10.",
 ],
 "2026-12-16": [
   "Tuesday, December 15 was a second straight down day, and it took the year's gains with it: S&P 500 6,893.46 (\u221291.12, \u22121.30%) \u2014 a second close below 7,000 \u2014 Dow 47,713.51 (\u2212786.04, \u22121.62%), a fifth straight fall and its first close lower year-to-date since April, Nasdaq 23,106.43 (\u22120.87%), also negative for 2026, Russell 2000 2,585.55 (\u22121.34%), VIX 25.40 (+3.21%), SOX \u22120.52%. Par yields eased: 10-year 4.84% (\u22122 bp, lowest since Nov 5), 2-year 4.67% (\u22125 bp), 30-year 5.24% flat; funds target 4.00%\u20134.25%, prime 7.25%.",
   "November PPI split: headline \u22120.1% m/m (gasoline \u221215.6%, goods \u22121.4%) but core +0.4% m/m, ex-food/energy/trade +4.9% y/y, core goods +5.5% y/y; October revised down to +0.1%/+6.3%. Empire State December jumped to 15.9 (consensus ~10.0): prices paid 58.0 (+12.1), prices received 35.5 (highest since Jun 2022), factory employment 25.0 \u2014 an all-time survey high. NY Fed President Williams called inflation 'persistently too high' and dropped his gradual-pace language; Goldman pulled its final-hike call to January; FedWatch Tuesday reads ~80\u201382% for a Jan 26\u201327 hike (late read 80.4%), down from ~85% Monday, with March cumulative +50 bp ~49.9%.",
   "Mortgages inched down: MND 30-year 7.24% (\u22121 bp, lowest since Nov 9), 15-year 6.86%, FHA 6.85%, VA 6.86%, jumbo 7.40%; Zillow purchase snapshot 6.98% (\u22126 bp, separate basis); Freddie Mac 7.23% stands to Thu Dec 17. Copper pulled back in London: LME cash $11,510.50/t (\u2212$185.50, \u22121.6%), three-month $11,580.00/t, stocks 338,250 t (+3,925), contango $69.50 (11th session), three-month touched $11,490.50 intraday \u2014 a one-year low; COMEX front $5.2435/lb (+0.16%). Lumber Jan27 closed $555.00 (Monday's CME settlement confirmed $553.50, resolving last edition's quarantine). Nucor HRC $1,375/st stands \u2014 no new Tuesday letter; no new PVC or R-454B print.",
   "Oil hit four-month lows: WTI $76.08 (\u22121.9%, lowest since Aug 5), Brent $83.17 (\u22121.9%). AAA Tuesday: U.S. regular $3.3967, U.S. diesel $5.2166; Florida regular $3.3137 (+0.96c), Florida diesel $5.1570 (\u22120.61c, ninth straight new low for this run). Gold most-active Feb $3,738.10 (+1.31%), front silver $42.938 (+2.89%). Bitcoin $44,306.35 (\u22123.13%), Ether $1,381.24. Builders fell again: DHI $134.50 (\u22123.36%), PHM $116.13 (\u22123.12%), LEN $71.46 (\u22121.95%) \u2014 Lennar reports today, Wed Dec 16, after the close (cons. EPS ~$1.44, revenue ~$8.73B).",
   "Oracle was the S&P 500's best stock (+9.86% to $108.32) on Monday night's print and a reported $42B of new Google/Meta cloud contracts \u2014 but its 10-Q, filed Tuesday at 4:10 PM ET, disclosed $13.3B of refundable customer prepayments ($6.5B current + $6.8B non-current) tied to the November 19 chip-access rule, more than the $11.9B of net prepayments received in H1 FY27. Nvidia fell 3.56% to $119.22, a new 2026 low, after Reuters reported it is suspending shipments of several compliant AI chips to Chinese customers. The Trump\u2013Xi dinner at Doral (~2.5 hours) closed the G20 with no truce extension announced \u2014 USTR Greer noted an extension need not be announced yet; the Jan 10, 2027 expiry stands, Section 301 comments due Jan 5.",
   "Carrier residential +8% and Wilo pumps +7.5% took effect Tuesday (ICP up to +7.5% and Dayus +6% took effect Monday). Altos Florida unchanged a fifth straight read (page dated Wed Dec 16: $470,000 / 86,633 / MAI 30 / $246 per sq ft / median DOM 91 / 43% cut). Bankruptcy: fiber carrier Brightspeed filed Chapter 11 Tuesday (S.D. Tex. 26-90841, ~$12.0B funded debt, $2.5B DIP); contractor Dycom holds ~$116.5M contingent exposure and $194.3M of receivables/contract assets \u2014 no U.S. construction Chapter 11 dated Tuesday. Today, Wed Dec 16: retail sales + industrial production 8:30/9:15 AM ET, NAHB December (consensus 25), MBA, Lennar after close. Ahead: Freddie Mac + housing starts Thu Dec 17, Micron Thu after close, ECB/BoE Thu, BoJ Fri Dec 18; next PPI Jan 14, 2027.",
 ],
 "2026-12-15": [
   "Monday, December 14 was a full trading day, and a down one: S&P 500 6,984.58 (\u221281.59, \u22121.15%) \u2014 first close below 7,000 since Nov 20 \u2014 Dow 48,499.55 (\u22121.01%), Nasdaq 23,308.75 (\u22121.18%), Russell 2000 2,620.58 (\u22120.97%), VIX 24.61 (+5.85%); chips led down (SOX \u22123.07%) after a bipartisan Senate letter urged Commerce to suspend Nvidia's China chip-export licences \u2014 Nvidia \u22123.07% to $123.62, a 19-month low. Bonds eased: par 10-year 4.86% (\u22122 bp), 2-year 4.72%, 30-year 5.24%; funds target 4.00%\u20134.25%, prime 7.25%.",
   "January pricing held its weekend firmness: CME FedWatch ~85% for a Jan 26\u201327 hike (from ~69% a week earlier; cumulative +50 bp through March ~51.2%); prediction markets lower at ~77%\u201378.5% (separate series); dollar index ~105.71, a 21-month high. Mortgages flat: MND 30-year 7.25% (unchanged), 15-year 6.87%, FHA 6.87% (+1 bp), VA 6.89% (+2 bp), jumbo 7.41% (+1 bp); Zillow purchase 7.04% (unchanged); Freddie Mac 7.23% stands to Thu Dec 17.",
   "Copper broke below $12,000 on the officials: LME cash $11,696.00/t (\u2212$311.00), three-month $11,758.00/t, stocks 334,325 t; COMEX front month $5.2350/lb (\u22122.86%). Steel's escalator ran a 21st week: Nucor HRC $1,375/st (+$10), CSI $1,445 (+$10), lead times 3\u20135 weeks. Lumber essentially unchanged (~$553.50\u2013$554.00; exact settlement quarantined). No new PVC or R-454B print.",
   "Oil steadied after Friday's ~6% plunge: WTI $77.52 (+0.41%), Brent $84.78 (+$0.01) on Hormuz tanker strikes. Fuel fell an eighth day: AAA Monday \u2014 U.S. regular $3.4171, U.S. diesel $5.2403; Florida regular $3.3041 (\u22121.05c), Florida diesel $5.1631 (\u22122.09c, eighth straight new low for this run). Gold front month $3,667.30/oz (\u22121.43%), most-active Feb $3,689.60; silver $41.730 (\u22123.61%). Bitcoin $45,740.22 (\u22123.91%). Builders fell 3\u20134%: DHI $139.17, PHM $119.87, LEN $72.88 \u2014 Lennar reports Wed Dec 16 after the close.",
   "After the close Oracle beat: Q2 FY27 revenue $22.089B (+38%) vs ~$21.33B consensus, non-GAAP EPS $2.04 vs $1.89; cloud revenue $14.3B (+80%), RPO $638B, Q2 free cash flow \u2212$24.4B on ~$30.8B capex; FY27 EPS guidance raised to $8.10+; shares spiked ~+4\u20136% after hours, then faded toward flat on the call. G20 day one at Doral: Xi criticised protectionism, Trump announced a Russia\u2013Ukraine Christmas ceasefire (Dec 24\u201326) and signed a U.S.\u2013Argentina tech memo; Vietnam and India statements announced \u2014 but neither sets a U.S. tariff rate (USTR Section 301 still governs: Vietnam up to 35% / 20% with agreement, India up to 25% / 17%; comments due Jan 5); the China truce still expires Jan 10, no extension \u2014 Trump\u2013Xi dinner tonight.",
   "Altos Florida unchanged a fourth read (page dated Tue Dec 15: $470,000 / 86,633 / MAI 30 / 43% cut). Today, Tue Dec 15: November PPI + Empire State at 8:30 AM ET (headline consensus \u22120.2% m/m / +5.8% y/y Econoday, \u22120.1% / +6.0% Dow Jones); Carrier residential (+8%) and Wilo pumps (+7.5%) take effect; Trump\u2013Xi dinner tonight. Ahead: retail sales + industrial production Wed, Lennar Wed after close, Freddie Mac Thu Dec 17, ECB/BoE Thu, BoJ Fri Dec 18. No new U.S. construction filing dated Monday.",
 ],
 "2026-12-14": [
   "Sunday, December 13 was a closed-market day \u2014 Friday's closes stand: S&P 500 7,066.17 (+0.28%), Nasdaq 23,587.96 (+1.09%), Dow 48,993.88 (\u22120.31%), Russell 2000 2,646.16, VIX 23.25; par 10-year 4.88%, 2-year 4.74%, 30-year 5.26%; MND 30-year 7.25%; WTI $77.20, Brent $84.77; LME copper cash $12,007.00/t, COMEX $5.3890/lb. Funds target 4.00%\u20134.25%, prime 7.25%.",
   "Xi arrived in Miami Sunday for the G20 at Trump National Doral (Mon\u2013Tue Dec 14\u201315, Trump\u2013Xi dinner Tuesday night); asked Sunday whether Xi had agreed to extend the trade truce (expires Jan 10, 2027), Trump declined to confirm \u2014 the extension is still verbal only. Futures reopened firmer Sunday evening: S&P 500 futures +0.4%, Nasdaq 100 +0.3%, Dow +0.3% (Barron's, after 6 PM ET); Reuters' early-Monday wrap: S&P futures +0.5%, Brent +0.3% to $85.01, WTI +0.2% to $77.34, Nikkei +2.0%.",
   "January pricing firmed over the weekend: CME FedWatch (Sun evening, via Jin10) 82.7% for a +25 bp hike at the Jan 26\u201327 FOMC (hold 17.3%), up from ~73.5% Friday, with cumulative +50 bp through March at 53.2%; prediction markets sat lower at ~74.5%\u201378% (separate series). Mortgages unchanged: MND Friday 7.25% stands; Zillow Sunday purchase 7.04% (\u221227 bp on the week); Freddie Mac 7.23% stands to Thu Dec 17.",
   "Copper: no Sunday settlement \u2014 Friday officials stand (LME cash $12,007.00/t, stocks 332,850 t; COMEX $5.3890/lb); Sunday's weekly review puts Friday's London three-month close at $11,978.50/t, \u22123.3% on the week, below $12,000 on a closing basis. Lumber stands (Madison $456/mfbm, CME $553.50); Nucor $1,365/st stands, weekly letter due today. No new PVC or R-454B print.",
   "Fuel fell a seventh day: AAA Sunday \u2014 U.S. regular $3.4228 (\u22121.11c), U.S. diesel $5.2756; Florida regular $3.3146 (\u22121.46c), Florida diesel $5.1840 (\u22122.76c, seventh straight new low for this run). Bitcoin flat: Binance Sunday candle $47,601.21 (\u22120.05%); weekly close $47,587 ended a nine-week losing streak (+2.54%). Gold stands at Friday's $3,753.40/oz. Altos Florida unchanged a third read ($470,000 / 86,633 / MAI 30 / 43% cut). Builders stand (DHI $143.82, PHM $124.04, LEN $75.99).",
   "Today, Mon Dec 14: G20 opens at Doral; ICP residential (up to +7.5%) and Dayus (+6% avg) take effect; Nucor letter due; Oracle reports after the close (cons. EPS $1.89, revenue $21.33B). Ahead: Carrier residential +8% and Wilo +7.5% Tue Dec 15, PPI Tue, retail sales Wed, Lennar Wed Dec 16 after the close, ECB/BoE/BoJ Dec 17\u201318. No new U.S. construction filing dated Sunday.",
 ],
 "2026-12-12": [
   "Friday, December 11 was a partial bounce, not a repair: Nasdaq +1.09% to 23,587.96, S&P 500 +0.28% to 7,066.17, Dow \u22120.31% to 48,993.88, Russell 2000 \u22120.26% to 2,646.16, VIX 23.25 (\u221211.36%) \u2014 the week still ended down 3.16% (S&P), 3.48% (Dow), 4.57% (Russell). Chips rebounded (SOX +4.24% to 9,167.84; Broadcom +8.72%, Micron +6.62%, Nvidia +1.56% to $127.53) while neoclouds fell again.",
   "Oil plunged ~6% \u2014 WTI settled $77.20 (\u2212$4.71, \u22125.75%), Brent $84.77 (\u2212$5.41, \u22126.00%), both lowest since August \u2014 after the House passed a War Powers resolution 213\u2013208 on Iran and the Knesset voted 58\u201350 to install Eisenkot as prime minister. Bonds rallied on it: par 10-year 4.88% (\u22125 bp), 2-year 4.74% (\u22124 bp), 30-year 5.26%, 10s\u20132s +14 bp.",
   "Mortgages followed bonds down: MND 30-year fell 8 bp to 7.25%, its lowest since November 9 (FHA 6.86%, VA 6.87%); Freddie Mac's weekly 7.23% (15-yr 6.51%) stands. The Fed stayed hawkish \u2014 Goolsbee: inflation 'getting worse' in services; Waller: the dot plot is 'a very hawkish signal,' 25 + 25 = 50; FedWatch January ~73.5%; UBS now expects January and March hikes.",
   "Copper fell on both exchanges: LME officials cash $12,007.00/t (\u2212$263.00), three-month $12,055.50/t, contango $48.50/t (ninth straight session), stocks 332,850 t; COMEX front-month December settled $5.3890/lb (\u22121.57%; \u22123.39% on the week). CME lumber rose $2.00 to $553.50; Nucor's $1,365/st stands (next letter Mon Dec 14).",
   "Fuel fell a fifth day: AAA Friday \u2014 U.S. regular $3.4514, U.S. diesel $5.3377; Florida regular $3.3479, Florida diesel $5.2369 (\u22122.40c, fifth straight new low for this run). Gold $3,753.40/oz (+0.20%). Bitcoin $46,962.88 (+0.09%). Builders stabilised: DHI $143.82 (+0.41%), PHM $124.04 (+0.28%), LEN $75.99 (+0.20%). Altos Florida finally moved (median list $470,000, inventory 86,633, MAI 30, 43% cut). Senate passed the stopgap 82\u201314 \u2014 funded through March 19, 2027. Saturday: markets closed.",
 ],
 "2026-12-10": [
   "The Fed hiked as priced — +25 bp to 4.00%–4.25% on a unanimous 12–0 vote, the second hike of 2026 — and the dot plot shifted sharply hawkish: median end-2027 dot 4.625% (two more hikes), nine of 18 officials at two 2027 hikes, eight at three, one at cuts; 2027 PCE median up to 2.4%. Banks moved prime to 7.25% from 7.00%, effective today, Thu Dec 10. Post-statement January-hike pricing rose to ~69%–76% (from ~67%).",
   "Bonds rallied on hike day: par 10-year 4.92% (−9 bp, first sub-5% print of this run), 2-year 4.78% (−5 bp), 5-year 4.78% (−7 bp), 30-year 5.31% (−7 bp), 10s–2s +14 bp — Warsh's press conference read as vaguer than his dots. Stocks erased a 1.4% post-statement drop to close flat: Dow 50,735.17 (−0.01%), S&P 500 7,258.07 (+0.01%), Nasdaq 24,063.38 (+0.16%), Russell 2000 2,734.86 (+0.68%), VIX 20.73 (−5.04%). COMEX gold settled $3,801.80/oz (+0.12%).",
   "The rotation reversed in a day: chips snapped five down days (SOX +3.29% to 9,228.14; Nvidia +2.28% to $132.82) while Tuesday's software leaders gave it back (Microsoft −3.98% to $457.89) and Tesla fell a fourth day (−4.30% to $349.02); SpaceX +2.11%. After the close Nvidia filed its delayed 10-Q (4:41 PM ET): revenue $115.8B (+103%), Data Center $107.6B, net income $65.3B, EPS $2.70, margin 74.8%, NO restatement — two material weaknesses confirmed, SEC/DOJ/Commerce investigations disclosed, fines 'reasonably possible'; Q4 guide $130B ±3%; Huang's salary cut to $1; stock +~1.6% after hours.",
   "November existing-home sales fell 6.2% to 3.49M — lowest since July 2010, below the 3.65M consensus, −14.7% year over year — median $409,400 (−0.1% y/y, second straight annual decline), inventory 1.50M (5.2 months), South 1.59M (−15.0%). Mortgages eased anyway: MND 30-year 7.33% (−2 bp, lowest since Nov 30; 15-yr 6.94%, FHA 6.95%, VA 6.97%), Zillow purchase 30-year 7.16% (−5 bp), VA 6.72%; MBA weekly (w/e Dec 4): contract rate 7.35% (from 7.28%), purchase applications −4%. Freddie Mac's 7.21% stands until today's release.",
   "Builders reversed Tuesday's slide in full on the 10-year's drop: D.R. Horton $148.31 (+2.3%), PulteGroup $128.05 (+4.0%), Lennar $79.22 (+3.8%), Toll Brothers $142.69 (+4.4%). Inputs rose: LME copper officials cash $12,195.00/t (+$99.50), three-month $12,265.00/t (+$105.00), stocks 336,500 t; COMEX front month settled $5.5785/lb (+1.38%); CME lumber front month closed $550.50 (+$4.50); Nucor's $1,365/st stands (next letter Mon Dec 14).",
   "Oil fell on a fifth straight stock build: EIA crude +2.4M bbl to 424.6M (gasoline +4.4M, distillate +5.9M); WTI settled $82.01 (−0.34%), Brent $89.70 (−1.16%, lowest in over two weeks). AAA Wednesday: U.S. regular $3.4609, U.S. diesel $5.4111 (−3.02¢); Florida regular $3.3811, Florida diesel $5.2900 (−2.03¢, a third straight new low for this run). Bitcoin jumped: Binance candle closed $50,433.05 (+6.56%). Altos Florida identical a fifth read (median list $469,999, inventory 86,905, MAI 30). One Florida trade-adjacent bankruptcy dated Wednesday: SJ Woodwork & Cabinetry LLC, Groveland (Ch. 11 Sub V). Ahead today: CPI + Freddie Mac Thu Dec 10; funding expires after Fri Dec 11; ICP +7.5% Dec 14, Carrier +8% Dec 15."],
 "2026-12-09": [
   "Tuesday, December 8 snapped the two-day slide at the index level only: Dow 50,738.80 (+318.19, +0.63%), S&P 500 7,257.08 (+34.54, +0.48%), Nasdaq 24,026.11 (+200.07, +0.84%), VIX 21.83 (−1.43, −6.15%) — while the Russell 2000 fell a third straight day to 2,716.49 (−0.32%) and chips fell a fifth (SOX 8,933.82, −0.65%). The FOMC decision, dot plot and Warsh press conference land today, Wednesday, December 9, at 2:00 PM ET.",
   "The rebound was a software rotation: Microsoft +3.99% to $476.88 and cybersecurity led, while Nvidia fell a fifth straight day to $129.86 (−0.77%) with its delayed 10-Q due today; Tesla slipped to $364.70 (−0.93%), SpaceX rebounded 5.40% to $135.13 (back above its $135 IPO price) and Anthropic recovered 0.97% to $116.80. Bonds barely moved: par 10-year 5.01% (unchanged), 2-year 4.83% (+4 bp), 30-year 5.38% (+1 bp), and the $39B 10-year reopening cleared strong at 4.977% (bid-to-cover 2.64). FedWatch held the hike at 100% all day — 94.6%–94.9% for +25 bp, 5.1%–5.4% for +50 bp, hold 0% (prime 7.00% → 7.25%); January cumulative pricing is ~64.8% for +50 bp.",
   "Tuesday's data split: Q3 productivity was revised sharply up to +4.9% (from +3.6%) with unit labour costs down −2.0% — the disinflationary print — while the October trade deficit widened 15.0% to $120.3B on record imports of $451.6B (+5.8%) driven by AI capital-goods buying. NFIB November optimism fell 2.6 points to 95.2, its lowest since October 2024 (Uncertainty 89, +5; expected conditions net −9%, −17 points; expected easier credit net −6%).",
   "Mortgages were flat where it matters: MND daily 30-year 7.35% (unchanged; 15-year 6.95%, FHA 6.96%, VA 6.97%, jumbo 7.71%, −1 bp), while Zillow's purchase table eased — 30-year 7.21% (−10 bp), 7/1 ARM 6.67% (−18 bp) — even as its VA average rose 17 bp to 6.81%. Freddie Mac's 7.21% stands until Thursday. Bitcoin paused: Tuesday's Binance candle closed at $47,328.08 (−0.21%).",
   "Toll Brothers' morning call filled in Monday night's miss: a demand break that began in late September, October the weakest month, incentives up to ~9% from 7.5%, fiscal 2027 operating cash flow guided to ~$700M from $1.2B and absorption down to ~18 homes/community/year from 24 — the stock closed at $136.71 (−5.48%) and production builders fell against a rising tape: D.R. Horton $144.98 (−2.7%), PulteGroup $123.12 (−4.0%), Lennar $76.32 (−2.9%).",
   "Inputs steadied and oil reversed: LME copper officials rose (cash $12,095.50/t, three-month $12,160.00/t, stocks 338,925 t) as China's November imports hit a two-year high at 503,000 t; COMEX's continuous series rose to $5.5025/lb (+0.61%); CME lumber (Jan 2027) settled unchanged at $546.00; Nucor's $1,365/st stands. WTI settled $82.29 (+0.86%) and Brent $90.75 (+0.96%) — but the EIA's December outlook has Brent averaging $85/bbl in 2027 and U.S. gasoline $3.52/gal. AAA Tuesday: Florida diesel $5.3103 (−1.16¢, another new low for this run). Ahead: existing home sales this morning, FOMC 2 PM ET, CPI + Freddie Mac Thu Dec 10; ICP +7.5% Dec 14, Carrier +8% Dec 15. No Florida construction bankruptcy dated Tuesday."],
 "2026-12-08": [
   "Monday, December 7 was a second straight steep down day: Dow 50,420.61 (−340.18, −0.67%), S&P 500 7,222.54 (−74.53, −1.02%), Nasdaq 23,826.04 (−360.74, −1.49%), Russell 2000 2,725.26 (−1.72%), VIX 23.26 (+1.59, +7.34%) — with the Treasury par curve unchanged (10-year 5.01%, 2-year 4.79%, 30-year 5.37%), so the fall was single-name, not a borrowing-cost event. Monday's closing FedWatch print held the Dec 9 hike at 100%: 94.6% for +25 bp to 4.00%–4.25%, 5.4% for +50 bp, hold 0% (prime 7.00% → 7.25% on the expected move). The FOMC opens today, Tuesday, December 8.",
   "The drags were the same two stories, one day older: Nvidia fell another 5.72% to $130.87 on its late 10-Q and disclosed material weaknesses (deadline Wednesday, Dec 9, FOMC day; Citi cut its target to $190), and Tesla fell 10.36% to $368.12 after Tesla and SpaceX filed 8-Ks ending their merger talks over valuation (SpaceX −2.89% to $128.20). Anthropic fell 8.19% to $115.68 from Friday's $126.00 after CEO Amodei's Sunday post backing a global, verifiable AI pause only if China joins. Semiconductors fell nearly 4%.",
   "Monday's data argued both ways and moved nothing: the NY Fed's November Survey of Consumer Expectations put one-year inflation expectations at 3.5% (−0.4 pp; three-year 3.2%, five-year 3.0% unchanged) while the perceived probability of losing a job rose to 15.4% — highest since March 2025 — and households reported credit harder to get. October consumer credit rose just $6.15B (consensus +$14.1–14.2B; September revised to +$26.09B), with revolving credit contracting at a 2.6% annual rate; total outstanding $5.2244T.",
   "Mortgages eased at the conforming end and jumped at the jumbo end: MND daily 30-year 7.35% (−2 bp; 15-year 6.95%, FHA 6.95%, VA 6.97%) with the 30-year jumbo +30 bp to 7.72%; Zillow's purchase table unchanged (30-year 7.31%, 5/1 ARM 7.13%, 7/1 ARM 6.85%, VA 6.64%); Freddie Mac's 7.21% stands until Thursday. Bitcoin extended Sunday's rebound: Monday's Binance candle closed at $47,428.06 (+$999.32, +2.15%; range $45,867.57–$48,766.96).",
   "Toll Brothers missed after the close: fiscal Q4 EPS $4.11 vs $4.88 Zacks / $4.86 FactSet consensus ($4.58 a year ago), home sales revenue $3.55B (+4%) on 3,432 deliveries at ~$1,034,000 (just under the 3,450–3,550 guide), adjusted gross margin 25.3% (from 27.1%), net contract value −16% to $2.11B, backlog $4.81B / 4,097 homes — and fiscal 2027 guided to just 8,500–9,500 deliveries at a 25.0% margin; shares fell sharply after hours. Regular-session builders held up: D.R. Horton $149.00 (−0.4%), PulteGroup $128.21 (flat), Lennar $78.57 (−1.4%).",
   "Inputs split: COMEX December copper essentially flat at $5.5770/lb vs Friday's $5.5780, but LME officials fell (cash $12,075.50/t, three-month $12,145.00/t, stocks 340,650 t) and the LME three-month close dropped 2.65% to $12,057.50/t; CME lumber (Jan 2027) settled $546.00 (+$6.50); Nucor raised HRC spot $20 to $1,365/st — a 20th straight weekly increase (CSI $1,435). Oil fell a third day: WTI $81.59 (−1.88%), Brent $89.89 (−1.90%), lowest since Nov 23. AAA Monday: Florida diesel $5.3219 (−2.04¢, new low for this run), Florida regular $3.4150. A. O. Smith's +9.5% took effect Monday; FOMC decision + Nvidia 10-Q deadline Wed Dec 9, CPI Thu Dec 10, funding expires after Fri Dec 11."],
 "2026-12-07": [
   "U.S. cash markets were closed Sunday, December 6 — Friday's closes stand (Dow 50,760.79, S&P 500 7,297.07, Nasdaq 24,186.78, VIX 21.67, 10-year 5.021%, MND daily 30-year 7.37%, Freddie Mac 7.21%). Sunday's FedWatch prints cluster at 94.6%–96.6% for +25 bp and the balance for +50 bp at the Dec 8–9 FOMC (hold 0%, cut 0% — a hike at 100% in every print; 12:30 PM ET print 96.6% / 3.4%); futures imply 89 bp of tightening by July (Reuters), Citi expects another +25 bp in January, and short-term futures now price two additional 2027 hikes, down from three. Prime stands at 7.00%, repricing to 7.25% on Wednesday's expected move.",
   "President Trump posted at 10:15 AM ET Sunday demanding a 'giant' rate cut — 'there is no real inflation, there is deflation,' housing 'dead' because of the Fed — against October PCE at +3.8% y/y (core +3.3%). Pricing did not move. Futures reopened firm (Dow futures +22, +0.04%, shortly after 6 PM ET) then faded: S&P 500 futures −0.2% and Nasdaq futures −0.5% in Reuters' Asia wrap, Dow futures −0.23% at 10:16 PM ET; the 10-year held at 5.016%. At 9:00 PM ET, 23/5 trading began on Nasdaq, NYSE Arca, Cboe EDGX, MEMX and 24X — 23 hours a day, five days a week; Nvidia traded around $137.50 overnight vs Friday's $138.81 close.",
   "UPDATE on Friday's F-16: CENTCOM said Sunday its preliminary assessment is 'incorrect targeting by another U.S. aircraft' — friendly fire; the pilot remains in good condition and a full investigation is ongoing. Separately Sunday, U.S. aircraft disabled the Angola-flagged tanker M/T Fogas in the Gulf of Oman for attempting to breach the blockade. Crude shrugged: Brent +0.3% to $91.95, U.S. crude +0.3% to $83.39 in Sunday-evening trade, with Gulf flows at ~80% of pre-war levels. The IRGC's five-tanker claim remains UNVERIFIED.",
   "Bitcoin reversed Saturday's slide: Sunday's Binance candle closed at $46,428.74 (+$3,350.03, +7.78%; range $42,938.99–$47,314.31) — still −18.85% over five sessions and almost −22% on the week. Zillow Sunday: purchase rates unchanged across the board (30-year 7.31%, 15-year 6.61%, 5/1 ARM 7.13%, VA 6.64%); refinance 30-year eased 7 bp to 7.52%. AAA Sunday: U.S. regular $3.4796 (+0.01¢), U.S. diesel $5.4939 (−2.00¢); Florida regular $3.4226 (−1.06¢), Florida diesel $5.3423 (−1.49¢) — a new low for this run.",
   "Florida housing UPDATE (PBP, Dec 6): Miami-Dade 7.5 months of houses vs 16.2 of condos, Palm Beach 5.7 vs 9.9, Broward 6.1 vs 14.6, Martin 6.5 vs 7.6, St. Lucie 7.7 vs 10.9; 20,826 of 48,522 listings (42.9%) have cut price. Altos' Dec 7 page is identical again (median list $469,999, inventory 86,905, MAI 30) — no new weekly move. Inputs had no Sunday session: COMEX copper's Friday settle $5.5780/lb, CME lumber last $535.00 and SMU steel $1,405/st stand; Nucor's letter is due today and SMU's Tuesday.",
   "Today, Monday, December 7: A. O. Smith's 9.5% water-heater increase takes effect (ACHR News); Toll Brothers reports after the close (Zacks consensus $4.88 vs $4.58; guided deliveries 3,450–3,550 at $995,000–$1,005,000 ASP; adjusted home-sales gross margin guided to 26%, −110 bp). Ahead: FOMC decision + dot plot Wed Dec 9 at 2 PM ET — the same day as Nvidia's 10-Q deadline — then CPI, Freddie Mac and Huang's classified House Intelligence session Thu Dec 10; federal funding expires after Fri Dec 11. No construction-trade bankruptcy dated Sunday was found."],
 "2026-12-06": [
   "U.S. markets were closed Saturday, December 5 — Friday's closes stand (Dow 50,760.79, S&P 500 7,297.07, Nasdaq 24,186.78, VIX 21.67, 10-year 5.021%, MND daily 30-year 7.37%, Freddie Mac 7.21%). Saturday priced next week instead: CME FedWatch (Sat, Motley Fool) 95.6% for +25 bp and 4.4% for +50 bp at the Dec 8–9 FOMC (hold 0%), and all 93 Reuters-polled economists expect +25 bp to 4.00%–4.25% (prime 7.00% → 7.25%). Friday's −6,000 payrolls print cut the 2027 path, not December: futures now price two more hikes in 2027, down from three (Reuters); Yardeni puts 50 bp across Dec+Jan at 71%, Nomura sees three straight hikes to 4.50%–4.75%.",
   "Saturday's mortgage print is Zillow's: 30-year purchase 7.31% (+2 bp), 15-year 6.61% (−1 bp), 5/1 ARM 7.13% (−3 bp), VA purchase 6.64%, 30-year refinance 7.59% (−1 bp). Zillow's 2027 outlook (released Dec 3, covered Saturday): existing-home sales −5.4% to ~3.5M — lowest since 2011 — values +1.3%, rates above 7% until at least September, payments peaking in February at +$215/month vs 2026.",
   "The week ahead: Toll Brothers reports after Monday's close (consensus $4.88 vs $4.58); FOMC decision + dot plot + Warsh presser Wednesday, Dec 9 at 2:00 PM ET; November CPI Thursday, Dec 10 (consensus headline 0.0% m/m, +3.7% y/y; core +0.2%, +2.9%) with Freddie Mac's survey the same day; federal funding expires after Friday, Dec 11. Oracle reports Dec 14, Lennar est. Dec 16.",
   "Crypto traded Saturday and kept falling: Bitcoin closed at $43,078.71 (−5.3% from Friday's $45,500; intraday low $40,832.87; five sessions −26.45%, one month −42.11%) after Friday's break below $50,000 — the first since August 2024 — on the NSA/CISA post-quantum warning. Late-located: a U.S. F-16 went down over the Strait of Hormuz on Friday (pilot rescued by drone boat; cause under investigation) — crude settled Friday at WTI $83.15 before the story was fully reported, so Monday's open is the first test.",
   "Fuel kept easing: AAA U.S. regular $3.4795 (−1.61¢), U.S. diesel $5.5139; Florida regular $3.4332 (−1.89¢), Florida diesel $5.3572 (−2.36¢) — Florida diesel's lowest of this run. Florida housing UPDATE (PBP, Dec 5): Miami-Dade 7.6 months of houses vs 16.3 of condos, Palm Beach 5.7 vs 9.9, Broward 6.1 vs 14.7; 20,797 of 48,509 listings (42.9%) have cut price; November houses closed at 94.3%–95.4% of original ask. Altos' Dec 6 page is identical to Saturday's (median list $469,999, inventory 86,905, 42% cut, 91 DOM) — no new weekly move.",
   "Inputs had no Saturday trading: COMEX copper's Friday settle $5.5780/lb, LME officials cash $12,106.50/t / three-month $12,175.00/t (stocks 343,825 t), CME lumber last $535.00 (official Friday settlement still not captured) and SMU steel $1,405/st with Nucor's $1,345 spot all stand; next steel prints are Nucor Monday and SMU Tuesday. No new U.S. PVC or R-454B print. Equipment calendar: A. O. Smith up to +9.5% dated Monday, Dec 7; ICP up to +7.5% Dec 14; Carrier residential +8% Dec 15 (trade-sourced). No construction-trade bankruptcy dated Saturday was found. Futures reopen today, Sunday, at 6:00 PM ET."],
 "2026-12-05": [
   "Friday, December 4 delivered two shocks: November nonfarm payrolls fell −6,000 (consensus +85,000–86,000) with September and October revised down a combined 78,000 (September to just +3,000; October to +144,000), while the unemployment rate fell to 4.0% — lowest since January 2025 — only because 178,000 people left the labor force (participation 61.8%); wages rose +0.2% to $38.10 (+3.0% y/y). Construction added 8,000 to 8,372,000, all nonresidential (specialty trades +8,800; residential specialty trades −3,400, now −35,300 on the year); construction unemployment fell to 3.2%, the lowest for a November since at least 2000.",
   "The second shock was AI: the WSJ reported OpenAI's revenue run rate has stalled near $50B (~20% under its Q4 target) and Nvidia's 10-Q went late — Nvidia fell −7.81% to $138.81, the semiconductor index dropped −6.40% to 9,362.48 a day after +3.90%, the Nasdaq fell −2.37% to 24,186.78, the S&P 500 −1.47% to 7,297.07, the Dow −0.77% to 50,760.79, the Russell 2000 just −0.21% to 2,772.90 and the VIX jumped +17.39% to 21.67. Oracle fell −9.44% to $97.52 as its five-year CDS hit a record 384.87 bp.",
   "Bonds took the miss the other way: the 10-year fell −5.5 bp to 5.021% (par 5.01%; week +8.8 bp), the 2-year eased to 4.79% and the 30-year to ~5.37%. A December hike stayed fully priced (FedWatch Friday prints: 87.5%–96.6% for +25 bp, balance +50 bp, hold 0% at the Dec 8–9 FOMC) while January cumulative odds eased to ~67.6%–67.8%. Michigan preliminary December sentiment jumped to 55.7 (consensus 53.0; November 51.5), with year-ahead inflation expectations down to 3.5% — though interviews ran Nov 17–Dec 1, before the jobs report.",
   "Mortgage money eased with yields: MND's daily 30-year fell −7 bp to 7.37% (15-year 6.96%, FHA 6.97%, VA 6.99%, jumbo 7.42%), Bankrate rose to 7.30% and Freddie Mac's 7.21% stands. Builders rose against the selloff: D.R. Horton $149.62 (+1.7%), Lennar $79.67 (+1.0%), PulteGroup $128.16 (+0.9%), ITB $95.31 (+0.72%). Florida's new Altos week: median list $469,999, inventory 86,905, 42% cut, median 91 days on market. South Florida supply (Dec 4, at November's pace): Miami-Dade 7.8 months houses vs 16.7 condos; Palm Beach 5.8 vs 10.0; Broward 6.2 vs 14.9.",
   "Inputs eased at the margin: COMEX copper settled $5.5780/lb (−0.71%; week +1.11%) while LME officials fell (cash $12,106.50/t, three-month $12,175.00/t; stocks 343,825 t) against a $12,342.50/t close (−0.7%); CME lumber (Jan 2027) was last $535.00 (+$2.00) in AP's table, official settlement not captured; steel had no new Friday assessment — SMU $1,405/st and Nucor's $1,345 stand. No new U.S. PVC or R-454B print; Carrier's +8% (Dec 15, trade-sourced) stands.",
   "Oil fell a second day: WTI settled $83.15 (−1.43%), finishing the week +0.08% and snapping a four-week decline; Brent $91.63 (−1.41%). AAA regular eased (U.S. $3.4956; Florida $3.4521) and diesel kept falling (U.S. $5.543; Florida $5.3808). One construction-adjacent bankruptcy dated Friday (Deepwater Companies, equipment rental, LA, Subchapter V) and one late-located Florida trade filing (SRS Roofing Specialist, Miami, Chapter 7, filed Dec 3). Markets are closed today, Saturday; next week brings the FOMC decision Wed Dec 9 and CPI Thu Dec 10."],
 "2026-12-04": [
   "Thursday, December 3 was a wait-for-Friday session with firm data underneath: Dow 51,156.87 (−100.45, −0.20%, seven-day streak ended), S&P 500 7,405.98 (+0.06%), Nasdaq Composite 24,773.02 (+0.34%), Russell 2000 2,778.70 (−0.09%), VIX 18.46 — while the Philadelphia Semiconductor Index surged +3.90% to 10,002.29. Treasuries marked a third straight close above 5%: the 10-year was unchanged at 5.075% (par 5.08%); 2-year ~4.86%, 30-year ~5.42%.",
   "The day's releases pointed the same way: initial jobless claims fell to 181,000 (week ending Nov 28) — the lowest since May 1969 (Reuters consensus 195,000; prior revised to 191,000; four-week average 194,000) — while continuing claims rose +44,000 to 1.730 million; ISM Services beat at 55.8 (consensus 54.5) with new orders +6.0 points to 61.9, the highest since December 2021, employment slipping to 48.9 and prices easing to 68.5; Challenger put November announced cuts at 75,321 (+71% m/m, most for a November since 2022; AI cited for 20,992). FedWatch's December 3 prints: 89.6%–91.5% for +25 bp, 8.5%–10.4% for +50 bp at the Dec 8–9 FOMC.",
   "Mortgage money held its two-week highs: Freddie Mac's weekly survey held the 30-year at 7.21% for a second straight week (15-year eased 4 bp to 6.50%; a year ago 6.19%), MND's daily 30-year eased 1 bp to 7.44% (FHA 7.04%, VA 7.05%, jumbo 7.45%) and Bankrate rose 1 bp to 7.28%. Today, Friday, December 4 brings the November jobs report (consensus ~+85,000–86,000; unemployment 4.1%).",
   "Builders steadied after three down days: D.R. Horton $147.19 (−0.37%), Lennar $79.06 (−0.56%), PulteGroup $127.08 (+0.07%), ITB $94.63 (+0.05%) — four-session cumulative from Friday: Lennar ≈ −8.2%, D.R. Horton ≈ −6.1%, PulteGroup ≈ −5.5%. Florida weekly (Altos): median list $469,900, inventory 87,128, 43% of listings with a price cut, median 84 days on market. UPDATED South Florida November counts: Miami-Dade single-family 608 closings at $710,000 (+6.0% y/y); Broward 691 at $650,000 (+8.3%) on volume −25.1%.",
   "Inputs: COMEX copper settled at $5.6180/lb (+0.52%, third straight gain) while LME officials eased (cash $12,276.50/t, three-month $12,322.00/t) against a higher LME close of $12,471.50/t; CME lumber (Jan 2027) was last $533.00 (+$3.00), official settlement not captured; steel had no new SMU assessment — $1,405/st and Nucor's $1,345 spot stand. No new U.S. PVC or R-454B print. UPDATE: Carrier's residential +8% is now dated December 15 by a second trade source (no Carrier primary letter yet); Whirlpool's +7% U.S. appliance increase took effect December 3.",
   "Oil reversed the two-day Hormuz rally on the EIA build and record U.S. production: WTI settled $84.36 (−3.02%), February Brent $92.94 (−2.51%). AAA regular rose a second straight day (U.S. $3.5028; Florida $3.4536 on the weekly cycle) while diesel kept falling (U.S. $5.5693; Florida $5.3981). No construction-trade bankruptcy petition dated Thursday was found."],
 "2026-12-03": [
   "Wednesday, December 2 was a rotation session: Dow 51,257.32 (+321.99, +0.63%, seventh straight gain), Russell 2000 2,781.24 (+0.55%) — while Nasdaq Composite fell to 24,689.01 (−0.45%), the S&P 500 eased to 7,401.26 (−0.04%), chips fell −2.59% and the VIX dropped to 18.38. Treasuries held Tuesday's jump: the 10-year closed at 5.076% (+2.2 bp), a second straight close above 5%; 2-year ~4.86%, 30-year ~5.42%.",
   "ADP's November private payrolls rose +76,000 (Reuters consensus 80,000), with October revised down from +86,000 to +67,000; construction added +12,000, manufacturing shed −5,000, and gross pay growth held at +4.8% y/y. The soft print did not dent hike pricing: FedWatch's December 2 prints put ~91% on +25 bp and ~9% on +50 bp at the Dec 8–9 FOMC (Tuesday morning: 94.1% / 5.9%); the blackout runs to Dec 10.",
   "Mortgage money inched up: MND's daily 30-year rose 4 bp to 7.45% — its highest since November 19 (FHA 7.05%, VA 7.07%, jumbo 7.45%); Bankrate held at 7.27%; MBA applications fell 3.6% (week ending Nov 27) even as its 30-year contract rate eased to 7.28%. Freddie Mac's 7.21% stands to later today, Thursday, December 3; the jobs report lands Friday, December 4 (consensus ~+85,000–86,000).",
   "Builders fell a third straight day, but the selling nearly stopped: D.R. Horton $147.75 (−0.28%), Lennar $79.64 (−0.77%), PulteGroup $127.09 (−0.05%), ITB $94.58 (−0.23%), XHB $102.30 (+0.22%). Census (late-located, released Dec 1): October construction spending +1.7% to $2,215.7B, but new single-family spending fell −1.2% to $393.5B.",
   "Inputs: COMEX copper closed at $5.589/lb (+~1.5%, Yahoo continuous series; LME officials — cash $12,296.50/t, three-month $12,330/t); CME lumber (Jan 2027) fell ~$10 to $529.00; steel had no new assessment — SMU's $1,405/short ton stands, Nucor's $1,345 spot stands, and SMU's Dec 2 survey found a majority of buyers expecting hot-rolled prices to rise into March or later. No new U.S. PVC or R-454B print.",
   "Oil extended the Hormuz rally despite an EIA crude build (+3.3M bbl to 422.2M): WTI settled $86.99 (+0.67%), February Brent $95.33 (+0.57%). AAA regular rose for the first time after thirteen straight falls (U.S. $3.4961; Florida jumped +9.66¢ to $3.4020 on its weekly cycle) while diesel kept falling (Florida diesel $5.4174). South Florida November single-family medians rose y/y in all five counties (Palm Beach $762,500, +19.1%) against 15.3–17.5 months of condo supply in Broward and Miami-Dade. Rick's Electrical Inc. of Lutz, Fla. filed Chapter 11 Subchapter V (M.D. Fla. 26-10989)."],
 "2026-12-02": [
   "Tuesday, December 1 was a split session: Nasdaq 24,800.05 (+1.31%), S&P 500 7,404.20 (+0.81%), Dow 50,935.33 (+0.22%) — while Treasuries sold off: the 10-year jumped +12 to +13 bp to ~5.05%–5.06%, its first close above 5% since November 20; 2-year ~4.84%, 30-year ~5.41%.",
   "The day's data was firm: October JOLTS openings rose +214,000 to 7.739 million (consensus 7.45M, highest since May 2024; construction openings fell to 259,000) and November ISM Manufacturing held at 55.4 (consensus 55.0) with prices paid easing 5.0 points to 70.2. FedWatch's Tuesday-morning print: 94.1% for +25 bp at the Dec 8–9 FOMC, 5.9% for +50 bp; the blackout runs to Dec 10.",
   "Mortgage money took the hit: MND's daily 30-year jumped 10 bp to 7.41% (FHA 7.06%, VA 7.08%, jumbo 7.45%); Bankrate printed 7.27%; Freddie Mac's 7.21% stands to Thursday, December 3. Today brings ADP; the jobs report lands Friday, December 4 (consensus +85,000).",
   "Builders fell a second straight day against the rally: Lennar $80.26 (−2.46%), PulteGroup $127.15 (−2.46%), D.R. Horton $148.16 (−2.35%), NVR −2.02%, ITB $94.80 (−1.52%). Two-day losses from Friday: Lennar −6.8%, D.R. Horton −5.5%.",
   "Inputs: COMEX copper bounced +0.77% to $5.5040/lb (LME three-month $12,310/t); SMU hot-rolled coil averaged $1,405/short ton (+$10) — first above $1,400 since May 2022 — with Nucor's $1,345 spot standing. Lumber was quoted near $538.50 (UNVERIFIED as a CME settlement). No new U.S. PVC or R-454B print.",
   "Oil surged on Gulf shipping reports: WTI settled $86.41 (+4.87%), February Brent $94.79 (+4.81%). AAA fell a thirteenth straight day: U.S. regular $3.4889, Florida regular $3.3054, Florida diesel $5.4420. Cyber Monday's final: $15.6B (+9.5%), a record; Cyber Week $48.6B. Florida consumer sentiment was flat at 69.1; the SBA opened disaster loans for six Florida flood counties (EIDL-only for Orange, Osceola, Polk, Seminole, Volusia)."],
 "2026-12-01": [
   "Monday, November 30 was a full session and November's last: Nasdaq 24,479.21 (+1.45%), S&P 500 7,344.73 (+0.65%), Dow 50,823.73 (+0.10%), VIX 21.21 (−3.42%) — but November still closed as the worst November since 2008 (S&P 500 −3.1% on the month, Nasdaq −3.8%, Dow −1.8%). Builders were sold hard against the rally: Lennar $82.27 (−4.44%), D.R. Horton $151.85 (−3.16%), PulteGroup $130.43 (−3.02%), ITB $96.26 (−2.5%).",
   "The Fed blackout (Nov 28–Dec 10) runs on; CME FedWatch prices December at 26.0 bp of hikes — +25 bp to 4.00%–4.25% at the Dec 8–9 FOMC plus a small 50 bp tail. Monday's data split: Chicago PMI beat at 57.4 (Oct 55.3) while the Dallas Fed index missed at 6.8 (Oct 13.4). At settlement the curve flattened: 2-year 4.739% (+2.9 bp), 10-year 4.930% (−0.6 bp), 30-year 5.306%. Prime stands at 7.00%.",
   "Mortgage money ticked up: MND's daily 30-year rose 2 bp to 7.31% (15-year 6.95%, FHA 6.99%, VA 7.01%, jumbo 7.42%); Zillow's Monday purchase table was unchanged at 7.18% / 6.40%. Freddie Mac's 7.21% stands; next survey Thursday, December 3. Today brings JOLTS and ISM Manufacturing at 10:00 AM ET; the jobs report lands Friday, December 4 (FactSet consensus +85,000).",
   "Inputs split: COMEX copper gave back Friday's bounce, settling at $5.4620/lb (−1.00%) and ending November −15.43%; LME three-month closed near $12,094/t — copper's worst London month since 2011. CME lumber (Jan 2027) fell $17.00 (−3.07%) to $537.00. Steel rose a 19th straight week: Nucor HRC spot $1,345/short ton (+$15), CSI $1,415, lead times 3–5 weeks. No new PVC or R-454B print.",
   "Oil closed a brutal November: WTI (Jan) settled $82.40/bbl (−0.82%); expiring January Brent $95.66 (+0.23%) with active February Brent at $90.44 — November ≈ WTI −21% / Brent −19%, the first monthly loss since June. AAA fell a twelfth straight day: U.S. regular $3.5065, Florida regular $3.3271, Florida diesel $5.4534 (−1.48¢).",
   "Cyber Monday ran ahead of forecast: $8.7B online through 5 PM ET (+8.7% y/y); Adobe raised the day to $15.2B–$15.6B (from $15.1B) and Cyber Week to $48.2B–$48.6B — the final tally was not published by the cutoff. No new Florida statewide release, no new lending/SBA item and no new construction bankruptcy petition dated Monday was found."],
 "2026-11-30": [
   "Sunday, November 29 was a weekend non-trading day — U.S. stock, bond and commodity exchanges were closed and published no settlements — so Friday's closes stand: Dow 50,774.94 (+1.18%), S&P 500 7,297.49 (+1.60%), Nasdaq 24,129.50 (+2.31%), 10-year Treasury 4.94%, MND daily 30-year 7.29%, COMEX copper $5.5170/lb, CME lumber $554.00, Brent $95.44/bbl, WTI $83.08/bbl. Today, Monday, November 30 is a full session and Cyber Monday.",
   "OPEC+ met Sunday and punted: the 42nd Ministerial Meeting kept current output targets unchanged through Q1 2027, endorsed the first-ever capacity (MSC) assessment only as a reference for 2027 baselines, and deferred 2027 production levels to June 6, 2027 (or earlier) after Iraq (~4.9M b/d audited vs its 4.431M b/d quota) and Kazakhstan challenged their figures; further consultations run to end-March 2027. The seven voluntary-adjustment countries announced no January 2027 level and warned shipping and insurance costs remain above one-third of the commodity's value.",
   "The Fed blackout (Nov 28–Dec 10) runs on with December +25 bp effectively fully priced for the Dec 8–9 FOMC (to 4.00%–4.25%). The week ahead: JOLTS Tue Dec 1, ADP Wed Dec 2, ISM Services and Freddie Mac Thu Dec 3, and the November jobs report Fri Dec 4 — UPDATE: FactSet consensus now +85,000 (was ~90,000), unemployment 4.1%. Futures reopened Sunday at 6 PM ET modestly higher: S&P 500 +0.1%, Nasdaq-100 +0.3%, Dow flat.",
   "Weekend mortgage money did not move: Zillow's Sunday purchase table is identical to Saturday's — 30-year 7.18% (−22 bp on the week), 15-year 6.40% (−42 bp on the week) — and MND's 7.29% Friday print carries to Monday's first new lender sheets. Freddie Mac's 7.21% stands; next survey Thursday, December 3.",
   "No new copper, lumber, steel, PVC or R-454B settlement exists for Sunday — Friday's prints stand (COMEX copper $5.5170/lb, LME three-month official $12,330/t, lumber $554.00, Nucor HRC $1,330/short ton; next Nucor CSP due today, Monday). Scrap corroborated Friday's snapback: clean copper grades +17¢/lb and Romex +4¢/lb on the Nov 27 session (ScrapMonster).",
   "AAA fell an eleventh straight day: U.S. regular $3.5174/gal (−1.31¢), diesel $5.657 (−0.9¢); Florida regular $3.3338 (−0.83¢), diesel $5.4682 (−0.45¢). Central Florida price cuts nearly halved to 657 listings in the week ending Nov 28 (down 491), averaging −3.47%, with 61.19% on market 60+ days; Orange County led with 307. No new Sunday lending item and no new construction bankruptcy petition dated Sunday was found. Cyber Monday is expected at $15.1B (+6.2%)."],
 "2026-11-29": [
   "Saturday, November 28 was a weekend non-trading day — U.S. stock, bond and commodity exchanges were closed and published no settlements — so Friday's closes stand: Dow 50,774.94 (+1.18%), S&P 500 7,297.49 (+1.60%), Nasdaq 24,129.50 (+2.31%), 10-year Treasury 4.94%, MND daily 30-year 7.29%, COMEX copper $5.5170/lb, CME lumber $554.00, Brent $95.44/bbl, WTI $83.08/bbl. Next session: Monday, November 30 (full session, and Cyber Monday).",
   "The Fed went silent: the pre-meeting blackout began at 12:00 AM ET Saturday, November 28 and runs through December 10, with December +25 bp at 99.2%–100% for the December 8–9 FOMC (to 4.00%–4.25%). The November jobs report on Friday, December 4 (consensus ~90,000; unemployment 4.1%) is the last major print before the decision, with no Fed official able to comment on it.",
   "Weekend mortgage money split by index: Zillow's Saturday purchase average was 7.18% (+4 bp on the day, −22 bp on the week; 15-year 6.40%, −42 bp on the week), while MND's 7.29% Friday print carries through the weekend — no new lender sheets until Monday. Freddie Mac's weekly 7.21% stands; next survey Thursday, December 3. No housing release Saturday; Florida Realtors land December 16 and starts/permits December 17.",
   "No new copper, lumber, steel, PVC or R-454B print exists for Saturday — Friday's settlements stand (COMEX copper $5.5170/lb, LME three-month official $12,330/t, lumber $554.00, Nucor HRC $1,330/short ton; next Nucor CSP Monday). Friday's copper snapback was short-covering inside a month still down ~14.6% — wire quotes written this weekend should carry short validity both ways.",
   "AAA fell a tenth straight day: U.S. regular $3.5305/gal (−1.71¢), diesel $5.6664 (−3.84¢); Florida regular $3.3421 (−1.98¢), diesel $5.4727 (−2.70¢, −11.48¢ on the week). OPEC+ meets TODAY, Sunday, November 29 (from 8:00 AM ET, after this edition's cutoff): Reuters reports Q1 2027 targets set to stay unchanged, with the fight over the first-ever capacity audit (Iraq audited ~4.9M b/d vs its 4.431M b/d quota).",
   "UPDATE — Black Friday online finished at $13.1B (+11.1% y/y), beating Adobe's $12.9B forecast; Cyber Monday is expected at $15.1B (+6.2%) and the five-day period at $47.5B. Small Business Saturday: 52% of Americans planned to shop it; $118B of holiday spend is projected to small businesses (43% of budgets). Miami at Nov 28: houses 5.4 months of supply vs condos 13.0 months; October medians $710,000 (+2.5%) / $410,000 (−1.4%). Brayman Precast heads to a December 16 sale of substantially all assets. U.S. markets are closed today, Sunday; next session Monday, November 30."],
 "2026-11-28": [
   "Friday's shortened session rallied hard: Dow 50,774.94 (+1.18%), S&P 500 7,297.49 (+1.60%), Nasdaq 24,129.50 (+2.31%), Russell 2000 2,750.30 (+1.71%), VIX 23.81 — for the week the S&P 500 rose 5.6%, the Dow 5.5% and the Nasdaq 6.7%, the best week since April 2025. Chips led (semiconductor index +4.69%; Micron +7.34%; Anthropic +10.98% to $91.88, back above its $83 IPO price) while Nvidia lagged at $150.49 (+0.80%).",
   "Bonds sold off into the rally: Treasury par yields rose across the curve — 2-year 4.69% (+8 bp), 10-year 4.94% (+9 bp), 30-year 5.33% (+9 bp), 2s10s +25 bp. No Fed official spoke on the last speaking day; December +25 bp held at 97.4%–99% for the December 8–9 FOMC (to 4.00%–4.25%), the blackout begins midnight Saturday, November 28, and the November jobs report on December 4 is the last print that can move the meeting.",
   "Mortgage money ticked up with yields: MND's daily top-tier 30-year rose 3 bp to 7.29% (15-year 6.93%, FHA 6.97%, jumbo 7.40%), still 4 bp below last Friday; Freddie Mac's weekly 7.21% stands, next survey December 3. No housing release Friday; starts/permits land December 17 and Florida Realtors December 16.",
   "Copper snapped back on short-covering: COMEX front-month (December) settled at $5.5170/lb (+3.38%, largest one-day percentage gain since April 8), snapping a six-week losing streak with a +0.58% week — still down 14.58% in November and 18.91% below the September 9 record. LME three-month spiked +6.5% intraday above $12,600/t; official settlement $12,330/t (+3.09%), late close near $12,260/t; LME stocks 337,925 t. CME lumber (January 2027) rose a fourth session to $554.00. Steel: Nucor's HRC spot price rose an 18th straight week to $1,330/short ton. No new PVC or R-454B print.",
   "Oil eased ahead of Sunday's OPEC+ meeting: Brent settled $95.44/bbl (−1.2%) but posted its first weekly gain of November (+3.1%); WTI settled $83.08 (−0.7% vs Wednesday). Three Reuters sources say OPEC+ has agreed in principle to hold Q1 2027 output targets, with Iraq pressing for a higher quota. AAA fell a ninth straight day: U.S. regular $3.5476/gal, diesel $5.7048; Florida regular $3.3619, diesel $5.4997 — and Saturday's early print fell further to $3.5305 / $5.6664 nationally.",
   "Black Friday online beat the forecast pace: Adobe counted $9.7B through 6:30 PM ET (+12.8% y/y), final expected $13.0–13.4B vs its $12.9B forecast; Thanksgiving Day online was $7.1B (+10.4%). Builders sat out the rally (DHI $156.80 −0.04%, LEN $86.09 −0.81%, PHM $134.49 −0.26%). Bankruptcy: Maho Construction filed Chapter 7 Friday in Delaware (26-11888); Jolly Heating & Air (AL) filed Chapter 11 Subchapter V Wednesday, reported Friday, liabilities $1–10M vs assets $0.5–1M. U.S. markets are closed today, Saturday; next session Monday, November 30."],
 "2026-11-27": [
   "Thanksgiving closure: U.S. stock and bond markets were closed Thursday, November 26, no economic data was released, no Fed official spoke, and CME published no settlement prices — Wednesday's closes stand as the last U.S. cash prints: Dow 50,182.95, S&P 500 7,182.78, Nasdaq 23,585.80; Treasury par yields 2-year 4.61%, 10-year 4.85%, 30-year 5.24%; Freddie Mac weekly 30-year 7.21%; MND daily top-tier 7.26%; COMEX copper $5.3325/lb; lumber $550.00. Friday's session closes early (stocks 1:00 PM ET).",
   "Futures firmed in thin holiday trade (S&P 500 futures +0.5% to +0.7%, Nasdaq +0.5% to +0.65%) and the 10-year yield dipped as much as 10 bp overnight to 4.80% — no cash close exists. December +25 bp held at 97.9% (LSEG) and roughly 97%–98% (CME FedWatch) for the December 8–9 FOMC, to 4.00%–4.25%; the blackout begins midnight Saturday, November 28, making Friday the last speaking day.",
   "Global stocks rallied while Wall Street sat dark: DAX +1.9% to 25,180.12, CAC 40 +1.8% to 8,126.47, FTSE 100 +1.6% to 10,591.83; Nikkei 225 +0.9% to 57,499.16 (SoftBank +7.3%, Kioxia +12.6%), Kospi +0.3% to 4,711.21 after Wednesday's −6.2%, Hang Seng +1.2% to 22,226.88, Taiex +2.5%, ASX 200 +0.8% to 8,763.80. S&P Global warned Wednesday it could downgrade Nvidia's AA rating (CreditWatch Negative) over governance concerns.",
   "Copper slipped in London to a fresh eight-month intraday low of $11,650/t, with closing prints clustered at $11,850–$11,872/t — no single official LME settlement is asserted. UPDATE resolving Wednesday's quarantined print: the LME's official November 25 prices were cash $11,703/t and three-month $11,758/t, down 8.2% and 8.0% on the week and the lowest of 2026, 21% below the August 17 high of $14,850/t; LME stocks rose to 336,750 t and COMEX stocks stood near a record 731,925 t. CME lumber was closed Thursday; no new steel, PVC or R-454B print.",
   "Oil rose a third straight session on physical supply risk: Brent settled near $96.57/bbl (+2.07%, fifth straight gain, highest since November 6) while WTI had no official settlement; a shipping source told CNN that loadings at Saudi Arabia's Ras Tanura terminal were suspended after Wednesday's Houthi-claimed attack, and a projectile struck a Jazan refinery Thursday, killing a Nepalese worker. OPEC+ meets Sunday, November 29. AAA fell again: U.S. regular $3.5554/gal, diesel $5.7246; Florida regular $3.3721, diesel $5.5143.",
   "Holiday frame: AAA projects 81.5 million Americans and 4.62 million Floridians travelling November 24–30, with Orlando the No. 1 domestic destination. NRF sees holiday sales +4.2% to $1.013 trillion; Adobe sees online sales +6.7% to $275.1B (Black Friday $12.9B, Cyber Monday $15.1B); Deloitte puts Black Friday–Cyber Monday participation at 87% — a 10-year high — with average planned spend flat at $624. No U.S. bankruptcy filing dated Thursday exists (courts closed); Belgium's Group Jansen filed Wednesday for four companies including its HVAC arm, 183 jobs at risk."],
 "2026-11-26": [
   "Wednesday's data deluge landed hot and strong at once: October core PCE rose 0.3% m/m to 3.3% y/y — a three-year high, above the 3.2% consensus — with headline PCE at 3.8% y/y; Q3 GDP was revised up to +4.3% annualised (advance 3.4%); jobless claims fell 13,000 to 189,000, matching the lowest since 1969. December +25 bp firmed to 94.4%–98.1% across Wednesday's FedWatch snapshots (to 4.00%–4.25%), with January at roughly 56%–60%; the blackout begins midnight Saturday, November 28, and the next PCE (Dec 23) lands after the Dec 8–9 FOMC.",
   "Treasuries rallied on the morning equity plunge, not on the data: par yields for November 25 were 2-year 4.61% (−2 bp), 10-year 4.85% (−6 bp), 30-year 5.24% (−6 bp); 2s10s +24 bp. Stocks round-tripped — the Dow erased a 1,100-point plunge to close +0.33% at 50,182.95, the S&P 500 fell 0.25% to 7,182.78 (ninth loss in ten), the Nasdaq fell 0.62% to 23,585.80 after −4.7% intraday, and the VIX rose 7.32% to 28.29. Nvidia fell 3.91% to $149.30; Anthropic rose 1.07% to $82.79 — a second straight close below its $83 IPO price.",
   "Housing surprised up: new single-family sales jumped 14.2% in October to 701,000 SAAR — highest since December 2025 — after September was revised down to 614,000; the South rose 36.2% to 515,000 (+24.7% y/y), the median price fell 3.2% y/y to $391,300, and inventory eased to 470,000 (8.0 months). Census cautions the monthly change carries a ±22.6-point margin of error. The Beige Book said construction activity declined nationally amid higher borrowing and construction costs, and Sixth District (incl. Florida) residential real estate declined moderately.",
   "Mortgage money eased on every gauge: Freddie Mac's weekly 30-year fell 7 bp to 7.21% (15-year 6.54%), released a day early for Thanksgiving; MND's daily top-tier fell 6 bp to 7.26%, a two-week low; Zillow's purchase average was 7.18% and Bankrate's 7.34%. The MBA (week ended Nov 20) showed applications +6.1% with purchases +10% — strongest since September — even as its contract rate hit a five-week high of 7.38% and the ARM share jumped to 11.5%, the highest in over a year.",
   "Copper kept sliding, gently on COMEX: front-month settled −0.56% at $5.3325/lb (CME's own file confirms 5.3325), about 23% below the September 9 record; LME three-month traded down to an $11,760/t low with late prints near $11,790/t — the official LME settlement is UNVERIFIED and quarantined in the edition. The COMEX premium over the LME has flipped to a ~$150/t discount. CME lumber (January 2027) settled at $550.00 (+$3.00). No new steel, PVC or R-454B print.",
   "Oil jumped on Hormuz risk despite a third straight U.S. build: January Brent settled +3.51% at $94.61 and WTI +1.99% at $83.68; EIA (week ended Nov 20) showed crude +1.1M bbl to 418.9M, gasoline +1.7M, distillate +0.7M, SPR −2.9M to 273.5M, refinery utilisation 97.5%. AAA fell again: U.S. regular $3.5866/gal, diesel $5.764; Florida regular $3.4002, diesel $5.5414. Builders rallied (DHI $157.07 +3.2%, LEN $86.85 +2.2%, PHM $134.88 +3.6%). No electrical or HVAC contractor filing dated Wednesday was found. U.S. markets are closed Thursday for Thanksgiving; Friday closes early."],
 "2026-11-25": [
   "Tech gave back part of Monday's historic rally while everything else rose: Nvidia −5.86% to $155.38, Anthropic −6.5% to $81.90 (below its $83 IPO price for the first time), the semiconductor index −7.88% — Nasdaq 23,733.54 (−1.48%), S&P 500 7,201.09 (−0.50%, eighth loss in nine sessions) — while the Dow closed back above 50,000 at 50,018.70 (+0.85%), the Russell 2000 rose 0.57% and the VIX eased to 26.36. Huang apologised to staff Tuesday and denied Trump secured his return; Trump floated a U.S. government stake in Nvidia.",
   "Treasuries sat still a second day: par yields for November 24 were 2-year 4.63% (unchanged), 10-year 4.91% (−1 bp), 30-year 5.30%; 2s10s +28 bp. December +25 bp is priced as a near-certainty to a certainty across Tuesday's FedWatch snapshots, with January +25 bp at about 65% and the 50 bp tail at roughly 0%–5%. No Fed official spoke Tuesday; the blackout begins midnight Saturday, November 28, and Wednesday's October PCE (consensus core +0.3% m/m, 3.2% y/y) is the last print that can move December's size.",
   "Consumer confidence surged 11.4 points to 103.3 in November — highest since January 2025, against a 92.5 consensus — with Present Situation 132.8, Expectations 83.6 (back above 80), the labour differential +12.4%, 12-month inflation expectations down to a still-elevated 5.7%, and home-buying plans slightly improved. Case-Shiller national prices rose 2.1% y/y in September (a 16th straight real decline at 3.7% inflation); FHFA was flat m/m and +2.5% y/y in Q3. Florida split: Miami +4.6% y/y, Tampa −0.2%.",
   "Mortgage money eased a touch: MND daily 30-year 7.32% (−2 bp), Zillow purchase 7.14% (−25 bp on the week, refinance 7.46%), Bankrate 7.42%; Freddie Mac's weekly stands at 7.28%, with the next survey due Wednesday. Builders led the rotation: DHI $152.42 (+3.65%), LEN $85.08 (+4.0%), PHM $130.27 (+3.10%), Home Depot $354.07 (+2.3%). After the close Dell posted record revenue of $54.9B (+103%) with a record $132.3B AI backlog and raised full-year guidance to $202B.",
   "Copper erased Monday's bounce: COMEX front month settled −4.70% at $5.3625/lb — 21% below the September 9 record, down 16% in November — while LME three-month was −3.5% at $12,054/t in official trading (late prints lower; see the edition's unconfirmed section). Physical stayed tight (Yangshan premium near $500/t) as traders booked 30,000–100,000 t of U.S. cathode for China on a bet Washington drops refined-copper duties. CME lumber (January 2027) was last $545.00 (+$4.00). No new steel, PVC or R-454B print.",
   "Oil rebounded +2.3% off three-month lows (Brent $91.40, WTI $82.05) with the Hormuz risk premium capping the downside; no new confirmed attack landed in the window and the IRGC mine claims remain unconfirmed. AAA fell again: regular $3.6149/gal, diesel $5.798/gal; Florida regular $3.4286, diesel $5.5609. Credit watch: America's Car-Mart filed Chapter 11 (S.D. Tex. 26-90834), Dycom reserved $22.7M after a customer's Chapter 11, and West Palm Beach lessor 1115 Stallion filed Chapter 11 in S.D. Fla. (26-25650). No electrical or HVAC contractor filing dated Tuesday was found."],
 "2026-11-24": [
   "Nvidia reinstated Jensen Huang as CEO, president and director — unanimously, effective immediately, 12 days after his November 11 resignation — and Nvidia closed at $165.05 (+31.48%, best day since 2003, about +$952B of market value). The indexes snapped a seven-session losing streak and exited correction: S&P 500 7,237.17 (+4.73%), Nasdaq 24,089.56 (+6.51%), Dow 49,595.31 (+3.01%); VIX 26.62 (−25.8%). Both indexes remain below their October 6 peaks (S&P −7.4%, Nasdaq −12.7%).",
   "Bonds did not confirm it: Treasury par yields for November 23 were 2-year 4.63% and 10-year 4.92%, both unchanged vs November 20 (30-year 5.29%). NY Fed President Williams said inflation is 'simply too high,' 2% is '100 percent essential,' and the Fed must act 'over time' — PCE inflation about 3.5% at end-2026 on his path, target not reached until 2028. December +25 bp pricing firmed to 91.2%–95.1% across Monday's snapshots, with 50 bp back at 4.9%. Blackout begins midnight Saturday, November 28; FOMC December 8–9.",
   "Mortgage money stayed put: MND daily 30-year 7.34% (+1 bp), Zillow purchase 7.18% for a third straight day (refinance 7.46%), Bankrate 7.40%; Freddie Mac's weekly stands at 7.28%. Builders rose only about 1.3% in a +4.73% market (DHI $147.24, LEN $81.90, PHM $126.35) — the rate trade did not recover with the AI trade.",
   "Copper split: COMEX front month settled +2.74% at $5.6270/lb with the risk rally while LME three-month copper fell 2.33% to $12,162.50/t. CME lumber (January 2027) settled at $541.00 per 1,000 bd ft (+$4.00). No new steel, PVC or R-454B print.",
   "Oil fell to three-month lows despite Hormuz — Brent (January) $89.37 (−3.46%), WTI (January) $80.17 (−3.88%) — as Libya's Sharara pipeline restarted and Gulf barrels kept flowing. AAA fell an eighth straight day: regular $3.6366/gal, diesel $5.8182/gal (eighth day under $6); Florida regular $3.4604, diesel $5.5687. The IRGC's claim that three tankers hit naval mines in Hormuz on Monday is UNVERIFIED — CENTCOM had not responded and no UKMTO confirmation was located.",
   "Bankruptcy: Florida's Otero Repair, LLC filed Chapter 11 Subchapter V on Monday (S.D. Fla., case 26-25587; auto repair, not construction), and Monday coverage detailed lighting agency R.L. Mlazgar's November 19 Chapter 11 — a disputed $9,246,030 HLI Solutions claim dominates about $10.44M of unsecured claims. No electrical or HVAC contractor filing dated Monday was found. Ahead today after the cutoff: Case-Shiller and FHFA at 9:00 AM ET, consumer confidence at 10:00 AM; Wednesday brings PCE, GDP, new-home sales and the Beige Book."],
 "2026-11-23": [
   "Equity futures bounced on the Sunday reopen after the worst week since 2020: S&P 500 futures +1.3% just after 6:00 PM ET and about +2% later in the evening, Nasdaq-100 futures nearly +3% — against Friday's closes of S&P 500 6,910.39 (−3.70%, week −8.6%), Dow 48,147.33, Nasdaq 22,617.73. Oracle's secured OpenAI funding and Asian stabilization measures were credited; futures are not Monday's open.",
   "Oil fell on the reopen — no Hormuz premium: Sunday-evening WTI about $82.84/bbl (−0.7%) and Brent about $91.85 (−0.8%) against Friday settlements of $83.98 / $92.57, even as Hormuz transits ran 42% below prewar levels (Kpler) and 14+ tankers staged at Kharg Island with no departure confirmed.",
   "Bessent told CBS's Face the Nation the Fed 'may be making a policy mistake if they over-tighten,' and Ackman called a December hike 'another mistake' and proposed a 3% target. Sunday-evening pricing trimmed to 88.6% for a 25 bp hike, 11.4% for no change, 50 bp no longer priced. Wednesday's PCE print is the week's test; the FOMC meets Dec 8–9.",
   "AAA pump prices fell a seventh straight day: regular $3.645/gal, diesel $5.845/gal (seventh day under $6); Florida regular about $3.47, diesel about $5.59. Zillow's Sunday 30-year purchase average was unchanged from Saturday at 7.18% — the source itself notes a weekend table is not a new daily change; the refinance average was 7.44%.",
   "Bahrain said Sunday two people were injured in Saturday's facility attack (one critical) and called for UN Security Council action; the IRGC claimed Patriot targets at Al-Riffa and Awali. Central Florida price cuts eased to 1,148 in the week ending Nov 21 (average cut 3.34%, 56.79% at 60+ days), with Lake County the exception at 308, up 62.",
   "Trump said Saturday he would work with the incoming Democratic Congress on a 10% credit-card rate cap (median card rate about 22.2%; balances a record $1.29T) — a January 2027 story at the earliest, with no bill yet. Two real-estate LLCs filed Chapter 11 on Sunday; no construction-trade filing dated Sunday was found, and there was no new copper, lumber, steel, PVC or R-454B print."],
 "2026-11-22": [
   "Two more tankers were hit near Khasab in the Strait of Hormuz on Saturday (UKMTO via Reuters) — a second straight day of strikes, no casualties; Iran said a tanker hit a naval mine, which Reuters could not verify. Oil futures reopen Sunday 6:00 PM ET, so the strikes are unpriced gap risk over Friday's Brent $92.57 / WTI $83.98 settlements.",
   "AAA pump prices fell again Saturday: regular $3.6594/gal, diesel $5.8649/gal (under $6 a sixth straight day); Florida regular $3.4771, diesel $5.6049. GasBuddy projects a $3.62 Thanksgiving Day average, above the 2022 record of $3.56.",
   "Zillow's Saturday 30-year purchase average fell 15 bp to 7.18% (15-year 6.57%, refinance 7.49%) — lender-quote averages on a different basis from MND's Friday 7.33% and Freddie Mac's weekly 7.28%. No Saturday print exists for MND, Treasuries, or stocks; Friday's closes stand.",
   "Treasury Secretary Bessent's Friday pushback against a 50 bp December hike was widely reported Saturday; CME FedWatch (Friday) still prices more than 98% for a standard 25 bp hike and Citi expects 25 bp. No Fed official spoke Saturday; the October PCE index lands Wednesday, November 25.",
   "CFTC positioning (Nov 17, released Friday, analysed Saturday): managed-money copper net longs cut to 28,692 contracts from 80,000+ in late September, with $1.3B sold in the week ending November 10 — a paper washout against a still-record $495/t Yangshan physical premium.",
   "Fannie Mae's November forecast (dated Nov 12, recirculated Saturday) sees the 30-year averaging 7.2% through 2028 but cuts 2027 sales to 3.989M and starts to 1.277M; its rate inputs are as of October 30, so the rate path reads stale-low. Two further Friday construction bankruptcies were indexed Saturday (Ken's Construction Ch. 7; Ryerson Brothers Excavating Ch. 11 Sub V)."],
 "2026-11-21": [
   "Stocks entered correction on Friday: S&P 500 6,910.39 (−3.70%, seventh straight loss), Dow 48,147.33 (−1.93%), Nasdaq 22,617.73 (−5.28%, now negative for 2026); VIX 35.89 (+26.2%), its highest in 19 months. Nvidia fell 14.01% to $125.53 on a reported SEC accounting examination; Anthropic fell 8.5% to $88.91 on day two.",
   "Mortgage News Daily's daily 30-year fell 12 bp to 7.33% on Friday as Treasury par yields dropped (10-year 4.92%, −12 bp; 2-year 4.63%) — a panic bid, not a policy shift. Freddie Mac's weekly average remains 7.28%.",
   "December +25 bp pricing firmed to nearly 98% (Barron's/CME FedWatch); Governor Cook renewed her hike case Friday and Goldman Sachs expects hikes in December and March. Michigan sentiment (final) rose to 51.5 with one-year inflation expectations down to 3.7%.",
   "COMEX copper fell again: front month $5.4770/lb (−2.63%, week −9.91%, lowest settlement since March 30); December $5.496/lb, a bear market −20.2% from the September record. LME official cash copper $12,230.50/t (−2.70%).",
   "Oil rose on the day but fell a third straight week (Brent $92.57, WTI $83.98); AAA diesel held under $6 at $5.898/gal (Florida $5.65). Builder shares rose against the rout (D.R. Horton +1.91%, PulteGroup +1.76%, Lennar +1.02%).",
   "Florida unemployment fell to 4.3% in October (BLS, released Friday). An electrical contractor, All States Electric Services Corp (San Francisco), filed Chapter 7 on Friday. Markets are closed Saturday–Sunday; the October PCE index lands Wednesday, November 25."],
 "2026-11-20": [
   "Freddie Mac's weekly 30-year jumped 17 bp to 7.28% (15-year 6.66%), ending four straight weekly declines; Mortgage News Daily's daily 30-year was 7.45%.",
   "Stocks plunged a sixth straight day: S&P 500 7,175.83 (−2.02%), Dow 49,097.06 (−2.19%, first close below 50,000 since June), Nasdaq 23,879.20 (−2.25%); VIX 28.44 (+15.8%). Anthropic's record $81.3B IPO closed +17.07% at $97.17 and could not stem the rout.",
   "Initial jobless claims edged up to 203,000; continuing claims jumped 70,000 to 1.763M. The Philadelphia Fed index plunged to 6.3 (from 20.9) with prices paid at 58.2, the highest since April.",
   "COMEX copper December settled at $5.6335/lb (−0.62%) after Wednesday's rout; LME official cash copper $12,570/t (−1.41%). UBS support: $5.50/lb / $12,000/t.",
   "Treasury par yields eased on the rout (10-year 5.04%, 2-year 4.76%); December +25 bp stayed near-certain at 95.7% futures-implied, and J.P. Morgan now sees hikes at the next three meetings.",
   "Oil was flat (Brent $91.98, WTI $83.21); AAA diesel held under $6 at $5.9298/gal. Builder shares fell: Lennar −3.57%, PulteGroup −2.0%, D.R. Horton −1.18%. The SBA size-standards comment period closes today, Friday, November 20."],
 "2026-11-11": [
   "October CPI came in hot: +0.4% headline, +0.3% core — a third straight +0.3% core print.",
   "A December Fed hike — possibly 50 bp — is on the table; the 10-year Treasury pushed to ~5%.",
   "Mortgage rates jumped 12 bp in one day to 7.30%, ending four weeks of easing.",
   "Copper stayed historically high and physically tight; Comex settled +0.88% at $6.2745/lb.",
   "No material news on HVAC / R-454B / tariffs, CES or World Electric, or builder slowdowns, layoffs or defaults."],
 "2026-11-12": [
   "A December Fed hike became fully priced after the hot October CPI.",
   "The daily 30-year mortgage rate jumped 12 bp to 7.30%, and homebuilder shares fell.",
   "COMEX copper settled +0.88% at $6.2745/lb after a sharp fortnight's fall.",
   "NAR October existing-home sales were not yet out — due 10:00 AM ET Nov 12, consensus 3.8–3.87M SAAR.",
   "No material news for CES / World Electric, R-454B, housing starts, or builder layoffs/defaults."],
 "2026-11-13": [
   "A December Fed hike became a near-certainty (CME FedWatch 100%); the daily 30-year rate rose to 7.42% while Freddie Mac's weekly average fell to 7.11%.",
   "NAR October existing-home sales hit a 16-year low: 3.75M SAAR, −5.5% month-over-month.",
   "Every major builder Sharma works with fell on Nov 12, led by Dream Finders (−8.17%).",
   "Copper settled −1.47% at $6.1825/lb — lowest since July 8, still +21.5% vs a year ago.",
   "No HVAC / R-454B, small-business credit, insurance or tax news inside the window."],
 "2026-11-14": [
   "The 30-year fixed mortgage rate jumped to 7.50% (+0.32 in 3 days).",
   "October PPI rose 6.5% year-over-year; construction materials are up 6.2% year-over-year.",
   "Three Fed presidents spoke hawkishly on Nov 13; markets priced a December hike as a certainty.",
   "Treasury yields closed the week at 2-year 4.88% / 10-year 5.15%.",
   "Copper settled $6.0795/lb — a fifth straight down week, still +20.40% year-over-year."],
 "2026-11-15": [
   "Copper fell 1.67% to $6.08/lb; LME copper broke toward $13,430/t, its lowest since July.",
   "US–China talks on a “$30 billion-for-$30 billion” tariff-cut arrangement — no agreement announced.",
   "Boston Fed President Collins backed a “steady, gradual path” of rate hikes; a Dec 8–9 quarter-point hike is widely expected.",
   "No new housing-starts/permits/sales data, no builder operating announcements, and no HVAC or R-454B news in the window."],
 "2026-11-16": [
   "Kansas City Fed President Schmid said Sunday inflation is “uncomfortably above the 2% target, and moving in the wrong direction”; futures are fully priced for a 25 bp December hike (LSEG: 89% for 25 bp, 11% for 50 bp).",
   "LME copper fell a third straight session, down 1% to $13,264.50/t — its lowest in more than four months; COMEX copper near $6.02/lb.",
   "Oil eased on surplus expectations: Brent −0.49% to $95.37/bbl, WTI −0.26% to $88.33/bbl; the IEA sees a 1.7M bpd Q4 surplus.",
   "Central Florida: 1,238 listings cut prices in the week to Nov 15, averaging −3.30%, with 59.37% on the market 60+ days.",
   "UPDATE: China confirmed the first Xi–Trump–Putin trilateral for Thu Nov 19 in Shenzhen — no new tariff rates announced.",
   "No new housing data, no builder operating announcements, no HVAC / R-454B news, and no Florida OIR final order on the NCCI −7.4% filing in the window."],
 "2026-11-17": [
   "Florida OIR APPROVED the NCCI workers' comp cut on Mon Nov 16: −7.4% average for new and renewal policies effective Jan 1, 2027 — now bookable, not proposed.",
   "Stocks fell a third straight day and the Nasdaq entered correction: S&P 500 7,416.59 (−1.92%), Nasdaq 24,509.76 (−2.49%), Dow 51,608.17 (−1.41%); Nvidia −4.12% to $156.14.",
   "COMEX copper settled below $6 at $5.9975/lb (−1.35%, lowest since June 24); LME official cash copper $13,375/t (−1.73%).",
   "Mortgage News Daily 30-year at 7.51% on Monday; 10-year Treasury eased 3 bp to 5.12%. Warsh said nothing on rates; Hammack backed slow, steady hikes.",
   "Florida Realtors October: single-family sales 19,049 (−10.1% YoY), pending sales −15.7%, median $420,000 (+2.2%); condo median $290,000 (−3.3%).",
   "Oil settled down over 3% (Brent $92.44, WTI $85.72) and U.S. retail diesel fell below $6/gal for the first time since early September."],
 "2026-11-19": [
   "October starts rose 9.9% to 1.309M, but permits fell 7.4% to 1.295M and single-family permits fell 8.7% to 772,000 — the lowest since January 2023.",
   "Pending home sales hit a record low: NAR index 63.0 in October (−4.7%, −16.7% YoY); the South fell 6.3% on the month (−18.7% YoY).",
   "COMEX copper plunged −5.30% to $5.6685/lb (intraday low $5.5835), its lowest since April; LME three-month copper closed −5.7% at $12,471/t.",
   "October FOMC minutes: “almost all” officials see further hikes likely; Waller told CNBC the Fed should “go 50 in December” without a clear January signal. December +25 bp ended the day at 92.7%.",
   "Mortgage News Daily 30-year at 7.46% on Wednesday; 10-year Treasury eased 3 bp to 5.07%. MBA applications fell 2.3% with its 30-year contract rate at 7.35%.",
   "Stocks split: S&P 500 7,323.63 (−0.23%, fifth straight loss), Dow 50,198.17 (−1.11%), Nasdaq 24,429.88 (+0.42%). Oil fell (Brent $91.95, WTI $83.26) on a +3.4M-barrel EIA crude build; AAA diesel $5.96/gal."],
 "2026-11-18": [
   "Builder sentiment crashed to a 14-year low: NAHB HMI fell 4 points to 25 in November (South 27) — 46% of builders are cutting prices and 68% are offering incentives.",
   "COMEX copper slid a fourth straight session to $5.9760/lb (−0.36%, lowest since June 24); LME official cash copper $13,226/t (−1.12%).",
   "Mortgage News Daily 30-year at 7.48% on Tuesday; 10-year Treasury eased 2 bp to 5.10%. Musalem wants several hikes before spring; Williams rules out a 50 bp step — December +25 bp is priced at ~95–97%.",
   "Stocks fell a fourth straight day: S&P 500 7,340.53 (−1.03%), Nasdaq 24,328.38 (−0.74%), Dow 50,759.42 (−1.64%). Nvidia beat after the close — revenue $115.8B (+103%), Q4 guidance $130B.",
   "Retail sales rose 0.2% to $748.2B in October (ex-autos +0.6%); furniture fell 2.3%, building-material dealers rose 0.5%. Home Depot Q3 sales $43.4B (+4.9%), comps +2.2%.",
   "Oil settled slightly higher (Brent $93.14, WTI $86.01); AAA diesel held under $6 at $5.98/gal. Central Florida October closings fell 4.0% YoY with the median at $390,000 (+1.3%)."],
}
FIN_NUMBERS = {
 "2026-12-17": [("S&P 500 (Wed)", "6,974.08 \u00b7 +1.17% \u00b7 chip-led rebound"), ("NAHB HMI (Dec)", "24 \u00b7 −1 \u00b7 lowest since Apr 2012"), ("Lennar Q4 adj. EPS", "$0.79 \u00b7 cons. ~$1.41 \u00b7 margin 12.2%"), ("10-yr Treasury (Wed)", "4.90% \u00b7 2-yr 4.71% \u00b7 30-yr 5.30%"), ("MND daily 30-yr (Wed)", "7.25% \u00b7 +1 bp"), ("FedWatch Jan hike (Wed)", "~80\u201382% \u00b7 late read 80.4%"), ("LME copper cash (Wed)", "$11,637.00/t \u00b7 +1.10%"), ("AAA FL diesel (Wed)", "$5.1392/gal \u00b7 −1.78\u00a2 \u00b7 10th new low")],
 "2026-12-16": [("S&P 500 (Tue)", "6,893.46 · −1.30% · below 7,000 again"), ("10-yr Treasury (Tue)", "4.84% · 2-yr 4.67% · 30-yr 5.24%"), ("MND daily 30-yr (Tue)", "7.24% · −1 bp · lowest since Nov 9"), ("FedWatch Jan hike (Tue)", "~80–82% · was ~85% Mon"), ("LME copper cash (Tue)", "$11,510.50/t · −1.6% · 1-yr low intraday"), ("Nucor HRC", "$1,375/st · stands · no new letter"), ("AAA FL diesel (Tue)", "$5.1570/gal · −0.61¢ · 9th new low"), ("Lennar earnings", "Today after close · cons. EPS ~$1.44")],
 "2026-12-15": [("S&P 500 (Mon)", "6,984.58 · −1.15% · below 7,000"), ("10-yr Treasury (Mon)", "4.86% · 2-yr 4.72%"), ("MND daily 30-yr (Mon)", "7.25% · unchanged"), ("FedWatch Jan hike (Mon)", "~85% · was ~69% a week ago"), ("LME copper cash (Mon)", "$11,696.00/t · −$311 · below $12k"), ("Nucor HRC (Mon)", "$1,375/st · +$10 · 21st rise"), ("AAA FL diesel (Mon)", "$5.1631/gal · −2.09¢ · 8th new low"), ("Carrier increase", "+8% residential · today Tue Dec 15")],
 "2026-12-14": [("U.S. markets (Sun)", "Closed \u2014 Fri closes stand"), ("10-yr Treasury (Fri)", "4.88% \u00b7 2-yr 4.74%"), ("MND daily 30-yr (Fri)", "7.25% \u00b7 stands"), ("FedWatch Jan hike (Sun)", "82.7% \u00b7 was ~73.5% Fri"), ("S&P 500 futures (Sun eve)", "+0.4% \u00b7 Nasdaq +0.3%"), ("LME copper cash (Fri)", "$12,007.00/t \u00b7 officials"), ("AAA FL diesel (Sun)", "$5.1840/gal \u22122.76\u00a2 \u00b7 7th new low"), ("ICP increase", "Up to +7.5% \u00b7 today Mon Dec 14")],
 "2026-12-12": [("10-yr Treasury (Fri)", "4.88% \u22125 bp"), ("MND daily 30-yr (Fri)", "7.25% \u22128 bp \u00b7 low since Nov 9"), ("WTI crude (Fri)", "$77.20 \u22125.75% \u00b7 low since Aug"), ("S&P 500 (Fri)", "7,066.17 +0.28% \u00b7 week \u22123.16%"), ("FedWatch Jan hike (Fri)", "~73.5%"), ("LME copper cash (Fri)", "$12,007.00/t \u2212$263"), ("COMEX copper (Fri)", "$5.3890/lb \u22121.57%"), ("AAA FL diesel (Fri)", "$5.2369/gal \u22122.40\u00a2 \u00b7 5th new low")],
 "2026-12-10": [("Fed funds target (Wed)", "4.00–4.25% · +25 bp · 12–0"), ("Dot plot end-2027 median", "4.625% · two more hikes"),
   ("10-yr Treasury (Wed)", "4.92% −9 bp"), ("Prime rate (from today)", "7.25% · was 7.00%"),
   ("MND daily 30-yr (Wed)", "7.33% −2 bp"), ("Existing-home sales (Nov)", "3.49M · −6.2% · low since 2010"),
   ("AAA FL diesel (Wed)", "$5.2900/gal −2.03¢"), ("CPI + Freddie Mac", "Today Thu Dec 10")],
 "2026-12-09": [("S&P 500 (Tue)", "7,257.08 +0.48%"), ("FedWatch +25 bp (Tue)", "94.6–94.9% · hike 100%"),
   ("10-yr Treasury (Tue)", "5.01% unch."), ("MND daily 30-yr (Tue)", "7.35% unch."),
   ("NFIB optimism (Nov)", "95.2 −2.6 · low since Oct '24"), ("Toll Brothers (Tue)", "$136.71 −5.48%"),
   ("AAA FL diesel (Tue)", "$5.3103/gal −1.16¢"), ("FOMC decision", "Today 2 PM ET · dots + presser")],
 "2026-12-08": [("S&P 500 (Mon)", "7,222.54 −1.02%"), ("FedWatch +25 bp (Mon)", "94.6% · +50 bp 5.4%"),
   ("10-yr Treasury (Mon)", "5.01% unch."), ("MND daily 30-yr (Mon)", "7.35% −2 bp"),
   ("Toll Brothers Q4 EPS", "$4.11 · cons. $4.88"), ("Nucor HRC spot (Mon)", "$1,365/st +$20"),
   ("AAA FL diesel (Mon)", "$5.3219/gal −2.04¢"), ("Bitcoin close (Mon)", "$47,428.06 +2.15%")],
 "2026-12-07": [("U.S. markets (Sun)", "Closed — Fri closes stand"), ("FedWatch +25 bp (Sun)", "94.6%–96.6% · hike 100%"),
   ("Zillow 30-yr purch. (Sun)", "7.31% unch."), ("Bitcoin close (Sun)", "$46,428.74 +7.78%"),
   ("AAA FL diesel (Sun)", "$5.3423/gal −1.49¢"), ("Miami-Dade supply (houses)", "7.5 mo · condos 16.2"),
   ("A. O. Smith +9.5%", "Effective today Mon Dec 7"), ("Toll Brothers (today)", "After close · cons. $4.88")],
 "2026-12-06": [("U.S. markets (Sat)", "Closed — Fri closes stand"), ("FedWatch +25 bp (Sat)", "95.6% · +50 bp 4.4%"),
   ("Zillow 30-yr purch. (Sat)", "7.31% +2 bp"), ("Bitcoin close (Sat)", "$43,078.71 −5.3%"),
   ("AAA FL diesel (Sat)", "$5.3572/gal −2.36¢"), ("Miami-Dade supply (houses)", "7.6 mo · condos 16.3"),
   ("Toll Brothers (Mon)", "EPS cons. $4.88"), ("FOMC decision", "Wed Dec 9 · 2 PM ET")],
 "2026-12-05": [("10-yr Treasury (Fri)", "5.021% −5.5 bp"), ("MND daily 30-yr (Fri)", "7.37% −7 bp"),
   ("Payrolls (Nov)", "−6,000 · cons. +85k"), ("Unemployment (Nov)", "4.0% · low since Jan '25"),
   ("Michigan sentiment (Dec p)", "55.7 · Nov 51.5"), ("Nasdaq (Fri)", "24,186.78 −2.37%"),
   ("COMEX copper (Fri)", "$5.5780/lb −0.71%"), ("AAA FL diesel (Fri)", "$5.3808/gal")],
 "2026-12-04": [("10-yr Treasury (Thu)", "5.075% unch."), ("Freddie Mac 30-yr (Thu)", "7.21% unch."),
   ("MND daily 30-yr (Thu)", "7.44% −1 bp"), ("Jobless claims (w/e Nov 28)", "181,000 · low since 1969"),
   ("ISM Services (Nov)", "55.8 · orders 61.9"), ("Dow (Thu)", "51,156.87 −0.20%"),
   ("COMEX copper (Thu)", "$5.6180/lb +0.52%"), ("AAA FL diesel (Thu)", "$5.3981/gal")],
 "2026-12-03": [("10-yr Treasury (Wed)", "5.076% +2.2 bp"), ("MND daily 30-yr (Wed)", "7.45% +4 bp"),
   ("ADP payrolls (Nov)", "+76,000 · Oct rev. 67k"), ("Dow (Wed)", "51,257.32 +0.63%"),
   ("COMEX copper (Wed)", "$5.589/lb +~1.5%"), ("CME lumber (Wed)", "$529.00 −$10"),
   ("WTI crude (Wed)", "$86.99 +$0.58"), ("AAA FL diesel (Wed)", "$5.4174/gal")],
 "2026-12-02": [("10-yr Treasury (Tue)", "~5.05% +12–13 bp"), ("MND daily 30-yr (Tue)", "7.41% +10 bp"),
   ("JOLTS openings (Oct)", "7.739M +214k"), ("ISM Mfg (Nov)", "55.4 · prices 70.2"),
   ("Nasdaq (Tue)", "24,800.05 +1.31%"), ("COMEX copper (Tue)", "$5.5040/lb +0.77%"),
   ("SMU HRC spot", "$1,405/st +$10"), ("AAA FL diesel (Tue)", "$5.4420/gal")],
 "2026-12-01": [("Dow (Mon)", "50,823.73 +0.10%"), ("S&P 500 (Mon)", "7,344.73 +0.65%"),
   ("Nasdaq (Mon)", "24,479.21 +1.45%"), ("10-yr Treasury (Mon)", "4.930% −0.6 bp"),
   ("MND daily 30-yr (Mon)", "7.31% +2 bp"), ("COMEX copper (Mon)", "$5.4620/lb −1.00%"),
   ("Nucor HRC spot", "$1,345/st +$15"), ("AAA FL diesel (Mon)", "$5.4534/gal")],
 "2026-11-30": [("U.S. markets (Sun)", "Closed — weekend"), ("Last Dow close (Fri)", "50,774.94 +1.18%"),
   ("Futures (Sun 6 PM)", "S&P +0.1% · NQ +0.3%"), ("OPEC+ 2027 decision", "Deferred to Jun 6, 2027"),
   ("Zillow 30-yr purch. (Sun)", "7.18%"), ("MND daily 30-yr (Fri)", "7.29%"),
   ("AAA FL diesel (Sun)", "$5.4682/gal"), ("Central FL price cuts (wk)", "657 −3.47% avg")],
 "2026-11-29": [("U.S. markets (Sat)", "Closed — weekend"), ("Last Dow close (Fri)", "50,774.94 +1.18%"),
   ("Dec +25 bp odds (Sat)", "99.2%–100%"), ("Fed blackout", "Nov 28 – Dec 10"),
   ("Zillow 30-yr purch. (Sat)", "7.18%"), ("MND daily 30-yr (Fri)", "7.29%"),
   ("Black Friday online (final)", "$13.1B +11.1%"), ("AAA FL diesel (Sat)", "$5.4727/gal")],
 "2026-11-28": [("Dow (Fri)", "50,774.94 +1.18%"), ("S&P 500 (Fri)", "7,297.49 +1.60%"),
   ("10-yr Treasury (Fri)", "4.94% +9 bp"), ("Dec +25 bp odds (Fri)", "97.4%–99%"),
   ("MND daily 30-yr (Fri)", "7.29%"), ("COMEX copper (Fri)", "$5.5170/lb +3.38%"),
   ("Brent crude (Fri)", "$95.44/bbl"), ("AAA FL diesel (Fri)", "$5.4997/gal")],
 "2026-11-27": [("U.S. markets (Thu)", "Closed — Thanksgiving"), ("Last Dow close (Wed)", "50,182.95"),
   ("Dec +25 bp odds (Thu)", "97.9% LSEG"), ("10-yr Treasury (Wed)", "4.85%"),
   ("Freddie Mac 30-yr (Wed)", "7.21%"), ("LME copper low (Thu)", "$11,650/t"),
   ("Brent crude (Thu)", "~$96.57/bbl"), ("AAA FL diesel (Thu)", "$5.5143/gal")],
 "2026-11-26": [("Core PCE (Oct, y/y)", "3.3%"), ("Q3 GDP (2nd est.)", "+4.3%"),
   ("New-home sales (Oct)", "701,000"), ("Freddie Mac 30-yr", "7.21%"),
   ("10-yr Treasury (Wed)", "4.85%"), ("COMEX copper (Wed)", "$5.3325/lb"),
   ("Brent crude (Wed)", "$94.61/bbl"), ("AAA FL diesel (Wed)", "$5.5414/gal")],
 "2026-11-25": [("Dow (Tue)", "50,018.70"), ("Nasdaq (Tue)", "23,733.54"),
   ("Consumer confidence (Nov)", "103.3"), ("MND daily 30-yr (Tue)", "7.32%"),
   ("10-yr Treasury (Tue)", "4.91%"), ("COMEX copper (Tue)", "$5.3625/lb"),
   ("Brent crude (Tue)", "$91.40/bbl"), ("AAA FL diesel (Tue)", "$5.5609/gal")],
 "2026-11-24": [("S&P 500 (Mon)", "7,237.17"), ("Nasdaq (Mon)", "24,089.56"),
   ("Nvidia (Mon)", "$165.05 +31.48%"), ("MND daily 30-yr (Mon)", "7.34%"),
   ("10-yr Treasury (Mon)", "4.92%"), ("COMEX copper (Mon)", "$5.6270/lb"),
   ("Brent crude (Mon)", "$89.37/bbl"), ("AAA diesel (Mon)", "$5.8182/gal")],
 "2026-11-23": [("S&P 500 futures (Sun eve)", "~+2%"), ("WTI crude (Sun eve)", "~$82.84/bbl"),
   ("AAA diesel (Sun)", "$5.845/gal"), ("AAA FL diesel (Sun)", "~$5.59/gal"),
   ("Zillow 30-yr purch. (Sun)", "7.18%"), ("Dec +25 bp odds (Sun eve)", "88.6%")],
 "2026-11-22": [("Zillow 30-yr purch. (Sat)", "7.18%"), ("AAA diesel (Sat)", "$5.865/gal"),
   ("AAA FL diesel (Sat)", "$5.605/gal"), ("CFTC copper net long", "28,692"),
   ("Brent crude (Fri close)", "$92.57/bbl"), ("Next FOMC", "Dec 8–9")],
 "2026-11-21": [("MND daily 30-yr (Fri)", "7.33%"), ("S&P 500 (Fri)", "6,910.39"),
   ("VIX (Fri)", "35.89"), ("COMEX copper (front)", "$5.4770/lb"),
   ("10-yr Treasury (Fri)", "4.92%"), ("Brent crude (Fri)", "$92.57/bbl")],
 "2026-11-20": [("Freddie Mac 30-yr", "7.28%"), ("MND daily 30-yr", "7.45%"),
   ("S&P 500", "7,175.83"), ("COMEX copper (Dec)", "$5.6335/lb"),
   ("10-yr Treasury", "5.04%"), ("Brent crude", "$91.98/bbl")],
 "2026-11-11": [("CPI (Oct, m/m)", "+0.4%"), ("Core CPI (m/m)", "+0.3%"),
   ("Policy rate", "3.75%–4.00%"), ("30-yr fixed", "7.30%"),
   ("10-yr Treasury", "4.99%"), ("COMEX copper", "$6.2745/lb")],
 "2026-11-12": [("COMEX copper", "$6.2745/lb"), ("Dec copper", "$6.2900/lb"),
   ("LME copper", "$13,992/t"), ("LME stocks", "316,625 t"), ("30-yr fixed", "7.30%")],
 "2026-11-13": [("Daily 30-yr fixed", "7.42%"), ("Freddie Mac weekly", "7.11%"),
   ("Existing-home sales", "3.75M SAAR"), ("Median price", "$416,700"),
   ("COMEX copper", "$6.1825/lb"), ("Dec hike odds", "100%")],
 "2026-11-14": [("30-yr fixed", "7.50%"), ("PPI (y/y)", "+6.5%"),
   ("Constr. materials (y/y)", "+6.2%"), ("10-yr Treasury", "5.15%"),
   ("2-yr Treasury", "4.88%"), ("COMEX copper", "$6.0795/lb")],
 "2026-11-15": [("Copper", "$6.08/lb"), ("LME copper", "~$13,430/t"),
   ("Tariff talks", "$30B-for-$30B"), ("Next Fed meeting", "Dec 8–9")],
 "2026-11-16": [("Policy rate", "3.75%–4.00%"), ("Dec 25 bp odds (LSEG)", "89%"),
   ("LME copper", "$13,264.50/t"), ("Brent crude", "$95.37/bbl"),
   ("WTI crude", "$88.33/bbl"), ("FL price cuts (wk)", "1,238")],
 "2026-11-17": [("COMEX copper", "$5.9975/lb"), ("30-yr fixed (MND)", "7.51%"),
   ("10-yr Treasury", "5.12%"), ("S&P 500", "7,416.59"),
   ("Brent crude", "$92.44/bbl"), ("FL WC cut (2027)", "−7.4%")],
 "2026-11-19": [("Housing starts (Oct)", "1.309M"), ("SF permits (Oct)", "772,000"),
   ("Pending sales idx", "63.0"), ("COMEX copper", "$5.6685/lb"),
   ("30-yr fixed (MND)", "7.46%"), ("Brent crude", "$91.95/bbl")],
 "2026-11-18": [("NAHB HMI (Nov)", "25"), ("COMEX copper", "$5.9760/lb"),
   ("30-yr fixed (MND)", "7.48%"), ("10-yr Treasury", "5.10%"),
   ("S&P 500", "7,340.53"), ("Brent crude", "$93.14/bbl")],
}
HOME_GLANCE = [
 "Legal — biggest story: the Senate clears the BAAJA permitting bill's last 60-vote hurdle (Wed Nov 18) — budget waiver 70–26, substitute adopted 69–27, final cloture 65–31 — with the passage vote still pending at the cutoff.",
 "Legal — Florida: a thin day — the First DCA nominating commission opens applications for the Tanenbaum vacancy (due Dec 2), and the new leaders firm up an affordability agenda with Amendment 3 headed to the March regular session; IRS FIRE retires today and the OSHA HazCom deadline is tomorrow.",
 "Finance — November closed as the worst November since 2008 (S&P 500 −3.1% on the month, Nasdaq −3.8%) even as Monday's session rose (Nasdaq +1.45% to 24,479.21, S&P 500 7,344.73, Dow 50,823.73); builders fell 3–4% against the rally (Lennar −4.44%). The Fed blackout runs on (Nov 28–Dec 10) with December priced at 26.0 bp for the Dec 8–9 FOMC; MND's daily 30-year rose to 7.31%, Zillow's purchase average held at 7.18%.",
 "Finance — Inputs split Monday: COMEX copper settled $5.4620/lb (−1.00%, November −15.43%) and lumber fell $17 to $537.00, while Nucor HRC rose a 19th straight week to $1,345/short ton (+$15). No new PVC or R-454B print. Chicago PMI beat at 57.4; the Dallas Fed index missed at 6.8.",
 "Finance — WTI settled $82.40/bbl (November ≈ −21%, first monthly loss since June) and AAA fell a twelfth straight day — Florida diesel $5.4534/gal. Cyber Monday reached $8.7B online through 5 PM ET (+8.7%) and Adobe raised its forecast to $15.2B–$15.6B. Today brings JOLTS and ISM Manufacturing at 10:00 AM ET; the jobs report lands Friday, December 4."]

def glance_html(bullets):
    lis = "\n".join(f"<li>{b}</li>" for b in bullets)
    return f'<div class="glance" id="glance"><h2>At a Glance</h2><ul>{lis}</ul></div>'

def keynums_html(pairs):
    cells = "".join(f'<div class="kn"><b>{v}</b><span>{k}</span></div>' for k, v in pairs)
    return f'<div class="keynums">{cells}</div>'

# ---------- article renderer: headline + deck + impact, full text folded ----------
def strip_tags(s):
    return re.sub(r"\s+", " ", ihtml.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

def excerpt(text, n):
    t = re.sub(r"\s+", " ", text).strip()
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"

def item_deck(block, headline):
    text = strip_tags(block)
    if headline and text.startswith(headline):
        text = text[len(headline):].lstrip(" —–-:")
    m = re.search(r"Key (?:numbers|figures):\s*(.*?)(?=\s*(?:Publication date|Published|Source|Why it matters)\b|$)", text, re.S)
    if m:
        return excerpt(m.group(1), 230)
    return excerpt(text, 230)

def item_impact(block):
    m = re.search(r"(?:Why it matters to Sharma|Sharma impact):\s*(.*)", strip_tags(block), re.S)
    return excerpt(m.group(1), 260) if m else ""

# ---------- story pages (per Sanjay 2026-11-15: clicking a headline or a
# photo must open a new page to read the story) ----------
STORY_PAGES = {}   # docs-relative path -> (title, body)
_STORY_KEYS = {}   # (section, date, headline) -> path
_USED_SLUGS = set()

def slugify(text):
    t = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (t[:64].rstrip("-") or "story")

def story_paths_for(section, date, kind=None):
    out = []
    for (sec, d, h), (p, kd) in _STORY_KEYS.items():
        if sec == section and d == date and (kind is None or kd == kind):
            out.append(p)
    return out

def story_page(ctx, headline, deck, impact, photo_entry, rest_html, deck_html="", kind="item"):
    """Register a standalone story page; return its docs-relative path."""
    k = (ctx["section"], ctx["date"], headline)
    if k in _STORY_KEYS:
        path = _STORY_KEYS[k][0]
    else:
        base = slugify(headline)
        slug, n = base, 2
        while (ctx["section"], ctx["date"], slug) in _USED_SLUGS:
            slug = f"{base}-{n}"; n += 1
        _USED_SLUGS.add((ctx["section"], ctx["date"], slug))
        path = f'{ctx["section"]}/story/{ctx["date"]}-{slug}.html'
        _STORY_KEYS[k] = (path, kind)
    imp = f'<p class="impact"><b>Why it matters to Sharma:</b> {impact}</p>' if impact else ""
    deck_h = deck_html or (f'<p class="deck">{deck}</p>' if deck else "")
    body = (f'<p class="crumb"><a href="../../{ctx["sec_home"]}">&larr; {ctx["sec_label"]}</a> &middot; '
            f'<a href="../../{ctx["section"]}/archive/{ctx["date"]}.html">Edition of {ctx["date"]}</a></p>'
            f'<span class="kicker">{ctx["sec_label"]} &middot; {ctx["date_label"]}</span>'
            f'<h1 class="storyhead">{headline}</h1>'
            f'{photo_html(photo_entry, "../../")}{deck_h}{imp}'
            f'<div class="fullbody">{rest_html}</div>'
            f'<p class="totop"><a href="../../{ctx["sec_home"]}">&larr; Back to the {ctx["sec_label"]}</a></p>')
    STORY_PAGES[path] = (headline, body, ctx["section"])
    return path

ITEM_SPLIT = r'(<h3>.*?</h3>|<p><strong>Item\s+\d+[A-Z]?\s*—.*?</strong></p>)'


def render_section_body(body, ctx=None):
    parts = re.split(ITEM_SPLIT, body, flags=re.S)
    intro, items = parts[0], []
    for i in range(1, len(parts), 2):
        marker = parts[i]
        rest = parts[i + 1] if i + 1 < len(parts) else ""
        items.append((marker, marker + rest))
    if not items:
        if len(strip_tags(body)) > 700:
            deck = excerpt(strip_tags(body), 230)
            if ctx:
                path = story_page(ctx, ctx.get("sec_title") or "Section in full",
                                  deck, "", None, body, kind="section")
                href = f'{ctx["prefix"]}{path}'
                return (f'<div class="item"><p class="deck">{deck}</p>'
                        f'<a class="cont" href="{href}">Read this section in full &rarr;</a></div>')
            return (f'<div class="item"><p class="deck">{deck}</p>'
                    f'<details class="full"><summary>Read this section in full</summary>'
                    f'<div class="fullbody">{body}</div></details></div>')
        return body
    out = []
    if strip_tags(intro):
        out.append(f'<div class="sec-intro">{intro}</div>')
    for marker, block in items:
        headline = strip_tags(marker)
        deck = item_deck(block, headline)
        impact = item_impact(block)
        imp = f'<p class="impact"><b>Why it matters to Sharma:</b> {impact}</p>' if impact else ""
        if ctx:
            rest = block[len(marker):]
            path = story_page(ctx, headline, deck, impact, None, rest)
            href = f'{ctx["prefix"]}{path}'
            out.append(
                f'<div class="item"><h3 class="item-head"><a href="{href}">{headline}</a></h3>'
                f'<p class="deck">{deck}</p>{imp}'
                f'<a class="cont" href="{href}">Read the full story &rarr;</a></div>')
        else:
            out.append(
                f'<div class="item"><h3 class="item-head">{headline}</h3>'
                f'<p class="deck">{deck}</p>{imp}'
                f'<details class="full"><summary>Read the full story</summary>'
                f'<div class="fullbody">{block}</div></details></div>')
    return "\n".join(out)

def render_article(md_text, date, prefix):
    raw = md_to_html(md_text)
    chunks = re.split(r'(<h2>.*?</h2>)', raw, flags=re.S)
    preamble = chunks[0]
    sections = []
    for i in range(1, len(chunks), 2):
        sections.append((chunks[i], chunks[i + 1] if i + 1 < len(chunks) else ""))
    imgs = IMAGES.get(date, {})
    nav_items, rendered = [], []
    sec_no = 0
    inline_placed = False
    for idx, (heading, body) in enumerate(sections):
        title = plain_heading(strip_tags(heading))
        if not strip_tags(body):
            rendered.append(f'<p class="windowline">{title}</p>')
            continue
        sec_no += 1
        sid = f"sec-{sec_no}"
        nav_items.append(f'<a href="#{sid}">{title}</a>')
        fctx = {"section": "finance", "date": date, "date_label": FIN[date][1],
                "sec_label": "Finance Briefing", "sec_home": "finance/index.html",
                "prefix": prefix, "sec_title": title}
        rendered.append(f'<h2 id="{sid}">{title}</h2>' + render_section_body(body, fctx))
        if not inline_placed and imgs.get("inline"):
            inl = photo_html(imgs["inline"], prefix, "small")
            paths = story_paths_for("finance", date, "item") or story_paths_for("finance", date)
            if inl and paths:
                inl = f'<a class="photolink" href="{prefix}{paths[0]}">{inl}</a>'
            rendered.append(inl)
            inline_placed = True
    nav = ""
    if nav_items:
        nav = '<nav class="jump"><a href="#glance">At a Glance</a>' + "".join(nav_items) + "</nav>"
    top = ""
    if FIN_GLANCE.get(date):
        top += glance_html(FIN_GLANCE[date])
    if FIN_NUMBERS.get(date):
        top += keynums_html(FIN_NUMBERS[date])
    if imgs.get("lead"):
        lead = photo_html(imgs["lead"], prefix)
        paths = story_paths_for("finance", date, "item") or story_paths_for("finance", date)
        if lead and paths:
            lead = f'<a class="photolink" href="{prefix}{paths[0]}">{lead}</a>'
        top += lead
    return (preamble + nav + top + "\n".join(rendered) +
            '<p class="totop"><a href="#top">Back to top ↑</a></p>')

FIN = {  # date -> (report glob, weekday label, archive one-liner)
 "2026-12-17": ("sharma-daily-finance-news-2026-12-17-*", "Thursday, December 17, 2026",
   "Wed Dec 16 was a chip-led rebound that repaired nothing in housing: S&P 500 6,974.08 (+1.17%), Dow 47,916.42 (+0.43%, five-day skid snapped), Nasdaq 23,448.50 (+1.48%, back positive for 2026), Russell 2000 2,606.77, VIX 23.77 (−6.42%), SOX +5.99% to 9,369.93 on Beijing's readout that Trump is willing to export more chips (White House issued no readout). Bonds went the other way: par 10-year 4.90% (+6 bp), 2-year 4.71%, 30-year 5.30%; dollar ~106.6, highest since Mar 2025; FedWatch January hike ~80−82% (late read 80.4%). November retail sales flat at $748.7B (+6.2% y/y) with the control group +0.7%; industrial production −0.1%, factory output −0.2%. NAHB December fell to 24, lowest since Apr 2012: current sales 26, traffic 16, 42% of builders cutting at an average 7%, South 3-month average 24. MND 30-year 7.25% (+1 bp); MBA contract 7.32%, applications −0.9% a third straight week; Freddie Mac 7.23% stands to today. Copper split: LME cash $11,637.00/t (+1.10%), 3-month $11,700.00/t, stocks 341,700 t; COMEX front month settled $5.2225/lb (−0.40%, 52-week low). Lumber Jan27 ~$554.50 (CME Dec 15 settle $554.00); Nucor HRC $1,375/st stands. Oil rebounded: WTI $78.34 (+2.97%), Brent $86.18 (+3.62%) on a surprise EIA crude draw (−2.074M bbl) and Gulf tanker attacks. AAA Wed: U.S. regular $3.3793, U.S. diesel $5.1868; Florida regular $3.3140, Florida diesel $5.1392 (−1.78c, tenth straight new low). Gold Feb $3,638.80 (−2.66%), front silver $41.381. Bitcoin $44,038.03 (−0.61%). Builders fell: DHI $132.73 (−1.32%), PHM $114.70 (−1.23%), LEN $69.93 (−2.14%) \u2014 then Lennar missed after the close: GAAP EPS $0.06, adjusted $0.79 vs ~$1.41 cons., revenue $7.65B vs ~$8.71B, deliveries 19,448 (−16%), orders 15,954 (−20%), margin 12.2%, Q1 FY27 guided to ~11%; shares −6\u20139% after hours. Micron +7.87% on Apple's $8.5B Manassas memory deal. Altos Florida unchanged a sixth read ($470,000 / 86,633 / MAI 30 / 43% cut). Caesarstone filed Chapter 11 Wed (D. Del. 26-11994) after a $47.7M silica judgment; ~700 claims stayed, DIP up to $35M. Today: housing starts + Freddie Mac, ECB/BoE decisions, Lutnick Senate testimony, Lennar call 11 AM, Micron after close."),
 "2026-12-16": ("sharma-daily-finance-news-2026-12-16-*", "Wednesday, December 16, 2026",
   "Tue Dec 15 was a second straight down day: S&P 500 6,893.46 (\u22121.30%, second close below 7,000), Dow 47,713.51 (\u22121.62%, fifth straight fall, 2026 gains wiped out), Nasdaq 23,106.43 (\u22120.87%), Russell 2000 2,585.55, VIX 25.40. Par yields eased: 10-year 4.84% (\u22122 bp), 2-year 4.67%, 30-year 5.24%; funds target 4.00%\u20134.25%, prime 7.25%. November PPI \u22120.1% m/m on gasoline \u221215.6%, but core +0.4% m/m and core goods +5.5% y/y; Empire State 15.9 with prices paid 58.0 and factory employment a survey record. Williams called inflation 'persistently too high'; FedWatch January hike ~80\u201382% (from ~85% Mon); Goldman moved its final-hike call to January. MND 30-year 7.24% (\u22121 bp, lowest since Nov 9); Freddie Mac 7.23% stands to Thu. Copper: LME cash $11,510.50/t (\u22121.6%), 3-month $11,580.00/t, stocks 338,250 t; COMEX $5.2435/lb (+0.16%). Lumber Jan27 closed $555.00 (Mon CME settlement confirmed $553.50); Nucor HRC $1,375/st stands, no new letter. Oil at four-month lows: WTI $76.08 (\u22121.9%), Brent $83.17. AAA Tue: U.S. regular $3.3967, U.S. diesel $5.2166; Florida regular $3.3137 (+0.96c), Florida diesel $5.1570 (\u22120.61c, ninth straight new low). Gold Feb $3,738.10 (+1.31%), silver front $42.938 (+2.89%). Bitcoin $44,306.35 (\u22123.13%). Oracle +9.86% to $108.32, but its 10-Q (filed Tue) disclosed $13.3B of refundable customer prepayments tied to the November chip rule; Nvidia \u22123.56% to $119.22, a new 2026 low, on the reported China shipment suspension. Builders fell: DHI $134.50 (\u22123.36%), PHM $116.13 (\u22123.12%), LEN $71.46 (\u22121.95%) \u2014 Lennar reports today after the close. Carrier residential +8% and Wilo +7.5% took effect Tue. Trump\u2013Xi dinner at Doral ended with no truce extension announced \u2014 Jan 10, 2027 expiry stands; Section 301 comments due Jan 5. Altos Florida unchanged a fifth read ($470,000 / 86,633 / MAI 30 / 43% cut). Brightspeed Chapter 11 (S.D. Tex., filed Dec 15, ~$12.0B funded debt, $2.5B DIP); contractor Dycom ~$116.5M contingent exposure. Today: retail sales + industrial production, NAHB December, MBA, Lennar after close. Ahead: Freddie Mac + housing starts Thu Dec 17, Micron Thu after close, ECB/BoE Thu, BoJ Fri."),
 "2026-12-15": ("sharma-daily-finance-news-2026-12-15-*", "Tuesday, December 15, 2026",
   "Mon Dec 14 was a down day: S&P 500 6,984.58 (\u22121.15%, first close below 7,000 since Nov 20), Dow 48,499.55 (\u22121.01%), Nasdaq 23,308.75 (\u22121.18%), Russell 2000 2,620.58, VIX 24.61; chips led down (SOX \u22123.07%) on the Senate Nvidia China-licence letter \u2014 Nvidia $123.62 (\u22123.07%), a 19-month low. Bonds eased: par 10-year 4.86% (\u22122 bp), 2-year 4.72%, 30-year 5.24%; FedWatch ~85% for a January hike (from ~69% a week earlier); prediction markets ~77%\u201378.5%. MND 30-year 7.25% unchanged (FHA 6.87%, VA 6.89%, jumbo 7.41%); Zillow purchase 7.04%; Freddie Mac 7.23% to Thu. Copper broke below $12,000 on the officials: LME cash $11,696.00/t (\u2212$311), 3-month $11,758.00/t, stocks 334,325 t; COMEX $5.2350/lb (\u22122.86%). Nucor HRC $1,375/st (+$10, 21st straight rise), CSI $1,445; lumber ~flat (settlement quarantined); no new PVC/R-454B print. Oil steadied: WTI $77.52 (+0.41%), Brent $84.78. AAA Mon: U.S. regular $3.4171, U.S. diesel $5.2403; Florida regular $3.3041, Florida diesel $5.1631 (\u22122.09c, eighth straight new low). Gold front $3,667.30 (\u22121.43%), silver $41.730 (\u22123.61%). Bitcoin $45,740.22 (\u22123.91%). Builders \u22123\u20134%: DHI $139.17, PHM $119.87, LEN $72.88. Oracle beat after the close: revenue $22.089B (+38%), EPS $2.04, cloud $14.3B (+80%), RPO $638B, FCF \u2212$24.4B, FY27 EPS guide $8.10+. G20 day one at Doral: Vietnam/India statements set no U.S. tariff rate (Section 301 governs; comments due Jan 5); China truce still expires Jan 10 \u2014 Trump\u2013Xi dinner tonight. Altos Florida unchanged a fourth read ($470,000 / 86,633 / MAI 30 / 43% cut). Today: PPI + Empire State 8:30 AM ET, Carrier +8% and Wilo +7.5% take effect. Ahead: retail sales Wed, Lennar Dec 16 after close, ECB/BoE Dec 17, BoJ Dec 18. No new U.S. construction filing dated Monday."),
 "2026-12-14": ("sharma-daily-finance-news-2026-12-14-*", "Monday, December 14, 2026",
   "Sunday Dec 13 was a closed-market day \u2014 Friday's closes stand: S&P 500 7,066.17 (+0.28%), Nasdaq 23,587.96 (+1.09%), Dow 48,993.88 (\u22120.31%), Russell 2000 2,646.16, VIX 23.25; par 10-year 4.88%, 2-year 4.74%; MND 30-year 7.25% stands (Zillow Sunday purchase 7.04%, \u221227 bp on the week). Xi arrived in Miami Sunday for the G20 at Doral (Dec 14\u201315, Trump\u2013Xi dinner Tue night); Trump declined to confirm a truce extension (expires Jan 10, 2027). Futures reopened firmer Sunday evening (S&P +0.4%, Nasdaq +0.3%, Dow +0.3%). CME FedWatch firmed to 82.7% for a January hike (from ~73.5% Fri; cumulative +50 bp through March 53.2%); prediction markets ~74.5%\u201378%. AAA Sunday: U.S. regular $3.4228, Florida regular $3.3146, Florida diesel $5.1840 (\u22122.76c, seventh straight new low). Bitcoin $47,601.21 (\u22120.05%); weekly close ended a nine-week losing streak. Copper: Friday officials stand (LME cash $12,007.00/t, COMEX $5.3890/lb); Friday London 3-month close $11,978.50/t (\u22123.3% week). Altos Florida unchanged a third read ($470,000 / 86,633 / MAI 30 / 43% cut). Today: ICP up to +7.5% and Dayus +6% take effect, Nucor letter due, Oracle after the close (cons. EPS $1.89, rev $21.33B). Ahead: Carrier +8% Tue Dec 15, PPI Tue, retail Wed, Lennar Dec 16, ECB/BoE/BoJ Dec 17\u201318. No new U.S. construction filing dated Sunday."),
 "2026-12-13": ("sharma-daily-finance-news-2026-12-13-*", "Sunday, December 13, 2026",
   "Saturday Dec 12 was a closed-market day \u2014 Friday's closes stand: S&P 500 7,066.17 (+0.28%), Nasdaq 23,587.96 (+1.09%), Dow 48,993.88 (\u22120.31%), Russell 2000 2,646.16, VIX 23.25; par 10-year 4.88%, 2-year 4.74%; MND 30-year 7.25% stands (Zillow Saturday snapshot 7.04%, a different survey). The hard event: Trump signed the stopgap Saturday morning \u2014 H.R. 1520 is law, funding through Mar 19, 2027 (Senate 82\u201314). AAA Saturday: U.S. regular $3.4339, Florida regular $3.3292, Florida diesel $5.2116 (\u22122.53c, sixth straight new low). Bitcoin Saturday (Binance) $47,625.38 (+1.41%). Sucden Saturday commentary: copper slipped below $12,000/t toward $11,935/t \u2014 Friday officials stand (LME cash $12,007.00/t, COMEX $5.3890/lb). Madison lumber index $456 (+2% w/w); CME lumber week +2.7% to $553.50; Nucor $1,365/st stands. Altos Florida unchanged: $470,000 / 86,633 / MAI 30 / 43% cut. Sarasota week Dec 6\u201312: 341 new listings, 180 closed, median $427,182 at 91.6% of ask, 55.6% cash. Ahead: G20 Doral Dec 14\u201315 (Trump\u2013Xi; truce expires Jan 10), ICP Dec 14, Carrier Dec 15, PPI Tue, retail Wed, Lennar Dec 16 after close (cons. EPS $1.44), ECB/BoE/BoJ Dec 17\u201318. No new U.S. construction filing dated Saturday; Anderson Restoration (M.D. Fla. 3:26-bk-05734, petition Dec 11) surfaced in indexes Saturday."),
 "2026-12-12": ("sharma-daily-finance-news-2026-12-12-*", "Saturday, December 12, 2026",
   "Fri Dec 11 was the partial bounce: Nasdaq +1.09% to 23,587.96, S&P 500 +0.28% to 7,066.17, Dow \u22120.31% to 48,993.88, Russell 2000 \u22120.26% to 2,646.16, VIX 23.25 \u221211.36% \u2014 week still down: S&P \u22123.16%, Dow \u22123.48%. Oil plunged ~6%: WTI $77.20 (\u22125.75%), Brent $84.77 (\u22126.00%), lowest since August, after the House War Powers vote (213\u2013208) and Israel's 58\u201350 vote installing Eisenkot. Bonds rallied: par 10-year 4.88% (\u22125 bp), 2-year 4.74%, 30-year 5.26%. MND 30-year fell 8 bp to 7.25% \u2014 lowest since Nov 9 (FHA 6.86%, VA 6.87%); Freddie Mac stands at 7.23%. Fed stayed hawkish: Goolsbee said inflation is 'getting worse' in services, Waller called the dots 'a very hawkish signal'; FedWatch January ~73.5%; UBS pencils in January + March. Copper fell both exchanges: LME cash $12,007.00/t (\u2212$263), 3-month $12,055.50/t, contango $48.50 (9th session), stocks 332,850 t; COMEX front $5.3890/lb (\u22121.57%, week \u22123.39%). Lumber $553.50 (+$2.00); Nucor $1,365/st stands. AAA Fri: U.S. regular $3.4514, U.S. diesel $5.3377; Florida regular $3.3479, Florida diesel $5.2369 (\u22122.40c, fifth straight new low). Gold $3,753.40 (+0.20%). Bitcoin $46,962.88 (+0.09%). Builders stabilised: DHI $143.82 (+0.41%), PHM $124.04 (+0.28%), LEN $75.99 (+0.20%). Altos Florida finally moved: median list $470,000, inventory 86,633, MAI 30, 43% cut. Senate passed the stopgap 82\u201314 \u2014 funding through Mar 19, 2027, no shutdown. Saturday Dec 12: markets closed, Friday closes stand."),
 "2026-12-11": ("sharma-daily-finance-news-2026-12-11-*", "Friday, December 11, 2026",
   "Thu Dec 10 was the reversal: Dow plunged 1,586.58 (\u22123.13%) to 49,148.59 \u2014 second-steepest point drop of the year \u2014 S&P 500 7,046.57 (\u22122.91%), Nasdaq 23,334.34 (\u22123.03%), Russell 2000 2,653.03 (\u22122.99%), VIX 26.23 (+26.5%). November CPI landed exactly on forecast: headline \u22120.1% m/m (+3.7% y/y), core +0.2% (+2.9% y/y), shelter +0.4%, gasoline \u22128.6% \u2014 and January FedWatch firmed to 75.8% early to ~80% after CPI; brokerages at two-plus 2027 hikes (Morgan Stanley/Wells Fargo three). Bonds sat it out: par 10-year 4.93% (+1 bp), 2-year 4.78% unch., 30-year 5.30%. MND 30-year flat at 7.33% (FHA 6.92%, VA 6.93%); Freddie Mac weekly +2 bp to 7.23% (15-yr 6.51%). Claims 193,000 (+12,000), continuing 1.661M. The trigger was AI financing: Nscale paused its West Virginia Monarch data centre for Anthropic (up to $45B) for lack of financing (Q1 2027 target); Nebius \u22129.87%, Caterpillar \u22127.77% to $530.20. Nvidia fell 5.46% to $125.57 (year low $124.50) as Huang apologised to House Intelligence, acknowledged chip diversion to China and unveiled an own-for-life model. Builders reversed: DHI $143.15 (\u22123.48%), PHM $123.63 (\u22123.45%), LEN $75.85 (\u22124.25%), TOL $138.51 (\u22122.93%); Wells Fargo cut DHI target to $155, LEN to $76. Copper split: LME officials cash $12,270.00/t (+$75), 3-month $12,291.00/t, contango $21 (8th session), stocks 331,100 t; COMEX front $5.4750/lb (\u22121.86%). Lumber $551.50 (+$1.00); Nucor $1,365/st stands. Oil split: WTI $81.91 (\u22120.12%), Brent $90.18 (+0.54%). AAA Thu: U.S. regular $3.4631, U.S. diesel $5.3750; Florida regular $3.3666, Florida diesel $5.2609 (\u22122.91c, fourth straight new low). Gold: COMEX Dec $3,722.20 (\u22121.43%), Feb $3,745.80 (\u22121.47%). Bitcoin $46,920.25 (\u22126.97%). Altos Florida identical a sixth read ($469,999 / 86,905 / MAI 30). FRALEGE GROUP INC (Poinciana FL) filed Ch. 11 Thu (M.D. Fla. 26-09614). Ahead: funding expires midnight Fri Dec 11 (House CR 344\u201374 through Mar 19; Senate votes Fri; shutdown odds ~8%\u201314%); ICP Dec 14, Carrier Dec 15, Lennar Dec 16 (est.)."),
 "2026-12-10": ("sharma-daily-finance-news-2026-12-10-*", "Thursday, December 10, 2026",
   "Wed Dec 9 was the Fed's day: the FOMC hiked +25 bp to 4.00%–4.25% on a unanimous 12–0 vote (second hike of 2026) and the dot plot shifted sharply hawkish — median end-2027 4.625%, nine of 18 officials at two 2027 hikes, eight at three, one at cuts; 2027 PCE median 2.4% (from 2.3%). Banks moved prime 7.00% → 7.25% effective Thu Dec 10 (BNY, M&T, U.S. Bancorp, Wells Fargo, Northern Trust, Fifth Third); post-statement January-hike pricing rose to ~69%–76% from ~67%. Bonds rallied on hike day: par 10-year 4.92% (−9 bp, first sub-5% of this run), 2-year 4.78% (−5 bp), 30-year 5.31% (−7 bp), 10s–2s +14 bp. Stocks erased a 1.4% post-statement drop to close flat: Dow 50,735.17 (−0.01%), S&P 500 7,258.07 (+0.01%), Nasdaq 24,063.38 (+0.16%), Russell 2000 2,734.86 (+0.68%), VIX 20.73 (−5.04%); COMEX gold settled $3,801.80/oz (+0.12%). The rotation reversed: SOX +3.29% to 9,228.14, Nvidia +2.28% to $132.82, Microsoft −3.98% to $457.89, Tesla −4.30% to $349.02 (fourth straight fall), SpaceX +2.11%. After the close Nvidia filed its delayed 10-Q (4:41 PM ET): revenue $115.8B (+103%), Data Center $107.6B, net income $65.3B, EPS $2.70, gross margin 74.8%, NO restatement; two material weaknesses confirmed; SEC/DOJ/Commerce investigations disclosed, fines 'reasonably possible'; supply commitments $390B; Q4 guide $130B ±3%; Huang salary cut to $1 via 8-K; stock +~1.6% after hours. November existing-home sales fell 6.2% to 3.49M — lowest since July 2010, below 3.65M consensus, −14.7% y/y; median $409,400 (−0.1% y/y, second straight annual decline); inventory 1.50M (5.2 months); South 1.59M (−15.0%), median $355,400. MND 30-year 7.33% (−2 bp, lowest since Nov 30; 15-yr 6.94%, FHA 6.95%, VA 6.97%); Zillow purchase 30-year 7.16% (−5 bp), 15-yr 6.43% (−15 bp), VA 6.72%; MBA weekly (w/e Dec 4): contract rate 7.35% (from 7.28%), points 0.82, total apps −0.8%, purchase apps −4%, MBA jumbo 7.24%. Builders reversed Tuesday in full: DHI $148.31 (+2.3%), PHM $128.05 (+4.0%), LEN $79.22 (+3.8%), TOL $142.69 (+4.4%). Copper rose: LME officials cash $12,195.00/t (+$99.50), three-month $12,265.00/t (+$105.00), contango $70.00 (7th session), stocks 336,500 t (−2,425 t); COMEX front month settled $5.5785/lb (+7.60¢, +1.38%), HG=F close the same. CME lumber front month closed $550.50 (+$4.50); Nucor's $1,365/st stands (next letter Mon Dec 14). Oil fell on a fifth straight build: EIA crude +2.4M bbl to 424.6M (vs ~+1.3M expected), gasoline +4.4M, distillate +5.9M, SPR 267.1M; WTI settled $82.01 (−0.34%), Brent $89.70 (−1.16%, lowest in over two weeks). AAA Wednesday: U.S. regular $3.4609 (+0.13¢), U.S. diesel $5.4111 (−3.02¢); Florida regular $3.3811 (−1.55¢), Florida diesel $5.2900 (−2.03¢, third straight new low for this run). Bitcoin Wednesday close $50,433.05 (+6.56%). Altos Florida identical a fifth read (median list $469,999, inventory 86,905, MAI 30, 42% cut). SJ Woodwork & Cabinetry LLC (Groveland FL) filed Ch. 11 Sub V Wed (M.D. Fla. 26-09607); EMRO Homes Construction (Plano TX) also filed. LME 3-month close, WTI digest print, gold spot-style prints and Anthropic's Wed close quarantined in Could not verify. Ahead: CPI + Freddie Mac today Thu Dec 10, Huang House Intelligence testimony today; funding expires after Fri Dec 11; ICP +7.5% Dec 14, Carrier +8% Dec 15."),
 "2026-12-09": ("sharma-daily-finance-news-2026-12-09-*", "Wednesday, December 9, 2026",
   "Tue Dec 8 snapped the two-day slide at the index level only: Dow 50,738.80 (+0.63%), S&P 500 7,257.08 (+0.48%), Nasdaq 24,026.11 (+0.84%), VIX 21.83 (−6.15%) — while Russell 2000 fell a third day to 2,716.49 (−0.32%) and chips fell a fifth (SOX 8,933.82 −0.65%; Nvidia $129.86, −0.77%, 10-Q due today). Microsoft +3.99% to $476.88 led a software rotation; Tesla $364.70 (−0.93%), SpaceX $135.13 (+5.40%, back above its $135 IPO), Anthropic $116.80 (+0.97%). Treasuries barely moved: par 10-year 5.01% unch., 2-year 4.83% (+4 bp), 30-year 5.38% (+1 bp); the $39B 10-year reopening cleared strong (4.977%, bid-to-cover 2.64). FedWatch held the hike at 100% all day (94.6%–94.9% for +25 bp, 5.1%–5.4% for +50 bp, hold 0%; prime → 7.25%); decision + dot plot + Warsh presser today Wed Dec 9 at 2 PM ET; January cumulative pricing ~64.8% for +50 bp. Q3 productivity revised to +4.9% with unit labour costs −2.0%; October trade deficit widened 15.0% to $120.3B on record imports of $451.6B (+5.8%, AI capital goods). NFIB November optimism fell 2.6 to 95.2 — lowest since Oct 2024; Uncertainty 89 (+5); expected easier credit net −6%. MND 30-year 7.35% unch. (jumbo 7.71%, −1 bp); Zillow purchase 30-year 7.21% (−10 bp), 7/1 ARM 6.67% (−18 bp), VA 6.81% (+17 bp); Freddie Mac 7.21% stands to Thu. Toll Brothers' call: demand break from late September, October weakest, incentives ~9% (from 7.5%), FY27 operating cash flow guided to ~$700M from $1.2B, absorption 24 → ~18; TOL closed $136.71 (−5.48%) and builders fell against the tape (DHI $144.98 −2.7%, PHM $123.12 −4.0%, LEN $76.32 −2.9%). Copper rebounded: LME officials cash $12,095.50/t (+$20.00), three-month $12,160.00/t (+$15.00), stocks 338,925 t (−1,725 t); LME 3-month close ~$12,161/t (+~0.9%); COMEX continuous $5.5025/lb (+0.61%); China November imports 503,000 t, a two-year high, Yangshan premium $435/t. CME lumber Jan 2027 settled unch. at $546.00; Nucor's $1,365/st stands (next letter Mon Dec 14). Oil rebounded: WTI $82.29 (+0.86%), Brent $90.75 (+0.96%); EIA December STEO: Brent to average $85/bbl in 2027 (Q4 $77), U.S. gasoline $3.52/gal. AAA Tuesday: U.S. regular $3.4596, U.S. diesel $5.4413; Florida regular $3.3966, Florida diesel $5.3103 (−1.16¢, another new low for this run). Bitcoin Tuesday close $47,328.08 (−0.21%). Altos Florida identical a fourth read (median list $469,999, inventory 86,905, MAI 30, 42% cut). Fannie Mae HPSI November print UNVERIFIED (quarantined). No Florida construction bankruptcy dated Tuesday. Ahead: existing home sales this morning, FOMC 2 PM ET, CPI + Freddie Mac Thu Dec 10; ICP +7.5% Dec 14, Carrier +8% Dec 15."),
 "2026-12-08": ("sharma-daily-finance-news-2026-12-08-*", "Tuesday, December 8, 2026",
   "A second straight steep down day with flat bonds: Dow 50,420.61 (−0.67%), S&P 500 7,222.54 (−1.02%), Nasdaq 23,826.04 (−1.49%), Russell 2000 2,725.26 (−1.72%), VIX 23.26 (+7.34%) — and the Treasury par curve unchanged (10-year 5.01%, 2-year 4.79%, 30-year 5.37%). Monday's closing FedWatch held the Dec 9 hike at 100% (94.6% for +25 bp, 5.4% for +50 bp, hold 0%; prime → 7.25%). Nvidia fell another 5.72% to $130.87 (late 10-Q, material weaknesses; deadline Wed Dec 9; Citi target cut to $190) and Tesla fell 10.36% to $368.12 as the SpaceX merger talks ended (SpaceX $128.20, −2.89%); Anthropic fell 8.19% to $115.68 after Amodei's global-pause post. NY Fed November SCE: one-year inflation expectations 3.5% (−0.4 pp), job-loss probability 15.4% (highest since Mar 2025), credit harder to get. October consumer credit +$6.15B vs +$14.1–14.2B consensus (revolving −2.6% annualised). MND 30-year 7.35% (−2 bp), jumbo 7.72% (+30 bp); Zillow purchase 30-year 7.31% unch.; Freddie Mac 7.21% stands. Toll Brothers missed after the close: Q4 EPS $4.11 vs $4.88 cons., deliveries 3,432 at ~$1,034,000, margin 25.3%, contracts −16% to $2.11B, backlog $4.81B, FY27 guided to 8,500–9,500 deliveries at 25.0% — shares fell sharply after hours. Builders regular session: DHI $149.00 (−0.4%), PHM $128.21 flat, LEN $78.57 (−1.4%). Copper split: COMEX Dec $5.5770/lb flat, LME officials cash $12,075.50/t / 3-month $12,145.00/t (stocks 340,650 t), LME 3-month close $12,057.50 (−2.65%); CME lumber $546.00 (+$6.50); Nucor HRC +$20 to $1,365/st (20th straight rise; CSI $1,435). Oil a third down day: WTI $81.59 (−1.88%), Brent $89.89 (−1.90%), lowest since Nov 23. AAA Monday: U.S. regular $3.4789, U.S. diesel $5.4609, Florida regular $3.4150, Florida diesel $5.3219 (−2.04¢, new low for this run). Bitcoin Monday close $47,428.06 (+2.15%). Florida UPDATE (PBP Dec 7): Miami-Dade 7.5 mo houses / 16.2 condos, Palm Beach 5.7 / 9.9, Broward 6.1 / 14.6 — only St. Lucie condos moved (10.9 → 10.8); Altos unchanged. A. O. Smith +9.5% took effect Mon Dec 7. One trade-adjacent bankruptcy dated Monday (Clean Surface Pressure Washing, Phoenix AZ, Ch. 11 Sub V). Ahead: FOMC decision + dot plot and Nvidia's 10-Q deadline Wed Dec 9, CPI + Freddie Mac Thu Dec 10, funding expires after Fri Dec 11."),
 "2026-12-07": ("sharma-daily-finance-news-2026-12-07-*", "Monday, December 7, 2026",
   "A closed-market Sunday with live edges: Friday's closes stand (Dow 50,760.79, S&P 500 7,297.07, Nasdaq 24,186.78, VIX 21.67, 10-year 5.021%, MND daily 30-year 7.37%, Freddie Mac 7.21%). Sunday's FedWatch prints cluster at 94.6%–96.6% for +25 bp with the balance for +50 bp at the Dec 8–9 FOMC (hold 0% — a hike at 100% in every print; 12:30 PM ET print 96.6% / 3.4%); futures imply 89 bp of tightening by July (Reuters); Citi expects another +25 bp in January; 2027 futures pricing is two more hikes, down from three. Trump posted at 10:15 AM ET demanding a 'giant' rate cut ('there is no real inflation, there is deflation'; housing 'dead') against October PCE +3.8% y/y — pricing did not move. Futures reopened firm (Dow +22 early) then faded (S&P 500 futures −0.2%, Nasdaq futures −0.5% in Reuters' wrap; 10-year holding at 5.016%). 23/5 trading launched at 9:00 PM ET on Nasdaq, NYSE Arca, Cboe EDGX, MEMX and 24X; Nvidia traded ~$137.50 overnight vs $138.81. UPDATE: CENTCOM says Friday's F-16 was downed by 'incorrect targeting by another U.S. aircraft' (pilot in good condition; full investigation ongoing), and U.S. aircraft disabled the tanker M/T Fogas Sunday; crude held (Brent $91.95 +0.3%, WTI $83.39 +0.3%; Gulf flows ~80% of pre-war). Bitcoin rebounded: Sunday close $46,428.74 (+7.78%; range $42,938.99–$47,314.31), still −18.85% over five sessions. Zillow Sunday purchase rates unchanged (30-year 7.31%, 15-year 6.61%, VA 6.64%); refinance 30-year −7 bp to 7.52%. AAA Sunday: U.S. regular $3.4796, Florida regular $3.4226, Florida diesel $5.3423 (−1.49¢, new low for this run). Florida UPDATE (PBP Dec 6): Miami-Dade 7.5 months houses / 16.2 condos, Palm Beach 5.7 / 9.9, Broward 6.1 / 14.6; 42.9% of 48,522 listings cut. Altos Dec 7 page identical — no new weekly move. Inputs stand: COMEX copper $5.5780/lb, SMU steel $1,405/st, Nucor $1,345 (letter due today); no new PVC or R-454B print. A. O. Smith +9.5% takes effect today, Mon Dec 7; Toll Brothers reports after today's close (Zacks cons. $4.88 vs $4.58; deliveries guided 3,450–3,550, margin 26% −110 bp). Nvidia's 10-Q deadline is Wed Dec 9, the FOMC day. No construction-trade bankruptcy dated Sunday (Rogue Burgers, a San Diego restaurant, filed Subchapter V)."),
 "2026-12-06": ("sharma-daily-finance-news-2026-12-06-*", "Sunday, December 6, 2026",
   "A closed-market Saturday: Friday's closes stand (Dow 50,760.79, S&P 500 7,297.07, Nasdaq 24,186.78, VIX 21.67, 10-year 5.021%, MND daily 30-year 7.37%, Freddie Mac 7.21%). Saturday priced the FOMC week: FedWatch 95.6% for +25 bp and 4.4% for +50 bp at the Dec 8–9 FOMC (hold 0%); all 93 Reuters-polled economists expect +25 bp to 4.00%–4.25% (prime → 7.25%); Friday's −6,000 payrolls cut the 2027 path (futures: two more 2027 hikes, down from three; Yardeni 71% for 50 bp across Dec+Jan; Nomura three straight hikes to 4.50%–4.75%). Zillow Saturday: 30-year purchase 7.31% (+2 bp), 15-year 6.61%, refinance 7.59%. Zillow's 2027 outlook (Dec 3, late-located): sales −5.4% to ~3.5M, lowest since 2011; values +1.3%; rates above 7% until at least September. Week ahead: Toll Brothers Monday after the close (consensus $4.88 vs $4.58), FOMC decision Wed Dec 9 at 2 PM ET, CPI Thu Dec 10 (consensus 0.0% m/m, +3.7% y/y; core +0.2%, +2.9%), funding expires after Fri Dec 11. Bitcoin closed Saturday at $43,078.71 (−5.3%; low $40,832.87; 5 sessions −26.45%). LATE-LOCATED: a U.S. F-16 went down over the Strait of Hormuz Friday (pilot rescued; cause under investigation) — WTI's Friday $83.15 settle predates the pricing test, which comes Monday. AAA Saturday: U.S. regular $3.4795, Florida regular $3.4332, Florida diesel $5.3572 (−2.36¢, lowest of this run). Florida UPDATE (PBP Dec 5): Miami-Dade 7.6 months houses / 16.3 condos, Palm Beach 5.7 / 9.9, Broward 6.1 / 14.7; 42.9% of 48,509 listings cut; November houses closed at 94.3%–95.4% of original ask. Altos Dec 6 page identical to Saturday's — no new weekly move. Inputs stand: COMEX copper $5.5780/lb, SMU steel $1,405/st, Nucor $1,345; no new PVC or R-454B print. A. O. Smith up to +9.5% dated Mon Dec 7; Carrier +8% Dec 15 (trade-sourced). No construction-trade bankruptcy dated Saturday."),
 "2026-12-05": ("sharma-daily-finance-news-2026-12-05-*", "Saturday, December 5, 2026",
   "Friday, December 4 delivered two shocks: November payrolls fell −6,000 (consensus +85,000–86,000; September revised to +3,000 and October to +144,000, a combined −78,000) while unemployment fell to 4.0% (lowest since Jan 2025) on a 178,000 labor-force exit (participation 61.8%); wages +0.2% to $38.10 (+3.0% y/y). Construction +8,000 to 8,372,000 — nonresidential specialty +8,800, residential specialty −3,400 (−35,300 y/y); construction unemployment 3.2%, lowest for a November since at least 2000. The AI unwind: WSJ put OpenAI's run rate at ~$50B, ~20% under target, and Nvidia's 10-Q went late — Nvidia −7.81% to $138.81, SOX −6.40% to 9,362.48, Nasdaq −2.37% to 24,186.78, S&P 500 −1.47% to 7,297.07, Dow −0.77% to 50,760.79, Russell 2000 −0.21% to 2,772.90, VIX 21.67 (+17.39%); Oracle −9.44% to $97.52 with its 5-yr CDS at a record 384.87 bp. Yields fell on the miss: 10-year 5.021% (−5.5 bp; par 5.01%; week +8.8 bp), 2-year 4.79%, 30-year ~5.37%. FedWatch Friday prints: 87.5%–96.6% for +25 bp at the Dec 8–9 FOMC (hold 0%); January cumulative ~67.6%–67.8%. Michigan prelim December sentiment 55.7 (consensus 53.0; Nov 51.5; 1-yr inflation expectations 3.5%). MND daily 30-year fell 7 bp to 7.37% (FHA 6.97%, VA 6.99%, jumbo 7.42%); Bankrate 7.30%; Freddie Mac 7.21% stands. Builders rose (DHI $149.62 +1.7%, LEN $79.67 +1.0%, PHM $128.16 +0.9%, ITB $95.31 +0.72%). COMEX copper settled $5.5780/lb (−0.71%; week +1.11%); LME officials cash $12,106.50/t, three-month $12,175.00/t (close $12,342.50/t); lumber last $535.00, settlement not captured; SMU steel held at $1,405/st. WTI settled $83.15 (−1.43%; week +0.08%) and Brent $91.63. AAA regular eased (Florida $3.4521) while diesel fell (Florida $5.3808). Florida Altos: median list $469,999, inventory 86,905, 42% cut, median 91 DOM. South Florida months of supply: Miami-Dade 7.8 houses / 16.7 condos. Deepwater Companies (LA equipment rental) filed Subchapter V; SRS Roofing Specialist (Miami) Chapter 7 late-located (filed Dec 3). Markets closed Saturday."),
 "2026-12-04": ("sharma-daily-finance-news-2026-12-04-*", "Friday, December 4, 2026",
   "Thursday, December 3 was a wait-for-Friday session with firm data underneath: Dow 51,156.87 (−0.20%, seven-day streak ended), S&P 500 7,405.98 (+0.06%), Nasdaq 24,773.02 (+0.34%) on a semiconductor surge (SOX 10,002.29, +3.90%), Russell 2000 2,778.70 (−0.09%), VIX 18.46. The 10-year held above 5% a third straight day at 5.075% unchanged (par 5.08%). Initial claims fell to 181,000 (w/e Nov 28) — lowest since May 1969 (consensus 195,000); continuing claims rose to 1.730M. ISM Services beat at 55.8 (consensus 54.5) with new orders 61.9, the highest since Dec 2021; employment 48.9, prices 68.5. Challenger November cuts 75,321 (+71% m/m; AI 20,992). FedWatch Dec 3 prints: 89.6%–91.5% for +25 bp at the Dec 8–9 FOMC. Freddie Mac held the 30-year at 7.21% (15-year 6.50%); MND daily eased to 7.44%; Bankrate 7.28%. Builders steadied (DHI $147.19 −0.37%, LEN $79.06 −0.56%, PHM $127.08 +0.07%, ITB $94.63 +0.05%). COMEX copper settled $5.6180/lb (+0.52%); LME officials cash $12,276.50/t, three-month $12,322.00/t (close $12,471.50/t); lumber last $533.00, settlement not captured; SMU steel held at $1,405/st. WTI settled $84.36 (−3.02%) and Brent $92.94 as the Hormuz rally reversed. AAA regular rose a second day (Florida $3.4536) while diesel fell (Florida $5.3981). Florida Altos: median list $469,900, inventory 87,128, 43% cut. UPDATED South Florida November: Miami-Dade 608 closings at $710,000 (+6.0%); Broward 691 at $650,000 (+8.3%). Carrier +8% now dated Dec 15 by a second trade source; Whirlpool +7% took effect Dec 3. No construction-trade bankruptcy dated Thursday."),
 "2026-12-03": ("sharma-daily-finance-news-2026-12-03-*", "Thursday, December 3, 2026",
   "Wednesday, December 2 rotation: Dow +0.63% to 51,257.32 (seventh straight gain) while the Nasdaq fell −0.45% to 24,689.01 and the S&P 500 eased −0.04% to 7,401.26; the 10-year held above 5% at 5.076% (+2.2 bp) for a second straight close. ADP November payrolls +76,000 (Reuters consensus 80,000; October revised down 86,000 → 67,000; construction +12,000). FedWatch December 2 prints: ~91% for +25 bp, ~9% for +50 bp at the Dec 8–9 FOMC. MND's daily 30-year rose 4 bp to 7.45%, its highest since Nov 19; Bankrate held at 7.27%; MBA applications fell 3.6% (week ending Nov 27) even as its 30-year contract rate eased to 7.28%. Builders' losses shrank on a third straight down day (DHI $147.75 −0.28%, LEN $79.64 −0.77%, PHM $127.09 −0.05%, ITB $94.58 −0.23%). COMEX copper closed $5.589/lb (+~1.5%; LME three-month official $12,330/t); lumber fell ~$10 to $529.00; SMU steel held at $1,405/st with no new assessment, buyers expecting rises into March. WTI settled $86.99 (+0.67%) and Brent $95.33 as EIA crude stocks rose +3.3M bbl. AAA regular rose for the first time in fourteen days (U.S. $3.4961; Florida +9.66¢ to $3.4020 on its weekly cycle) while diesel kept falling (Florida $5.4174). South Florida November single-family medians rose y/y in all five counties. Rick's Electrical Inc. of Lutz, Fla. filed Chapter 11 Subchapter V (M.D. Fla. 26-10989)."),
 "2026-12-02": ("sharma-daily-finance-news-2026-12-02-*", "Wednesday, December 2, 2026",
   "Tuesday, December 1 split: stocks rose (Nasdaq 24,800.05 +1.31%, S&P 500 7,404.20 +0.81%, Dow 50,935.33 +0.22%) while the 10-year Treasury jumped +12–13 bp back above 5% (~5.05%, first since Nov 20) on firm data — JOLTS openings +214,000 to 7.739M (consensus 7.45M) and ISM Manufacturing 55.4 with prices paid easing to 70.2. FedWatch's morning print: 94.1% for +25 bp at the Dec 8–9 FOMC. MND's daily 30-year jumped 10 bp to 7.41%. Builders fell a second straight day (Lennar $80.26 −2.46%, PulteGroup $127.15 −2.46%, D.R. Horton $148.16 −2.35%, ITB $94.80 −1.52%). COMEX copper bounced +0.77% to $5.5040/lb (LME 3-mo $12,310/t); SMU hot-rolled coil averaged $1,405/st, first above $1,400 since May 2022. WTI settled $86.41 (+4.87%) on Gulf shipping reports; AAA fell a thirteenth straight day (Florida diesel $5.4420). Cyber Monday final: $15.6B (+9.5%), a record; Cyber Week $48.6B. Florida sentiment flat at 69.1; SBA disaster loans opened for six Florida flood counties."),
 "2026-12-01": ("sharma-daily-finance-news-2026-12-01-*", "Tuesday, December 1, 2026",
   "November closed as the worst November since 2008 (S&P 500 −3.1% on the month, Nasdaq −3.8%, Dow −1.8%) even as Monday's AI-led session rose: Nasdaq 24,479.21 (+1.45%), S&P 500 7,344.73 (+0.65%), Dow 50,823.73 (+0.10%), VIX 21.21. Builders were sold hard against the rally (Lennar $82.27 −4.44%, D.R. Horton $151.85 −3.16%, PulteGroup $130.43 −3.02%, ITB $96.26 −2.5%). The curve flattened (2-year 4.739%, 10-year 4.930% at settlement); Chicago PMI beat at 57.4, Dallas Fed missed at 6.8; December is priced at 26.0 bp for the Dec 8–9 FOMC. MND's daily 30-year rose to 7.31%; Zillow's purchase average held at 7.18%. COMEX copper settled $5.4620/lb (−1.00%, November −15.43%); LME three-month closed near $12,094/t, its worst month since 2011; lumber fell $17 to $537.00; Nucor HRC rose a 19th straight week to $1,345/short ton. WTI settled $82.40 (November ≈ −21%); AAA fell a twelfth straight day (Florida diesel $5.4534). Cyber Monday hit $8.7B through 5 PM (+8.7%) and Adobe raised its forecast to $15.2B–$15.6B."),
 "2026-11-30": ("sharma-daily-finance-news-2026-11-30-*", "Monday, November 30, 2026",
   "A closed-market Sunday with two real outcomes: OPEC+ kept output targets unchanged through Q1 2027 and deferred 2027 production levels to June 6, 2027 after Iraq and Kazakhstan challenged the first-ever capacity audit (Iraq audited ~4.9M b/d vs its 4.431M b/d quota), and AAA fell an eleventh straight day (U.S. regular $3.5174, Florida diesel $5.4682). Friday's closes stand (Dow 50,774.94, S&P 500 7,297.49, 10-year 4.94%, MND 30-year 7.29%, COMEX copper $5.5170/lb, lumber $554.00, Brent $95.44). Futures reopened Sunday evening modestly higher (S&P 500 +0.1%, Nasdaq-100 +0.3%, Dow flat) into today — a full session and Cyber Monday (Adobe expects $15.1B). The Fed blackout runs on (Nov 28–Dec 10) with December +25 bp effectively fully priced; FactSet's jobs consensus trimmed to +85,000 for Friday, December 4. Zillow's Sunday purchase average was unchanged at 7.18%. Central Florida price cuts nearly halved to 657 (week ending Nov 28, average −3.47%, 61.19% at 60+ days). No new Sunday lending item or construction bankruptcy petition was found."),
 "2026-11-29": ("sharma-daily-finance-news-2026-11-29-*", "Sunday, November 29, 2026",
   "A closed-market Saturday with three real events: the Fed blackout began at midnight (Nov 28–Dec 10) with December +25 bp at 99.2%–100% for the Dec 8–9 FOMC and the Dec 4 jobs report (consensus ~90,000, unemployment 4.1%) as the last pre-meeting print; Black Friday online finished at a record $13.1B (+11.1% y/y), beating Adobe's $12.9B forecast, with Cyber Monday (Mon Nov 30) expected at $15.1B; and AAA fell a tenth straight day (U.S. regular $3.5305, Florida diesel $5.4727). Friday's closes stand (Dow 50,774.94, S&P 500 7,297.49, 10-year 4.94%, MND 30-year 7.29%, COMEX copper $5.5170/lb, lumber $554.00, Brent $95.44). Zillow's Saturday purchase average was 7.18% (−22 bp on the week). OPEC+ meets today, Sunday Nov 29, after the cutoff — set to hold Q1 2027 targets, with the capacity audit (Iraq ~4.9M b/d) the contested item. Miami: houses 5.4 months of supply vs condos 13.0 months. Brayman Precast heads to a Dec 16 asset sale."),
 "2026-11-28": ("sharma-daily-finance-news-2026-11-28-*", "Saturday, November 28, 2026",
   "Friday's shortened session posted the best week since April 2025: Dow 50,774.94 (+1.18%), S&P 500 7,297.49 (+1.60%), Nasdaq 24,129.50 (+2.31%), VIX 23.81 — week +5.6% / +5.5% / +6.7% — led by chips (semiconductor index +4.69%, Micron +7.34%, Anthropic +10.98% to $91.88) while Nvidia lagged at $150.49 (+0.80%). Treasuries sold off (2-year 4.69%, 10-year 4.94%, 30-year 5.33%, all +8–9 bp); no Fed official spoke on the last speaking day, December +25 bp held at 97.4%–99% for the Dec 8–9 FOMC, the blackout begins midnight Saturday, November 28, and the December 4 jobs report is the last pre-meeting print. MND's daily 30-year ticked up to 7.29%; Freddie Mac's 7.21% stands. Copper snapped back: COMEX front-month $5.5170/lb (+3.38%), LME official three-month $12,330/t after a +6.5% spike above $12,600/t; lumber $554.00; Nucor HRC +$20 to $1,330/short ton, an 18th straight weekly rise. Oil eased (Brent $95.44, WTI $83.08) ahead of Sunday's OPEC+ meeting; AAA Florida diesel fell to $5.4997. Black Friday online reached $9.7B through 6:30 PM ET (+12.8%); builders sat out the rally (DHI $156.80, LEN $86.09, PHM $134.49). Maho Construction filed Chapter 7 Friday; Jolly Heating & Air's Wednesday Subchapter V filing was reported Friday. Markets closed today, Saturday."),
 "2026-11-27": ("sharma-daily-finance-news-2026-11-27-*", "Friday, November 27, 2026",
   "A Thanksgiving edition with no U.S. session to report: NYSE, Nasdaq and the bond market were closed Thursday, November 26, no data was released, no Fed official spoke and CME published no settlements — Wednesday's closes stand (Dow 50,182.95, S&P 500 7,182.78, Nasdaq 23,585.80; 10-year 4.85%; Freddie Mac 30-year 7.21%; COMEX copper $5.3325/lb; lumber $550.00). Futures firmed (S&P 500 +0.5% to +0.7%) and the 10-year dipped to 4.80% overnight in thin trade; December +25 bp held at 97.9% (LSEG) / ~97%–98% (CME) ahead of the Dec 8–9 FOMC, with the blackout beginning midnight Saturday, November 28. Global stocks rallied (DAX +1.9% to 25,180.12, Nikkei +0.9% to 57,499.16, Hang Seng +1.2%); LME copper slipped to a fresh eight-month low of $11,650/t intraday with closes near $11,850–$11,872/t, and Wednesday's LME officials are now confirmed at cash $11,703/t / three-month $11,758/t — the lowest of 2026. Oil rose a third session (Brent ~$96.57, +2.07%, fifth straight gain; WTI no settlement) as Ras Tanura loadings were reported suspended and a Jazan refinery was struck Thursday; OPEC+ meets Sunday, November 29. AAA: U.S. regular $3.5554, diesel $5.7246; Florida regular $3.3721, diesel $5.5143. Friday's session closes early (stocks 1:00 PM ET)."),
 "2026-11-26": ("sharma-daily-finance-news-2026-11-26-*", "Thursday, November 26, 2026",
   "Wednesday's data deluge landed hot and strong at once: October core PCE rose to 3.3% y/y (three-year high, consensus 3.2%) with headline at 3.8%, Q3 GDP was revised up to +4.3%, jobless claims fell to 189,000, and December +25 bp firmed to 94.4%–98.1% — yet Treasuries rallied (10-year 4.85%, −6 bp) as stocks round-tripped: the Dow erased a 1,100-point plunge to close +0.33% at 50,182.95, the S&P 500 fell 0.25% to 7,182.78 (ninth loss in ten) and the Nasdaq fell 0.62% to 23,585.80; Nvidia fell 3.91% to $149.30 and Anthropic closed below its $83 IPO price for a second day at $82.79. New-home sales jumped 14.2% to 701,000 in October (South +36.2% to 515,000, median $391,300, −3.2% y/y) and Freddie Mac's weekly 30-year fell to 7.21%; MND's daily top-tier eased to 7.26%. COMEX copper settled −0.56% at $5.3325/lb and lumber settled at $550.00; LME copper's official settlement is UNVERIFIED (late prints near $11,790/t). Oil jumped (Brent $94.61, WTI $83.68) despite a third straight EIA crude build; AAA diesel fell to $5.764/gal (Florida $5.5414). Builders rallied (DHI $157.07 +3.2%, LEN $86.85 +2.2%, PHM $134.88 +3.6%). Markets are closed Thursday for Thanksgiving."),
 "2026-11-25": ("sharma-daily-finance-news-2026-11-25-*", "Wednesday, November 25, 2026",
   "Monday's rally unwound in tech only: Nvidia fell 5.86% to $155.38 and Anthropic closed below its $83 IPO price at $81.90, dragging the Nasdaq −1.48% to 23,733.54 and the S&P 500 −0.50% to 7,201.09, while the Dow rose 0.85% back above 50,000 to 50,018.70 on a value rotation. Treasuries sat still again (2-year 4.63%, 10-year 4.91%) and December +25 bp is priced as a near-certainty to a certainty, with January +25 bp at about 65%. Consumer confidence surged 11.4 points to 103.3 (highest since January 2025, consensus 92.5); Case-Shiller national prices rose 2.1% y/y in September (16th straight real decline) with Miami +4.6% and Tampa −0.2%; FHFA was flat m/m, +2.5% y/y in Q3. MND's daily 30-year eased to 7.32% and Zillow's purchase average to 7.14%. COMEX copper settled −4.70% at $5.3625/lb (21% below its September record) and LME three-month was −3.5% at $12,054/t in official trading; lumber was last $545.00. Oil rebounded +2.3% (Brent $91.40, WTI $82.05); AAA diesel fell to $5.798/gal (Florida $5.5609). Builders led the rotation (DHI $152.42 +3.65%, LEN $85.08 +4.0%, PHM $130.27 +3.10%); Dell posted a record $54.9B quarter with a $132.3B AI backlog after the close. Subprime lender America's Car-Mart filed Chapter 11, Dycom reserved $22.7M after a customer filing, and West Palm Beach lessor 1115 Stallion filed in S.D. Fla."),
 "2026-11-24": ("sharma-daily-finance-news-2026-11-24-*", "Tuesday, November 24, 2026",
   "A historic reversal driven by one company: Nvidia reinstated Jensen Huang as CEO 12 days after his resignation and the stock closed +31.48% at $165.05 (about +$952B in a day), snapping a seven-session losing streak — S&P 500 +4.73% to 7,237.17, Nasdaq +6.51% to 24,089.56, Dow +3.01% to 49,595.31, VIX −25.8% to 26.62 — while Treasury par yields did not move (10-year 4.92%, 2-year 4.63%) and mortgage money stayed put (MND 30-year 7.34%, Zillow purchase 7.18%). Williams (NY Fed) said inflation is 'simply too high' and 2% is '100 percent essential'; December +25 bp pricing firmed to 91.2%–95.1% with 50 bp back at 4.9%. COMEX copper bounced +2.74% to $5.6270/lb while LME three-month fell 2.33% to $12,162.50/t; lumber settled at $541.00. Oil fell to three-month lows (Brent $89.37, WTI $80.17) as Libya's Sharara restarted; AAA diesel fell an eighth day to $5.8182/gal (Florida $5.5687). IRGC's claim of three tankers hitting mines in Hormuz is UNVERIFIED. Builders rose only ~1.3% (DHI $147.24, LEN $81.90, PHM $126.35)."),
 "2026-11-23": ("sharma-daily-finance-news-2026-11-23-*", "Monday, November 23, 2026",
   "A closed-market Sunday with a live futures reopen: S&P 500 futures rose about 2% Sunday evening (Nasdaq-100 nearly +3%) after the worst week since 2020 (S&P 500 −8.6% to 6,910.39), while oil fell on the reopen — WTI about $82.84, Brent about $91.85 — pricing no Hormuz premium despite two days of tanker strikes, Bahrain reporting two injured in Saturday's facility attack, and 14+ tankers staged at Kharg with no departure confirmed. Bessent (CBS) warned the Fed 'may be making a policy mistake if they over-tighten' and Ackman called a December hike 'another mistake'; Sunday-evening pricing trimmed to 88.6% for +25 bp with 50 bp off the board. AAA diesel fell to $5.845/gal (Florida about $5.59), a seventh day under $6; Zillow's Sunday 30-year purchase average was unchanged at 7.18%. Trump revived a 10% credit-card cap with the incoming Democratic Congress; Central Florida price cuts eased to 1,148. Wednesday's PCE print is the week's test."),
 "2026-11-22": ("sharma-daily-finance-news-2026-11-22-*", "Sunday, November 22, 2026",
   "A closed-market Saturday whose one hard news event was geopolitical: two more tankers were hit near Khasab in the Strait of Hormuz (UKMTO via Reuters) — a second straight day of strikes — putting Sunday's 6:00 PM ET futures reopen at gap risk after oil's third straight weekly loss (Brent $92.57 Fri). Zillow's Saturday 30-year purchase average fell 15 bp to 7.18% (a lender-quote average, not MND); AAA diesel fell to $5.865/gal (Florida $5.605). Treasury Secretary Bessent's Friday pushback against a 50 bp December hike was widely reported Saturday, and CFTC data showed managed-money copper net longs cut to 28,692 contracts (Nov 17) from 80,000+ in September. Friday's closes stand: S&P 500 6,910.39, COMEX copper $5.4770/lb."),
 "2026-11-21": ("sharma-daily-finance-news-2026-11-21-*", "Saturday, November 21, 2026",
   "Friday's rout put stocks in correction: S&P 500 −3.70% to 6,910.39 (seventh straight loss, −8.6% on the week), Dow −1.93% to 48,147.33, Nasdaq −5.28% to 22,617.73 and negative for 2026; VIX 35.89 (+26.2%). Nvidia fell 14.01% to $125.53 on a reported SEC accounting examination and Anthropic fell 8.5% to $88.91 on day two. The daily 30-year mortgage rate fell 12 bp to 7.33% as the 10-year Treasury fell 12 bp to 4.92% — a panic bid, while December +25 bp pricing firmed to nearly 98%. COMEX copper fell to $5.4770/lb (week −9.91%), LME cash $12,230.50/t; oil rose on the day but fell a third straight week (Brent $92.57, WTI $83.98); AAA diesel $5.898/gal. Florida unemployment fell to 4.3% in October."),
 "2026-11-20": ("sharma-daily-finance-news-2026-11-20-*", "Friday, November 20, 2026",
   "Freddie Mac's weekly 30-year jumped 17 bp to 7.28%, ending four straight weekly declines, as stocks plunged a sixth straight day — S&P 500 −2.02% to 7,175.83, Dow −2.19% to 49,097.06 (first close below 50,000 since June), Nasdaq −2.25% — and Anthropic's record $81.3B IPO (closed $97.17, +17.07%) failed to stem the rout. Jobless claims edged up to 203,000 with continuing claims +70,000 to 1.763M; the Philadelphia Fed index plunged to 6.3 with prices paid at 58.2. COMEX copper steadied at $5.6335/lb (−0.62%), LME cash $12,570/t; the 10-year Treasury eased to 5.04% and oil was flat (Brent $91.98, WTI $83.21); AAA diesel $5.9298/gal."),
 "2026-11-19": ("sharma-daily-finance-news-2026-11-19-*", "Thursday, November 19, 2026",
   "October starts rose 9.9% to 1.309M but permits fell 7.4% to 1.295M — single-family permits 772,000, the lowest since January 2023 — and pending home sales hit a record-low 63.0 (South −6.3%). COMEX copper plunged 5.30% to $5.6685/lb, its lowest since April, as the October FOMC minutes showed “almost all” officials expecting further hikes and Waller called to “go 50 in December.” The daily 30-year mortgage rate eased to 7.46% and the 10-year Treasury to 5.07%; stocks split (S&P 500 −0.23% to 7,323.63, Dow −1.11%, Nasdaq +0.42%). Oil fell on a +3.4M-barrel EIA build (Brent $91.95, WTI $83.26); AAA diesel $5.96/gal. Lowe's Q3 sales were $22.76B (+9.3%) with $0.34 of its $3.10 adjusted EPS from $250M in tariff refunds."),
 "2026-11-11": ("sharma-daily-finance-news-2026-11-11-*", "Wednesday, November 11, 2026",
   "Hot October CPI (+0.4% headline, +0.3% core) killed the four-week mortgage-rate slide, put a December Fed hike — possibly 50 bp — on the table, and pushed the 10-year Treasury to ~5%. Copper stayed historically high and physically tight."),
 "2026-11-12": ("sharma-daily-finance-news-2026-11-12-*", "Thursday, November 12, 2026",
   "The hot CPI drove an in-window repricing: a December Fed hike became fully priced, the daily 30-year mortgage rate jumped 12 bp to 7.30%, and homebuilder shares fell. Copper settled modestly higher after a sharp fortnight's fall."),
 "2026-11-13": ("sharma-daily-finance-news-2026-11-13-*", "Friday, November 13, 2026",
   "A December Fed hike became a near-certainty and the daily 30-year rate rose to 7.42% while Freddie Mac's weekly average fell to 7.11%; NAR October existing-home sales hit a 16-year low at 3.75M SAAR; every major builder Sharma works with fell."),
 "2026-11-14": ("sharma-daily-finance-news-2026-11-14-*", "Saturday, November 14, 2026",
   "A rates-and-inflation day: the 30-year fixed jumped to 7.50%, October PPI rose 6.5% year-over-year, three Fed presidents spoke hawkishly, and copper fell to $6.0795/lb — a fifth straight down week."),
 "2026-11-15": ("sharma-daily-finance-news-2026-11-15-*", "Sunday, November 15, 2026",
   "A genuinely quiet weekend: copper at $6.08/lb with LME copper breaking toward $13,430/t, its lowest since July; US–China talks on a “$30 billion-for-$30 billion” tariff-cut arrangement — no agreement announced; Boston Fed President Collins backed a “steady, gradual path” of rate hikes, with a December 8–9 quarter-point hike widely expected."),
 "2026-11-16": ("sharma-daily-finance-news-2026-11-16-*", "Monday, November 16, 2026",
   "A Sunday window with three real moves: KC Fed President Schmid called inflation “uncomfortably above the 2% target, and moving in the wrong direction” with a December hike fully priced (89% for 25 bp, 11% for 50 bp); LME copper fell a third straight session to $13,264.50/t, its lowest in over four months; oil eased on a forecast 1.7M bpd Q4 surplus. Plus 1,238 Central Florida price cuts and China's confirmation of the Nov 19 Xi–Trump–Putin trilateral — no new tariff rates."),
 "2026-11-17": ("sharma-daily-finance-news-2026-11-17-*", "Tuesday, November 17, 2026",
   "Florida OIR approved the NCCI workers' comp cut (−7.4% average, effective Jan 1, 2027) on Mon Nov 16. Stocks fell a third straight day — S&P 500 −1.92% to 7,416.59, Nasdaq −2.49% and in correction — and COMEX copper settled below $6 at $5.9975/lb, its lowest since June 24. Florida Realtors October: single-family sales −10.1% YoY to 19,049, pending sales −15.7%, median $420,000 (+2.2%). Oil settled down over 3% (Brent $92.44, WTI $85.72); the daily 30-year mortgage rate was 7.51%."),
 "2026-11-18": ("sharma-daily-finance-news-2026-11-18-*", "Wednesday, November 18, 2026",
   "Builder sentiment crashed to a 14-year low — NAHB HMI 25 in November (South 27), with 46% of builders cutting prices — as stocks fell a fourth straight day (S&P 500 −1.03% to 7,340.53, its lowest close since late July) and COMEX copper slid a fourth session to $5.9760/lb. The daily 30-year mortgage rate eased to 7.48% and the 10-year Treasury to 5.10%; October retail sales rose 0.2% to $748.2B. Nvidia beat after the close (revenue $115.8B, +103%; Q4 guidance $130B) and Home Depot posted Q3 sales of $43.4B (+4.9%). Oil settled slightly higher (Brent $93.14, WTI $86.01); AAA diesel held under $6 at $5.98/gal."),
}
LEGAL = {  # date -> (weekday label, biggest-story one-liner for hub cards/lists)
 "2026-11-12": ("Thursday, November 12, 2026",
   "Biggest: the Bankruptcy Threshold Adjustment Act (signed Tue Nov 10) permanently raises the Subchapter V debt limit to $7.5M — plus a time-sensitive OSHA HazCom deadline Fri Nov 20, 2026."),
 "2026-11-13": ("Friday, November 13, 2026",
   "Biggest: SCOTUS grants review in Mullin v. RAICES on the asylum-shutdown proclamation; also the $183.5M Acima settlement (Florida a party) and the FTC suit to block the $3.5B Covetrus–MWI merger."),
 "2026-11-14": ("Saturday, November 14, 2026",
   "Biggest: the FAA nationwide ground stop (Fri Nov 13); the 11th Circuit upholds the CFPB PACE-loan rule; Johnson Controls pays $5M in an FCA cyber-compliance settlement."),
 "2026-11-15": ("Sunday, November 15, 2026",
   "Biggest story: Judge Ana Reyes's Saturday, Nov 14 TRO halting the East Potomac Park / golf-course closure and redevelopment in Washington, D.C. — the only major ruling actually issued in the core weekend window, with a same-weekend presidential promise to appeal."),
 "2026-11-16": ("Monday, November 16, 2026",
   "Biggest story: the Justice Department's Sunday, Nov 15 letter warning Sen. Elizabeth Warren to preserve records over her planned Trump investigations, citing \"significant legal consequences\" — plus the Florida Overton case reaching SCOTUS and an electrical contractor's Chapter 11 hearing today."),
 "2026-11-17": ("Tuesday, November 17, 2026",
   "Biggest story: California sues OpenAI (Mon Nov 16) over rogue AI-agent cyberattacks — the first state suit over the Hugging Face breach — plus the $38B Visa/Mastercard swipe-fee hearing, the Senate's 70–27 permitting-bill vote, and the DOL PERM overhaul proposal."),
 "2026-11-18": ("Wednesday, November 18, 2026",
   "Biggest story: Oregon sues OpenAI (Tue Nov 17) over ChatGPT child safety — AG Rayfield seeks at least $2.035 billion — plus Florida's new legislative leaders taking power and declining DeSantis's Amendment 3 special-session timeline, the St. John Fifth Circuit confirmation (52–46), and the PERM comment deadline fixed at Jan 19, 2027."),
 "2026-11-19": ("Thursday, November 19, 2026",
   "Biggest story: the Senate clears the BAAJA permitting bill's last 60-vote hurdle on Wed Nov 18 — budget waiver 70–26, Capito substitute adopted 69–27, final cloture 65–31 — with passage still pending at the cutoff; plus the Fourth Circuit's Tax Court deadline ruling, the MIT brothers' MEV acquittal (Mon Nov 16), the Eleventh Circuit's I-220A ruling (Tue Nov 17), and deadline reminders: IRS FIRE retires today, OSHA HazCom tomorrow."),
 "2026-11-20": ("Friday, November 20, 2026",
   "Biggest story: the Senate passes the BAAJA permitting bill 62–33 on Thu Nov 19 and sends it to the House; plus DOL's final independent-contractor rule (control + profit/loss test), the GSA/DHS E-Verify sweep of 1,579 federal contractors (proof due Dec 16), Florida's record 20th execution (Overton, after SCOTUS denied the stay), Judge Merryday letting Trump's $15B defamation case proceed in narrowed form, and the OSHA HazCom substances deadline today."),
 "2026-11-21": ("Saturday, November 21, 2026",
   "Biggest story: the Fifth Circuit rules 9–8 on Fri Nov 20 that the House unconstitutionally passed the 2022 $1.7T spending bill by proxy voting (Quorum Clause), upholding an injunction barring PWFA enforcement against Texas; plus a new executive order flowing congressional-request duties down to federal subcontractors, FTC + 30 states vs. Dollar General (Florida already a plaintiff), MasTec's $1.25B Murphy acquisition, the DOL contractor rule's fixed dates (publishes Nov 23, effective Jan 22, 2027), and the OSHA HazCom substances deadline passing on Nov 20."),
 "2026-11-22": ("Sunday, November 22, 2026",
   "Biggest story: a thin Saturday — a Missouri judge gives final approval on Fri Nov 20 to Bayer's $7.25B Roundup settlement (reported Sat Nov 21); plus Florida AG Uthmeier's FDUTPA suit against The Leapfrog Group over hospital safety grades, the flood emergency (EO 26-232) covering 21 counties including Brevard, Lake and Seminole through Jan 1, 2027, and a Saturday Chapter 11 filing by lender Oxygen Funding."),
 "2026-11-23": ("Monday, November 23, 2026",
   "Biggest story: a thin Sunday — the Army says it will bypass a court order and detonate 68 barrels of toxic lead azide in Iowa by Tuesday, Nov 24, invoking emergency powers after the Eighth Circuit froze its permit; plus confirmation that Friday's federal-contractor order is Executive Order 14438, a federal judge blocking Connecticut's ICE mask ban (Fri Nov 20, late-located), and three watch items landing today: the DOL contractor rule's Federal Register publication, the Supreme Court's Monday orders list, and the Tasty Chick'n lease-rejection hearing."),
 "2026-11-24": ("Tuesday, November 24, 2026",
   "Biggest story: a full Monday — the Eighth Circuit lifts its stay Monday evening and clears the Army's Iowa lead-azide detonation for Wednesday morning, Nov 25, hours after the President ordered a pause; plus the DOL independent-contractor rule published in the Federal Register (91 FR 75646, effective Fri Jan 22, 2027), no Supreme Court orders list on Monday, the Eleventh Circuit's first published opinions since Nov 19, and Florida AG Uthmeier's Orlando slaughterhouse arrests."),
 "2026-11-25": ("Wednesday, November 25, 2026",
   "Biggest story: the Iowa detonation happened \u2014 at about 9:00 AM CST on Wed Nov 25 the Army detonated 68 barrels of degraded lead azide at the Iowa Army Ammunition Plant, reported a complete success with zero airborne lead detected in early EPA readings; plus a federal judge blocking the second birthright-citizenship executive order (Nathan v. Trump), FTC v. SHEIN ($100 million), and America's Car-Mart's Chapter 11 filing."),
 "2026-11-26": ("Thursday, November 26, 2026",
   "Biggest story: a thin Thanksgiving window \u2014 a federal judge blocks the FCC's early review of ABC's eight station licences as likely First Amendment retaliation ('This is not a close case,' Wed Nov 25); plus the same judge declining to extend the ban on the $20M administration ad campaign (DNC v. Trump), FEMA's major disaster declaration for the Florida flooding (Tue Nov 24, late-located), corroboration of the AG's DraftKings intervention, and the 42-state fight over Character.AI's bankruptcy data sale (auction Dec 1)."),
 "2026-11-27": ("Friday, November 27, 2026",
   "Biggest story: the thinnest window of the run \u2014 no ruling dated Thanksgiving Day itself was confirmed; the AP wire confirms the Second Circuit's Mon Nov 23 ruling reviving the bid to move the New York hush-money case to federal court (yesterday's UNVERIFIED item, at its true date); plus Florida's Sixth DCA sending a failed $2.775M custom-home dispute to arbitration and wiping out a $126,624.63 judgment (Zimmerman v. Diez-Arguelles, Wed Nov 25), the Florida Supreme Court's disbarment in The Florida Bar v. Whitco (Wed Nov 25, opinion now available), the First DCA throwing out the fraud findings in a $34.7M tobacco verdict, and Virginia's Ginevan felon-in-possession ruling."),
 "2026-11-28": ("Saturday, November 28, 2026",
   "Biggest story: another thin Thanksgiving-week window \u2014 no Florida ruling dated Fri Nov 27 was confirmed; a Philadelphia jury's $264M verdict against Home Depot's roofing supplier SRS Distribution over a roofer's fatal fall (Mon Nov 23, reported in full Nov 24\u201327); plus the Eleventh Circuit's Figg debarment-by-affiliation ruling and Florida's A.C. culpable-negligence decision (both Wed Nov 25), the ACLU 'Investigation 18' unsealing (Fri Nov 27), the Topgolf overtime-arbitration ruling, and Norse Atlantic's bankruptcy filing (Fri Nov 27)."),
 "2026-11-29": ("Sunday, November 29, 2026",
   "Biggest story: the thinnest Saturday of the run \u2014 only one item dated Sat Nov 28 itself was confirmed (a small California Chapter 11); the government takes the construction-site ICE-raids fight to the Eleventh Circuit in Garcia Venegas v. Homan (notice Wed Nov 19, announced Mon Nov 23); plus FCC Chair Carr's vow to 'continue' against ABC (Fri Nov 27), Florida's Loving v. Gusar Chapter 727 insurance-proceeds ruling (Wed Nov 25), and DOJ's Pines Care asthma-trial fraud convictions (announced Mon Nov 23)."),
 "2026-11-30": ("Monday, November 30, 2026",
   "Biggest story: a thin Sunday \u2014 the only Florida item dated Sun Nov 29 itself confirmed is a Subchapter V Chapter 11 filing by West Palm Beach architectural and engineering firm Radise International, LC (S.D. Fla., Case No. 26-25798); plus Montana's warrantless-arrest injunction and Florida's Fourth DCA settlement-authority ruling in Eutsey (both Wed Nov 25), and two Supreme Court rulings from May 26, 2026 recirculated Sunday night as new."),
 "2026-12-01": ("Tuesday, December 1, 2026",
   "Biggest story: a federal judge stays Fort Hood shooter Nidal Hasan's Dec 3 firing-squad execution on Mon Nov 30 and DOJ appeals the same evening; plus both scheduled Supreme Court arguments (Crowther, Wassily), Florida's Sixth DCA quashing bail in Caruso, the $147.5M WWE/TKO settlement approval, Getty Images objections filed on the Nov 30 deadline, and the Character.AI data-sale auction today, Dec 1."),
 "2026-12-02": ("Wednesday, December 2, 2026",
   "Biggest story: Congress completes passage of the BAAJA permitting overhaul — the House concurs 249–176 on Tue Dec 1 and sends it to the President; plus Florida's record 21st execution of 2026 (Gonzalez, pronounced dead 11:13 PM after the Supreme Court declined to intervene), the divided Jouppi excessive-fines argument over a $95,000 plane seized over a passenger's beer, two Dec 1 immigration rulings against the administration (Nemer; Franklin County courthouse arrests), the Fed's final FedNow intermediary rule, and the Character.AI auction day passing with no winner notice filed (sale hearing now Dec 7–8)."),
 "2026-12-03": ("Thursday, December 3, 2026",
   "Biggest story: the Tenth Circuit vacates the Hasan stay on Wed Dec 2 and Hasan files an emergency Supreme Court application the same night, with the Army moving the firing-squad execution to Sat Dec 5; plus the Supreme Court's Khaya/Grant AR-15 argument (five justices skeptical of the bans), Florida AG Uthmeier's FDUTPA suit against six medical-marijuana groups, Character.AI's announced $24.7M sale to Smirks and Pangs with minors' data carved out, the Bolton ERISA-exhaustion resolution, and three Florida First DCA rulings including the workers' comp 120-day clock."),
 "2026-12-04": ("Friday, December 4, 2026",
   "Biggest story: the President signs BAAJA into law on Thu Dec 3 (H.R. 2347) at the Interior Department — the permitting overhaul tracked since November is now law; plus the Hasan emergency application still pending with the government's response filed Dec 3 (execution Sat Dec 5), the NCPC's preliminary approval of the East Potomac golf-course redevelopment, the $13.75M AMPAM Parks Mechanical ESOP settlement approval, a Duval County injunction restoring University Christian to the football semifinals, and the Dec 2 Epstein estate $35M settlement approval (late-located)."),
 "2026-12-05": ("Saturday, December 5, 2026",
   "Biggest story: the Supreme Court denies Hasan's emergency stay on Fri Dec 4 — the firing-squad execution stands for today, Sat Dec 5, 1:00 PM CT; plus the Abrams criminal-appeal grant, the Kennedy Center injunction dissolved, the refugee-detention policy vacated, the Section 232 solar price floors taking effect Dec 4, Florida's Smith affirmance and Missy's Law / small-claims rules opinions (Dec 3, confirmed), and Character.AI's sale hearing moved to Dec 14–15."),
 "2026-12-06": ("Sunday, December 6, 2026",
   "Biggest story: the Army executes Nidal Hasan by firing squad on Sat Dec 5 — pronounced dead 1:17 PM CT at Fort Hood after Judge Mattivi, the Tenth Circuit and the Supreme Court (for the second time in two days) denied his last requests that morning; plus the Lemmon arch injunction located (Chutkan, issued Dec 3; DOJ appeal Dec 4), the John Wayne renaming executive order (signed Fri Dec 4, late-located), Florida's Diaz fees-for-fees and Cohen true-up rulings (Dec 2, widen), and the SEC/DOJ fraud actions (Freedom Holding; Galata FCA settlement; Manning bid-rigging plea)."),
 "2026-12-07": ("Monday, December 7, 2026",
   "Biggest story: DOJ defends routing TikTok's $300M settlement payment to the President's D.C. projects fund on Sun Dec 6; plus AG Blanche's Sunday statements that DOJ has no evidence Nvidia or Jensen Huang committed a crime, the confirmed expiry of the Isaias emergency and DBPR contractor relief on Sat Dec 5 (registered-contractor territory relief ended, permit carve-out preserved), the CFTC event-contracts rule confirmed from the CFTC's Dec 4 release with Judge Shelby's Dec 4 TRO denial, and FDACS's Dec 4 hemp stop-sale notice for Dec 11."),
 "2026-12-08": ("Tuesday, December 8, 2026",
   "Biggest story: DOJ unseals a $730M ACA enrollment-fraud indictment (31 charged, Florida nexus) on Mon Dec 7; plus SCOTUS denying both GEO Group petitions so the $23.2M detainee minimum-wage judgment stands, the IPEC v. Ferguson standing argument, the Uncle Nearest indictment and SEC case, the Clase verdict, and EO 26-260 extending the Isaias emergency to Feb 2, 2027 with the DBPR question flagged open."),
 "2026-12-09": ("Wednesday, December 9, 2026",
   "Biggest story: the Ninth Circuit rules Tue Dec 8 that DHS had no power to cancel the Venezuelan TPS extension \u2014 the termination falls with it and the stay lapses Dec 15; plus the RNC v. Mi Familia Vota citizenship argument, the $2.5B Megaspeed/Nvidia indictment, DOJ's Washington suit and Nashville contracting finding, the $11M Thatcher plea with a DeLand count, the DOL 401(k) safe-harbour rule, and the SEC's cross-border sweep."),
 "2026-12-10": ("Thursday, December 10, 2026",
   "Biggest story: the Supreme Court rules 9\u20130 Wed Dec 9 in Salazar v. Paramount that any subscriber to any service from a video provider is a VPPA \u2018consumer\u2019 \u2014 plus the DHS v. D.V.D. deportation argument, Operation Fugazi (35 arrests in Osceola), the $249M Miss America verdict, SBA's first race-neutral 8(a) approval, and IRS Notice 2026-72 on employer meals."),
 "2026-12-11": ("Friday, December 11, 2026",
   "Biggest story: the Supreme Court denies a stay Thu Dec 10 and Florida executes Willie Seth Crain Jr., 80, at 6:12 PM \u2014 the record 22nd Florida execution of 2026; plus the National Compact to Defeat Violent Crime executive order, two Florida Supreme Court orders (bar accreditation; 24 new judgeships citing AI), the DOL prevailing-wage final rule, and the federal hemp limits taking effect Dec 11."),
 "2026-12-12": ("Saturday, December 12, 2026",
   "Biggest story: Justice Kagan issues an administrative stay Fri Dec 11 in Mullin v. National TPS Alliance, No. 26A841, pausing the ruling that would have restored Venezuelan TPS on Dec 15 \u2014 nothing changes Dec 15, response due noon ET Fri Dec 18; plus the HUD mixed-status rule blocked, NSPM-19, the Eleventh Circuit's Pons-Puig EB-1A ruling, Florida's juvenile speedy-trial amendments, the DOL prevailing-wage rule published at 91 FR 82032, and the IRS Voluntary Disclosure Program revamp."),
 "2026-12-13": ("Sunday, December 13, 2026",
   "Biggest story: a thin Saturday \u2014 the President signs H.R. 1520 into law Sat Dec 12, averting a shutdown and funding most of the government through Mar 19, 2027; plus Judge Reyes's East Potomac preliminary injunction ordering the Park Service to operate the course, the D.C. Circuit's Kelly ruling (Fri Dec 11) confirming yesterday's unverified item, the EEOC reporting-rescission rule published at 91 FR 81958, and the H-2B supplemental-cap rule at 91 FR 82100."),
 "2026-12-14": ("Monday, December 14, 2026",
   "Biggest story: a thin Sunday \u2014 UPDATE: Judge Reyes orders East Potomac reopened by Thu Jan 15, 2027, with a joint operating plan due Wed Dec 23, 2026 (details reported Sun Dec 13); plus the Tsarnaev juror-bias ruling and the Ninth Circuit's Nexstar/Tegna hold-separate affirmance (both Fri Dec 11), AG Uthmeier's PortMiami examination, the Mimms bid-steering sentence, and a Chapter 11 filing dated Dec 13."),
 "2026-12-15": ("Tuesday, December 15, 2026",
   "Biggest story: the Supreme Court's Mon Dec 14 orders list denies review of the Texas and Louisiana Ten Commandments classroom laws \u2014 the Fifth Circuit rulings stand, with no grants and no merits opinion; plus the Comey dismissal, the FEMA grant-conditions vacatur, the Kalshi ruling and the 24-state CFTC suit, Florida EO 26-262 (G20 emergency), AG Uthmeier's Meta/Muse subpoena, Florida DOR corporate-tax relief to May 18, 2027, and the Character.AI sale hearing opening with no ruling."),
 "2026-12-16": ("Wednesday, December 16, 2026",
   "Biggest story: Brightspeed files Chapter 11 on Tue Dec 15 \u2014 the Apollo-backed fiber builder (S.D. Tex., No. 26-90841) entered with $2.5B in DIP financing committed and won approval for the first $600M draw the same day; plus Minnesota's murder charge against a Border Patrol agent in the Pretti killing, the Supreme Court's 26A458 emergency denial, the House's 212\u2013216 NDAA rule rejection, Florida EO 26-263 and the Cabinet's 287(g) repayment warning, the FTC's $100M FleetCor fuel-card order, and Caesarstone's silica Chapter 11."),
 "2026-12-17": ("Thursday, December 17, 2026",
   "Biggest story: Optimum Communications enters a prepackaged Chapter 11 on Wed Dec 16 \u2014 the RSA, backed by holders of more than two-thirds of CSC Holdings' ~$22B of funded debt, cuts total funded debt from ~$25.3B to ~$7.4B (a $17.9B reduction) with confirmation expected in late January 2027; plus the FTC's record $1 billion COPPA settlement with Google, the Supreme Court's vacatur of the Alabama congressional-map rulings and its grant of United States v. Carroll, the House's split night (FISA extension passes, NDAA fails, ROTOR Act to the President), four states' suit against the major AI developers, the Character.AI sale approval, Miami-Dade's veto of the MIA no-bid jet-terminal deal, and DHS's termination of TPS for Sudan."),
}

def fin_report(date):
    pat = FIN[date][0]
    p = sorted(NOTES.glob(pat + "/report.md"))[0]
    return p.read_text(encoding="utf-8", errors="replace")

# ---- finance archive pages + latest ----
for date, (pat, label, one) in FIN.items():
    body = (f'<p class="crumb"><a href="../index.html">Finance Briefing</a> · '
            f'<a href="index.html">Archive</a></p><article>{render_article(fin_report(date), date, "../../")}</article>')
    (DOCS / "finance" / "archive" / f"{date}.html").write_text(
        shell("../../", f"Finance Briefing — {label}", body, active="finance"), encoding="utf-8")

latest = "2026-12-17"
body = (f'<p class="crumb"><span class="kicker">Finance Briefing · Latest Edition</span></p>'
        f'<article>{render_article(fin_report(latest), latest, "../")}</article>')
(DOCS / "finance" / "index.html").write_text(
    shell("../", f"Finance Briefing — {FIN[latest][1]}", body, active="finance"), encoding="utf-8")

def thumb_html(date, prefix):
    entry = IMAGES.get(date, {}).get("lead")
    if not entry or not (IMG / entry[0]).exists():
        return ""
    return f'<img class="thumb" src="{prefix}img/{entry[0]}" alt="" loading="lazy">'

items = "\n".join(
    f'<li>{thumb_html(d, "../../")}<span class="d">{FIN[d][1]}</span><br>'
    f'<a href="{d}.html">Finance Briefing — {d}</a><p>{FIN[d][2]}</p></li>'
    for d in sorted(FIN, reverse=True))
body = f'<span class="kicker">Finance</span><h2 class="sec" style="margin-top:8px">Finance Briefing — Back Issues</h2><ul class="arch">{items}</ul>'
(DOCS / "finance" / "archive" / "index.html").write_text(
    shell("../../", "Finance Briefing Archive", body, active="finance"), encoding="utf-8")

# ---------- TECH: construction / engineering / tech news ----------
# Parallel structure to FIN. The Product Spotlight refreshes every
# WEEKDAY (per Sanjay): fresh picks Mon–Fri, weekends carry Friday's.
# Display labels therefore say "Spotlight" even where a report draft
# said "product of the day".
TECH = {  # date -> (report glob, weekday label, archive one-liner)
 "2026-11-15": ("sharma-tech-news-2026-11-15-*", "Sunday, November 15, 2026",
   "Construction input costs jumped 13.3% year-over-year — copper wire & cable up 25.5% — while contractors' selling prices rose only 5.5%. Inaugural Product Spotlight: Leviton Lever Edge USB outlets (electrical) and Bosch YORK YD heat pumps (HVAC)."),
 "2026-11-16": ("sharma-tech-news-2026-11-16-*", "Monday, November 16, 2026",
   "Update: after the Brooklyn collapse, cracks at a Chinatown senior complex spark a call to halt jail construction next door; in Florida, GL Homes turns two Palm Beach County golf courses into housing under the new Infill Redevelopment Act. Product Spotlight (new today): Soneil Spark Mobile BESS (electrical) and Rinnai REHPW heat pump water heaters (HVAC)."),
 "2026-11-17": ("sharma-tech-news-2026-11-17-*", "Tuesday, November 17, 2026",
   "Florida existing single-family sales fell 10.1% in October to 19,049 with new pending sales down 15.7% (Florida Realtors, Nov 16); Caterpillar makes collision warning and mitigation standard on most new machines in 2027. Product Spotlight (new today): CMP Products Fortra cable glands (electrical) and Carrier Smart Thermostat with InteliSense (HVAC)."),
 "2026-11-18": ("sharma-tech-news-2026-11-18-*", "Wednesday, November 18, 2026",
   "Builder confidence fell four points to 25 in November — the lowest since April 2012 (NAHB, Nov 17) — with 46% of builders cutting prices; in Florida, Lee County awarded a $47.1M Alico Road contract. Product Spotlight (new today): GE Vernova HYpact-145g SF6-free switchgear (electrical) and Carrier ClimaVision 3-MyStat Pro Pack (HVAC)."),
 "2026-11-19": ("sharma-tech-news-2026-11-19-*", "Thursday, November 19, 2026",
   "October starts rose 9.9% to 1.309M but permits fell 7.4% to 1.295M — single-family permits down 8.7% to 772,000, the lowest since January 2023 (Census/HUD, Nov 18); Suffolk completed Gilead's research center on a four-tool contech stack, and WWE proposed a $100M Performance Center in downtown Orlando. Product Spotlight (new today): Enphase IQ Bidirectional EV Charger (electrical) and Bosch GoTemp Home + GoTemp Pro Remote Support (HVAC)."),
 "2026-11-20": ("sharma-tech-news-2026-11-20-*", "Friday, November 20, 2026",
   "Both tubes of the $16B Hudson Tunnel are now under construction (second TBM launched, GDC Nov 18); NYC orders the Flatbush-collapse-damaged 1323 Flatbush demolished, and EarthCam launches a 50+ app marketplace. In Florida, SECO Energy builds three Central Florida facilities with DPR and a jury convicts two men in an $8.9M VA contract fraud. Product Spotlight (new today): Resideo First Alert CX6T AI Camera + Resideo One (electrical) and Viessmann Vitocal 300-G intelligent energy (HVAC)."),
 "2026-11-21": ("sharma-tech-news-2026-11-21-*", "Saturday, November 21, 2026",
   "October construction starts rebounded 22.8% to $1.63T but excluding manufacturing they fell 1.1% (Dodge, Nov 20); the Senate passed the BAAJA permitting overhaul 62-33, and Coral Gables-based MasTec agreed to buy mechanical contractor Murphy for about $1.25B. In Florida, Fort Meade's 4.4M sq. ft. data center goes back for a fresh city vote and World Electric Supply leases 274,040 sq. ft. in Lakeland. Product Spotlight (carried from Friday): Resideo First Alert CX6T AI Camera + Resideo One (electrical) and Viessmann Vitocal 300-G intelligent energy (HVAC)."),
 "2026-11-22": ("sharma-tech-news-2026-11-22-*", "Sunday, November 22, 2026",
   "Ohio approved 2,150 MW of behind-the-meter gas plants built only for data centers (OPSB, Nov 19), and RMI research finds winter grid headroom could carry heat pumps into about 109 million homes. In Florida, Tampa's $1.528B Airside D moves toward MEP fit-out, Sarasota's 20-story 1000 Boulevard of the Arts is underway with Moss, and a 55-story Miami Edgewater tower won final approval. Product Spotlight (carried from Friday): Resideo First Alert CX6T AI Camera + Resideo One (electrical) and Viessmann Vitocal 300-G intelligent energy (HVAC)."),
 "2026-11-23": ("sharma-tech-news-2026-11-23-*", "Monday, November 23, 2026",
   "A Nov 20 executive order requires federal contractors and subcontractors to notify the White House of congressional inquiries, with termination or debarment among the penalties (ENR, Nov 22); ACHR News reports HVAC acquisition multiples have fallen from their 2021–2023 highs. In Florida, a 25-story Live Local Act tower is planned in West Palm Beach and Gateway Jax opened the 205-unit Vandeveer in Jacksonville. Product Spotlight (new today): Voltage Energy Microgrid System + LBD/CBX (electrical) and Moovair Mistral heat pump line via VAD (HVAC)."),
 "2026-11-24": ("sharma-tech-news-2026-11-24-*", "Tuesday, November 24, 2026",
   "Data center cancellations in Q3 more than doubled — 16 projects stopped, about $64 billion in planned investment, 11 of them stopped by local governments (Relae via Construction Dive, Nov 23); OSHA proposed $1.59M in penalties after a crane load contacted a 34.5-kV line, and heat pump adoption in new homes climbed to about 48% (Ekotrope via ACHR News). In Florida, Florida Polytechnic's 601-bed Lakeland residence hall was approved and a $150M permit was issued for Miami's 42-story 1775 Biscayne. Product Spotlight (new today): Briggs & Stratton SimpliPHI 16 battery (electrical) and ECO2 Systems Sanco 40kW heat pump (HVAC)."),
 "2026-11-25": ("sharma-tech-news-2026-11-25-*", "Wednesday, November 25, 2026",
   "Gilbane broke ground on the $74.5M Empire AI supercomputing center at the University at Buffalo — exempt from New York's data center moratorium, with its computing heat reused to warm the campus; a GC executive names the four contract provisions he will never sign, and ACHR News profiles Vayu's group-buy model for filling contractors' slow seasons. In Florida, $96M in financing for the 404-unit Lutea at Mainstreet in Coconut Creek, a $345M loan for Brickell's 42-story, 1,008-unit tower, and ground broken on The Palm office building in Palm Beach Gardens. Product Spotlight (new today): ABB Intelleqt smart motor (electrical) and Differ Power D Series 9-in-1 heat pump (HVAC)."),
 "2026-11-26": ("sharma-tech-news-2026-11-26-*", "Thursday, November 26, 2026",
   "Texas authorized VoltaGrid's gas plant for Vantage's $25B Frontier AI campus to expand from 709 MW to 2,582 MW — 620 engines in 10 power blocks (ENR, Nov 25); ACHR News adds the contractor case for the Senate-passed BAAJA permitting bill as it heads to an uncertain House, and Bring Back the Trades expands to four Skills Expos in 2027. In Florida, glass installation advances on Miami's 748,975 sq. ft. Administration Building at Miami Freedom Park and the $73M construction loan on North Miami Beach's Nexo Residences is fully repaid. Product Spotlight (new today): EVE Energy AIDC energy storage portfolio (electrical) and Afore R290 heat pump series (HVAC)."),
 "2026-11-27": ("sharma-tech-news-2026-11-27-*", "Friday, November 27, 2026",
   "Thanksgiving Day edition: NYC retains LERA for the independent forensic probe of the Brooklyn Flatbush collapse — what was actually installed vs. what the plans showed (ENR, Nov 26); Skanska books an additional $275M award for a 48 MW Georgia data center, and ACHR News breaks down KnowHow's 737-review analysis of why homeowners fault HVAC contractors. In Florida, Spoke Aventura (363 units, Live Local) is planned for 2028, MGM is selected as GC for the $90M SQUARE Hallandale, and 2200 Brickell receives its final certificate of occupancy. Product Spotlight (new today): Innomotics GEN C generator (electrical) and A. O. Smith CAE Series tankless instant water heater (HVAC)."),
 "2026-11-28": ("sharma-tech-news-2026-11-28-*", "Saturday, November 28, 2026",
   "Day-after-Thanksgiving edition: Miami approves the $2B Midtown Park master plan (924 units, 1.2M sq. ft.; Florida YIMBY, Nov 27); Schneider Electric launches the 720 kW EVlink Pro DC charger and Boost Pro storage in Hong Kong, and the ACCA Contractor of the Future study puts top HVAC contractors at 21% net against a 7% average. In Florida, a $51.2M loan closes for the Terraces of Hialeah expansion and the $26M Naples Pier rebuild passes midway-pavilion framing. Product Spotlight (carried from Friday): Innomotics GEN C generator (electrical) and A. O. Smith CAE Series tankless instant water heater (HVAC)."),
 "2026-11-29": ("sharma-tech-news-2026-11-29-*", "Sunday, November 29, 2026",
   "Thanksgiving-weekend Sunday edition: Tecumseh will build its AL and Axion R290/A2L compressors at a new 30,000 sq. m. Hangzhou plant (ACHR News, Nov 28); EIA proposes Form EIA-872, the first data center energy survey covering every facility at 1 MW or more (Federal Register, Nov 27), and Google's Farciennes data center is paused after work continued on a revoked permit. SeaTac pauses airport permits for six months across 31 projects, and the Army offers nine bases for power-plus-data-center leases. In Florida, FDOT's Sarasota-Manatee RoadWatch sets the Nov 29-Dec 5 week and Jacksonville's YIGBY church-land housing ordinance sits in committee. Product Spotlight (carried from Friday): Innomotics GEN C generator (electrical) and A. O. Smith CAE Series tankless instant water heater (HVAC)."),
 "2026-11-30": ("sharma-tech-news-2026-11-30-*", "Monday, November 30, 2026",
   "Thanksgiving-weekend Monday edition: Google confirms it has halted construction at its Farciennes, Belgium data center (AFP, Nov 29), and a Virginia judge freezes Google's $3B Botetourt County data center over an open-government violation (ruling Nov 23, reported Nov 29). The Karachi under-construction collapse toll rises to 16 (AP, Nov 29), and GS Group breaks ground on South Korea's 1.2 GW Donghae AI campus. In Florida, Serenity Gardens tops out in Miami Gardens and ANF Group will break ground on The Lutea at Mainstreet in Coconut Creek in December. Product Spotlight (new today): Schneider Electric EVlink Pro DC 720 + Boost Pro (electrical) and Elco Aerotop Evo P heat pumps (HVAC)."),
 "2026-12-01": ("sharma-tech-news-2026-12-01-*", "Tuesday, December 1, 2026",
   "Dubai awards nearly $15.4B in new contracts on the $35B Al Maktoum airport expansion, including two 132/11-kV substations (ENR, Nov 30); Stantec wins a 10-year, $75M San Diego dam contract inside a program put at up to $3B, and Turner completes the $462M Adams Neurosciences Center. ABB will acquire EC fan maker Ziehl-Abegg for $2.65B, and 19 cold-formed steel standards enter the 2027 IBC. In Florida, Tampa clears 330 apartments in Ybor City and construction is under way on Place Louverture in Miami. Product Spotlight (new today): Hoymiles HoyUltra 522A C&I storage (electrical) and Sinko Heat Pump Air Conditioner II A (HVAC)."),
 "2026-12-02": ("sharma-tech-news-2026-12-02-*", "Wednesday, December 2, 2026",
   "UPDATE: the House passes the BAAJA permitting overhaul 249-176, sending it to the White House (ENR, Dec 1); October construction spending rose 1% on data centers (up at least 8% for a fifth straight month, a 210% annualized rate) while manufacturing fell to its lowest since December 2022 (Construction Dive, Dec 1). UPDATE: NYC's post-collapse sweep reaches 41 stop-work orders at 36 sites with 147 violations. Cheniere awards Bechtel a $4.69B EPC for the Sabine Pass LNG expansion. In Florida, Glass House Boca Raton tops out, Spoke Aventura closes a $140M loan (update) and Brooks Rehabilitation spends $68M near Jacksonville. Product Spotlight (new today): Sol-Ark Limitless 100K hybrid inverter (electrical) and Lanair LS Pro waste oil heaters (HVAC)."),
 "2026-12-03": ("sharma-tech-news-2026-12-03-*", "Thursday, December 3, 2026",
   "December HVAC price increases land: ICP up to 7.5% Dec 14, A. O. Smith 9.5% Dec 7, most others 3-8% from Dec 1 (ACHR News, Dec 2); ENR on subcontractor prequalification fees (Compass up to $7,500/yr, Textura 0.22%); construction turnover sped up in October (259,000 openings) and 62% of firms report shadow AI use (Construction Dive, Dec 2). In Florida, PALMA Miami Beach secures a $60M loan (KAST), Gasworx Tampa office completes (Moss), Waldorf Astoria Sarasota demolition begins. Product Spotlight (new today): ABB Grande+/Premier+/Ultima+ emergency lighting (electrical) and MRCOOL Inverter PTAC heat pump (HVAC)."),
 "2026-12-04": ("sharma-tech-news-2026-12-04-*", "Friday, December 4, 2026",
   "Turner opens the $745M Concourse E at Dulles (14 gates, 435,000 sq. ft.; Construction Dive, Dec 3); 52 of 55 local data center measures passed in the midterms favoured limits, with Florida among states making owners carry power costs; Arup-SYSTRA JV takes the $95M final-design contract for Baltimore's $4B Key Bridge replacement (ENR, Dec 3); a salt-based Blue Frontier AC cut a Georgia Waffle House's cooling energy 40% (ACHR News, Dec 3). In Florida, civil work starts on Integra's 120-unit Boca Raton townhomes and Coastal Construction moves into 2600 Biscayne. Product Spotlight (new today): Samsung SDI SBB 2.0 LFP energy storage (electrical) and Excel Dryer XLERATORsync enhanced version (HVAC)."),
 "2026-12-05": ("sharma-tech-news-2026-12-05-*", "Saturday, December 5, 2026",
   "UPDATE: Trump signs the BAAJA permitting act into law (Dec 3) — data centers must pay for their own generation and transmission, FERC has 90 days to revise pricing; New York's Construction Reporting Pay Act takes effect Dec 8 (cancelled shifts pay two to four hours; ENR, Dec 4); Skanska signs a $72M Sutter Health lab contract and Core & Main agrees a $2.05B Harrington acquisition (Dec 3-4). In Florida, Rio Marine Village (342 homes, 131-slip marina, Straticon GC) is under way in Jensen Beach and OAG closes on the Lake Worth West land. Product Spotlight (carried from Friday): Samsung SDI SBB 2.0 LFP energy storage (electrical) and Excel Dryer XLERATORsync enhanced version (HVAC)."),
 "2026-12-06": ("sharma-tech-news-2026-12-06-*", "Sunday, December 6, 2026",
   "Data centers pay about 4x what homebuilders pay for land on average, and 10x to 20x for powered land with electrical supply secured (Acres.com via Fast Company, Dec 5); AECOM Hunt delivers the first phase of JFK's $4.2B Terminal 6 and TerraFirma raises $290M for robotic construction crews (Construction Dive, Dec 4); Cochise County staff recommend approving SpaceX's $50B, 6 GW Colossus 3 under conditions ahead of a Dec 9 vote. In Florida, David Weekley plans 85 townhomes in Maitland (Orange County) for a summer 2027 start, The Sound Apartments (358 units) opens in West Palm Beach and Feldman closes a $48M Fort Lauderdale refinancing. Product Spotlight (carried from Friday): Samsung SDI SBB 2.0 LFP energy storage (electrical) and Excel Dryer XLERATORsync enhanced version (HVAC)."),
 "2026-12-07": ("sharma-tech-news-2026-12-07-*", "Monday, December 7, 2026",
   "Four federal construction awards total nearly $116M, led by Christman's $89.8M MEP-heavy renovation of the Armed Forces Retirement Home's Sheridan Building (ENR, Dec 6); Jacobs wins design and construction support at Sacramento's EchoWater biosolids facility (Construction Dive, Dec 4); UPDATE: A. O. Smith's 9.5% water heater increase takes effect today. In Florida, WM raises steel on its $88M Tampa Bay recycling facility, and Related Group and IMC Equity propose 339 apartments in North Miami (Florida YIMBY, Dec 6). Product Spotlight (new today): Eaton PowerWave 2 800 A Aluminum busway (electrical) and HTP EliteMAX commercial condensing boiler / water heater (HVAC)."),
 "2026-12-08": ("sharma-tech-news-2026-12-08-*", "Tuesday, December 8, 2026",
   "ENR's Building for AI series: data center rack drops climb from 30 A 'legacy' to 60-125 A designs, with NVIDIA's 800-volt DC architecture moving conversion to the perimeter (ENR, Dec 7); TSMC breaks ground on the fifth phase of its $265B Phoenix complex, at more than 40,000 construction jobs (Construction Dive, Dec 7); data centers took $104B of the $123B rise in commercial starts as construction cost inflation runs 7.3%. In Florida, Shore Club Private Collection tops out in Miami Beach (Florida YIMBY, Dec 7). Product Spotlight (new today): Trystar 17.5mm relay series, five series (electrical) and WeatherMaker by Carrier (HVAC)."),
 "2026-12-09": ("sharma-tech-news-2026-12-09-*", "Wednesday, December 9, 2026",
   "Hensel Phelps tops out Tampa International's $1.5B Airside D (Construction Dive, Dec 8); the Dodge Momentum Index jumps 6.8% to 273.0 on healthcare, education and government planning; TKO and WWE announce a nearly 100,000 sq. ft. Performance Center in downtown Orlando and a $16.5M OUC Lake Highland Substation permit is recorded in Orlando; Washington State extends the HVAC GFCI exception into 2028 (ACCA, Dec 8). Product Spotlight (new today): Siemens LOGO! 9 programmable logic modules (electrical) and Webstone Carbon Steel Press by NIBCO (HVAC)."),
 "2026-12-10": ("sharma-tech-news-2026-12-10-*", "Thursday, December 10, 2026",
   "The Fed raises its benchmark rate 25 bp to 4.00%-4.25% and AGC warns input prices are up 13.3% against bid prices up 5.5% (Construction Dive, Dec 9); Nscale ramps down its Monarch data center campus over financing (Reuters, Dec 9); Orlando seeks bids for the $28.7M Corrine Drive redesign, and Florida YIMBY confirms the $1B W Pompano Beach groundbreaking. Product Spotlight (new today): Flexfire LEDs ColorBright RGB Valor LED strip light (electrical) and Trane IntelliPak rooftops with factory-installed Trane Cloud connectivity (HVAC)."),
 "2026-12-11": ("sharma-tech-news-2026-12-11-*", "Friday, December 11, 2026",
   "An electrical flash fire in a basement meter room injures workers at the former Pfizer HQ conversion in Manhattan (ENR, Dec 10); construction input prices climb 11.9% year over year, the fastest pace in four years, with wire and cable up 23.0% and switchgear up 12.4% (Cushman & Wakefield, Dec 10); data center builders shift from projects to production (ENR, Dec 10). In Florida, Winter Park approves a synagogue, daycare and five townhomes, and two 31-story towers are proposed in St. Petersburg. Product Spotlight (new today): Enphase Energy IQ Solid-State Transformer (electrical) and Rheem Torin commercial heat pump water heater (HVAC)."),
 "2026-12-12": ("sharma-tech-news-2026-12-12-*", "Saturday, December 12, 2026",
   "Miami-Dade approves a $790.9M OHLA design-build contract to rebuild 7,168 linear ft of PortMiami bulkhead (ENR, Dec 11); Nscale pauses its $69B Monarch data center campus in West Virginia over unclosed financing despite a $44.6B Anthropic deal (Construction Dive, Dec 11); plaintiffs push back in the HVAC price-fixing case (ACHR News, Dec 11). In Florida, construction begins on Fort Lauderdale's $220M Water District (update) and Maison d'Or breaks ground in West Palm Beach. Product Spotlight (carried from Friday): Enphase Energy IQ Solid-State Transformer (electrical) and Rheem Torin commercial heat pump water heater (HVAC)."),
 "2026-12-13": ("sharma-tech-news-2026-12-13-*", "Sunday, December 13, 2026",
   "Trump signs the stopgap funding bill (H.R. 1520) with full-year military construction money of $28.6B, up 45% for 290+ projects (AP, Dec 12); ACHR News weighs booming behind-the-meter gas for data centers against building gas restrictions now before the Supreme Court, and retells the refrigerant transition ahead of the 2029 allowance cliff (ACHR News, Dec 12). In Florida, the Epic Universe Dark Universe coaster prepares to go vertical in Orlando and Orlando moves the Corrine Drive bid opening to Dec 16; UF's $1.45B stadium renovation is approved (update). Product Spotlight (carried from Friday): Enphase Energy IQ Solid-State Transformer (electrical) and Rheem Torin commercial heat pump water heater (HVAC)."),
 "2026-12-14": ("sharma-tech-news-2026-12-14-*", "Monday, December 14, 2026",
   "AdventHealth to build a 120-bed hospital plus an 80,000 sq. ft. medical office building in Winter Haven, Polk County (announced Dec 11, reported Dec 12-13); CoreWeave plans a 192.5 MW AI data center campus in Indiantown, Florida (announced Dec 10, reported Dec 13); the 9th Edition Florida Building Code takes effect Dec 31, 2026; and the first Starship Super Heavy booster for a Florida launch arrives at Kennedy Space Center. Product Spotlight (new today): Klein Tools Speed Wind Multi-Groove Fiberglass Fish Tape, 100-ft (electrical) and STULZ CyberAir 3 Pro DX precision cooling (HVAC)."),
 "2026-12-15": ("sharma-tech-news-2026-12-15-*", "Tuesday, December 15, 2026",
   "UPDATE: Hillsborough College trustees unanimously approve the Rays stadium ground lease (Dec 14) for the $2.36B stadium; MCO board approves a net $934.6M capital increase including at least 7 new Airside 2 gates (Orange County, in territory); power groups press DOE to avoid blanket restrictions on foreign grid parts ahead of the Dec 24 rule; Kiewit proceeds on Broadwing Energy, the first U.S. utility-scale gas plant with carbon capture; and Applied Digital lines up $1.49B for the Meta-leased Delta Forge 1 campus. Product Spotlight (new today): Enphase IQ System Controller 4 (electrical) and Bosch SCS Light 14.3 Air Conditioner (HVAC)."),
 "2026-12-16": ("sharma-tech-news-2026-12-16-*", "Wednesday, December 16, 2026",
   "UPDATE: OUC board unanimously approves the Stanton dual-fuel energy plan (Orange County, in territory), dropping the 2027 coal exit; WWE breaks ground on its roughly $100M Performance Center in downtown Orlando (Orange County, in territory); deep transportation cuts stay in the stopgap through March 19, 2027; materials prices fall 1.5% in November but stay up 9.4% on the year with copper wire and cable up 24.7%; and Oracle completes the Abilene Stargate campus ahead of schedule. Product Spotlight (new today): SolarEdge Nexis (electrical) and Thermal Master THOR 004 – Leak Master (HVAC)."),
 "2026-12-17": ("sharma-tech-news-2026-12-17-*", "Thursday, December 17, 2026",
   "Sphere Entertainment and Universal announce intent to develop an 18,000-seat Sphere venue at Universal Orlando (Orange County, in territory); UPDATE: Jacobs is selected for MCO's Airside 2 wing expansion adding 8 gates; ABC backlog rises to 8.6 months while confidence slips; HVAC technician shortage could reach 89,000 by 2030; and Georgia orders large-load customers to cover more of their fuel costs. Product Spotlight (new today): Eaton NeoCore medium-voltage solid-state transformer (electrical) and Ecoforest ecoGEO+ 4-25 PRO ground-source heat pump (HVAC)."),
}
TECH_IMAGES = {  # photos pulled from the articles the report cites
 "2026-12-17": {
  "lead": ("tech-2026-12-17-lead.jpg", "Rendering of the proposed Lake Eola Gateway entrance in downtown Orlando",
    "Rendering of the proposed Lake Eola Gateway entrance in downtown Orlando — city staff recommend the Appearance Review Board approve demolishing the six-story City Centre building (built 1925) at 205 E. Central Blvd to build the new park entrance (Orlando Shine, Dec 16).",
    "Rendering: City of Orlando via Orlando Shine"),
  "inline": ("tech-2026-12-17-inline.jpg", "The Link at Boca exterior in Boca Raton",
    "The Link at Boca exterior — the 8-story mixed-use project at 680 West Yamato Road, next to the Boca Raton Tri-Rail station, has topped out with 340 apartments, more than 20,000 sq. ft. of retail and a 650-space garage (Florida YIMBY, Dec 16).",
    "Photo: 13th Floor Investments via Florida YIMBY"),
 },
 "2026-12-16": {
  "lead": ("tech-2026-12-16-lead.jpg", "The two coal-fired units at the Stanton Energy Center in east Orlando",
    "The two coal-fired units at the Stanton Energy Center in east Orlando — the OUC board on Dec 15 unanimously approved a new energy plan converting both units to run on coal or natural gas, with no deadline for ending coal use (Central Florida Public Media, Dec 15).",
    "Photo: Central Florida Public Media"),
  "inline": ("tech-2026-12-16-inline.jpg", "Glazing installation above the podium at 1428 Brickell in Miami",
    "Glazing installation above the podium at 1428 Brickell — the 70-story, 861-ft tower has reached its 36th floor, its halfway point, with glass spanning about 14-15 floors above the podium (Florida YIMBY, Dec 15).",
    "Photo: Ytech via Florida YIMBY"),
 },
 "2026-12-15": {
  "lead": ("tech-2026-12-15-lead.webp", "The final beam of Broward Health's new medical office building raised into place in Fort Lauderdale",
    "The final beam of Broward Health's new medical office building is raised into place in Fort Lauderdale — Robins & Morton topped out the $130.8M, 188,000 sq. ft. building with 129 exam rooms, plus a 7-story, 700-space garage (Construction Dive, Dec 14).",
    "Photo courtesy of Broward Health via Construction Dive"),
  "inline": ("tech-2026-12-15-inline.jpg", "Riverfront Plaza along Independent Drive in Jacksonville, looking east",
    "Riverfront Plaza along Independent Drive looking east — Gateway Jax and KETTLER will develop a $250M, roughly 20-story hotel and residences tower on the former Jacksonville Landing site, construction expected to begin in 2028 (Florida YIMBY, Dec 14).",
    "Rendering: Gateway Jax via Florida YIMBY"),
 },
 "2026-12-14": {
  "lead": ("tech-2026-12-14-lead.jpg", "Rendering of the AdventHealth Winter Haven hospital campus",
    "Rendering of the AdventHealth Winter Haven hospital campus in Polk County — a 120-bed full-service hospital plus a four-storey, 80,000 sq. ft. medical office building, construction starting early 2027 and completing 2029 (Business Observer, Dec 12).",
    "Rendering: AdventHealth via Business Observer"),
  "inline": ("tech-2026-12-14-inline.jpg", "ATMA Miami and the proposed north tower at 1001 and 1111 Brickell Bay Drive, viewed from Biscayne Bay",
    "ATMA Miami at left and the proposed north tower at right, viewed from Biscayne Bay — plans filed for two supertalls of about 1,049 ft at 1001 and 1111 Brickell Bay Drive, Miami, designed by SHoP Architects (Florida YIMBY, Dec 13).",
    "Rendering: SHoP Architects via Florida YIMBY"),
 },
 "2026-12-13": {
  "lead": ("tech-2026-12-13-lead.jpg", "The U.S. Senate floor during the vote on H.R. 1520, showing the 82-14 tally",
    "The U.S. Senate votes 82-14 on H.R. 1520, the continuing appropriations act — President Trump signed the stopgap on Dec 12, with full-year military construction funding of $28.6 billion, up 45%, for more than 290 projects (AP via WVLT, Dec 12).",
    "Photo: U.S. Senate via The TW Star"),
  "inline": ("tech-2026-12-13-inline.jpg", "Aerial view of the Dark Universe indoor roller coaster construction site at Universal Epic Universe, Orlando",
    "Aerial view of the Dark Universe coaster site at Universal Epic Universe in Orlando — a mobile crane is staged to assemble the first of two tower cranes, and banks of electrical conduit are installed in the excavation behind Monsters Unchained (WDW News Today, Dec 12).",
    "Photo: bioreconstruct via WDW News Today"),
 },
 "2026-12-12": {
  "lead": ("tech-2026-12-12-lead.webp", "PortMiami berths",
    "PortMiami — Miami-Dade commissioners have unanimously approved a $790.9 million design-build agreement with OHLA USA to rebuild 7,168 linear ft of 50-year-old bulkhead at Berths 1–6, with a $739.5 million guaranteed maximum price and marine work starting March 2027 (ENR, Dec 11).",
    "Photo courtesy PortMiami via ENR"),
  "inline": ("tech-2026-12-12-inline.jpg", "Maison d'Or, east face, at 3773 South Flagler Drive in West Palm Beach",
    "Maison d'Or, east face — Kolter Urban and Perko Development Partners have broken ground on the 19-story, 39-residence tower at 3773 South Flagler Drive, West Palm Beach, with residences from about 3,000 to more than 10,000 sq. ft. and prices starting at $5.7 million (Florida YIMBY, Dec 11).",
    "Rendering: Kolter Urban via Florida YIMBY"),
 },
 "2026-12-11": {
  "lead": ("tech-2026-12-11-lead.webp", "FDNY ladder truck and emergency vehicles line East 42nd Street during the response to the fire at the former Pfizer headquarters",
    "FDNY responds to the Dec. 10 electrical flash fire in the basement meter room at the former Pfizer headquarters in Midtown Manhattan — two workers were hospitalized with smoke inhalation at the office-to-residential conversion where two load-bearing columns buckled in July (ENR, Dec 10).",
    "Photo courtesy FDNY/X via ENR"),
  "inline": ("tech-2026-12-11-inline.jpeg", "The concrete diagrid under construction at 1401 Brickell by Santander in Miami",
    "The concrete diagrid under construction at 1401 Brickell by Santander — vertical construction is advancing on the 50-story, approximately 765-foot office tower, with Coastal Construction as general contractor and delivery targeted in 2029 (Florida YIMBY, Dec 10).",
    "Photo: Luis Ramirez via Florida YIMBY"),
 },
 "2026-12-10": {
  "lead": ("tech-2026-12-10-lead.webp", "The Federal Reserve Building in Washington, D.C.",
    "The Federal Reserve Building in Washington, D.C. — the Fed on Dec 9 raised its benchmark rate 25 bp to 4.00%-4.25%; AGC told Construction Dive nonresidential input prices rose 13.3% year over year in October against bid prices up only 5.5% (Construction Dive, Dec 9).",
    "Photo: Win McNamee via Getty Images via Construction Dive"),
  "inline": ("tech-2026-12-10-inline.jpeg", "Pedestrian view of W Pompano Beach Hotel & Residences from A1A",
    "Pedestrian view of W Pompano Beach Hotel & Residences from A1A — Related Group and BH Group have broken ground on the $1 billion, 24-story oceanfront development with 77 residences and 296 condo-hotel suites, completion expected in 2029 (Florida YIMBY, Dec 9).",
    "Photo: Florida YIMBY"),
 },
 "2026-12-09": {
  "lead": ("tech-2026-12-09-lead.webp", "The final beam rises at the Airside D topping out ceremony at Tampa International Airport",
    "The final beam rises at the Airside D topping out ceremony at Tampa International Airport — Hensel Phelps has topped out the $1.5 billion, about 600,000 sq. ft. terminal, the airport's first new airside in two decades and its largest, opening in 2029 (Construction Dive, Dec 8).",
    "Photo: Tampa International Airport via Construction Dive"),
  "inline": ("tech-2026-12-09-inline.webp", "Hyatt Regency Orlando, the 1,641-key hotel connected to the Orange County Convention Center",
    "Hyatt Regency Orlando — the 1,641-key International Drive hotel connected to the Orange County Convention Center is getting a $72 million renovation, including a 75-by-15 ft LED screen at the Terrace Pool and refreshes of all rooms and 144 suites (Construction Dive, Dec 8).",
    "Photo: JLL via Construction Dive"),
 },
 "2026-12-08": {
  "lead": ("tech-2026-12-08-lead.jpg", "Comparison of conventional 415-volt AC and proposed 800-volt DC data center power distribution",
    "Comparison of conventional 415-volt AC and proposed 800-volt DC data center power distribution — ENR's Building for AI series reports rack drops climbing from 30 A, now called legacy, to 60 A, 100 A and 125 A designs, with NVIDIA's 800-volt DC architecture moving AC-to-DC conversion to the building perimeter from 2027 (ENR, Dec 7).",
    "Graphic: ENR using ChatGPT Enterprise, based on NVIDIA technical documentation, via ENR"),
  "inline": ("tech-2026-12-08-inline.jpeg", "Exterior rendering of Shore Club Private Collection in Miami Beach",
    "Exterior rendering of Shore Club Private Collection at 1901 Collins Avenue in Miami Beach — the 20-story, 49-residence oceanfront tower has topped out, with completion expected in 2028 (Florida YIMBY, Dec 7).",
    "Rendering: The Boundary via Florida YIMBY"),
 },
 "2026-12-07": {
  "lead": ("tech-2026-12-07-lead.jpg", "Aerial view of the Armed Forces Retirement Home campus in Washington, D.C.",
    "Aerial view of the Armed Forces Retirement Home campus in Washington, D.C. — The Christman Co. has won an $89.8 million GSA contract to renovate the 387,350-square-foot Sheridan Building, including mechanical, electrical, plumbing and fire protection upgrades, with options that could take the value to $179.8 million (ENR, Dec 6).",
    "Photo: Duane Lempke Photography via ENR"),
  "inline": ("tech-2026-12-07-inline.png", "Aerial view of the proposed development site at 12350 Biscayne Boulevard in North Miami, outlined in yellow",
    "Aerial view of the proposed development site in North Miami — Related Group and IMC Equity Group have submitted plans for a 12-story mixed-use project with 339 apartments, 27,000 square feet of retail and 628 parking spaces on part of the former Johnson & Wales University campus (Florida YIMBY, Dec 6).",
    "Photo: Florida YIMBY"),
 },
 "2026-12-06": {
  "lead": ("tech-2026-12-06-lead.png", "Rendering of The Towns at Trelago in Maitland, Florida",
    "Rendering of The Towns at Trelago in Maitland — David Weekley Homes plans 85 townhomes in 20 buildings at 601 Trelago Way on a 7.67-acre site bought for $8.9 million, with construction slated to start in summer 2027 (Florida YIMBY, Dec 5).",
    "Photo: David Weekley Homes via Florida YIMBY"),
  "inline": ("tech-2026-12-06-inline.jpg", "The Sound Apartments in West Palm Beach, Florida",
    "The Sound Apartments at 8111 South Dixie Highway in West Palm Beach has opened — an eight-story, 358-apartment mixed-use development including 90 workforce housing units, built by Verdex Construction for Woodfield Development and Flagler Realty & Development (Florida YIMBY, Dec 5).",
    "Photo: Woodfield Development via Florida YIMBY"),
 },
 "2026-12-05": {
  "lead": ("tech-2026-12-05-lead.webp", "Jacobs CEO Bob Pragada at the River Bend data center groundbreaking in Louisiana",
    "Jacobs CEO Bob Pragada (far right) at the Oct 5, 2026 groundbreaking for River Bend, Hut 8's data center campus in Saint Francisville, Louisiana — Jacobs has appointed former APTIM chair and CEO Mark Fallon as president and COO effective Dec 1, against a $28.65 billion backlog, up 24% (Construction Dive, Dec 4).",
    "Photo: Kathleen Flynn via Getty Images via Construction Dive"),
  "inline": ("tech-2026-12-05-inline.jpg", "Waterfront rendering of Rio Marine Village in Jensen Beach, Florida",
    "Waterfront rendering of Rio Marine Village on the St. Lucie River in Jensen Beach — construction is under way on 342 homes across 30 acres with a 131-slip marina, with Straticon as general contractor and first-phase completion expected in Q4 2028 (Florida YIMBY, Dec 4).",
    "Photo: Curated Group via Florida YIMBY"),
 },
 "2026-12-04": {
  "lead": ("tech-2026-12-04-lead.webp", "Concourse E at Washington Dulles International Airport in Virginia",
    "Concourse E at Washington Dulles International Airport — Turner Construction has opened the $745 million, 14-gate, approximately 435,000-square-foot concourse, the airport's first new concourse in nearly 20 years and the first phase of its Global Gateway program (Construction Dive, Dec 3).",
    "Photo: Turner Construction via Construction Dive"),
  "inline": ("tech-2026-12-04-inline.png", "Aerial view of the 2600 NW 5th Ave build site in Boca Raton prior to groundbreaking",
    "Aerial view of the eight-acre site at 2600 NW 5th Ave, Boca Raton — civil work is under way for Integra Investments' 120-unit, three-story luxury rental townhome project, with Integra also acting as general contractor (Florida YIMBY, Dec 3).",
    "Photo: Google Earth via Florida YIMBY"),
 },
 "2026-12-03": {
  "lead": ("tech-2026-12-03-lead.jpg", "Contractor and subcontractor transaction software",
    "Contractor–subcontractor transaction software — subcontractors are pushing back on prequalification platform fees: Compass charges subs $750 a year under $2.5M revenue up to $7,500 over $100M, and Textura takes 0.22% of contract value up to $5,000 (ENR, Dec 2).",
    "Photo: ENR"),
  "inline": ("tech-2026-12-03-inline.jpg", "Aerial view of the PALMA Miami Beach Residences construction site",
    "Aerial view of PALMA Miami Beach Residences at 600 71st Street — Lefferts has secured a $60 million Bank of China construction loan for the 14-story, 121-residence project, with KAST Construction as general contractor and top-off expected Q1 2027 (Florida YIMBY, Dec 2).",
    "Photo: Florida YIMBY"),
 },
 "2026-12-02": {
  "lead": ("tech-2026-12-02-lead.jpg", "Demonstrators in Brooklyn's Flatbush neighborhood mourning the victims of the Nov 11 building collapse",
    "Demonstrators gather in Brooklyn's Flatbush neighborhood on Nov 18 to mourn the eight people killed in the Nov 11 building collapse — NYC's follow-up sweep has now issued 41 stop-work orders at 36 sites linked to the project team, with 147 violations across 167 sites examined (ENR, Dec 1).",
    "Photo: Andrea Renault / STAR MAX / IPx via ENR"),
  "inline": ("tech-2026-12-02-inline.jpg", "Glass House Boca Raton at its topping out",
    "Glass House Boca Raton — a nine-story, 28-unit condominium at 280 East Palmetto Park Road with Kaufman Lynn Construction as general contractor — has topped out, with completion expected in late 2027 (Florida YIMBY, Dec 1).",
    "Photo: Florida YIMBY"),
 },
 "2026-12-01": {
  "lead": ("tech-2026-12-01-lead.jpg", "Renderings of Concourse 2 and Concourse 3 at Al Maktoum International Airport, Dubai",
    "Renderings of Concourse 2 (left) and Concourse 3 (right) at Dubai's Al Maktoum International Airport — newly awarded contracts cover both concourses' superstructures, including long-span steel roof frameworks, facades and mechanical and electrical systems, plus two new 132/11-kV electrical substations (ENR, Nov 30).",
    "Photo: Dubai Aviation Engineering Projects (DAEP) via ENR"),
  "inline": ("tech-2026-12-01-inline.jpg", "Aerial view of the vacant apartment buildings at 1605 North Waters Court, Tampa",
    "Aerial 3D view of the 11 vacant two-story apartment buildings at 1605 North Waters Court in Ybor City, Tampa, set to be demolished for a five-story, 330-apartment project whose rezoning the City Council approved on Nov 5 (Florida YIMBY, Nov 30).",
    "Photo: Florida YIMBY"),
 },
 "2026-11-30": {
  "lead": ("tech-2026-11-30-lead.jpg", "Google data center construction halted in Belgium",
    "Google said Saturday it had halted construction of its data center in Farciennes, Belgium, after local authorities ruled the work lacked proper planning approval — the merged, water-cooled design's permit amendment was revoked in August and inspectors ordered about 300 workers off the site on Nov 26 (AFP, Nov 29).",
    "Photo: AFP via TechXplore"),
  "inline": ("tech-2026-11-30-inline.jpg", "Serenity Gardens under construction in Miami Gardens",
    "Serenity Gardens under construction in Miami Gardens — the eight-story, 153-unit affordable senior housing project has topped out, with $63 million in construction financing and completion expected in 2028 (Florida YIMBY, Nov 29).",
    "Photo: SG Holdings via Florida YIMBY"),
 },
 "2026-11-29": {
  "lead": ("tech-2026-11-29-lead.webp", "Tecumseh Products Co. facility",
    "A Tecumseh Products Co. facility — the Ann Arbor, Michigan compressor maker will build its AL and Axion commercial refrigeration compressors, designed for R290 and A2L refrigerants, at a new 30,000 sq. m. plant in Hangzhou, China, inaugurating Feb 26, 2027 (ACHR News, Nov 28).",
    "Photo: Tecumseh Products Co. via ACHR News"),
 },
 "2026-11-28": {
  "lead": ("tech-2026-11-28-lead.jpg", "Rendering of Midtown Park, Midtown Miami",
    "Rendering of Midtown Park — the $2 billion, 1.2-million sq. ft. master plan in Midtown Miami approved by the City Commission (approval announced Nov 24). Up to 924 residences, more than 120,000 sq. ft. of retail and about 60,000 sq. ft. of office space; Phase 1 is a 28-story, 280-residence tower, completion anticipated 2029.",
    "Photo: NQS Creative, courtesy of Rosso Development and Midtown Development via Florida YIMBY"),
  "inline": ("tech-2026-11-28-inline.webp", "Krohne Optisonic 6300 P clamp-on flowmeter",
    "The Krohne Optisonic 6300 P — a battery-powered ultrasonic clamp-on flowmeter that measures liquids without cutting pipe or interrupting the process, across pipe sizes from 1/2-in to 160-in, featured by ACHR News on Nov 27.",
    "Photo: Krohne Inc. via ACHR News"),
 },
 "2026-11-27": {
  "lead": ("tech-2026-11-27-lead.jpg", "Approved support-of-excavation monitoring plan drawing for 2625 Bedford Ave., Brooklyn",
    "The approved support-of-excavation monitoring plan for 2625 Bedford Ave. — vibration-monitor and optical-survey locations on adjoining structures. NYC has retained LERA Consulting Structural Engineers for the independent forensic investigation of the Nov 11 Flatbush collapse; what was actually installed and functioning remains unresolved.",
    "Photo: NYC Dept. of Buildings / LMW Engineering Group via ENR"),
  "inline": ("tech-2026-11-27-inline.jpg", "Rendering of SQUARE Hallandale, Hallandale Beach",
    "Rendering of SQUARE Hallandale — the 8-story, nearly 360,000 sq. ft., $90 million office condominium at 400 West Hallandale Beach Boulevard. MGM Construction Group has been selected as general contractor; completion is anticipated in 2028.",
    "Photo: SQUARE Hallandale via Florida YIMBY"),
 },
 "2026-11-26": {
  "lead": ("tech-2026-11-26-lead.jpg", "INNIO Jenbacher Type 6 gas engine-generator",
    "An INNIO Jenbacher Type 6 gas engine-generator of the type specified for VoltaGrid's ABI-1 plant — Texas has authorized the plant serving Vantage's $25 billion Frontier AI campus to expand from 709 MW to 2,582 MW, with 620 engines in 10 power blocks.",
    "Photo: INNIO via ENR"),
  "inline": ("tech-2026-11-26-inline.png", "City of Miami Administration Building under construction at Miami Freedom Park",
    "Aerial view of the City of Miami Administration Building under construction at Miami Freedom Park — curtain-wall glass installation has advanced around the building's curved elevations; Moss Construction is the general contractor, completion anticipated spring 2028.",
    "Photo: Adler Development via Florida YIMBY"),
 },
 "2026-11-25": {
  "lead": ("tech-2026-11-25-lead.webp", "Project stakeholders at the groundbreaking ceremony for the Empire AI supercomputing center at the University at Buffalo, November 19, 2026",
    "Project stakeholders at the Nov 19, 2026 groundbreaking for the Empire AI supercomputing center at the University at Buffalo — Gilbane is building the $74.5 million facility, which is exempt from New York's data center moratorium and will reuse its computing heat to warm campus buildings.",
    "Photo: Office of Gov. Kathy Hochul via Construction Dive"),
  "inline": ("tech-2026-11-25-inline.png", "Rendering of the 42-story tower at 250 SW 7th Street, Brickell, Miami",
    "Rendering of the 42-story, 1,008-unit tower at 250 SW 7th Street in Brickell, Miami — Namdar Group has closed a $345 million construction loan for the project.",
    "Photo: Behar Font & Partners via Florida YIMBY"),
 },
 "2026-11-24": {
  "lead": ("tech-2026-11-24-lead.webp", "People protesting AI data centers at City Hall Park, New York City, October 5, 2026",
    "People protest AI data centers at City Hall Park in New York City on Oct 5, 2026 — U.S. data center cancellations more than doubled in Q3 2026, with 16 projects stopped and 11 of them stopped directly by local governments.",
    "Photo: Michael M. Santiago via Getty Images via Construction Dive"),
  "inline": ("tech-2026-11-24-inline.jpg", "Rendering of 1775 Biscayne, a 42-story tower in Miami",
    "Rendering of 1775 Biscayne in Miami — a $150 million construction permit was issued Nov 19 for the 42-story, 544-unit tower.",
    "Photo: AIMIR CG via Florida YIMBY"),
 },
 "2026-11-23": {
  "lead": ("tech-2026-11-23-lead.webp", "Collage of White House construction, the Reflecting Pool, the Kennedy Center and a proposed arch",
    "Collage of White House construction, the Reflecting Pool and the Kennedy Center — a Nov 20 executive order requires federal contractors and subcontractors to notify the White House of congressional inquiries about their government work.",
    "Photo: ENR"),
  "inline": ("tech-2026-11-23-inline.jpg", "Rendering of the proposed 25-story tower at 215 5th Street, West Palm Beach",
    "The proposed 25-story, 91-residence tower at 215 5th Street in West Palm Beach, planned under Florida's Live Local Act.",
    "Photo: Florida YIMBY"),
 },
 "2026-11-22": {
  "lead": ("tech-2026-11-22-lead.png", "Residents at the August 17 public meeting in Millersport, Ohio, on the Vantage data center gas plant",
    "Residents at the Aug 17 public meeting in Millersport, Ohio — the state Power Siting Board on Nov 19 approved the 1,350 MW behind-the-meter gas plant for Vantage's data center campus, plus an 800 MW plant for EdgeConneX.",
    "Photo: Jake Zuckerman via Signal Ohio"),
  "inline": ("tech-2026-11-22-inline.jpg", "An exterior heat pump installation",
    "An exterior heat pump installation — RMI research estimates about 109 million U.S. homes could use heat pumps within existing winter grid headroom.",
    "Photo: Nate Adams via ACHR News"),
 },
 "2026-11-21": {
  "lead": ("tech-2026-11-21-lead.webp", "Groundbreaking ceremony for the Ohio River Tunnel project in Pittsburgh, October 22, 2026",
    "Groundbreaking for the Ohio River Tunnel project in Pittsburgh on Oct 22, 2026 — at $1.1 billion, one of October's largest groundbreakings in a month when total starts rebounded 22.8% on Tesla's $16.8 billion Texas chip plant.",
    "Photo: Lane Construction via Construction Dive"),
  "inline": ("tech-2026-11-21-inline.webp", "MasTec to acquire Murphy Corporation",
    "MasTec, headquartered in Coral Gables, Florida, has agreed to acquire St. Louis mechanical contractor Murphy Corporation for about $1.25 billion in cash, announced Nov 20, 2026.",
    "Photo: MasTec, Yuttana Studio / Adobe Stock via ACHR News"),
 },
 "2026-11-20": {
  "lead": ("tech-2026-11-20-lead.webp", "Tunnel boring machines assembling the Hudson Tunnel tubes in North Bergen, New Jersey",
    "Tunnel boring machine assembly for the Hudson Tunnel Project in North Bergen, New Jersey — the second machine has launched into the southern tube, putting both $16 billion tubes under construction.",
    "Photo: Gateway Development Commission via Construction Dive"),
  "inline": ("tech-2026-11-20-inline.webp", "Luve ribbon-cutting at its expanded Jacksonville, Texas plant",
    "Luve's ribbon-cutting at its Jacksonville, Texas plant — a roughly 215,000 sq. ft. expansion, to just over 320,000 sq. ft., mainly to build outdoor cooling products for data centers.",
    "Photo: Luve via ACHR News"),
 },
 "2026-11-19": {
  "lead": ("tech-2026-11-19-lead.webp", "Gilead Sciences' new research center in Foster City, California",
    "Gilead Sciences' new research center in Foster City, California — Suffolk completed the build leaning on OpenSpace, Dusty Robotics, Kaya AI and Alice Technologies.",
    "Photo: Suffolk Construction via Construction Dive"),
  "inline": ("tech-2026-11-19-inline.webp", "Construction crews work on the Portal North Bridge over the Hackensack River",
    "Construction crews work on the Portal North Bridge — the Skanska–Traylor Bros JV has delivered the $1.6 billion, 2.4-mile fixed span, replacing a 116-year-old swing bridge.",
    "Photo: Skanska via Construction Dive"),
 },
 "2026-11-18": {
  "lead": ("tech-2026-11-18-lead.webp", "Port Authority stakeholders at a groundbreaking ceremony at Newark Liberty International Airport",
    "Port Authority stakeholders at the Oct 7, 2025 groundbreaking at Newark Liberty International Airport — the authority's proposed $10.3 billion 2027 budget, with $4 billion in capital spending, was reported Nov 17.",
    "Photo: Port Authority of New York and New Jersey via Construction Dive"),
  "inline": ("tech-2026-11-18-inline.png", "New York City",
    "New York City — a city safety-training provider has been indicted for allegedly selling Site Safety Training and OSHA cards with no training; about 2,000 of its cards have been invalidated.",
    "Photo: NRCA"),
 },
 "2026-11-17": {
  "lead": ("tech-2026-11-17-lead.jpg", "Florida home sales, October 2026",
    "Florida single-family home sales fell 10.1% in October to 19,049, with new pending sales down 15.7% — Florida Realtors data released Nov 16.",
    "Photo: RealtyWire"),
  "inline": ("tech-2026-11-17-inline.png", "City-approved excavation plan beside 1321 Flatbush Ave, Brooklyn",
    "The city-approved excavation plan for the lot beside 1321 Flatbush Ave — engineers say the collapsed building's side was the one place no added bracing was required.",
    "Photo: Department of Buildings via Gothamist"),
 },
 "2026-11-16": {
  "lead": ("tech-2026-11-16-lead.jpg", "Apple Home Collection accessories co-developed with LG and Schneider",
    "Apple Home Collection accessories, co-developed with LG and Schneider Electric — pre-orders opened Fri Nov 13, with the first products launching in December.",
    "Photo: 9to5Mac"),
 },
 "2026-11-15": {
  "lead": ("tech-lead.webp", "Bundle of steel sections in a warehouse",
    "A bundle of steel sections — steel mill products are up 32.9% year-over-year in an input-cost surge led by copper wire & cable, up 25.5%.",
    "Photo: Image/Adobe via ENR"),
  "inline": ("tech-collapse.jpg", "FDNY at the Brooklyn collapse site, November 12, 2026",
    "FDNY crews at the Flatbush Avenue collapse site in Brooklyn, Nov 12, 2026 — eight people were killed when a building fell into an adjacent excavation.",
    "Photo: Yuki Iwamura / AP Photo via FireRescue1"),
 },
}
TECH_SPOT = {  # date -> report item no. -> photo entry (from the cited article/product page)
 "2026-12-17": {
  "2.2": ("tech-ecoforest.jpg", "Ecoforest ecoGEO+ 4-25 PRO indoor ground-source heat pump",
    "The Ecoforest ecoGEO+ 4-25 PRO — an indoor water-to-water ground-source heat pump on natural refrigerant R290 (propane): 3.9-25 kW heating, active cooling to 24.4 kW, up to 8 units in cascade for 200 kW, and domestic hot water to 75 °C without auxiliary heating. Launched Dec 16, 2026; price not published, specifications labelled preliminary by the manufacturer.",
    "Photo: Ecoforest"),
 },
 "2026-12-16": {
  "2.1": ("tech-solaredge-nexis.jpg", "SolarEdge Nexis three-phase solar-plus-storage system installed in a garage",
    "The SolarEdge Nexis — a next-generation residential solar-plus-storage system with single-phase (2.2-10 kW) and three-phase (8-20 kW) SiC inverters under one part number per phase, click-together 5 kWh LFP battery blocks scaling to 80 kWh per inverter, and full-home backup up to 20 kW. Commercially launched in the Netherlands Dec 15, 2026; price not published, no U.S. availability stated.",
    "Photo: SolarEdge via Incus Media"),
  "2.2": ("tech-thor004.jpg", "Thermal Master THOR 004 – Leak Master handheld thermal camera",
    "The Thermal Master THOR 004 – Leak Master — a handheld thermal camera for leak detection and ductwork mapping with a 3.5-inch landscape display, 320x240 X3IR resolution and a 2MP visible-light camera for dual-spectrum views. Announced Dec 14, 2026, on sale Dec 15, 2026 at a $199 launch price ($249 list).",
    "Photo: Thermal Master via PR Newswire"),
 },
 "2026-12-15": {
  "2.1": ("tech-enphase-sc4.png", "Enphase IQ System Controller 4",
    "The Enphase IQ System Controller 4 — a service-entrance-rated microgrid interconnection device (200 A, 160 A continuous) bringing whole-home backup and up to 100 A of standby-generator integration to homes where the IQ Meter Collar is not approved. First U.S. shipments announced Dec 14, 2026; the release publishes no price (Enphase's store page lists $1,619.00).",
    "Photo: Enphase Energy"),
  "2.2": ("tech-bosch-scs.png", "Bosch SCS Light 14.3 air conditioner",
    "The Bosch SCS Light 14.3 — lead unit of Bosch Home Comfort's new affordable lineup: 14.3 SEER2, 1.5 to 5 tons, R-454B, microchannel coil and a salt-spray-rated finish built for southern and coastal climates. Announced Dec 14, 2026; price not published.",
    "Photo: Bosch Home Comfort"),
 },
 "2026-12-14": {
  "2.1": ("tech-klein-fishtape.png", "Klein Tools Speed Wind Multi-Groove Fiberglass Fish Tape, 100-ft",
    "The Klein Tools Speed Wind Multi-Groove Fiberglass Fish Tape — a 100-ft grooved fiberglass fish tape whose Speed Wind case rewinds about twice as fast using a 1/4-in screwdriver or 3/4-in conduit. Reported Dec 7, 2026; price not published.",
    "Photo: Klein Tools via Electrical Industry News Week"),
  "2.2": ("tech-stulz.jpg", "STULZ CyberAir 3 Pro DX precision cooling unit",
    "The STULZ CyberAir 3 Pro DX — a perimeter precision cooling platform for data centers on R-454B (GWP 466), ahead of the EPA Jan 1, 2027 rule requiring new data center cooling refrigerants below 700 GWP, in 10 models from 17 to 115 kW. Launched Dec 11, 2026; price not published.",
    "Photo: STULZ USA via PR Newswire"),
 },
 "2026-12-13": {  # weekend edition: Friday's pair carried forward unchanged; 2.1 Enphase IQ SST runs without a photo (logo only in its release)
  "2.2": ("tech-torin.jpg", "Rheem Torin commercial heat pump water heater",
    "The Rheem Torin — a monoblock commercial central heat pump water heater on R-454B in 68K and 120K BTU sizes (about 5.7 and 10 tons), requiring 480V three-phase power, cascadable up to 16 units for nearly 2 million BTU. Launched Dec 10, 2026; price not published.",
    "Photo: Rheem via CleanTechnica / AWHI"),
 },
 "2026-12-12": {  # weekend edition: Friday's pair carried forward unchanged; 2.1 Enphase IQ SST runs without a photo (logo only in its release)
  "2.2": ("tech-torin.jpg", "Rheem Torin commercial heat pump water heater",
    "The Rheem Torin — a monoblock commercial central heat pump water heater on R-454B in 68K and 120K BTU sizes (about 5.7 and 10 tons), requiring 480V three-phase power, cascadable up to 16 units for nearly 2 million BTU. Launched Dec 10, 2026; price not published.",
    "Photo: Rheem via CleanTechnica / AWHI"),
 },
 "2026-12-11": {  # 2.1 Enphase IQ SST runs without a photo: the GlobeNewswire release carries no product photo (logo only)
  "2.2": ("tech-torin.jpg", "Rheem Torin commercial heat pump water heater",
    "The Rheem Torin — a monoblock commercial central heat pump water heater on R-454B in 68K and 120K BTU sizes (about 5.7 and 10 tons), requiring 480V three-phase power, cascadable up to 16 units for nearly 2 million BTU. Launched Dec 10, 2026; price not published.",
    "Photo: Rheem via CleanTechnica / AWHI"),
 },
 "2026-12-10": {
  "2.1": ("tech-flexfire.jpeg", "Flexfire LEDs ColorBright RGB Valor LED strip light in blue",
    "The Flexfire LEDs ColorBright RGB Valor — an IP67 diffused RGB LED strip for wet locations and exteriors, with an integrated silicone diffuser, 3-oz PCB and runs up to 16 feet in series. Launched Dec 9, 2026; price not published.",
    "Photo: Flexfire LEDs via EIN Presswire"),
  "2.2": ("tech-trane.jpg", "Trane IntelliPak rooftop unit with factory-installed connectivity",
    "Trane IntelliPak commercial rooftop units now ship with factory-installed Trane Cloud connectivity — dedicated cellular connection independent of facility IT, with an introductory period of Equipment Insights analytics. Announced Dec 9, 2026; price not published.",
    "Photo: Trane via HVAC Insider"),
 },
 "2026-12-09": {
  "2.1": ("tech-logo9.jpg", "Siemens LOGO! 9 logic modules",
    "The Siemens LOGO! 9 — Siemens' new-generation logic modules with up to 800 function blocks, support for up to 16 expansion modules, a built-in 2.4-inch color touchscreen for on-device diagnostics, and Ethernet, Modbus and MQTT connectivity. RS announced the line Dec 7, 2026; price not published.",
    "Photo: RS / Siemens via PR Newswire"),
  "2.2": ("tech-webstone.webp", "Webstone CS press fittings for hydronic applications",
    "The Webstone Carbon Steel Press fittings — carbon steel press ends for NIBCO's Webstone Pro-Connect and G-Series valves, for hydronic applications on Schedule 10 to Schedule 40 carbon steel pipe from a half inch to two inches, with no dies, threads or tape. Released Dec 8, 2026; price not published.",
    "Photo: NIBCO Inc. via ACHR News"),
 },
 "2026-12-08": {  # 2.2 WeatherMaker by Carrier runs without a photo: Carrier's release page serves no usable product photo
  "2.1": ("tech-trystar.png", "Trystar 17.5mm relay, PxE Series for three-phase monitoring and protection",
    "The Trystar 17.5mm relay portfolio — five new DIN-rail series (TE5 and TE6 timing, PxE 3-phase monitoring and protection, AE-1 alternating and VxE 1-phase voltage monitoring) in one narrow 17.5mm form factor for panel builders and OEMs. Introduced Dec 7, 2026; price not published.",
    "Photo: Trystar LLC via CCR Magazine"),
 },
 "2026-12-07": {  # 2.1 Eaton PowerWave 2 runs without a photo: Eaton's listing image is served behind an access denial for direct download
  "2.2": ("tech-elitemax.webp", "HTP EliteMAX commercial condensing boiler / water heater",
    "The HTP EliteMAX — a compact commercial condensing boiler and volume water heater from HTP and Ariston USA, in seven sizes from 400,000 to 2 million Btuh, up to 98% thermal efficiency, with a 10:1 turndown ratio, touchscreen controls, BMS readiness and Wi-Fi remote diagnostics. Introduced Dec 2, 2026; price not published.",
    "Photo: Ariston Group via ACHR News"),
 },
 "2026-12-06": {  # weekend edition: Friday's pair carried forward unchanged
  "2.1": ("tech-sbb2.jpg", "Samsung SDI SBB 2.0 (Samsung Battery Box) energy storage system",
    "The Samsung SDI SBB 2.0 — the maker's first LFP-based fully integrated energy storage system, with 273Ah prismatic LFP cells made in Indiana since October, No Thermal Propagation protection, a passed UL large-scale fire test and AI-based anomaly detection. First shipment announced Dec 3, 2026; price not published.",
    "Photo: Samsung SDI via Money Today"),
 },
 "2026-12-05": {  # weekend edition: Friday's pair carried forward unchanged
  "2.1": ("tech-sbb2.jpg", "Samsung SDI SBB 2.0 (Samsung Battery Box) energy storage system",
    "The Samsung SDI SBB 2.0 — the maker's first LFP-based fully integrated energy storage system, with 273Ah prismatic LFP cells made in Indiana since October, No Thermal Propagation protection, a passed UL large-scale fire test and AI-based anomaly detection. First shipment announced Dec 3, 2026; price not published.",
    "Photo: Samsung SDI via Money Today"),
 },
 "2026-12-04": {
  "2.1": ("tech-sbb2.jpg", "Samsung SDI SBB 2.0 (Samsung Battery Box) energy storage system",
    "The Samsung SDI SBB 2.0 — the maker's first LFP-based fully integrated energy storage system, with 273Ah prismatic LFP cells made in Indiana since October, No Thermal Propagation protection, a passed UL large-scale fire test and AI-based anomaly detection. First shipment announced Dec 3, 2026; price not published.",
    "Photo: Samsung SDI via Money Today"),
 },
 "2026-12-03": {
  "2.1": ("tech-abb.jpg", "ABB Grande+ / Premier+ / Ultima+ emergency lighting family",
    "The ABB flagship emergency lighting family (Grande+ from Lumacell, Premier+ from Emergi-Lite, Ultima+ from Ready-Lite) — enclosed architectural units with Easy-Aim lamps rotating up to 355 degrees, spacing up to 124 ft apart at 7.5 ft mounting height, and ELITECharge Pro battery management with optional predictive self-test diagnostics. Launched Dec 1, 2026 in Canada; price not published.",
    "Photo: ABB"),
  "2.2": ("tech-mrcool.jpg", "MRCOOL Inverter PTAC Heat Pump in a bedroom",
    "The MRCOOL Inverter PTAC Heat Pump — a variable-speed inverter packaged terminal unit for hotels, multifamily, dorms and senior living, exceeding federal minimum efficiency by more than 20 percent, at 31 to 46 dB(A), on R-32, with app control and backup heat. Introduced Dec 2, 2026; price not published.",
    "Photo: MRCOOL via PR Newswire"),
 },
 "2026-12-02": {
  "2.1": ("tech-solark.png", "Sol-Ark Limitless 100K commercial hybrid inverter",
    "The Sol-Ark Limitless 100K — a 100 kW commercial hybrid inverter with native 277/480V three-phase integration, up to 200 kW of DC PV input across six MPPTs, parallel operation of up to 10 units and backup transfer under 15 milliseconds. Launched Dec 1, 2026; price not published.",
    "Photo: Sol-Ark via Newswire.com"),
  "2.2": ("tech-lanair.png", "Lanair LS Pro Series waste oil heater",
    "The Lanair LS Pro Series — five waste oil heater models at 150,000, 225,000 and 300,000 BTU/hr that burn eligible used oil on site to heat shops and garages, with the LS-225D and LS-300D ductable to service bays. Announced Dec 1, 2026 (GlobeNewswire dateline); price not published.",
    "Photo: Lanair via GlobeNewswire"),
 },
 "2026-12-01": {
  "2.1": ("tech-hoyultra.jpg", "Hoymiles HoyUltra 522A C&I energy storage cabinet",
    "The Hoymiles HoyUltra 522A — a 125 kW / 522 kWh four-hour commercial storage system in a single cabinet, doubling its predecessor's capacity, with liquid-cooled LFP packs and an optional internal static transfer switch. Launched Nov 30, 2026; price not published.",
    "Photo: Hoymiles via pv magazine Australia"),
  "2.2": ("tech-sinko.png", "Sinko Heat Pump Air Conditioner II A outdoor unit and air handling unit",
    "The Sinko Heat Pump Air Conditioner II A — a commercial R32 heat pump system pairing outdoor units from 8 HP to 54 HP, combinable to 756 kW, with direct-expansion air handling units, using on average 21% less refrigerant than R410A systems. Reported by pv magazine Nov 30, 2026; on sale since Oct 1, no price or U.S. availability announced.",
    "Photo: Sinko Industries via pv magazine"),
 },
 "2026-11-30": {
  "2.1": ("tech-evlink.png", "Schneider Electric EVlink Pro DC 720 and Schneider Boost Pro launch",
    "Schneider Electric's EVlink Pro DC 720 — a DC ultra-fast charger delivering up to 720 kW, 20%-80% in about 15 minutes, for up to 12 vehicles at once — launched in Hong Kong on Nov 27, 2026 alongside the Schneider Boost Pro battery storage system, scalable from 200 kWh to 2 MWh. Price not published.",
    "Photo: Schneider Electric via Media OutReach Newswire"),
  "2.2": ("tech-aerotop.jpg", "Elco Aerotop Evo P R290 air-to-water heat pump",
    "The Elco Aerotop Evo P — a commercial air-to-water heat pump series on R290 (propane), in seven sizes from 40.1 kW to 84.4 kW, cascadeable to about 1.35 MW, with SCOP up to 4.70 and flow temperatures to 75 C. Reported by pv magazine Nov 27, 2026; no price or U.S. availability announced.",
    "Photo: Elco / Ariston Group via pv magazine"),
 },
 "2026-11-29": {  # weekend edition: Friday's pair carried forward unchanged
  "2.1": ("tech-genc.jpg", "Innomotics GEN C generator at SPS 2026",
    "The Innomotics GEN C — a compact three-phase synchronous generator with brushless excitation, designed specifically for data center power supply, with Class H stator insulation and an unlimited operating-hours design for backup and continuous duty. Introduced Nov 26, 2026 at SPS 2026 in Nuremberg; price not published.",
    "Photo: Innomotics GmbH via Media OutReach Newswire"),
  "2.2": ("tech-cae.png", "A. O. Smith CAE Series tankless instant water heater at its launch",
    "The A. O. Smith CAE Series — a tankless instant electric water heater positioned as the smallest in its class, in 3.5 kW and 5.5 kW variants, with a next-generation heat exchanger engineered for hard-water resistance. Unveiled Nov 26, 2026 in Makati for the Philippine market; no U.S. availability or pricing announced.",
    "Photo: Philippines Graphic"),
 },
 "2026-11-28": {  # weekend edition: Friday's pair carried forward unchanged
  "2.1": ("tech-genc.jpg", "Innomotics GEN C generator at SPS 2026",
    "The Innomotics GEN C — a compact three-phase synchronous generator with brushless excitation, designed specifically for data center power supply, with Class H stator insulation and an unlimited operating-hours design for backup and continuous duty. Introduced Nov 26, 2026 at SPS 2026 in Nuremberg; price not published.",
    "Photo: Innomotics GmbH via Media OutReach Newswire"),
  "2.2": ("tech-cae.png", "A. O. Smith CAE Series tankless instant water heater at its launch",
    "The A. O. Smith CAE Series — a tankless instant electric water heater positioned as the smallest in its class, in 3.5 kW and 5.5 kW variants, with a next-generation heat exchanger engineered for hard-water resistance. Unveiled Nov 26, 2026 in Makati for the Philippine market; no U.S. availability or pricing announced.",
    "Photo: Philippines Graphic"),
 },
 "2026-11-27": {
  "2.1": ("tech-genc.jpg", "Innomotics GEN C generator at SPS 2026",
    "The Innomotics GEN C — a compact three-phase synchronous generator with brushless excitation, designed specifically for data center power supply, with Class H stator insulation and an unlimited operating-hours design for backup and continuous duty. Introduced Nov 26, 2026 at SPS 2026 in Nuremberg; price not published.",
    "Photo: Innomotics GmbH via Media OutReach Newswire"),
  "2.2": ("tech-cae.png", "A. O. Smith CAE Series tankless instant water heater at its launch",
    "The A. O. Smith CAE Series — a tankless instant electric water heater positioned as the smallest in its class, in 3.5 kW and 5.5 kW variants, with a next-generation heat exchanger engineered for hard-water resistance. Unveiled Nov 26, 2026 in Makati for the Philippine market; no U.S. availability or pricing announced.",
    "Photo: Philippines Graphic"),
 },
 "2026-11-25": {
  "2.1": ("tech-intelleqt.jpg", "ABB Intelleqt smart low-voltage motor",
    "The ABB Intelleqt — described by ABB as the world's first low-voltage motor with intelligence integrated at the factory, delivering real-time operating data from its first rotation. Launched Nov 24, 2026; in customer co-creation, broader rollout planned for 2027, price not published.",
    "Photo: ABB via PR Newswire"),
  "2.2": ("tech-differ.jpg", "Differ Power D Series 9-in-1 solar-storage heat pump",
    "The Differ Power D Series — a residential air-to-water heat pump with a 6 kW hybrid inverter built in, combining heating, cooling and hot water with PV inversion, battery management and backup power. Unveiled Nov 24, 2026 for the European market; no U.S. availability or pricing announced.",
    "Photo: pv magazine"),
 },
 "2026-11-24": {
  "2.1": ("tech-simpliphi.jpg", "Briggs & Stratton SimpliPHI 16 energy storage battery",
    "The Briggs & Stratton SimpliPHI 16 — a 16 kWh LFP battery that scales to 512 kWh, with an integrated BMS, built-in Wi-Fi gateway and automatic inverter detection. Introduced Nov 20, 2026; available for pre-order, price not disclosed.",
    "Photo: Briggs & Stratton via pv magazine USA"),
  "2.2": ("tech-sanco.webp", "ECO2 Systems Sanco 40kW heat pump for commercial hot water",
    "The ECO2 Systems Sanco 40kW — a 40 kW air-to-water heat pump for commercial hot water using natural CO2 (R744) refrigerant, at a COP of 5.0. Unveiled Nov 24, 2026; approaching launch, no price or availability date specified.",
    "Photo: ECO2 Systems via pv magazine"),
 },
 "2026-11-23": {
  "2.1": ("tech-voltage.jpg", "Voltage Energy Group products",
    "Voltage Energy Group — its Microgrid System (MGS) combines solar and battery storage in a pre-wired modular skid, unveiled Nov 17, 2026 at RE+ alongside the new LBD disconnect box and CBX combiner box.",
    "Photo: Voltage Energy Group via PR Newswire"),
  "2.2": ("tech-mistral.jpg", "Moovair Mistral heat pump outdoor unit",
    "The Moovair Mistral outdoor unit — a ductless heat pump line launched in the U.S. by VAD on Nov 17, 2026, rated up to 25.8 SEER2 with heating down to -13 °F.",
    "Photo: AC Pro Site"),
 },
 "2026-11-22": {  # weekend edition: Friday's pair carried forward unchanged
  "2.2": ("tech-vitocal.jpg", "Viessmann Vitocal 300-G intelligent energy ground-source heat pump",
    "The Viessmann Vitocal 300-G intelligent energy — an indoor ground-source heat pump on R290 (propane), 6–16 kW, SCOP up to 5.5, with the One Base Intelligence control platform. Announced Nov 2, 2026; deliveries begin Nov 30, 2026.",
    "Photo: Viessmann via Cooling Post"),
 },
 "2026-11-21": {  # weekend edition: Friday's pair carried forward unchanged
  "2.2": ("tech-vitocal.jpg", "Viessmann Vitocal 300-G intelligent energy ground-source heat pump",
    "The Viessmann Vitocal 300-G intelligent energy — an indoor ground-source heat pump on R290 (propane), 6–16 kW, SCOP up to 5.5, with the One Base Intelligence control platform. Announced Nov 2, 2026; deliveries begin Nov 30, 2026.",
    "Photo: Viessmann via Cooling Post"),
 },
 "2026-11-20": {
  "2.2": ("tech-vitocal.jpg", "Viessmann Vitocal 300-G intelligent energy ground-source heat pump",
    "The Viessmann Vitocal 300-G intelligent energy — an indoor ground-source heat pump on R290 (propane), 6–16 kW, SCOP up to 5.5, with the One Base Intelligence control platform. Announced Nov 2, 2026; deliveries begin Nov 30, 2026.",
    "Photo: Viessmann via Cooling Post"),
 },
 "2026-11-19": {
  "2.2": ("tech-gotemp.webp", "Bosch GoTemp Pro app on a phone",
    "The GoTemp Pro contractor app — its new Remote Support feature lets an on-site tech share live system data by Bluetooth with remote support for troubleshooting. The GoTemp Home homeowner app launched alongside it.",
    "Photo: Bosch Home Comfort Group via ACHR News"),
 },
 "2026-11-18": {
  "2.1": ("tech-gevernova.jpg", "GE Vernova HYpact-145g compact hybrid switchgear",
    "A rendering of GE Vernova's HYpact-145g — a 145 kV, 40 kA SF6-free hybrid switchgear using g3 gas, at least 50% smaller than a conventional air-insulated substation.",
    "Photo: GE Vernova"),
  "2.2": ("tech-climavision.png", "Carrier ClimaVision MyStat v2 IAQ sensor",
    "Carrier's ClimaVision MyStat v2 IAQ sensor — part of the ClimaVision 3-MyStat Pro Pack, which packages Carrier rooftop equipment with 75F controls, cloud technology and AI for light commercial buildings.",
    "Photo: Carrier"),
 },
 "2026-11-17": {
  "2.1": ("tech-fortra.jpg", "CMP Products Fortra cable gland",
    "A CMP Fortra cable gland — the next-generation range is built for fast installation with secure, inspectable terminations.",
    "Photo: CMP Products via Electrical Times"),
 },
 "2026-11-16": {
  "2.1": ("tech-soneil.jpg", "Soneil Spark Mobile BESS trailer",
    "The Soneil Spark Mobile BESS — battery storage and controls in a towable trailer, ready to connect on site.",
    "Photo: Soneil Spark via PR Newswire"),
  "2.2": ("tech-rinnai.jpg", "Rinnai REHPW heat pump water heater",
    "A Rinnai REHPW heat pump water heater — 50/65/80-gallon models at UEF 3.75–4.0, with Wi-Fi and demand-response certification.",
    "Photo: Rinnai via Electrek"),
 },
 "2026-11-15": {
  "2.1": ("tech-leviton.webp", "Leviton Lever Edge USB outlet (ECC15-W)",
    "Leviton's Lever Edge duplex receptacle with built-in USB charging — lever termination rated up to 3.5× faster than screw terminals.",
    "Photo: Leviton"),
  "2.2": ("tech-york.jpg", "YORK YD heat pump outdoor unit",
    "A YORK YD-series heat pump — Bosch Home Comfort's new portfolio puts a fully modulating inverter compressor at every efficiency tier.",
    "Photo: YORK / Bosch Home Comfort"),
 },
}

def tech_report(date):
    pat = TECH[date][0]
    p = sorted(NOTES.glob(pat + "/report.md"))[0]
    return p.read_text(encoding="utf-8", errors="replace")

def render_spotlight(body, date, prefix):
    parts = re.split(ITEM_SPLIT, body, flags=re.S)
    items = []
    for i in range(1, len(parts), 2):
        items.append((parts[i], parts[i] + (parts[i + 1] if i + 1 < len(parts) else "")))
    out = []
    for marker, block in items:
        headline = strip_tags(marker)
        num = re.match(r"\s*(\d+\.\d+)", headline)
        entry = TECH_SPOT.get(date, {}).get(num.group(1)) if num else None
        text = strip_tags(block)
        maker = re.search(r"Maker:\s*(.*?)(?=\s*Release date:)", text)
        rel = re.search(r"Release date:\s*(.*?)(?=\s*What it is:)", text)
        cool = re.search(r"Why it's cool for Sharma:\s*(.*?)(?=\s*Price:|\s*Source:|$)", text, re.S)
        kick = ("Electrical Spotlight" if "⚡" in headline
                else "HVAC Spotlight" if "❄" in headline
                else "Product Spotlight")
        ml = ""
        if maker or rel:
            bits = []
            if maker: bits.append(f"Maker: {excerpt(maker.group(1), 90)}")
            if rel: bits.append(f"Released: {excerpt(rel.group(1), 150)}")
            ml = f'<p class="makerline">{" · ".join(bits)}</p>'
        deck = (f'<p class="deck"><b>Why it\'s cool:</b> {excerpt(cool.group(1), 340)}</p>'
                if cool else "")
        full = block.replace("PRODUCT OF THE DAY", "SPOTLIGHT")
        head2 = headline.replace("PRODUCT OF THE DAY", "SPOTLIGHT")
        rest = full[len(marker.replace("PRODUCT OF THE DAY", "SPOTLIGHT")):] \
            if full.startswith(marker.replace("PRODUCT OF THE DAY", "SPOTLIGHT")) else full
        tctx = {"section": "tech", "date": date, "date_label": TECH[date][1],
                "sec_label": "Tech Briefing", "sec_home": "tech/index.html",
                "prefix": prefix, "sec_title": "Product Spotlight"}
        path = story_page(tctx, head2, "", "", entry, rest, deck_html=(ml + deck), kind="spotlight")
        href = f'{prefix}{path}'
        photo = photo_html(entry, prefix)
        if photo:
            photo = f'<a class="photolink" href="{href}">{photo}</a>'
        out.append(
            f'<div class="spotlight"><span class="kicker">{kick}</span>'
            f'<h3 class="item-head"><a href="{href}">{head2}</a></h3>'
            f'{photo}{ml}{deck}'
            f'<a class="cont" href="{href}">Read the full story &rarr;</a></div>')
    return "\n".join(out)

def render_tech_article(md_text, date, prefix):
    md_text = re.sub(r"^-?\s*PHOTO:.*$", "", md_text, flags=re.M)
    raw = md_to_html(md_text)
    chunks = re.split(r'(<h2>.*?</h2>)', raw, flags=re.S)
    preamble = chunks[0]
    sections = []
    for i in range(1, len(chunks), 2):
        sections.append((chunks[i], chunks[i + 1] if i + 1 < len(chunks) else ""))
    imgs = TECH_IMAGES.get(date, {})
    intro_bits, glance, spotlight, generic = [], "", "", []
    for heading, body in sections:
        title = plain_heading(strip_tags(heading))
        if title.startswith("Edition No."):
            intro_bits.append(f'<p class="windowline">{title}</p>')
            if strip_tags(body):
                intro_bits.append(f'<div class="sec-intro">{body}</div>')
        elif title.startswith("Summary"):
            lis = re.findall(r"<li>(.*?)</li>", body, flags=re.S)
            lis = [re.sub(r"product of the day", "spotlight product", li, flags=re.I)
                   for li in lis]
            if lis:
                glance = glance_html(lis)
        elif "PRODUCT SPOTLIGHT" in title:
            spotlight = render_spotlight(body, date, prefix)
        elif strip_tags(body):
            generic.append((title, body))
    nav_items, rendered = [], []
    if glance:
        nav_items.append('<a href="#glance">At a Glance</a>')
    if spotlight:
        nav_items.append('<a href="#spotlight">Product Spotlight</a>')
    sec_no = 0
    for title, body in generic:
        sec_no += 1
        sid = f"sec-{sec_no}"
        nav_items.append(f'<a href="#{sid}">{title}</a>')
        block = f'<h2 id="{sid}">{title}</h2>'
        if sec_no == 1 and imgs.get("lead"):
            block += (f'<a class="photolink" href="@@FIRSTSTORY@@">'
                      f'{photo_html(imgs["lead"], prefix)}</a>')
        tctx = {"section": "tech", "date": date, "date_label": TECH[date][1],
                "sec_label": "Tech Briefing", "sec_home": "tech/index.html",
                "prefix": prefix, "sec_title": title}
        block += render_section_body(body, tctx)
        if sec_no == 1 and imgs.get("inline"):
            inl = photo_html(imgs["inline"], prefix, "small")
            paths = story_paths_for("tech", date, "item") or story_paths_for("tech", date)
            if inl and paths:
                pick = paths[1] if len(paths) > 1 else paths[0]
                inl = f'<a class="photolink" href="{prefix}{pick}">{inl}</a>'
            block += inl
        rendered.append(block)
    nav = f'<nav class="jump">{"".join(nav_items)}</nav>' if nav_items else ""
    spot = ""
    if spotlight:
        spot = ('<h2 id="spotlight">Product Spotlight</h2>'
                '<p class="sec-intro">A cool new electrical product and a cool new '
                'HVAC product every weekday — fresh picks Monday–Friday; weekends '
                'carry Friday\'s picks.</p>' + spotlight)
    out = ('<div class="secname">Construction · Engineering · Tech</div>' +
            preamble + "\n".join(intro_bits) + nav + glance + spot +
            "\n".join(rendered) +
            '<p class="totop"><a href="#top">Back to top ↑</a></p>')
    paths = story_paths_for("tech", date, "item") or story_paths_for("tech", date)
    return out.replace("@@FIRSTSTORY@@", f'{prefix}{paths[0]}' if paths else "#")

# ---- tech archive pages + latest ----
(DOCS / "tech" / "archive").mkdir(parents=True, exist_ok=True)
for date, (pat, label, one) in TECH.items():
    body = (f'<p class="crumb"><a href="../index.html">Tech Briefing</a> · '
            f'<a href="index.html">Archive</a></p><article>{render_tech_article(tech_report(date), date, "../../")}</article>')
    (DOCS / "tech" / "archive" / f"{date}.html").write_text(
        shell("../../", f"Sharma Tech — {label}", body, active="tech"), encoding="utf-8")

tlatest = sorted(TECH)[-1]
body = (f'<p class="crumb"><span class="kicker">Construction · Engineering · Tech · Latest Edition</span></p>'
        f'<article>{render_tech_article(tech_report(tlatest), tlatest, "../")}</article>')
(DOCS / "tech" / "index.html").write_text(
    shell("../", f"Sharma Tech — {TECH[tlatest][1]}", body, active="tech"), encoding="utf-8")

def tech_thumb_html(date, prefix):
    entry = TECH_IMAGES.get(date, {}).get("lead")
    if not entry or not (IMG / entry[0]).exists():
        return ""
    return f'<img class="thumb" src="{prefix}img/{entry[0]}" alt="" loading="lazy">'

titems = "\n".join(
    f'<li>{tech_thumb_html(d, "../../")}<span class="d">{TECH[d][1]}</span><br>'
    f'<a href="{d}.html">Sharma Tech — {d}</a><p>{TECH[d][2]}</p></li>'
    for d in sorted(TECH, reverse=True))
body = f'<span class="kicker">Construction · Engineering · Tech</span><h2 class="sec" style="margin-top:8px">Sharma Tech — Back Issues</h2><ul class="arch">{titems}</ul>'
(DOCS / "tech" / "archive" / "index.html").write_text(
    shell("../../", "Sharma Tech Archive", body, active="tech"), encoding="utf-8")

# ---------- PERMIT NEWS: compiled from the Lead Finder permit board ----------
# Source snapshot: permits-source.json in this repo root — a copy of the
# board's live data file (repo Sharmaelechvac/sharma-lead-finder,
# docs/data.json). Refresh = re-copy that file over permits-source.json
# and re-run this build. Nothing here is estimated: every number is
# counted from the snapshot with the board's own rules (its
# docs/index.html) — a record counts only when its builder name
# slug-matches a builder listed on the board, so records with no builder
# and do-not-contact builders' records stay hidden, exactly as on the
# board. Headline totals cross-check: stats.permits 2,832 in the file,
# minus 8 skipped DNC and 22 skipped no-builder records = 2,802 visible.
import json, collections, datetime

def _lf_clean(raw):
    if not raw:
        return ""
    s = re.sub(r"\s+", " ", str(raw))
    s = re.sub(r",?\s*d/b/a\s+", " ", s, flags=re.I)
    return s.strip()

def _lf_norm(raw):
    s = _lf_clean(raw).lower()
    s = re.sub(r"[.,'\"()]", " ", s)
    s = re.sub(r"\b(llc|l l c|inc|incorporated|corp|corporation|co|ltd|limited|company|companies|the)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def _lf_slug(raw):
    n = _lf_norm(raw) or _lf_clean(raw).lower()
    return re.sub(r"[^a-z0-9]+", "-", n).strip("-")[:80] or "unknown"

def _fmt_day(d):
    return f"{d.strftime('%B')} {d.day}, {d.year}"

def _fmt_rec_date(s):
    try:
        return _fmt_day(datetime.date.fromisoformat(str(s)[:10]))
    except Exception:
        return ihtml.escape(str(s or ""))

PERMITS = {"ok": False}
permit_card = ""
_psrc = ROOT / "permits-source.json"
if _psrc.exists():
    _pd = json.loads(_psrc.read_text(encoding="utf-8"))
    _builders = _pd.get("builders", [])
    _records = _pd.get("records", [])
    _recs = collections.defaultdict(list)
    for _r in _records:
        _recs[_lf_slug(_r.get("builder"))].append(_r)
    _vis_ids = {b["id"] for b in _builders}
    _vis = [r for r in _records if _lf_slug(r.get("builder")) in _vis_ids]
    _fetched = datetime.datetime.fromisoformat(
        _pd["fetchedAt"].replace("Z", "+00:00")).date()
    def _rdate(r):
        try:
            return datetime.date.fromisoformat(str(r.get("date"))[:10])
        except Exception:
            return None
    _vdates = [d for d in (_rdate(r) for r in _vis) if d]
    _county = {}
    for _b in _builders:
        for _c in (_b.get("counties") or []):
            _county[_c] = _county.get(_c, 0) + sum(
                1 for r in _recs.get(_b["id"], []) if r.get("county") == _c)
    _county_rows = sorted(((c, n) for c, n in _county.items() if n > 0),
                          key=lambda kv: (-kv[1], kv[0]))
    _top_builders = sorted(_builders,
                           key=lambda b: (-(b.get("permitCount") or 0), b["name"]))[:15]
    _latest = sorted(_vis, key=lambda r: str(r.get("date") or ""), reverse=True)[:25]
    PERMITS = {
        "ok": True, "fetched": _fetched, "visible": len(_vis),
        "builders_n": len(_builders), "counties_n": len(_county_rows),
        "last7": sum(1 for d in _vdates if d >= _fetched - datetime.timedelta(days=6)),
        "last30": sum(1 for d in _vdates if d >= _fetched - datetime.timedelta(days=29)),
        "county_rows": _county_rows, "top_builders": _top_builders,
        "latest": _latest,
        "top_county": _county_rows[0] if _county_rows else ("", 0),
        "top_builder": _top_builders[0] if _top_builders else {},
    }

if PERMITS["ok"]:
    P = PERMITS
    fetched_label = _fmt_day(P["fetched"])
    stats = keynums_html([
        ("Visible permits", f"{P['visible']:,}"),
        ("Builders tracked", f"{P['builders_n']:,}"),
        ("Counties with records", f"{P['counties_n']}"),
        ("Permits in the last 7 days", f"{P['last7']:,}"),
        ("Permits in the last 30 days", f"{P['last30']:,}")])
    county_rows = "\n".join(
        f'<tr><td>{ihtml.escape(c)}</td><td class="n">{n:,}</td>'
        f'<td class="n">{n / P["visible"] * 100:.1f}%</td></tr>'
        for c, n in P["county_rows"])
    builder_rows = "\n".join(
        f'<tr><td>{ihtml.escape(b["name"])}</td><td class="n">{b.get("permitCount") or 0:,}</td>'
        f'<td>{_fmt_rec_date(b.get("latestDate"))}</td>'
        f'<td class="n">{len(b.get("counties") or [])}</td></tr>'
        for b in P["top_builders"])
    latest_rows = "\n".join(
        f'<tr><td>{ihtml.escape(str(r.get("builder") or ""))}</td>'
        f'<td>{ihtml.escape(str(r.get("address") or ""))}</td>'
        f'<td>{ihtml.escape(str(r.get("county") or ""))}</td>'
        f'<td>{_fmt_rec_date(r.get("date"))}</td>'
        f'<td class="num">{ihtml.escape(str(r.get("permitNo") or ""))}</td></tr>'
        for r in P["latest"])
    _top3 = P["county_rows"][:3]
    _top3_sum = sum(n for _, n in _top3)
    _targets = {"Orange", "Osceola", "Polk", "Seminole", "Lake", "Marion",
                "Citrus", "Brevard", "Hernando", "Pasco", "Sumter"}
    _trows = [(c, n) for c, n in P["county_rows"] if c in _targets]
    _tsum = sum(n for _, n in _trows)
    _t3 = ", ".join(f"{c} ({n:,})" for c, n in _trows[:3])
    means = (
        f"The board's permits are concentrated: {_top3[0][0]}, {_top3[1][0]} and "
        f"{_top3[2][0]} together hold {_top3_sum:,} of the {P['visible']:,} visible "
        f"permits ({_top3_sum / P['visible'] * 100:.0f}%). "
        f"{ihtml.escape(str(P['top_builder'].get('name', '')))} is the most active "
        f"builder on the board with {P['top_builder'].get('permitCount') or 0:,} permits. "
        f"In Sharma's target counties, {_t3} lead; the {len(_trows)} target counties "
        f"with records hold {_tsum:,} permits between them. Builder names are shown "
        f"as the board lists them — the same company can appear under more than one "
        f"name variant.")
    pbody = f"""
<span class="kicker">Permit News</span>
<h1 class="pagehead">Permit News</h1>
<p class="windowline">Compiled from the Sharma Lead Finder board — data as of {fetched_label} · <a href="https://sharmaelechvac.github.io/sharma-lead-finder/">Open the Lead Finder board</a></p>
{stats}
<p class="sec-intro">{means}</p>
<h2 class="sec">Permits by county</h2>
<div class="tblwrap"><table class="data"><tr><th>County</th><th class="n">Permits</th><th class="n">Share</th></tr>
{county_rows}</table></div>
<h2 class="sec">Top builders by permits</h2>
<div class="tblwrap"><table class="data"><tr><th>Builder</th><th class="n">Permits</th><th>Latest permit</th><th class="n">Counties</th></tr>
{builder_rows}</table></div>
<h2 class="sec">Latest permits</h2>
<div class="tblwrap"><table class="data"><tr><th>Builder</th><th>Address</th><th>County</th><th>Date</th><th>Permit no.</th></tr>
{latest_rows}</table></div>
<p>Counting follows the board's own rules: a permit counts only when it belongs to a builder listed on the Lead Finder board. Permits with no builder named, and permits from do-not-contact builders, are left out — the board's file holds {len(_records):,} records in total, of which {P['visible']:,} are visible on this basis.</p>
<p class="totop"><a href="#top">Back to top ↑</a></p>
"""
    (DOCS / "permits").mkdir(parents=True, exist_ok=True)
    (DOCS / "permits" / "index.html").write_text(
        shell("../", "Permit News", pbody, active="permits"), encoding="utf-8")
    permit_card = f"""
<div class="techfeature nophoto"><span class="kicker">Permit News</span>
<h2 class="headline"><a href="permits/index.html">{P['visible']:,} permits from {P['builders_n']:,} builders across {P['counties_n']} counties</a></h2>
<p class="spotline">Top county: <b>{ihtml.escape(P['top_county'][0])}</b> ({P['top_county'][1]:,} permits) · Top builder: <b>{ihtml.escape(str(P['top_builder'].get('name', '')))}</b> ({P['top_builder'].get('permitCount') or 0:,} permits) · {P['last7']:,} permits in the last 7 days</p>
<p class="byline">Compiled from the Sharma Lead Finder board · Data as of {fetched_label}</p>
<a class="cont" href="permits/index.html">Read the permit news →</a></div>"""

# ---- home ----
legal_arch = "\n".join(
    f'<li><span class="d">{LEGAL[d][0]}</span><br><a href="{LEGAL_BASE}/archive/{d}.html">Legal Briefing — {d}</a><p>{LEGAL[d][1]}</p></li>'
    for d in sorted(LEGAL, reverse=True))
fin_arch = "\n".join(
    f'<li>{thumb_html(d, "")}<span class="d">{FIN[d][1]}</span><br><a href="finance/archive/{d}.html">Finance Briefing — {d}</a><p>{FIN[d][2]}</p></li>'
    for d in sorted(FIN, reverse=True))
tech_arch = "\n".join(
    f'<li>{tech_thumb_html(d, "")}<span class="d">{TECH[d][1]}</span><br><a href="tech/archive/{d}.html">Sharma Tech — {d}</a><p>{TECH[d][2]}</p></li>'
    for d in sorted(TECH, reverse=True))
tech_lead = TECH_IMAGES.get(tlatest, {}).get("lead")
home_imgs = IMAGES.get("home", {})
body = f"""
<div class="masthead"><div class="mast-name">Sharma News</div><div class="mast-tag">Legal \u00b7 Finance \u00b7 Construction, Engineering &amp; Tech \u00b7 Permits</div></div>
{glance_html(HOME_GLANCE)}
<div class="front">
<div class="story nyt-lead"><span class="kicker">Legal Briefing</span>
<a class="photolink" href="{LEGAL_BASE}/">{photo_html(home_imgs.get("legal"), "")}</a>
<h2 class="headline"><a href="{LEGAL_BASE}/">{LEGAL['2026-12-17'][1]}</a></h2>
<p class="byline">Legal Briefing — Harvey, Legal Advisor · Edition of Dec 17, 2026</p>
<a class="cont" href="{LEGAL_BASE}/">Read today's legal briefing →</a></div>
<div class="story"><span class="kicker">Finance Briefing</span>
<a class="photolink" href="finance/index.html">{photo_html(home_imgs.get("finance"), "")}</a>
<h2 class="headline"><a href="finance/index.html">{FIN['2026-12-16'][2]}</a></h2>
<p class="byline">Finance Briefing — Warren Buffett, CFO · Edition of Dec 16, 2026</p>
<a class="cont" href="finance/index.html">Read today's finance briefing →</a></div>
</div>
<div class="techfeature"><span class="kicker">Construction · Engineering · Tech</span>
<a class="photolink" href="tech/index.html">{photo_html(tech_lead, "")}</a>
<h2 class="headline"><a href="tech/index.html">Sphere venue announced for Universal Orlando, Jacobs picked for MCO Airside 2 expansion, and backlog rises as confidence slips</a></h2>
<p class="spotline">Product Spotlight — Electrical: <b>Eaton NeoCore</b> · HVAC: <b>Ecoforest ecoGEO+ 4-25 PRO</b></p>
<p class="byline">Sharma Tech · Edition of Dec 17, 2026</p>
<a class="cont" href="tech/index.html">Read today's tech briefing →</a></div>
{permit_card}
<h2 class="sec">Legal — Back Issues</h2><ul class="arch">{legal_arch}</ul>
<h2 class="sec">Finance — Back Issues</h2><ul class="arch">{fin_arch}</ul>
<h2 class="sec">Tech — Back Issues</h2><ul class="arch">{tech_arch}</ul>
"""
(DOCS / "index.html").write_text(shell("", "Home — Friday, December 4, 2026", body, active="home"), encoding="utf-8")
for _path, (_title, _sbody, _sec) in STORY_PAGES.items():
    _p = DOCS / _path
    _p.parent.mkdir(parents=True, exist_ok=True)
    _p.write_text(shell("../../", _title, _sbody, active=_sec), encoding="utf-8")
print("story pages:", len(STORY_PAGES))
print("built:", [str(p.relative_to(DOCS)) for p in sorted(DOCS.rglob('*.html'))])
