# AutoSphere

A vehicle management app for car owners, starting in the UAE on Android.
It tracks vehicles, mileage (manual readings plus estimates from trips),
maintenance, expenses and reminders.

> **Status:** Stage 1 (foundation) is done. Next is the trip-detection spike on real
> phones. See [`PROJECT_PLAN.md`](PROJECT_PLAN.md), [`TASKS.md`](TASKS.md) and
> [`docs/`](docs/).

## Repository layout

| Path | What |
|------|------|
| `backend/` | FastAPI API (modular monolith), SQLAlchemy 2 (async), Alembic, pytest |
| `mobile/` | Expo SDK 58 + React Native + TypeScript, Expo Router |
| `mobile/modules/drive-detect/` | Local Kotlin module for driving detection (autolinked) |
| `infra/` | Docker Compose (PostgreSQL 17 + backend), Dockerfile, `.env.example` |
| `docs/` | Architecture decisions (`adr/`), trip-detection design and spike |
| `.github/workflows/ci.yml` | CI: backend checks, mobile checks, Android debug build |
| `Makefile` | Shortcuts. Run `make help` |

## Prerequisites

| Tool | Version | Needed for |
|------|---------|------------|
| Docker + Compose v2 | 24+ | database + backend |
| uv | 0.8+ | backend dependencies and tests on your machine |
| Node.js | 22 LTS | mobile app |
| JDK | 17 (21 usually works) | building the Android app |
| Android SDK (platform-tools, platform 36) | latest | building and installing the Android app |
| Android phone with USB debugging | Android 10+ | running the app; GPS testing |

## Quick start

```bash
make setup        # creates infra/.env (change the password!) and installs dependencies
make up           # starts PostgreSQL + backend; migrations run automatically
```

- API health: http://localhost:8000/health, with the database check at `/health/ready`
- Interactive API docs: http://localhost:8000/docs (disabled in production)
- PostgreSQL from your machine: `localhost:5433` (5433, not 5432, so it doesn't clash
  with a locally installed PostgreSQL)

Other commands:

```bash
make logs         # follow backend logs (JSON, one line per request, with request ID)
make migrate      # apply database migrations
make backend-test # backend tests inside Docker (including database + migration tests)
make check        # everything CI runs, except the Android build
make down         # stop (data is kept in a Docker volume)
```

### Backend without Docker

```bash
cd backend
cp .env.example .env       # set the same password as infra/.env
uv sync
uv run uvicorn --factory app.main:create_app --reload
uv run pytest              # DB tests are skipped unless TEST_DATABASE_URL is set
```

### Mobile app

The app uses a **development build** (not Expo Go), because it contains our own Kotlin code.

```bash
cd mobile
cp .env.example .env.local    # set EXPO_PUBLIC_API_URL (see below)
npm run android               # first time: builds the native app and installs it (takes several minutes)
npm start                     # afterwards: start the JS dev server; the app reloads on save
```

`EXPO_PUBLIC_API_URL`:
- Android emulator: `http://10.0.2.2:8000`
- Real phone on the same Wi-Fi: `http://<your computer's LAN IP>:8000`

Check that it works: open the **Profile** tab. "Server connection" should show **CONNECTED**,
and "Mileage tracking on this phone" shows what the Kotlin module detected (Android
version, Google Play Services, automatic vs manual-only).

Other mobile commands: `npm run typecheck`, `npm run lint`, `npm test`.

### Android tooling (Linux)

```bash
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64     # or a JDK 17
export ANDROID_HOME="$HOME/Android/Sdk"
export PATH="$PATH:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin"
sdkmanager --licenses
sdkmanager "platform-tools" "platforms;android-36"
adb devices                                               # your phone should be listed
```

## Conventions

- Distances are in **kilometres**. Money is stored as **integer minor units** with a
  currency code (AED by default). Timestamps are stored in **UTC**.
- **Estimated** mileage is always shown with "≈" and is never mixed with confirmed
  odometer readings.
- Configuration comes from environment variables only. `.env` files are never committed.
- Every database change goes through an Alembic migration.
- Every API error has the shape `{"error": {"code", "message", "request_id", "details?"}}`.
- Users can only access their own data, and tests cover this for every module.
- `mobile/android/` is generated (`npx expo prebuild`). Never edit it by hand.
