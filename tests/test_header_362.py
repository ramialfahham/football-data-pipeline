"""The header: one row of logo, sections, a fixed search field that does nothing yet, and the gear,
whose panel is built from the site's own parts; the buttons look 38px and keep a 44px tap area."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "site_v2" / "src"
HEADER = (SRC / "components" / "chrome" / "SiteHeader.astro").read_text(encoding="utf-8")
CSS = (SRC / "styles" / "system.css").read_text(encoding="utf-8")


def markup() -> str:
    return HEADER.split("---", 2)[2].split("<script>")[0]


def test_the_row_holds_logo_sections_search_gear_and_menu_in_that_order() -> None:
    order = ["<Logo lang={lang} />", 'class="mainnav"', 'class="searchbox"', 'class="iconbtn search-m"',
             'class="iconbtn gearbtn"', 'class="gpanel"', 'class="iconbtn hamburger"', 'class="drawer"']
    at = [markup().index(part) for part in order]
    assert at == sorted(at)


def test_search_is_inert_until_it_is_built() -> None:
    page = markup()
    box = page[page.index('class="searchbox"'):page.index('class="iconbtn search-m"')]
    assert "<input" not in box and "<form" not in page
    assert "search" not in HEADER.split("<script>")[1].lower().replace("searchparams", "")


def test_the_search_field_is_fixed_and_stands_in_the_row_from_520px() -> None:
    assert re.search(r"\.searchbox \{[^}]*width: 248px;", CSS)
    wide = re.search(r"@media \(min-width: 520px\) \{([^@]*?)\n\}", CSS)
    assert wide and ".searchbox" in wide.group(1) and ".search-m" in wide.group(1)


def test_buttons_are_the_fields_height_and_keep_a_44px_tap_area() -> None:
    assert ".iconbtn, .searchbox { height: 38px;" in CSS
    assert re.search(r"\.iconbtn \{ width: 38px;", CSS)
    assert ".iconbtn::after { content: \"\"; position: absolute; justify-self: center; align-self: center; }" in CSS
    assert re.search(r"^[^{}]*\.iconbtn::after \{ width: 44px; height: 44px; \}", CSS, re.M)


def test_the_gear_panel_is_built_from_the_filter_bar_and_section_head() -> None:
    panel = markup()[markup().index('class="gpanel"'):markup().index('class="iconbtn hamburger"')]
    assert panel.count("<SectionHead") == 3
    assert panel.count("<FilterBar") == 3
    for key in ("settingsLanguage", "settingsTheme", "settingsTimeZone"):
        assert f'"{key}"' in panel
    assert 'id: "gearLang"' in panel and 'id: "gearTz"' in panel and 'name: "g-theme"' in panel


def test_the_gear_names_its_panel_and_reports_whether_it_is_open() -> None:
    assert 'aria-controls="gpanel"' in HEADER
    assert 'aria-expanded="false"' in HEADER
    assert 'id="gpanel" role="group"' in HEADER


def test_the_theme_and_zone_choices_persist_across_pages() -> None:
    script = HEADER.split("<script>")[1]
    assert '"mdp-theme"' in script
    assert "ZONE_KEY" in script


def test_the_header_has_no_bottom_bar() -> None:
    assert "bottombar" not in HEADER and "tabbar" not in HEADER
