# Confirmed — Project Plan

Booking app with public calendar, admin confirmation flow, and email + PDF confirmation.

## Locked Decisions

| Decision | Value |
|---|---|
| App name | `confirmed` |
| Python | 3.12.1 (via pyenv) |
| Django | 5.1.x |
| DB | SQLite (dev + prod on Coolify volume) |
| Styling | Tailwind CSS (CDN for dev, build step for prod) |
| Email (dev) | `console.EmailBackend` |
| Email (prod) | Resend (stubbed API key for now) |
| PDF | WeasyPrint (HTML → PDF) |
| Timezone | `America/Chicago` (Central) |
| Slot length | 30 min |
| Business hours | 9:00 AM – 5:00 PM, Mon–Fri |
| Booking window | Up to 40 days out |
| Concurrency | One booking per slot (first-come locks) |
| Services | Single type (no picker) |
| Customer auth | Anonymous (name, email, phone only) |
| Admin | Django built-in admin |
| Deploy | Docker → Coolify |

---

## Phase 0 — Scaffolding  ✅

- [x] Create `/Users/bri.wyatt_1/bri_dev/confirmed/`
- [x] Create venv (`./venv`, Python 3.12)
- [x] Install deps: Django, resend, weasyprint, python-dotenv, gunicorn, whitenoise, pillow
- [x] `requirements.txt` frozen
- [x] `django-admin startproject confirmed_project .`
- [x] `startapp bookings`
- [x] Create `templates/`, `static/`, `media/`, `pdfs/` dirs
- [x] Write `PLAN.md`

## Phase 1 — Core Config  ✅

- [x] Split settings: `settings/base.py`, `dev.py`, `prod.py`
- [x] Load from `.env` (python-dotenv); commit `.env.example`
- [x] Set `TIME_ZONE = "America/Chicago"`, `USE_TZ = True`
- [x] Configure `STATICFILES_DIRS`, `MEDIA_ROOT`, `TEMPLATES` dirs
- [x] Configure email backend switch (console in dev, Resend stubbed in prod — full wiring in Phase 6)
- [x] Add `.gitignore`, `.dockerignore`
- [x] Create superuser (`mbriwyatt`)

## Phase 2 — Data Model (`bookings` app)  ✅

- [x] `Booking` model: `name`, `email`, `phone`, `start_at` (datetime), `status` (pending/confirmed/cancelled), `created_at`, `confirmed_at`, `pdf_path`
- [x] DB uniqueness: one booking per `start_at` where status != cancelled (partial unique constraint)
- [x] `EmailTemplate` model: `key` (pending_ack / admin_notification / confirmation), `subject`, `body_html`, `body_text` — editable in admin
- [x] Seed default email templates via data migration (`0002_seed_email_templates`)
- [x] Admin registration for `Booking` (list filter by status, "Confirm" action) and `EmailTemplate`

## Phase 3 — Slot Logic  ✅

- [x] `slots.py` utility: generate 30-min slots between 9–5 Mon–Fri, up to 40 days out
- [x] Filter out past slots and any slot with an active booking
- [x] Timezone-aware (all slot math in `America/Chicago`, stored as UTC)
- [x] `is_slot_bookable()` guard for server-side re-validation on submit

## Phase 4 — Public Booking Flow  ✅

- [x] View: calendar grid (month view, click day → show available slots)
- [x] View: slot detail → booking form (name, email, phone)
- [x] Form validation + slot re-check on submit (race condition guard via partial unique constraint + atomic block)
- [x] On submit: create `Booking` (status=pending), send pending-ack email to customer, send new-booking notification to admin
- [x] Success page
- [x] Responsive templates (Tailwind CDN) — single template set, mobile-first, scales to desktop

## Phase 5 — Admin Confirmation Flow  ✅

- [x] Admin "Confirm" action on `Booking` changelist
- [x] On confirm: status → confirmed, generate PDF (WeasyPrint, HTML template), attach to confirmation email, send to customer
- [x] Store PDF in `pdfs/` (filename `booking-NNNNNN.pdf`), save relative path on `Booking.pdf_path`
- [x] Admin notification email on new booking (sent from `views.book` on create)

## Phase 6 — Email System  ✅

- [x] `bookings/emails.py`: `send_pending_ack`, `send_admin_notification`, `send_confirmation`
- [x] Resolve templates from DB (`EmailTemplate` by key) with variable substitution (`{{name}}`, `{{date}}`, `{{time}}`, `{{email}}`, `{{phone}}`)
- [x] Resend backend (`bookings.email_backends.ResendEmailBackend`) with text + HTML + attachments
- [x] `SEND_REAL_EMAILS` dev toggle; prod always uses Resend
- [x] HTML alternative supported (empty by default; editable in admin per template)

## Phase 7 — PDF Generation  ✅

- [x] Template: `templates/pdfs/confirmation.html` (inline CSS, WeasyPrint-friendly)
- [x] `bookings/pdfs.py`: `render_confirmation_pdf()` + `save_confirmation_pdf()`
- [x] Attach to confirmation email + save copy on disk

## Phase 8 — Frontend Polish

- [ ] Tailwind setup (CDN for dev simplicity; note: swap to build step later if needed)
- [ ] Calendar UI: month nav, disabled past days, visual slot availability
- [ ] Mobile-adaptive: single responsive template set (no separate mobile URLs)
- [ ] Base template with nav, footer
- [ ] Form error states, loading states

## Phase 9 — Docker + Coolify  ✅

- [x] `Dockerfile` (multi-stage, slim Python base, WeasyPrint system deps)
- [x] `docker-compose.yml` for local parity
- [x] `entrypoint.sh`: migrate, collectstatic, gunicorn
- [x] Volume mount for `db.sqlite3` + `media/` + `pdfs/` (single `/data` volume)
- [x] `.env` wiring for Coolify (env_file in compose; DATABASE_PATH/MEDIA_ROOT/PDF_ROOT overridable)
- [ ] README with deploy steps (deferred — ask before writing)
- [ ] Validate `docker compose build` (blocked: Docker daemon not running locally)

## Phase 10 — Verification

- [ ] Run through full flow end-to-end in dev: book → pending email in console → admin confirms → confirmation email with PDF attachment
- [ ] Double-booking attempt → blocked
- [ ] Admin can edit email templates → next send uses new copy
- [ ] Docker build succeeds, container boots, migrations run

---

## Notes / Open Questions

- Tailwind via CDN is fine for dev; if you want a proper build pipeline, we can add `django-tailwind` or a Node build step later.
- PDF styling will be minimal to start (clean header, booking details, footer). Can iterate on design after the pipe works end-to-end.
- Resend requires a verified sender domain in prod. Stubbing `RESEND_API_KEY` + `DEFAULT_FROM_EMAIL` in `.env.example`; swap to real values before prod deploy.
- Coolify persistent volume paths will be documented in the Dockerfile/README.

---

## Review Log

_Add notes here as each phase completes._


