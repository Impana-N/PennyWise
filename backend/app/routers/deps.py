"""Shared router dependencies."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User


def current_user(db: Session = Depends(get_db)) -> User:
    """Single-profile demo session: the seeded Pennywise user."""
    user = db.scalars(select(User).order_by(User.id).limit(1)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Pennywise profile is still initialising. Try again shortly.",
        )
    return user
