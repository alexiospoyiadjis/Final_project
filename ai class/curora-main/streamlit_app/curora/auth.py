"""Email + password auth backed by the local SQLite store.

Equivalent to AuthViewModel.swift — sign up, sign in, sign out — but the
session lives in Streamlit's session_state instead of Firebase.
"""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime

from . import db, seed
from .models import AppUser


def _hash(password: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}::{password}".encode()).hexdigest()


def _make_password_record(password: str) -> str:
    salt = secrets.token_hex(8)
    return f"{salt}${_hash(password, salt)}"


def _verify(password: str, record: str) -> bool:
    try:
        salt, digest = record.split("$", 1)
    except ValueError:
        return False
    return secrets.compare_digest(digest, _hash(password, salt))


# ────────────────────────── Public API ──────────────────────────
def sign_up(email: str, password: str, name: str) -> AppUser:
    email = email.strip().lower()
    if not email or not password:
        raise ValueError("Email and password are required.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    if db.get_user_by_email(email):
        raise ValueError("An account already exists for that email.")

    user_id = secrets.token_hex(12)
    db.create_user(
        user_id=user_id,
        email=email,
        password_hash=_make_password_record(password),
        display_name=name.strip(),
    )
    # Seed sample places so the boards tab isn't empty for first-time users
    seed.seed_user(user_id)
    return AppUser(id=user_id, email=email, display_name=name.strip(), created_at=datetime.utcnow())


def sign_in(email: str, password: str) -> AppUser:
    email = email.strip().lower()
    row = db.get_user_by_email(email)
    if not row or not _verify(password, row["password"]):
        raise ValueError("Invalid email or password.")
    return AppUser(
        id=row["id"],
        email=row["email"],
        display_name=row["display_name"] or "",
        created_at=datetime.fromisoformat(row["created_at"]),
    )
