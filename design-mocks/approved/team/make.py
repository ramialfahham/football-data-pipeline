import base64
from pathlib import Path

SRC = Path(r"C:\Users\ramif\AppData\Local\Claude-Data\claude_pzs8sxrjxfjjc\side-session-notes\local_79c736ec-aafb-444d-b0b3-fe34e2515292\approved-mocks-team-player")
OUT = Path(__file__).with_name("competition_row.html")

h = (SRC / "team_page_mock.html").read_text(encoding="utf-8")
font = SRC / "_astro" / "InterVariable.DiVDrmQJ.woff2"
h = h.replace("_astro/InterVariable.DiVDrmQJ.woff2",
              "data:font/woff2;base64," + base64.b64encode(font.read_bytes()).decode("ascii"))

CSS = """
<style>
.cr-ctl{position:fixed;left:50%;transform:translateX(-50%);bottom:10px;z-index:60;display:flex;gap:4px;padding:4px;
background:var(--surface);border:1px solid var(--line);border-radius:10px;font:600 14px/1 Inter,system-ui,sans-serif}
.cr-ctl button{min-height:44px;padding:0 14px;border:0;border-radius:7px;background:transparent;color:var(--ink-2);font:inherit}
.cr-ctl button.on{background:var(--sunk);color:var(--ink)}
a.fxrow,a.ctab-row,a.frow,a.lrow,a.brow,a.comp-row{border-radius:0!important;margin-inline:0!important;padding-inline:0!important}
.tcomps .tc .tc-ctx.below{display:block;white-space:normal;color:var(--muted)}
</style>
"""
JS = """
<div class="cr-ctl"><button data-v="today" class="on">Today</button><button data-v="proposed">Proposed</button></div>
<script>
(() => {
  let mode = 'today';
  const ctxs = [...document.querySelectorAll('.tcomps .tc-ctx')];
  ctxs.forEach((c) => { c.dataset.full = c.innerHTML; });
  const oneLine = (el) => {
    const lh = parseFloat(getComputedStyle(el).lineHeight) || 20;
    return el.getBoundingClientRect().height < lh * 1.5;
  };
  const apply = () => {
    ctxs.forEach((c) => {
      c.innerHTML = c.dataset.full;
      c.classList.remove('below');
      if (mode !== 'proposed') return;
      const name = c.closest('.tc-name');
      if (oneLine(name)) return;
      c.innerHTML = c.dataset.full.replace(/^(&nbsp;|\\u00a0|\\s)*·\\s*/, '');
      c.classList.add('below');
    });
  };
  document.querySelectorAll('.cr-ctl button').forEach((b) => b.addEventListener('click', () => {
    mode = b.dataset.v;
    document.querySelectorAll('.cr-ctl button').forEach((x) => x.classList.toggle('on', x === b));
    apply();
  }));
  addEventListener('resize', apply);
  document.fonts.ready.then(apply);
})();
</script>
"""
h = h.replace("</head>", CSS + "</head>", 1).replace("</body>", JS + "</body>", 1)
OUT.write_text(h, encoding="utf-8")
print(OUT, round(len(h.encode("utf-8")) / 1e6, 2), "MB", h.count('class="tc-ctx"'), "rows with a note")
