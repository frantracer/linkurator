from uuid import UUID

from linkurator_core.domain.users.user import User
from linkurator_core.domain.users.user_repository import UserRepository


class GetAdminsHandler:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    async def handle(self, admin_id: UUID) -> list[User]:
        await self.user_repository.ensure_admin(admin_id)
        return await self.user_repository.find_admins()
