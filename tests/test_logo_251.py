"""Tests for the MatchPivot logo: one source for the geometry, an outlined wordmark with no
webfont, one component used by header and footer, and the favicon, app icon and manifest in the head."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from PIL import Image

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site_v2"
LOGO = SITE / "src" / "assets" / "logo"
ICONS = SITE / "src" / "assets" / "icons"
CHROME = SITE / "src" / "components" / "chrome"
DARK = (0x0D, 0x0F, 0x13)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def path_data(svg: str) -> list[str]:
    return re.findall(r'<path[^>]*\sd="([^"]+)"', svg)


def test_favicon_uses_the_small_form_of_the_mark() -> None:
    assert path_data(read(ICONS / "favicon.svg")) == path_data(read(LOGO / "mark-small.svg"))


def test_small_form_is_not_the_large_mark() -> None:
    assert path_data(read(LOGO / "mark-small.svg")) != path_data(read(LOGO / "mark.svg"))


@pytest.mark.parametrize("name", ["mark.svg", "mark-small.svg", "wordmark.svg"])
def test_logo_sources_are_paths_not_text(name: str) -> None:
    svg = read(LOGO / name)
    assert path_data(svg), "no outlined path"
    assert not re.search(r"<text|<tspan|font-family|@font-face|<image", svg)


def test_logo_sources_follow_the_ink_colour() -> None:
    for name in ("mark.svg", "wordmark.svg"):
        svg = read(LOGO / name)
        assert 'fill="currentColor"' in svg
        assert not re.search(r'fill="#|fill:#', svg)


def test_favicon_follows_the_colour_scheme() -> None:
    svg = read(ICONS / "favicon.svg")
    assert "prefers-color-scheme:dark" in svg.replace(" ", "")


def test_the_wordmark_is_match_in_ink_and_pivot_in_the_logo_green() -> None:
    svg = read(LOGO / "wordmark.svg")
    assert re.findall(r"<path(?: class=\"(\w+)\")? d=", svg) == ["", "pv"]
    assert ".brand .logo .pv { fill: var(--logo-green); }" in read(SITE / "src" / "styles" / "system.css")


@pytest.mark.parametrize("host, green, accent", [(r"\.fx", "#3bb072", "#3bb072"),
                                                  (r"\.fx\[data-theme=\"light\"\]", "#008135", "#0a6e3a")])
def test_each_theme_serves_the_logo_green_and_leaves_the_accent(host: str, green: str, accent: str) -> None:
    css = read(SITE / "src" / "styles" / "system.css")
    block = re.search(r"(?m)^%s\s*\{(.*?)^\}" % host, css, re.S)
    assert block, host
    assert re.search(r"--logo-green:\s*%s;" % green, block.group(1))
    assert re.search(r"--accent:\s*%s;" % accent, block.group(1))


def test_the_wordmark_is_150_high_so_the_component_can_place_it() -> None:
    match = re.search(r'viewBox="\S+ \S+ (\S+) (\S+)"', read(LOGO / "wordmark.svg"))
    assert match and float(match.group(2)) == 150


def test_the_component_names_the_link_and_goes_to_the_language_home() -> None:
    source = read(CHROME / "Logo.astro")
    assert "aria-label={BRAND}" in source
    assert "href={localeHref(lang)}" in source
    assert 'class="brand"' in source
    assert 'aria-hidden="true"' in source


def test_the_brand_constant_is_the_product_name() -> None:
    assert 'export const BRAND = "MatchPivot";' in read(SITE / "src" / "i18n" / "strings.ts")


@pytest.mark.parametrize("name", ["SiteHeader.astro", "SiteFooter.astro"])
def test_header_and_footer_render_the_logo_component_only(name: str) -> None:
    source = read(CHROME / name)
    assert source.count("<Logo lang={lang} />") == 1
    assert 'class="brand"' not in source
    assert 'class="iq"' not in source


def test_no_stylesheet_rule_keeps_the_two_tone_text_brand() -> None:
    css = read(SITE / "src" / "styles" / "system.css")
    assert ".brand .iq" not in css
    assert not re.search(r"\.brand\s*\{[^}]*font-weight", css)


def test_the_logo_never_shrinks_in_the_inline_menu_form() -> None:
    css = read(SITE / "src" / "styles" / "system.css")
    assert ".header-in:not(.fit-one) .brand" in css
    shrinking = r"\.site-header \.brand\s*[,{][^}]*\b(flex|width|min-width|max-width)\s*:"
    assert not re.search(shrinking, css), "a shrinking logo would hide the menu's overflow"


def test_logo_loads_no_webfont() -> None:
    assert "@font-face" not in "".join(read(p) for p in LOGO.glob("*.svg"))
    component = read(CHROME / "Logo.astro")
    assert "font-family" not in component
    assert "@font-face" not in component


def imported_assets(source: str) -> dict[str, Path]:
    pairs = re.findall(r'import (\w+) from "([^"]+\.(?:svg|png))\?url";', source)
    return {name: (SITE / "src" / "layouts" / path).resolve() for name, path in pairs}


def test_every_page_head_declares_favicon_app_icon_and_manifest() -> None:
    layout = read(SITE / "src" / "layouts" / "Layout.astro")
    assets = imported_assets(layout)
    links = dict(re.findall(r'<link rel="(icon|apple-touch-icon|manifest)" href=(\{\w+\}|"[^"]+")', layout))
    assert assets[links["icon"].strip("{}")] == ICONS / "favicon.svg"
    assert assets[links["apple-touch-icon"].strip("{}")] == ICONS / "apple-touch-icon.png"
    assert links["manifest"] == '"/manifest.webmanifest"'
    assert (SITE / "src" / "pages" / "manifest.webmanifest.ts").is_file()
    for path in assets.values():
        assert path.is_file(), path


@pytest.mark.parametrize("name,size", [("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512)])
def test_app_icons_are_square_on_the_dark_ground(name: str, size: int) -> None:
    with Image.open(ICONS / name) as img:
        rgb = img.convert("RGB")
    assert rgb.size == (size, size)
    for corner in ((0, 0), (size - 1, 0), (0, size - 1), (size - 1, size - 1)):
        assert rgb.getpixel(corner) == DARK
    assert any(px != DARK for px in rgb.getdata()), "the mark is missing"


def test_manifest_names_the_product_and_points_at_existing_icons_on_the_dark_ground() -> None:
    source = read(SITE / "src" / "pages" / "manifest.webmanifest.ts")
    assert "name: BRAND," in source
    assert "short_name: BRAND," in source
    assert 'const GROUND = "#0d0f13";' in source
    assets = {name: (SITE / "src" / "pages" / path).resolve() for name, path in re.findall(r'import (\w+) from "([^"]+\.png)\?url";', source)}
    icons = re.findall(r'\{ src: (\w+), sizes: "(\d+x\d+)"', source)
    assert icons
    for name, sizes in icons:
        with Image.open(assets[name]) as img:
            assert f"{img.width}x{img.height}" == sizes


def test_no_page_prints_the_old_product_name() -> None:
    sources = [p for p in (SITE / "src").rglob("*") if p.suffix in {".astro", ".ts", ".mjs"}]
    assert not [p for p in sources if "Matchday Pilot" in read(p)]
