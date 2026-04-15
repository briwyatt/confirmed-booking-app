"""PDF generation for confirmed bookings (WeasyPrint)."""

from __future__ import annotations

from django.conf import settings
from django.template.loader import render_to_string
from weasyprint import HTML

from .models import Booking
from .slots import business_tz


def render_confirmation_pdf(booking: Booking) -> bytes:
    local = booking.start_at.astimezone(business_tz())
    html = render_to_string(
        "pdfs/confirmation.html",
        {
            "booking": booking,
            "date_long": local.strftime("%A, %B %-d, %Y"),
            "time_long": local.strftime("%-I:%M %p %Z"),
        },
    )
    return HTML(string=html).write_pdf()


def save_confirmation_pdf(booking: Booking) -> str:
    """Render + save under PDF_ROOT. Returns relative path stored on the model."""
    settings.PDF_ROOT.mkdir(parents=True, exist_ok=True)
    filename = f"booking-{booking.id:06d}.pdf"
    path = settings.PDF_ROOT / filename
    path.write_bytes(render_confirmation_pdf(booking))
    return str(path.relative_to(settings.BASE_DIR))
