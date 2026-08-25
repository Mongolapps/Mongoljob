# ServiGo v3 / Signal Bot migration branch

The existing ServiGo code remains in this repository. The
`feature/signal-bot-v1` branch adds a separate PRO SIGNALS VIP runtime and points
Railway at `signal_service.py`. See [SIGNAL_BOT.md](SIGNAL_BOT.md) for the new
referral, VIP approval, three-signals-per-day and proof-screenshot workflow.

The ServiGo documentation below describes the preserved legacy application.

Telegram job matching bot for job seekers and employers.

## Features
- Separate seeker/employer menus
- Short registration questions
- Job browsing and favorites
- Two-sided match approval and private Telegram notifications
- VIP/Premium plans and expiry display
- Employer and seeker dashboards
- Admin approval flow
- Channel deep links
- Railway deployment files

## Local run
1. Copy `.env.example` to `.env` and fill values.
2. `pip install -r requirements.txt`
3. `python bot.py`

## Railway
- Add environment variables from `.env.example`.
- Add a persistent Volume mounted at `/data`.
- Set `DATABASE_PATH=/data/servigo.db`.
- Start command is already defined as `python service.py`, which runs the bot
  and mobile API together.
- Do not run a second polling instance with the same `BOT_TOKEN`; Telegram permits only one active poller.
- Existing v3 SQLite volumes are migrated automatically when new optional columns are introduced.
- Follow the full production checklist in `DEPLOY.md`.

## Tests

```bash
python -m unittest discover -s tests -v
```

Do not commit `.env` or database files.
# ServiGo mobile API

The Telegram bot and mobile API share the existing SQLite database.

Run the API locally:

```bash
pip install -r requirements.txt
uvicorn api:app --host 0.0.0.0 --port 8000
```

API documentation is available at `/docs`. The first mobile endpoints are:

- `GET /health`
- `GET /api/v1/jobs`
- `GET /api/v1/jobs/{job_id}`
- `GET /api/v1/job-categories`

The jobs endpoint supports `job_type`, `category`, `search`, `limit`, and
`offset` query parameters.

## Flutter app

The first Flutter client is in `mobile/`. It includes the job feed, full-time and
part-time filters, pull-to-refresh, error/empty states, job details, role switching,
validated seeker/business profile forms, and a Match preview with score, reasons,
and two-sided status tracking.

Business profiles now include category and description fields. Existing SQLite
databases receive both fields through the startup migration without data loss.
The employer flow also includes a validated job form and an on-device preview.
Publishing requires authentication and an admin-approved company.
Role-aware activity dashboards provide prepared states for saved jobs, pending
matches, active listings, approvals, and interested applicants.

```bash
cd mobile
bash tool/prepare_android.sh
flutter pub get
flutter run --dart-define=SERVIGO_API_URL=http://10.0.2.2:8000
```

Production builds must use the active HTTPS Railway domain. The CI workflows
read it from the GitHub Actions variable `SERVIGO_API_URL`; no retired domain is
embedded in the source code.
