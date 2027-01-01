from copy import copy
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock
from uuid import UUID

import pytest

from linkurator_core.application.subscriptions.refresh_subscription_handler import (
    MIN_REFRESH_INTERVAL_IN_SECONDS,
    RefreshSubscriptionHandler,
)
from linkurator_core.domain.common.event import SubscriptionItemsBecameOutdatedEvent
from linkurator_core.domain.common.event_bus_service import EventBusService
from linkurator_core.domain.common.exceptions import (
    SubscriptionAlreadyUpdatedError,
    SubscriptionNotFoundError,
    UserIsNotAdminError,
)
from linkurator_core.domain.common.mock_factory import mock_sub, mock_user
from linkurator_core.domain.subscriptions.subscription_service import SubscriptionService
from linkurator_core.domain.users.user import User
from linkurator_core.infrastructure.in_memory.subscription_repository import InMemorySubscriptionRepository
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


async def _user_repository_with(user: User) -> InMemoryUserRepository:
    user_repository = InMemoryUserRepository()
    await user_repository.add(user)
    return user_repository


@pytest.mark.asyncio()
async def test_refresh_an_outdated_subscription() -> None:
    now = datetime.now(tz=timezone.utc)
    sub = mock_sub()
    sub.updated_at = now - timedelta(seconds=MIN_REFRESH_INTERVAL_IN_SECONDS + 1)
    sub.scanned_at = now - timedelta(seconds=MIN_REFRESH_INTERVAL_IN_SECONDS + 1)

    new_sub = copy(sub)
    new_sub.name = "New Name"

    subscription_repository = InMemorySubscriptionRepository()

    await subscription_repository.add(sub)

    subscription_service = AsyncMock(spec=SubscriptionService)
    subscription_service.get_subscription.return_value = copy(new_sub)

    event_bus = AsyncMock(EventBusService)

    admin = mock_user(is_admin=True)
    user_repository = await _user_repository_with(admin)

    handler = RefreshSubscriptionHandler(
        user_repository=user_repository,
        subscription_repository=subscription_repository,
        subscription_service=subscription_service,
        event_bus=event_bus,
        datetime_now=lambda: now,
    )

    await handler.handle(admin_id=admin.uuid, subscription_id=sub.uuid)

    updated_sub = await subscription_repository.get(sub.uuid)
    assert updated_sub is not None
    assert updated_sub.updated_at == now
    assert updated_sub.name == new_sub.name

    assert len(event_bus.publish.mock_calls) == 1
    assert isinstance(event_bus.publish.mock_calls[0][1][0], SubscriptionItemsBecameOutdatedEvent)


@pytest.mark.asyncio()
async def test_an_already_updated_subscription_returns_error() -> None:
    now = datetime.now(tz=timezone.utc)
    sub = mock_sub()
    sub.updated_at = now

    subscription_repository = InMemorySubscriptionRepository()
    await subscription_repository.add(sub)

    subscription_service = AsyncMock(spec=SubscriptionService)
    event_bus = AsyncMock(spec=EventBusService)

    admin = mock_user(is_admin=True)
    user_repository = await _user_repository_with(admin)

    handler = RefreshSubscriptionHandler(
        user_repository=user_repository,
        subscription_repository=subscription_repository,
        subscription_service=subscription_service,
        event_bus=event_bus,
        datetime_now=lambda: now,
    )

    with pytest.raises(SubscriptionAlreadyUpdatedError) as exc:
        await handler.handle(admin_id=admin.uuid, subscription_id=sub.uuid)
    assert "3600 seconds" in str(exc)


@pytest.mark.asyncio()
async def test_subscription_not_found() -> None:
    subscription_repository = InMemorySubscriptionRepository()
    subscription_service = AsyncMock(spec=SubscriptionService)
    event_bus = AsyncMock(spec=EventBusService)

    admin = mock_user(is_admin=True)
    user_repository = await _user_repository_with(admin)

    handler = RefreshSubscriptionHandler(
        user_repository=user_repository,
        subscription_repository=subscription_repository,
        subscription_service=subscription_service,
        event_bus=event_bus,
        datetime_now=lambda: datetime.now(tz=timezone.utc),
    )

    with pytest.raises(SubscriptionNotFoundError):
        await handler.handle(admin_id=admin.uuid, subscription_id=UUID("60864001-882d-4ca3-b529-5710d86eccd8"))


@pytest.mark.asyncio()
async def test_subscription_scanned_recently_does_not_publish_event() -> None:
    now = datetime.now(tz=timezone.utc)
    sub = mock_sub()
    sub.updated_at = now - timedelta(seconds=MIN_REFRESH_INTERVAL_IN_SECONDS + 1)
    sub.scanned_at = now - timedelta(seconds=MIN_REFRESH_INTERVAL_IN_SECONDS - 1)

    subscription_repository = InMemorySubscriptionRepository()
    await subscription_repository.add(sub)

    subscription_service = AsyncMock(spec=SubscriptionService)
    event_bus = AsyncMock(spec=EventBusService)

    admin = mock_user(is_admin=True)
    user_repository = await _user_repository_with(admin)

    handler = RefreshSubscriptionHandler(
        user_repository=user_repository,
        subscription_repository=subscription_repository,
        subscription_service=subscription_service,
        event_bus=event_bus,
        datetime_now=lambda: now,
    )

    await handler.handle(admin_id=admin.uuid, subscription_id=sub.uuid)

    assert len(event_bus.publish.mock_calls) == 0


@pytest.mark.asyncio()
async def test_non_admin_cannot_refresh_a_subscription() -> None:
    now = datetime.now(tz=timezone.utc)
    sub = mock_sub()
    sub.updated_at = now - timedelta(seconds=MIN_REFRESH_INTERVAL_IN_SECONDS + 1)
    sub.scanned_at = now - timedelta(seconds=MIN_REFRESH_INTERVAL_IN_SECONDS + 1)

    subscription_repository = InMemorySubscriptionRepository()
    await subscription_repository.add(sub)

    subscription_service = AsyncMock(spec=SubscriptionService)
    event_bus = AsyncMock(spec=EventBusService)

    user = mock_user(is_admin=False)
    user_repository = await _user_repository_with(user)

    handler = RefreshSubscriptionHandler(
        user_repository=user_repository,
        subscription_repository=subscription_repository,
        subscription_service=subscription_service,
        event_bus=event_bus,
        datetime_now=lambda: now,
    )

    with pytest.raises(UserIsNotAdminError):
        await handler.handle(admin_id=user.uuid, subscription_id=sub.uuid)

    event_bus.publish.assert_not_called()
    subscription_service.get_subscription.assert_not_called()
