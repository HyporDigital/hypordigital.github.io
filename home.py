"""Builds undercurrent.html from undercurrent.yaml (the copy) plus undercurrent.css and undercurrent.js here.

Run:  python scripts\\build_undercurrent.py
The YAML is the source for every word on the page. A changed page moves to Legacy Versions\\<stamp>\\ first.
"""
from __future__ import annotations

import html
import json
import math
import shutil
import sys
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NAME = "undercurrent"



def e(text) -> str:
    return html.escape(str(text), quote=True)


MARK = ('<svg class="mark" viewBox="0 0 40 28" aria-hidden="true"><path d="M0 11H40" class="mark-water"/>'
        '<path d="M2 6C12 6 12 22 20 22S28 6 38 6" class="mark-flow"/></svg>')

# The made-up brand in the slides' widgets (TrailRun, 11/23/2026): its badge stands in for a logo in ad avatars,
# search-result icons, email headers and the mock store's top bar. Same 40x28 box as MARK, so the widget sizes fit.
BRAND_MARK = ('<svg class="mark bmark" viewBox="0 0 40 28" aria-hidden="true">'
              '<circle cx="20" cy="14" r="13.5" style="fill:#24533f"/><path d="M9.2 20.2 16.4 9.2l4.1 6 2.6-3.4 7.7 8.4z" style="fill:#efe8da"/><path d="M14.6 20.2l4.6-2.6-2.4-1.9 3.6-2.3" style="fill:none;stroke:#24533f;stroke-width:1.3;stroke-linecap:round;stroke-linejoin:round"/></svg>')


def cap(a, tag="figcaption") -> str:
    """The small line under a picture, only when the YAML gives it one."""
    if not a.get("note"):
        return ""
    return f"<figcaption>{e(a['note'])}</figcaption>" if tag == "figcaption" else f'<p class="art-note">{e(a["note"])}</p>'


def flag(text) -> str:
    """The one plain ember label a panel carries."""
    return f'<p class="flag">{e(text)}</p>' if text else ""


def at(h, base="") -> str:
    """A homepage anchor as a link from another page: "#talk" becomes "./#talk" there."""
    return base + h if base and h.startswith("#") else h


def nav(d, base="") -> str:
    """The top bar. On the other pages (base "./") its links point back into the homepage."""
    links = "".join(f'<a href="{e(at(h, base))}">{e(t)}</a>' for t, h in d["links"])
    cta_t, cta_h = d["cta"]
    return (f'<header class="nav"><a class="nav-brand" href="{e(at("#top", base))}" aria-label="{e(d["brand"])} home">{MARK}'
            f'<span>{e(d["brand"])}</span></a><nav aria-label="Main">{links}</nav>'
            f'<a class="nav-cta" href="{e(at(cta_h, base))}">{e(cta_t)}</a></header>')


def hero(d) -> str:
    acts = "".join(f'<a class="btn{" btn-quiet" if i else ""}" href="{e(h)}">{e(t)}</a>'
                   for i, (t, h) in enumerate(d["actions"]))
    n = d["note"]
    svc = "".join(f'<li><a href="{e(h)}">{e(t)}</a></li>' for t, h in d["services"])
    video = (f'<video src="{e(d["video"])}" poster="{e(d["image"])}" autoplay muted loop playsinline '
             f'preload="metadata" aria-hidden="true"></video>') if d.get("video") else ""
    return f'''<section class="hero" id="top"><div class="water">
<img src="{e(d["image"])}" alt="{e(d["image_alt"])}" data-drift{f' style="object-position:{e(d["image_focus"])}"' if d.get("image_focus") else ''}>{video}
<div class="hero-in">{f'<p class="eyebrow">{e(d["eyebrow"])}</p>' if d.get("eyebrow") else ''}
<h1>{e(d["h1"])}</h1>
<p class="tagline">{MARK}{e(d["tagline"])}</p>
<p class="hero-sub">{e(d["sub"])}</p>
<ul class="hero-svc">{svc}</ul>
<div class="acts">{acts}</div>
<aside class="defn"><p><b>{e(n["term"])}</b> <i>{e(n["kind"])}</i></p><p>{e(n["text"])}</p></aside>
</div></div></section>'''


def services(d) -> str:
    """What we do: seven plain rows, each linking to the part of the page that shows the work."""
    rows = "".join(f'<li class="svc" id="{e(t["id"])}"><h3>{e(t["title"])}</h3><p>{e(t["text"])}</p>'
                   f'<a href="{e(t["link"][1])}">{e(t["link"][0])}</a></li>' for t in d["tiles"])
    return f'''<section class="services" id="{e(d["id"])}">
<h2 class="sec-h">{e(d["title"])}</h2>
<ul class="svc-list">{rows}</ul>
</section>'''


def surface(d) -> str:
    groups = ""
    for g in d["groups"]:
        words = ' <span class="sep">/</span> '.join(f'<span class="w">{e(w)}</span>' for w in g["items"])
        groups += f'<div class="chan"><p class="chan-label">{e(g["label"])}</p><p class="chan-words">{words}</p></div>'
    a = d["aside"]
    return f'''<section class="surface" id="{e(d["id"])}">
<div class="surface-head"><h2 class="marker">{e(d["marker"])}</h2><p class="lead">{e(d["lead"])}</p>
<p class="tally"><b>{e(a["figure"])}</b> {e(a["text"])}</p></div>
<div class="chans">{groups}</div>
<p class="handoff">{e(d["handoff"])}</p>
</section>'''


def proofs(f) -> str:
    items = "".join(f"<li><b>{e(n)}</b><span>{e(t)}</span></li>" for n, t in f.get("proofs", []))
    return f'<ul class="proofs">{items}</ul>' if items else ""


def copy(f) -> str:
    link = f'<a class="more" href="{e(f["link"][1])}">{e(f["link"][0])}</a>' if f.get("link") else ""
    return (f'<div class="play-copy"><h3>{e(f["title"])}</h3><p>{e(f["text"])}</p>'
            f'<p class="grow">{e(f["grow"])}</p>{link}</div>')


def side(f) -> str:
    """A play's words: its copy, then its proof figures. Every play in the stage puts these on the left."""
    return copy(f) + proofs(f)


def rise(i) -> str:
    """The class and stagger number for a row that rises into place when its play comes up."""
    return f' class="rise" style="--i:{i:g}"'


def scorecard(f):
    """The audit: every grade, with the strengths and the gaps tagged differently."""
    a = f["art"]
    good, gaps = set(a.get("strengths") or []), set(a.get("gaps") or [])
    rows = ""
    for i, (area, grade) in enumerate(a["areas"]):
        tag = ""
        if grade in good:
            tag = f'<em class="tag tag-good">{e(a["strength_tag"])}</em>'
        elif grade in gaps:
            tag = f'<em class="tag tag-gap">{e(a["gap_tag"])}</em>'
        rows += f'<li{rise(i)}><span>{e(area)}</span>{tag}<b>{e(grade)}</b></li>'
    n = len(a["areas"])
    first = "".join(f"<li{rise(n + j)}>{e(x)}</li>" for j, x in enumerate(a["first"]))
    return side(f), f"""<figure class="art art-score"><div class="panel">
<header class="panel-head"><div><p class="panel-k">{e(a["heading"])}</p><p class="panel-t">{e(a["brand"])}</p></div>
<div class="overall"><span>{e(a["overall_label"])}</span><b>{e(a["overall"])}</b></div></header>
<ul class="grades">{rows}</ul>
<div class="first"><p>{e(a["first_label"])}</p><ol>{first}</ol></div>
{flag(a["annotation"])}</div>
{cap(a)}</figure>"""


def nets(f):
    rows = ""
    items = f.get("nets") or []
    last = len(items) - 1
    for i, (name, query, means) in enumerate(items):
        cut = " cut" if f.get("strike_last") and i == last else ""
        rows += (f'<li class="net rise{cut}" style="--i:{i}"><h4>{e(name)}</h4><p class="query"><span>{e(query)}</span></p>'
                 f'<p class="net-means">{e(means)}</p></li>')
    plain = " nets-plain" if f.get("pills") == "plain" else ""
    lst = f'<ul class="nets{plain}">{rows}</ul>' if rows else ""
    note = f'<p class="art-note">{e(f["note"])}</p>' if f.get("note") else ""
    return side(f), f"{lst}{note}" if lst else ""


def band(f) -> str:
    return f"""<figure class="photo"><img src="{e(f["image"])}" alt="{e(f["image_alt"])}" loading="lazy"></figure>
{copy(f)}{proofs(f)}"""


def sale(f):
    """One shopper followed from the ad click to the order, with what we built at each step."""
    a = f["trail"]
    steps = ""
    for i, (when, what, detail, ours, kind) in enumerate(a["steps"]):
        tag = f'<i>{e(ours)}</i>' if ours else ""
        amount = f'<em>{e(a["amount"])}</em>' if kind == "won" else ""
        steps += (f'<li class="rise {e(kind)}" style="--i:{i}"><time>{e(when)}</time><b>{e(what)}</b>'
                  f'<span>{e(detail)}</span>{amount}{tag}</li>')
    return side(f), f"""<div class="trail"><p class="frames-h">{e(a["label"])}</p><ol>{steps}</ol>
{flag(a["annotation"])}{cap(a, "p")}</div>"""


def checklist(a) -> str:
    """A panel of rows that all carry the same state: the store build, the connections, the brand guide."""
    state = f'<b>{e(a["state"])}</b>' if a.get("state") else ""
    sub = f'<p class="panel-k">{e(a["sub"])}</p>' if a.get("sub") else ""
    rows = "".join(f'<li{rise(i)}><span>{e(r)}</span>{state}</li>' for i, r in enumerate(a["rows"]))
    return f"""<figure class="art art-conn"><div class="panel">
<header class="panel-head"><div><p class="panel-t">{e(a["heading"])}</p>{sub}</div></header>
<ul class="rows">{rows}</ul><footer class="panel-foot"><span>{e(a["total"])}</span>{flag(a["annotation"])}</footer></div>
{cap(a)}</figure>"""


def store(f):
    """The store build: what ships with a store, beside the copy."""
    return side(f), checklist(f["art"])


def connect(f):
    return side(f), checklist(f["art"])


def prices(f):
    a = f["art"]
    rows = "".join(f'<li class="rise {e(flagged)}" style="--i:{i}"><span>{e(name)}</span><b>{e(price)}</b></li>'
                   for i, (name, price, flagged) in enumerate(a["rows"]))
    return side(f), f"""<figure class="art art-price"><div class="panel">
<header class="panel-head"><div><p class="panel-t">{e(a["heading"])}</p><p class="panel-k">{e(a["sub"])}</p></div></header>
<ul class="rows">{rows}</ul><footer class="panel-foot"><span>{e(a["total"])}</span>{flag(a["annotation"])}</footer></div>
{cap(a)}</figure>"""


def view(f) -> str:
    src = f["sources"]
    n, row = len(src), 54
    h = n * row
    mid = h / 2
    paths = "".join(f'<path d="M0 {row * i + row / 2:.0f}C120 {row * i + row / 2:.0f} 110 {mid:.0f} 210 {mid:.0f}"/>'
                    for i in range(n))
    labels = "".join(f"<li>{e(x)}</li>" for x in src)
    return f"""<h3 class="view-title">{e(f["title"])}</h3>
<div class="join"><ul>{labels}</ul>
<svg viewBox="0 0 300 {h}" preserveAspectRatio="none" aria-hidden="true">{paths}<path class="joined" d="M210 {mid:.0f}H300"/></svg>
<p class="join-out">{e(f["joined"])}</p></div>
<div class="play-copy"><p>{e(f["text"])}</p><p class="grow">{e(f["grow"])}</p></div>{proofs(f)}"""


def feed(f) -> str:
    return f"""{copy(f)}{proofs(f)}<figure class="photo"><img src="{e(f["image"])}" alt="{e(f["image_alt"])}" loading="lazy"></figure>"""


def ad(a, i=0) -> str:
    """One placement of the campaign, drawn in HTML so the words stay editable."""
    kind = a["kind"]
    img = f'<img src="{e(a["image"])}" alt="" loading="lazy" style="object-position:{e(a.get("focus", "50% 50%"))}">' if a.get("image") else ""
    who = f'<p class="ad-who">{BRAND_MARK}<b>{e(a["handle"])}</b><span>{e(a["tag"])}</span></p>' if a.get("handle") else ""
    head = f'<p class="ad-h">{e(a["head"])}</p>'
    sub = f'<p class="ad-s">{e(a["sub"])}</p>' if a.get("sub") else ""
    cta = f'<p class="ad-cta">{e(a["cta"])}</p>' if a.get("cta") else ""
    extra = ""
    if kind == "reel":
        marks = "".join(f'<b class="{"hit" if g == a.get("circle") else ""}">{e(g)}</b>' for g in a.get("grades", []))
        extra = f'<p class="ad-grades">{marks}</p><i class="ad-rail"></i>'
    if kind == "pin":
        extra = "<ol>" + "".join(f"<li>{e(x)}</li>" for x in a["list"]) + f'</ol><p class="ad-foot">{e(a["foot"])}</p>'
    if kind == "video":
        extra = f'<i class="ad-play"></i><span class="ad-time">{e(a["time"])}</span><i class="ad-bar"></i>'
    return (f'<figure class="rise" style="--ar:{e(a["ratio"])};--i:{i}"><div class="ad ad-{e(kind)}">{img}{who}'
            f'<div class="ad-body">{head}{sub}{extra if kind in ("reel", "pin") else ""}{cta}</div>'
            f'{extra if kind == "video" else ""}</div>'
            f'<figcaption><b>{e(a["shape"])}</b>{e(a["where"])}</figcaption></figure>')


def social(f):
    frames = "".join(ad(a, i) for i, a in enumerate(f["ads"]))
    n = len(f["ads"])
    feats = "".join(f"<li{rise(n + j)}><h4>{e(t)}</h4><p>{e(x)}</p></li>" for j, (t, x) in enumerate(f["features"]))
    return side(f), f"""<p class="frames-h">{e(f["ads_label"])}</p>
<div class="frames">{frames}</div>
<ul class="feats">{feats}</ul>"""


def picture(f):
    """Every source flows into one database, and the database flows out to what the brand sees."""
    src, out = f["sources"], f["insights"]
    h = 420
    rs, ro = h / len(src), h / len(out)
    mid = h / 2
    fan_in = "".join(
        f'<path d="M0 {rs * i + rs / 2:.0f}C60 {rs * i + rs / 2:.0f} 40 {mid + (i - (len(src) - 1) / 2) * 16:.0f} '
        f'100 {mid + (i - (len(src) - 1) / 2) * 16:.0f}"/>' for i in range(len(src)))
    fan_out = "".join(
        f'<path d="M0 {mid + (j - (len(out) - 1) / 2) * 16:.0f}C60 {mid + (j - (len(out) - 1) / 2) * 16:.0f} '
        f'40 {ro * j + ro / 2:.0f} 100 {ro * j + ro / 2:.0f}"/>' for j in range(len(out)))
    sources = "".join(f"<li{rise(i)}><b>{e(n)}</b><span>{e(t)}</span></li>" for i, (n, t) in enumerate(src))
    insights = "".join(f"<li{rise(i)}><b>{e(n)}</b><span>{e(t)}</span></li>" for i, (n, t) in enumerate(out))
    actions = "".join(f"<li{rise(i)}>{e(a)}</li>" for i, a in enumerate(f["actions"]))
    return side(f), f"""<div class="pic" style="--h:{h}px;--ns:{len(src)};--no:{len(out)}">
<p class="pic-h pic-h1">{e(f["in_label"])}</p><p class="pic-h pic-h3">{e(f["out_label"])}</p>
<ul class="pic-src">{sources}</ul>
<svg class="fan fan-in" viewBox="0 0 100 {h}" preserveAspectRatio="none" aria-hidden="true">{fan_in}</svg>
<div class="pic-core"><p>{e(f["core"])}</p><span>{e(f["core_sub"])}</span></div>
<svg class="fan fan-out" viewBox="0 0 100 {h}" preserveAspectRatio="none" aria-hidden="true">{fan_out}</svg>
<ul class="pic-out">{insights}</ul></div>
<div class="then"><p class="then-h">{e(f["then_label"])}</p><ul>{actions}</ul>
<p class="then-loop">{e(f["loop"])}</p></div>"""


def plan(f):
    a = f["art"]
    cells = '<p class="pg-h"></p>' + "".join(f'<p class="pg-h">{e(d)}</p>' for d in a["days"])
    for r, (label, items) in enumerate(a["rows"]):
        cells += f'<p class="pg-l">{e(label)}</p>'
        for di in range(len(a["days"])):
            # The week fills in day by day, top to bottom inside each day.
            inner = "".join(f'<span class="it rise" style="--i:{di * 1.6 + r * .3:g}"><b>{e(what)}</b><i>{e(goal)}</i></span>'
                            for d, what, goal in items if d == di)
            cells += f'<div class="pg-c">{inner}</div>'
    return side(f), f"""<figure class="art art-plan"><div class="panel">
<header class="panel-head"><div><p class="panel-k">{e(a["heading"])}</p><p class="panel-t">{e(a["brand"])}</p></div></header>
<div class="pg-wrap"><div class="pg" style="--days:{len(a["days"])}">{cells}</div></div>
{flag(a["annotation"])}</div>
{cap(a)}</figure>"""


def ring(d) -> str:
    """The loop drawn as one circle: the seven steps around it, the line back to the start in its middle."""
    steps = d["steps"]
    marks = ""
    for i, (k, name, line) in enumerate(steps):
        a = math.radians(-90 + 360 * i / len(steps))
        marks += (f'<li class="rise" style="--i:{i};left:{50 + 49.5 * math.cos(a):.2f}%;'
                  f'top:{50 + 49.5 * math.sin(a):.2f}%">{e(name)}</li>')
    return f"""<figure class="art art-ring"><div class="ring">
<svg viewBox="0 0 200 200" aria-hidden="true"><circle class="ring-track" cx="100" cy="100" r="99"/>
<circle class="ring-run" cx="100" cy="100" r="99" pathLength="1" transform="rotate(-90 100 100)"/></svg>
<ol aria-label="{e(d["steps_label"])}">{marks}</ol><p class="ring-mid">{e(d["loop_back"])}</p></div></figure>"""


# ---- The live scenes (11/22/2026) ----
# Each picture plays out when its scene comes up. Timings are written here as --t (seconds from the
# scene coming up) on the element that moves; the CSS turns them into animation delays, and the page
# script types out [data-type] text, counts [data-count] numbers, runs [data-tick] tallies and feeds
# [data-feed] lists. Anything marked .live-only exists only while it plays (a "Checking" label, a
# progress bar); without the script, or with motion turned off, the finished picture shows.

SHOE = ('<svg class="shoe" viewBox="0 0 64 30" aria-hidden="true"><path d="M3 20.5c0-3.6 1.8-6.6 5.4-7.6l8.2-2.2'
        'c2.6-.7 4.6-2.8 6.1-5.6l.9-1.6 3.4.9c.8 2.9 3.3 5 7 6l13.2 3.1c6 1.4 10.2 4.4 11.4 8.4l.4 1.6H3z"/>'
        '<path d="M3 23.4h58.9v2.4c0 1-.8 1.8-1.8 1.8H4.8c-1 0-1.8-.8-1.8-1.8z"/></svg>')
# Product photos for the widgets, by product name (filled from `product_images:` in index.yaml by under()).
PRODUCT_IMAGES: dict = {}


def shoe(name="") -> str:
    """A product's photo in a widget when index.yaml has one for that name, else the drawn shoe."""
    src = PRODUCT_IMAGES.get(name)
    return f'<img class="shoe shoe-pic" src="{e(src)}" alt="" loading="lazy" decoding="async">' if src else SHOE


LOCK = ('<svg class="lock" viewBox="0 0 16 18" aria-hidden="true"><rect x="2" y="8" width="12" height="9" rx="1.5"/>'
        '<path d="M5 8V5.5a3 3 0 0 1 6 0V8"/></svg>')
GLASS = ('<svg class="glass" viewBox="0 0 18 18" aria-hidden="true"><circle cx="7.5" cy="7.5" r="5"/>'
         '<path d="M11.4 11.4L16 16"/></svg>')
BAG = ('<svg class="bag" viewBox="0 0 18 18" aria-hidden="true"><path d="M3.5 6h11l-1 10h-9z"/>'
       '<path d="M6.5 6V4.5a2.5 2.5 0 0 1 5 0V6"/></svg>')


def tt(t) -> str:
    """The --t timing for an element that moves when its scene comes up."""
    return f"--t:{t:.2f}"


def grade_of(score) -> str:
    return next((g for g, lo in (("A", 85), ("B", 70), ("C", 55), ("D", 40)) if score >= lo), "F")


def scan(f):
    """The brand analysis running on screen: each area is checked and graded in turn, then the overall
    grade lands and the first moves replace the running lines."""
    a = f["art"]
    areas = a["areas"]
    good, gaps = set(a.get("strengths") or []), set(a.get("gaps") or [])
    t0, gap = 0.9, 0.42
    end = t0 + (len(areas) - 1) * gap + 0.5
    rows = ""
    for i, (area, grade, score) in enumerate(areas):
        tag = ""
        if grade in good:
            tag = f'<em class="tag tag-good">{e(a["strength_tag"])}</em>'
        elif grade in gaps:
            tag = f'<em class="tag tag-gap">{e(a["gap_tag"])}</em>'
        rows += (f'<li style="{tt(t0 + i * gap)};--v:{score / 100:.2f}"><span>{e(area)}</span>'
                 f'<i class="sc-check live-only">{e(a["checking"])}</i>{tag}<b>{e(grade)}</b><s class="sc-bar"></s></li>')
    score = round(sum(s for _, _, s in areas) / len(areas))
    log = a.get("log") or []
    lines = "".join(f'<li class="at" style="{tt(0.5 + j * (end - 1.2) / max(1, len(log) - 1))}">{e(x)}</li>'
                    for j, x in enumerate(log))
    first = "".join(f'<li class="at" style="{tt(end + 0.9 + j * 0.2)}">{e(x)}</li>' for j, x in enumerate(a["first"]))
    return side(f), f"""<figure class="art art-scan" style="--end:{end:.2f}"><div class="panel">
<header class="panel-head"><div><p class="panel-k">{e(a["heading"])}</p><p class="panel-t">{e(a["site"])}</p>
<p class="sc-status"><span class="sc-run live-only"><i></i>{e(a["running"])}</span><span class="sc-done">{e(a["done"])}</span></p></div>
<div class="overall"><span>{e(a["overall_label"])}</span><b>{grade_of(score)}</b>
<em><i data-count="{score}" data-at="{end - 0.2:.2f}" data-dur="1">{score}</i>/100</em></div></header>
<p class="sc-progress live-only"><i></i></p>
<ul class="grades sc-grades">{rows}</ul>
<div class="sc-swap"><ul class="sc-log live-only">{lines}</ul>
<div class="first"><p>{e(a["first_label"])}</p><ol>{first}</ol></div></div>
{flag(a["annotation"])}</div>
{cap(a)}</figure>"""


def voice(f):
    """A questionnaire fills in while the other sources light up, then it all becomes the brand guide."""
    a = f["art"]
    # Paced to finish by about 8 seconds, so it rests before the stage moves on (10s slides, 11/29/2026).
    qs, t, cps, gap = "", 0.6, 72, 0.2
    for q, ans in a["questions"]:
        qs += (f'<li style="{tt(t)}"><span>{e(q)}</span>'
               f'<p class="vo-field"><span data-type data-at="{t + 0.1:.2f}" data-cps="{cps}">{e(ans)}</span></p></li>')
        t += 0.1 + len(ans) / cps + 0.2
    q_end = t
    n = len(a["sources"])
    chips = "".join(f'<li style="{tt(0.8 + j * (q_end - 1.2) / max(1, n - 1))}">{e(s)}</li>' for j, s in enumerate(a["sources"]))
    g0 = q_end + 1.4
    lines = "".join(f'<li class="at" style="{tt(g0 + k * gap)}"><span class="vo-k">{e(k_)}</span><p>{e(line)}</p>'
                    f'<em>{e(src)}</em></li>' for k, (k_, line, src) in enumerate(a["guide"]))
    done = g0 + len(a["guide"]) * gap + 0.3
    return side(f), f"""<figure class="art art-voice" style="--q:{q_end:.2f};--done:{done:.2f}">
<div class="vo-sources"><p>{e(a["sources_label"])}</p><ul>{chips}</ul></div>
<div class="vo-cell">
<div class="panel vo-form"><header class="panel-head"><div><p class="panel-t">{e(a["form_heading"])}</p>
<p class="panel-k">{e(a["form_sub"])}</p></div></header><ol class="vo-qs">{qs}</ol></div>
<p class="vo-combine live-only"><span>{e(a["combining"])}</span><i></i></p>
<div class="panel vo-guide"><header class="panel-head"><div><p class="panel-t">{e(a["guide_heading"])}</p>
<p class="panel-k">{e(a["guide_sub"])}</p></div></header><ul class="vo-lines">{lines}</ul></div>
</div>
{flag(a["annotation"])}{cap(a)}</figure>"""


def stream(f):
    """The accounts connect one after another, data starts moving along each line, and the stream in
    the middle shows what's coming in."""
    a = f["art"]
    nodes = a["nodes"]
    half = (len(nodes) + 1) // 2
    paths, chips = "", ""
    for side_, group in (("l", nodes[:half]), ("r", nodes[half:])):
        n = len(group)
        for k, name in enumerate(group):
            t = 0.6 + (k * 2 + (side_ == "r")) * 0.32
            y, hy = 66 * (k + 0.5) / n, 33 + (k - (n - 1) / 2) * 5
            d = (f"M23 {y:.1f}C28.5 {y:.1f} 27.5 {hy:.1f} 33 {hy:.1f}" if side_ == "l"
                 else f"M77 {y:.1f}C71.5 {y:.1f} 72.5 {hy:.1f} 67 {hy:.1f}")
            paths += (f'<path class="st-line" pathLength="100" d="{d}" style="{tt(t)}"/>'
                      f'<path class="st-pulse live-only" pathLength="100" d="{d}" style="{tt(t)};--p:{1.3 + (k % 3) * 0.35:.2f}s"/>')
            chips += (f'<li class="st-node st-{side_}" style="{tt(t)};top:{(k + 0.5) / n * 100:.2f}%"><i></i><b>{e(name)}</b>'
                      f'<span class="st-state"><em class="live-only">{e(a["connecting"])}</em><em>{e(a["connected"])}</em></span></li>')
    end = 0.6 + (len(nodes) - 1) * 0.32 + 0.6
    feed = "".join(f"<li><b>{e(k)}</b><span>{e(v)}</span></li>" for k, v in a["feed"])
    return side(f), f"""<figure class="art art-stream" style="--end:{end:.2f}">
<div class="st-map"><svg viewBox="0 0 100 66" aria-hidden="true">{paths}</svg>
<ul class="st-nodes">{chips}</ul>
<div class="st-hub panel"><p class="st-name">{LOCK}{e(a["hub"])}</p><p class="panel-k">{e(a["hub_sub"])}</p>
<p class="st-tally"><b data-tick data-at="1.2">{a["tally"]:,}</b> {e(a["tally_label"])}</p>
<ul class="st-feed" data-feed data-at="1.6" data-every="0.9">{feed}</ul></div></div>
<footer class="panel-foot st-foot"><span>{e(a["total"])}</span>{flag(a["annotation"])}</footer>
{cap(a)}</figure>"""


def launch(f):
    """The launch calendar fills in one piece at a time; the launch-day column lands last, all at once,
    and lights up."""
    a = f["art"]
    cols, lanes, lc = a["columns"], a["lanes"], a["launch"]
    before = [it for it in a["items"] if it[1] != lc]
    on_day = [it for it in a["items"] if it[1] == lc]
    when = {}
    for k, it in enumerate(before):
        when[id(it)] = 0.6 + k * 0.2
    t_day = 0.6 + len(before) * 0.2 + 0.4
    for k, it in enumerate(on_day):
        when[id(it)] = t_day + k * 0.07
    sw = t_day + len(on_day) * 0.07 + 0.25
    phases = '<p class="ln-corner"></p>' + "".join(
        f'<p class="ln-ph{" ln-ph-day" if sum(s for _, s in a["phases"][:i]) == lc else ""}" style="grid-column:span {span}">{e(name)}</p>'
        for i, (name, span) in enumerate(a["phases"]))
    head = '<p class="ln-corner"></p>' + "".join(f'<p class="ln-h{" ln-day" if c == lc else ""}">{e(x)}</p>' for c, x in enumerate(cols))
    body = ""
    for r, lane in enumerate(lanes):
        body += f'<p class="ln-lane">{e(lane)}</p>'
        for c in range(len(cols)):
            its = "".join(f'<span class="ln-it ln-{e(g)}" style="{tt(when[id(it)])}">{e(label)}</span>'
                          for it in a["items"] for (lr, cc, label, g) in [it] if lr == r and cc == c)
            body += f'<div class="ln-c{" ln-day" if c == lc else ""}">{its}</div>'
    # Phones (12/10/2026): the same calendar as a list, one row per week, each item carrying its lane's name, so the
    # words stay readable instead of shrinking with the grid. Hidden on wider screens; the grid is hidden on phones.
    starts, n0 = {}, 0
    for name, span in a["phases"]:
        starts[n0] = name
        n0 += span
    rows_ = ""
    for c, x in enumerate(cols):
        if c in starts:
            rows_ += f'<p class="ln-lph{" ln-ph-day" if c == lc else ""}">{e(starts[c])}</p>'
        its = "".join(f'<span class="ln-it ln-{e(g)}" style="{tt(when[id(it)])}"><i>{e(lanes[lr])}</i>{e(label)}</span>'
                      for it in a["items"] for (lr, cc, label, g) in [it] if cc == c)
        rows_ += (f'<p class="ln-wk{" ln-day" if c == lc else ""}">{e(x)}</p>'
                  f'<div class="ln-c ln-row{" ln-day" if c == lc else ""}">{its}</div>')
    mlist = f'<div class="ln-list">{rows_}</div>'
    legend = "".join(f'<li><i class="ln-it ln-{e(k)}"></i>{e(name)}</li>' for k, name in a["goals"])
    total = len(a["items"])
    return side(f), f"""<figure class="art art-launch" style="--sw:{sw:.2f}"><div class="panel">
<header class="panel-head"><div><p class="panel-k">{e(a["heading"])}</p><p class="panel-t">{e(a["brand"])}</p></div>
<p class="ln-count"><b data-count="{total}" data-at="0.6" data-dur="{sw - 0.6:.2f}">{total}</b> {e(a["counting"])}</p></header>
<div class="ln-wrap"><div class="ln-grid" style="--cols:{len(cols)}">{phases}{head}{body}</div></div>{mlist}
<div class="ln-foot"><ul class="ln-legend">{legend}</ul><p class="ln-switch">{e(a["switch"])}</p></div>
{flag(a["annotation"])}</div>
{cap(a)}</figure>"""


def placement(a, f) -> str:
    """One placement of the campaign, drawn in HTML so its words stay editable."""
    k = a["kind"]
    img = (f'<img src="{e(a["image"])}" alt="" loading="lazy" style="object-position:{e(a.get("focus", "50% 50%"))}">'
           if a.get("image") else "")
    who = f'<p class="ad-who">{BRAND_MARK}<b>{e(f["handle"])}</b><span>{e(f["sponsored"])}</span></p>'
    head = f'<p class="ad-h">{e(a["head"])}</p>' if a.get("head") else ""
    sub = f'<p class="ad-s">{e(a["sub"])}</p>' if a.get("sub") else ""
    cta = f'<p class="ad-cta">{e(a["cta"])}</p>' if a.get("cta") else ""
    if k == "reel":
        return f'<div class="ad ad-reel">{img}{who}<div class="ad-body">{head}{cta}</div><i class="ad-rail"></i></div>'
    if k == "story":
        return (f'<div class="ad ad-story">{img}<p class="ad-bars"><i></i><i></i><i></i></p>{who}'
                f'<div class="ad-body">{head}{sub}{cta}</div></div>')
    if k == "feed":
        return f'<div class="ad ad-feed">{img}{who}<div class="ad-body">{head}{sub}{cta}</div></div>'
    if k == "carousel":
        cards = "".join(f'<li><img src="{e(src)}" alt="" loading="lazy" style="object-position:{e(fo)}"><b>{e(t)}</b></li>'
                        for t, src, fo in a["cards"])
        return (f'<div class="ad ad-car">{who}<ul class="car-track">{cards}{cards}</ul>'
                f'<p class="car-cta"><span>{e(f["handle"])}</span>{cta}</p></div>')
    if k == "pin":
        return f'<div class="ad ad-pin2">{img}<div class="ad-body">{head}<p class="ad-foot">{e(a["foot"])}</p></div></div>'
    if k == "video":
        return (f'<div class="ad ad-video">{img}{who}<div class="ad-body">{head}{sub}</div>'
                f'<i class="ad-play"></i><span class="ad-time">{e(a["time"])}</span><i class="ad-bar"></i></div>')
    if k == "search":
        links = " · ".join(e(x) for x in a.get("links", []))
        return (f'<div class="scr pl-search"><p class="s-sp">{e(f["sponsored"])}</p><p class="s-url"><i>{BRAND_MARK}</i>{e(a["url"])}</p>'
                f'<p class="s-h">{e(a["head"])}</p><p class="s-d">{e(a["sub"])}</p><p class="s-links">{links}</p></div>')
    if k == "shopping":
        cards = "".join(f'<li>{shoe(n)}<b>{e(n)}</b><em>{e(p)}</em><span>{e(a["store"])}</span></li>' for n, p in a["products"])
        return f'<div class="scr pl-shop"><p class="s-sp">{e(f["sponsored"])}</p><ul>{cards}</ul></div>'
    if k == "banner":
        return f'<div class="ad ad-banner">{img}<p class="bn-mark">{BRAND_MARK}</p>{head}{cta}</div>'
    if k == "square":
        return f'<div class="ad ad-square">{img}<div class="ad-body">{head}{cta}</div></div>'
    if k == "email":
        return (f'<div class="scr pl-email"><p class="em-brand">{BRAND_MARK}{e(a["brand"])}</p>{img}'
                f'<p class="em-h">{e(a["head"])}</p><p class="em-cta">{e(a["cta"])}</p></div>')
    if k == "site":
        nav = "".join(f"<span>{e(x)}</span>" for x in a["nav"])
        return (f'<div class="pl-site">{img}<p class="si-nav"><b>{BRAND_MARK}{e(a["brand"])}</b>{nav}{BAG}</p>'
                f'<div class="si-hero"><p class="si-h">{e(a["head"])}</p><p class="si-cta">{e(a["cta"])}</p></div></div>')
    return ""


def campaign(f):
    """Every ad one launch needs, cut from one shoot, landing one after another."""
    rows = {"a": ("reel", "story", "feed", "carousel", "pin"), "b": ("video", "search", "shopping"),
            "c": ("banner", "square", "email", "site")}
    stages = dict(f["stages"])
    out, i = "", 0
    for key, kinds in rows.items():
        tiles = ""
        for a in f["ads"]:
            if a["kind"] in kinds:
                tiles += (f'<figure class="cw-{e(a["kind"])}" style="{tt(0.5 + i * 0.28)}">{placement(a, f)}'
                          f'<figcaption><b>{e(a["where"])}</b><span class="cw-st cw-{e(a["stage"])}">{e(stages[a["stage"]])}</span></figcaption></figure>')
                i += 1
        out += f'<div class="cw-row cw-r{key}">{tiles}</div>'
    legend = "".join(f'<li class="cw-st cw-{e(k)}">{e(n)}</li>' for k, n in f["stages"])
    n = len(f["ads"])
    return side(f), f"""<div class="cw" style="--end:{0.5 + n * 0.28:.2f}">
<div class="cw-head"><p class="cw-shoot"><img src="{e(f["shoot_image"])}" alt="" loading="lazy"><b>{e(f["shoot"])}</b></p>
<p class="cw-count"><b data-count="{n}" data-at="0.5" data-dur="{n * 0.28:.2f}">{n}</b> {e(f["count_label"])}</p>
<ul class="cw-legend">{legend}</ul></div>
{out}</div>"""


def build(f):
    """A Shopify product page assembles itself: the theme, the page, copy written from the product's
    data, the guide, how search sees it, and the tracking on the link."""
    a = f["art"]
    # Paced to finish by about 8 seconds, so it rests before the stage moves on (10s slides, 11/29/2026).
    t_url, t_nav, t_img, t_title = 0.3, 0.8, 1.2, 1.6
    t_meta, t_data = t_title + len(a["product"]) / 38 + 0.1, 2.4
    chips = "".join(f'<li class="at pop" style="{tt(t_data + 0.15 + j * 0.1)}">{e(s)}</li>' for j, s in enumerate(a["specs"]))
    bullets, t, cps = "", t_data + 0.2 + len(a["specs"]) * 0.1 + 0.2, 90
    for b in a["bullets"]:
        bullets += f'<li><span data-type data-at="{t:.2f}" data-cps="{cps}">{e(b)}</span></li>'
        t += len(b) / cps + 0.08
    t_sizes, t_cta = t + 0.05, t + 0.25
    t_guide = t_cta + 0.3
    more = "".join(f'<li class="at" style="{tt(t_guide + 0.35 + j * 0.12)}">{shoe(n)}<b>{e(n)}</b><em>{e(p)}</em></li>'
                   for j, (n, p) in enumerate(a["more"]))
    t_serp = t_guide + 0.35 + len(a["more"]) * 0.12 + 0.3
    t_utm, utm_cps = t_serp + 0.6, 100
    t_ready = t_utm + len(a["utm"]) / utm_cps + 0.2
    marks = [0.2, t_img, t_data, t_guide, t_serp, t_utm, t_ready]
    labels = list(a["steps"]) + [a["ready"]]
    steps = "".join(f'<span style="{tt(marks[j])};--n:{marks[j + 1] if j + 1 < len(marks) else 99:.2f}">{e(x)}</span>'
                    for j, x in enumerate(labels))
    nav = "".join(f"<span>{e(x)}</span>" for x in a["nav"])
    sizes = "".join(f"<span>{e(s)}</span>" for s in a["sizes"])
    return side(f), f"""<figure class="art art-build" style="--ready:{t_ready:.2f}">
<p class="bd-status"><span class="bd-live"><i></i>{e(a["building"])}</span><span class="bd-steps">{steps}</span></p>
<p class="bd-progress live-only"><i></i></p>
<div class="bd-wrap">
<div class="bd-browser"><div class="bd-chrome"><i></i><i></i><i></i>
<p class="bd-url"><span data-type data-at="{t_url}" data-cps="42">{e(a["url"])}</span><em data-type data-at="{t_utm:.2f}" data-cps="{utm_cps}">{e(a["utm"])}</em></p></div>
<div class="bd-page">
<p class="bd-nav at drop" style="{tt(t_nav)}"><b>{BRAND_MARK}{e(a["logo"])}</b>{nav}{BAG}</p>
<div class="bd-main"><div class="bd-img at pop" style="{tt(t_img)}">{shoe(a["product"])}</div>
<div class="bd-info"><p class="bd-crumb at" style="{tt(t_title - 0.1)}">{e(a["crumb"])}</p>
<p class="bd-title"><span data-type data-at="{t_title}" data-cps="38">{e(a["product"])}</span></p>
<p class="bd-meta at" style="{tt(t_meta)}"><span class="bd-stars">★★★★★</span>{e(a["rating"])}<b>{e(a["price"])}</b></p>
<ul class="bd-bullets">{bullets}</ul>
<p class="bd-sizes at" style="{tt(t_sizes)}">{sizes}</p>
<p class="bd-cta at pop" style="{tt(t_cta)}">{e(a["cta"])}</p></div></div>
<p class="bd-guide at" style="{tt(t_guide)}"><b>{e(a["guide"][0])}</b><span>{e(a["guide"][1])}</span></p>
<div class="bd-more"><p class="at" style="{tt(t_guide + 0.25)}">{e(a["more_label"])}</p><ul>{more}</ul></div>
</div></div>
<div class="bd-data at pop" style="{tt(t_data)}"><p>{e(a["data_label"])}</p><ul>{chips}</ul></div>
<div class="bd-serp at pop" style="{tt(t_serp)}"><p class="bd-tag">{e(a["serp_label"])}</p>
<div class="scr"><p class="s-url"><i>{BRAND_MARK}</i>{e(a["serp_url"])}</p><p class="s-h">{e(a["serp_title"])}</p>
<p class="s-d">{e(a["serp_text"])}</p><p class="s-meta"><span class="bd-stars">★★★★★</span>{e(a["serp_meta"])}</p></div></div>
<p class="bd-utm at fade" style="{tt(t_utm + 0.2)}">{e(a["utm_label"])}</p>
</div>
{flag(a["annotation"])}{cap(a)}</figure>"""


def journey(f):
    """One shopper's path as it happens: the search, the ad, the page, the cart left behind, then the
    follow-up that brings her back to the order."""
    a = f["art"]
    (w1, s1), (w2, s2), (w3, s3) = a["screens"]
    # Paced to finish by about 8 seconds, so it rests before the stage moves on (10s slides, 11/29/2026).
    q_cps = 30
    q_end = 0.7 + len(a["query"]) / q_cps
    t_res = q_end + 0.15
    t_click = t_res + 0.5
    t_a1, t_s2 = t_click + 0.3, t_click + 0.5
    t_btn = t_s2 + 0.6
    t_a2, t_s3 = t_btn + 0.6, t_btn + 0.8
    t_flow = t_s3 + 0.6
    # The follow-up: the trigger, then the email series one after another, the ads alongside, and the
    # order the moment she buys; the emails after that one are skipped.
    tw, tw_label, tw_line = a["trigger"]
    t_trig = t_flow + 0.2
    mails, won_after = "", a.get("won_after", len(a["emails"]))
    t_mail = [t_trig + 0.5 + j * 0.75 for j in range(len(a["emails"]))]
    t_won = t_mail[won_after - 1] + 0.75
    for j, m in enumerate(a["emails"]):
        show = m.get("show")
        if show == "cart":
            body = f'{shoe(m.get("product", "Ridgeline"))}<p class="em-line">{e(m["line"])}</p>'
        elif show == "choice":
            body = (f'<p class="jr-opts">{"".join(f"<span>{e(o)}</span>" for o in m["options"])}</p>'
                    f'<p class="em-line">{e(m["line"])}</p>')
        else:
            body = f'<p class="jr-stars">★★★★★</p><p class="em-line">{e(m["line"])}</p>'
        skipped = j >= won_after
        mails += (f'<li class="{"jr-skip" if skipped else ""}" style="{tt(t_mail[j])};--w:{t_won:.2f}">'
                  f'<span class="jr-when">{e(m["when"])}</span><div class="scr jr-mail">'
                  f'<p class="em-brand">{BRAND_MARK}{e(a["email_brand"])}</p><p class="em-h">{e(m["subject"])}</p>{body}'
                  f'<p class="em-cta">{e(m["cta"])}</p></div>'
                  f'{f"""<p class="jr-skipped">{e(a["skipped"])}</p>""" if skipped else ""}</li>')
    ad_name, ad_line, ad_when = a["ads"]
    ww, w_label, w_amount = a["won"]
    t_end = t_won + 0.4
    flow = f"""<div class="jr-auto">
<p class="jr-trig at" style="{tt(t_trig)}"><span class="jr-when">{e(tw)}</span><b class="jr-node">{e(tw_label)}</b><span class="jr-k">{e(tw_line)}</span></p>
<ol class="jr-mails">{mails}</ol>
<p class="jr-ads at" style="{tt(t_mail[0] + 0.3)}"><b>{e(ad_name)}</b><span>{e(ad_line)}</span><em>{e(ad_when)}</em></p>
<p class="jr-won at pop" style="{tt(t_won)};grid-column:{won_after + 1}"><span class="jr-when">{e(ww)}</span><b class="jr-node">{e(w_label)}</b><span class="jr-amount">{e(w_amount)}</span></p>
</div>"""
    return side(f), f"""<figure class="art art-journey" style="--flow:{t_flow:.2f};--fend:{t_end:.2f}">
<p class="frames-h">{e(a["label"])}</p>
<div class="jr-top">
<div class="jr-scr" style="{tt(0.4)}"><p class="jr-when">{e(w1)}<b>{e(s1)}</b></p><div class="scr jr-search">
<p class="jr-box">{GLASS}<span data-type data-at="0.7" data-cps="{q_cps}">{e(a["query"])}</span></p>
<div class="jr-res jr-ad at" style="{tt(t_res)};--c:{t_click:.2f}"><em>{e(a["sponsored"])}</em><span>{e(a["ad"][0])}</span><b>{e(a["ad"][1])}</b><i class="jr-tap live-only"></i></div>
<div class="jr-res at" style="{tt(t_res + 0.15)}"><span>{e(a["other"][0])}</span><b>{e(a["other"][1])}</b></div></div></div>
<i class="jr-arrow at grow" style="{tt(t_a1)}"></i>
<div class="jr-scr" style="{tt(t_s2)}"><p class="jr-when">{e(w2)}<b>{e(s2)}</b></p><div class="scr jr-page">
<p class="jr-pnav"><b>{BRAND_MARK}{e(a["brand"])}</b>{BAG}<i class="jr-badge at pop" style="{tt(t_btn + 0.2)}">1</i></p>
<p class="jr-ph at" style="{tt(t_s2 + 0.15)}">{e(a["page"])}</p>
<p class="jr-prod at" style="{tt(t_s2 + 0.3)}">{shoe(a["product"][0])}<b>{e(a["product"][0])}</b><em>{e(a["product"][1])}</em></p>
<p class="jr-btn at pop" style="{tt(t_s2 + 0.45)};--c:{t_btn:.2f}">{e(a["cta"])}</p></div></div>
<i class="jr-arrow at grow" style="{tt(t_a2)}"></i>
<div class="jr-scr jr-gone" style="{tt(t_s3)}"><p class="jr-when">{e(w3)}<b>{e(s3)}</b></p><div class="scr jr-left">
<p class="jr-tabbar"><span>{e(a["ad"][0])}<i>×</i></span></p><p class="jr-lefttext at" style="{tt(t_s3 + 0.3)}">{BAG}<b>{e(a["left"])}</b><span>{e(a["cart"])}</span></p></div></div>
</div>
<p class="jr-flow-h at" style="{tt(t_flow)}">{e(a["flow_label"])}</p>
{flow}
{flag(a["annotation"])}{cap(a)}</figure>"""


def found(f):
    """Launch day: the switch goes on, and the brand shows up wherever buyers search: Google's ads,
    Shopping and results, an AI assistant's answer, the marketplace."""
    a = f["art"]
    q_end = 0.9 + len(a["query"]) / 24
    t_ad, t_shop = q_end + 0.2, q_end + 0.5
    t_org = t_shop + 0.6
    t_ai = 2.6
    t_prompt = t_ai + 0.3
    t_ans = t_prompt + len(a["ai_prompt"]) / 60 + 0.4
    t_src = t_ans + len(a["ai_answer"]) / 95 + 0.1
    t_mk = 4.2
    url, head, desc = a["ad"]
    shop = "".join(f'<li class="at pop{" fd-own" if j == 0 else ""}" style="{tt(t_shop + j * 0.15)}">{shoe(n)}<b>{e(n)}</b>'
                   f'<em>{e(pr)}</em><span>{e(st)}</span></li>' for j, (n, pr, st) in enumerate(a["shopping"]))
    o_url, o_head, o_meta = a["organic"]
    m_name, m_rate, m_price, m_badge = a["market"]
    stats = "".join(f'<li><span>{e(lab)}</span><b data-tick data-at="1" data-steps="{" ".join(str(x) for x in range(1, int(step) + 1))}" '
                    f'data-every="0.5">{v:,}</b></li>' for lab, v, step in a["stats"])
    return side(f), f"""<figure class="art art-found">
<p class="fd-live"><span class="fd-switch"><i></i></span><b>{e(a["live"])}</b><span>{e(a["went_live"])}</span></p>
<div class="fd-grid">
<div class="fd-col"><p class="fd-label at" style="{tt(0.5)}">{e(a["search_label"])}</p>
<div class="scr fd-serp at" style="{tt(0.6)}"><p class="jr-box">{GLASS}<span data-type data-at="0.9" data-cps="24">{e(a["query"])}</span></p>
<div class="fd-ad at" style="{tt(t_ad)}"><p class="s-sp">{e(a["sponsored"])}</p><p class="s-url"><i>{BRAND_MARK}</i>{e(url)}</p><p class="s-h">{e(head)}</p><p class="s-d">{e(desc)}</p></div>
<p class="fd-shoplabel at" style="{tt(t_shop - 0.1)}">{e(a["shopping_label"])} · {e(a["sponsored"])}</p><ul class="fd-shop">{shop}</ul>
<div class="fd-org at" style="{tt(t_org)}"><p class="s-url"><i>{BRAND_MARK}</i>{e(o_url)}</p><p class="s-h">{e(o_head)}</p>
<p class="s-meta"><span class="bd-stars">★★★★★</span>{e(o_meta)}</p></div></div></div>
<div class="fd-col"><p class="fd-label at" style="{tt(t_ai - 0.1)}">{e(a["ai_label"])}</p>
<div class="fd-ai at" style="{tt(t_ai)}"><p class="fd-q"><span data-type data-at="{t_prompt:.2f}" data-cps="60">{e(a["ai_prompt"])}</span></p>
<p class="fd-a"><span data-type data-at="{t_ans:.2f}" data-cps="95">{e(a["ai_answer"])}</span></p>
<p class="fd-src at fade" style="{tt(t_src)}"><i>{BRAND_MARK}</i>{e(a["ai_source"])}</p></div>
<p class="fd-label at" style="{tt(t_mk - 0.1)}">{e(a["market_label"])}</p>
<div class="scr fd-market at" style="{tt(t_mk)}">{shoe(m_name)}<div><p class="s-sp">{e(a["sponsored"])}</p><b>{e(m_name)}</b>
<p class="s-meta"><span class="bd-stars">★★★★★</span>{e(m_rate)}</p><p class="fd-price">{e(m_price)}<em>{e(m_badge)}</em></p></div></div></div>
</div>
<ul class="fd-stats">{stats}</ul>
</figure>"""


def seen(f):
    """The same ads, now running in the feeds, while the orders they bring come in."""
    a = f["art"]
    fd, rl, pr = a["feed"], a["reel"], a["preroll"]
    who = f'<p class="ad-who">{BRAND_MARK}<b>{e(a["handle"])}</b><span>{e(a["sponsored"])}</span></p>'
    phone_feed = f"""<div class="sn-phone sn-feed"><div class="sn-scroll">
<div class="sn-post"><p class="sn-handle"><i></i>{e(fd["post_handle"])}</p><img src="{e(fd["post_image"])}" alt="" loading="lazy"></div>
<div class="sn-post sn-adpost">{who}<img src="{e(fd["image"])}" alt="" loading="lazy">
<p class="sn-cta">{e(fd["cta"])}</p><p class="sn-cap"><b>{e(a["handle"])}</b> {e(fd["head"])}</p></div></div></div>"""
    phone_reel = f"""<div class="sn-phone sn-reel"><img src="{e(rl["image"])}" alt="" loading="lazy" style="object-position:{e(rl.get("focus", "50% 50%"))}">
<p class="sn-rail"><i></i><i></i><i></i></p><div class="sn-reelbody">{who}<p class="sn-h">{e(rl["head"])}</p><p class="sn-cta">{e(rl["cta"])}</p></div><i class="sn-prog"></i></div>"""
    phone_pre = f"""<div class="sn-phone sn-pre"><div class="sn-video"><img src="{e(pr["image"])}" alt="" loading="lazy">
<span class="sn-adtag">{e(pr["ad"])}</span><span class="sn-skip">{e(pr["skip"])}</span><i class="sn-vbar"></i></div>
<p class="sn-vt">{e(pr["title"])}</p><p class="sn-ch">{e(pr["channel"])}</p>
<p class="sn-comp">{shoe(pr.get("product", "Ridgeline"))}<b>{e(pr["title"])}</b><span>{e(pr["cta"])}</span></p><p class="sn-lines"><i></i><i></i><i></i></p></div>"""
    phones = "".join(f'<figure class="at" style="{tt(0.4 + j * 0.35)}">{ph}<figcaption>{e(w)}</figcaption></figure>'
                     for j, (ph, w) in enumerate([(phone_feed, fd["where"]), (phone_reel, rl["where"]), (phone_pre, pr["where"])]))
    orders = "".join(f'<li><i></i><b>{e(a["new_order"])}</b><span>{e(what)}</span><em>{e(src)}</em></li>' for src, what in a["orders"])
    steps = " ".join(str(x) for x in a["sales_steps"])
    return side(f), f"""<figure class="art art-seen">
<div class="sn-phones">{phones}</div>
<div class="sn-sales at" style="{tt(1.6)}"><div class="sn-total"><p>{e(a["sales_label"])}</p>
<b data-tick data-at="2" data-steps="{steps}" data-every="0.9" data-prefix="$">$0</b></div>
<div class="sn-orders"><p>{e(a["orders_label"])}</p><ul data-feed data-at="2" data-every="0.9">{orders}</ul></div></div>
</figure>"""


def report(f):
    """What the client gets: the live dashboard and the monthly report. Totals, growth since launch,
    what's working and what isn't, the searches, and which of our changes moved which number."""
    a = f["art"]
    kpis = "".join(f'<li class="at" style="{tt(0.3 + j * 0.12)}"><span>{e(lab)}</span>'
                   f'<b>{e(pre)}<i data-count="{v}" data-at="{0.5 + j * 0.12:.2f}" data-dur="1.4" data-dec="{dec}">{v:,.{dec}f}</i>{e(post)}</b>'
                   f'<em>{e(chg)}</em></li>' for j, (lab, v, pre, post, dec, chg) in enumerate(a["kpis"]))
    months = a["months"]
    top = max(v for _, v in months) * 1.12
    W, H = 300, 120
    xs = [10 + i * (W - 20) / (len(months) - 1) for i in range(len(months))]
    ys = [H - 8 - v / top * (H - 20) for _, v in months]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in zip(xs, ys))
    area = line + f" L{xs[-1]:.1f} {H} L{xs[0]:.1f} {H}Z"
    li = next((i for i, (m, _) in enumerate(months) if m == a["launch"]), 0)
    # The dots sit over the chart as elements, so they stay round while the chart stretches to fit.
    dots = "".join(f'<i class="rp-dot at pop" style="{tt(1.1 + i * 0.22)};left:{x / W * 100:.2f}%;top:{y / H * 100:.2f}%"></i>'
                   for i, (x, y) in enumerate(zip(xs, ys)))
    labels = "".join(f"<span>{e(m)}</span>" for m, _ in months)
    vals = "".join(f'<span class="at" style="{tt(1.1 + i * 0.22)}">${v}k</span>' for i, (_, v) in enumerate(months))
    growth = round((months[-1][1] / months[li][1] - 1) * 100)
    tags = dict(a["tags"])
    chans = "".join(f'<li class="rp-{e(tg)}" style="{tt(1.6 + j * 0.12)};--v:{v}"><span>{e(n)}</span><i></i><b>{e(num)}</b><em>{e(tags[tg])}</em></li>'
                    for j, (n, num, v, tg) in enumerate(a["channels"]))
    cols = "".join(f"<span>{e(c)}</span>" for c in a["keywords_cols"])
    kws = ""
    for j, (q, rank, moved, sales) in enumerate(a["keywords"]):
        mv = f'<em class="up">▲ {moved}</em>' if moved > 0 else (f'<em class="down">▼ {-moved}</em>' if moved < 0 else "<em>—</em>")
        kws += f'<li class="at" style="{tt(2.4 + j * 0.12)}"><span>{e(q)}</span><b>{rank}</b>{mv}<span>{sales}</span></li>'
    moves = "".join(f'<li class="at" style="{tt(3.1 + j * 0.18)}"><time>{e(w)}</time><span>{e(what)}</span>{f"<b>{e(did)}</b>" if did else ""}</li>'
                    for j, (w, what, did) in enumerate(a["moves"]))
    return side(f), f"""<figure class="art art-report"><div class="panel rp">
<header class="rp-head"><div><p class="panel-k">{e(a["heading"])}</p><p class="panel-t">{e(a["brand"])}</p></div>
<p class="rp-live"><i></i>{e(a["live"])}</p></header>
<ul class="rp-kpis">{kpis}</ul>
<div class="rp-mid">
<div class="rp-chart"><p class="rp-h">{e(a["chart_label"])}<b class="at pop" style="{tt(2.2)}">+{growth}% {e(a["since"])}</b></p>
<div class="rp-plot"><svg viewBox="0 0 {W} {H}" preserveAspectRatio="none" aria-hidden="true">
<path class="rp-area" d="{area}"/><path class="rp-line" pathLength="100" d="{line}"/>
<line class="rp-launch" x1="{xs[li]:.1f}" x2="{xs[li]:.1f}" y1="4" y2="{H}"/></svg>{dots}
<span class="rp-lt" style="left:{xs[li] / W * 100:.1f}%">{e(a["launch_label"])}</span></div>
<p class="rp-vals">{vals}</p><p class="rp-months">{labels}</p></div>
<div class="rp-ch"><p class="rp-h">{e(a["channels_label"])}</p><ul>{chans}</ul></div>
</div>
<div class="rp-low">
<div class="rp-kw"><p class="rp-h">{e(a["keywords_label"])}</p><p class="rp-cols">{cols}</p><ul>{kws}</ul></div>
<div class="rp-moves"><p class="rp-h">{e(a["moves_label"])}</p><ul>{moves}</ul>
<p class="rp-watch at fade" style="{tt(3.8)}">{e(a["watch"])}</p></div>
</div></div></figure>"""


STEP_NAMES = {}


def compound(f):
    """The loop as a growth spiral. It starts in the middle (Learn and Integrate, once) and every lap
    comes back to Strategize at the top, further out than the last; each lap's end carries that
    round's revenue, and the list beside it says what the round carried into the next."""
    a = f["art"]
    loop, rounds = a["loop"], a["rounds"]
    n = len(rounds)
    # A logarithmic spiral: the radius grows by the same factor every lap, the way compounding does.
    r0, r1 = 22.0, 150.0
    k = math.log(r1 / r0) / (2 * math.pi * n)
    pts = []
    for i in range(72 * n + 1):
        th = 2 * math.pi * n * i / (72 * n)
        r, ang = r0 * math.exp(k * th), -math.pi / 2 + th
        pts.append(f"{r * math.cos(ang):.2f} {r * math.sin(ang):.2f}")
    path = "M" + " L".join(pts)
    lap_r = [r0 * math.exp(k * 2 * math.pi * (j + 1)) for j in range(n)]
    # Along a log spiral the length grows with the radius, so each lap's share of the line is this,
    # and the keyframes give every lap the same time: the outer laps race, the way growth speeds up.
    share = [(r - r0) / (r1 - r0) for r in lap_r]
    t0, lap = 0.5, 1.5
    frames = "0%{stroke-dashoffset:1}" + "".join(f"{(j + 1) / n * 100:.2f}%{{stroke-dashoffset:{1 - share[j]:.4f}}}" for j in range(n))
    spokes, names = "", ""
    for i, key in enumerate(loop):
        ang = -math.pi / 2 + 2 * math.pi * i / len(loop)
        c, s = math.cos(ang), math.sin(ang)
        spokes += f'<line x1="{10 * c:.1f}" y1="{10 * s:.1f}" x2="{166 * c:.1f}" y2="{166 * s:.1f}"/>'
        anchor = "middle" if abs(c) < 0.3 else ("start" if c > 0 else "end")
        names += (f'<text class="cp-step{" cp-top" if i == 0 else ""}" x="{180 * c:.1f}" y="{180 * s + 5:.1f}" '
                  f'text-anchor="{anchor}">{e(STEP_NAMES.get(key, key))}</text>')
    # Each lap's revenue sits beside the top spoke, alternating sides so the tight inner laps don't crowd.
    marks = "".join(f'<g class="cp-mark at pop" style="{tt(t0 + (j + 1) * lap)}"><circle cx="0" cy="{-r:.1f}" r="4.5"/>'
                    f'<text x="{9 if (n - j) % 2 else -9}" y="{-r + 5:.1f}" text-anchor="{"start" if (n - j) % 2 else "end"}">${v}k</text></g>'
                    for j, (r, (_, v, _)) in enumerate(zip(lap_r, rounds)))
    ramp = " · ".join(e(STEP_NAMES.get(key, key)) for key in a["onramp"])
    rows = "".join(f'<li class="at" style="{tt(t0 + (j + 1) * lap)}"><b>{e(name)}</b><span>{e(what)}</span><em>${v}k</em></li>'
                   for j, (name, v, what) in enumerate(rounds))
    nxt = a.get("next")
    if nxt:
        rows += f'<li class="cp-next at" style="{tt(t0 + n * lap + 0.5)}"><b>{e(nxt[0])}</b><span>{e(nxt[1])}</span><em>…</em></li>'
    mult = rounds[-1][1] / rounds[0][1]
    return side(f), f"""<figure class="art art-compound" style="--grow:{n * lap}s">
<style>@keyframes cpgrow{{{frames}}}</style>
<div class="cp-spiral"><svg viewBox="-205 -205 410 410" aria-hidden="true">
<g class="cp-spokes">{spokes}</g><path class="cp-track" d="{path}"/><path class="cp-run" pathLength="1" d="{path}"/>
<circle class="cp-seed" cx="0" cy="{-r0:.1f}" r="4"/>{marks}{names}</svg>
<p class="cp-ramp"><b>{ramp}</b><span>{e(a["onramp_label"])}</span></p></div>
<div class="cp-side"><p class="rp-h">{e(a["rounds_label"])}<span>{e(a["value_label"])}</span></p><ol class="cp-rounds">{rows}</ol>
<p class="cp-mult at pop" style="{tt(t0 + n * lap + 0.3)}"><b>{mult:.1f}x</b> {e(a["growth"])}</p></div>
</figure>"""


# ---- Ideas for the Iterate slide (11/22/2026), shown on iterate-ideas.html ----

def ratchet(f):
    """Tests resolve one by one, kept or cut; every kept test lifts the staircase, while one-off
    campaigns keep falling back to where they started."""
    a = f["art"]
    t0, gap = 0.6, 1.1
    tests, kept_at = "", []
    for j, (what, did, kept) in enumerate(a["tests"]):
        t = t0 + j * gap
        tests += (f'<li class="rt-{"kept" if kept else "cut"}" style="{tt(t)};--r:{t + 0.75:.2f}"><span class="rt-what">{e(what)}</span>'
                  f'<span class="rt-state"><em class="live-only">{e(a["testing"])}</em><em>{e(a["kept"] if kept else a["cut"])}</em></span>'
                  f'<b>{e(did)}</b></li>')
        if kept:
            kept_at.append(t + 0.75)
    months, up, flat, wins = a["months"], a["with"], a["without"], a["wins"]
    appear = ([0.3, 0.45] + kept_at + [kept_at[-1] if kept_at else 1] * len(months))[:len(months)]
    top = max(up) * 1.08
    cols = "".join(
        f'<li style="{tt(appear[k])};--a:{up[k] / top:.3f};--b:{flat[k] / top:.3f}"><div class="rt-bars">'
        f'<i class="rt-ghost"></i><i class="rt-block"><b>${up[k]}k</b></i></div>'
        f'<span class="rt-m">{e(m)}</span><span class="rt-win">{e(wins[k])}</span></li>' for k, m in enumerate(months))
    return side(f), f"""<figure class="art art-ratchet">
<p class="rp-h">{e(a["tests_label"])}</p><ol class="rt-tests">{tests}</ol>
<p class="rp-h rt-chart-h">{e(a["chart_label"])}</p><ol class="rt-chart">{cols}</ol>
<p class="rt-legend"><span class="rt-l-up">{e(a["with_label"])}</span><span class="rt-l-flat">{e(a["without_label"])}</span></p>
</figure>"""


def versions(f):
    """The same ad, rewritten every round: each version lands on top of the last, with what changed
    and what it did."""
    a = f["art"]
    vs = a["versions"]
    t0, gap = 0.5, 1.6
    cards, rows = "", ""
    for j, (ver, month, img, focus, head, badge, change, metric) in enumerate(vs):
        t = t0 + j * gap
        tag = f'<span class="vs-badge">{e(badge)}</span>' if badge else ""
        cards += (f'<figure class="vs-card" style="{tt(t)};--k:{j}"><div class="ad ad-feed">'
                  f'<img src="{e(img)}" alt="" loading="lazy" style="object-position:{e(focus)}">'
                  f'<p class="ad-who">{BRAND_MARK}<b>{e(a["handle"])}</b><span>{e(a["sponsored"])}</span></p>{tag}'
                  f'<div class="ad-body"><p class="ad-h">{e(head)}</p><p class="ad-cta">{e(a["cta"])}</p></div></div>'
                  f'<figcaption><b>{e(ver)}</b>{e(month)}</figcaption></figure>')
        rows += f'<li class="at" style="{tt(t + 0.35)}"><b>{e(ver)}</b><span>{e(change)}</span><em>{e(metric)}</em></li>'
    return side(f), f"""<figure class="art art-versions" style="--n:{len(vs)}">
<div class="vs-deckwrap"><p class="vs-label">{e(a["asset_label"])}</p><div class="vs-deck">{cards}</div></div>
<div class="vs-log"><p class="rp-h">{e(a["change_label"])}<span>{e(a["metric_label"])}</span></p><ol>{rows}</ol>
<p class="cp-mult at pop" style="{tt(t0 + len(vs) * gap)}"><b>{e(vs[0][7])} → {e(vs[-1][7])}</b> {e(a["metric_label"])}</p></div>
</figure>"""


def plan_next(f):
    """October's report, finding by finding, turning into November's plan."""
    a = f["art"]
    t0, gap = 0.6, 1.0
    rows = "".join(
        f'<li style="{tt(t0 + j * gap)}"><p class="fb-from">{e(found_)}</p><i class="fb-arrow"></i>'
        f'<p class="fb-to"><em>{e(lane)}</em>{e(plan_)}</p></li>' for j, (found_, plan_, lane) in enumerate(a["links"]))
    m1, v1, m2, v2 = a["total"]
    end = t0 + len(a["links"]) * gap
    return side(f), f"""<figure class="art art-plannext" style="--end:{end:.2f}">
<p class="fb-heads"><span>{e(a["from_label"])}</span><span></span><span>{e(a["to_label"])}</span></p>
<ol class="fb-rows">{rows}</ol>
<p class="fb-total"><span>{e(m1)}<b>{e(v1)}</b></span><i></i><span class="fb-next">{e(m2)}<b>{e(v2)}</b></span></p>
</figure>"""


def climb(f):
    """A switchback trail up a ridge: every turn is a round, higher than the last, with revenue as
    the elevation. The trail is revealed from the bottom up, so the turns land in order."""
    a = f["art"]
    rounds = a["rounds"]
    W, H = 400, 270
    base, peak = H - 16, 22
    ticks = a.get("ticks") or []
    top = max([v for _, v in rounds] + ticks) * 1.04
    y_of = lambda v: base - v / top * (base - peak)
    turns = [(W * (0.8 if j % 2 == 0 else 0.2), y_of(v)) for j, (_, v) in enumerate(rounds)]
    pts = [(W * 0.5, base)] + turns
    trail = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    lx, ly = turns[-1]
    nx = W * 0.5
    nxt = f"M{lx:.1f} {ly:.1f} L{nx:.1f} {peak - 6:.1f}"
    dur, t0 = 6.0, 0.5
    span = base - min(y for _, y in turns)
    flags = "".join(
        f'<span class="cl-flag cl-{"r" if x > W / 2 else "l"} at fade" style="{tt(t0 + dur * (base - y) / span)};left:{x / W * 100:.2f}%;top:{y / H * 100:.2f}%">'
        f'{e(n)}<b>${v}k</b></span>' for (x, y), (n, v) in zip(turns, rounds))
    axis = "".join(f'<span style="top:{y_of(v) / H * 100:.2f}%">${v}k</span>' for v in ticks)
    mult = rounds[-1][1] / rounds[0][1]
    ridge_back = "M0 270 L0 150 L50 120 L95 140 L150 70 L190 96 L235 40 L285 88 L330 64 L400 110 L400 270Z"
    ridge = "M0 270 L0 205 L70 160 L120 120 L170 74 L200 18 L232 66 L285 108 L345 150 L400 178 L400 270Z"
    return side(f), f"""<figure class="art art-climb" style="--dur:{dur}s">
<div class="cl-map"><svg class="cl-land" viewBox="0 0 {W} {H}" aria-hidden="true"><path class="cl-back" d="{ridge_back}"/><path class="cl-ridge" d="{ridge}"/></svg>
<div class="cl-trailwrap"><svg viewBox="0 0 {W} {H}" aria-hidden="true"><path class="cl-trail" d="{trail}"/></svg></div>
<svg class="cl-next" viewBox="0 0 {W} {H}" aria-hidden="true"><path d="{nxt}"/></svg>
<span class="cl-start">{e(a["start"])}</span><span class="cl-summit at fade" style="{tt(t0 + dur + 0.3)};left:50%;top:{(peak - 6) / H * 100:.2f}%">{e(a["next"])}</span>
{flags}<p class="cl-axis"><em>{e(a["label"])}</em>{axis}</p></div>
<p class="cp-mult at pop" style="{tt(t0 + dur + 0.5)}"><b>{mult:.1f}x</b> {e(a["growth"])}</p>
</figure>"""


PLAYS = {"scorecard": scorecard, "nets": nets, "band": band, "prices": prices, "view": view, "feed": feed,
         "social": social, "picture": picture, "sale": sale, "store": store, "connect": connect, "plan": plan,
         "scan": scan, "voice": voice, "stream": stream, "launch": launch, "campaign": campaign, "build": build,
         "journey": journey, "found": found, "seen": seen, "report": report, "compound": compound,
         "ratchet": ratchet, "versions": versions, "plan_next": plan_next, "climb": climb}
# Plays whose picture needs the wider right-hand side of the stage.
WIDE = {"nets", "plan", "sale", "social", "picture", "voice", "stream", "launch", "campaign", "build", "journey",
        "found", "seen", "report", "compound", "ratchet", "versions", "plan_next", "climb"}

ARROW_L = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12.5 4.5L7 10l5.5 5.5"/></svg>'
ARROW_R = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7.5 4.5L13 10l-5.5 5.5"/></svg>'
PAUSE = ('<svg class="i-pause" viewBox="0 0 20 20" aria-hidden="true"><path d="M7 5v10M13 5v10"/></svg>'
         '<svg class="i-play" viewBox="0 0 20 20" aria-hidden="true"><path d="M7 4.6v10.8L15.6 10z"/></svg>')


def scene(d, k, f) -> tuple[str, bool]:
    """One play as a scene of the stage: its words on the left, its picture on the right."""
    out = PLAYS[f["type"]](f)
    words, art = out if isinstance(out, tuple) else (out, "")
    if f.get("ring"):
        art += ring(d)
    wide = " scene-wide" if f["type"] in WIDE and not f.get("ring") and art else ""
    solo = "" if art else " scene-solo"
    anchor = f' id="{e(f["id"])}"' if f.get("id") else ""
    anchor += f' data-seconds="{e(f["seconds"])}"' if f.get("seconds") else ""
    art = f'<div class="scene-art">{art}</div>' if art else ""
    return (f'<article class="scene scene-{e(f["type"])}{wide}{solo}"{anchor} data-step="{e(k)}">'
            f'<div class="scene-side">{words}</div>{art}</article>'), bool(f.get("ring")) or f["type"] == "compound"


def closing(d) -> str:
    """The stage's closing scene, after the last step (11/29/2026): the free brand analysis offered
    again, for visitors who watched the whole loop. It has no step, so the row of steps shows all of
    them done. Its picture is the analysis waiting for their brand: the first scene's areas, ungraded,
    with their site typing in. "Watch it again" links to the first step, which brings scene 1 back."""
    c = d["closing"]
    a = c["art"]
    scan = next((p for p in d["plays"] if p["type"] == "scan"), {}).get("art", {})
    areas = [area for area, _, _ in scan.get("areas", [])]
    first = d["steps"][0][0]
    rows = "".join(f'<li style="{tt(0.9 + i * 0.08)};--i:{i}"><span>{e(area)}</span><b>?</b></li>' for i, area in enumerate(areas))
    words = (f'<div class="play-copy"><h3>{e(c["title"])}</h3><p>{e(c["text"])}</p><p class="grow">{e(c["grow"])}</p>'
             f'<div class="acts of-acts"><a class="btn" href="{e(c["button"][1])}">{e(c["button"][0])}</a>'
             f'<a class="btn btn-quiet" href="#step-{e(first)}">{e(c["again"])}</a></div></div>')
    art = f"""<figure class="art art-offer"><div class="panel">
<header class="panel-head"><div><p class="panel-k">{e(scan.get("heading", ""))}</p>
<p class="panel-t of-site"><span data-type data-at="0.5" data-cps="16">{e(a["site"])}</span></p>
<p class="of-status"><i></i>{e(a["waiting"])}</p></div>
<div class="overall"><span>{e(scan.get("overall_label", ""))}</span><b>?</b></div></header>
<ul class="grades of-grades">{rows}</ul>
{flag(a["annotation"])}</div></figure>"""
    anchor = f' id="{e(c["id"])}"' if c.get("id") else ""
    anchor += f' data-seconds="{e(c["seconds"])}"' if c.get("seconds") else ""
    return (f'<article class="scene scene-offer"{anchor}><div class="scene-side">{words}</div>'
            f'<div class="scene-art">{art}</div></article>')


def under(d) -> str:
    p = d.get("player")
    loop = "".join(f'<li data-step="{e(k)}"><a href="#step-{e(k)}"><b>{e(n)}</b><span>{e(line)}</span></a>'
                   f'<i class="loop-fill" aria-hidden="true"></i></li>' for k, n, line in d["steps"])
    body, ringed, total = "", False, 0
    STEP_NAMES.update({k: n for k, n, _ in d["steps"]})
    PRODUCT_IMAGES.update(d.get("product_images") or {})
    for k, n, line in d["steps"]:
        pic = (d.get("step_images") or {}).get(k)
        if pic:
            clip = (f'<video src="{e(pic["video"])}" poster="{e(pic["image"])}" autoplay muted loop playsinline '
                    f'preload="metadata" aria-hidden="true"></video>') if pic.get("video") else ""
            body += (f'<figure class="step-img" data-step="{e(k)}"><img src="{e(pic["image"])}" alt="{e(pic["image_alt"])}" loading="lazy" '
                     f'style="object-position:{e(pic.get("focus", "50% 50%"))}">{clip}</figure>')
        body += f'<div class="step-head" id="step-{e(k)}" data-step="{e(k)}"><b>{e(n)}</b><p>{e(line)}</p></div>'
        for f in d["plays"]:
            if f.get("step") == k:
                html_, has_ring = scene(d, k, f)
                body += html_
                ringed = ringed or has_ring
                total += 1
    if d.get("closing"):
        body += closing(d)
        total += 1
    # The stage: without a `player` block in the YAML, the plays stay a plain list.
    attrs, bar = "", ""
    if p:
        attrs = (f' id="loop-player" data-player data-seconds="{e(p["seconds"])}" role="region" '
                 + (f'data-loop-to="{e(p["loop_to"])}" ' if p.get("loop_to") else "")
                 + f'aria-label="{e(p["label"])}"')
        bar = (f'<div class="stage-bar" hidden>'
               f'<button type="button" class="sb-btn sb-prev" aria-label="{e(p["prev"])}">{ARROW_L}</button>'
               f'<button type="button" class="sb-btn sb-pause" aria-label="{e(p["pause"])}" '
               f'data-pause="{e(p["pause"])}" data-play="{e(p["play"])}">{PAUSE}</button>'
               f'<button type="button" class="sb-btn sb-next" aria-label="{e(p["next"])}">{ARROW_R}</button>'
               f'<p class="sb-count" aria-hidden="true"><b>1</b><span>/ {total}</span></p></div>')
    loop_back = "" if ringed or not d.get("loop_back") else f'<p class="loop-back">{e(d["loop_back"])}</p>'
    b = d.get("built")
    built = ""
    if b:
        tools = ' <span class="sep">/</span> '.join(f'<span class="w">{e(t)}</span>' for t in b.get("tools", []))
        built = (f'<div class="built{" built-img" if b.get("image") else ""}">'
                 + (f'<img src="{e(b["image"])}" alt="{e(b.get("image_alt", ""))}" loading="lazy">' if b.get("image") else "")
                 + f'<div class="built-head"><p class="marker">{e(b["label"])}</p><p class="built-text">{e(b["text"])}</p></div>'
                 + (f'<p class="built-tools">{tools}</p>' if b.get("tools") else "") + cap(b, "p") + "</div>")
    return f"""<section class="under" id="{e(d["id"])}">
<svg class="flow flow-down" viewBox="0 0 1440 260" preserveAspectRatio="none" aria-hidden="true">
<path d="M0 2H360C640 2 560 236 900 236H1440"/></svg>
<div class="under-head"><p class="marker">{e(d["marker"])}</p><h2 class="fit" data-fit>{e(d["title"])}</h2>
<p class="intro">{e(d["intro"])}</p></div>
<div class="player"{attrs}>
<nav class="loop" aria-label="{e(d["steps_label"])}"><ol style="--steps:{len(d["steps"])}">{loop}</ol></nav>
<div class="scenes">{body}</div>
{bar}</div>
{loop_back}
{built}
<svg class="flow flow-up" viewBox="0 0 1440 260" preserveAspectRatio="none" aria-hidden="true">
<path d="M0 30H380C700 30 640 258 1000 258H1440"/></svg>
</section>"""


def results(d) -> str:
    lead = d["lead"]
    rows = "".join(f'<li><b>{e(fig)}</b><p>{e(lab)}</p><span>{e(who)}</span></li>' for fig, lab, who in d["rows"])
    return f'''<section class="results" id="{e(d["id"])}">
<h2 class="marker">{e(d["marker"])}</h2>
<div class="lead-fig"><b class="fit" data-fit>{e(lead["figure"])}</b>
<div><p>{e(lead["label"])}</p><span>{e(lead["who"])}</span></div></div>
<ol class="ledger">{rows}</ol>
<p class="fine">{e(d["note"])}</p>
</section>'''


def operate(d) -> str:
    """How we operate: what makes us different, beside a change log that ties each change to its result."""
    ways = "".join(f"<li><h3>{e(t)}</h3><p>{e(x)}</p></li>" for t, x in d["ways"])
    g = d["log"]
    rows = "".join(f'<li><time>{e(when)}</time><span>{e(what)}</span><b>{e(result)}</b></li>'
                   for when, what, result in g["rows"])
    return f'''<section class="operate" id="{e(d["id"])}">
<div class="operate-head"><p class="marker">{e(d["marker"])}</p><h2>{e(d["title"])}</h2>
<p class="intro">{e(d["intro"])}</p></div>
<ul class="ways">{ways}</ul>
<figure class="art art-log"><div class="panel">
<header class="panel-head"><div><p class="panel-k">{e(g["heading"])}</p><p class="panel-t">{e(g["brand"])}</p></div>
<p class="panel-k">{e(g["period"])}</p></header>
<p class="log-cols"><span>{e(g["cols"][0])}</span><span>{e(g["cols"][1])}</span><span>{e(g["cols"][2])}</span></p>
<ul class="log">{rows}</ul>
{flag(g["annotation"])}</div>
{cap(g)}</figure>
</section>'''


def analysis(d) -> str:
    f = d["form"]
    return f'''<section class="analysis" id="{e(d["id"])}">
<img src="{e(d["image"])}" alt="{e(d["image_alt"])}" loading="lazy">
<div class="analysis-in">
<h2><span>{e(d["line1"])}.</span><span>{e(d["line2"])}.</span></h2>
<div class="analysis-copy"><p>{e(d["text"])}</p><p class="terms">{e(d["terms"])}</p></div>
<form class="ask" novalidate>
<label><span>{e(f["brand_label"])}</span><input name="brand" type="text" placeholder="{e(f["brand_hint"])}" autocomplete="organization" required></label>
<label><span>{e(f["email_label"])}</span><input name="email" type="email" placeholder="{e(f["email_hint"])}" autocomplete="email" required></label>
<label><span>{e(f["site_label"])}</span><input name="site" type="text" placeholder="{e(f["site_hint"])}" autocomplete="url"></label>
<button type="submit">{e(f["button"])}</button>
<p class="fine">{e(f["fine"])}</p><p class="mock" role="status" hidden>{e(f["mock_note"])}</p>
</form></div></section>'''


def faq(d) -> str:
    """Questions and answers, always open, so they read without any script."""
    items = "".join(f'<div><h3>{e(i["q"])}</h3><p>{e(i["a"])}</p></div>' for i in d["items"])
    pic = (f'<figure class="faq-photo"><img src="{e(d["image"])}" alt="{e(d.get("image_alt", ""))}" loading="lazy" '
           f'decoding="async" style="object-position:{e(d.get("focus", "50% 50%"))}"></figure>') if d.get("image") else ""
    return f'''<section class="faq" id="{e(d["id"])}">
<div class="faq-side"><h2 class="sec-h">{e(d["title"])}</h2>{pic}</div>
<div class="faq-list">{items}</div>
</section>'''


def faq_data(d) -> str:
    """The same questions as FAQPage data for search engines."""
    data = {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": i["q"],
                            "acceptedAnswer": {"@type": "Answer", "text": i["a"]}} for i in d["items"]]}
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def about(d) -> str:
    copy = "".join(f"<p>{e(p)}</p>" for p in d["copy"])
    facts = "".join(f"<li><b>{e(n)}</b> {e(t)}</li>" for n, t in d["facts"])
    inds = d.get("industries")
    line = ""
    if inds:  # the old inline list; the industries now have their own scrolling strip (industries())
        run = ", ".join(inds[:-1]) + " and " + inds[-1]
        line = f'<p class="inds">{e(d.get("industries_lead", ""))} {e(run)}.</p>'
    return f'''<section class="about{" has-photo" if d.get("image") else ""}" id="{e(d["id"])}">{backdrop(d)}
<h2>{e(d["lead"])}</h2>
<div class="about-copy">{copy}<ul class="facts">{facts}</ul></div>
{line}</section>'''


def backdrop(d) -> str:
    """A section's photo behind its content: decorative, so no alt text; the CSS darkens and fades it."""
    if not d.get("image"):
        return ""
    return (f'<img class="sec-photo" src="{e(d["image"])}" alt="" loading="lazy" decoding="async" '
            f'style="object-position:{e(d.get("focus", "50% 50%"))}">')


def industries(d) -> str:
    """One line of industry names that scrolls sideways on its own. The list is written twice so the loop
    has no seam; the second copy is hidden from screen readers."""
    items = "".join(f"<li>{e(x)}</li>" for x in d["list"])
    return f'''<section class="inds-strip{" has-photo" if d.get("image") else ""}" aria-label="{e(d["label"])}">{backdrop(d)}
<p class="marker">{e(d["label"])}</p>
<div class="marquee"><ul class="mq-track">{items}</ul><ul class="mq-track" aria-hidden="true">{items}</ul></div>
</section>'''



def footer(d, base="") -> str:
    """The footer. On the homepage it carries the conversation form and the video; on the other pages
    (base "./") it's the picture, the title as a link to that form, the email and the links."""
    rel = ' rel="noopener"'
    links = "".join(f'<a href="{e(h)}"{rel if h.startswith("http") else ""}>{e(t)}</a>' for t, h in d["links"])
    video = (f'<video src="{e(d["video"])}" poster="{e(d["photo"])}" autoplay muted loop playsinline '
             f'preload="metadata" aria-hidden="true"></video>') if d.get("video") and not base else ""
    # With a `form`, the footer is where the conversation starts: the title, a few lines and the form
    # sit on the footer's picture, with the email and links underneath. The form posts to the form relay
    # (work\website\form-relay\form-relay.gs); the page shows "sent" only when the relay confirms it.
    f = None if base else d.get("form")
    talk = ""
    head = (f'<h2><a href="{e(at("#" + d["id"], base))}">{e(d["title"])}</a></h2>' if base and d.get("id")
            else f'<h2>{e(d["title"])}</h2>')
    if f:
        head = ""
        talk = f'''<div class="foot-talk"><div class="talk-copy"><h2>{e(d["title"])}</h2><p>{e(d["intro"])}</p></div>
<form class="ask talk-form" data-endpoint="{e(f.get("endpoint", ""))}" data-to="{e(d["email"])}" data-event="{e(f.get("analytics_event", ""))}" data-source="{e(f.get("lead_source", ""))}" data-conversion="{e(f.get("ads_conversion", ""))}">
<label><span>{e(f["name_label"])}</span><input name="name" type="text" placeholder="{e(f["name_hint"])}" autocomplete="name" required maxlength="120"></label>
<label><span>{e(f["email_label"])}</span><input name="email" type="email" placeholder="{e(f["email_hint"])}" autocomplete="email" required maxlength="200"></label>
<label class="wide"><span>{e(f["brand_label"])}</span><input name="brand" type="text" placeholder="{e(f["brand_hint"])}" autocomplete="organization" required maxlength="120"></label>
<label class="wide"><span>{e(f["grow_label"])}</span><textarea name="message" rows="3" placeholder="{e(f["grow_hint"])}" maxlength="2000"></textarea></label>
<label class="hp" aria-hidden="true">Company<input name="company" tabindex="-1" autocomplete="off"></label>
<div class="talk-send"><button type="submit">{e(f["button"])}</button><p class="fine">{f["fine"]}</p></div>
<p class="talk-err" role="alert" hidden>{f["error"]}</p>
<div class="talk-ok" role="status" hidden><h3>{e(f["success_title"])}</h3><p>{f["success"]}</p></div></form></div>'''
    anchor = f' id="{e(d["id"])}"' if d.get("id") and not base else ""
    return f"""<footer class="foot"{anchor}>
<div class="foot-photo{" foot-photo-talk" if f else ""}"><img src="{e(d["photo"])}" alt="{e(d["photo_alt"])}" loading="lazy">{video}
{talk}<div class="foot-top">{head}
<a class="mail" href="mailto:{e(d["email"])}?subject=New%20project">{e(d["email"])}</a>
<nav aria-label="Footer">{links}</nav></div></div>
<div class="wordmark{' wordmark-' + e(d["word_color"]) if d.get("word_color") else ''}" aria-hidden="true"><span class="fit" data-fit{'' if d.get("word_color") else f''' style="background-image:url('{e(d["texture"])}')"'''}>{e(d["word1"])}{e(d["word2"])}</span></div>
<p class="legal">{e(d["legal"])}</p></footer>"""
