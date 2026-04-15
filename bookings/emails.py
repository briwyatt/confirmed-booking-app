"""
Email helpers. Phase 6 will expand with Resend + HTML rendering + PDF attach.
For now this resolves DB-backed templates and sends via the configured backend
(console in dev).
"""

from __future__ import annotations

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from .models import Booking, EmailTemplate
from .slots import business_tz


def _context_for(booking: Booking) -> dict[str, str]:
    local = booking.start_at.astimezone(business_tz())
    return {
        "name": booking.name,
        "email": booking.email,
        "phone": booking.phone,
        "date": local.strftime("%A, %B %-d, %Y"),
        "time": local.strftime("%-I:%M %p %Z"),
    }


def _render(template: str, ctx: dict[str, str]) -> str:
    for k, v in ctx.items():
        template = template.replace("{{" + k + "}}", v)
        template = template.replace("{{ " + k + " }}", v)
    return template


def _send(key: str, to: list[str], ctx: dict[str, str], attachments=None) -> bool:
    try:
        tmpl = EmailTemplate.objects.get(key=key)
    except EmailTemplate.DoesNotExist:
        return False

    subject = _render(tmpl.subject, ctx)
    text_body = _render(tmpl.body_text, ctx)
    html_body = _render(tmpl.body_html, ctx) if tmpl.body_html else ""

    msg = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=to,
    )
    if html_body:
        msg.attach_alternative(html_body, "text/html")
    for a in attachments or []:
        msg.attach(*a)
    msg.send(fail_silently=False)
    return True


def send_pending_ack(booking: Booking) -> bool:
    return _send("pending_ack", [booking.email], _context_for(booking))


def send_admin_notification(booking: Booking) -> bool:
    return _send(
        "admin_notification",
        [settings.ADMIN_NOTIFICATION_EMAIL],
        _context_for(booking),
    )


def send_confirmation(booking: Booking, pdf_bytes: bytes | None = None) -> bool:
    ctx = _context_for(booking)
    attachments = []
    if pdf_bytes:
        filename = f"confirmation-{booking.start_at:%Y%m%d-%H%M}.pdf"
        attachments.append((filename, pdf_bytes, "application/pdf"))
    return _send("confirmation", [booking.email], ctx, attachments=attachments)
