r"""
Dry-run an Excel import: try it on a copy, never the live database.

Copies data/personal_log.db to a scratch file, points the importer at it, and
reports what would land. Use this before Settings -> Import Excel, so a
wrong-column or double import is a printed report instead of a repair job.

    .venv\Scripts\python.exe tools\preview_import.py C:\myAI\export\backfill-WK48-20261129.xlsx

Exit code: 0 if the sheet imported cleanly, 1 if any row errored.
"""
from __future__ import annotations

import argparse
import asyncio
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

try:  # the console is cp1252; ✓ and • need utf-8
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend import database  # noqa: E402
from backend.services import excel_parser  # noqa: E402


def show(rows) -> None:
    for r in rows:
        first = (r["activity"] or "").splitlines()
        print(
            f'{r["timestamp"][:16]} | {r["type"]:4} | {r["status"]:9} | '
            f'{(r["owner"] or "-"):9} | {(r["area"] or "-"):4} | '
            f'{(r["next_check"] or "-"):10} | {(first[0] if first else "")[:46]}'
        )


async def preview(xlsx: Path) -> int:
    scratch = Path(tempfile.mkdtemp())
    copy = scratch / "personal_log.db"
    shutil.copy2(ROOT / "data" / "personal_log.db", copy)
    database.DATABASE_PATH = str(copy)

    before = sqlite3.connect(f"file:{copy}?mode=ro", uri=True).execute(
        "SELECT count(*) FROM log_entries"
    ).fetchone()[0]

    result = await excel_parser.import_excel(str(xlsx))
    print("first pass :", result)
    print("second pass:", await excel_parser.import_excel(str(xlsx)),
          " <- should show the same count as duplicates, 0 imported")

    conn = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    new = conn.execute(
        "SELECT * FROM log_entries WHERE timestamp >= '2026-11-20' ORDER BY timestamp"
    ).fetchall()

    print(f"\n--- what would land: {len(new)} rows (database has {before}) ---")
    show(new)

    orphans = conn.execute(
        "SELECT activity FROM log_entries WHERE timestamp >= '2026-11-20' "
        "AND type IN ('TODO','TASK') AND (owner IS NULL OR owner = '')"
    ).fetchall()
    print(f"\n--- no owner yet: {len(orphans)} ---")
    for o in orphans:
        print("  ", (o["activity"] or "").splitlines()[0])

    undated = conn.execute(
        "SELECT activity FROM log_entries WHERE timestamp >= '2026-11-20' "
        "AND type IN ('TODO','TASK') AND status != 'COMPLETED' "
        "AND (next_check IS NULL OR next_check = '')"
    ).fetchall()
    print(f"\n--- open, no next check: {len(undated)} ---")
    for u in undated:
        print("  ", (u["activity"] or "").splitlines()[0])

    conn.close()
    shutil.rmtree(scratch, ignore_errors=True)
    return 1 if result["errors"] else 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("xlsx", type=Path)
    args = parser.parse_args()
    return asyncio.run(preview(args.xlsx))


if __name__ == "__main__":
    raise SystemExit(main())