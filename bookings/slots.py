"""
Slot generation + availability logic.

All slots are reasoned about in the business timezone (settings.TIME_ZONE =
America/Chicago) and stored as UTC in the DB thanks to USE_TZ=True.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

from .models import Booking


def business_tz() -> ZoneInfo:
    return ZoneInfo(settings.TIME_ZONE)


@dataclass(frozen=True)
class Slot:
    start: datetime

    @property
    def end(self) -> datetime:
        return self.start + timedelta(minutes=settings.SLOT_MINUTES)

    @property
    def date_key(self) -> date:
        return self.start.astimezone(business_tz()).date()

    @property
    def display_time(self) -> str:
        return self.start.astimezone(business_tz()).strftime("%-I:%M %p")

    @property
    def iso(self) -> str:
        return self.start.astimezone(business_tz()).strftime("%Y-%m-%dT%H:%M")


def _is_business_day(d: date) -> bool:
    return d.weekday() in settings.BUSINESS_DAYS


def generate_slots_for_day(d: date) -> list[Slot]:
    """All slots for a given date, regardless of availability. Empty if not a business day."""
    if not _is_business_day(d):
        return []

    tz = business_tz()
    slots: list[Slot] = []
    cursor = datetime.combine(d, time(settings.BUSINESS_HOURS_START, 0), tzinfo=tz)
    end_of_day = datetime.combine(d, time(settings.BUSINESS_HOURS_END, 0), tzinfo=tz)
    step = timedelta(minutes=settings.SLOT_MINUTES)
    while cursor < end_of_day:
        slots.append(Slot(start=cursor))
        cursor += step
    return slots


def booking_window() -> tuple[date, date]:
    """Inclusive (start, end) date range of the bookable window in business TZ."""
    today = timezone.localtime().date()
    return today, today + timedelta(days=settings.BOOKING_WINDOW_DAYS)


def _active_slot_starts(start: date, end: date) -> set[datetime]:
    """UTC-aware datetimes of all active (non-cancelled) bookings in the range."""
    tz = business_tz()
    window_start = datetime.combine(start, time.min, tzinfo=tz)
    window_end = datetime.combine(end + timedelta(days=1), time.min, tzinfo=tz)
    qs = Booking.objects.exclude(status=Booking.Status.CANCELLED).filter(
        start_at__gte=window_start,
        start_at__lt=window_end,
    )
    return {b.start_at for b in qs}


def available_slots_for_day(d: date) -> list[Slot]:
    """Slots on `d` that aren't in the past and aren't already booked."""
    now = timezone.now()
    if d < now.astimezone(business_tz()).date():
        return []

    all_slots = generate_slots_for_day(d)
    if not all_slots:
        return []

    taken = _active_slot_starts(d, d)
    return [s for s in all_slots if s.start > now and s.start not in taken]


def available_days() -> list[date]:
    """Business days within the booking window that have at least one free slot."""
    start, end = booking_window()
    taken = _active_slot_starts(start, end)
    now = timezone.now()

    result: list[date] = []
    day = start
    while day <= end:
        if _is_business_day(day):
            slots = generate_slots_for_day(day)
            if any(s.start > now and s.start not in taken for s in slots):
                result.append(day)
        day += timedelta(days=1)
    return result


def is_slot_bookable(dt: datetime) -> bool:
    """Final server-side check before creating a Booking.

    Guards against: past slots, out-of-window slots, non-business-day, off-grid
    time, and already-taken slots.
    """
    if dt.tzinfo is None:
        return False

    start, end = booking_window()
    local = dt.astimezone(business_tz())

    if local.date() < start or local.date() > end:
        return False
    if not _is_business_day(local.date()):
        return False
    if local <= timezone.localtime():
        return False

    if local.hour < settings.BUSINESS_HOURS_START or local.hour >= settings.BUSINESS_HOURS_END:
        return False
    if local.minute % settings.SLOT_MINUTES != 0 or local.second != 0:
        return False

    return not Booking.objects.filter(start_at=dt).exclude(
        status=Booking.Status.CANCELLED
    ).exists()
