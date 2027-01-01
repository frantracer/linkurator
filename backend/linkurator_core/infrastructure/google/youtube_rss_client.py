from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone

import backoff

from linkurator_core.domain.common.exceptions import InvalidYoutubeRssFeedError
from linkurator_core.infrastructure.asyncio_impl.http_client import AsyncHttpClient, HttpResponse

TEMPORARY_ERROR_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_ATTEMPTS = 3
DEFAULT_RETRY_BASE_DELAY_SECONDS = 2.0


@dataclass
class YoutubeRssItem:
    title: str
    link: str
    published: datetime


class YoutubeRssClient:
    def __init__(
        self,
        http_client: AsyncHttpClient = AsyncHttpClient(),
        retry_base_delay_seconds: float = DEFAULT_RETRY_BASE_DELAY_SECONDS,
    ) -> None:
        self.http_client = http_client
        self.retry_base_delay_seconds = retry_base_delay_seconds

    async def get_youtube_items(self, playlist_id: str) -> list[YoutubeRssItem]:
        items = []
        url = youtube_rss_url(playlist_id)

        response = await self._get_with_retries(url)
        if response.status == 404:
            return []
        if response.status != 200:
            msg = f"Invalid response status: {response.status}"
            raise InvalidYoutubeRssFeedError(msg)

        root = ET.fromstring(response.text)

        namespaces = {
            "atom": "http://www.w3.org/2005/Atom",
        }

        item: ET.Element
        for item in root.findall("atom:entry", namespaces):
            title = item.findtext("atom:title", namespaces=namespaces)
            if title is None:
                title = ""

            link_element = item.find("atom:link", namespaces=namespaces)
            link_str = ""
            if link_element is not None:
                link_str = link_element.attrib.get("href", "")

            published_str = item.findtext("atom:published", namespaces=namespaces)
            published_date = datetime.fromtimestamp(0, tz=timezone.utc)
            if published_str is not None:
                try:
                    # format is 2019-06-16T19:58:45+00:00
                    published_date = datetime.strptime(published_str, "%Y-%m-%dT%H:%M:%S+00:00").replace(
                        tzinfo=timezone.utc)
                except ValueError as exception:
                    logging.exception("Error parsing published date: %s", exception)

            items.append(YoutubeRssItem(title=title, link=link_str, published=published_date))

        return items

    async def _get_with_retries(self, url: str) -> HttpResponse:
        get_with_retries = backoff.on_predicate(
            backoff.expo,
            lambda response: response.status in TEMPORARY_ERROR_STATUSES,
            max_tries=MAX_ATTEMPTS,
            factor=self.retry_base_delay_seconds,
            logger=None,
        )(self.http_client.get)
        return await get_with_retries(url)


def youtube_rss_url(playlist_id: str) -> str:
    return f"https://www.youtube.com/feeds/videos.xml?playlist_id={playlist_id}"
