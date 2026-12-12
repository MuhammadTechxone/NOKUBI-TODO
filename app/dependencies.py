from typing import Optional

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User


class NotAuthenticatedException(Exception):
    """Raised when a route requires authentication and the user is not signed in."""


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    """Return the currently signed-in user, or None if not authenticated."""
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        request.session.clear()
        return None
    return user


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Require an authenticated user; otherwise raise NotAuthenticatedException."""
    user = get_optional_user(request=request, db=db)
    if user is None:
        raise NotAuthenticatedException()
    return user
