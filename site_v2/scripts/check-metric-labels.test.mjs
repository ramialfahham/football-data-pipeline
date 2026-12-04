// Metric labels resolve from the catalogue, per locale (#370).
//
// Runs in `npm test`, which `prebuild` runs, so this gates the BUILD and not only CI. Each test below
// is one of #370's locked acceptance criteria.
//
// Parses the TypeScript as TEXT rather than importing it, which is the house pattern here:
// `check-page-specs.mjs` extracts the EN key set from `strings.ts` the same way, because `node --test`
// cannot import `.ts` and adding a transpile step for four assertions would not earn its cost.

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const SITE = join(HERE, "..");
const REPO = join(SITE, "..");

const strings = readFileSync(join(SITE, "src/i18n/strings.ts"), "utf8");
const rowsSrc = readFileSync(join(SITE, "src/lib/metricRows.ts"), "utf8");
const LOCALES = ["EN", "DE", "FI"];

/** Each catalogue label key with the name its term gives it in one language. ANY dotted key, not
 * just `metrics.*.label`: the catalogue's player metrics live in a second namespace. */
function labelBlock(loc) {
  const m = strings.match(/const METRIC_TERMS: Record<string, string> = \{([\s\S]*?)\n\};/);
  assert.ok(m, "METRIC_TERMS not found in strings.ts");
  const per90 = strings.match(/const PER_90 = new Set\(\[([\s\S]*?)\]\);/);
  assert.ok(per90, "PER_90 not found in strings.ts");
  const chrome = chromeBlock(loc);
  const out = new Map();
  for (const [, key, term] of m[1].matchAll(/"([A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+)":\s*"([A-Za-z0-9_]+)"/g)) {
    const name = chrome.get(term);
    if (name !== undefined) out.set(key, per90[1].includes(`"${key}"`) ? `${name} ${chrome.get("per90")}` : name);
  }
  return out;
}

/** The keys that hold a metric's name: the terms METRIC_TERMS points to. */
const metricTermKeys = new Set([...strings.match(/const METRIC_TERMS: Record<string, string> = \{([\s\S]*?)\n\};/)[1]
  .matchAll(/:\s*"([A-Za-z0-9_]+)"/g)].map((x) => x[1]));

const labels = Object.fromEntries(LOCALES.map((l) => [l, labelBlock(l)]));
const servedRows = [
  ...JSON.parse(readFileSync(join(SITE, "src/data/metric_rows.json"), "utf8")).rows,
  ...JSON.parse(readFileSync(join(SITE, "src/data/player_metric_rows.json"), "utf8")).rows,
];
const rowKeys = [
  ...servedRows.map((r) => r.label_i18n_key),
  ...[...rowsSrc.matchAll(/label_i18n_key:\s*"(metrics\.[A-Za-z0-9_]+\.label)"/g)].map((m) => m[1]),
];
/** Every .astro file under src/, for the names a component or page asks for by a literal key. */
function astroFiles(dir) {
  return readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? astroFiles(join(dir, e.name)) : e.name.endsWith(".astro") ? [join(dir, e.name)] : []);
}
const componentKeys = astroFiles(join(SITE, "src")).flatMap((f) => {
  const text = readFileSync(f, "utf8");
  const consts = new Map([...text.matchAll(/const ([A-Z_]+) = "((?:metrics|playerMetrics)\.[A-Za-z0-9_]+\.label)"/g)]
    .map((m) => [m[1], m[2]]));
  return [...text.matchAll(/(?:metricLabel|metricInSentence)\(lang,\s*(?:"((?:metrics|playerMetrics)\.[A-Za-z0-9_]+\.label)"|([A-Z_]+))\)/g)]
    .map((m) => m[1] ?? consts.get(m[2])).filter(Boolean);
});

/** The catalogue rows, as {metric_id, entity, label_i18n_key}. Naive comma split, which is safe
 * for exactly these three columns: they are the first three, and `description` — the only field
 * that carries commas — comes after them. */
function catalogueRows() {
  const lines = readFileSync(join(REPO, "dbt_project/seeds/metric_catalogue.csv"), "utf8")
    .split(/\r?\n/);
  const header = lines[0].split(",");
  const [id, entity, key] = ["metric_id", "entity", "label_i18n_key"].map((c) => header.indexOf(c));
  assert.ok(id >= 0 && entity > 0 && key > 0, "metric_catalogue.csv is missing a required column");
  return lines.slice(1).filter(Boolean).map((l) => l.split(","))
    .map((c) => ({ metric_id: c[id], entity: c[entity], label_i18n_key: c[key] }));
}

/** The board label keys of Home (#40), the Rankings tab and Match leaders, derived from the places
 * that own them: the board lists and the catalogue's own `label_i18n_key`.
 *
 * ⚠ NOT read from `src/data/landing.json`, and that is deliberate. A board with no data is omitted
 * from the payload by design, so a payload-derived list would make a legitimately empty board
 * turn this test red — a
 * build failure over something the DESIGN says is silent. `assert_mart_leaderboards_every_home_
 * board_has_a_leader` is what notices a vanished board. This list must not move with the data. */
const exportSrc = readFileSync(join(REPO, "scripts/export_site_data.py"), "utf8");

/** The label keys of one board tuple in the export, resolved through the catalogue for its entity. */
function boardTuple(name, entity, atLeast) {
  const block = exportSrc.match(new RegExp(`${name}\\s*=\\s*\\(([^)]*)\\)`));
  assert.ok(block, `could not find ${name} in scripts/export_site_data.py`);
  const ids = [...block[1].matchAll(/"([a-z0-9_]+)"/g)].map((m) => m[1]);
  assert.ok(ids.length >= atLeast, `parsed only ${ids.length} ${name} ids — the tuple regex broke`);
  const rows = catalogueRows().filter((r) => r.entity === entity);
  return ids.map((id) => {
    const row = rows.find((r) => r.metric_id === id);
    assert.ok(row?.label_i18n_key, `no ${entity} catalogue row with a label_i18n_key for board ${id}`);
    return row.label_i18n_key;
  });
}

// The Home boards, the competition page's Rankings tab and the played match page's Match leaders,
// resolved the same way, so a board label missing in a locale is red here before the page ships it
// blank.
/** The Home Top players board label keys, from the board list's one owner, the home_boards seed. */
function homePlayerBoards() {
  const lines = readFileSync(join(REPO, "dbt_project/seeds/home_boards.csv"), "utf8").split(/\r?\n/);
  const ids = lines.slice(1).filter(Boolean).map((l) => l.split(","))
    .filter((c) => c[0] === "player").map((c) => c[1]);
  assert.ok(ids.length >= 4, `read only ${ids.length} Home player boards from home_boards.csv`);
  const rows = catalogueRows().filter((r) => r.entity === "player");
  return ids.map((id) => {
    const row = rows.find((r) => r.metric_id === id);
    assert.ok(row?.label_i18n_key, `no player catalogue row with a label_i18n_key for board ${id}`);
    return row.label_i18n_key;
  });
}

const boardKeys = [
  ...homePlayerBoards(),
  ...boardTuple("_COMPETITION_TEAM_BOARDS", "team", 12),
  ...boardTuple("_COMPETITION_PLAYER_BOARDS", "player", 13),
  ...boardTuple("_MATCH_PLAYER_BOARDS", "player", 7),
  ...boardTuple("_MATCH_WATCH_BOARDS", "player", 2),
];

/** The metric GROUPS (#152): keys and order from the export's copy of the catalogue
 * (`src/data/metric_groups.json`, pinned to the seed by `tests/test_metric_groups.py`); a name per
 * locale under `metricGroups.<key>.label`. */
const groupJson = JSON.parse(readFileSync(join(SITE, "src/data/metric_groups.json"), "utf8"));
const groupIds = groupJson.groups.map((g) => g.key);
const groupKeys = groupIds.map((k) => `metricGroups.${k}.label`);

test("the metric groups come from the catalogue and every one has a name in every locale", () => {
  assert.ok(groupIds.length >= 8, `parsed only ${groupIds.length} groups from metric_groups.json`);
  assert.deepEqual(groupJson.groups.map((g) => g.order), groupIds.map((_, i) => i + 1),
    "metric_groups.json is not one row per group at positions 1..N");
  for (const loc of LOCALES) {
    const missing = groupKeys.filter((k) => !labels[loc].get(k));
    assert.deepEqual(missing, [], `${loc} has no group name for: ${missing.join(", ")}`);
    const stray = [...labels[loc].keys()].filter((k) => k.startsWith("metricGroups.") && !groupKeys.includes(k));
    assert.deepEqual(stray, [], `${loc} names a group the catalogue does not define: ${stray.join(", ")}`);
  }
});

test("every metric name the page asks for resolves in all three locales", () => {
  const asked = [...new Set([...rowKeys, ...componentKeys, ...boardKeys, ...groupKeys])];
  assert.ok(asked.length >= 22, `expected >=22 metric names in use, found ${asked.length}`);
  for (const loc of LOCALES) {
    const missing = asked.filter((k) => !labels[loc].get(k));
    assert.deepEqual(missing, [],
      `${loc} has no label for: ${missing.join(", ")}. t()'s sibling metricLabel() falls back to ` +
      `English, so a gap here silently ships English to a ${loc} reader.`);
  }
});

test("no locale carries a label nothing renders, and none is empty", () => {
  const asked = new Set([...rowKeys, ...componentKeys, ...boardKeys, ...groupKeys]);
  for (const loc of LOCALES) {
    for (const [key, val] of labels[loc]) {
      assert.ok(asked.has(key), `${loc}.${key} is defined but no component asks for it`);
      assert.ok(val.trim().length > 0, `${loc}.${key} is empty, which renders a blank label`);
    }
  }
});

test("every labelKey is a label_i18n_key the catalogue actually declares", () => {
  // Checks the `label_i18n_key` COLUMN, verbatim. The first version of this test stripped
  // ⚠ Read the `label_i18n_key` COLUMN. Do not strip `metrics.`/`.label` and look the remainder up in
  // `metric_id` — that is a different and wrong invariant. metric_id `shots_on_goal_per_match` declares
  // label_i18n_key `metrics.shots_on_target_per_match.label`, so an id-based check calls the real key
  // dangling and an invented one valid.
  // ⭐ That disagreement is now a LEGACY KEY NAME, not a term split: step 5 (RULING 2) moved the
  // English label to "Ø Shots on goal", so the id and the user-facing term agree and only the key
  // still reads "on_target". The invariant this test enforces is unchanged.
  const csv = readFileSync(join(REPO, "dbt_project/seeds/metric_catalogue.csv"), "utf8");
  const lines = csv.split(/\r?\n/);
  const header = lines[0].split(",");
  const col = header.indexOf("label_i18n_key");
  assert.ok(col > 0, "metric_catalogue.csv has no label_i18n_key column");
  const declared = new Set(
    lines.slice(1).map((l) => l.split(",")[col]).filter(Boolean));
  assert.ok(declared.size >= 50,
    `parsed only ${declared.size} label_i18n_key values — the CSV column split broke, and a set that ` +
    `small would make every key look undeclared`);
  const asked = [...new Set([...rowKeys, ...componentKeys, ...boardKeys])];
  const bad = asked.filter((k) => !declared.has(k));
  assert.deepEqual(bad, [],
    `label keys the catalogue does not declare in label_i18n_key: ${bad.join(", ")}. ` +
    `Read the column; never infer the key from the metric_id or the payload field.`);
});

test("no metric name carries a sigil, in any locale", () => {
  const bad = [];
  for (const loc of LOCALES) {
    for (const [key, val] of labels[loc]) {
      if (/[Ø%]/.test(val)) bad.push(`${loc} ${key}: "${val}"`);
    }
  }
  assert.deepEqual(bad, [], `a name carries Ø or %; its second line says "per match" or "percentage":\n  ${bad.join("\n  ")}`);
});

/** The catalogue's rows by (metric_id, entity), parsed with quoted fields (descriptions hold commas). */
function catalogueByKey() {
  const text = readFileSync(join(REPO, "dbt_project/seeds/metric_catalogue.csv"), "utf8");
  const rows = [];
  for (const line of text.split(/\r?\n/).filter(Boolean)) {
    rows.push([...line.matchAll(/("(?:[^"]|"")*"|[^,]*)(?:,|$)/g)].map((m) => m[1].replace(/^"|"$/g, "")).slice(0, -1));
  }
  const header = rows[0];
  const col = (r, name) => r[header.indexOf(name)];
  return new Map(rows.slice(1).map((r) => [`${col(r, "metric_id")}|${col(r, "entity")}`, {
    denominator: col(r, "denominator_expr"), format: col(r, "format"), key: col(r, "label_i18n_key"),
  }]));
}

test("the site's per-match flags and share list agree with the catalogue", () => {
  // Copies of catalogue facts, held here until the export serves them: each must match its row.
  const cat = catalogueByKey();
  // A per-match average divides by the matches and is not a share (clean_sheets_pct divides by the
  // matches too, but it is a share).
  const perMatch = (id) => cat.get(`${id}|team`)?.denominator === "count(*)" && cat.get(`${id}|team`)?.format !== "percent";
  assert.ok(perMatch("shots_on_goal_difference_per_match"),
    `the Team page's Deserved points block says "per match" for shots on target difference, but the catalogue does not define it so`);
  const shares = [...strings.match(/SHARE_NAMED_BY_ITS_COUNT = new Set\(\[([\s\S]*?)\]\)/)[1].matchAll(/"([^"]+)"/g)].map((m) => m[1]);
  const byKey = new Map([...cat.values()].map((r) => [r.key, r]));
  for (const key of shares) {
    assert.equal(byKey.get(key)?.format, "percent", `${key} is listed as a share but is not a percent metric`);
  }
});

test("a share named by its count says percentage; a per-match value says per match", async () => {
  const { metricSubline, t } = await import("../src/i18n/strings.ts");
  for (const lang of ["en", "de", "fi"]) {
    assert.equal(metricSubline(lang, "metrics.duels_won_pct.label", false), t(lang, "percentage"));
    assert.equal(metricSubline(lang, "metrics.passes_accuracy_pct.label", false), "",
      "a share with a football word of its own has no second line");
    assert.equal(metricSubline(lang, "metrics.goals_per_match.label", true), t(lang, "perMatch"));
    assert.equal(metricSubline(lang, "metrics.clean_sheets.label", false), "",
      "a count has no second line");
  }
});

test("the three hand-written hero label strings are gone", () => {
  for (const key of ["heroSotFor", "heroSotAgainst", "heroSotDiff"]) {
    assert.ok(!new RegExp(`^\\s+${key}:`, "m").test(strings),
      `${key} is still a chrome string; it is a metric name and belongs in METRIC_TERMS`);
  }
});

test("the page-spec checker's parser and this one see the SAME metric keys", async () => {
  // The `"metrics.X.label"` shape is now parsed by THREE hand-written regexes: this file's
  // `labelBlock`, `check-page-specs.mjs`'s inline one inside `collectEnI18nKeys`, and
  // `scripts/check_copy_gate.py`'s `_METRIC_ENTRY_RE`. An edit to one (a hyphen in a metric id, a
  // different quote style) can silently diverge from the others. This pins the two JS parsers to each
  // other; the Python one is pinned to the same anchor in tests/test_governance_hooks.py.
  const { collectEnI18nKeys } = await import("./check-page-specs.mjs");
  const { keys, error } = collectEnI18nKeys();
  assert.equal(error, null);
  // Dotted keys, both namespaces. Anchoring this filter on `metrics\.` while `labelBlock` above
  // reads any dotted key would make the two sets disagree by construction on every playerMetrics
  // entry — the drift this test exists to catch, manufactured by the test itself.
  const theirs = new Set([...keys].filter((k) => k.includes(".")));
  const mine = new Set(labels.EN.keys());
  assert.deepEqual([...theirs].sort(), [...mine].sort(),
    "the two metric-key parsers disagree; one of the regexes has drifted");
});

test("a board title spells the rate out, in the LOCALE's own words", async () => {
  // A bare "Goals" reads as a season total, so a per-match board says so in its title.
  const { boardTitle } = await import("../src/i18n/strings.ts");
  const key = "metrics.goals_per_match.label";
  assert.equal(boardTitle("en", key, true), "Goals per match");
  assert.equal(boardTitle("de", key, true), "Tore pro Spiel");
  assert.equal(boardTitle("fi", key, true), "Maalit ottelua kohden");
  assert.equal(boardTitle("en", "metrics.duels_won_pct.label", false), "Duels won percentage");
  assert.equal(boardTitle("de", "metrics.passes_accuracy_pct.label", false), "Passquote");
});

test("every team board label the block renders states no window of its own",
  async () => {
  // The four Home boards are per-match rates (asserted against the catalogue's denominator in
  // `test_the_team_board_set_is_all_per_match_rates`); their names must not state a window, or the
  // title would read "Goals per 90 per match".
  const { boardTitle, metricLabel, t } = await import("../src/i18n/strings.ts");
  const boards = ["goals_per_match", "shots_on_goal_per_match", "passes_per_match",
                  "duels_per_match"];
  const rows = catalogueRows();
  for (const id of boards) {
    const row = rows.find((r) => r.metric_id === id && r.entity === "team");
    assert.ok(row, `${id} is not a team metric in the catalogue`);
    for (const lang of ["en", "de", "fi"]) {
      const label = metricLabel(lang, row.label_i18n_key);
      assert.ok(label, `${lang} has no name for ${id}`);
      // The window must appear EXACTLY ONCE in the heading; counting needs no per-locale word list.
      const title = boardTitle(lang, row.label_i18n_key, true);
      const window = t(lang, "perMatch");
      assert.equal(title, `${label} ${window}`);
      assert.equal(title.split(window).length - 1, 1,
        `${lang} heading for ${id} is "${title}" — "${window}" must appear exactly once`);
    }
  }
});

/** The site code the Form comparison reads: its component, and every .astro/.ts/.mjs file it
 *  imports, followed through their imports. Data files (.json) are the export's and are not code. */
function formComparisonCode() {
  const seen = new Map();
  const visit = (file) => {
    if (seen.has(file)) return;
    const text = readFileSync(file, "utf8");
    seen.set(file, text);
    const specs = /(?:\bfrom\s+|\bimport\s*\(?\s*)["'](\.{1,2}\/[^"']+)["']/g;
    for (const [, spec] of text.matchAll(specs)) {
      if (/\.(astro|ts|mjs)$/.test(spec)) visit(join(dirname(file), spec));
      else if (!/\.json$/.test(spec)) visit(join(dirname(file), `${spec}.ts`));
    }
  };
  visit(join(SITE, "src/components/fixture/MetricComparison.astro"));
  return seen;
}

/** The catalogue metric ids a text spells as a string literal in code. Comments are not code. In the
 *  copy file a line such as `goals: "goals"` is a word for the reader, so it does not count there. */
function spelledMetricIds(text, ids, isCopy = false) {
  let code = text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
  if (isCopy) code = code.replace(/^\s*"?[a-zA-Z][A-Za-z0-9_.]*"?:\s*"[^"]*",?\s*$/gm, "");
  return [...code.matchAll(/["'`]([a-z0-9_]+)["'`]/g)].map((m) => m[1]).filter((s) => ids.has(s));
}

test("the Form comparison and the site code it reads spell no metric", () => {
  const ids = new Set(catalogueRows().map((r) => r.metric_id));
  assert.ok(ids.size >= 80, `parsed only ${ids.size} metric ids from the catalogue`);
  assert.deepEqual(spelledMetricIds(`x = "goals_per_match"`, ids), ["goals_per_match"],
    "the literal finder no longer finds a metric id");
  assert.deepEqual(spelledMetricIds(`  { field: "goals_per_match", order: 1 },`, ids), ["goals_per_match"],
    "the literal finder no longer finds a metric id in a row definition");
  assert.deepEqual(spelledMetricIds(`const row = {\n  field: "goals_per_match",\n  order: 1,\n};`, ids), ["goals_per_match"],
    "the literal finder no longer finds a metric id on a line of its own");
  const copyFile = join(SITE, "src/i18n/strings.ts");
  const code = formComparisonCode();
  assert.ok(code.size >= 5, `followed only ${code.size} files from MetricComparison.astro`);
  const bad = [...code].flatMap(([file, text]) =>
    spelledMetricIds(text, ids, file === copyFile).map((id) => `${file.slice(SITE.length + 1)}: "${id}"`));
  assert.deepEqual(bad, [],
    `the Form comparison's rows, order, direction and format are served by src/data/metric_rows.json; ` +
    `site code spells a metric:\n  ${bad.join("\n  ")}`);
});

test("metricRows.ts no longer carries an English label", () => {
  assert.ok(!/^\s*label:/m.test(rowsSrc),
    "metricRows.ts still declares `label:` — a metric name must live in one place only");
  assert.ok(!/\blabel:\s*"/.test(rowsSrc),
    "metricRows.ts still has an inline label string");
});

/** The chrome strings of one locale's Dict block, as key → text. */
function chromeBlock(loc) {
  const m = strings.match(new RegExp(`\\nconst ${loc}: Dict = \\{([\\s\\S]*?)\\n\\};`));
  assert.ok(m, `const ${loc}: Dict not found in strings.ts`);
  // Every key, not only the first on a line: several short strings share one line.
  return new Map([...m[1].matchAll(/(?:^\s+|,\s*)([A-Za-z0-9_]+):\s*"((?:[^"\\]|\\.)*)"/gm)].map((x) => [x[1], x[2]]));
}

/** The catalogue names a text spells: a name of two or more words anywhere in it, any case; a
 *  one-word name only when it is the whole text, as written. */
function spelledNames(text, names) {
  const lower = text.toLowerCase();
  return names.filter((n) => (n.includes(" ") ? lower.includes(n.toLowerCase()) : text === n));
}

// Chrome strings that read as a catalogue name and are not that metric.
const NOT_THE_METRIC = {
  goalsMany: "the word after a goal count (2 Tore), not the goals metric",
  assistsMany: "the word after an assist count, not the assists metric",
  savesMany: "the word after a save count, not the saves metric",
  pointsMany: "the word after a points count, not the points metric",
  ballActionsMany: "the word after a ball action count, not the metric",
  teamCardMatches: "the label of a club's match count card; FI words it as the appearances term does",
};

test("no page string spells a catalogue metric name; it comes from its term", () => {
  assert.deepEqual(spelledNames("a shots on target difference of", ["Shots on target difference", "Goals"]),
    ["Shots on target difference"], "the name finder no longer finds a name inside a sentence");
  assert.deepEqual(spelledNames("Goals", ["Goals"]), ["Goals"], "the name finder no longer finds a one-word name");
  for (const loc of LOCALES) {
    const chrome = chromeBlock(loc);
    assert.ok(chrome.size >= 300, `parsed only ${chrome.size} ${loc} chrome strings`);
    const names = [...new Set([...labels[loc]].filter(([k]) => !k.startsWith("metricGroups.")).map(([, v]) => v))];
    const bad = [...chrome].filter(([k]) => !(k in NOT_THE_METRIC) && !metricTermKeys.has(k))
      .flatMap(([k, v]) => spelledNames(v, names).map((n) => `${loc}.${k} spells "${n}"`));
    assert.deepEqual(bad, [],
      `a page string names a metric by hand; fill it from its term (metricLabel / metricInSentence):\n  ${bad.join("\n  ")}`);
  }
});

/** Pairs of label keys whose (entity, locale, name, second line) read the same. */
function sharedNames(rows, metricLabel, metricSubline) {
  const seen = new Map();
  const clashes = [];
  for (const { entity, key, perMatch } of rows) {
    for (const lang of ["en", "de", "fi"]) {
      const shown = `${entity}|${lang}|${metricLabel(lang, key)}|${metricSubline(lang, key, perMatch)}`;
      const other = seen.get(shown);
      if (other && other !== key) clashes.push(`${key} and ${other} both read "${shown}"`);
      seen.set(shown, key);
    }
  }
  return { clashes, compared: seen.size };
}

test("no two metrics of one entity share both name and second line, in any locale", async () => {
  const { metricLabel, metricSubline } = await import("../src/i18n/strings.ts");
  const planted = sharedNames([
    { entity: "team", key: "metrics.shots_per_match.label", perMatch: false },
    { entity: "team", key: "playerMetrics.shots.label", perMatch: false },
  ], metricLabel, metricSubline);
  assert.ok(planted.clashes.length > 0, "the clash finder no longer finds two metrics read the same");
  const rows = [...catalogueByKey()]
    .filter(([, row]) => row.key && labels.EN.has(row.key))
    .map(([idEntity, row]) => ({
      entity: idEntity.split("|")[1],
      key: row.key,
      perMatch: row.denominator === "count(*)" && row.format !== "percent",
    }));
  const { clashes, compared } = sharedNames(rows, metricLabel, metricSubline);
  assert.ok(compared >= 150, `compared only ${compared} names`);
  assert.deepEqual(clashes, [], clashes.join("\n"));
});

test("a squad row counts its appearances with the noun agreeing with the number", async () => {
  const { t, metricInSentence } = await import("../src/i18n/strings.ts");
  const apps = (lang, n) => t(lang, n === 1 ? "appearanceCountOne" : "appearanceCount", { n });
  assert.deepEqual([1, 12].map((n) => apps("en", n)), ["1 appearance", "12 appearances"]);
  assert.deepEqual([1, 12].map((n) => apps("de", n)), ["1 Einsatz", "12 Einsätze"]);
  assert.deepEqual([1, 12].map((n) => apps("fi", n)), ["1 ottelu", "12 ottelua"]);
  const minutes = (lang) => `75 ${metricInSentence(lang, "playerMetrics.minutesPerAppearance.label")}`;
  assert.deepEqual(["en", "de", "fi"].map(minutes),
    ["75 minutes per appearance", "75 Minuten pro Einsatz", "75 minuuttia ottelua kohden"]);
  const squad = readFileSync(join(SITE, "src/components/team/TeamSquad.astro"), "utf8");
  assert.match(squad, /\$\{metricInSentence\(lang, MINUTES\)\}/,
    "TeamSquad.astro no longer names the minutes from the catalogue");
  assert.match(squad, /m\.appearances === 1 \? "appearanceCountOne" : "appearanceCount"/,
    "TeamSquad.astro no longer picks the singular for one appearance");
});
