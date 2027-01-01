from uuid import UUID

from linkurator_core.domain.common.exceptions import SubscriptionNotFoundError
from linkurator_core.domain.subscriptions.subscription_repository import SubscriptionRepository
from linkurator_core.domain.users.user_repository import UserRepository


class SetSubscriptionDiscontinuedHandler:
    def __init__(self, user_repository: UserRepository, subscription_repository: SubscriptionRepository) -> None:
        self.user_repository = user_repository
        self.subscription_repository = subscription_repository

    async def handle(self, admin_id: UUID, subscription_id: UUID, is_discontinued: bool) -> None:
        await self.user_repository.ensure_admin(admin_id)

        subscription = await self.subscription_repository.get(subscription_id)
        if subscription is None:
            raise SubscriptionNotFoundError(subscription_id)

        await self.subscription_repository.set_discontinued(subscription_id, is_discontinued)
