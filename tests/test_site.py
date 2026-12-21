import hashlib
import json
import re
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from scripts import build_site as site


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, tag, **selectors):
        return [
            attrs for name, attrs in self.tags
            if name == tag and all(key in attrs and attrs[key] == value for key, value in selectors.items())
        ]


class SiteTests(unittest.TestCase):
    def test_locked_web_kit(self):
        pkg = site.ROOT / "vendor/ipe_web_kit"
        lines = pkg.with_suffix(".lock").read_text(encoding="utf-8").splitlines()
        lock = dict(line.split("=", 1) for line in lines)
        self.assertEqual((pkg / "KIT_VERSION").read_text().split(), [lock["tag"], lock["commit"]])
        self.assertEqual(hashlib.sha256((pkg / "MANIFEST.sha256").read_bytes()).hexdigest(), lock["manifest_sha256"])

    def test_cname_and_domain(self):
        self.assertEqual((site.ROOT / "CNAME").read_text().strip(), "gullpost.ipe.rest")
        self.assertEqual((site.PUBLIC / "CNAME").read_text().strip(), site.DOMAIN)
        self.assertEqual(site.DOMAIN, "gullpost.ipe.rest")

    def test_languages_and_game_metadata(self):
        self.assertEqual(set(site.COPY), set(site.languages.SUPPORTED))
        self.assertEqual(len(site.languages.SUPPORTED), 12)
        for lang, copy in site.COPY.items():
            with self.subTest(lang=lang):
                self.assertEqual(len(copy["palette"]), 3)
                self.assertEqual(len(copy["rules"]), 3)
                self.assertEqual(len(copy["steps"]), 5)
                self.assertEqual(len(copy["rows"]), 3)
                self.assertEqual(set(copy), set(site.COPY["en"]))
                page_path = site.PUBLIC / site.route(lang).lstrip("/") / "index.html"
                page = Page(page_path)
                self.assertEqual(len(page.find("html", lang=lang)), 1)
                self.assertCountEqual(
                    [option["lang"] for option in page.find("option")],
                    site.languages.SUPPORTED,
                )
                game_json = page_path.read_text(encoding="utf-8").split(
                    '<script type="application/ld+json">', 1
                )[1].split("</script>", 1)[0]
                game = json.loads(game_json)["@graph"][1]
                self.assertEqual(game["@type"], ["VideoGame", "MobileApplication"])
                self.assertEqual(game["inLanguage"], lang)
                self.assertEqual(game["name"], copy["name"])

    def test_no_store_links_yet(self):
        for lang in site.languages.SUPPORTED:
            for section in site.SECTIONS:
                html = (site.PUBLIC / site.route(lang, section).lstrip("/") / "index.html").read_text(encoding="utf-8")
                with self.subTest(lang=lang, section=section):
                    self.assertNotIn("apps.apple.com", html)
                    self.assertNotIn("play.google.com", html)

    def test_no_inline_event_handlers(self):
        """생성된 public/ 전체에 인라인 이벤트 속성(on*)이 하나도 없어야 한다."""
        pattern = re.compile(r"\son[a-z]+\s*=", re.IGNORECASE)
        offline = [
            "onchange", "onclick", "onload", "onerror", "onsubmit", "oninput",
            "onfocus", "onblur", "onkeydown", "onmouseover", "onpointerdown",
        ]
        for path in sorted(site.PUBLIC.rglob("*.html")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.relative_to(site.PUBLIC).as_posix()):
                self.assertIsNone(pattern.search(text))
                lowered = text.lower()
                for name in offline:
                    self.assertNotIn(name + "=", lowered)
        # 생성기 자신은 이 속성을 "떼어내는" 정규식을 갖는다 — 실제로 떼어내는지 출력으로 확인한다.
        self.assertNotIn("onchange=", site.lang_select("en", lambda code: "/" + code + "/"))

    def test_common_policy_links_point_to_company(self):
        """공통 정책 링크는 자사(ipe.rest) 주소를 가리킨다 — 게임 자체 /privacy/ 로 되돌아가지 않는다."""
        self.assertEqual(site.COMMON_PRIVACY, "https://ipe.rest/privacy/")
        self.assertTrue(site.COMMON_PRIVACY.startswith("https://ipe.rest/"))
        for lang in site.languages.SUPPORTED:
            for section in ("privacy/", "terms/"):
                page_path = site.PUBLIC / site.route(lang, section).lstrip("/") / "index.html"
                page = Page(page_path)
                with self.subTest(lang=lang, section=section):
                    self.assertEqual(len(page.find("a", href=site.COMMON_PRIVACY)), 1)
                    # 게임 자체 정책 주소로 나가는 '바깥' 공통 링크는 없어야 한다.
                    self.assertNotEqual(site.COMMON_PRIVACY, site.PRIVACY)
                    self.assertNotEqual(site.COMMON_PRIVACY, site.TERMS)

    def test_no_docs_directory(self):
        """레포에 docs/ 금지 — 문서는 정본(_ipe/foundry/…) 자리에 둔다."""
        self.assertFalse((site.ROOT / "docs").exists())
        tracked = subprocess.run(
            ["git", "ls-files", "docs"],
            cwd=site.ROOT, capture_output=True, text=True,
        ).stdout.strip()
        self.assertEqual(tracked, "")

    def test_play_page_explains_mechanics(self):
        self.assertEqual(site.COPY["ko"]["how"], "노는 법")
        for lang in site.languages.SUPPORTED:
            copy = site.COPY[lang]
            with self.subTest(lang=lang):
                page_path = site.PUBLIC / site.route(lang, "play/").lstrip("/") / "index.html"
                page = Page(page_path)
                html = page_path.read_text(encoding="utf-8")
                self.assertEqual(len(page.find("html", lang=lang)), 1)
                self.assertIn(f"<h1>{site.esc(copy['how'])}</h1>", html)
                for step in copy["steps"]:
                    self.assertIn(f"<li>{site.esc(step)}</li>", html)
                for name, text in copy["rows"]:
                    self.assertIn(f"<tr><td>{site.esc(name)}</td><td>{site.esc(text)}</td></tr>", html)
                self.assertIn(site.esc(copy["appText"]), html)
                self.assertIn("TestFlight", copy["appText"])

    def test_legal_pages_exist_in_every_language(self):
        for lang in site.languages.SUPPORTED:
            with self.subTest(lang=lang):
                legal = site.LEGAL[lang]
                self.assertEqual(set(legal), set(site.LEGAL["en"]))
                for section, key in (
                    ("privacy/", "privacy_intro"),
                    ("terms/", "terms_intro"),
                ):
                    page_path = site.PUBLIC / site.route(lang, section).lstrip("/") / "index.html"
                    page = Page(page_path)
                    html = page_path.read_text(encoding="utf-8")
                    self.assertIn(site.esc(legal[key]), html)
                    self.assertIn(site.esc(legal["common"]), html)
                    # 이 언어판의 사이트 안 링크(머리·꼬리) + 회사 공통 문서로 나가는 링크
                    self.assertGreaterEqual(len(page.find("a", href=site.route(lang, "privacy/"))), 1)
                    self.assertGreaterEqual(len(page.find("a", href=site.route(lang, "terms/"))), 1)
                    self.assertEqual(len(page.find("a", href=site.COMMON_PRIVACY)), 1)

    def test_journal_list_and_first_post(self):
        post = site.POSTS[0]
        posts = {p["slug"]: site.journal_editions(p) for p in site.POSTS}
        from ipe_web_kit import journal
        self.assertEqual(journal.check_post(posts[post["slug"]]), [])
        for lang in site.languages.SUPPORTED:
            with self.subTest(lang=lang):
                ed = post["editions"][lang]
                listing = Page(site.PUBLIC / site.route(lang, "journal/").lstrip("/") / "index.html")
                self.assertEqual(len(listing.find("a", href=site.post_route(lang, post["slug"]))), 1)
                page_path = site.PUBLIC / site.post_route(lang, post["slug"]).lstrip("/") / "index.html"
                page = Page(page_path)
                html = page_path.read_text(encoding="utf-8")
                self.assertEqual(len(page.find("html", lang=lang)), 1)
                self.assertIn(f"<h1>{site.esc(ed['title'])}</h1>", html)
                for para in ed["body"]:
                    self.assertIn(f"<p>{site.esc(para)}</p>", html)
                alternates = {tag["hreflang"]: tag["href"] for tag in page.find("link", rel="alternate")}
                self.assertIn("x-default", alternates)
                self.assertEqual(alternates["x-default"], site.BASE + site.post_route("en", post["slug"]))
                jsonld = page_path.read_text(encoding="utf-8").split(
                    '<script type="application/ld+json">', 1
                )[1].split("</script>", 1)[0]
                article = json.loads(jsonld)
                self.assertEqual(article["@type"], "BlogPosting")
                self.assertEqual(article["inLanguage"], lang)

    def test_site_links_alternates_and_cache_busting(self):
        routes = [site.route(lang, section) for lang in site.languages.SUPPORTED for section in site.SECTIONS]
        routes += [site.post_route(lang, p["slug"]) for lang in site.languages.SUPPORTED for p in site.POSTS]
        for route in routes:
            page = Page(site.PUBLIC / route.lstrip("/") / "index.html")
            with self.subTest(route=route):
                self.assertEqual(len(page.find("link", rel="canonical", href=site.BASE + route)), 1)
                for tag, attribute in (("a", "href"), ("option", "value"), ("link", "href"), ("script", "src"), ("img", "src")):
                    for attrs in page.find(tag):
                        target = urlsplit(attrs.get(attribute, ""))
                        if not target.path.startswith("/") or target.netloc:
                            continue
                        path = site.PUBLIC / target.path.lstrip("/")
                        self.assertTrue((path / "index.html").is_file() if target.path.endswith("/") else path.is_file(), target.path)
                        if target.path.startswith("/assets/"):
                            self.assertTrue(target.query.startswith("v="), target.path)

    def test_home_alternates(self):
        for lang in site.languages.SUPPORTED:
            with self.subTest(lang=lang):
                page = Page(site.PUBLIC / site.route(lang).lstrip("/") / "index.html")
                alternates = {tag["hreflang"]: tag["href"] for tag in page.find("link", rel="alternate")}
                self.assertEqual(alternates, {**site.alternate_urls(""), "x-default": site.BASE + "/"})

    def test_layout_css(self):
        css = (site.ROOT / "assets/gullpost.css").read_text(encoding="utf-8")
        rules = {
            selector.strip(): " ".join(body.split())
            for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css)
        }
        self.assertIn("display: flex;", rules["body"])
        self.assertIn("flex-direction: column;", rules["body"])
        self.assertIn("min-height: 100dvh;", rules["body"])
        self.assertIn("flex: 1 0 auto;", rules["main"])
        self.assertIn("word-break: keep-all;", rules[":lang(ko) body"])

    def test_search_discovery(self):
        red = site.PUBLIC / "sitemap.xml"
        tree = ET.parse(red)
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        expected = [site.BASE + site.route(lang, section) for section in site.SECTIONS for lang in site.languages.SUPPORTED]
        expected += [site.BASE + site.post_route(lang, p["slug"]) for p in site.POSTS for lang in site.languages.SUPPORTED]
        self.assertCountEqual([loc.text for loc in tree.findall("s:url/s:loc", ns)], expected)
        self.assertIn(f"Sitemap: {site.BASE}/sitemap.xml", (site.PUBLIC / "robots.txt").read_text())
        self.assertIn(f"{site.BASE}/play/", (site.PUBLIC / "llms.txt").read_text())
        self.assertEqual(len(Page(site.PUBLIC / "404.html").find("meta", name="robots", content="noindex,follow")), 1)


if __name__ == "__main__":
    unittest.main()
