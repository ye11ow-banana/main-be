from repository import SQLAlchemyRepository
from team import orm


class TeamRepository(SQLAlchemyRepository):
    model = orm.Team
