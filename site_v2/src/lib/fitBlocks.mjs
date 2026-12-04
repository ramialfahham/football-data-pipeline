// One rule for every block with a narrow form: a block keeps its wide form while its content fits on
// one line, and takes its narrow form otherwise, measured per block in the page's own language.
// The script marks each block `fit-one` or `fit-two`; system.css draws the two forms. A table fits
// when every name stays on one line in the table's one-line form; a block of fact rows fits when its
// longest row (label, gap, value) fits its width; the header row fits when it holds the menu; a
// Filter bar fits when each row of buttons does, and its dropdown row when each holds its longest choice;
// a match row with a tag fits when its names keep their column beside the tag, each longest word
// inside its own space; a list of a player's matches fits when every row, laid out in its one-line
// form, keeps each of its parts on one line, and so does a list of a team's results or of the two
// teams' meetings. A Deserved points table first sizes its number tracks for both forms, each head
// wrapping between words over its numbers. The match header's names have three sizes: they take the first at which each team
// holds its name, its longest word with the chevron inside its space. A card block has three forms: it takes the first of one row and three across where every card
// holds its number and its longest word. A table's head labels take 11px in place of 12px only where
// 12px leaves a head's longest word outside its column or the head row outside the table.

/** The width of a text's longest word, given a function that measures one word. */
export function longestWord(text, measure) {
  const words = String(text).trim().split(/\s+/).filter(Boolean);
  return words.length ? Math.max(...words.map(measure)) : 0;
}

/** The lists of result rows: a player's matches, a team's matches, each column of a match's
 * Recent matches, and Head to head. Goal lists keep their width switch. */
export const RESULT_LISTS = ".rlist.pm, .rlist:has(.resrow:not(.meet, .goal, .scorer)), .rsplit > .rcol:has(.resrow:not(.meet, .goal, .scorer)), .rlist:has(.resrow.meet:not(.goal))";

/** A block keeps one line when every row needs no more than its room (half a pixel of rounding). */
export function fitsOneLine(rows) {
  return rows.every(({ need, room }) => need <= room + 0.5);
}

/** What a box needs to hold one line inside its space: one line of text, and no content past its
 * width, so an unbreakable word that runs out of its box does not fit either. */
export function oneLineInside(lines, contentWidth, boxWidth) {
  return [{ need: lines, room: 1 }, { need: contentWidth, room: boxWidth }];
}

/** How many lines a box's text takes, given its line boxes: boxes whose middle falls inside an
 * earlier box's height share its line, so a smaller word on the same line counts once. */
export function lineCount(rects) {
  const lines = [];
  for (const r of [...rects].sort((a, b) => a.top - b.top)) {
    const mid = (r.top + r.bottom) / 2;
    const line = lines.find((l) => mid > l.top && mid < l.bottom);
    if (line) {
      line.top = Math.min(line.top, r.top);
      line.bottom = Math.max(line.bottom, r.bottom);
    } else lines.push({ top: r.top, bottom: r.bottom });
  }
  return lines.length;
}

function start() {
  const ctx = document.createElement("canvas").getContext("2d");
  const wordWidth = (el) => {
    const s = getComputedStyle(el);
    ctx.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
    return (word) => ctx.measureText(word).width;
  };
  const shown = (el) => el.getClientRects().length > 0;
  // The width a fact row needs on one line: a hidden copy laid out without wrapping, with the
  // row's own gap.
  const oneLine = (row) => {
    const copy = row.cloneNode(true);
    const gap = getComputedStyle(row).columnGap;
    copy.style.cssText = `display:flex;gap:${gap};width:max-content;position:absolute;visibility:hidden;left:0;top:0`;
    copy.querySelectorAll("*").forEach((x) => { x.style.whiteSpace = "nowrap"; });
    row.parentNode.appendChild(copy);
    const w = copy.getBoundingClientRect().width;
    copy.remove();
    return w;
  };
  const names = (block, selector) => [...block.querySelectorAll(selector)].filter(shown)
    .map((nm) => ({ need: longestWord(nm.textContent, wordWidth(nm)), room: nm.clientWidth }));
  // The lines a box's shown text takes as the page lays it out now.
  const lines = (el) => {
    const rects = [];
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      if (!n.textContent.trim()) continue;
      const range = document.createRange();
      range.selectNodeContents(n);
      for (const r of range.getClientRects()) if (r.width > 0.5 && r.height > 0.5) rects.push(r);
    }
    return lineCount(rects);
  };
  const oneLineEach = (els) => els.filter(shown).flatMap((el) => oneLineInside(lines(el), el.scrollWidth, el.clientWidth));
  const measures = {
    table: (block) => oneLineEach([...block.querySelectorAll(".ctab-row .tm .nm")]),
    facts: (block) => [...block.children].filter((r) => r.classList.contains("frow") && shown(r))
      .map((row) => ({ need: oneLine(row), room: row.clientWidth })),
    header: (block) => [{ need: block.scrollWidth, room: block.clientWidth }],
    names: (block) => [...block.querySelectorAll(":scope > .team")].filter(shown)
      .map((team) => ({ need: team.scrollWidth, room: team.clientWidth })),
    // the day picker's title: the long date on one line, in the title's own style
    picker: (block) => {
      const title = block.querySelector(".mdtitle");
      const long = title.querySelector("[data-long]");
      if (!long) return [];
      const num = title.querySelector(".num");
      const text = long.textContent.trim().toLocaleUpperCase();
      const s = getComputedStyle(num);
      ctx.font = `${s.fontStyle} ${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
      const tracking = parseFloat(s.letterSpacing) || 0;
      return [{ need: ctx.measureText(text).width + tracking * text.length, room: title.clientWidth }];
    },
    tagged: (block) => [...block.querySelectorAll(":scope > .sides")]
      .map((sides) => ({ need: sides.scrollWidth, room: sides.clientWidth }))
      .concat(names(block, ":scope > .sides .side .nm")),
    filter: (block) => [...block.children].filter((c) => c.matches(".seg:not(.sel)") && shown(c))
      .map((seg) => ({ need: seg.scrollWidth, room: seg.clientWidth })),
    selects: (block) => [...block.querySelectorAll(".sel-in")].filter(shown).map((sel) => {
      const s = getComputedStyle(sel);
      const width = wordWidth(sel);
      const longest = Math.max(0, ...[...sel.options].map((o) => width(o.text)));
      return { need: longest + parseFloat(s.paddingLeft) + parseFloat(s.paddingRight), room: sel.clientWidth };
    }),
    rows: (block) => [...block.querySelectorAll(".resrow")].filter(shown)
      .flatMap((row) => oneLineEach([...row.children]).concat({ need: row.scrollWidth, room: row.clientWidth })),
    cards: (block) => {
      const grid = block.firstElementChild;
      const tiles = [...grid.children].filter(shown);
      const gap = parseFloat(getComputedStyle(grid).columnGap) || 0;
      const cols = parseInt(getComputedStyle(grid).getPropertyValue("--cols"), 10) || tiles.length;
      const room = Math.min(240, (grid.clientWidth - (cols - 1) * gap) / cols);
      return tiles.map((tile) => {
        const inner = getComputedStyle(tile.firstElementChild);
        const pad = parseFloat(inner.paddingLeft) + parseFloat(inner.paddingRight) + 2;
        // A label may take two lines and never breaks inside a word.
        const text = [...tile.querySelectorAll(".kpi-l, .kpi-n")].map((el) => {
          const width = wordWidth(el);
          return Math.max(longestWord(el.textContent, width), width(el.textContent.trim()) / 2);
        });
        const value = tile.querySelector(".kpi-v");
        return { need: pad + Math.max(wordWidth(value)(value.textContent.trim()), ...text), room };
      });
    },
  };
  // A Deserved points table's tracks, for its two forms. A head holds its metric's full name, breaks
  // only between words and keeps every word inside its column, its right edge on its numbers'.
  // One-line rows: rank 2rem, each number track as wide as its head needs on one line
  // where all four fit beside the longest club name, else on two name lines, or its widest number.
  // Narrow rows: rank 1.5rem and all four tracks across. The heads take the fewest
  // lines that let the four fit; then, while they still fit, the head with the most name lines
  // widens by a line at a time. Each track adds its column's left padding in its form.
  // How many lines words take, wrapped between words at a width, each line measured whole.
  const wrapped = (words, measure, width) => {
    let count = 0;
    let line = "";
    for (const word of words) {
      const next = line ? `${line} ${word}` : word;
      if (line && measure(next) > width) {
        count += 1;
        line = word;
      } else line = next;
    }
    return count + (line ? 1 : 0);
  };
  // The narrowest text width at which a head holds: `nameLines` name lines and one line for its
  // second line, or `total` lines in all; never narrower than its longest word.
  const headNeed = (head, { nameLines, total }) => {
    const sub = head.querySelector(".hs");
    const name = [...head.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.textContent).join(" ");
    const parts = [[name, wordWidth(head)], [sub ? sub.textContent : "", sub ? wordWidth(sub) : wordWidth(head)]]
      .map(([text, measure]) => ({ words: text.trim().split(/\s+/).filter(Boolean), measure }));
    const runs = parts.flatMap(({ words, measure }) => words.flatMap((_, i) =>
      words.slice(i).map((__, j) => measure(words.slice(i, i + j + 1).join(" ")))));
    const longest = Math.max(...parts.flatMap(({ words, measure }) => words.map(measure)));
    const holds = (w) => {
      const [n, s] = parts.map(({ words, measure }) => wrapped(words, measure, w));
      return total ? n + s <= total : n <= nameLines && s <= 1;
    };
    const width = runs.filter((w) => w >= longest).sort((a, b) => a - b).find(holds) ?? Math.max(...runs);
    return Math.ceil((width + 0.05) * 10) / 10;
  };
  const sizeDeserved = (block) => {
    const width = block.clientWidth;
    const heads = [...block.querySelectorAll(":scope > .ctab-head > .h:not(.rk, .nmh)")];
    const rows = [...block.querySelectorAll(":scope > .ctab-row")];
    if (!heads.length || !rows.length) return null;
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const padsIn = (form) => {
      const before = block.className;
      block.classList.remove("fit-one", "fit-two");
      block.classList.add(form);
      const pads = heads.map((h) => parseFloat(getComputedStyle(h).paddingLeft));
      block.className = before;
      return pads;
    };
    const padOne = padsIn("fit-one");
    const padTwo = padsIn("fit-two");
    const sum = (xs) => xs.reduce((a, b) => a + b, 0);
    const px = (xs) => xs.map((x) => `${x}px`).join(" ");
    const numbers = heads.map((_, i) => Math.ceil(Math.max(...rows.map((r) => {
      const cell = r.querySelectorAll(".n")[i];
      return cell ? wordWidth(cell)(cell.textContent.trim()) : 0;
    }))));
    const nameNeed = Math.max(...rows.map((r) => {
      const tm = r.querySelector(".tm");
      const nm = tm.querySelector(".nm");
      const crest = tm.querySelector(".crest");
      return (crest ? crest.getBoundingClientRect().width + parseFloat(getComputedStyle(tm).columnGap) : 0)
        + wordWidth(nm)(nm.textContent.trim());
    }));
    const one = heads.map((h, i) => Math.max(headNeed(h, { nameLines: 1 }), numbers[i]) + padOne[i]);
    const two = heads.map((h, i) => Math.max(headNeed(h, { nameLines: 2 }), numbers[i]) + padOne[i]);
    const colsOne = `2rem minmax(0, 1fr) ${px(width >= 2 * rem + nameNeed + sum(one) ? one : two)}`;
    const memo = new Map();
    const at = (i, total) => {
      const k = `${i}:${total}`;
      if (!memo.has(k)) memo.set(k, Math.max(headNeed(heads[i], { total }), numbers[i]) + padTwo[i]);
      return memo.get(k);
    };
    const room = width - 1.5 * rem;
    let tracks = null;
    let count = 2;
    for (let prev = ""; count <= 12; count += 1) {
      tracks = heads.map((_, i) => at(i, count));
      if (sum(tracks) <= room || tracks.join() === prev) break;
      prev = tracks.join();
    }
    count = Math.min(count, 12);
    const subs = heads.map((h) => (h.querySelector(".hs") ? 1 : 0));
    const taken = heads.map(() => count);
    for (let moved = true; moved;) {
      moved = false;
      const order = heads.map((_, i) => i).filter((i) => taken[i] - subs[i] > 1)
        .sort((a, b) => taken[b] - subs[b] - (taken[a] - subs[a]) || a - b);
      for (const i of order) {
        const wider = tracks.slice();
        wider[i] = Math.max(tracks[i], at(i, taken[i] - 1));
        if (sum(wider) <= room) {
          tracks = wider;
          taken[i] -= 1;
          moved = true;
          break;
        }
      }
    }
    return { one: colsOne, two: `1.5rem minmax(0, 1fr) ${px(tracks)}` };
  };
  const setCols = (block, cols) => block.style.setProperty("--cols", cols);
  const headsHold = (block) => {
    const head = block.querySelector(":scope > .ctab-head");
    if (!head) return true;
    return head.scrollWidth <= head.clientWidth + 0.5 && [...head.querySelectorAll(":scope > .h:not(.rk, .nmh)")]
      .filter(shown).every((h) => {
        const s = getComputedStyle(h);
        const room = h.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
        return longestWord(h.textContent, wordWidth(h)) <= room + 0.5;
      });
  };
  const fit = (block, kind) => {
    if (!shown(block)) return;
    if (kind === "table") {
      block.classList.remove("heads-step");
      lay(block, kind);
      if (headsHold(block)) return;
      block.classList.add("heads-step");
    }
    lay(block, kind);
  };
  const lay = (block, kind) => {
    const tracks = kind === "table" && block.classList.contains("dpt") ? sizeDeserved(block) : null;
    if (kind === "names") {
      for (const form of ["fit-one", "fit-two"]) {
        block.classList.remove("fit-one", "fit-two");
        block.classList.add(form);
        if (fitsOneLine(measures.names(block))) return;
      }
      block.classList.remove("fit-one", "fit-two");
      return;
    }
    if (kind === "cards") {
      block.classList.toggle("narrow", block.clientWidth < 300);
      const take = (form) => {
        block.classList.remove("fit-one", "fit-two", "tight");
        if (form) block.classList.add(form);
        block.classList.toggle("tight", block.querySelector(".kpi").clientWidth < 100);
        return measures.cards(block);
      };
      for (const form of ["fit-one", "fit-two"]) {
        const rows = take(form);
        if (rows.length && fitsOneLine(rows)) return;
      }
      take(null);
      return;
    }
    block.classList.remove("fit-two");
    block.classList.add("fit-one");
    if (tracks) setCols(block, tracks.one);
    const rows = measures[kind](block);
    if (!rows.length) return;
    const one = fitsOneLine(rows);
    block.classList.toggle("fit-one", one);
    block.classList.toggle("fit-two", !one);
    if (tracks) setCols(block, one ? tracks.one : tracks.two);
  };
  const blocks = [
    ...[...document.querySelectorAll(".header-in")].map((b) => [b, "header"]),
    ...[...document.querySelectorAll(".mdstep")].map((b) => [b, "picker"]),
    ...[...document.querySelectorAll(".ctab")].map((b) => [b, "table"]),
    ...[...new Set([...document.querySelectorAll(".frow")].map((r) => r.parentElement))].map((b) => [b, "facts"]),
    ...[...document.querySelectorAll(".fxrow:has(> .topmatch), .fxrow:has(> .stag)")].map((b) => [b, "tagged"]),
    ...[...document.querySelectorAll(".kpis")].map((b) => [b, "cards"]),
    ...[...document.querySelectorAll(".mast .teams")].map((b) => [b, "names"]),
    ...[...document.querySelectorAll(RESULT_LISTS)].map((b) => [b, "rows"]),
    // the bar before its dropdown row: the row shows only once the bar has taken its narrow form
    ...[...document.querySelectorAll(".fbar")].map((b) => [b, "filter"]),
    ...[...document.querySelectorAll(".selbar")].map((b) => [b, "selects"]),
  ];
  const all = () => blocks.forEach(([b, kind]) => fit(b, kind));
  const kindOf = new Map(blocks);
  const observer = new ResizeObserver((entries) => entries.forEach((e) => fit(e.target, kindOf.get(e.target))));
  blocks.forEach(([b]) => observer.observe(b));
  // A tab or a fold shows a block that was hidden when the page loaded.
  document.addEventListener("change", all);
  document.fonts.ready.then(all);
  all();
}

if (typeof document !== "undefined") start();
