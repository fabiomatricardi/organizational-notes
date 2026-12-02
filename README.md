# Organizational notes

A note-taking and follow-up system for an instrumentation & control discipline superintendent on an FLNG project under construction: **one A4 register on the desk, one printed kick-off grid, a Telegram inbox, and a local desktop app that keeps the register honest.**

Status: **v1.4.3** — 2026-11-29. Single user, local SQLite, no cloud required.

---

## The problem this solves

At 20 people you can hold the open loops in your head. At 100 (June 2027) you cannot. The failure is not laziness, it is architecture:

1. **Capture is unscoped** — notes spread over pages, so retrieval fails, not writing.
2. **Registration is transcription** — notes exist but never reach the app, because the app needs a laptop and 20 quiet minutes.
3. **Follow-up has no register** — you chase from memory. The app's own history shows the symptom: 303 entries, 4 open items.

The system separates those three jobs into four artefacts, each with one job.

## The 60-second method

**Capture** in five seconds on the phone (Telegram bot → Inbox).
**Keep one page that is always true**: the **OPEN sheet** — commitments on the left, people on the right — rewritten every Monday, only live items crossing over.
**Write what is new** on today's pre-dated **Kick-off grid**, one line per person. Blank is information.
**Keep the day** on the **Notebook**: appointments, decisions, three lines at 16:30.
**Register** for 10–20 minutes at 16:30: new commitments (owner + next check), closures, and the nudges sent *before* the laptop closes.
**Close the week** on Friday in 15 minutes: the report is generated from the **OPEN sheet**, not reconstructed from memory.

Marks: `•` fact · `→` my action · `⇒` their action + name + date · `?` waiting · `!` risk · `✓` closed · `@name` person.

> **You never type the marks in the app** — every entry screen picks the type from a list. They live on paper and in Telegram captures, where the Inbox also accepts `=` for `⇒`, `>` for `→` and `*`/`-` for `•` on a US keyboard. See [`docs/02-legend-and-examples.md`](docs/02-legend-and-examples.md).

> Acceptance test: **Friday 13:00, zero report bullets reconstructed from memory.**

## Quick start

1. Read [`docs/00-overview.md`](docs/00-overview.md) and [`docs/01-method.md`](docs/01-method.md).
2. Watch the tutorial once ([`docs/print/10-scenarios.pdf`](docs/print/10-scenarios.pdf), or `video/out/tutorial.mp4`): six situations, three and a half minutes. It is the method in the moments you will actually meet.
3. Build the week: `.venv\Scripts\python.exe tools\build_week_pack.py` — one **OPEN sheet** (A4 landscape) and **five pre-dated Kick-off grids** (A4 portrait), names already printed. The `.html` versions let you change the team list once.
4. Start the app: `run-dev.bat` (dev) or `run-build.bat` then `run-prod.bat` (`.exe`). It opens on `http://localhost:8855`.
5. Set the Telegram bot token in **Settings → Telegram Capture** — see [`docs/07-telegram-setup.md`](docs/07-telegram-setup.md).
6. Follow week 1 of [`docs/03-first-two-weeks.md`](docs/03-first-two-weeks.md). Do not skip to week 2.

## The app in one table

| Screen | Job |
|---|---|
| **Inbox** | Telegram text and whiteboard photos waiting to be triaged into entries |
| **Today** | today's entries, everything due/stale, one-line quick add |
| **Follow-up** | all open commitments by owner, with overdue / stale / no-owner flags, nudges, handover export |
| **Log Timeline** | the searchable history, editable including owner / next check / area |
| **New Entry** | structured entry with the same fields |
| **Tasks Board** | kanban: Pending → Assigned → Ongoing → Completed |
| **Analysis** | weekly report in the Commissioning Manager's format, plus overdue / next steps / patterns |
| **Chat** | ask questions over the log (BM25 retrieval, optional RAG) |
| **Compaction** | AI duplicate detection and merge, with automatic backup |
| **Settings** | port, LLM, Telegram, backup / restore / export / **Excel import** |

### Excel import — back-filling from paper

History can be typed in bulk. The **open register cannot**: an owner is a decision, not a data field, so the sheet deliberately leaves owners blank where the paper did not settle them and the app shows them as *no owner* until you do.

```powershell
# 1. dry run — imports into a COPY of the database, prints what would land
.venv\Scripts\python.exe tools\preview_import.py C:\myAI\export\<file>.xlsx

# 2. build a starter sheet from transcribed paper (optional)
.venv\Scripts\python.exe tools\make_backfill_sheet.py

# 3. the real import
#    Settings -> Database -> Import Excel, pick the file
```

**Template — the `ACTIVITYLOG` sheet.** Columns are positional; the last three may be absent, in which case they import as empty.

| # | Column | Content |
|---|---|---|
| 1 | `ID` | leave empty — the database assigns it |
| 2 | `timestamp` | `2026-11-25 07:20:00` — **when it happened**, not when you typed it |
| 3 | `activity` | the line; first line is the title. Empty cells are skipped |
| 4 | `type` | `LOG` (it happened) · `TODO` (mine) · `TASK` (theirs) |
| 5 | `Follow up` | human note; `waiting:` prefix for the `?` mark |
| 6 | `STATUS` | `LOG` · `PENDING` · `ASSIGNED` · `ONGOING` · `COMPLETED` |
| 7 | `REFERENCE ID` | parent entry, for threads |
| 8 | `ETA` | the promised completion |
| 9 | `owner` | **who owes it**. Never blank for an open item |
| 10 | `next_check` | `YYYY-MM-DD`, the chase date |
| 11 | `area` | `AIR` · `FIR` · `QIR` · `ICSS` · `PTW` · `LQ` |

Marks map straight onto them: `•`/`!` → `LOG`/`LOG` · `→` → `TODO`/`PENDING`, owner `me` · `⇒` → `TASK`/`ASSIGNED`, owner is the name · `?` → `TODO`/`PENDING`, `follow_up` starts `waiting:` · `✓` → status `COMPLETED`.

**Worked example** — three rows from the same day, one of each kind:

| timestamp | activity | type | STATUS | owner | next_check | area |
|---|---|---|---|---|---|---|
| `2026-11-25 07:20` | `TODAY'S 3 — 08:30-09:00 HJ Lee; 10:30 AIR room walkdown` | LOG | LOG | | | |
| `2026-11-25 07:20` | `HTRC power-up PTW` | TASK | ASSIGNED | Khang | 2026-11-27 | PTW |
| `2026-11-25 16:30` | `EP dump SharePoint` | TODO | PENDING | *(blank — paper gave no owner)* | | |

`activity` may hold several lines — the first is the title, the rest is the detail. Write the paper line without its mark; type and status carry that.

**Procedure, in this order:**

1. **Export first.** Settings → *Export Excel*, so you have the current rows to compare against.
2. **Dry run** with `tools\preview_import.py`. It imports into a copy and prints the rows, the ones that would arrive with no owner, and the ones open with no date. The live database is never touched.
3. **Import** in the app.
4. **Fix the register, not the history.** Follow-up → *no owner* → set owner, next check, area. Then correct the provisional dates in Log Timeline.
5. **Only now**: Analysis → weekly. The report is generated *from* the register; generating it before the owners exist produces a page of "no update".

**Safety:** re-importing the same file is harmless — a row whose `timestamp` *and* `activity` both already exist is reported as a duplicate and skipped. Timestamps use **16:30** when only the day is known, the real hour when the paper gave one.

Sheets are written outside the repository by default (`C:\myAI\export\`), because they hold project data and the repository is public.

> **Backend edits do not appear in dev mode.** `run-dev.bat` starts uvicorn without auto-reload, so after changing anything under `backend/`, stop it (Ctrl+C) and start it again — otherwise the old importer answers.

## Repository map

```
backend/              FastAPI + SQLite (routers, services, schema, Telegram poller)
frontend/             Vue 3 + Vite (views, API client, styles)
data/                 runtime data: personal_log.db, backups/, conversations/, inbox/ (gitignored)
templates/            printable A4 sheets (html + pdf, plus the weekly pack)
tools/                print renderer, weekly pack builder, CSS, Excel back-fill, publish (encrypt.py + publish.ps1), Telegram proxy worker
video/                the tutorial video: Remotion source, out/ gitignored
viewer/               the public password-protected copy, deployed to GitHub Pages
.github/workflows/    pages.yml — deploys viewer/ on push
learning/             photographs of the paper in use (local, only the index is tracked)
reference/            personal_log.sample.db — a 302-entry sample, no live data
docs/                 the method, the app, the architecture, the operations manual
config.json           local config incl. API keys and bot token (gitignored)
config.example.json   the same shape, empty secrets
run-dev.bat           dev mode (Vite + uvicorn)
run-build.bat         build the standalone .exe (PyInstaller)
run-prod.bat          launch the built .exe
publish.bat           publish the encrypted log to the public viewer (GitHub Pages)
```

## Documentation

| Document | What it answers |
|---|---|
| [`docs/00-overview.md`](docs/00-overview.md) | Why four artefacts, how the pieces fit, glossary |
| [`docs/01-method.md`](docs/01-method.md) | The daily and weekly method, the eleven rules |
| [`docs/02-legend-and-examples.md`](docs/02-legend-and-examples.md) | The marks, with the whiteboards rewritten line by line |
| [`docs/03-first-two-weeks.md`](docs/03-first-two-weeks.md) | Setup and a day-by-day rollout, plus recovery rules |
| [`docs/04-app-guide.md`](docs/04-app-guide.md) | Every screen, the 16:30 ritual, weekly report, handover |
| [`docs/05-architecture.md`](docs/05-architecture.md) | Stack, modules, startup, Telegram poller, frozen vs dev |
| [`docs/06-data-model.md`](docs/06-data-model.md) | Tables, columns, statuses, migrations, mark → row mapping, Excel import format |
| [`docs/07-telegram-setup.md`](docs/07-telegram-setup.md) | BotFather to first captured line, in 10 minutes |
| [`docs/08-operations.md`](docs/08-operations.md) | Run, build, backup, restore, publish, back-fill the log, the video, troubleshoot |
| [`docs/09-scaling-to-100.md`](docs/09-scaling-to-100.md) | What changes when the team is 100 |
| [`docs/10-scenarios.md`](docs/10-scenarios.md) | The tutorial: six situations from one week, one per working day |
| [`docs/decisions.md`](docs/decisions.md) | The six design decisions and what was rejected |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed, when |
| [`ROADMAP.md`](ROADMAP.md) | Now / next / later |

### Print-ready A4

| Document | File |
|---|---|
| **How it works** — pin sheet + the three questions | [`docs/print/00-how-it-works.pdf`](docs/print/00-how-it-works.pdf) |
| **Six scenes, one week** — the tutorial cards | [`docs/print/10-scenarios.pdf`](docs/print/10-scenarios.pdf) |
| Legend and worked examples | [`docs/print/02-legend-and-examples.pdf`](docs/print/02-legend-and-examples.pdf) |
| First two weeks, step by step | [`docs/print/03-first-two-weeks.pdf`](docs/print/03-first-two-weeks.pdf) |

Black, white and grey only; A4; no dependencies. Rebuild after editing the Markdown with `python tools/build_print.py` (Edge is used headless for the PDF).

## Data, secrets, backup

- **`data/personal_log.db`** — the only source of truth. SQLite, WAL mode. Gitignored.
- **`config.json`** — holds LLM API keys and the Telegram bot token. Gitignored; `config.example.json` is committed.
- **Backup** — Settings → *Backup Database*, and automatic backups in `data/backups/` before any AI merge.
- **Public viewer** — the `viewer/` folder is published to GitHub Pages (<https://fabiomatricardi.github.io/organizational-notes/>) and holds only an **encrypted** copy of the DB. The repo is public; the data is behind a password. The plaintext DB is never published. Publish with `publish.bat` — it checkpoints the WAL, encrypts, verifies and pushes in one step; the workflow in `.github/workflows/pages.yml` deploys it.

## Stack

Python 3.12+, FastAPI, aiosqlite, httpx · Vue 3, Vite, PrimeIcons · PyInstaller for the standalone build · Remotion 4 + React 19 for the tutorial video (Node 24).

## License

MIT (see the upstream app); internal notes © Fabio Matricardi.
