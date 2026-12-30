from fastapi import Header, HTTPException, status

from services.auth_service import get_user_by_token


def extract_bearer_token(authorization: str | None = Header(default=None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    return token


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    token = extract_bearer_token(authorization)
    return get_user_by_token(token)
