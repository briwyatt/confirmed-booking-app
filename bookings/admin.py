import logging

from django.contrib import admin, messages
from django.utils import timezone

from .emails import send_confirmation
from .models import Booking, EmailTemplate
from .pdfs import render_confirmation_pdf, save_confirmation_pdf

logger = logging.getLogger(__name__)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "start_at", "status", "created_at")
    list_filter = ("status", "start_at")
    search_fields = ("name", "email", "phone")
    ordering = ("-start_at",)
    readonly_fields = ("created_at", "confirmed_at", "pdf_path")
    date_hierarchy = "start_at"
    actions = ["confirm_bookings"]

    fieldsets = (
        ("Customer", {"fields": ("name", "email", "phone")}),
        ("Booking", {"fields": ("start_at", "status")}),
        ("Tracking", {"fields": ("created_at", "confirmed_at", "pdf_path")}),
    )

    @admin.action(description="Confirm selected bookings")
    def confirm_bookings(self, request, queryset):
        pending = queryset.filter(status=Booking.Status.PENDING)
        confirmed = 0
        email_failed = 0

        for booking in pending:
            booking.status = Booking.Status.CONFIRMED
            booking.confirmed_at = timezone.now()
            booking.save(update_fields=["status", "confirmed_at"])

            try:
                pdf_bytes = render_confirmation_pdf(booking)
                booking.pdf_path = save_confirmation_pdf(booking)
                booking.save(update_fields=["pdf_path"])
            except Exception:
                logger.exception("PDF generation failed for booking %s", booking.pk)
                pdf_bytes = None

            try:
                send_confirmation(booking, pdf_bytes=pdf_bytes)
            except Exception:
                logger.exception("Confirmation email failed for booking %s", booking.pk)
                email_failed += 1

            confirmed += 1

        skipped = queryset.count() - confirmed
        parts = [f"Confirmed {confirmed} booking(s)."]
        if email_failed:
            parts.append(f"{email_failed} email(s) failed (see logs).")
        if skipped:
            parts.append(f"Skipped {skipped} (not pending).")

        self.message_user(
            request,
            " ".join(parts),
            level=messages.WARNING if email_failed else messages.SUCCESS,
        )


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ("key", "subject", "updated_at")
    readonly_fields = ("updated_at",)
    fieldsets = (
        (None, {"fields": ("key", "subject")}),
        ("Body", {"fields": ("body_text", "body_html")}),
        ("Meta", {"fields": ("updated_at",)}),
    )
