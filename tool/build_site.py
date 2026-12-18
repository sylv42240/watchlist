"""Builds the website pages from src/ (run from the repo root: python tool/build_site.py).

src/strings/<lang>.json   page chrome: titles, nav, footer, date format
src/pages/<lang>/*.html   page content: home, privacy, delete-account
src/changelog.json        release notes, every language in one entry

Writes /<lang>/, /<lang>/privacy/, /<lang>/delete-account/ for each
language, the root page (English, sends visitors to their language) and
the old URLs that app versions up to 4.2.6 open (confidentialite.html,
privacy.html, /#nouveautes): full copies that move on to the new page.
Never edit the generated files: edit src/ and run this script.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SITE = "https://watchlist.seracapital.fr"
LANGS = ["fr", "en", "es", "de", "it", "pt"]
DEFAULT = "en"
# Page key -> path under /<lang>/.
PAGES = {"home": "", "privacy": "privacy/", "delete-account": "delete-account/"}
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


def home(lang, extra_head=""):
    t = strings(lang)
    body = content(lang, "home").replace("    <!-- CHANGELOG -->", changelog(lang, t))
    home_script = (ROOT / "tool" / "home.js").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Watch List</title>
<meta name="description" content="{t["home_description"]}">
<meta name="theme-color" content="#1c1d22">
<meta name="apple-itunes-app" content="app-id=1641134141">
<link rel="icon" href="/icon.png">
<link rel="apple-touch-icon" href="/icon.png">
<link rel="canonical" href="{url(lang, "home")}">
{alternates("home")}
<meta property="og:title" content="Watch List">
<meta property="og:description" content="{t["og_description"]}">
<meta property="og:image" content="{SITE}/banner.png">
<meta property="og:url" content="{url(lang, "home")}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:site" content="@Watch_List_App">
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
    print("Built", len(LANGS), "languages")


if __name__ == "__main__":
    main()
