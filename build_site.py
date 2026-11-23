r"""Build hypordigital.com's pages from their YAML files.

    python build_site.py

The YAML files are the source, and this script never writes one, so your edits always win:
- index.yaml is the homepage (the "Undercurrent" design, live since 11/22/2026). Its `nav:` and `footer:`
  are also the top bar and footer of every other page. home.py draws its sections.
- site.yaml holds the business details search engines read and the Google tags every page loads.
- privacy.yaml, terms.yaml, social.yaml, keyword-research.yaml and google-access.yaml are one page each.

site.css (the look) and site.js (the motion, the stage and the form) are inlined into every page; docs.css
is added on the pages other than the homepage. The fonts are served from fonts/ beside this file. A page
that changes is moved to Legacy Versions/<stamp>/ before the new one is written. The script also writes
sitemap.xml and robots.txt.

The old site (the HyporPlum look) is kept whole in work\website\site-themes\HyporPlum\ and as the Git tag
`hyporplum` in the website repo.

Icons: an `icon:` in google-access.yaml names one of the ICONS below.
"""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from html import escape
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import home  # noqa: E402

LEGACY = "Legacy Versions"
STAMP = datetime.now().strftime("%Y-%m-%d_%H%M")

# Self-hosted fonts (OFL, latin subsets, variable weight; the licenses are beside them in fonts/). The two
# the first screen needs are preloaded.
FONT_FACES = """@font-face{font-family:'Big Shoulders Display';font-style:normal;font-weight:500 900;font-display:swap;src:url(fonts/big-shoulders-display-latin.woff2) format('woff2')}
@font-face{font-family:'Hanken Grotesk';font-style:normal;font-weight:400 700;font-display:swap;src:url(fonts/hanken-grotesk-latin.woff2) format('woff2')}
@font-face{font-family:'Newsreader';font-style:normal;font-weight:400 600;font-display:swap;src:url(fonts/newsreader-latin.woff2) format('woff2')}
@font-face{font-family:'Newsreader';font-style:italic;font-weight:400 600;font-display:swap;src:url(fonts/newsreader-italic-latin.woff2) format('woff2')}
"""
FONTS = ('<link rel="preload" href="fonts/big-shoulders-display-latin.woff2" as="font" type="font/woff2" crossorigin>'
         '<link rel="preload" href="fonts/hanken-grotesk-latin.woff2" as="font" type="font/woff2" crossorigin>')

# 24x24 line icons, drawn with stroke="currentColor".
ICONS = {
    "ads": '<path d="M4 18V9m6 9V5m6 13v-6m4 6H2"/>',
    "web": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 6.5h.01M10 6.5h.01"/>',
    "systems": '<circle cx="12" cy="12" r="3"/><circle cx="4" cy="5" r="2"/><circle cx="20" cy="5" r="2"/>'
               '<circle cx="4" cy="19" r="2"/><circle cx="20" cy="19" r="2"/>'
               '<path d="M5.5 6.5 9.8 10M18.5 6.5 14.2 10M5.5 17.5l4.3-3.5M18.5 17.5l-4.3-3.5"/>',
    "brand": '<path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z"/>',
    "data": '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "box": '<path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z"/><path d="M3 7.5 12 12l9-4.5M12 12v9"/>',
    "price": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.5"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "ai": '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4M10 10h4v4h-4z"/>',
    "table": '<rect x="2" y="7" width="20" height="9" rx="1.5"/><circle cx="6" cy="11.5" r="1"/>'
             '<circle cx="15" cy="10" r="1"/><path d="M5 16v4m14-4v4"/>',
    "joystick": '<circle cx="12" cy="6" r="3"/><path d="M12 9v6"/><rect x="4" y="15" width="16" height="6" rx="2"/>',
    "ball": '<circle cx="12" cy="12" r="9"/><circle cx="9" cy="8" r=".8"/><circle cx="14" cy="9" r=".8"/>'
            '<circle cx="8" cy="13" r=".8"/><circle cx="13" cy="14" r=".8"/><circle cx="16.5" cy="13" r=".8"/>'
            '<circle cx="11" cy="17.5" r=".8"/>',
    "store": '<path d="M4 9h16l-1.5-5h-13zM5 9v11h14V9"/><path d="M10 20v-6h4v6"/>',
    "gem": '<path d="M6 3h12l4 6-10 12L2 9z"/><path d="M2 9h20M9 3l-1 6 4 12 4-12-1-6"/>',
    "medical": '<rect x="3" y="3" width="18" height="18" rx="4"/><path d="M12 8v8m-4-4h8"/>',
    "cart": '<circle cx="9" cy="20" r="1.5"/><circle cx="18" cy="20" r="1.5"/><path d="M2 3h3l2.7 12.4h11.6L22 7H6.3"/>',
    "camera": '<path d="M3 8h4l2-3h6l2 3h4v12H3z"/><circle cx="12" cy="13.5" r="3.5"/>',
    "chart": '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-7"/><path d="M16 7h4v4"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>',
}


def icon(name, cls="ico") -> str:
    if not name:
        return ""
    paths = ICONS.get(name)
    if paths is None:
        print(f"  note: no icon named '{name}', left it out")
        return ""
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


def a(s) -> str:
    """Attribute value."""
    return escape(str(s), quote=True)


def link(label, href, cls="") -> str:
    ext = href.startswith("http")
    rel = ' rel="noopener" target="_blank"' if ext else ""
    arrow = '<span class="arrow" aria-hidden="true">→</span>' if "btn" in cls else ""
    klass = f' class="{cls}"' if cls else ""
    return f'<a{klass} href="{a(href)}"{rel}>{label}{arrow}</a>'


def buttons(items) -> str:
    out = []
    for it in items or []:
        label, href = it[0], it[1]
        kind = it[2] if len(it) > 2 else ""
        out.append(link(label, href, f"btn {kind}".strip()))
    return f'<div class="actions">{"".join(out)}</div>'


def paras(body) -> str:
    """A body is a list of paragraphs; a nested list becomes bullets."""
    out = []
    for item in body or []:
        if isinstance(item, list):
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in item) + "</ul>")
        else:
            out.append(f"<p>{item}</p>")
    return "".join(out)


def head_of(b) -> str:
    return f' id="{a(b["id"])}"' if b.get("id") else ""


def band_head(b, center=False) -> str:
    intro = f'<p class="intro">{b["intro"]}</p>' if b.get("intro") else ""
    cls = "band-head center" if center else "band-head"
    return (f'<div class="{cls}"><p class="kicker">{b["kicker"]}</p>'
            f'<h2>{b["title"]}</h2>{intro}</div>')


def access_guide(b, site):
    """Animated how-to over real screenshots: one tab per Google service, a pointer that moves to each click and a
    ring around it, a ripple when it clicks, the step list under it, and a thank-you card with the logo after the last
    step (`thanks:`). A step can zoom in on its target (zoom: 2). Screenshot coordinates are in the capture's own pixels (`size`) and turn
    into percentages here, so the overlay stays on target at any width."""
    W, H = b.get("size", [1568, 778])
    pct = lambda v, d: f"{v / d * 100:.3f}%"  # noqa: E731
    email = escape(b["email"])
    th = b.get("thanks") or {}
    w1, w2 = site.get("wordmark", [site["name"], ""])
    end_card = (f'<div class="g-end" hidden><img src="{a(site.get("icon", site["logo"]))}" alt="" width="72" height="72">'
                f'<span class="g-end-mark">{escape(w1)}<span class="w2">{escape(w2)}</span></span>'
                f'<p class="g-end-title">{th.get("title", "Thank you")}</p>'
                + (f'<p class="g-end-text">{th["text"]}</p>' if th.get("text") else "") + '</div>')
    tabs, panels = [], []
    for n, s in enumerate(b["services"]):
        sid = a(s["id"])
        sel = "true" if n == 0 else "false"
        tabs.append(f'<button role="tab" id="tab-{sid}" aria-controls="p-{sid}" aria-selected="{sel}" '
                    f'data-for="{sid}">{icon(s.get("icon"))}<span>{escape(s["name"])}</span></button>')
        steps_data, items = [], []
        for i, st in enumerate(s["steps"], 1):
            x, y, w, h = st["box"]
            px, py = st.get("at", [x + w / 2, y + h / 2])
            steps_data.append({"img": st["image"], "box": [pct(x, W), pct(y, H), pct(w, W), pct(h, H)],
                               "at": [pct(px, W), pct(py, H)], "zoom": st.get("zoom", 1),
                               "label": st.get("label", "")})
            items.append(f'<li><button type="button" data-step="{i - 1}"><span class="n">{i}</span>'
                         f'<span>{st["text"]}</span></button></li>')
        first = s["steps"][0]
        note = f'<p class="g-note">{s["note"]}</p>' if s.get("note") else ""
        panels.append(
            f'<div class="g-panel" role="tabpanel" id="p-{sid}" aria-labelledby="tab-{sid}"'
            f'{"" if n == 0 else " hidden"} data-steps="{a(json.dumps(steps_data))}">'
            f'<div class="g-head"><h3>{escape(s["name"])}</h3>'
            f'<p class="g-meta"><span>Access level: <strong>{escape(s["level"])}</strong></span>'
            f'<span>About {escape(str(s["minutes"]))} minute{"" if str(s["minutes"]) == "1" else "s"}</span>'
            + (f'<a href="{a(s["help"])}" rel="noopener" target="_blank">Google\'s help page</a>' if s.get("help") else "")
            + f'</p></div>'
            f'<div class="g-body"><figure class="g-player">'
            f'<div class="g-screen"><div class="g-stage"><img src="{a(first["image"])}" alt="" width="1568" height="{round(1568 * H / W)}" '
            f'loading="{"eager" if n == 0 else "lazy"}">'
            f'<span class="g-ring" aria-hidden="true"></span><span class="g-click" aria-hidden="true"></span><span class="g-tag" aria-hidden="true" hidden></span>'
            f'<svg class="g-pointer" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 2l15 10-7 1.5L8.5 21z"/></svg>'
            f'</div>{end_card}</div>'
            f'<figcaption class="g-controls"><button type="button" class="g-prev" aria-label="Previous step">'
            f'<span aria-hidden="true">‹</span></button>'
            f'<button type="button" class="g-play" aria-label="Pause">Pause</button>'
            f'<button type="button" class="g-next" aria-label="Next step"><span aria-hidden="true">›</span></button>'
            f'<span class="g-count" aria-live="polite">Step 1 of {len(s["steps"])}</span></figcaption></figure>'
            f'<ol class="g-steps">{"".join(items)}</ol></div>{note}</div>')
    copy = (f'<div class="g-email"><span class="g-label">The email to add</span><code>{email}</code>'
            f'<button type="button" class="btn primary small g-copy" data-copy="{a(b["email"])}">Copy</button></div>')
    return (f'<section class="band access"{head_of(b)}><div class="wrap">{band_head(b)}{copy}'
            f'<div class="g-tabs" role="tablist" aria-label="Google services">{"".join(tabs)}</div>'
            f'{"".join(panels)}</div></section>{GUIDE_JS}')


GUIDE_JS = """<script>
(function(){
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('.access').forEach(function(root){
    var tabs = root.querySelectorAll('[role=tab]');
    var players = {};
    function player(panel){
      var steps = JSON.parse(panel.dataset.steps), i = 0, timer = null, playing = !reduce;
      var img = panel.querySelector('.g-screen img'), ring = panel.querySelector('.g-ring'),
          ptr = panel.querySelector('.g-pointer'), clk = panel.querySelector('.g-click'),
          stage = panel.querySelector('.g-stage'), tag = panel.querySelector('.g-tag'),
          count = panel.querySelector('.g-count'), end = panel.querySelector('.g-end'),
          N = steps.length + 1,
          play = panel.querySelector('.g-play'), items = panel.querySelectorAll('.g-steps button');
      steps.forEach(function(s){ var p = new Image(); p.src = s.img; });
      function show(n){
        i = (n + N) % N;
        if (i === steps.length) {                       // the end card: logo and thanks
          end.hidden = false; void end.offsetWidth; end.classList.add('on');
          ring.classList.remove('click'); clk.classList.remove('go');
          items.forEach(function(b){ b.classList.remove('on'); b.setAttribute('aria-current', 'false'); });
          count.textContent = 'All done';
          return;
        }
        end.classList.remove('on'); end.hidden = true;
        var s = steps[i];
        if (img.getAttribute('src') !== s.img) img.src = s.img;
        ring.classList.remove('click');
        ring.style.left = s.box[0]; ring.style.top = s.box[1]; ring.style.width = s.box[2]; ring.style.height = s.box[3];
        ptr.style.left = s.at[0]; ptr.style.top = s.at[1];
        clk.style.left = s.at[0]; clk.style.top = s.at[1];
        tag.hidden = !s.label; tag.textContent = s.label || '';
        tag.style.left = s.box[0]; tag.style.top = s.box[1];
        stage.style.transformOrigin = s.at[0] + ' ' + s.at[1];
        stage.style.transform = s.zoom > 1 ? 'scale(' + s.zoom + ')' : '';
        ptr.classList.remove('press'); clk.classList.remove('go');
        setTimeout(function(){
          ring.classList.add('click');
          if (reduce) return;
          void clk.offsetWidth; ptr.classList.add('press'); clk.classList.add('go');
          setTimeout(function(){ ptr.classList.remove('press'); }, 260);
        }, reduce ? 0 : 800);
        items.forEach(function(b, k){ b.classList.toggle('on', k === i); b.setAttribute('aria-current', k === i ? 'step' : 'false'); });
        count.textContent = 'Step ' + (i + 1) + ' of ' + steps.length;
      }
      function tick(){ clearTimeout(timer); if (playing) timer = setTimeout(function(){ show(i + 1); tick(); },
                                                                          i === steps.length ? 4200 : 3600); }
      function setPlay(on){ playing = on; play.textContent = on ? 'Pause' : 'Play'; play.setAttribute('aria-label', on ? 'Pause' : 'Play'); tick(); }
      panel.querySelector('.g-next').onclick = function(){ setPlay(false); show(i + 1); };
      panel.querySelector('.g-prev').onclick = function(){ setPlay(false); show(i - 1); };
      play.onclick = function(){ setPlay(!playing); };
      items.forEach(function(b){ b.onclick = function(){ setPlay(false); show(+b.dataset.step); }; });
      show(0); setPlay(playing);
      return {stop: function(){ setPlay(false); }, start: function(){ show(0); setPlay(!reduce); }};
    }
    function select(id, focus){
      tabs.forEach(function(t){
        var on = t.dataset.for === id, panel = root.querySelector('#p-' + t.dataset.for);
        t.setAttribute('aria-selected', on); t.tabIndex = on ? 0 : -1; panel.hidden = !on;
        if (on) { players[id] = players[id] || player(panel); players[id].start(); if (focus) t.focus(); }
        else if (players[t.dataset.for]) players[t.dataset.for].stop();
      });
    }
    tabs.forEach(function(t, k){
      t.onclick = function(){ select(t.dataset.for); history.replaceState(null, '', '#' + t.dataset.for); };
      t.onkeydown = function(e){
        var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
        if (d) { e.preventDefault(); select(tabs[(k + d + tabs.length) % tabs.length].dataset.for, true); }
      };
    });
    var want = location.hash.slice(1);
    select(Array.prototype.some.call(tabs, function(t){ return t.dataset.for === want; }) ? want : tabs[0].dataset.for);
    var copy = root.querySelector('.g-copy');
    if (copy) copy.onclick = function(){
      navigator.clipboard.writeText(copy.dataset.copy).then(function(){
        copy.textContent = 'Copied'; setTimeout(function(){ copy.textContent = 'Copy'; }, 2000); });
    };
  });
})();
</script>"""


BLOCKS = {"access_guide": access_guide}


def doc_body(pg) -> str:
    """A long-form page: privacy policy, terms, app page."""
    date = f'<p class="date">Last updated {pg["updated"]}</p>' if pg.get("updated") else ""
    secs = "".join(f'<section><h2>{s["title"]}</h2><div class="body">{paras(s["body"])}</div></section>'
                   for s in pg["sections"])
    return (f'<div class="doc"><div class="wrap">'
            f'<header><p class="kicker">{pg.get("kicker", "HyporDigital")}</p><h1>{pg["heading"]}</h1>'
            f'<p class="lede">{pg["lede"]}</p>{date}</header>'
            f'<article class="panel light doc-panel">{secs}</article></div></div>')


# ------------------------------------------------------------------ search engines and tags
def schema(site, desc) -> str:
    """What the business is (ProfessionalService) and the site's name (WebSite), for search engines."""
    url = site["url"]
    business = {
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "@id": url + "/#business",
        "name": site["name"],
        "url": url + "/",
        "logo": f'{url}/{site["logo"]}',
        "image": f'{url}/{site["og_image"]}',
        "email": site["email"],
        "description": desc,
        "address": {"@type": "PostalAddress", "addressLocality": site["locality"],
                    "addressRegion": site["region"], "addressCountry": site["country"]},
        "areaServed": {"@type": "Country", "name": "United States"},
        "founder": {"@type": "Person", "name": site["founder"], "sameAs": [site["linkedin"]]},
        "sameAs": [site["linkedin"]],
        "knowsAbout": site["services_offered"],
    }
    website = {"@context": "https://schema.org", "@type": "WebSite", "name": site["name"], "url": url + "/",
               "publisher": {"@id": url + "/#business"}}
    return "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>'
                   for x in (business, website))


def gtag(site) -> str:
    """The Google tag, placed first in <head> as Google asks."""
    tid = site.get("google_tag")
    if not tid:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={a(tid)}"></script>\n'
            f"<script>window.dataLayer = window.dataLayer || [];function gtag(){{dataLayer.push(arguments);}}"
            f"gtag('js', new Date());gtag('config', '{a(tid)}');</script>\n")


def gtm_head(site) -> str:
    """Google Tag Manager's container, high in <head> as Google asks."""
    cid = site.get("google_tag_manager")
    if not cid:
        return ""
    return ("<script>(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
            "var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;"
            "j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
            f"}})(window,document,'script','dataLayer','{a(cid)}');</script>\n")


def gtm_body(site) -> str:
    """Tag Manager's fallback for browsers without JavaScript, right after <body>."""
    cid = site.get("google_tag_manager")
    if not cid:
        return ""
    return (f'<noscript><iframe src="https://www.googletagmanager.com/ns.html?id={a(cid)}" '
            'height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>\n')


# ------------------------------------------------------------------ pages
def homepage_body(d) -> str:
    """The homepage's sections in order. A section left out of index.yaml is skipped; each photo band in
    `photo_bands:` goes after the section its `after:` names."""
    sections = [
        ("hero", home.hero), ("services", home.services), ("surface", home.surface), ("under", home.under),
        ("results", home.results), ("operate", home.operate), ("industries", home.industries),
        ("analysis", home.analysis), ("faq", home.faq), ("about", home.about)]
    bands = d.get("photo_bands") or []
    known = {k for k, _ in sections}
    for b in bands:
        if b.get("after") not in known:
            print(f"  note: photo band {b.get('image')} names after: {b.get('after')!r}, which isn't a section; left out")
    out = [home.nav(d["nav"]), '<main id="main">']
    for key, draw in sections:
        if d.get(key):
            out.append(draw(d[key]))
            out += [home.photo_band(b) for b in bands if b.get("after") == key]
    out += ["</main>", home.footer(d["footer"])]
    return "".join(out)


def page(site, home_d, pg, css, docs_css, js) -> str:
    url = site["url"]
    is_home = pg["file"] == "index.html"
    path = "" if is_home else pg["file"]
    canonical = f"{url}/{path}"
    meta = home_d["meta"] if is_home else pg
    title = meta["title"]
    desc = " ".join(meta["description"].split())
    if is_home:
        body = homepage_body(home_d)
        ld = schema(site, desc) + (home.faq_data(home_d["faq"]) if home_d.get("faq") else "")
        style, body_cls = css, ""
    else:
        inner = ("".join(BLOCKS[k](v, site) for b in pg["blocks"] for k, v in b.items())
                 if "blocks" in pg else doc_body(pg))
        body = (home.nav(home_d["nav"], base="./") + f'<main id="main" class="doc-main">{inner}</main>'
                + home.footer(home_d["footer"], base="./"))
        ld, style, body_cls = "", css + "\n" + docs_css, ' class="doc-page"'
    return f"""<!doctype html>
<html lang="en-US"><head><meta charset="utf-8">
{gtm_head(site)}{gtag(site)}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{a(desc)}">
<link rel="canonical" href="{a(canonical)}">
<meta name="theme-color" content="{a(site.get("theme_color", "#080b0d"))}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{a(site["name"])}">
<meta property="og:title" content="{a(title)}">
<meta property="og:description" content="{a(desc)}">
<meta property="og:url" content="{a(canonical)}">
<meta property="og:image" content="{a(url + "/" + site["og_image"])}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
{FONTS}
<style>
{FONT_FACES}{style}
</style>
{ld}
</head><body{body_cls}>
{gtm_body(site)}<a class="skip" href="#main">Skip to content</a>
{body}
<div class="grain" aria-hidden="true"></div>
<script>
{js}</script>
</body></html>
"""


# ------------------------------------------------------------------ files
def write(path: Path, text: str) -> bool:
    """Write `text`, moving a different existing file to Legacy Versions/ first."""
    if path.is_file():
        if path.read_text(encoding="utf-8") == text:
            return False
        dest = HERE / LEGACY / STAMP / path.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest))
    path.write_text(text, encoding="utf-8", newline="\n")
    return True


def main() -> int:
    site = yaml.safe_load((HERE / "site.yaml").read_text(encoding="utf-8"))
    css = (HERE / "site.css").read_text(encoding="utf-8")
    docs_css = (HERE / "docs.css").read_text(encoding="utf-8")
    js = (HERE / "site.js").read_text(encoding="utf-8")
    pgs = {}
    for y in sorted(HERE.glob("*.yaml")):
        if y.name == "site.yaml":
            continue
        try:
            pgs[y.name] = yaml.safe_load(y.read_text(encoding="utf-8"))
        except yaml.YAMLError as ex:
            print(f"  FAILED {y.name} doesn't parse, nothing built: {ex}")
            return 1
    home_d = pgs.get("index.yaml")
    if not home_d or home_d.get("file") != "index.html":
        print("  FAILED index.yaml is missing or doesn't say file: index.html")
        return 1
    pages = []
    for name, pg in pgs.items():
        out = HERE / pg["file"]
        changed = write(out, page(site, home_d, pg, css, docs_css, js))
        print(f"  {'built ' if changed else 'same  '} {out.name}")
        pages.append(pg["file"])

    today = datetime.now().strftime("%Y-%m-%d")
    urls = "".join(
        f"<url><loc>{site['url']}/{'' if p == 'index.html' else p}</loc><lastmod>{today}</lastmod></url>"
        for p in sorted(pages, key=lambda p: (p != "index.html", p)))
    write(HERE / "sitemap.xml",
          f'<?xml version="1.0" encoding="UTF-8"?>\n'
          f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    write(HERE / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {site['url']}/sitemap.xml\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
