from uuid import uuid4

import pytest

from linkurator_core.application.subscriptions.set_subscription_discontinued_handler import (
    SetSubscriptionDiscontinuedHandler,
)
from linkurator_core.domain.common.exceptions import SubscriptionNotFoundError, UserIsNotAdminError
from linkurator_core.domain.common.mock_factory import mock_sub, mock_user
from linkurator_core.infrastructure.in_memory.subscription_repository import InMemorySubscriptionRepository
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


@pytest.mark.asyncio()
@pytest.mark.parametrize("is_discontinued", [True, False])
async def test_admin_changes_the_discontinued_mark_of_a_subscription(is_discontinued: bool) -> None:
    admin = mock_user(is_admin=True)
    user_repository = InMemoryUserRepository()
    await user_repository.add(admin)
    subscription = mock_sub(is_discontinued=not is_discontinued)
    subscription_repository = InMemorySubscriptionRepository()
    await subscription_repository.add(subscription)
    handler = SetSubscriptionDiscontinuedHandler(user_repository, subscription_repository)

    await handler.handle(admin_id=admin.uuid, subscription_id=subscription.uuid, is_discontinued=is_discontinued)

    updated_subscription = await subscription_repository.get(subscription.uuid)
    assert updated_subscription is not None
    assert updated_subscription.is_discontinued == is_discontinued


@pytest.mark.asyncio()
async def test_non_admin_cannot_mark_a_subscription_as_discontinued() -> None:
    user = mock_user(is_admin=False)
    user_repository = InMemoryUserRepository()
    await user_repository.add(user)
    subscription = mock_sub()
    subscription_repository = InMemorySubscriptionRepository()
    await subscription_repository.add(subscription)
    handler = SetSubscriptionDiscontinuedHandler(user_repository, subscription_repository)

    with pytest.raises(UserIsNotAdminError):
        await handler.handle(admin_id=user.uuid, subscription_id=subscription.uuid, is_discontinued=True)

    unchanged_subscription = await subscription_repository.get(subscription.uuid)
    assert unchanged_subscription is not None
    assert not unchanged_subscription.is_discontinued


@pytest.mark.asyncio()
async def test_marking_an_unknown_subscription_as_discontinued_raises_not_found() -> None:
    admin = mock_user(is_admin=True)
    user_repository = InMemoryUserRepository()
    await user_repository.add(admin)
    handler = SetSubscriptionDiscontinuedHandler(user_repository, InMemorySubscriptionRepository())

    with pytest.raises(SubscriptionNotFoundError):
        await handler.handle(admin_id=admin.uuid, subscription_id=uuid4(), is_discontinued=True)
