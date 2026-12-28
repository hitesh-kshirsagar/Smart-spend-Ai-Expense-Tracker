"""Authentication & user profile service using bcrypt password hashing."""

import secrets
import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import User
from utils.sample_data import seed_sample_data_for_user
from utils.validators import is_valid_email, validate_password


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def to_user_dict(user: User) -> dict:
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "currency": user.currency,
        "theme": user.theme,
    }


def register_user(
    db: Session,
    name: str,
    email: str,
    password: str,
    currency: str = "INR",
    load_sample: bool = True,
) -> tuple[dict | None, str]:
    clean_name = name.strip()
    clean_email = email.strip().lower()

    if len(clean_name) < 2:
        return None, "Name must be at least 2 characters."
    if not is_valid_email(clean_email):
        return None, "Please enter a valid email address."
    ok, err = validate_password(password)
    if not ok:
        return None, err

    existing = db.scalar(select(User).where(User.email == clean_email))
    if existing:
        return None, "An account with this email already exists."

    user = User(
        name=clean_name,
        email=clean_email,
        password_hash=hash_password(password),
        currency=currency,
        theme="dark",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    if load_sample:
        seed_sample_data_for_user(db, user.id)

    return to_user_dict(user), ""


def authenticate_user(db: Session, email: str, password: str) -> tuple[dict | None, str]:
    clean_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == clean_email))
    if not user or not verify_password(password, user.password_hash):
        return None, "Invalid email or password."
    return to_user_dict(user), ""


def create_demo_user(db: Session) -> dict:
    """Create an isolated demo workspace with a random unguessable password."""
    short_id = secrets.token_hex(4)
    demo_email = f"demo-{short_id}@smartspend.local"
    random_password = secrets.token_urlsafe(24)
    user = User(
        name="Demo User",
        email=demo_email,
        password_hash=hash_password(random_password),
        currency="INR",
        theme="dark",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    seed_sample_data_for_user(db, user.id)
    return to_user_dict(user)


def update_profile(
    db: Session, user_id: int, name: str, email: str, currency: str, theme: str
) -> tuple[dict | None, str]:
    user = db.get(User, user_id)
    if not user:
        return None, "User not found."
    clean_email = email.strip().lower()
    if not is_valid_email(clean_email):
        return None, "Please enter a valid email address."
    if clean_email != user.email:
        conflict = db.scalar(select(User).where(User.email == clean_email, User.id != user_id))
        if conflict:
            return None, "That email address is already in use."

    user.name = name.strip()
    user.email = clean_email
    user.currency = currency
    user.theme = theme
    db.commit()
    db.refresh(user)
    return to_user_dict(user), ""


def change_password(
    db: Session, user_id: int, current_password: str, new_password: str
) -> tuple[bool, str]:
    user = db.get(User, user_id)
    if not user or not verify_password(current_password, user.password_hash):
        return False, "Current password is incorrect."
    ok, err = validate_password(new_password)
    if not ok:
        return False, err
    user.password_hash = hash_password(new_password)
    db.commit()
    return True, ""
