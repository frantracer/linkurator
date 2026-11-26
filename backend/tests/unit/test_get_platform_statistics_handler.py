from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from linkurator_core.application.statistics.get_platform_statistics import GetPlatformStatisticsHandler
from linkurator_core.domain.common.exceptions import UserIsNotAdminError
from linkurator_core.domain.common.mock_factory import mock_item, mock_sub, mock_user
from linkurator_core.domain.subscriptions.subscription_service import SubscriptionService
from linkurator_core.infrastructure.in_memory.item_repository import InMemoryItemRepository
from linkurator_core.infrastructure.in_memory.subscription_repository import InMemorySubscriptionRepository
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


def mock_subscription_service(provider_name: str) -> SubscriptionService:
    service = MagicMock(spec=SubscriptionService)
    service.provider_name.return_value = provider_name
    return service


@pytest.mark.asyncio()
async def test_get_platform_statistics_handler() -> None:
    # Given
    now = datetime.now(timezone.utc)
    user_repository = InMemoryUserRepository()
    user1 = mock_user()
    user1.last_login_at = now - timedelta(hours=23)
    user2 = mock_user()
    user2.last_login_at = now - timedelta(hours=24)
    await user_repository.add(user1)
    await user_repository.add(user2)

    subscription_repository = InMemorySubscriptionRepository()
    subscription1 = mock_sub(provider="youtube")
    subscription2 = mock_sub(provider="spotify")
    subscription3 = mock_sub(provider="youtube")
    await subscription_repository.add(subscription1)
    await subscription_repository.add(subscription2)
    await subscription_repository.add(subscription3)

    item_repository = InMemoryItemRepository()
    item1 = mock_item(provider="youtube")
    item2 = mock_item(provider="spotify")
    item3 = mock_item(provider="youtube")
    item4 = mock_item(provider="spotify")
    item5 = mock_item(provider="youtube")
    await item_repository.upsert_items([item1, item2, item3, item4, item5])

    subscription_services = [
        mock_subscription_service("youtube"),
        mock_subscription_service("spotify"),
    ]

    handler = GetPlatformStatisticsHandler(
        user_repository, subscription_repository, item_repository, subscription_services,
    )

    # When
    statistics = await handler.handle(admin_id=None)

    # Then
    assert statistics.users.registered == 2
    assert statistics.users.active == 1
    assert statistics.subscriptions.total == 3
    assert statistics.subscriptions.per_provider["youtube"] == 2
    assert statistics.subscriptions.per_provider["spotify"] == 1
    assert statistics.items.total == 5
    assert statistics.items.per_provider["youtube"] == 3
    assert statistics.items.per_provider["spotify"] == 2


def handler_with_users(user_repository: InMemoryUserRepository) -> GetPlatformStatisticsHandler:
    return GetPlatformStatisticsHandler(
        user_repository, InMemorySubscriptionRepository(), InMemoryItemRepository(), [],
    )


@pytest.mark.asyncio()
async def test_admin_gets_the_platform_statistics() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    await user_repository.add(admin)
    handler = handler_with_users(user_repository)

    statistics = await handler.handle(admin_id=admin.uuid)

    assert statistics.users.registered == 1


@pytest.mark.asyncio()
async def test_non_admin_cannot_get_the_platform_statistics() -> None:
    user_repository = InMemoryUserRepository()
    user = mock_user(is_admin=False)
    await user_repository.add(user)
    handler = handler_with_users(user_repository)

    with pytest.raises(UserIsNotAdminError):
        await handler.handle(admin_id=user.uuid)
