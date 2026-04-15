# Confirmed

Django booking app. Public calendar → customer books a 30-minute slot → admin confirms in Django admin → customer gets a PDF confirmation by email.

## Stack

- Django 5.1 (Python 3.12)
- SQLite (dev + prod, prod on a mounted volume)
- Tailwind CSS via CDN
- WeasyPrint (HTML → PDF)
- Resend (email in prod; console in dev)
- Gunicorn + whitenoise
- Docker → Coolify

## Local dev

```sh
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # fill in SECRET_KEY etc.
python manage.py migrate
python manage.py createsuperuser

python manage.py runserver
```

Public calendar: http://localhost:8000/
Admin: http://localhost:8000/admin/

Emails print to the console by default. To route dev emails through Resend, set `RESEND_API_KEY` and `SEND_REAL_EMAILS=True` in `.env`.

## Business rules (edit in `confirmed_project/settings/base.py`)

- Business hours: 9:00 AM – 5:00 PM, Mon–Fri
- Slot length: 30 minutes
- Booking window: 40 days out
- Timezone: America/Chicago
- One booking per slot (enforced by a partial unique constraint)

## Email templates

Editable in the admin under **Email templates**. Three keys are seeded:

- `pending_ack` — sent to customer on submit
- `admin_notification` — sent to `ADMIN_NOTIFICATION_EMAIL` on submit
- `confirmation` — sent to customer when admin confirms (PDF attached)

Variables: `{{name}}`, `{{email}}`, `{{phone}}`, `{{date}}`, `{{time}}`.

## Docker

```sh
docker compose build
docker compose up
```

Persistent data (SQLite DB, generated PDFs, user media) lives under `/data` in the container, backed by the `confirmed_data` named volume.

## Deploy to Coolify

1. Point Coolify at this repo, Dockerfile build.
2. Mount a **persistent volume at `/data`** (SQLite + PDFs + media live here).
3. Expose port `8000`.
4. Set env vars:
   - `SECRET_KEY` — long random string
   - `DEBUG=False`
   - `ALLOWED_HOSTS` — your domain(s), comma-separated
   - `CSRF_TRUSTED_ORIGINS` — `https://yourdomain.tld`
   - `DJANGO_SETTINGS_MODULE=confirmed_project.settings.prod`
   - `DEFAULT_FROM_EMAIL` — verified Resend sender
   - `ADMIN_NOTIFICATION_EMAIL` — where admin notifications go
   - `RESEND_API_KEY` — your Resend key
5. First deploy runs `migrate` + `collectstatic` via `entrypoint.sh`. Then `exec` into the container once to `createsuperuser`.

### Resend sender note

`onboarding@resend.dev` only delivers to the Resend account owner's verified address — fine for testing. For real traffic, verify a domain in Resend and set `DEFAULT_FROM_EMAIL` to an address on that domain.

## Project layout

```
confirmed_project/     Django project (split settings: base/dev/prod)
bookings/              App: models, views, slot logic, emails, PDFs
templates/             HTML (base, calendar, day, success, pdfs/)
static/                Static assets
Dockerfile             Multi-stage build with WeasyPrint system deps
entrypoint.sh          migrate → collectstatic → gunicorn
docker-compose.yml     Local parity with prod
```
