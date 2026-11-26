from uuid import UUID

from linkurator_core.domain.users.user import User
from linkurator_core.domain.users.user_repository import UserRepository

MAX_SEARCH_RESULTS = 20


class SearchUsersHandler:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    async def handle(self, admin_id: UUID, username_part: str) -> list[User]:
        await self.user_repository.ensure_admin(admin_id)
        return await self.user_repository.search_by_username(username_part, limit=MAX_SEARCH_RESULTS)
