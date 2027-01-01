import asyncio
import uuid
from copy import copy
from datetime import datetime, timedelta, timezone
from typing import List
from unittest.mock import AsyncMock, MagicMock, call

import pytest

from linkurator_core.application.subscriptions.update_subscription_items_handler import UpdateSubscriptionItemsHandler
from linkurator_core.domain.common.exceptions import InvalidYoutubeRssFeedError
from linkurator_core.domain.common.mock_factory import mock_sub
from linkurator_core.domain.common.utils import parse_url
from linkurator_core.domain.items.item import Item
from linkurator_core.domain.items.item_embedding_queue_repository import ItemEmbeddingQueueRepository
from linkurator_core.domain.items.item_repository import ItemFilterCriteria, ItemRepository
from linkurator_core.domain.subscriptions.subscription_repository import SubscriptionRepository
from linkurator_core.domain.subscriptions.subscription_service import SubscriptionService
from linkurator_core.infrastructure.asyncio_impl.utils import run_parallel, run_sequence


@pytest.mark.asyncio()
async def test_update_subscriptions_items_with_an_item_that_is_not_registered() -> None:
    sub1 = mock_sub()

    item1 = Item.new(
        uuid=uuid.UUID("64ad0bbb-27d5-4b45-bc9b-d3a09c1d8df2"),
        name="item1",
        description="",
        provider="youtube",
        url=parse_url("http://url.com"),
        thumbnail=parse_url("http://thumbnail.com"),
        subscription_uuid=sub1.uuid,
        published_at=datetime.fromtimestamp(0, tz=timezone.utc))

    subscription_service = AsyncMock(spec=SubscriptionService)
    subscription_service.get_subscription_items.return_value = [item1]

    subscription_repository = MagicMock(spec=SubscriptionRepository)
    subscription_repository.get.return_value = copy(sub1)

    item_repository = MagicMock(spec=ItemRepository)
    item_embedding_queue_repository = AsyncMock(spec=ItemEmbeddingQueueRepository)
    item_repository.find_items.return_value = []

    handler = UpdateSubscriptionItemsHandler(subscription_service=subscription_service,
                                             subscription_repository=subscription_repository,
                                             item_repository=item_repository,
                                             item_embedding_queue_repository=item_embedding_queue_repository)

    await handler.handle(sub1.uuid)

    assert subscription_service.get_subscription_items.call_count == 1
    assert subscription_service.get_subscription_items.call_args == call(sub_id=sub1.uuid,
                                                                         from_date=sub1.last_published_at)
    assert subscription_repository.get.call_count == 1
    assert subscription_repository.get.call_args == call(sub1.uuid)
    assert item_repository.find_items.call_count == 1
    assert item_repository.upsert_items.call_count == 1
    assert item_repository.upsert_items.call_args == call([item1])
    assert item_embedding_queue_repository.enqueue.call_args == call([item1.uuid])
    assert subscription_repository.update.call_count == 1
    updated_sub = subscription_repository.update.call_args[0][0]
    assert updated_sub.scanned_at > sub1.scanned_at


@pytest.mark.asyncio()
async def test_update_subscriptions_items_with_items_that_are_already_registered() -> None:
    sub1 = mock_sub()

    item1 = Item.new(
        uuid=uuid.UUID("64ad0bbb-27d5-4b45-bc9b-d3a09c1d8df2"),
        name="item1",
        description="",
        provider="youtube",
        url=parse_url("http://url.com"),
        thumbnail=parse_url("http://thumbnail.com"),
        subscription_uuid=sub1.uuid,
        published_at=datetime.fromtimestamp(0, tz=timezone.utc))

    item2 = Item.new(
        uuid=uuid.UUID("64ad0bbb-27d5-4b45-bc9b-d3a09c1d8df3"),
        name="item2",
        description="",
        provider="youtube",
        url=parse_url("http://url.com"),
        thumbnail=parse_url("http://thumbnail.com"),
        subscription_uuid=sub1.uuid,
        published_at=datetime.fromtimestamp(0, tz=timezone.utc))

    subscription_service = AsyncMock(spec=SubscriptionService)
    subscription_service.get_subscription_items.return_value = [item1]

    subscription_repository = MagicMock(spec=SubscriptionRepository)
    subscription_repository.get.return_value = copy(sub1)

    item_repository = MagicMock(spec=ItemRepository)
    item_embedding_queue_repository = AsyncMock(spec=ItemEmbeddingQueueRepository)
    item_repository.find_items.return_value = [item2]

    handler = UpdateSubscriptionItemsHandler(subscription_service=subscription_service,
                                             subscription_repository=subscription_repository,
                                             item_repository=item_repository,
                                             item_embedding_queue_repository=item_embedding_queue_repository)

    await handler.handle(sub1.uuid)

    assert subscription_service.get_subscription_items.call_count == 1
    assert subscription_service.get_subscription_items.call_args == call(sub_id=sub1.uuid,
                                                                         from_date=sub1.last_published_at)
    assert subscription_repository.get.call_count == 1
    assert subscription_repository.get.call_args == call(sub1.uuid)
    assert item_repository.find_items.call_count == 1
    assert item_repository.find_items.call_args == call(
        criteria=ItemFilterCriteria(
            subscription_ids=[sub1.uuid],
            url=item1.url,
        ),
        page_number=0,
        limit=1)
    assert item_repository.upsert_items.call_count == 1
    assert item_repository.upsert_items.call_args == call([])
    assert item_embedding_queue_repository.enqueue.call_args == call([])
    assert subscription_repository.update.call_count == 1
    updated_sub = subscription_repository.update.call_args[0][0]
    assert updated_sub.scanned_at > sub1.scanned_at


@pytest.mark.asyncio()
async def test_only_one_concurrent_update_is_allowed_to_run_per_subscription() -> None:
    sub1 = mock_sub()

    async def wait_2_second_and_return_no_items(
            sub_id: uuid.UUID, from_date: datetime,  # pylint: disable=unused-argument
    ) -> List[Item]:
        await asyncio.sleep(2)
        return []

    subscription_service = AsyncMock(spec=SubscriptionService)
    subscription_service.get_subscription_items.side_effect = wait_2_second_and_return_no_items

    subscription_repository = MagicMock(spec=SubscriptionRepository)
    subscription_repository.get.return_value = copy(sub1)

    item_repository = MagicMock(spec=ItemRepository)
    item_embedding_queue_repository = AsyncMock(spec=ItemEmbeddingQueueRepository)

    handler = UpdateSubscriptionItemsHandler(subscription_service=subscription_service,
                                             subscription_repository=subscription_repository,
                                             item_repository=item_repository,
                                             item_embedding_queue_repository=item_embedding_queue_repository)
    await run_parallel(
        handler.handle(sub1.uuid),
        run_sequence(
            asyncio.sleep(1),
            handler.handle(sub1.uuid),
        ),
    )

    assert subscription_repository.update.call_count == 1


@pytest.mark.asyncio()
async def test_failed_updates_are_retried_with_increasing_delays_until_one_succeeds() -> None:
    sub1 = mock_sub()
    subscription_service = AsyncMock(spec=SubscriptionService)
    subscription_service.get_subscription_items.side_effect = InvalidYoutubeRssFeedError("503")
    subscription_repository = MagicMock(spec=SubscriptionRepository)
    subscription_repository.get.return_value = copy(sub1)
    datetime_now = MagicMock(return_value=datetime(2027, 1, 1, tzinfo=timezone.utc))

    handler = UpdateSubscriptionItemsHandler(
        subscription_service=subscription_service,
        subscription_repository=subscription_repository,
        item_repository=MagicMock(spec=ItemRepository),
        item_embedding_queue_repository=AsyncMock(spec=ItemEmbeddingQueueRepository),
        datetime_now=datetime_now)

    async def assert_next_attempt_happens_after(minutes: int) -> None:
        previous_calls = subscription_service.get_subscription_items.call_count
        datetime_now.return_value += timedelta(minutes=minutes, seconds=-1)
        await handler.handle(sub1.uuid)
        assert subscription_service.get_subscription_items.call_count == previous_calls
        datetime_now.return_value += timedelta(seconds=1)
        await handler.handle(sub1.uuid)
        assert subscription_service.get_subscription_items.call_count == previous_calls + 1

    await handler.handle(sub1.uuid)
    for minutes in [5, 10, 20, 40, 60]:
        await assert_next_attempt_happens_after(minutes)
    assert subscription_repository.update.call_count == 0

    subscription_service.get_subscription_items.side_effect = None
    subscription_service.get_subscription_items.return_value = []
    await assert_next_attempt_happens_after(60)
    assert subscription_repository.update.call_count == 1

    subscription_service.get_subscription_items.side_effect = InvalidYoutubeRssFeedError("503")
    await handler.handle(sub1.uuid)
    await assert_next_attempt_happens_after(5)


@pytest.mark.asyncio()
async def test_a_failed_subscription_does_not_delay_other_subscriptions() -> None:
    subscription_service = AsyncMock(spec=SubscriptionService)
    subscription_service.get_subscription_items.side_effect = InvalidYoutubeRssFeedError("503")
    subscription_repository = MagicMock(spec=SubscriptionRepository)
    subscription_repository.get.return_value = mock_sub()

    handler = UpdateSubscriptionItemsHandler(
        subscription_service=subscription_service,
        subscription_repository=subscription_repository,
        item_repository=MagicMock(spec=ItemRepository),
        item_embedding_queue_repository=AsyncMock(spec=ItemEmbeddingQueueRepository))

    await handler.handle(uuid.uuid4())
    await handler.handle(uuid.uuid4())

    assert subscription_service.get_subscription_items.call_count == 2
