# 0001 — Modular monolith backend

- **Status:** Accepted (2026-12-02)

## Context
Small team, MVP, one product. Future: garages, dealerships, fleets.

## Decision
One FastAPI application and one PostgreSQL database, split into modules under
`backend/app/modules/` (auth, users, vehicles, odometer, maintenance, expenses,
reminders, trips). Each module owns its tables; other modules call its
`service.py`, never its tables. No microservices, no Kubernetes.

## Consequences
- One deploy, one database, simple local setup (`make up`).
- Module boundaries keep the code splittable later if a real need appears.
- Discipline needed: cross-module table access is a code-review blocker.
