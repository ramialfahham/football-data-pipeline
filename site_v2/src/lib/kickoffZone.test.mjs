// Pins how `kickoffZone.mjs` prints a kick-off in the fan's time zone: the zone it takes, the
// label beside the time, the day a match falls on, and the printed forms. The last tests drive
// `applyZone` over a stand-in for the parts of the page's DOM the script touches: rows move under
// the zone's day, headings open each day, the fold counts the day's rows, a group with none is
// hidden, a second run changes nothing, and the Filter bar then offers only what still shows.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { AUTO, ROWS_FILED, applyZone, dayKey, effectiveZone, fileRows, inZone, instant, offsetMinutes, utcLabel, validZone, zoneLabel } from "./kickoffZone.mjs";
import { settled, shownRows } from "./filterBar.mjs";

const zones = JSON.parse(readFileSync(new URL("./timeZones.json", import.meta.url), "utf8"));
const at = (iso) => instant(iso);

test("a served kick-off reads as its UTC instant", () => {
  assert.equal(at("2026-11-27 19:30:00+00:00"), Date.UTC(2026, 10, 27, 19, 30));
  assert.equal(instant(null), null);
  assert.equal(instant("not a time"), null);
});

test("Automatic and an unknown zone take the browser's zone", () => {
  const browser = Intl.DateTimeFormat().resolvedOptions().timeZone;
  assert.equal(effectiveZone(AUTO), browser);
  assert.equal(effectiveZone("Mars/Olympus"), browser);
  assert.equal(effectiveZone(null), browser);
  assert.equal(effectiveZone("Asia/Tokyo"), "Asia/Tokyo");
  assert.equal(validZone("Mars/Olympus"), false);
});

test("the offset follows daylight saving", () => {
  assert.equal(offsetMinutes(Date.UTC(2026, 0, 15), "Europe/Berlin"), 60);
  assert.equal(offsetMinutes(Date.UTC(2026, 6, 15), "Europe/Berlin"), 120);
  assert.equal(offsetMinutes(Date.UTC(2026, 6, 15), "Asia/Kolkata"), 330);
  assert.equal(offsetMinutes(Date.UTC(2026, 6, 15), "America/St_Johns"), -150);
});

test("a zone without an abbreviation is labelled by its offset", () => {
  assert.equal(utcLabel(0), "UTC");
  assert.equal(utcLabel(540), "UTC+9");
  assert.equal(utcLabel(-150), "UTC-2:30");
});

test("the label is the warehouse's abbreviation, the daylight one in summer", () => {
  assert.equal(zoneLabel(Date.UTC(2026, 10, 27, 19, 30), "Europe/Berlin", zones.labels), "CET");
  assert.equal(zoneLabel(Date.UTC(2026, 6, 4, 19, 30), "Europe/Berlin", zones.labels), "CEST");
  assert.equal(zoneLabel(Date.UTC(2026, 10, 27, 19, 30), "UTC", zones.labels), "UTC");
  assert.equal(zoneLabel(Date.UTC(2026, 10, 27, 19, 30), "Asia/Tokyo", {}), "UTC+9");
});

test("a southern zone's daylight time falls in the January half", () => {
  assert.equal(zoneLabel(Date.UTC(2026, 0, 10, 8), "Australia/Sydney", zones.labels), "AEDT");
  assert.equal(zoneLabel(Date.UTC(2026, 6, 10, 8), "Australia/Sydney", zones.labels), "AEST");
});

test("a late kick-off falls on the next day further east and the previous day further west", () => {
  const ms = at("2026-11-23 19:45:00+00:00");
  assert.equal(dayKey(ms, "UTC"), "2026-11-23");
  assert.equal(dayKey(ms, "Asia/Tokyo"), "2026-11-24");
  assert.equal(dayKey(at("2026-11-23 01:00:00+00:00"), "America/Los_Angeles"), "2026-11-22");
});

test("the printed forms are the build's, in the zone", () => {
  const ms = at("2026-11-23 17:00:00+00:00");
  assert.equal(inZone("time", ms, "UTC", "en"), "17:00");
  assert.equal(inZone("time", ms, "Asia/Tokyo", "en"), "02:00");
  assert.equal(inZone("date", ms, "Asia/Tokyo", "en"), "Tue, 24 Nov 2026");
  assert.equal(inZone("shortDate", ms, "UTC", "de"), "23. Nov.");
});

test("every city of the list is a zone the browser knows, named in the three languages", () => {
  for (const [zone, names] of Object.entries(zones.cities)) {
    assert.ok(validZone(zone), zone);
    assert.equal(names.length, 3, zone);
    assert.ok(names.every((n) => typeof n === "string" && n.length), zone);
  }
});

test("rows keep the served order: a heading opens each run of a day, and only the page's day shows", () => {
  const days = ["2026-11-22", "2026-11-23", "2026-11-23", "2026-11-24"];
  assert.deepEqual(fileRows(days, null, true).map((p) => [p.on, p.opens]), [
    [true, true], [true, true], [true, false], [true, true],
  ]);
  assert.deepEqual(fileRows(days, "2026-11-23", false).map((p) => [p.on, p.opens]), [
    [false, false], [true, false], [true, false], [false, false],
  ]);
});

test("a list served in kick-off order runs forward through the days of every zone the site offers", () => {
  const served = ["2026-11-21 23:30:00+00:00", "2026-11-22 01:00:00+00:00", "2026-11-22 10:30:00+00:00",
    "2026-11-22 11:30:00+00:00", "2026-11-22 23:59:00+00:00", "2026-11-23 13:00:00+00:00"].map(at);
  for (const zone of ["UTC", ...Object.keys(zones.cities)]) {
    const days = served.map((ms) => dayKey(ms, zone));
    const heads = days.filter((_, i) => fileRows(days, null, true)[i].opens);
    assert.deepEqual(heads, [...new Set(days)], zone);
    assert.deepEqual(heads, [...heads].sort(), zone);
  }
});

test("the zones the site offers lie within the UTC-12 to UTC+14 that mart_match_days serves days for", () => {
  const mart = readFileSync(new URL("../../../dbt_project/models/5_marts/shared/mart_match_days.sql", import.meta.url), "utf8");
  assert.match(mart, /timestamp_sub\(r\.kickoff_datetime, interval 12 hour\)/);
  assert.match(mart, /timestamp_add\(r\.kickoff_datetime, interval 14 hour\)/);
  for (const zone of Object.keys(zones.cities)) {
    for (let month = 0; month < 12; month += 1) {
      const off = offsetMinutes(Date.UTC(2026, month, 15), zone);
      assert.ok(off >= -12 * 60 && off <= 14 * 60, `${zone} ${off}`);
    }
  }
});

const camel = (name) => name.replace(/-(\w)/g, (_, c) => c.toUpperCase());

class Node {
  constructor({ cls = "", data = {}, hidden = false, text = "" } = {}, children = []) {
    this.classes = cls.split(" ").filter(Boolean);
    this.dataset = { ...data };
    this.hidden = hidden;
    this.textContent = text;
    this.parentElement = null;
    this.children = [];
    this.events = [];
    this.append(...children);
  }
  get className() { return this.classes.join(" "); }
  set className(value) { this.classes = value.split(" ").filter(Boolean); }
  remove() {
    if (!this.parentElement) return;
    const kids = this.parentElement.children;
    kids.splice(kids.indexOf(this), 1);
    this.parentElement = null;
  }
  append(...nodes) {
    for (const node of nodes) {
      node.remove();
      node.parentElement = this;
      this.children.push(node);
    }
  }
  before(node) {
    node.remove();
    node.parentElement = this.parentElement;
    const kids = this.parentElement.children;
    kids.splice(kids.indexOf(this), 0, node);
  }
  matches(compound) {
    const parts = compound.match(/\.[\w-]+|\[data-[\w-]+\]/g);
    assert.equal(parts?.join(""), compound, `the stand-in cannot read ${compound}`);
    return parts.every((p) => (p[0] === "."
      ? this.classes.includes(p.slice(1))
      : camel(p.slice(6, -1)) in this.dataset));
  }
  descendants() { return this.children.flatMap((c) => [c, ...c.descendants()]); }
  /** Compounds joined by spaces and `>`, `:scope` first, in a comma list; document order. */
  querySelectorAll(selector) {
    const chains = selector.split(",").map((s) => s.trim().split(/\s+/));
    const fits = (node, chain) => {
      const hit = (n, want) => (want === ":scope" ? n === this : n.matches(want));
      let at = node;
      let i = chain.length - 1;
      if (!hit(at, chain[i])) return false;
      while (i > 0) {
        const child = chain[i - 1] === ">";
        i -= child ? 2 : 1;
        at = at.parentElement;
        while (!child && at && !hit(at, chain[i])) at = at.parentElement;
        if (!at || !hit(at, chain[i])) return false;
      }
      return true;
    };
    return this.descendants().filter((n) => chains.some((c) => fits(n, c)));
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }
  closest(compound) {
    let at = this;
    while (at && !at.matches(compound)) at = at.parentElement;
    return at;
  }
  dispatchEvent(event) { this.events.push(event.type); return true; }
}

globalThis.document = { createElement: () => new Node() };

const el = (spec, ...children) => new Node(spec, children);
const row = (id, ko, hidden = false) => el(
  { cls: "fxrow", data: { id, ko: `2026-11-${ko}:00+00:00`, kof: "row" }, hidden },
  el({ cls: "t", text: "served" }),
  el({ cls: "rowtz", text: "served" }),
);
const fold = (rows, hidden) => [
  el({ cls: "fold-in", hidden }),
  el({ cls: "fold-rest" }, ...rows),
  el({ cls: "fold-ctl", hidden }, el({ cls: "closed", data: { all: "Show all {n}" }, text: "built" })),
];

/** What a group shows, as the reader meets it: the headings and rows before the fold, then in it. */
function shape(group) {
  const read = (nodes) => nodes.filter((n) => !n.hidden && (n.classes.includes("fxrow") || n.classes.includes("dh")))
    .map((n) => (n.classes.includes("dh") ? `# ${n.textContent}` : n.dataset.id));
  const rest = group.querySelector(":scope > .fold-rest");
  const ctl = group.querySelector(":scope > .fold-ctl");
  return {
    hidden: group.hidden,
    open: read(group.children),
    folded: rest ? read(rest.children) : [],
    fold: ctl && !ctl.hidden ? ctl.querySelector(".closed").textContent : null,
  };
}
const order = (group) => group.querySelectorAll(".fxrow").map((r) => r.dataset.id);

/** A Matches page's day, 23 November, as the build writes it on the UTC clock: three groups, the
 *  neighbouring days' matches hidden among their own. */
function matchesDay() {
  const club = el({ cls: "fxgroup", data: { kofShown: "3", entityType: "club", confederation: "UEFA" } },
    row("a", "22T14:00", true), row("b", "22T16:00", true), row("c", "23T08:00"), row("d", "23T12:00"),
    row("e", "23T14:00"), ...fold([row("f", "23T16:00")], false));
  const three = el({ cls: "fxgroup", data: { kofShown: "3", entityType: "club", confederation: "AFC" } },
    row("g", "23T01:00"), row("h", "23T02:00"), row("i", "23T03:00"),
    ...fold([row("j", "23T20:00")], false));
  const national = el({ cls: "fxgroup", data: { kofShown: "3", entityType: "national", confederation: "CONCACAF" }, hidden: true },
    row("k", "23T23:30", true), ...fold([], true));
  const empty = el({ data: { matchdayEmpty: "" }, hidden: true });
  const day = el({ data: { matchday: "2026-11-23" } }, empty, club, three, national);
  return { root: el({}, day), day, empty, club, three, national };
}

test("a zone's day shows its own rows in the served order, with the fold counting them", () => {
  const page = matchesDay();
  applyZone(page.root, "Asia/Tokyo", "en", {});
  assert.deepEqual(shape(page.club), { hidden: false, open: ["b", "c", "d"], folded: ["e"], fold: "Show all 4" });
  assert.deepEqual(shape(page.three), { hidden: false, open: ["g", "h", "i"], folded: [], fold: null },
    "as many rows as the group shows leave nothing to fold");
  assert.equal(page.three.querySelector(":scope > .fold-in").hidden, true);
  assert.equal(page.national.hidden, true);
  assert.deepEqual(order(page.club), ["a", "b", "c", "d", "e", "f"], "nothing is reordered");
  assert.equal(page.empty.hidden, true);
  const moved = page.club.querySelectorAll(".fxrow")[1];
  assert.equal(moved.querySelector(".t").textContent, "01:00");
  assert.equal(moved.querySelector(".rowtz").textContent, "UTC+9");
});

test("a second run in the same zone changes nothing, and the way back restores the UTC day", () => {
  const page = matchesDay();
  const all = () => [page.club, page.three, page.national].map((g) => [shape(g), order(g)]);
  applyZone(page.root, "UTC", "en", {});
  const utc = all();
  assert.deepEqual(shape(page.club), { hidden: false, open: ["c", "d", "e"], folded: ["f"], fold: "Show all 4" });
  assert.deepEqual(shape(page.national), { hidden: false, open: ["k"], folded: [], fold: null });
  applyZone(page.root, "Asia/Tokyo", "en", {});
  const tokyo = all();
  applyZone(page.root, "Asia/Tokyo", "en", {});
  assert.deepEqual(all(), tokyo);
  applyZone(page.root, "UTC", "en", {});
  assert.deepEqual(all(), utc);
});

test("a day with no match in the zone shows its caption", () => {
  const page = matchesDay();
  page.day.dataset.matchday = "2026-12-24";
  applyZone(page.root, "UTC", "en", {});
  assert.equal(page.empty.hidden, false);
  assert.deepEqual([page.club, page.three, page.national].map((g) => g.hidden), [true, true, true]);
});

test("after the rows are filed the day says so, and the filters keep only what shows", () => {
  const page = matchesDay();
  applyZone(page.root, "Asia/Tokyo", "en", {});
  assert.deepEqual(page.day.events, [ROWS_FILED]);
  const shown = shownRows([page.club, page.three, page.national]);
  assert.deepEqual(shown.map((r) => [r.entity, r.region]), [["club", "UEFA"], ["club", "AFC"]]);
  assert.deepEqual(settled(shown, { entity: "national", region: "" }), { entity: "", region: "" },
    "a choice that matches nothing shown is cleared");
  assert.deepEqual(settled(shown, { entity: "national", region: "AFC" }), { entity: "", region: "AFC" });
  assert.deepEqual(settled(shown, { entity: "club", region: "UEFA" }), { entity: "club", region: "UEFA" });
});

test("a row hidden outside a Matches page still carries its filter choice", () => {
  assert.equal(shownRows([el({ data: { entityType: "club" }, hidden: true })]).length, 1);
});

test("a headed list opens a heading on each day of the zone and keeps the served order", () => {
  const list = el({ cls: "fxgroup" }, el({ cls: "dh", text: "built" }),
    row("a", "22T14:00"), row("b", "22T16:00"), row("c", "22T18:00"));
  const root = el({}, list);
  applyZone(root, "Asia/Tokyo", "en", {});
  const tokyo = ["# Sun, 22 Nov 2026", "a", "# Mon, 23 Nov 2026", "b", "c"];
  assert.deepEqual(shape(list).open, tokyo);
  applyZone(root, "Asia/Tokyo", "en", {});
  assert.deepEqual(shape(list).open, tokyo);
  applyZone(root, "UTC", "en", {});
  assert.deepEqual(shape(list).open, ["# Sun, 22 Nov 2026", "a", "b", "c"]);
});

test("a match whose time is not set stands on its served date, and the days still run in order", () => {
  const tbd = el(
    { cls: "fxrow", data: { id: "tbd", day: "2026-11-22", dayText: "Sun, 22 Nov 2026", kotz: "2026-11-22 00:00:00+00:00" } },
    el({ cls: "t", text: "TBC" }),
    el({ cls: "rowtz", text: "CET" }),
  );
  const list = el({ cls: "fxgroup" }, el({ cls: "dh", text: "built" }), row("a", "21T22:00"), tbd, row("c", "22T02:00"));
  const root = el({}, list);
  applyZone(root, "America/Los_Angeles", "en", {});
  assert.deepEqual(shape(list).open, ["# Sat, 21 Nov 2026", "a", "c", "# Sun, 22 Nov 2026", "tbd"]);
  assert.equal(tbd.querySelector(".t").textContent, "TBC");
  assert.equal(tbd.querySelector(".rowtz").textContent, "UTC-8");
  applyZone(root, "UTC", "en", {});
  assert.deepEqual(shape(list).open, ["# Sat, 21 Nov 2026", "a", "# Sun, 22 Nov 2026", "tbd", "c"]);
});

test("a headed list's days run in date order with the served order kept within a day", () => {
  const plan = fileRows(["2026-11-21", "2026-11-22", "2026-11-21", "2026-11-22"], null, true);
  assert.deepEqual(plan.map((p) => [p.i, p.opens]), [[0, true], [2, false], [1, true], [3, false]]);
  assert.deepEqual(fileRows(["2026-11-22", "2026-11-21"], null, false).map((p) => p.i), [0, 1]);
});
