"""Builds the website pages from src/ (run from the repo root: python tool/build_site.py).

src/strings/<lang>.json   page chrome: titles, nav, footer, date format
src/pages/<lang>/*.html   page content: home, privacy, delete-account
src/changelog.json        release notes, every language in one entry

Writes /<lang>/, /<lang>/privacy/, /<lang>/delete-account/ for each
language, sitemap.xml and robots.txt, the root page (English, sends visitors to their language) and
the old URLs that app versions up to 4.2.6 open (confidentialite.html,
privacy.html, /#nouveautes): full copies that move on to the new page.
Never edit the generated files: edit src/ and run this script.
"""

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SITE = "https://watchlist.seracapital.fr"
LANGS = ["fr", "en", "es", "de", "it", "pt"]
DEFAULT = "en"
# Page key -> path under /<lang>/.
PAGES = {"home": "", "privacy": "privacy/", "delete-account": "delete-account/"}
# og:locale of each language (the app's Portuguese is Brazil's).
OG_LOCALES = {"fr": "fr_FR", "en": "en_US", "es": "es_ES", "de": "de_DE", "it": "it_IT", "pt": "pt_BR"}
APP_STORE = "https://apps.apple.com/app/id1641134141"
PLAY_STORE = "https://play.google.com/store/apps/details?id=com.sylv42240.watch_list"
# The French anchors of the old home page, still opened by older app versions.
OLD_ANCHORS = {"nouveautes": "whats-new", "fonctionnalites": "features", "parcours": "journeys"}

FONTS = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;800&display=swap" rel="stylesheet">"""

# Remembers the language picked in the menu, for the root redirect.
LANG_MENU_SCRIPT = """<script>
  document.querySelectorAll("[data-lang]").forEach((a) => a.addEventListener("click", () => {
    try { localStorage.setItem("lang", a.dataset.lang); } catch {}
  }));
  // Closes the menu on a click outside it.
  document.addEventListener("click", (e) => document.querySelectorAll(".lang[open]").forEach((menu) => {
    if (!menu.contains(e.target)) menu.open = false;
  }));
</script>"""


def redirect_script(target_lang=None, page=""):
    """Sends the visitor to the page in their language (or target_lang)."""
    pick = (
        f'"{target_lang}"'
        if target_lang
        else """(() => {
      let saved = null;
      try { saved = localStorage.getItem("lang"); } catch {}
      if (langs.includes(saved)) return saved;
      const wanted = (navigator.languages || [navigator.language]).map((l) => (l || "").slice(0, 2).toLowerCase());
      return wanted.find((l) => langs.includes(l)) || "%s";
    })()"""
        % DEFAULT
    )
    return f"""<script>
  (() => {{
    const langs = {json.dumps(LANGS)};
    const anchors = {json.dumps(OLD_ANCHORS)};
    const lang = {pick};
    const hash = location.hash.slice(1);
    const anchor = anchors[hash] || hash;
    location.replace("/" + lang + "/{page}" + (anchor ? "#" + anchor : ""));
  }})();
</script>"""


def strings(lang):
    return json.loads((SRC / "strings" / f"{lang}.json").read_text(encoding="utf-8"))


def content(lang, page):
    return (SRC / "pages" / lang / f"{page}.html").read_text(encoding="utf-8")


def url(lang, page):
    return f"{SITE}/{lang}/{PAGES[page]}"


def alternates(page):
    links = [f'<link rel="alternate" hreflang="{l}" href="{url(l, page)}">' for l in LANGS]
    links.append(f'<link rel="alternate" hreflang="x-default" href="{url(DEFAULT, page)}">')
    return "\n".join(links)


def social(lang, page, title, description):
    """Open Graph tags: the page in this language, the others as alternates."""
    others = "\n".join(
        f'<meta property="og:locale:alternate" content="{OG_LOCALES[l]}">' for l in LANGS if l != lang
    )
    return f"""<meta property="og:type" content="website">
<meta property="og:site_name" content="Watch List">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:image" content="{SITE}/banner.png">
<meta property="og:url" content="{url(lang, page)}">
<meta property="og:locale" content="{OG_LOCALES[lang]}">
{others}
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@Watch_List_App">"""


def app_data(lang, t):
    """schema.org data of the app, for search engines. No rating: only what
    the page itself states."""
    data = {
        "@context": "https://schema.org",
        "@type": "MobileApplication",
        "name": "Watch List",
        "description": t["home_description"],
        "url": url(lang, "home"),
        "image": f"{SITE}/icon.png",
        "inLanguage": lang,
        "operatingSystem": "iOS, Android",
        "applicationCategory": "EntertainmentApplication",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "sameAs": [APP_STORE, PLAY_STORE],
    }
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False)}</script>'


def lang_menu(lang, page):
    items = "".join(
        f'<a href="/{l}/{PAGES[page]}" hreflang="{l}" lang="{l}" data-lang="{l}"'
        + (' aria-current="page"' if l == lang else "")
        + f">{strings(l)['lang_name']}</a>"
        for l in LANGS
    )
    return (
        f'<details class="lang"><summary aria-label="{strings(lang)["language"]}">'
        f"{lang.upper()}</summary><div>{items}</div></details>"
    )


def format_date(iso, t):
    y, m, d = (int(x) for x in iso.split("-"))
    day = t.get("day_one") if d == 1 and t.get("day_one") else str(d)
    return t["date_format"].format(d=day, month=t["months"][m - 1], y=y)


def changelog(lang, t):
    blocks = []
    for i, entry in enumerate(json.loads((SRC / "changelog.json").read_text(encoding="utf-8"))):
        notes = entry["notes"].get(lang) or entry["notes"][DEFAULT]
        items = "\n".join(f"        <li>{n}</li>" for n in notes)
        head = (
            f'<h3>{entry["version"]}</h3><time datetime="{entry["date"]}">'
            f'{format_date(entry["date"], t)}</time>'
        )
        if i == 0:
            blocks.append(
                f'    <article class="release">\n      <div class="head">{head}'
                f'<span class="tag">{t["latest_tag"]}</span></div>\n'
                f"      <ul>\n{items}\n      </ul>\n    </article>"
            )
        else:
            blocks.append(
                f'    <details class="release">\n      <summary>{head}</summary>\n'
                f"      <ul>\n{items}\n      </ul>\n    </details>"
            )
    return "\n\n".join(blocks)


# The home page's theme, before its first paint (no flash): the visitor's
# choice from the nav switch, else the system's. No script: dark.
THEME_SCRIPT = (
    '(()=>{let t;try{t=localStorage.getItem("theme")}catch(e){}'
    't=t||(matchMedia("(prefers-color-scheme: light)").matches?"light":"dark");'
    'document.documentElement.dataset.theme=t;'
    'document.querySelector(\'meta[name="theme-color"]\').content=t==="light"?"#F7F5F1":"#20202B"})()'
)
THEME_ICONS = (
    '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
    '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>'
    '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2'
    'M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
)


def home(lang, extra_head=""):
    t = strings(lang)
    body = content(lang, "home").replace("    <!-- CHANGELOG -->", changelog(lang, t))
    home_script = (ROOT / "tool" / "home.js").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(t["home_title"])}</title>
<meta name="description" content="{escape(t["home_description"])}">
<meta name="theme-color" content="#20202B">
<script>{THEME_SCRIPT}</script>
<meta name="apple-itunes-app" content="app-id=1641134141">
<link rel="icon" href="/icon.png">
<link rel="apple-touch-icon" href="/icon.png">
<link rel="canonical" href="{url(lang, "home")}">
{alternates("home")}
{social(lang, "home", t["home_title"], t["og_description"])}
{app_data(lang, t)}
{FONTS}
<link rel="stylesheet" href="/home.css">
{extra_head}</head>
<body>
<nav>
  <div class="wrap">
    <a class="brand" href="/{lang}/"><b>WATCH</b> LIST</a>
    <a class="opt" href="#features">{t["nav_features"]}</a>
    <a href="#whats-new">{t["nav_whats_new"]}</a>
    <a class="opt" href="#faq">{t["nav_faq"]}</a>
    <button class="theme" type="button" aria-label="{t["theme_toggle"]}">{THEME_ICONS}</button>
    {lang_menu(lang, "home")}
  </div>
</nav>

{body}</main>

<footer>
  <div class="wrap">
    <div class="links">
      <a href="https://twitter.com/Watch_List_App">@Watch_List_App</a>
      <a href="https://ko-fi.com/watchlist">{t["footer_support"]}</a>
      <a href="/{lang}/privacy/">{t["footer_privacy"]}</a>
      <a href="/{lang}/delete-account/">{t["footer_delete"]}</a>
    </div>
    <p>{t["footer_tmdb"]}</p>
  </div>
</footer>

<script src="https://unpkg.com/lucide@0.460.0/dist/umd/lucide.min.js"></script>
<script>
{home_script}</script>
{LANG_MENU_SCRIPT}
</body>
</html>
"""


def legal(lang, page, extra_head=""):
    t = strings(lang)
    title = t["privacy_title"] if page == "privacy" else t["delete_title"]
    description = t["privacy_description"] if page == "privacy" else t["delete_description"]
    other = "delete-account" if page == "privacy" else "privacy"
    other_label = t["footer_delete"] if page == "privacy" else t["footer_privacy"]
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Watch List</title>
<meta name="description" content="{description}">
<meta name="theme-color" content="#1c1d22">
<link rel="icon" href="/icon.png">
<link rel="canonical" href="{url(lang, page)}">
{alternates(page)}
{social(lang, page, f"{title} · Watch List", description)}
{FONTS}
<link rel="stylesheet" href="/legal.css">
{extra_head}</head>
<body>
<nav>
  <div class="wrap">
    <a class="brand" href="/{lang}/"><b>WATCH</b> LIST</a>
    {lang_menu(lang, page)}
  </div>
</nav>

<main class="wrap doc">
{content(lang, page)}</main>

<footer>
  <div class="wrap">
    <a href="/{lang}/">Watch List</a> · <a href="/{lang}/{PAGES[other]}">{other_label}</a> · <a href="mailto:watchlist.query@gmail.com">watchlist.query@gmail.com</a>
  </div>
</footer>
{LANG_MENU_SCRIPT}
</body>
</html>
"""


def sitemap():
    """Every page in every language, each with its translations."""
    entries = []
    for page in PAGES:
        links = "".join(
            f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{url(l, page)}"/>' for l in LANGS
        ) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{url(DEFAULT, page)}"/>'
        for lang in LANGS:
            entries.append(
                f"  <url>\n    <loc>{url(lang, page)}</loc>\n{links}\n  </url>"
            )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(entries) + "\n</urlset>\n"
    )


def write(path, html):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8", newline="\n")


def main():
    for lang in LANGS:
        write(ROOT / lang / "index.html", home(lang))
        write(ROOT / lang / "privacy" / "index.html", legal(lang, "privacy"))
        write(ROOT / lang / "delete-account" / "index.html", legal(lang, "delete-account"))
    # Root and old URLs: full pages (for crawlers and Google's OAuth checks)
    # that move visitors on to the page in their language.
    write(ROOT / "index.html", home(DEFAULT, redirect_script()))
    write(ROOT / "privacy.html", legal("en", "privacy", redirect_script(page="privacy/")))
    write(ROOT / "confidentialite.html", legal("fr", "privacy", redirect_script("fr", "privacy/")))
    write(ROOT / "suppression-compte.html", legal("fr", "delete-account", redirect_script("fr", "delete-account/")))
    write(ROOT / "sitemap.xml", sitemap())
    write(ROOT / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print("Built", len(LANGS), "languages")


if __name__ == "__main__":
    main()
