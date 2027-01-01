from unittest.mock import AsyncMock

import pytest

from linkurator_core.domain.common.exceptions import InvalidYoutubeRssFeedError
from linkurator_core.infrastructure.asyncio_impl.http_client import AsyncHttpClient, HttpResponse
from linkurator_core.infrastructure.google.youtube_rss_client import YoutubeRssClient

FEED = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<title>Video</title>
<link href="https://www.youtube.com/watch?v=1"/>
<published>2027-01-01T00:00:00+00:00</published>
</entry></feed>"""


@pytest.mark.asyncio()
@pytest.mark.parametrize("status", [429, 500, 502, 503, 504])
async def test_temporary_errors_are_retried(status: int) -> None:
    http_client = AsyncMock(spec=AsyncHttpClient)
    http_client.get.side_effect = [HttpResponse(text="", status=status), HttpResponse(text=FEED, status=200)]
    client = YoutubeRssClient(http_client=http_client, retry_base_delay_seconds=0)

    items = await client.get_youtube_items("playlist")

    assert [item.title for item in items] == ["Video"]
    assert http_client.get.call_count == 2


@pytest.mark.asyncio()
async def test_persistent_temporary_error_raises_an_exception_after_three_attempts() -> None:
    http_client = AsyncMock(spec=AsyncHttpClient)
    http_client.get.return_value = HttpResponse(text="", status=503)
    client = YoutubeRssClient(http_client=http_client, retry_base_delay_seconds=0)

    with pytest.raises(InvalidYoutubeRssFeedError, match="Invalid response status: 503"):
        await client.get_youtube_items("playlist")

    assert http_client.get.call_count == 3


@pytest.mark.asyncio()
async def test_permanent_errors_are_not_retried() -> None:
    http_client = AsyncMock(spec=AsyncHttpClient)
    http_client.get.return_value = HttpResponse(text="", status=403)
    client = YoutubeRssClient(http_client=http_client, retry_base_delay_seconds=0)

    with pytest.raises(InvalidYoutubeRssFeedError, match="Invalid response status: 403"):
        await client.get_youtube_items("playlist")

    assert http_client.get.call_count == 1
