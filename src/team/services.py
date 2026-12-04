from uuid import UUID

from sqlalchemy.exc import IntegrityError

from auth.models import UserInfoDTO
from team.models import TeamCreationDTO
from unitofwork import IUnitOfWork


class TeamService:
    def __init__(self, uow: IUnitOfWork):
        self._uow = uow

    async def create(self, user: UserInfoDTO, team: TeamCreationDTO) -> UUID:
        try:
            async with self._uow:
                new_team = await self._uow.teams.add(
                    creator_id=user.id, **team.model_dump()
                )
                await self._uow.commit()
        except IntegrityError:
            raise ValueError("Team cannot be created")
        return new_team.id
