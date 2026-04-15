from __future__ import annotations

import calendar as pycalendar
from dataclasses import dataclass
from datetime import date, datetime

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone

from .emails import send_admin_notification, send_pending_ack
from .forms import BookingForm
from .models import Booking
from .slots import (
    available_slots_for_day,
    booking_window,
    business_tz,
    is_slot_bookable,
)


@dataclass
class DayCell:
    date: date
    in_month: bool
    is_today: bool
    is_past: bool
    in_window: bool
    has_slots: bool

    @property
    def clickable(self) -> bool:
        return self.in_month and self.in_window and not self.is_past and self.has_slots


def _parse_month(value: str | None) -> date:
    today = timezone.localtime().date()
    if not value:
        return today.replace(day=1)
    try:
        return datetime.strptime(value, "%Y-%m").date().replace(day=1)
    except ValueError:
        return today.replace(day=1)


def _shift_month(anchor: date, months: int) -> date:
    total = anchor.year * 12 + (anchor.month - 1) + months
    return date(total // 12, total % 12 + 1, 1)


def calendar_view(request):
    window_start, window_end = booking_window()
    anchor = _parse_month(request.GET.get("month"))

    cal = pycalendar.Calendar(firstweekday=6)
    today = timezone.localtime().date()

    cells: list[DayCell] = []
    for d in cal.itermonthdates(anchor.year, anchor.month):
        in_month = d.month == anchor.month
        in_window = window_start <= d <= window_end
        is_past = d < today
        has_slots = bool(
            in_month and in_window and not is_past and available_slots_for_day(d)
        )
        cells.append(
            DayCell(
                date=d,
                in_month=in_month,
                is_today=d == today,
                is_past=is_past,
                in_window=in_window,
                has_slots=has_slots,
            )
        )

    weeks = [cells[i : i + 7] for i in range(0, len(cells), 7)]

    prev_month = _shift_month(anchor, -1)
    next_month = _shift_month(anchor, 1)

    return render(
        request,
        "bookings/calendar.html",
        {
            "anchor": anchor,
            "weeks": weeks,
            "weekday_headers": ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
            "prev_month": prev_month.strftime("%Y-%m"),
            "next_month": next_month.strftime("%Y-%m"),
            "prev_allowed": prev_month >= window_start.replace(day=1),
            "next_allowed": next_month <= window_end,
            "window_start": window_start,
            "window_end": window_end,
        },
    )


def day_view(request, day: str):
    try:
        d = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError:
        raise Http404("Invalid date")

    window_start, window_end = booking_window()
    if d < window_start or d > window_end:
        raise Http404("Date outside booking window")

    slots = available_slots_for_day(d)
    picked_iso = request.GET.get("slot", "")
    picked_slot = next((s for s in slots if s.iso == picked_iso), None)

    return render(
        request,
        "bookings/day.html",
        {
            "day": d,
            "slots": slots,
            "picked_slot": picked_slot,
            "form": BookingForm(),
        },
    )


def book(request):
    if request.method != "POST":
        return redirect("bookings:calendar")

    slot_iso = request.POST.get("slot", "")
    tz = business_tz()
    try:
        local_dt = datetime.strptime(slot_iso, "%Y-%m-%dT%H:%M").replace(tzinfo=tz)
    except ValueError:
        messages.error(request, "That slot is invalid. Please pick another.")
        return redirect("bookings:calendar")

    if not is_slot_bookable(local_dt):
        messages.error(request, "That slot is no longer available. Please pick another.")
        return redirect("bookings:day", day=local_dt.date().isoformat())

    form = BookingForm(request.POST)
    if not form.is_valid():
        slots = available_slots_for_day(local_dt.date())
        picked_slot = next((s for s in slots if s.iso == slot_iso), None)
        return render(
            request,
            "bookings/day.html",
            {
                "day": local_dt.date(),
                "slots": slots,
                "picked_slot": picked_slot,
                "form": form,
            },
        )

    booking = form.save(commit=False)
    booking.start_at = local_dt

    try:
        with transaction.atomic():
            booking.save()
    except IntegrityError:
        messages.error(request, "Someone just grabbed that slot. Please pick another.")
        return redirect("bookings:day", day=local_dt.date().isoformat())

    try:
        send_pending_ack(booking)
    except Exception:
        pass
    try:
        send_admin_notification(booking)
    except Exception:
        pass

    return redirect(reverse("bookings:success") + f"?id={booking.pk}")


def success(request):
    booking_id = request.GET.get("id")
    ctx: dict = {}
    if booking_id:
        ctx["booking"] = Booking.objects.filter(pk=booking_id).first()
    return render(request, "bookings/success.html", ctx)
