# hypordigital.com

The HyporDigital website, served by GitHub Pages.

The YAML files are the source. `site.yaml` holds the header, footer and business
details every page shares; `index.yaml`, `privacy.yaml`, `keyword-research.yaml` and
`google-access.yaml`
each hold one page. `site.css` is the stylesheet and `motion.js` the scroll and
pointer motion; both are inlined into every page. To change anything, edit the
YAML, CSS or JS and rebuild:

```bash
python build_site.py
```

That rebuilds every page, `sitemap.xml` and `robots.txt`. Commit the YAML and the
HTML together.

Google's OAuth consent screen links to `privacy.html` and `keyword-research.html`.
Keep those file names, the app name on `keyword-research.html`, and both footer
links, or brand verification breaks. Both pages are kept short and general.

Meta, Pinterest, TikTok and Google link `privacy.html`, `terms.html` and `social.html`
(published November 18, 2026). Meta's data deletion URL is `privacy.html#data-deletion`.
TikTok's sign-in redirect is `connect.html`, which is copied in as built by
`styles\build_page.py` and never built here: the site template adds Google's tag, which
would send the page's one-time code to Google. Keep those file names and the anchor.
