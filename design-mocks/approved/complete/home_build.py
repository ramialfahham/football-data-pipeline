import re
import sys
import hashlib
sys.path.insert(0, '.')
import assemble as A
REN = 'design-mocks/renders/home_2026-09-17_02.html'
DIST = 'C:/01_Projects/football-data-pipeline/.claude/worktrees/400-home-1017/site_v2/dist'
OUT = 'home.html'
FR = ("site-header", "header-in", "brand", "iq", "mainnav", "header-actions", "searchbox", "iconbtn",
      "search-m", "hamburger", "drawer", "site-footer", "footer-in", "flinks", "fmeta", "imp")
A.FRAME_RE = re.compile(r"\.(%s)(?![\w-])" % "|".join(FR))
b = open(DIST + '/en/index.html', encoding='utf-8').read()
bcss = open(DIST + '/_astro/' + re.search(r'href="/_astro/([^"]+\.css)"', b).group(1), encoding='utf-8').read()
frame_css = A.emit(A.keep(A.parse(bcss), True))
body_start = b.find('<body')
hs = b.find('<script>', body_start)
he = b.find('<div class="inner">', hs)
head_frame = b[hs:he]
fs = b.find('<footer class="site-footer"')
fe = b.find('</footer>', fs) + 9
footer = b[fs:fe]
r = open(REN, encoding='utf-8').read()
r = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + A.emit(A.keep(A.parse(m.group(2)), False)) + m.group(3), r, count=0, flags=re.S)
last = [m.end() for m in re.finditer('</style>', r)][-1]
r = r[:last] + '<style data-frame="built main 20bd23c7, 17 Oct">' + frame_css + '</style>' + r[last:]
r = re.sub(r'<input class="toggle"[^>]*>\s*', '', r)
r = re.sub(r'<div class="ctl">.*?</div>\s*', '', r, count=1, flags=re.S)
r = r.replace('<title>Home -- three blocks (mock)</title>', '<title>Home (complete mock: render 17 Sep, frame as built 17 Oct)</title>')
m = re.search(r'<div class="stage">\s*<div class="fx">', r)
r = r[:m.start()] + '<body class="fx" data-theme="dark">' + head_frame + r[m.end():]
r = re.sub(r'<div class="legend">.*?</div>\s*$', '', r.rstrip(), flags=re.S)
i = r.rfind('</div>')
r = r[:i] + footer + r[i+6:]
i = r.rfind('</div>', 0, r.find(footer))
r = r[:i] + r[i+6:]
r = r.rstrip() + '\n</body>\n'
open(OUT, 'w', encoding='utf-8', newline='').write(r)
print(len(r), hashlib.sha256(r.encode()).hexdigest()[:8])
