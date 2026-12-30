import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import HTTPException, status

from config import LOCKOUT_SECONDS, MAX_LOGIN_ATTEMPTS, SESSION_TTL_HOURS
from database.db import get_db


EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PBKDF2_ITERATIONS = 200_000


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    return datetime.fromisoformat(value)


def normalize_email(email: str) -> str:
    cleaned = email.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a valid email address.",
        )
    return cleaned


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return hmac.compare_digest(candidate, expected)


def _serialize_user(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "currency_unit": row["currency_unit"],
        "area_unit": row["area_unit"],
        "energy_unit": row["energy_unit"],
        "created_at": row["created_at"],
    }


def _create_session(conn: Any, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = _utc_now()
    expires = now + timedelta(hours=SESSION_TTL_HOURS)
    conn.execute(
        """
        INSERT INTO sessions (token, user_id, created_at, expires_at)
        VALUES (?, ?, ?, ?)
        """,
        (token, user_id, _iso(now), _iso(expires)),
    )
    return token


def register_user(name: str, email: str, password: str) -> dict[str, Any]:
    clean_name = name.strip()
    if len(clean_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter your full name.",
        )
    clean_email = normalize_email(email)
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must contain at least 8 characters.",
        )

    now = _iso(_utc_now())
    pw_hash = hash_password(password)

    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?", (clean_email,)
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        user_id = conn.insert_returning_id(
            """
            INSERT INTO users (name, email, password_hash, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (clean_name, clean_email, pw_hash, now, now),
        )
        token = _create_session(conn, user_id)
        user_row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()

    return {"token": token, "user": _serialize_user(user_row)}


def login_user(email: str, password: str) -> dict[str, Any]:
    clean_email = normalize_email(email)
    now = _utc_now()

    with get_db() as conn:
        user_row = conn.execute(
            "SELECT * FROM users WHERE email = ?", (clean_email,)
        ).fetchone()
        if not user_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Account not found. Use Create Account first.",
            )

        locked_until = _parse_iso(user_row["locked_until"])
        if locked_until and locked_until > now:
            remaining_min = max(
                1, int((locked_until - now).total_seconds() // 60) + 1
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many failed attempts. Try again in {remaining_min} minute(s).",
            )

        if not verify_password(password, user_row["password_hash"]):
            attempts = int(user_row["failed_attempts"] or 0) + 1
            if attempts >= MAX_LOGIN_ATTEMPTS:
                lock_ts = _iso(now + timedelta(seconds=LOCKOUT_SECONDS))
                conn.execute(
                    """
                    UPDATE users
                    SET failed_attempts = ?, locked_until = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (attempts, lock_ts, _iso(now), user_row["id"]),
                )
                conn.commit()
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Account temporarily locked for 5 minutes.",
                )

            conn.execute(
                """
                UPDATE users
                SET failed_attempts = ?, updated_at = ?
                WHERE id = ?
                """,
                (attempts, _iso(now), user_row["id"]),
            )
            conn.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Incorrect password. Attempt {attempts} of {MAX_LOGIN_ATTEMPTS}.",
            )

        conn.execute(
            """
            UPDATE users
            SET failed_attempts = 0, locked_until = NULL, updated_at = ?
            WHERE id = ?
            """,
            (_iso(now), user_row["id"]),
        )
        token = _create_session(conn, user_row["id"])
        refreshed = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_row["id"],)
        ).fetchone()

    return {"token": token, "user": _serialize_user(refreshed)}


def logout_token(token: str) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


def get_user_by_token(token: str) -> dict[str, Any]:
    now = _utc_now()
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT u.*, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()

        if not row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required.",
            )

        expires_at = _parse_iso(row["expires_at"])
        if expires_at and expires_at <= now:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired. Please login again.",
            )

        return _serialize_user(row)


def update_user_profile(
    user_id: int,
    name: str,
    currency_unit: str,
    area_unit: str,
    energy_unit: str,
) -> dict[str, Any]:
    clean_name = name.strip()
    if len(clean_name) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Display name must contain at least 2 characters.",
        )

    now = _iso(_utc_now())
    with get_db() as conn:
        conn.execute(
            """
            UPDATE users
            SET name = ?, currency_unit = ?, area_unit = ?, energy_unit = ?, updated_at = ?
            WHERE id = ?
            """,
            (clean_name, currency_unit, area_unit, energy_unit, now, user_id),
        )
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()

    return _serialize_user(row)
