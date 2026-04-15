"""Development settings — console emails, DEBUG on, open hosts."""

from .base import *  # noqa: F401,F403

DEBUG = True

ALLOWED_HOSTS = ["*"]

SECRET_KEY = env("SECRET_KEY", "django-insecure-dev-only-change-me")  # noqa: F405

if SEND_REAL_EMAILS and RESEND_API_KEY:  # noqa: F405
    EMAIL_BACKEND = "bookings.email_backends.ResendEmailBackend"
else:
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

STATICFILES_STORAGE = "django.contrib.staticfiles.storage.StaticFilesStorage"
