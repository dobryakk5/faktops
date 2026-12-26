"""Synchronize the shared navigation and entry points across static pages."""

from pathlib import Path
from review import review
import argparse
import re

ROOT = Path(__file__).resolve().parents[2]
HOME_INTRO = Path(__file__).resolve().parents[1] / "templates" / "home-intro.html"
STYLE = '<link rel="stylesheet" href="/site-navigation.css">'
SCRIPT = '<script src="/site-navigation.js" defer></script>'
PUBLIC_PAGES = (
    "index.html",
    "pilot.html",
    "local-ai.html",
    "privacy.html",
    "use-cases.html",
    "avtomatizaciya-biznes-processov.html",
    "kak-vybrat-podryadchika-po-ii.html",
    "kalkulyator-ii.html",
    "bezopasnost-ii-agentov.html",
    "prompt-injection.html",
    "materialy.html",
    "ushcherb-ot-ii-avtomatizacii.html",
    "effekt-ot-vnedreniya-ii.html",
    "diagnostika.html",
)
LINKS = (
    ("Решения", "/use-cases.html"),
    ("Как внедряем", "/pilot.html"),
    ("Безопасность", "/bezopasnost-ii-agentov.html"),
    ("Калькулятор", "/kalkulyator-ii.html"),
    ("Материалы", "/materialy.html"),
)


def navigation(route):
    links = []
    for label, href in LINKS:
        current = ""
        if route == href:
            current = ' aria-current="page"'
        elif href == "/use-cases.html" and route.startswith("/solutions/"):
            current = ' aria-current="location"'
        elif href == "/bezopasnost-ii-agentov.html" and route in ("/prompt-injection.html", "/local-ai.html"):
            current = ' aria-current="location"'
        elif href == "/materialy.html" and route in (
            "/avtomatizaciya-biznes-processov.html", "/kak-vybrat-podryadchika-po-ii.html",
            "/ushcherb-ot-ii-avtomatizacii.html",
            "/effekt-ot-vnedreniya-ii.html",
        ):
            current = ' aria-current="location"'
        links.append(f'<a href="{href}"{current}>{label}</a>')
    items = "".join(links)
    current_home = ' aria-current="page"' if route == "/" else ""
    return (
        '<header class="site-header" data-site-navigation>\n'
        '  <div class="site-header__bar">\n'
        f'    <a class="site-header__brand" href="/" aria-label="FaktOps, главная"{current_home}>'
        '<span class="site-header__mark" aria-hidden="true"></span>'
        '<span>Fakt<span class="site-header__brand-accent">Ops</span></span></a>\n'
        '    <nav class="site-header__links site-header__desktop" aria-label="Основное меню">'
        f'{items}</nav>\n'
        '    <details class="site-header__mobile"><summary>Меню</summary>'
        f'<nav class="site-header__links" aria-label="Основное меню">{items}</nav></details>\n'
        f'    <a class="site-header__cta" href="{"/" if route == "/privacy.html" else ""}#review">Бесплатный разбор</a>\n'
        '  </div>\n'
        '</header>'
    )


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}")
    return source.replace(old, new, 1)


def apply_navigation(source, route):
    source = re.sub(r'<header\b[^>]*\bdata-site-navigation\b[^>]*>.*?</header>\n?', "", source, flags=re.S)
    source = re.sub(r'<header class="top">.*?</header>\n?', "", source, flags=re.S)
    if STYLE not in source:
        source = replace_once(source, "</head>", STYLE + "\n</head>")
    if SCRIPT not in source:
        source = replace_once(source, "</head>", SCRIPT + "\n</head>")
    source, body_count = re.subn(r"(<body\b[^>]*>)\n?", lambda m: m[1] + "\n" + navigation(route) + "\n", source)
    if body_count != 1:
        raise ValueError(f"Expected one body in {route}")
    if route == "/" and 'id="start-by-task"' not in source:
        old_hero = re.search(r'<section class="hero">.*?</section>', source, re.S)
        dashboard_start = '<div aria-label="Демонстрационный интерфейс отчёта" class="dashboard">'
        if not old_hero or dashboard_start not in old_hero[0]:
            raise ValueError("Missing homepage report example")
        dashboard = dashboard_start + old_hero[0].split(dashboard_start, 1)[1]
        dashboard = dashboard.rsplit("</div></section>", 1)[0]
        new_hero = HOME_INTRO.read_text(encoding="utf-8").replace("{{DASHBOARD}}", dashboard)
        source = replace_once(source, old_hero[0], new_hero.rstrip())
    if route == "/pilot.html" and 'id="pilot-request"' not in source:
        source = replace_once(source, '<section class="cta">', '<section class="cta" id="pilot-request">')
    if route == "/use-cases.html" and 'id="materials"' not in source:
        start = '<p><a class="text-link" href="/avtomatizaciya-biznes-processov.html">'
        end = 'Как выбрать подрядчика по внедрению ИИ</a></p>'
        first = source.index(start)
        last = source.index(end, first) + len(end)
        materials = source[first:last].replace("<p>", "<li>").replace("</p>", "</li>")
        source = (
            source[:first] + '<nav class="catalog-materials" id="materials" aria-label="Материалы о внедрении ИИ"><ul>'
            + materials + "</ul></nav>" + source[last:]
        )
    if route == "/use-cases.html" and 'href="/diagnostika.html"' not in source:
        title = '<h1>Каталог ИИ-решений для бизнеса</h1>'
        source = replace_once(source, title, title + '<p style="margin-top:18px"><a class="btn primary" href="/diagnostika.html">Подобрать решение за 5 вопросов →</a></p>')
    source = review(source, route)
    return source.replace('href="/use-cases.html#agent-safety"', 'href="/bezopasnost-ii-agentov.html"')


def public_pages(root):
    for name in PUBLIC_PAGES:
        yield root / name, "/" if name == "index.html" else "/" + name
    for page in sorted((root / "public-solutions").rglob("index.html")):
        yield page, "/solutions/" + page.parent.relative_to(root / "public-solutions").as_posix() + "/"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    root = parser.parse_args().root
    pages = [
        (page, apply_navigation(page.read_text(encoding="utf-8"), route))
        for page, route in public_pages(root)
    ]
    for page, source in pages:
        page.write_text(source, encoding="utf-8")
    print(f"Synchronized navigation on {len(pages)} pages.")


if __name__ == "__main__":
    main()
