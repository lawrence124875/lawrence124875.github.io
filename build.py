#!/usr/bin/env python3
"""Build the static site into _site/.

- Copies existing hand-written pages (index.html, tarot-cards/, terms/, app-ads.txt ...) as-is.
- Renders src/content/<lang>/<app>/<slug>.md into /<lang>/<app>/<slug>/index.html.
- Renders a home page per language at /<lang>/.
- Writes sitemap.xml (index), sitemap-<lang>.xml, sitemap-root.xml and robots.txt.

Add a language: add src/langs/<lang>.json ("order" sets its place in the language list) and write articles under src/content/<lang>/.
Articles in different languages are paired by the same <app>/<slug> path (used for hreflang).
"""
import datetime as dt
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).parent
SRC = ROOT / "src"
OUT = ROOT / "_site"
BASE = "https://lawrence124875.github.io"
DEFAULT_LANG = "en"
APP_ORDER = ["qimen", "iching", "tarot", "english", "chinese"]
# Apps not on Google Play yet: pages show "coming_soon" instead of any store link. Remove an app here on release.
UNRELEASED = {"chinese"}
PACKAGE = {"qimen": "com.lclab.qimen", "iching": "com.lclab.qiangua", "tarot": "com.lclab.tarot", "english": "tw.bcc.englishapp",
           "chinese": "com.lclab.chineseaudio"}
# App names used in tracking (utm_campaign and the GA4 play_click event).
TRACK_NAME = {"qimen": "qimen", "iching": "qiangua", "tarot": "tarot", "english": "english", "chinese": "chinese"}
# Plain store address, for structured data and llms.txt only; links people click use play_url().
PLAY = {app: f"https://play.google.com/store/apps/details?id={pkg}" for app, pkg in PACKAGE.items()}
# GA4 property "LC Lab"
GA_ID = "G-N3HEE5KMM7"
CONSENT = json.loads((SRC / "consent.json").read_text(encoding="utf-8"))
ANALYTICS_JS = ((SRC / "analytics.js").read_text(encoding="utf-8").strip()
                .replace("__GA_ID__", GA_ID)
                .replace("__APPS__", json.dumps({PACKAGE[a]: TRACK_NAME[a] for a in APP_ORDER})))


def analytics(lang):
    """GA4 loader. Visitors in Europe see a cookie banner (src/consent.json) and nothing loads until they accept."""
    text = json.dumps(CONSENT[lang], ensure_ascii=False).replace("</", "<\\/")
    return f'<script>{ANALYTICS_JS.replace("__TEXT__", text)}</script>'


REFLECTION_APPS = {"qimen", "iching", "tarot"}
APP_CATEGORY = {"qimen": "LifestyleApplication", "iching": "LifestyleApplication", "tarot": "LifestyleApplication", "english": "EducationalApplication",
                "chinese": "EducationalApplication"}
PUBLISHER = {"@type": "Organization", "name": "LC Lab", "url": f"{BASE}/"}
NOT_FOUND = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Page not found | LC Lab</title></head>
<body><p>Page not found. <a href="/">LC Lab home</a> · <a href="/en/">Guides</a> · <a href="/zh-TW/">教學文章</a></p></body></html>
"""
# Open Graph locale (language_TERRITORY) per site language.
OG_LOCALE = {"zh-TW": "zh_TW", "zh-CN": "zh_CN", "en": "en_US", "ja": "ja_JP", "ko": "ko_KR", "es": "es_ES",
             "fr": "fr_FR", "it": "it_IT", "de": "de_DE", "pt": "pt_BR", "pl": "pl_PL", "id": "id_ID",
             "th": "th_TH", "vi": "vi_VN", "tr": "tr_TR", "ar": "ar_AR", "nl": "nl_NL", "sv": "sv_SE"}


def git_dates():
    """{repo path: (first commit date, last commit date)} from git history, for datePublished,
    dateModified and sitemap lastmod. Empty when git history is unavailable (dates are then left out)."""
    try:
        out = subprocess.run(["git", "log", "--format=%x00%cI", "--name-only", "--", "src"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    dates = {}
    for block in out.split("\0")[1:]:
        lines = block.strip().splitlines()
        if not lines:
            continue
        when = lines[0]
        for f in lines[1:]:
            first, last = dates.get(f, (when, when))
            dates[f] = (when, last)  # log is newest first: keep the newest as last, the oldest as first
    return dates


DATES = git_dates()


def dates_of(*paths):
    """(first, last) commit date over several source files, or (None, None)."""
    found = [DATES[p.relative_to(ROOT).as_posix()] for p in paths if p.relative_to(ROOT).as_posix() in DATES]
    if not found:
        return None, None
    return min(f for f, _ in found), max(l for _, l in found)


def play_url(package, lang, app, medium):
    """Store link with an install referrer, so Play Console acquisition reports show where installs come from.
    medium = home | category (app landing page) | article | footer; lang is "root" for the root index.html."""
    return (f"https://play.google.com/store/apps/details?id={package}"
            f"&referrer=utm_source%3Dwebsite%26utm_medium%3D{medium}%26utm_campaign%3D{lang}_{app}")


def play(app, lang, medium):
    return play_url(PACKAGE[app], lang, TRACK_NAME[app], medium)


def store_button(app, lang, medium):
    """Download button, or a plain "not released yet" line for apps that are not on Google Play."""
    if app in UNRELEASED:
        return f'<p class="soon">{esc(LANGS[lang]["coming_soon"])}</p>'
    return f'<a class="btn" href="{play(app, lang, medium)}" rel="noopener">{esc(LANGS[lang]["download"])}</a>'


def track_root_page():
    """The hand-written root index.html gets the same analytics and store links as the generated pages."""
    path = OUT / "index.html"
    text = path.read_text(encoding="utf-8").replace("</head>", f"{analytics('root')}\n</head>", 1)
    for app in APP_ORDER:
        text = text.replace(f'href="{PLAY[app]}"', f'href="{play(app, "root", "home")}"')
    path.write_text(text, encoding="utf-8")


# Paths at the repo root that are not part of the published site.
SKIP = {".git", ".github", "_site", "src", "tools", "build.py", "HANDOFF.md", "AGENTS.md", "README.md", ".gitignore"}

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


def og_image(app):
    return f"{BASE}/og/{app if (ROOT / 'og' / f'{app}.png').exists() else 'home'}.png"


def app_ld(lang, app):
    a = LANGS[lang]["apps"][app]
    data = {"@type": "MobileApplication", "@id": f"{url(lang)}{app}/#app", "name": f"{a['name']} ({a['sub']})",
            "alternateName": a["name"], "description": a["pitch"], "inLanguage": LANGS[lang]["html_lang"],
            "operatingSystem": "Android", "applicationCategory": APP_CATEGORY[app], "url": f"{url(lang)}{app}/",
            "installUrl": PLAY[app], "downloadUrl": PLAY[app], "sameAs": PLAY[app], "image": og_image(app),
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "publisher": PUBLISHER}
    if app in UNRELEASED:  # no store page and no price to state yet
        for key in ("installUrl", "downloadUrl", "sameAs", "offers"):
            del data[key]
    return data


def ui_note(t):
    """Optional language note (e.g. nl, sv: the apps' interface is in English)."""
    return f'<p class="note">{esc(t["ui_note"])}</p>' if t.get("ui_note") else ""


def faq(lang, app):
    """Plain facts each app page answers, shown on the page and as FAQPage data (for AI answer engines)."""
    t, a = LANGS[lang], LANGS[lang]["apps"][app]
    if app in UNRELEASED:
        return [(q, ans) for q, ans in a["faq"]]
    return [(t["faq_free_q"].format(app=a["name"]), t["faq_free_a"].format(app=a["name"])),
            (t["faq_device_q"].format(app=a["name"]), t["faq_device_a"].format(app=a["name"])),
            (t["faq_start_q"].format(app=a["name"]), a["first_step"])] + (
        [(t["faq_lang_q"].format(app=a["name"]), t["ui_note"])] if t.get("faq_lang_q") and t.get("ui_note") else [])


def json_ld(data):
    """Structured data for search engines and AI answer engines."""
    text = json.dumps({"@context": "https://schema.org", **data}, ensure_ascii=False, separators=(",", ":"))
    text = text.replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def page(lang, title, description, canonical, variants, body, ld="", og="home", og_type="website"):
    t = LANGS[lang]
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
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="LC Lab">
<meta property="og:locale" content="{OG_LOCALE.get(lang, lang.replace('-', '_'))}">
<meta property="og:image" content="{og_image(og)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{ld}
{analytics(lang)}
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


def cta(lang, app):
    t = LANGS[lang]
    a = t["apps"][app]
    if app in UNRELEASED:
        return f"""<aside class="cta">
<p class="cta-title">{esc(a['name'])}</p>
<p>{esc(a['pitch'])}</p>
{store_button(app, lang, "article")}
</aside>"""
    return f"""<aside class="cta">
<p class="cta-title">{esc(t['download_cta'].format(app=a['name']))}</p>
<p>{esc(a['pitch'])}</p>
{ui_note(t)}
<p>{esc(a['first_step'])}</p>
{store_button(app, lang, "article")}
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

    track_root_page()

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
        if app == "chinese" and "TBCL" in m["body"]:
            source_note = f'<p class="note">{esc(t["tbcl_note"])}</p>'
        related = [x for x in by_lang_app[(lang, app)] if x[1] != slug]
        body = f"""<article>
<p class="crumb"><a href="/{lang}/">{esc(t['back_home'])}</a> {'‹' if t.get('dir') == 'rtl' else '›'} <a href="/{lang}/{app}/">{esc(t['apps'][app]['name'])}</a></p>
<h1>{esc(m['title'])}</h1>
<p class="summary"><strong>{esc(t['summary'])}{'：' if lang.startswith(('zh', 'ja')) else ':'}</strong> {esc(m['description'])}</p>
{top_note}
{content}
{source_note}
{"".join(cta(lang, a) for a in (m["apps"] or [app]))}
</article>
""" + (f"<section><h2>{esc(t['related'])}</h2>{article_list(lang, related)}</section>" if related else "")
        out = OUT / lang / app / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        first, last = dates_of(SRC / "content" / lang / app / f"{slug}.md")
        art = {"@type": "Article", "headline": m["title"], "description": m["description"], "inLanguage": t["html_lang"],
               "url": variants[lang], "mainEntityOfPage": variants[lang], "image": og_image(app),
               "author": PUBLISHER, "publisher": PUBLISHER, "about": app_ld(lang, app)}
        if first:
            art.update(datePublished=first, dateModified=last)
        ld = json_ld({"@graph": [
            art,
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": t["back_home"], "item": url(lang)},
                {"@type": "ListItem", "position": 2, "name": t["apps"][app]["name"], "item": f"{url(lang)}{app}/"},
                {"@type": "ListItem", "position": 3, "name": m["title"], "item": variants[lang]}]}]})
        out.write_text(page(lang, m["title"], m["description"], variants[lang], variants, body, ld, app, "article"),
                       encoding="utf-8")
        llms.setdefault(lang, []).append((m["title"], variants[lang], m["description"]))
        sitemap.append((variants[lang], variants, last))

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
{ui_note(t)}
{note}
{"" if app in UNRELEASED else f"<p>{esc(a['first_step'])}</p>"}
{store_button(app, lang, "category")}
""" + (f"<section><h2>{esc(t['articles'])}</h2>{article_list(lang, items)}</section>" if items else "")
            qa = faq(lang, app)
            body += f"<section class=\"faq\"><h2>{esc(t['faq'])}</h2>" + "".join(
                f"<h3>{esc(q)}</h3><p>{esc(ans)}</p>" for q, ans in qa) + "</section>"
            variants = {l: f"{url(l)}{app}/" for l in LANGS if app in LANGS[l]["apps"]}
            ld = json_ld({"@graph": [app_ld(lang, app), {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": t["back_home"], "item": url(lang)},
                {"@type": "ListItem", "position": 2, "name": a["name"], "item": variants[lang]}]},
                {"@type": "FAQPage", "inLanguage": t["html_lang"], "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in qa]}]})
            out = OUT / lang / app / "index.html"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(lang, title, a["pitch"], variants[lang], variants, body, ld, app), encoding="utf-8")
            _, last = dates_of(SRC / "langs" / f"{lang}.json", *(SRC / "content" / lang / app / f"{s}.md" for _, s, _ in items))
            sitemap.append((variants[lang], variants, last))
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
{ui_note(t)}
{article_list(lang, items) if items else ''}
{store_button(app, lang, "home")}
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
        _, last = dates_of(SRC / "langs" / f"{lang}.json", *(SRC / "content" / lang).glob("*/*.md"))
        sitemap.append((variants[lang], variants, last))

    static = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*.html")
                    if p.relative_to(OUT).parts[0] not in LANGS and not p.name.startswith("yandex_"))
    sitemap[:0] = [(f"{BASE}/" + s.removesuffix("index.html"), {}, None) for s in static]
    # One small sitemap per language (plus sitemap-root.xml) behind a sitemap index at /sitemap.xml.
    # They stay at the site root: a sitemap only covers URLs at or below its own folder.
    groups = {}  # "root" or lang -> [(entry, lastmod)]
    for loc, variants, last in sitemap:
        lastmod = f"\n    <lastmod>{last}</lastmod>" if last else ""
        alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{u}"/>' for l, u in variants.items())
        if variants:
            alts += f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{x_default(variants)}"/>'
        top = loc.removeprefix(f"{BASE}/").split("/")[0]
        groups.setdefault(top if top in LANGS else "root", []).append(
            (f"  <url>\n    <loc>{loc}</loc>{lastmod}{alts}\n  </url>", last))
    index = []
    for name, entries in groups.items():
        (OUT / f"sitemap-{name}.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
            + "\n".join(e for e, _ in entries) + "\n</urlset>\n", encoding="utf-8")
        newest = max((last for _, last in entries if last), key=dt.datetime.fromisoformat, default=None)
        lastmod = f"\n    <lastmod>{newest}</lastmod>" if newest else ""
        index.append(f"  <sitemap>\n    <loc>{BASE}/sitemap-{name}.xml</loc>{lastmod}\n  </sitemap>")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(index) + "\n</sitemapindex>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    write_llms(llms)
    (OUT / "404.html").write_text(NOT_FOUND, encoding="utf-8")
    (OUT / ".nojekyll").write_text("")

    counts = {l: sum(1 for k in arts if k[0] == l) for l in LANGS}
    print(f"Built {len(arts)} articles {counts}, {len(LANGS)} home pages, {len(groups)} sitemaps with {len(sitemap)} URLs")


def write_llms(llms):
    """llms.txt (llmstxt.org): a plain summary so AI assistants can cite the site and the apps."""
    en = LANGS[DEFAULT_LANG]
    lines = [f"# {en['site_name']}", "", f"> {en['home_description']}", "",
             "LC Lab is a one-person studio making free Android apps. "
             f"The site has beginner guides in {len(LANGS)} languages: "
             + ", ".join(f"{LANGS[l]['lang_name']} (/{l}/)" for l in LANGS) + ".",
             "Qi Men Dun Jia, I Ching and tarot content is for self-reflection, cultural reference and entertainment.", "",
             "## Apps"]
    for app in APP_ORDER:
        if app not in en["apps"]:
            continue
        a = en["apps"][app]
        names = sorted({LANGS[l]["apps"][app]["name"] for l in LANGS if app in LANGS[l]["apps"]} - {a["name"]})
        link, status = (f"{url(DEFAULT_LANG)}{app}/", "Android app, not released yet.") if app in UNRELEASED else (
            PLAY[app], "Free on Google Play (Android).")
        lines.append(f"- [{a['name']} ({a['sub']})]({link}): {a['pitch']} {status} "
                     f"Guide page: {url(DEFAULT_LANG)}{app}/. Also known as: {', '.join(names)}.")
    lines += ["", "## Facts", "- Developer: LC Lab (Lawrence Chang)", "- Platform: Android, Google Play",
              "- Price: free to download", f"- Website: {BASE}/", f"- Sitemap: {BASE}/sitemap.xml"]
    for lang in [DEFAULT_LANG] + [l for l in LANGS if l != DEFAULT_LANG]:
        if lang in llms:
            lines += ["", f"## {LANGS[lang]['lang_name']} ({lang})"]
            lines += [f"- [{title}]({u}): {d}" for title, u, d in llms[lang]]
    (OUT / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
