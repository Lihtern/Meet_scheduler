from __future__ import annotations
from datetime import date, datetime

def week_color(anchor_date_iso: str, target: date | None = None) -> str:
    try:
        an = datetime.fromisoformat(anchor_date_iso).date()
    except Exception:
        an = date.today()
    d = target or date.today()
    delta_weeks = (d - an).days // 7
    return "yellow" if (delta_weeks % 2 == 0) else "blue"
