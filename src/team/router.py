from dependency_injector.wiring import inject
from fastapi import APIRouter, HTTPException, status

from config.dependencies import ActiveUserDep, TeamServiceDep
from models import ObjectCreationDTO, ResponseDTO
from team.models import TeamCreationDTO

router = APIRouter(prefix="/teams", tags=["Team"])


@router.post("", status_code=status.HTTP_201_CREATED)
@inject
async def create_team(
    user: ActiveUserDep,
    team: TeamCreationDTO,
    team_service: TeamServiceDep,
) -> ResponseDTO[ObjectCreationDTO]:
    try:
        team_id = await team_service.create(user, team)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return ResponseDTO[ObjectCreationDTO](data=ObjectCreationDTO(id=team_id))
