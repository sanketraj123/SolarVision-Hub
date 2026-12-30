from fastapi import APIRouter, Depends, status

from models.schemas import ProjectCreateRequest
from routes.deps import get_current_user
from services.project_service import create_project, list_projects_with_summary


router = APIRouter(prefix="/api", tags=["projects"])


@router.get("/projects")
def get_projects(current_user: dict = Depends(get_current_user)) -> dict:
    return list_projects_with_summary(current_user["id"])


@router.post("/projects", status_code=status.HTTP_201_CREATED)
def save_project(
    payload: ProjectCreateRequest,
    current_user: dict = Depends(get_current_user),
) -> dict:
    return create_project(current_user["id"], payload)
