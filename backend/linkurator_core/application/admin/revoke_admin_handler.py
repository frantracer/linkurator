from uuid import UUID

from linkurator_core.domain.common.exceptions import LastAdminError, UserNotFoundError
from linkurator_core.domain.users.user_repository import UserRepository


class RevokeAdminHandler:
    def __init__(self, user_repository: UserRepository) -> None:
        self.user_repository = user_repository

    async def handle(self, admin_id: UUID, user_id: UUID) -> None:
        await self.user_repository.ensure_admin(admin_id)

        user = await self.user_repository.get(user_id)
        if user is None:
            raise UserNotFoundError(user_id)

        if not user.is_admin:
            return

        admins = await self.user_repository.find_admins()
        if len(admins) <= 1:
            raise LastAdminError()

        user.is_admin = False
        await self.user_repository.update(user)
