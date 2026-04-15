from django.db import models
from django.db.models import Q


class Booking(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=32)
    start_at = models.DateTimeField()
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    pdf_path = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-start_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["start_at"],
                condition=~Q(status="cancelled"),
                name="unique_active_booking_per_slot",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "start_at"]),
        ]

    def __str__(self):
        return f"{self.name} — {self.start_at:%Y-%m-%d %H:%M} ({self.status})"


class EmailTemplate(models.Model):
    class Key(models.TextChoices):
        PENDING_ACK = "pending_ack", "Booking received (customer)"
        ADMIN_NOTIFICATION = "admin_notification", "New booking (admin)"
        CONFIRMATION = "confirmation", "Confirmation (customer)"

    key = models.CharField(max_length=32, choices=Key.choices, unique=True)
    subject = models.CharField(max_length=255)
    body_text = models.TextField(
        help_text="Plain-text body. Supports {{name}}, {{date}}, {{time}}, {{email}}, {{phone}}.",
    )
    body_html = models.TextField(
        blank=True,
        help_text="Optional HTML body. Same variables as plaintext.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.get_key_display()
