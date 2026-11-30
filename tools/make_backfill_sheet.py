"""
Build the starter Excel sheet for back-filling the database from paper.

Produces an ``ACTIVITYLOG`` sheet the app's importer reads (Settings ->
Database -> Import Excel), plus two reference sheets. Written to
``data/export/`` by default: inside the tree, but gitignored, because the sheet
holds project data and the repository is public.

    .venv\\Scripts\\python.exe tools\\make_backfill_sheet.py
    .venv\\Scripts\\python.exe tools\\make_backfill_sheet.py --out data\\export\\wk49.xlsx

Timestamp convention: when only the day is known, the timestamp is 16:30 --
the register time. When the hour is known (kick-off at 07:20, a decision at
13:10), it is used. ``next_check`` and ``owner`` are written only where the
paper gave them; blanks are left blank on purpose so the Follow-up screen
shows them as orphans instead of inventing an owner.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
# Inside the repository's data folder, which is gitignored -- the sheet holds
# project data and the repository is public, but it never leaves the tree.
DEFAULT_OUT = ROOT / "data" / "export"

HEADERS = [
    "ID", "timestamp", "activity", "type", "Follow up", "STATUS",
    "REFERENCE ID", "ETA", "owner", "next_check", "area",
]


def row(timestamp, activity, kind="LOG", follow_up="", status="LOG",
        owner="", next_check="", eta="", area="", reference=""):
    """One row. Empty strings become blank cells the importer reads as None."""
    return [
        "", timestamp, activity, kind, follow_up, status, reference, eta,
        owner, next_check, area,
    ]


# ---------------------------------------------------------------------------
# Week 48 (Mon 23.11 -> Fri 27.11), transcribed from the paper and the boards
# read on 25.11. Every line here comes from evidence in this session.
# ---------------------------------------------------------------------------

ROWS = [
    # --- Monday 23.11: the week's three targets, written at 07:05 ---
    row(
        "2026-11-23 07:05",
        "WEEK 48 GOALS — Monday 23.11\n"
        "1 QIR software SAT + AMS\n"
        "2 FIR first power-up — OWS + desks & chairs\n"
        "3 AIR LWN ready & signed\n"
        "RADIO #42",
        kind="LOG",
        follow_up="target dates as printed on the OPEN sheet — confirm targets 1 and 3",
        area="",
    ),

    # --- Monday 23.11 13:10: target 3 struck, power-up cancelled ---
    row(
        "2026-11-23 13:10",
        "TARGET 3 CHANGED — AIR LWN ready & signed STRUCK\n"
        "power-up cancelled, conditions not met. New outcome written beside it: "
        "AIR LWN readiness check, 23.11 pm",
        kind="LOG",
        follow_up="power-up off (conditions) — decision 23.11 pm",
        area="AIR",
    ),

    # --- Tuesday 24.11: the one dated tick on the 25.11 board ---
    row(
        "2026-11-24 16:30",
        "24.11 AMS test ✓ — QIR",
        kind="LOG",
        follow_up="read from the 25.11 board: “✓ 24.11 AMS test”. Day only, no hour.",
        area="QIR",
    ),

    # --- Wednesday 25.11 07:20: the day's three, read from the grid ---
    row(
        "2026-11-25 07:20",
        "TODAY'S 3 — 25.11\n"
        "08:30-09:00 HJ Lee (FIR)\n"
        "10:30 AIR room walkdown\n"
        "14:00 AIR AC+DC LWN walkdown\n"
        "FIR AC loop walkdown — 25.11",
        kind="LOG",
        follow_up="appointments: Notebook + TODAY'S 3, never the DUE column",
        area="",
    ),

    # --- Wednesday 25.11 13:10: target 3 restored ---
    row(
        "2026-11-25 13:10",
        "TARGET 3 RESTORED — AIR LWN ready & signed\n"
        "Monday's strike was premature. Struck line kept on the OPEN sheet with the "
        "restoration written beside it.",
        kind="LOG",
        follow_up="restored 25.11 — strike was premature (notation agreed for the paper OPEN sheet)",
        area="AIR",
    ),

    # --- Wednesday 25.11 16:30: the day record, three lines not an essay ---
    row(
        "2026-11-25 16:30",
        "WEDNESDAY 25.11\n"
        "done · 2 SS cabinet FIR ✓ · AMS test 24.11 ✓ · loop folders HJ Lee ✓\n"
        "moved · none\n"
        "blocked · FER PTW cancelled (struck out on the board — no register row)\n"
        "notes · LER do11V updated for all · RADIO #42\n"
        "waiting · EP dump SharePoint · ATW (T) T2.0",
        kind="LOG",
        follow_up="assembled from the 25.11 board; the grid keeps the per-person lines",
        area="",
    ),

    # --- the ! flag on the 25.11 board ---
    row(
        "2026-11-25 16:30",
        "! CAT6 + FO wrong terminations, AIR and FIR — temporary patches must be "
        "in place before power-up",
        kind="LOG",
        follow_up="first logged 13.11 — deadline 26.11 before power-up; risk to the Thu/Fri agenda",
        area="FIR",
    ),

    # --- commitments from the 25.11 Kick-off grid, captured at 07:20 ---
    row("2026-11-25 07:20", "general PTW (AIR)", kind="TASK", status="ASSIGNED",
        owner="Khang", next_check="2026-11-26", area="PTW"),
    row("2026-11-25 07:20", "HTRC power-up PTW", kind="TASK", status="ASSIGNED",
        owner="Khang", next_check="2026-11-27", area="PTW"),
    row("2026-11-25 07:20", "final PTW register", kind="TASK", status="ASSIGNED",
        owner="Aras", next_check="2026-11-27", area="PTW"),
    row("2026-11-25 07:20", "LWN walkdown requests", kind="TASK", status="ASSIGNED",
        owner="Aras", next_check="2026-11-27", area="AIR"),
    row("2026-11-25 07:20", "cold SAT + list", kind="TASK", status="ASSIGNED",
        owner="Chang", next_check="2026-11-27", area="FIR"),
    row("2026-11-25 07:20", "BICC ATS/AC (AIR)", kind="TASK", status="ASSIGNED",
        owner="Kim", next_check="2026-11-27", area="AIR"),
    row("2026-11-25 07:20", "safety signage", kind="TASK", status="ASSIGNED",
        owner="Chor Lee", next_check="2026-11-27", area="FIR"),
    row("2026-11-25 07:20", "GAD (General Arrangement Drawings) panels verification",
        kind="TASK", status="ASSIGNED", owner="Seong Lee",
        next_check="2026-11-27", area="FIR"),

    # --- board lines whose owner the paper did not settle ---
    row("2026-11-25 07:20", "PTW DC+", kind="TASK", status="ASSIGNED",
        owner="", next_check="2026-11-27", area="PTW",
        follow_up="owner not settled on the grid — pick the one who reports back"),
    row("2026-11-25 07:20", "AC power-up", kind="TASK", status="ASSIGNED",
        owner="", next_check="2026-11-26", area="",
        follow_up="owner not settled on the grid"),
    row("2026-11-25 07:20", "keys for JH Lee + Syukri", kind="TASK", status="ASSIGNED",
        owner="", next_check="2026-11-26", area="",
        follow_up="two names on the board — one owner per line, the other becomes support"),
    row("2026-11-25 07:20", "BICC ATS (FIR)", kind="TASK", status="ASSIGNED",
        owner="", next_check="2026-11-27", area="FIR",
        follow_up="two names on the board — one owner per line"),

    # --- open outcomes from the goals line ---
    row("2026-11-23 07:05", "QIR software SAT", kind="TASK", status="ASSIGNED",
        owner="", next_check="", area="QIR",
        follow_up="goal 1 done in part (AMS test 24.11 ✓) — date TBC, set it"),

    # --- waiting lines: no owner, no promise ---
    row("2026-11-25 16:30", "EP dump SharePoint", kind="TODO", status="PENDING",
        owner="", next_check="", area="",
        follow_up="waiting: EP dump SharePoint — owner unknown"),
    row("2026-11-25 16:30", "ATW (T) T2.0", kind="TODO", status="PENDING",
        owner="", next_check="", area="",
        follow_up="waiting: ATW (T) T2.0 — owner unknown"),
]

# ---------------------------------------------------------------------------
# Days and fields this sheet deliberately does not invent.
# ---------------------------------------------------------------------------

GAPS = [
    ("day", "Fri 20.11 (week 47)",
     "No data from this session. Fill from the Notebook: week 47 close-out, "
     "Friday 13:00 report, open rows carried into week 48."),
    ("day", "Thu 26.11 (week 48)",
     "No board read. Fill from Thursday's Kick-off grid and the 16:30 Notebook "
     "page. Expected that day: PTW DC+, AC power-up, CAT6+FO patches, and "
     "target 2 pulling forward from 27.11."),
    ("day", "Fri 27.11 (week 48)",
     "No board read. Fill from Friday's grid and Notebook. Target 2 due, and "
     "the Friday 13:00 report — generate it after the day is entered, not before."),
    ("day", "Sat 28.11 / Sun 29.11",
     "Not logged, by the method. A missed day stays a gap; do not backfill it."),
    ("field", "owners left blank",
     "AC power-up · PTW DC+ · keys for JH Lee + Syukri · BICC ATS (FIR) · "
     "QIR software SAT · EP dump SharePoint · ATW (T) T2.0. They are blank on "
     "purpose: Follow-up shows them as 'no owner' until you fix them."),
    ("field", "next_check dates are provisional",
     "26.11 and 27.11 are my dates from the 25.11 read, not the board's. "
     "Overwrite them from the paper OPEN sheet."),
    ("field", "target 1 and target 3 dates",
     "Confirm both from Monday's sheet. Only target 2's date (27.11) was "
     "confirmed; it may pull to 26.11."),
    ("field", "activity wording",
     "Written without the ⇒/→/?/! marks, because type and status carry that. "
     "The 303 existing rows are in the same style."),
]


def build(out_path: Path) -> dict:
    wb = openpyxl.Workbook()

    ws = wb.active
    ws.title = "ACTIVITYLOG"
    ws.append(HEADERS)
    header_font = Font(bold=True)
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = PatternFill("solid", fgColor="E8E8E8")
    for r in ROWS:
        ws.append(r)

    widths = [8, 18, 62, 8, 40, 10, 6, 8, 14, 13, 7]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for r in range(2, ws.max_row + 1):
        ws.row_dimensions[r].height = 15
        ws.cell(row=r, column=3).alignment = openpyxl.styles.Alignment(
            wrap_text=True, vertical="top"
        )

    # --- reference sheets ---
    g = wb.create_sheet("GAPS & TODO")
    g.append(["kind", "item", "what to do"])
    for c in g[1]:
        c.font = header_font
        c.fill = PatternFill("solid", fgColor="E8E8E8")
    for kind, item, note in GAPS:
        g.append([kind, item, note])
    for i, w in enumerate([10, 30, 95], start=1):
        g.column_dimensions[get_column_letter(i)].width = w
    for r in range(2, g.max_row + 1):
        g.cell(row=r, column=3).alignment = openpyxl.styles.Alignment(
            wrap_text=True, vertical="top"
        )

    h = wb.create_sheet("README")
    h.append(["starter sheet for back-filling the log from paper"])
    h[1][0].font = Font(bold=True, size=12)
    for line in [
        "",
        "Settings -> Database -> Import Excel, pick this file. Nothing else.",
        "The importer reads the ACTIVITYLOG sheet only; GAPS & TODO and README are ignored.",
        "",
        f"Rows written: {len(ROWS)}",
        f"Days covered: Fri 20.11 missing · Mon 23 - Wed 25 present · Thu 26 - Fri 27 missing.",
        "Days not covered are listed on the GAPS sheet, not invented here.",
        "",
        "After importing:",
        "  1. Follow-up -> filter 'no owner' -> set owner, next check and area.",
        "  2. Log Timeline -> edit the provisional next_check dates.",
        "  3. Analysis -> weekly, week 48, to see what the report makes of it.",
        "",
        "Re-importing is safe: identical timestamp + activity rows are skipped,",
        "and the importer reports how many it skipped as duplicates.",
        "",
        "Timestamp convention: 16:30 when only the day is known, the real hour",
        "when the paper gave one (07:20 kick-off, 13:10 decision).",
    ]:
        h.append([line])
    h.column_dimensions["A"].width = 100

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)
    return {
        "file": str(out_path),
        "rows": len(ROWS),
        "task_rows": sum(1 for r in ROWS if r[3] == "TASK"),
        "gaps": len(GAPS),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT / f"backfill-{datetime.now():%Y%m%d}.xlsx",
        help="where to write the workbook (data/export/ by default, gitignored)",
    )
    args = parser.parse_args()

    result = build(args.out)
    print(f'file    {result["file"]}')
    print(f'rows    {result["rows"]}  ({result["task_rows"]} commitments)')
    print(f'gaps    {result["gaps"]} items listed, none invented')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())