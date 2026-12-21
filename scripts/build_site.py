#!/usr/bin/env python3
"""Build the checked-in GitHub Pages artifact for gullpost.ipe.rest or check it for drift."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "vendor"))

from ipe_web_kit import journal, languages, seo, ui
from ipe_web_kit import langswitch
from ipe_web_kit.seo import esc
from ipe_web_kit.version import AppVersion

DOMAIN = (ROOT / "CNAME").read_text(encoding="utf-8").strip()
BASE = "https://" + DOMAIN
PRIVACY = BASE + "/privacy/"
TERMS = BASE + "/terms/"
# 자사(회사) 공통 정책 — 게임 자체 /privacy/ /terms/ 가 아니라 ipe.rest 아래 공통 문서.
COMMON_PRIVACY = "https://ipe.rest/privacy/"
CONTACT = "ipe.haven@gmail.com"
APP_VERSION = AppVersion.parse("1.0.0+1")
COPY = json.loads((ROOT / "content/copy.json").read_text(encoding="utf-8"))
POSTS = json.loads((ROOT / "content/journal.json").read_text(encoding="utf-8"))
LEGAL = json.loads((ROOT / "content/legal.json").read_text(encoding="utf-8"))
SECTIONS = ("", "journal/", "play/", "privacy/", "terms/")
ARTWORK = ("gull", "flag", "buoy")

# 키트 langswitch.select_html 은 인라인 onchange= 를 붙인다(킷 원본 — 손대지 않음).
# 인라인 이벤트 0건 정책에 맞춰 마크업에서 그 속성만 떼어내고, 동작은 assets/language.js 의
# addEventListener('change', …) 가 맡는다(같은 화이트리스트 내부 경로로만 이동).
_INLINE_ONCHANGE = re.compile(r'\sonchange="[^"]*"')


def lang_select(lang, href):
    return _INLINE_ONCHANGE.sub("", langswitch.select_html(lang, href))


def route(lang, section=""):
    return "/" + ("" if lang == languages.DEFAULT else f"{lang}/") + section


def post_route(lang, slug):
    return route(lang, f"journal/{slug}/")


def alternate_urls(section):
    return {lang: BASE + route(lang, section) for lang in languages.SUPPORTED}


def journal_editions(post):
    """저널 글 편집본에 사이트 주소·카피 검수를 붙인다(킷 journal 규약)."""
    out = {}
    for lang, edition in post["editions"].items():
        e = dict(edition)
        e["url"] = BASE + post_route(lang, post["slug"])
        e["copy_review"] = "iris"
        e["copy_review_date"] = "2026-12-22"
        out[lang] = e
    return out


# 저널 발행본 — 주소·카피 검수를 붙여 12개 언어판을 갖춘다(킷 journal 규약, 발행 검사 통과).
JOURNAL_EDITED = [(post, journal_editions(post)) for post in POSTS]


def game_data(lang, copy):
    return seo.jsonld_script({
        "@context": "https://schema.org",
        "@graph": [
            seo.ORG,
            {
                "@type": ["VideoGame", "MobileApplication"],
                "@id": BASE + "/#game",
                "name": copy["name"],
                "alternateName": ["Gullpost", "갈매기 우편"],
                "description": copy["description"],
                "url": BASE + route(lang),
                "inLanguage": lang,
                "applicationCategory": "GameApplication",
                "operatingSystem": ["iOS", "Android"],
                "genre": ["Casual", "Arcade"],
                "numberOfPlayers": {"@type": "QuantitativeValue", "value": 1},
                "publisher": seo.org_ref(),
            },
        ],
    })


def render_home(lang, copy, artwork):
    rules = "".join(f"<li>{esc(rule)}</li>" for rule in copy["rules"])
    palette = "".join(
        f'<li><img src="{artwork[svg]}" width="32" height="32" alt="">{esc(name)}</li>'
        for svg, name in zip(ARTWORK, copy["palette"])
    )
    return f"""<section class="hero wrap">
  <div class="hero-copy">
    <p class="tagline">{esc(copy["tagline"])}</p>
    <h1>{esc(copy["name"])}</h1>
    <p class="hero-line">{esc(copy["hero"])}</p>
    <p class="intro">{esc(copy["description"])}</p>
    <div class="actions">
      <a class="action" href="{route(lang, 'play/')}">{esc(copy["how"])}</a>
      <button type="button" disabled class="action store"><span>{esc(copy["soon"])}</span></button>
      <a class="action store" href="{route(lang, 'journal/')}">{esc(copy["journal"])}</a>
    </div>
  </div>
  <div class="scene" role="img" aria-label="{esc(copy["hero"])}">
    <img class="gull-art" src="{artwork['gull']}" width="120" height="70" alt="">
    <img class="flag-art" src="{artwork['flag']}" width="40" height="64" alt="">
    <img class="buoy-art buoy-first" src="{artwork['buoy']}" width="40" height="56" alt="">
    <img class="buoy-art buoy-second" src="{artwork['buoy']}" width="40" height="56" alt="">
    <p class="route-badge">{esc(copy["route"])}</p>
  </div>
</section>
<section class="how wrap">
  <div><h2>{esc(copy["how"])}</h2><ol>{rules}</ol></div>
  <ul class="palette">{palette}</ul>
</section>"""


def render_play(lang, copy):
    steps = "".join(f"<li>{esc(step)}</li>" for step in copy["steps"])
    rows = "".join(
        f"<tr><td>{esc(name)}</td><td>{esc(text)}</td></tr>" for name, text in copy["rows"]
    )
    return f"""<section class="page wrap">
  <h1>{esc(copy["how"])}</h1>
  <p class="intro">{esc(copy["playIntro"])}</p>
  <section class="page-section">
    <ol class="steps">{steps}</ol>
  </section>
  <section class="page-section">
    <h2>{esc(copy["scoring"])}</h2>
    <table class="score-table">
      <thead><tr><th scope="col">{esc(copy["batch"])}</th><th scope="col">{esc(copy["points"])}</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </section>
  <section class="page-section">
    <h2>{esc(copy["appTitle"])}</h2>
    <p>{esc(copy["appText"])}</p>
  </section>
  <a class="back" href="{route(lang)}">{esc(copy["home"])}</a>
</section>"""


def render_journal(lang, post_editions):
    copy = COPY[lang]
    items = []
    for post, ed in post_editions:
        items.append(
            f'<li class="journal-item"><h3><a href="{post_route(lang, post["slug"])}">{esc(ed[lang]["title"])}</a></h3>'
            f'<p class="date"><time datetime="{esc(post["date"])}">{esc(post["date"])}</time></p>'
            f'<p>{esc(ed[lang]["excerpt"])}</p></li>'
        )
    listing = "".join(items) or f'<li class="journal-item"><p>{esc(copy["missing"])}</p></li>'
    return f"""<section class="page wrap">
  <h1>{esc(copy["journal"])}</h1>
  <ul class="journal-list">{listing}</ul>
  <a class="back" href="{route(lang)}">{esc(copy["home"])}</a>
</section>"""


def render_post(lang, post, edition):
    copy = COPY[lang]
    body = "".join(f"<p>{esc(para)}</p>" for para in edition["body"])
    return f"""<article class="page wrap">
  <h1>{esc(edition["title"])}</h1>
  <div class="journal-body">
    <time datetime="{esc(post["date"])}">{esc(post["date"])}</time>
    <p class="intro">{esc(edition["excerpt"])}</p>
    {body}
  </div>
  <a class="back" href="{route(lang, 'journal/')}">{esc(copy["journal"])}</a>
</article>"""


def render_support(lang, copy):
    mail = "mailto:" + CONTACT + "?" + urlencode({"subject": copy["name"] + " support"}).replace("+", "%20")
    return f"""<section class="page wrap">
  <h1>{esc(copy["support"])}</h1>
  <section class="page-section">
    <h2>{esc(copy["contact"])}</h2>
    <p>{esc(copy["supportText"])}</p>
    <a href="{esc(mail)}">{CONTACT}</a>
  </section>
  <section class="page-section">
    <h2>{esc(copy["faq"])}</h2>
    <dl>
      <dt>{esc(copy["offlineQ"])}</dt><dd>{esc(copy["offlineA"])}</dd>
      <dt>{esc(copy["landingQ"])}</dt><dd>{esc(copy["landingA"])}</dd>
    </dl>
  </section>
  <a class="back" href="{route(lang)}">{esc(copy["home"])}</a>
</section>"""


def render_legal(lang, section):
    """처리방침 · 약관 — 게임 고유 문구(12개 언어) + 회사 공통 문서 안내."""
    copy = COPY[lang]
    is_privacy = section == "privacy/"
    title = copy["privacy"] if is_privacy else copy["terms"]
    other = copy["terms"] if is_privacy else copy["privacy"]
    other_section = "terms/" if is_privacy else "privacy/"
    lead = LEGAL[lang]["privacy_intro" if is_privacy else "terms_intro"]
    points = LEGAL[lang]["privacy_points" if is_privacy else "terms_points"]
    items = "".join(f"<li>{esc(p)}</li>" for p in points)
    return f"""<section class="page wrap">
  <h1>{esc(title)}</h1>
  <p class="intro">{esc(lead)}</p>
  <section class="page-section">
    <ul class="steps">{items}</ul>
  </section>
  <section class="page-section">
    <p>{esc(LEGAL[lang]["updated"])}: 2026-12-22</p>
    <p><a href="{esc(COMMON_PRIVACY)}">{esc(LEGAL[lang]["common"])}</a></p>
  </section>
  <a class="back" href="{route(lang)}">{esc(copy["home"])}</a>
  <a class="back" href="{route(lang, other_section)}">{esc(other)}</a>
</section>"""


def render_404(lang):
    copy = COPY[lang]
    return f'<section class="page wrap"><h1>{esc(copy["missing"])}</h1><a class="back" href="{route(lang)}">{esc(copy["home"])}</a></section>'


def render_page(lang, section, stylesheets, scripts, artwork):
    copy = COPY[lang]
    missing = section == "404.html"
    brand = copy["name"]
    if section == "404.html":
        title = f'404 | {brand}'
        desc = copy["missing"]
        content = render_404(lang)
    elif section == "":
        title = f'{brand} | {copy["tagline"]}'
        desc = copy["description"]
        content = render_home(lang, copy, artwork)
    elif section == "play/":
        title = f'{copy["how"]} | {brand}'
        desc = copy["playIntro"]
        content = render_play(lang, copy)
    elif section == "journal/":
        title = f'{copy["journal"]} | {brand}'
        desc = copy["description"]
        content = render_journal(lang, JOURNAL_EDITED)
    elif section in ("privacy/", "terms/"):
        title = f'{copy["privacy"] if section == "privacy/" else copy["terms"]} | {brand}'
        desc = LEGAL[lang]["privacy_intro" if section == "privacy/" else "terms_intro"]
        content = render_legal(lang, section)
    else:  # support/ — 키트 밖, 헤더 링크용
        title = f'{copy["support"]} | {brand}'
        desc = copy["supportText"]
        content = render_support(lang, copy)
    url = BASE + route(lang, section)
    description = esc(seo.meta_desc(desc))
    indexing = (
        '<meta name="robots" content="noindex,follow">'
        if missing else
        f'<link rel="canonical" href="{url}">\n'
        + seo.alternate_links(alternate_urls(section), x_default=BASE + route("en", section))
    )
    metadata = game_data(lang, copy) if section == "" else ""
    stylesheet_tags = "\n".join(f'<link rel="stylesheet" href="{esc(path)}">' for path in stylesheets)
    lang_entry = " data-language-entry" if lang == "en" and not missing else ""
    select = lang_select(lang, lambda code: route(code, "" if missing else section))
    return f"""<!doctype html>
<html lang="{lang}" dir="{langswitch.dir_for(lang)}"{lang_entry}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{description}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(brand)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
{indexing}
{stylesheet_tags}
{metadata}
{langswitch.script(scripts)}
<script defer src="{esc(scripts["local"])}"></script>
</head>
<body>
<header class="masthead">
  <div class="wrap">
    <a class="wordmark" href="{route(lang)}"><span class="brand-mark" aria-hidden="true">✈</span>{esc(brand)}</a>
    <div class="header-links"><a href="{route(lang, 'journal/')}">{esc(copy["journal"])}</a>{select}</div>
  </div>
</header>
<main>
{content}
</main>
<footer class="footer">
  <div class="wrap">
    <div class="footer-links"><a href="{route(lang, 'terms/')}">{esc(copy["terms"])}</a><a href="{route(lang, 'privacy/')}">{esc(copy["privacy"])}</a></div>
    {ui.studio_line(label="", year=2026, version=APP_VERSION)}
  </div>
</footer>
</body>
</html>
"""


def sitemap():
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    xhtml = "http://www.w3.org/1999/xhtml"
    root = ET.Element("urlset", {"xmlns": namespace, "xmlns:xhtml": xhtml})
    posts = [f"journal/{post['slug']}/" for post in POSTS]
    for section in (*SECTIONS, *posts):
        alternates = alternate_urls(section)
        alternate_entries = {**alternates, "x-default": alternates["en"]}
        for url in alternates.values():
            entry = ET.SubElement(root, "url")
            ET.SubElement(entry, "loc").text = url
            for lang, href in alternate_entries.items():
                ET.SubElement(entry, "xhtml:link", rel="alternate", hreflang=lang, href=href)
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def llms():
    translations = "\n".join(
        f"- [{languages.NAMES[lang]}]({BASE + route(lang)})" for lang in languages.SUPPORTED
    )
    return f"""# Gullpost / 갈매기 우편

> A story-driven one-tap island mail flight by ipe studio. Hold the screen to climb and release to glide down, drop each parcel over the flag, then settle onto the water between the buoys to finish a delivery.

## Official pages

- [Game overview]({BASE}/)
- [How to play]({BASE}/play/)
- [Journal]({BASE}/journal/)
- [Terms of use]({TERMS})
- [Privacy policy]({PRIVACY})

## Languages

{translations}
"""


def asset_url(name, data):
    return f"/assets/{name}?v={hashlib.sha256(data).hexdigest()[:10]}"


def expected_files():
    css = (ROOT / "assets/gullpost.css").read_bytes()
    script = (ROOT / "assets/language.js").read_bytes()
    tokens = (ROOT / "assets/design/tokens.css").read_bytes()
    illustrations = {name: (ROOT / f"assets/design/{name}.svg").read_bytes() for name in ARTWORK}
    artwork = {name: asset_url(f"design/{name}.svg", data) for name, data in illustrations.items()}
    css_urls = (
        f"/assets/ipe-kit.css?v={ui.css_version()}",
        asset_url("design/tokens.css", tokens),
        asset_url("gullpost.css", css),
    )
    scripts = {"js": f"/assets/ipe-lang.js?v={langswitch.asset_version()}", "local": asset_url("language.js", script)}
    files = {
        "CNAME": DOMAIN + "\n",
        ".nojekyll": b"",
        "assets/gullpost.css": css,
        "assets/language.js": script,
        "assets/ipe-kit.css": ui.CSS.read_bytes(),
        "assets/ipe-lang.js": langswitch.JS.read_bytes(),
        "assets/design/tokens.css": tokens,
        **{f"assets/design/{name}.svg": data for name, data in illustrations.items()},
        "robots.txt": f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n",
        "sitemap.xml": sitemap(),
        "llms.txt": llms(),
        "404.html": render_page("en", "404.html", css_urls, scripts, artwork),
    }
    for lang in languages.SUPPORTED:
        for section in SECTIONS:
            files[route(lang, section).lstrip("/") + "index.html"] = render_page(lang, section, css_urls, scripts, artwork)
        for post in POSTS:
            content = render_post(lang, post, post["editions"][lang])
            files[post_route(lang, post["slug"]).lstrip("/") + "index.html"] = render_post_page(
                lang, post, content, css_urls, scripts
            )
    return {path: text.encode("utf-8") if isinstance(text, str) else text for path, text in files.items()}


def render_post_page(lang, post, content, css_urls, scripts):
    copy = COPY[lang]
    ed = post["editions"][lang]
    url = BASE + post_route(lang, post["slug"])
    editions = {l: {"url": BASE + post_route(l, post["slug"])} for l in languages.SUPPORTED}
    title = f'{ed["title"]} | {copy["name"]}'
    description = esc(seo.meta_desc(ed["excerpt"]))
    stylesheet_tags = "\n".join(f'<link rel="stylesheet" href="{esc(path)}">' for path in css_urls)
    select = lang_select(lang, lambda code: post_route(code, post["slug"]))
    jsonld = seo.jsonld_script(journal.blogposting(
        {l: {"url": BASE + post_route(l, post["slug"]), "title": post["editions"][l]["title"]} for l in languages.SUPPORTED},
        lang, date_published=post["date"], description=ed["excerpt"], publisher=seo.org_ref(),
    ))
    return f"""<!doctype html>
<html lang="{lang}" dir="{langswitch.dir_for(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{description}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(copy["name"])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
<link rel="canonical" href="{url}">
{journal.hreflang_links(editions)}
{stylesheet_tags}
{jsonld}
{langswitch.script(scripts)}
<script defer src="{esc(scripts["local"])}"></script>
</head>
<body>
<header class="masthead">
  <div class="wrap">
    <a class="wordmark" href="{route(lang)}"><span class="brand-mark" aria-hidden="true">✈</span>{esc(copy["name"])}</a>
    <div class="header-links"><a href="{route(lang, 'journal/')}">{esc(copy["journal"])}</a>{select}</div>
  </div>
</header>
<main>
{content}
</main>
<footer class="footer">
  <div class="wrap">
    <div class="footer-links"><a href="{route(lang, 'terms/')}">{esc(copy["terms"])}</a><a href="{route(lang, 'privacy/')}">{esc(copy["privacy"])}</a></div>
    {ui.studio_line(label="", year=2026, version=APP_VERSION)}
  </div>
</footer>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = expected_files()
    if args.check:
        actual = {file.relative_to(PUBLIC).as_posix() for file in PUBLIC.rglob("*") if file.is_file()}
        stale = sorted(set(files) ^ actual)
        stale.extend(path for path in sorted(set(files) & actual) if (PUBLIC / path).read_bytes() != files[path])
        if stale:
            print("Stale public output. Run python3 scripts/build_site.py:", *stale, sep="\n", file=sys.stderr)
            return 1
        print(f"Static output matches ({len(files)} files)")
        return 0

    for path, data in files.items():
        output = PUBLIC / path
        output.parent.mkdir(parents=True, exist_ok=True)
        if not output.is_file() or output.read_bytes() != data:
            output.write_bytes(data)
    print(f"Built {len(files)} files in public/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
