from uuid import UUID

from pydantic import BaseModel, Field


class TeamCreationDTO(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    app_id: UUID
