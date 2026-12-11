# Home: complete mock (`home.html`, sha256 e3a75813)

Base `design-mocks/renders/home_2026-09-17_02.html` (on main), blocks unchanged. Frame added because the render has no header/footer markup: the site frame of main at 20bd23c7 (17 Oct 18:25 UTC), the built Home shown beside the render during the 17 Oct recheck. Built clean from that commit (2,571 pages, audit-seo OK); header, theme scripts and footer markup and their CSS taken from its dist/en/index.html. Removed: the mock toolbar (Light / Phone 375px / Finnish toggles) and the "Composition mock" legend. Generator: `home_build.py`.

| Block | Source | Approval | Evidence |
|---|---|---|---|
| Site header (MatchdayPilot, menu, search, theme, menu drawer) | built main 20bd23c7 | site frame as on 17 Oct | 17 Oct recheck, built Home shown beside the render |
| 1 Next matches | render 17 Sep | 13 Sep design, 17 Oct recheck | #127 note 17 Oct "Recheck, block 1 Next matches: confirmed as approved"; approved in chat, 17 Oct |
| 2 Top players | render 17 Sep | 16 Sep correction (single-value tables), 17 Oct recheck | #127 note 16 Sep; note 17 Oct block 2; approved in chat, 17 Oct |
| 3 Top teams | render 17 Sep | 16 Sep correction, 17 Oct recheck | #127 note 17 Oct block 3; approved in chat with a remark, 17 Oct |
| Site footer | built main 20bd23c7 | site frame as on 17 Oct | as header |

Check: desktop (1024) and 375px in the browser; frame measures identical to the built 17 Oct page (every header/footer element's height, width, background and font size); no horizontal overflow at 375px; the three blocks present.

## Open
- The 17 Oct notes say what happens "at the rebuild" (block 1 to the shared match row; blocks 2-3 to the Rankings board; board-name chevron links once Statistics exists). Not applied: the scope is the page as approved on 17 Oct, nothing newer.
- The 14 Sep additions (template sentence via #145; venue-clock kick-off with zone label and per-day date heading; whole-row link highlight) are build rules on #127; the render already shows per-day date headings and zone labels, the template sentence is not in the render.
