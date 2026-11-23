# hypordigital.com

The HyporDigital website, served by GitHub Pages.

The YAML files are the source:
- `index.yaml` is the homepage (the Undercurrent design, live since November 22,
  2026). Its `nav:` and `footer:` are also every other page's top bar and footer.
  `home.py` draws its sections.
- `site.yaml` holds the business details search engines read and the Google tags.
- `privacy.yaml`, `terms.yaml`, `social.yaml`, `keyword-research.yaml` and
  `google-access.yaml` each hold one page.

`site.css` (the look) and `site.js` (the motion, the stage and the form) are inlined
into every page, and `docs.css` is added on the pages other than the homepage. The
fonts are served from `fonts/`, the photos from `images/` and the footer video from
`video/`. To change anything, edit the YAML, CSS or JS and rebuild:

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

The homepage form posts to the form relay (`form-relay.gs`, kept outside this folder).
Its address is `endpoint:` under `footer: form:` in `index.yaml`.

The previous design (HyporPlum) is the Git tag `hyporplum` in this repo.
