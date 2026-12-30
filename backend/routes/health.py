from fastapi import APIRouter, HTTPException, status

from database.db import check_db_health


router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    if not check_db_health():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    return {"status": "ok", "database": "connected"}
