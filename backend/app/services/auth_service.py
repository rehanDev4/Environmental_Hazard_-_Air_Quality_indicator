from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole


def register_user(db: Session, email: str, password: str, full_name: str) -> User:
    existing = db.scalar(select(User).where(User.email == email.lower()))
    if existing:
        raise ValueError("Email already registered")
    user = User(
        email=email.lower(),
        hashed_password=hash_password(password),
        full_name=full_name,
        role=UserRole.USER,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if not user or not verify_password(password, user.hashed_password):
        return None
    if not user.is_active:
        return None
    return user


def token_for(user: User) -> str:
    return create_access_token(user.id, extra={"role": user.role.value})


def user_public(user: User) -> dict:
    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.value,
        "preferred_aqi_standard": user.preferred_aqi_standard,
        "sensitivity_preferences": user.sensitivity_preferences or {},
        "is_active": user.is_active,
    }
