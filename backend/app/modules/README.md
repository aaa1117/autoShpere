# Modules

Each business area is a self-contained module. Typical layout:

```
modules/<name>/
  models.py   SQLAlchemy tables (import Base from app.shared.models)
  schemas.py  Pydantic request/response models (input validation lives here)
  service.py  Business logic — the only place that touches this module's tables
  router.py   HTTP endpoints; thin, calls the service
```

Rules:
- Other modules call `service.py` functions, never this module's tables directly.
- Every query on user data is scoped by the owner (see PROJECT_PLAN.md D6).
- New models must be imported in `app/models.py` so Alembic can see them.
