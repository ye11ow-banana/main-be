from fastapi import status
from sqlalchemy import func, select

from team.orm import Team


class TestCreateTeam:
    URL = "/teams"

    async def test_create_team_success(
        self, client, authenticated_user, calorie_app, db
    ):
        response = await client.post(
            self.URL,
            json={
                "name": "Test name",
                "app_id": str(calorie_app.id),
            },
        )

        assert response.status_code == status.HTTP_201_CREATED

        async with db() as session:
            result = await session.execute(select(Team))
            team = result.scalar_one()

        assert team.name == "Test name"
        assert team.app_id == calorie_app.id
        assert response.json() == {"data": {"id": str(team.id)}}

    async def test_create_team_fail(self, client, authenticated_user, calorie_app, db):
        response = await client.post(self.URL, json={})
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
        async with db() as session:
            result = await session.execute(select(func.count()).select_from(Team))
            assert result.scalar() == 0
