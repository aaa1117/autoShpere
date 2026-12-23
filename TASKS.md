# AutoSphere — Task Checklist

Legend: `[ ]` todo · `[x]` done · `[~]` in progress · ⚠ needs product-owner decision

## Stage 0: Planning ✅
- [x] Create project directory `mcare`; inspect environment & tools
- [x] `PROJECT_PLAN.md`, `README.md`, `TASKS.md`; risks identified
- [x] Owner approved structure; Expo dev builds; manual-only without Google services

## Stage 1: Foundation ✅
- [x] Git repo, `.gitignore`, `.editorconfig`, Makefile
- [x] Backend: uv project, FastAPI app factory, `/health` + `/health/ready`
- [x] Backend: env-based settings (`.env.example`), no secrets in code
- [x] Backend: SQLAlchemy 2 async, base model (UUID pk, UTC timestamps), constraint naming
- [x] Backend: Alembic (async) + baseline migration; upgrade/downgrade test
- [x] Backend: JSON logging, request IDs, uniform error format (incl. 500s)
- [x] Backend: pytest, ruff, mypy (strict)
- [x] Infra: Docker Compose (Postgres 17 + backend, auto-migrate), test database
- [x] Mobile: Expo SDK 58 + TypeScript, Expo Router, dev client
- [x] Mobile: 5 tabs (Home · My Cars · Add · Service · Profile)
- [x] Mobile: design system (tokens, light/dark, AppText, Button, Card, TextField, StatusBadge, EmptyState, Screen)
- [x] Mobile: API client + backend connection check (Profile tab)
- [x] Mobile: local Kotlin module `drive-detect` with `getCapabilities()` + tracking-mode rule
- [x] Mobile: Jest + Testing Library, ESLint
- [x] CI (GitHub Actions): backend, mobile, Android debug build
- [x] ADRs 0001–0004, `docs/trip-detection.md`
- [ ] Generate typed API client from OpenAPI (deferred to Stage 2, when there are real endpoints)
- [ ] ⚠ Confirm Android package id `com.autosphere.app` (before first Play upload)

## Pre-spike verification (2026-12-02)
- [x] Full Android debug build of AutoSphere; `drive-detect` Kotlin compiles and is packaged in the APK
- [ ] ⚠ Install + launch on a real phone (blocked: no device connected)
- [ ] ⚠ Five tabs + backend connection on the phone (blocked: no device connected)
- [x] Secrets scan: real DB password in no committable file; no APK/.env/build output staged; 0 commits
- [ ] Before release: remove template permissions not needed (SYSTEM_ALERT_WINDOW, READ/WRITE_EXTERNAL_STORAGE)

## Emulator testing (2026-12-03): no phone available yet
- [x] Light AVD: API 34 `google_atd` x86_64, 2 GB RAM (`mobile/scripts/setup-emulator.sh`)
- [x] AutoSphere x86_64 build; smoke test 12/12 (`mobile/scripts/emulator_smoke.py`), incl. backend/DB down + recovery
- [x] 6 simulated GPS scenarios: 3 PASS / 3 FAIL; diagnostics D1 + D2. Report: `experiments/trip-logger/sim/REPORT-2026-12-03-emulator.md`
- [ ] ⚠ Owner review of report; approve fixes F1–F6 before any tracking-logic change
- [ ] F6 (mobile): friendly message for DB unavailable (503)
- [ ] F1–F5 (trip-logger): stationary detection, displacement-based timeout, start bridge (separate field), faster first fix, fix gps_spike scenario
- Emulator results are NOT evidence of real GPS accuracy, battery or detection reliability

## Spike: Trip detection on real phones (pending until a phone is available; before Stage 2)
- [x] Separate test app `experiments/trip-logger/` (own app id, no AutoSphere code shared)
- [x] Activity Recognition transitions, location foreground service, raw GPS saved live
- [x] Labels (my car / other car / taxi / bus-metro / no trip), odometer entry, battery, Bluetooth, OS-failure logging
- [x] Export zip + `analysis/analyze.py` (tested) computing the pass criteria
- [x] Builds; 5/5 distance-filter unit tests pass
- [ ] Install on first phone; check the setup screen shows all ✓; manual test trip
- [ ] Recruit 3+ phones (Samsung, Xiaomi/Oppo, Pixel/other; one on Android 14+)
- [ ] 1 week of driving with daily odometer readings; collect exports
- [ ] Run analysis; write go / adjust / drop decision in `docs/trip-detection.md`

## Stage 2 — Authentication & accounts
- [ ] `users` table (email unique, password_hash, name, locale, default currency AED)
- [ ] Argon2id hashing; password rules
- [ ] Register / login / refresh (rotating, hashed) / logout endpoints
- [ ] `GET/PATCH /me`, `DELETE /me` (account deletion — PDPL)
- [ ] Rate limiting on login/register
- [ ] Tests: hashing, token expiry, refresh reuse detection
- [ ] Mobile: sign-up, login, secure token storage, auto-refresh, logout

## Stage 3 — Vehicles
- [ ] `vehicles` table (owner_id, make, model, year, trim, plate number + emirate, VIN optional, fuel type, color, nickname, photo later)
- [ ] CRUD endpoints, owner scoping, soft delete
- [ ] Tests: cannot read/update/delete another user's vehicle
- [ ] Mobile: My Cars list (cards), add/edit vehicle form, delete with confirm

## Stage 4 — Dashboard & manual odometer
- [ ] `odometer_readings` table (source: initial/manual/service_record)
- [ ] Validation: no decrease vs earlier confirmed reading; explicit correction flow
- [ ] Endpoint: vehicle summary (last confirmed, estimated, due reminders)
- [ ] Mobile: Home dashboard with vehicle cards & quick actions (+ Mileage, + Expense, + Service)

## Stage 5 — Maintenance & repairs
- [ ] `maintenance_records` (vehicle, type, service_date, odometer_km, workshop, total cost, notes)
- [ ] `maintenance_items` (part/labour lines) and oil details (brand, spec e.g. API SP / ACEA, viscosity e.g. 5W-30, quantity L, filter replaced)
- [ ] Creating a record also logs an odometer reading (source=service_record)
- [ ] Tests + mobile forms

## Stage 6 — Expenses
- [ ] `expenses` (vehicle, category, amount minor units, currency, date, odometer optional, note)
- [ ] Categories: fuel, insurance, registration, Salik, parking, fines, wash, maintenance (linked), other
- [ ] Monthly totals endpoint; tests
- [ ] Mobile: quick add expense, list, monthly summary

## Stage 7 — Reminders
- [ ] `reminder_rules` (vehicle, type, interval_km, interval_days, last_done_km/date)
- [ ] Due-status calculation ("whichever comes first"), due-soon thresholds — heavily unit-tested
- [ ] Auto-reset when matching maintenance logged
- [ ] Dashboard due/overdue display; local notifications
- [ ] (Later) FCM push via scheduled backend job

## Stage 8 — Service history
- [ ] Timeline per vehicle (maintenance + odometer + expenses), filters
- [ ] Mobile: Service tab

## Stage 9 — Automatic trip detection
- [ ] Kotlin `drive-detect` module (Activity Recognition, foreground service type `location`)
- [ ] Permission onboarding (activity recognition, fine + background location, notifications, Bluetooth connect)
- [ ] GPS filtering & distance computation (unit tests on recorded traces)
- [ ] On-device pending-trip storage
- [ ] Battery/OEM guidance screen; "detection not working" health check

## Stage 10 — Trip confirmation & estimated mileage
- [ ] Confirm / assign to car / reject ("not my car") UI + notification actions
- [ ] Bluetooth device ↔ vehicle linking (hint only)
- [ ] `trips` table + sync of confirmed trip summaries
- [ ] Estimated odometer = last confirmed + confirmed trips since; shown distinctly
- [ ] Accuracy stat when a new confirmed reading arrives

## Before beta
- [ ] Privacy policy, consent screens, data export/deletion
- [ ] Google Play background-location declaration + demo video
- [ ] Production hosting, backups, monitoring, error tracking
- [ ] Internal testing track on Google Play
