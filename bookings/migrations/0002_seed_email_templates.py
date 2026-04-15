from django.db import migrations


SEEDS = [
    {
        "key": "pending_ack",
        "subject": "We got your booking request, {{name}}",
        "body_text": (
            "Hi {{name}},\n\n"
            "Thanks for booking with Confirmed. We've received your request for "
            "{{date}} at {{time}} and will send a confirmation shortly.\n\n"
            "If anything looks wrong, reply to this email and let us know.\n\n"
            "— Confirmed"
        ),
        "body_html": "",
    },
    {
        "key": "admin_notification",
        "subject": "New booking: {{name}} — {{date}} {{time}}",
        "body_text": (
            "A new booking was just submitted.\n\n"
            "Name:  {{name}}\n"
            "Email: {{email}}\n"
            "Phone: {{phone}}\n"
            "Slot:  {{date}} at {{time}}\n\n"
            "Review and confirm in the admin panel."
        ),
        "body_html": "",
    },
    {
        "key": "confirmation",
        "subject": "Your booking is confirmed — {{date}} at {{time}}",
        "body_text": (
            "Hi {{name}},\n\n"
            "Your booking is confirmed for {{date}} at {{time}}. Full details "
            "are attached as a PDF.\n\n"
            "See you then!\n\n"
            "— Confirmed"
        ),
        "body_html": "",
    },
]


def seed(apps, schema_editor):
    EmailTemplate = apps.get_model("bookings", "EmailTemplate")
    for row in SEEDS:
        EmailTemplate.objects.update_or_create(
            key=row["key"],
            defaults={
                "subject": row["subject"],
                "body_text": row["body_text"],
                "body_html": row["body_html"],
            },
        )


def unseed(apps, schema_editor):
    EmailTemplate = apps.get_model("bookings", "EmailTemplate")
    EmailTemplate.objects.filter(key__in=[s["key"] for s in SEEDS]).delete()


class Migration(migrations.Migration):
    dependencies = [("bookings", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
