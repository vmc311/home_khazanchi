"""A calendar file. The phone's own calendar gives the reminder, not this app."""
from datetime import date, datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def _event(uid: str, start: datetime, rule: str, title: str, link: str) -> list[str]:
    utc = start.astimezone(timezone.utc)
    return ["BEGIN:VEVENT", f"UID:{uid}@home-khazanchi",
            f"DTSTAMP:{utc:%Y%m%dT%H%M%SZ}", f"DTSTART:{utc:%Y%m%dT%H%M%SZ}",
            f"DTEND:{utc + timedelta(minutes=5):%Y%m%dT%H%M%SZ}", f"RRULE:{rule}",
            f"SUMMARY:{title}", *([f"DESCRIPTION:{link}"] if link else []),
            "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{title}", "TRIGGER:PT0M",
            "END:VALARM", "END:VEVENT"]


def calendar(daily: time, sunday: time, today: date, link: str = "") -> str:
    first = today + timedelta(days=1)
    next_sunday = today + timedelta(days=(6 - today.weekday()) % 7 or 7)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Home Khazanchi//EN"]
    lines += _event("daily", datetime.combine(first, daily, IST), "FREQ=DAILY",
                    "Tell Khazanchi today's expenses in one sentence", link)
    lines += _event("sunday", datetime.combine(next_sunday, sunday, IST), "FREQ=WEEKLY",
                    "Listen to the Sunday review together", link)
    return "\r\n".join([*lines, "END:VCALENDAR", ""])
