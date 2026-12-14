"""Deterministic core for OV/sleep planning; no external side effects."""
from dataclasses import dataclass
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Amsterdam")

@dataclass(frozen=True)
class AlarmPlan:
    train_departure: datetime
    rainy: bool
    wake: datetime
    bedtime: datetime
    evening_alarm: datetime
    leave_home: datetime


def scheduled_train_departure(legs):
    """Return first transit leg departure, ignoring access walking legs.

    Transitous timestamps may be UTC (`Z`); retain their offset until the
    alarm calculation normalizes them to Europe/Amsterdam.
    """
    for leg in legs:
        mode = str(leg.get('mode', '')).upper()
        if mode not in ('WALK', 'FOOT', ''):
            place = leg.get('from', {})
            value = (place.get('departure') or place.get('departureTime')
                     or leg.get('startTime'))
            if value:
                parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
                if parsed.tzinfo is None:
                    raise ValueError('transit departure must include timezone')
                return parsed.astimezone(TZ)
    raise ValueError('no timed transit leg')


def calculate_alarm(train_departure: datetime, rainy: bool, sleep_hours: float = 9, sleep_latency_minutes: int = 0, evening_lead_minutes: int = 20) -> AlarmPlan:
    """Use local train departure as authority; datetimes must be aware.

    Rain adds 10 minutes to the 55-minute wake lead (65 total); leaving-home
    is a separate 30-minute pre-train buffer and is not added to wake time.
    """
    if train_departure.tzinfo is None:
        raise ValueError("train_departure must be timezone-aware")
    departure = train_departure.astimezone(TZ)
    wake = departure - timedelta(minutes=65 if rainy else 55)
    bedtime = wake - timedelta(hours=sleep_hours) - timedelta(minutes=sleep_latency_minutes)
    evening = bedtime - timedelta(minutes=evening_lead_minutes)
    return AlarmPlan(departure, rainy, wake, bedtime, evening, departure - timedelta(minutes=30))


def university_target(first_physical_start: datetime, skip_self_study: bool = False, default_start: time = time(8, 30), arrival_margin_minutes: int = 5) -> datetime:
    if first_physical_start.tzinfo is None:
        raise ValueError("first_physical_start must be timezone-aware")
    effective = first_physical_start if skip_self_study else min(first_physical_start, first_physical_start.replace(hour=default_start.hour, minute=default_start.minute, second=0, microsecond=0))
    return effective - timedelta(minutes=arrival_margin_minutes)


def stage_target(start: datetime, arrival_margin_minutes: int = 5) -> datetime:
    if start.tzinfo is None:
        raise ValueError("start must be timezone-aware")
    return start - timedelta(minutes=arrival_margin_minutes)


def classify_day(university_events, stage_events, explicit_free, calendar_errors=()):
    """Fail closed: returns conflict/missing/error separately; empty is never free."""
    if calendar_errors:
        return "calendar_error"
    u, s, f = bool(university_events), bool(stage_events), bool(explicit_free)
    if f and (u or s): return "conflict"
    if u and s: return "both"
    if u: return "university"
    if s: return "stage"
    if f: return "free"
    return "missing"


def fallback(now: datetime, existing_safe_wake: datetime | None = None):
    """Safe fallback: fixed 06:45 wake, preserving an earlier confirmed wake."""
    if now.tzinfo is None: raise ValueError("now must be timezone-aware")
    day = now.date() + (timedelta(days=1) if now.time() >= time(19, 0) else timedelta())
    wake = datetime.combine(day, time(6, 45), TZ)
    if existing_safe_wake and existing_safe_wake < wake:
        wake = existing_safe_wake
    return {"wake": wake, "bedtime": wake - timedelta(hours=9), "evening_alarm": wake - timedelta(hours=9, minutes=20)}
