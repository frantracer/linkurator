from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from linkurator_core.domain.items.item import Item
from linkurator_core.domain.items.item_embedding_queue_repository import ItemEmbeddingQueueRepository
from linkurator_core.domain.items.item_repository import ItemFilterCriteria, ItemRepository
from linkurator_core.domain.subscriptions.general_subscription_service import GeneralSubscriptionService
from linkurator_core.domain.subscriptions.subscription_repository import SubscriptionRepository

INITIAL_RETRY_DELAY = timedelta(minutes=5)
MAX_RETRY_DELAY = timedelta(hours=1)


@dataclass(frozen=True)
class ScheduledRetry:
    delay: timedelta
    not_before: datetime


class UpdateSubscriptionItemsHandler:
    subscriptions_being_updated: dict[uuid.UUID, datetime] = {}

    def __init__(self,
                 subscription_service: GeneralSubscriptionService,
                 subscription_repository: SubscriptionRepository,
                 item_repository: ItemRepository,
                 item_embedding_queue_repository: ItemEmbeddingQueueRepository,
                 datetime_now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ) -> None:
        self.subscription_service = subscription_service
        self.subscription_repository = subscription_repository
        self.item_repository = item_repository
        self.item_embedding_queue_repository = item_embedding_queue_repository
        self.datetime_now = datetime_now
        self.scheduled_retries: dict[uuid.UUID, ScheduledRetry] = {}

    async def handle(self, subscription_id: uuid.UUID) -> None:
        now = self.datetime_now()
        scheduled_retry = self.scheduled_retries.get(subscription_id)
        if scheduled_retry is not None and now < scheduled_retry.not_before:
            logging.debug("Skipping update of subscription %s because it failed recently. Next retry after %s",
                          subscription_id, scheduled_retry.not_before)
            return

        if subscription_id in self.subscriptions_being_updated:
            logging.info("Skipping update of subscription %s because it was scheduled on %s",
                         subscription_id, self.subscriptions_being_updated[subscription_id])
            return
        self.subscriptions_being_updated[subscription_id] = now

        subscription = await self.subscription_repository.get(subscription_id)
        if subscription is None:
            logging.error("Cannot update items of subscription %s because it does not exist", subscription_id)
            return
        logging.info("Updating items for subscription %s - %s", subscription_id, subscription.name)

        try:
            new_items = await self.subscription_service.get_subscription_items(
                sub_id=subscription_id,
                from_date=subscription.last_published_at)
            item_count = 0
            new_filtered_items: list[Item] = []
            for new_item in new_items:
                if item_count % 100 == 0:
                    logging.debug("%s items processed", item_count)
                item_count += 1

                existing_items = await self.item_repository.find_items(
                    criteria=ItemFilterCriteria(
                        subscription_ids=[subscription_id],
                        url=new_item.url,
                    ),
                    page_number=0, limit=1)

                if len(existing_items) == 0:
                    new_filtered_items.append(new_item)

            await self.item_repository.upsert_items(new_filtered_items)
            await self.item_embedding_queue_repository.enqueue([item.uuid for item in new_filtered_items])

            subscription.scanned_at = now
            if len(new_items) > 0:
                subscription.last_published_at = max(i.published_at for i in new_items)
            await self.subscription_repository.update(subscription)
            self.scheduled_retries.pop(subscription_id, None)

            logging.info("Updated %s items of subscription %s - %s",
                         len(new_filtered_items), subscription.uuid, subscription.name)
        except Exception as err:  # pylint: disable=broad-except
            retry = self._schedule_retry(subscription_id)
            logging.error("Cannot update items of %s subscription %s - %s because %s. Next retry after %s",
                          subscription.provider, subscription_id, subscription.name, err, retry.not_before,
                          exc_info=True)
        finally:
            self.subscriptions_being_updated.pop(subscription_id, None)

    def _schedule_retry(self, subscription_id: uuid.UUID) -> ScheduledRetry:
        previous_retry = self.scheduled_retries.get(subscription_id)
        delay = INITIAL_RETRY_DELAY if previous_retry is None else min(previous_retry.delay * 2, MAX_RETRY_DELAY)
        retry = ScheduledRetry(delay=delay, not_before=self.datetime_now() + delay)
        self.scheduled_retries[subscription_id] = retry
        return retry
