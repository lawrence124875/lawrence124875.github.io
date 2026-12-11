#!/usr/bin/env python3
"""Build the static site into _site/.

- Copies existing hand-written pages (index.html, tarot-cards/, terms/, app-ads.txt ...) as-is.
- Renders src/content/<lang>/<app>/<slug>.md into /<lang>/<app>/<slug>/index.html.
- Renders a home page per language at /<lang>/.
- Writes sitemap.xml and robots.txt.

Add a language: add src/langs/<lang>.json ("order" sets its place in the language list) and write articles under src/content/<lang>/.
Articles in different languages are paired by the same <app>/<slug> path (used for hreflang).
"""
import html
import json
import shutil
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "_site"
BASE = "https://lawrence124875.github.io"
DEFAULT_LANG = "en"
APP_ORDER = ["qimen", "iching", "tarot", "english"]
PLAY = {
    "qimen": "https://play.google.com/store/apps/details?id=com.lclab.qimen",
    "iching": "https://play.google.com/store/apps/details?id=com.lclab.qiangua",
    "tarot": "https://play.google.com/store/apps/details?id=com.lclab.tarot",
    "english": "https://play.google.com/store/apps/details?id=tw.bcc.englishapp",
}
REFLECTION_APPS = {"qimen", "iching", "tarot"}
APP_CATEGORY = {"qimen": "LifestyleApplication", "iching": "LifestyleApplication", "tarot": "LifestyleApplication", "english": "EducationalApplication"}
PUBLISHER = {"@type": "Organization", "name": "LC Lab", "url": f"{BASE}/"}
# Google Play store-page language (hl=) per site language.
PLAY_HL = {"zh-TW": "zh-TW", "zh-CN": "zh-CN", "pt": "pt-BR"}


def play(app, lang, medium="home", content=""):
    """Store link with page language and an install referrer (UTM), so Play Console
    acquisition reports show which page and language each install came from.
    utm_campaign = language, utm_medium = home | landing | article, utm_content = article slug."""
    utm = f"utm_source%3Dlclab_site%26utm_medium%3D{medium}%26utm_campaign%3D{lang}"
    if content:
        utm += f"%26utm_content%3D{content}"
    return f"{PLAY[app]}&hl={PLAY_HL.get(lang, lang)}&referrer={utm}"
# Paths at the repo root that are not part of the published site.
SKIP = {".git", ".github", "_site", "src", "tools", "build.py", "HANDOFF.md", "README.md", ".gitignore"}

LANGS = dict(sorted(
    ((p.stem, json.loads(p.read_text(encoding="utf-8"))) for p in (SRC / "langs").glob("*.json")),
    key=lambda kv: kv[1].get("order", 999)))
CSS = (SRC / "style.css").read_text(encoding="utf-8")
esc = html.escape


def parse(path):
    """Front matter (key: value lines between ---) + Markdown body."""
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---"):
        head, body = text[3:].split("\n---", 1)
        for line in head.strip().splitlines():
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip("\"")
        text = body
    for key in ("title", "description"):
        if not meta.get(key):
            sys.exit(f"{path}: missing '{key}' in front matter")
    meta["order"] = int(meta.get("order", 99))
    # Optional "apps: iching, tarot" adds a download button for each listed app.
    meta["apps"] = [a.strip() for a in meta.get("apps", "").split(",") if a.strip()]
    meta["body"] = text.strip()
    return meta


def load_articles():
    arts = {}  # (lang, app, slug) -> meta
    for lang in LANGS:
        for p in sorted((SRC / "content" / lang).glob("*/*.md")):
            app, slug = p.parent.name, p.stem
            if app not in PLAY:
                sys.exit(f"{p}: unknown app folder '{app}'")
            arts[(lang, app, slug)] = meta = parse(p)
            if any(a not in PLAY for a in meta["apps"]):
                sys.exit(f"{p}: unknown app in 'apps'")
    return arts


def url(lang, app=None, slug=None):
    return f"{BASE}/{lang}/" + (f"{app}/{slug}/" if slug else "")


def x_default(variants):
    """English if available, otherwise the first language in site order (articles not yet in English)."""
    return variants.get(DEFAULT_LANG) or next(iter(variants.values()))


def alternates(variants):
    """variants: {lang: absolute url}"""
    tags = [f'<link rel="alternate" hreflang="{l}" href="{u}">' for l, u in variants.items()]
    if variants:
        tags.append(f'<link rel="alternate" hreflang="x-default" href="{x_default(variants)}">')
    return "\n".join(tags)


def lang_switch(lang, variants):
    links = [f'<a href="{u}" hreflang="{l}" lang="{LANGS[l]["html_lang"]}">{esc(LANGS[l]["lang_name"])}</a>'
             for l, u in variants.items() if l != lang]
    return f'<nav class="langs" aria-label="{esc(LANGS[lang]["other_langs"])}">{" · ".join(links)}</nav>' if links else ""


def app_ld(lang, app):
    a = LANGS[lang]["apps"][app]
    return {"@type": "MobileApplication", "name": f"{a['name']} ({a['sub']})", "description": a["pitch"],
            "operatingSystem": "Android", "applicationCategory": APP_CATEGORY[app], "url": PLAY[app],
            "installUrl": PLAY[app], "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "publisher": PUBLISHER}


def json_ld(data):
    """Structured data for search engines and AI answer engines."""
    text = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False, separators=(",", ":"))
    text = text.replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def page(lang, title, description, canonical, variants, body, ld="", og="home"):
    t = LANGS[lang]
    if not (ROOT / "og" / f"{og}.png").exists():  # no preview image for this app yet
        og = "home"
    return f"""<!DOCTYPE html>
<html lang="{t['html_lang']}" dir="{t.get('dir', 'ltr')}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{canonical}">
{alternates(variants)}
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:type" content="website">
<meta property="og:image" content="{BASE}/og/{og}.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{ld}
<style>{CSS}</style>
</head>
<body>
<header class="top"><a class="brand" href="/{lang}/">{esc(t['site_name'])}</a>{lang_switch(lang, variants)}</header>
<main>
{body}
</main>
<footer>LC Lab © 2026 · <a href="/">lawrence124875.github.io</a></footer>
</body>
</html>
"""


def cta(lang, app, slug=""):
    t = LANGS[lang]
    a = t["apps"][app]
    return f"""<aside class="cta">
<p class="cta-title">{esc(t['download_cta'].format(app=a['name']))}</p>
<p>{esc(a['pitch'])}</p>
<p>{esc(a['first_step'])}</p>
<a class="btn" href="{play(app, lang, "article", slug)}" rel="noopener">{esc(t['download'])}</a>
</aside>"""


def article_list(lang, items):
    return "<ul class=\"list\">" + "".join(
        f'<li><a href="/{lang}/{app}/{slug}/">{esc(m["title"])}</a></li>' for app, slug, m in items) + "</ul>"


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for p in ROOT.iterdir():
        if p.name in SKIP or p.name in LANGS:
            continue
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, OUT / p.name)

    arts = load_articles()
    md = markdown.Markdown(extensions=["tables", "sane_lists"])
    sitemap = []  # (loc, {lang: url})
    llms = {}  # lang -> [(title, url, description)]
    by_lang_app = {}
    for (lang, app, slug), m in arts.items():
        by_lang_app.setdefault((lang, app), []).append((app, slug, m))
    for items in by_lang_app.values():
        items.sort(key=lambda x: (x[2]["order"], x[1]))

    for (lang, app, slug), m in arts.items():
        t = LANGS[lang]
        variants = {l: url(l, app, slug) for l in LANGS if (l, app, slug) in arts}
        md.reset()
        content = md.convert(m["body"])
        top_note = f'<p class="note">{esc(t["reflection_note"])}</p>' if app in REFLECTION_APPS else ""
        source_note = f'<p class="note">{esc(t["ngsl_note"])}</p>' if "NGSL" in m["body"] else ""
        related = [x for x in by_lang_app[(lang, app)] if x[1] != slug]
        body = f"""<article>
<p class="crumb"><a href="/{lang}/">{esc(t['back_home'])}</a> {'‹' if t.get('dir') == 'rtl' else '›'} <a href="/{lang}/{app}/">{esc(t['apps'][app]['name'])}</a></p>
<h1>{esc(m['title'])}</h1>
<p class="summary"><strong>{esc(t['summary'])}{'：' if lang.startswith(('zh', 'ja')) else ':'}</strong> {esc(m['description'])}</p>
{top_note}
{content}
{source_note}
{"".join(cta(lang, a, slug) for a in (m["apps"] or [app]))}
</article>
""" + (f"<section><h2>{esc(t['related'])}</h2>{article_list(lang, related)}</section>" if related else "")
        out = OUT / lang / app / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        ld = json_ld({"@graph": [
            {"@type": "Article", "headline": m["title"], "description": m["description"], "inLanguage": t["html_lang"],
             "url": variants[lang], "mainEntityOfPage": variants[lang], "author": PUBLISHER, "publisher": PUBLISHER,
             "about": app_ld(lang, app)},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": t["back_home"], "item": url(lang)},
                {"@type": "ListItem", "position": 2, "name": t["apps"][app]["name"], "item": f"{url(lang)}{app}/"},
                {"@type": "ListItem", "position": 3, "name": m["title"], "item": variants[lang]}]}]})
        out.write_text(page(lang, m["title"], m["description"], variants[lang], variants, body, ld, app), encoding="utf-8")
        llms.setdefault(lang, []).append((m["title"], variants[lang], m["description"]))
        sitemap.append((variants[lang], variants))

    for lang, t in LANGS.items():
        for app in APP_ORDER:
            if app not in t["apps"]:  # app not yet introduced in this language
                continue
            a = t["apps"][app]
            title = f"{a['name']}｜{a['sub']}" if lang.startswith("zh") or lang == "ja" else f"{a['name']} – {a['sub']}"
            note = f'<p class="note">{esc(t["reflection_note"])}</p>' if app in REFLECTION_APPS else ""
            items = by_lang_app.get((lang, app), [])
            body = f"""<p class="crumb"><a href="/{lang}/">{esc(t['back_home'])}</a></p>
<h1>{esc(a['name'])} <span class="sub">{esc(a['sub'])}</span></h1>
<p class="lead">{esc(a['pitch'])}</p>
{note}
<p>{esc(a['first_step'])}</p>
<a class="btn" href="{play(app, lang, "landing")}" rel="noopener">{esc(t['download'])}</a>
""" + (f"<section><h2>{esc(t['articles'])}</h2>{article_list(lang, items)}</section>" if items else "")
            variants = {l: f"{url(l)}{app}/" for l in LANGS if app in LANGS[l]["apps"]}
            ld = json_ld({"@graph": [app_ld(lang, app), {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": t["back_home"], "item": url(lang)},
                {"@type": "ListItem", "position": 2, "name": a["name"], "item": variants[lang]}]}]})
            out = OUT / lang / app / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(lang, title, a["pitch"], variants[lang], variants, body, ld), encoding="utf-8")
            sitemap.append((variants[lang], variants))
            llms.setdefault(lang, []).insert(0, (title, variants[lang], a["pitch"]))
        cards = []
        for app in APP_ORDER:
            if app not in t["apps"]:  # app not yet introduced in this language
                continue
            a = t["apps"][app]
            items = by_lang_app.get((lang, app), [])
            cards.append(f"""<section class="card" id="{app}">
<h2><a href="/{lang}/{app}/">{esc(a['name'])}</a> <span class="sub">{esc(a['sub'])}</span></h2>
<p>{esc(a['pitch'])}</p>
{article_list(lang, items) if items else ''}
<a class="btn" href="{play(app, lang)}" rel="noopener">{esc(t['download'])}</a>
</section>""")
        body = f"<h1>{esc(t['site_name'])}</h1>\n<p class=\"lead\">{esc(t['home_lead'])}</p>\n" + "\n".join(cards)
        variants = {l: url(l) for l in LANGS}
        out = OUT / lang / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        ld = json_ld({"@graph": [
            {"@type": "WebSite", "name": t["site_name"], "url": variants[lang], "inLanguage": t["html_lang"],
             "description": t["home_description"], "publisher": PUBLISHER},
            *(app_ld(lang, app) for app in APP_ORDER if app in t["apps"])]})
        out.write_text(page(lang, t["home_title"], t["home_description"], variants[lang], variants, body, ld), encoding="utf-8")
        sitemap.append((variants[lang], variants))

    static = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*.html")
                    if p.relative_to(OUT).parts[0] not in LANGS)
    sitemap[:0] = [(f"{BASE}/" + s.removesuffix("index.html"), {}) for s in static]
    entries = []
    for loc, variants in sitemap:
        alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{u}"/>' for l, u in variants.items())
        if variants:
            alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{x_default(variants)}"/>'
        entries.append(f"  <url>\n    <loc>{loc}</loc>{alts}\n  </url>")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(entries) + "\n</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    write_llms(llms)
    (OUT / ".nojekyll").write_text("")

    counts = {l: sum(1 for k in arts if k[0] == l) for l in LANGS}
    print(f"Built {len(arts)} articles {counts}, {len(LANGS)} home pages, sitemap with {len(sitemap)} URLs")


def write_llms(llms):
    """llms.txt (llmstxt.org): a plain summary so AI assistants can cite the site and the apps."""
    en = LANGS[DEFAULT_LANG]
    lines = [f"# {en['site_name']}", "", f"> {en['home_description']}", "",
             "Free Android apps by LC Lab. I Ching and tarot content is for self-reflection and entertainment.", "",
             "## Apps"]
    for app in APP_ORDER:
        if app not in en["apps"]:
            continue
        a = en["apps"][app]
        lines.append(f"- [{a['name']} ({a['sub']})]({PLAY[app]}): {a['pitch']}")
    for lang in [DEFAULT_LANG] + [l for l in LANGS if l != DEFAULT_LANG]:
        if lang in llms:
            lines += ["", f"## {LANGS[lang]['lang_name']} ({lang})"]
            lines += [f"- [{title}]({u}): {d}" for title, u, d in llms[lang]]
    (OUT / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
