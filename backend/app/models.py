"""Import every module's models here so Alembic autogenerate can discover them."""

from app.shared.models import Base

__all__ = ["Base"]
