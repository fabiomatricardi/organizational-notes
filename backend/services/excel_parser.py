"""
Excel file parser for importing existing data.
"""
import openpyxl
from datetime import datetime, date
from pathlib import Path
from backend.database import get_db

# Column order of the ACTIVITYLOG sheet. The first 8 are the original import
# format; owner / next_check / area were added so the sheet can carry the open
# register as well as the history. Missing trailing columns default to None,
# so an 8-column file still imports exactly as before.
COLUMNS = [
    "ID", "timestamp", "activity", "type", "follow_up",
    "status", "reference_id", "eta", "owner", "next_check", "area",
]

IMPORT_FIELDS = [
    "timestamp", "activity", "type", "follow_up", "status",
    "reference_id", "eta", "owner", "next_check", "area",
]


def _as_datetime(value) -> str | None:
    """xlsx date cells arrive as datetime/date objects; keep ISO for the DB."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    return text or None


def _as_date_only(value) -> str | None:
    """next_check is a DATE column: strip any time part."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    return text[:10] if text else None


def row_to_record(row) -> dict:
    """Map a worksheet row onto the known columns, tolerating short rows."""
    values = list(row)[:len(COLUMNS)]
    values += [None] * (len(COLUMNS) - len(values))
    return dict(zip(COLUMNS, values))


async def import_excel(file_path: str) -> dict:
    wb = openpyxl.load_workbook(file_path, data_only=True)

    if "ACTIVITYLOG" not in wb.sheetnames:
        raise ValueError("Excel file must contain 'ACTIVITYLOG' sheet")

    ws = wb["ACTIVITYLOG"]
    stats = {"imported": 0, "skipped": 0, "duplicates": 0, "errors": []}

    db = await get_db()
    try:
        # Guard against double import: an identical (timestamp, activity) pair
        # is reported, never silently written twice.
        existing = {
            (str(r[0]), r[1])
            for r in await (await db.execute(
                "SELECT timestamp, activity FROM log_entries"
            )).fetchall()
        }

        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                rec = row_to_record(row)
                activity = (rec["activity"] or "").strip()

                if not activity:
                    stats["skipped"] += 1
                    continue

                timestamp_str = _as_datetime(rec["timestamp"]) or datetime.now().isoformat()
                if (timestamp_str, activity) in existing:
                    stats["duplicates"] += 1
                    continue

                entry_type = rec["type"] or "LOG"
                status = rec["status"] or "LOG"
                reference_id = rec["reference_id"] or None
                eta = _as_datetime(rec["eta"])
                owner = (str(rec["owner"]).strip() if rec["owner"] else None) or None
                next_check = _as_date_only(rec["next_check"])
                area = (str(rec["area"]).strip() if rec["area"] else None) or None

                await db.execute(
                    """INSERT INTO log_entries
                       (timestamp, activity, type, follow_up, status, reference_id,
                        eta, owner, next_check, area, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        timestamp_str,
                        activity,
                        entry_type,
                        rec["follow_up"],
                        status,
                        reference_id,
                        eta,
                        owner,
                        next_check,
                        area,
                        datetime.now().isoformat(),
                        datetime.now().isoformat(),
                    )
                )
                existing.add((timestamp_str, activity))
                stats["imported"] += 1
            except Exception as e:
                stats["errors"].append(f"Row {row_idx}: {str(e)}")

        await db.commit()
        return stats
    finally:
        await db.close()


async def export_excel(file_path: str) -> dict:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "ACTIVITYLOG"

    headers = [
        "ID", "timestamp", "activity", "type", "Follow up", "STATUS",
        "REFERENCE ID", "ETA", "owner", "next_check", "area",
    ]
    ws.append(headers)

    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM log_entries ORDER BY timestamp DESC"
        )
        rows = await cursor.fetchall()

        for row in rows:
            entry = dict(row)
            ws.append([
                entry["id"],
                entry["timestamp"],
                entry["activity"],
                entry["type"],
                entry.get("follow_up"),
                entry.get("status"),
                entry.get("reference_id"),
                entry.get("eta"),
                entry.get("owner"),
                entry.get("next_check"),
                entry.get("area"),
            ])

        wb.save(file_path)
        return {"exported": len(rows), "file": file_path}
    finally:
        await db.close()
