// Kick-off times in the fan's time zone. The build prints every kick-off on its served clock; in
// the browser this module rewrites each one from its UTC instant into the zone the fan chose
// (Automatic is the browser's own) and files the rows of a fixture list under that zone's days.
// It formats and files what the page already holds, in the served order; it computes no football
// value.

export const LOCALE = { de: "de-DE", en: "en-GB", fi: "fi-FI" };
export const ZONE_KEY = "mdp-tz";
export const AUTO = "auto";
/** Sent from a Matches page's day after its rows are filed, so the Filter bar re-reads them. */
export const ROWS_FILED = "mdp-rows-filed";

const fmts = new Map();
function fmt(locale, opts) {
  const key = locale + JSON.stringify(opts);
  if (!fmts.has(key)) fmts.set(key, new Intl.DateTimeFormat(locale, opts));
  return fmts.get(key);
}

export function validZone(tz) {
  try {
    fmt("en", { timeZone: tz });
    return true;
  } catch {
    return false;
  }
}

export function browserZone() {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
  } catch {
    return "UTC";
  }
}

/** The zone the fan chose, or the browser's when the choice is Automatic or unknown. */
export function effectiveZone(choice) {
  return choice && choice !== AUTO && validZone(choice) ? choice : browserZone();
}

/** Minutes east of UTC at an instant. */
export function offsetMinutes(ms, tz) {
  const part = fmt("en-US", { timeZone: tz, timeZoneName: "longOffset" }).formatToParts(ms)
    .find((p) => p.type === "timeZoneName")?.value ?? "";
  const m = part.match(/GMT([+-])(\d{2}):?(\d{2})?/);
  return m ? (m[1] === "-" ? -1 : 1) * (Number(m[2]) * 60 + Number(m[3] || 0)) : 0;
}

/** "UTC", "UTC+2", "UTC-3:30": the label the warehouse writes for a zone without an abbreviation. */
export function utcLabel(min) {
  if (!min) return "UTC";
  const a = Math.abs(min);
  const h = Math.floor(a / 60);
  const m = a % 60;
  return `UTC${min < 0 ? "-" : "+"}${h}${m ? `:${String(m).padStart(2, "0")}` : ""}`;
}

/** The zone label at an instant: the time_zones seed's abbreviation, daylight where the offset is
 *  above the zone's standard one, else the UTC offset. */
export function zoneLabel(ms, tz, labels) {
  const off = offsetMinutes(ms, tz);
  const seed = labels[tz];
  if (seed) {
    const y = new Date(ms).getUTCFullYear();
    const std = Math.min(offsetMinutes(Date.UTC(y, 0, 1), tz), offsetMinutes(Date.UTC(y, 6, 1), tz));
    const label = off > std ? seed[1] : seed[0];
    if (label) return label;
  }
  return utcLabel(off);
}

/** An instant served as "2026-11-27 19:30:00+00:00", in milliseconds. */
export function instant(iso) {
  const ms = iso ? Date.parse(iso.replace(" ", "T")) : NaN;
  return Number.isNaN(ms) ? null : ms;
}

/** The forms the build prints (lib/format.ts), in a zone. */
const FORMS = {
  time: { hour: "2-digit", minute: "2-digit", hourCycle: "h23" },
  date: { weekday: "short", day: "numeric", month: "short", year: "numeric" },
  longDate: { weekday: "long", day: "numeric", month: "long" },
  shortDate: { day: "numeric", month: "short" },
  dayYear: { day: "numeric", month: "short", year: "numeric" },
};
export function inZone(form, ms, tz, lang) {
  return fmt(LOCALE[lang], { ...FORMS[form], timeZone: tz }).format(ms);
}

/** The calendar day of an instant in a zone, "2026-11-27". */
export function dayKey(ms, tz) {
  return fmt("en-CA", { year: "numeric", month: "2-digit", day: "2-digit", timeZone: tz }).format(ms);
}

function rowDay(row, tz) {
  const ms = instant(row.dataset.ko);
  return ms == null ? row.dataset.day ?? "" : dayKey(ms, tz);
}

function heading(text) {
  const dh = document.createElement("div");
  dh.className = "dh";
  dh.textContent = text;
  return dh;
}

/** How one group's rows, given in the served order with their day in the zone, are filed, in the
 *  order they stand: a headed list runs day by day with the served order kept within a day, so a
 *  match whose time is not set stands on its served date and no day is headed twice. Each entry
 *  names its row (`i`), whether it shows (on the Matches page only the rows of the page's day) and
 *  whether it opens a day heading (the first shown row of each day). */
export function fileRows(days, pageDay, headed) {
  const order = days.map((_, i) => i);
  if (headed) {
    // A row without a day stays with the row before it.
    const key = [];
    days.forEach((day, i) => key.push(day || (i ? key[i - 1] : "")));
    order.sort((a, b) => (key[a] < key[b] ? -1 : key[a] > key[b] ? 1 : a - b));
  }
  let prev = null;
  return order.map((i) => {
    const day = days[i];
    const on = pageDay == null || day === pageDay;
    const opens = on && headed && day !== prev;
    if (on) prev = day;
    return { i, on, opens };
  });
}

/** One group's rows in the zone, in the order fileRows gives: a day heading on each day, the first
 *  rows shown and the rest in the group's fold. */
function fileGroup(group, tz, lang, pageDay) {
  const rest = group.querySelector(":scope > .fold-rest");
  const rows = [...group.querySelectorAll(":scope > .fxrow, :scope > .fold-rest > .fxrow")];
  if (!rows.length) return 0;
  // Each run starts from the served order, which an earlier run may have rearranged.
  rows.forEach((r, i) => { if (r.dataset.kofAt === undefined) r.dataset.kofAt = String(i); });
  rows.sort((a, b) => Number(a.dataset.kofAt) - Number(b.dataset.kofAt));
  if (!group.dataset.kofShown) {
    group.dataset.kofShown = String(rows.filter((r) => r.parentElement === group && !r.hidden).length);
  }
  if (group.dataset.kofDays === undefined) {
    group.dataset.kofDays = group.querySelector(":scope > .dh, :scope > .fold-rest > .dh") ? "1" : "";
  }
  const shown = Number(group.dataset.kofShown);
  const days = rows.map((r) => rowDay(r, tz));
  const plan = fileRows(days, pageDay, Boolean(group.dataset.kofDays));
  group.querySelectorAll(":scope > .dh, :scope > .fold-rest > .dh").forEach((d) => d.remove());
  const foldIn = group.querySelector(":scope > .fold-in");
  const place = (node, folded) => (folded ? rest.append(node) : foldIn ? foldIn.before(node) : group.append(node));
  let n = 0;
  plan.forEach(({ i, on, opens }) => {
    const r = rows[i];
    const folded = Boolean(rest) && n >= shown;
    r.hidden = !on;
    if (opens) {
      const ms = instant(r.dataset.ko);
      place(heading(ms == null ? r.dataset.dayText ?? days[i] : inZone("date", ms, tz, lang)), folded);
    }
    place(r, folded);
    if (on) n += 1;
  });
  if (rest) {
    const more = n > shown;
    foldIn.hidden = !more;
    group.querySelector(":scope > .fold-ctl").hidden = !more;
    const label = group.querySelector(":scope > .fold-ctl .closed");
    if (label?.dataset.all) label.textContent = label.dataset.all.replace("{n}", String(n));
  }
  if (pageDay != null) group.hidden = n === 0;
  return n;
}

/** Every kick-off of the page in the zone. */
export function applyZone(root, tz, lang, labels) {
  for (const el of root.querySelectorAll("[data-ko][data-kof]")) {
    const ms = instant(el.dataset.ko);
    if (ms == null) continue;
    const form = el.dataset.kof;
    if (form === "row") {
      const t = el.querySelector(".t");
      const z = el.querySelector(".rowtz");
      if (t) t.textContent = inZone("time", ms, tz, lang);
      if (z) z.textContent = zoneLabel(ms, tz, labels);
    } else if (form === "timeZone") {
      el.textContent = `${inZone("time", ms, tz, lang)} ${zoneLabel(ms, tz, labels)}`;
    } else if (FORMS[form]) {
      el.textContent = inZone(form, ms, tz, lang);
    }
  }
  // A match whose time is not set keeps its served date, and its zone label is the fan's.
  for (const el of root.querySelectorAll("[data-kotz]")) {
    const ms = instant(el.dataset.kotz);
    const z = el.querySelector(".rowtz");
    if (ms != null && z) z.textContent = zoneLabel(ms, tz, labels);
  }
  for (const day of root.querySelectorAll("[data-matchday]")) {
    const groups = [...day.querySelectorAll(".fxgroup")];
    const n = groups.reduce((sum, g) => sum + fileGroup(g, tz, lang, day.dataset.matchday), 0);
    const empty = day.querySelector("[data-matchday-empty]");
    if (empty) empty.hidden = n > 0;
    day.dispatchEvent(new Event(ROWS_FILED, { bubbles: true }));
  }
  for (const group of root.querySelectorAll(".fxgroup")) {
    if (group.closest("[data-matchday]")) continue;
    if (group.querySelector(":scope > .dh, :scope > .fold-rest > .dh") || group.dataset.kofDays) fileGroup(group, tz, lang, null);
  }
}
