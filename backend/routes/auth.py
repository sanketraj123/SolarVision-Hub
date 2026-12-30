from fastapi import APIRouter, Depends

from models.schemas import LoginRequest, ProfileUpdateRequest, RegisterRequest
from routes.deps import extract_bearer_token, get_current_user
from services.auth_service import (
    login_user,
    logout_token,
    register_user,
    update_user_profile,
)


router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/register")
def register(payload: RegisterRequest) -> dict:
    return register_user(payload.name, payload.email, payload.password)


@router.post("/auth/login")
def login(payload: LoginRequest) -> dict:
    return login_user(payload.email, payload.password)


@router.post("/auth/logout")
def logout(token: str = Depends(extract_bearer_token)) -> dict[str, str]:
    logout_token(token)
    return {"message": "Logged out"}


@router.get("/profile")
def read_profile(current_user: dict = Depends(get_current_user)) -> dict:
    return current_user


@router.put("/profile")
def save_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    return update_user_profile(
        user_id=current_user["id"],
        name=payload.name,
        currency_unit=payload.currency_unit,
        area_unit=payload.area_unit,
        energy_unit=payload.energy_unit,
    )
