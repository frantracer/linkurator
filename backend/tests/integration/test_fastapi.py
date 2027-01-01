import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from starlette.status import HTTP_400_BAD_REQUEST

from linkurator_core.application.admin.get_admins_handler import GetAdminsHandler
from linkurator_core.application.admin.grant_admin_handler import GrantAdminHandler
from linkurator_core.application.admin.revoke_admin_handler import RevokeAdminHandler
from linkurator_core.application.admin.search_users_handler import SearchUsersHandler
from linkurator_core.application.auth.validate_session_token import ValidateTokenHandler
from linkurator_core.application.chats.get_chat_handler import EnrichedChat, EnrichedChatMessage, GetChatHandler
from linkurator_core.application.chats.get_user_chats_handler import GetUserChatsHandler
from linkurator_core.application.chats.query_agent_handler import QueryAgentHandler
from linkurator_core.application.items.get_followed_subscriptions_items_handler import (
    GetFollowedSubscriptionsItemsHandler,
    GetFollowedSubscriptionsItemsResponse,
)
from linkurator_core.application.items.get_subscription_items_handler import (
    GetSubscriptionItemsHandler,
    GetSubscriptionItemsResponse,
)
from linkurator_core.application.items.get_topic_items_handler import GetTopicItemsHandler
from linkurator_core.application.notifications.count_unread_notifications_handler import (
    CountUnreadNotificationsHandler,
)
from linkurator_core.application.notifications.get_user_notifications_handler import GetUserNotificationsHandler
from linkurator_core.application.notifications.mark_all_notifications_as_read_handler import (
    MarkAllNotificationsAsReadHandler,
)
from linkurator_core.application.statistics.get_platform_statistics import (
    GetPlatformStatisticsHandler,
    ItemsPlatformStatistics,
    PlatformStatistics,
    SubscriptionsPlatformStatistics,
    UserPlatformStatistics,
)
from linkurator_core.application.subscriptions.import_opml_subscriptions_handler import ImportOpmlResult
from linkurator_core.application.topics.get_curator_suggestions_handler import (
    GetCuratorSuggestionsHandler,
    GetCuratorSuggestionsResponse,
)
from linkurator_core.application.topics.get_curator_topics_as_user_handler import (
    GetCuratorTopicsHandler,
    GetCuratorTopicsResponse,
)
from linkurator_core.application.topics.get_topic_handler import GetTopicHandler, GetTopicResponse
from linkurator_core.application.topics.get_user_topics_handler import CuratorTopic, GetUserTopicsHandler
from linkurator_core.application.users.edit_user_profile import EditUserProfile
from linkurator_core.application.users.get_user_profile_handler import GetUserProfileHandler
from linkurator_core.domain.chats.chat import ChatScope
from linkurator_core.domain.common import utils
from linkurator_core.domain.common.exceptions import (
    LastAdminError,
    SpotifyAllowlistUnavailableError,
    SubscriptionNotFoundError,
    TopicNotFoundError,
    UserIsNotAdminError,
    UsernameAlreadyInUseError,
    UserNotFoundError,
)
from linkurator_core.domain.common.mock_factory import (
    mock_chat,
    mock_chat_message,
    mock_notification,
    mock_sub,
    mock_topic,
    mock_user,
)
from linkurator_core.domain.items.item import Item
from linkurator_core.domain.items.item_with_interactions import ItemWithInteractions
from linkurator_core.domain.topics.subscription_suggestions import SubscriptionSuggestions, TopicSuggestion
from linkurator_core.domain.users.session import Session
from linkurator_core.domain.users.user import User, Username
from linkurator_core.infrastructure.fastapi.create_app import Handlers, create_app_from_handlers
from linkurator_core.infrastructure.fastapi.routers.authentication import check_basic_auth
from linkurator_core.infrastructure.google.account_service import GoogleAccountService

USER_UUID = uuid.UUID("8efe1fe3-906d-4aa4-8fbe-b47810c197d8")


@pytest.fixture(name="handlers")
def dummy_handlers() -> Handlers:
    dummy_validate_token_handler = AsyncMock(spec=ValidateTokenHandler)
    dummy_validate_token_handler.handle.return_value = Session(
        user_id=USER_UUID,
        expires_at=datetime.fromisoformat("3000-01-01T00:00:00+00:00"),
        token="token")

    return Handlers(
        validate_token=dummy_validate_token_handler,
        validate_user_password=AsyncMock(),
        register_user_with_email=AsyncMock(),
        register_user_with_google=AsyncMock(),
        validate_new_user_request=AsyncMock(),
        request_password_change=AsyncMock(),
        change_password_from_request=AsyncMock(),
        google_client=AsyncMock(),
        google_youtube_client=AsyncMock(),
        google_login_enabled=True,
        get_subscription=AsyncMock(),
        get_user_subscriptions=AsyncMock(),
        find_subscriptions_by_name_handler=AsyncMock(),
        import_opml_subscriptions_handler=AsyncMock(),
        follow_subscription_handler=AsyncMock(),
        unfollow_subscription_handler=AsyncMock(),
        get_subscription_items_handler=AsyncMock(),
        delete_subscription_items_handler=AsyncMock(),
        refresh_subscription_handler=AsyncMock(),
        set_subscription_discontinued_handler=AsyncMock(),
        get_user_profile_handler=AsyncMock(),
        edit_user_profile_handler=AsyncMock(),
        find_user_handler=AsyncMock(),
        delete_user_handler=AsyncMock(),
        get_curators_handler=AsyncMock(),
        follow_curator_handler=AsyncMock(),
        unfollow_curator_handler=AsyncMock(),
        get_topic_handler=AsyncMock(),
        get_topic_items_handler=AsyncMock(),
        get_favorite_topics_items_handler=AsyncMock(),
        get_user_topics_handler=AsyncMock(),
        find_topics_by_name_handler=AsyncMock(),
        get_curator_topics_handler=AsyncMock(),
        get_curator_suggestions_handler=AsyncMock(),
        get_curator_items_handler=AsyncMock(),
        get_followed_curators_items_handler=AsyncMock(),
        create_topic_handler=AsyncMock(),
        assign_subscription_to_topic_handler=AsyncMock(),
        delete_topic_handler=AsyncMock(),
        unassign_subscription_from_topic_handler=AsyncMock(),
        update_topic_handler=AsyncMock(),
        get_item_handler=AsyncMock(),
        create_item_interaction_handler=AsyncMock(),
        delete_item_interaction_handler=AsyncMock(),
        get_followed_subscriptions_items_handler=AsyncMock(),
        follow_topic_handler=AsyncMock(),
        unfollow_topic_handler=AsyncMock(),
        favorite_topic_handler=AsyncMock(),
        unfavorite_topic_handler=AsyncMock(),
        get_platform_statistics=AsyncMock(),
        get_providers_handler=MagicMock(),
        update_youtube_user_subscriptions_handler=AsyncMock(),
        patreon_client=AsyncMock(),
        update_patreon_user_subscriptions_handler=AsyncMock(),
        spotify_user_auth_client=None,
        allow_spotify_import_handler=AsyncMock(),
        import_spotify_subscriptions_handler=AsyncMock(),
        query_agent_handler=AsyncMock(),
        get_user_chats_handler=AsyncMock(),
        get_chat_handler=AsyncMock(),
        delete_chat_handler=AsyncMock(),
        get_user_filter_handler=AsyncMock(),
        upsert_user_filter_handler=AsyncMock(),
        delete_user_filter_handler=AsyncMock(),
        get_user_notifications_handler=AsyncMock(),
        count_unread_notifications_handler=AsyncMock(),
        mark_all_notifications_as_read_handler=AsyncMock(),
        search_users_handler=AsyncMock(),
        get_admins_handler=AsyncMock(),
        grant_admin_handler=AsyncMock(),
        revoke_admin_handler=AsyncMock(),
    )


def test_health_returns_200(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get("/health")
    assert response.content == b'"OK"'
    assert response.status_code == 200


def test_login_methods_returns_google_enabled(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get("/login_methods")
    assert response.status_code == 200
    assert response.json() == {"google": True}


def test_login_methods_returns_google_disabled(handlers: Handlers) -> None:
    handlers.google_login_enabled = False
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get("/login_methods")
    assert response.status_code == 200
    assert response.json() == {"google": False}


@pytest.mark.parametrize("path", ["/login", "/login_auth?code=code", "/register", "/register_auth?code=code"])
def test_google_oauth_endpoints_return_404_when_google_login_is_disabled(handlers: Handlers, path: str) -> None:
    validate_token_without_session = AsyncMock(spec=ValidateTokenHandler)
    validate_token_without_session.handle.return_value = None
    google_client = AsyncMock(spec=GoogleAccountService)
    handlers.google_login_enabled = False
    handlers.validate_token = validate_token_without_session
    handlers.google_client = google_client
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get(path, follow_redirects=False)
    assert response.status_code == 404
    google_client.authorization_url.assert_not_called()
    google_client.validate_code.assert_not_called()


def test_login_with_valid_session_works_when_google_login_is_disabled(handlers: Handlers) -> None:
    handlers.google_login_enabled = False
    client = TestClient(create_app_from_handlers(handlers))
    client.cookies.set("token", "token")

    response = client.get("/login", follow_redirects=False)
    assert response.status_code == 200


def test_user_profile_returns_200(handlers: Handlers) -> None:
    dummy_get_user_profile_handler = AsyncMock(spec=GetUserProfileHandler)
    dummy_get_user_profile_handler.handle.return_value = User(
        uuid=uuid.UUID("cb856f4f-8371-4648-af75-38fb34231092"),
        first_name="first name",
        last_name="last name",
        username=Username("username"),
        email="test@email.com",
        avatar_url=utils.parse_url("https://test.com/avatar.png"),
        locale="en-US",
        updated_at=datetime.fromtimestamp(0, tz=timezone.utc),
        created_at=datetime.fromtimestamp(0, tz=timezone.utc),
        scanned_at=datetime.fromtimestamp(0, tz=timezone.utc),
        last_login_at=datetime.fromtimestamp(0, tz=timezone.utc),
        _subscription_uuids=set(),
        _youtube_subscriptions_uuids=set(),
        _unfollowed_youtube_subscriptions_uuids=set(),
        _followed_topics=set(),
        _favorite_topics=set(),
        google_refresh_token="refresh token",
        is_admin=False,
        curators=set(),
        password_hash=None,
    )
    handlers.get_user_profile_handler = dummy_get_user_profile_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/profile")
    assert response.status_code == 200
    assert response.json()["uuid"] == "cb856f4f-8371-4648-af75-38fb34231092"
    assert response.json()["first_name"] == "first name"
    assert response.json()["last_name"] == "last name"
    assert response.json()["username"] == "username"
    assert response.json()["email"] == "test@email.com"
    assert response.json()["created_at"] == "1970-01-01T00:00:00+00:00"
    assert response.json()["last_scanned_at"] == "1970-01-01T00:00:00+00:00"


def test_user_profile_returns_404_when_user_not_found(handlers: Handlers) -> None:
    dummy_get_user_profile_handler = AsyncMock(spec=GetUserProfileHandler)
    dummy_get_user_profile_handler.handle.return_value = None
    handlers.get_user_profile_handler = dummy_get_user_profile_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/profile")
    assert response.status_code == 404


def test_edit_user_profile_returns_409_when_username_already_in_use(handlers: Handlers) -> None:
    dummy_edit_user_profile_handler = AsyncMock(spec=EditUserProfile)
    dummy_edit_user_profile_handler.handle.side_effect = UsernameAlreadyInUseError("Username already in use")
    handlers.edit_user_profile_handler = dummy_edit_user_profile_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.patch("/profile", json={"username": "taken"})
    assert response.status_code == 409


def test_item_pagination_returns_one_page(handlers: Handlers) -> None:
    sub = mock_sub()
    item1 = Item.new(name="item1",
                     description="",
                     uuid=uuid.UUID("ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8"),
                     subscription_uuid=sub.uuid,
                     provider="youtube",
                     url=utils.parse_url("https://ae1b82ee.com"),
                     thumbnail=utils.parse_url("https://test.com/thumbnail.png"),
                     published_at=datetime.fromtimestamp(0, tz=timezone.utc))
    dummy_get_subscription_items_handler = AsyncMock(spec=GetSubscriptionItemsHandler)
    dummy_get_subscription_items_handler.handle.return_value = GetSubscriptionItemsResponse(
        items=[ItemWithInteractions(item=item1, subscription=sub, interactions=[])], subscription=sub,
    )
    handlers.get_subscription_items_handler = dummy_get_subscription_items_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get(f"/subscriptions/{sub.uuid}/items?created_before_ts=777.0&page_number=0&page_size=1")
    assert response.status_code == 200
    assert len(response.json()["elements"]) == 1
    assert response.json()["next_page"] == (
        f"http://testserver/subscriptions/{sub.uuid}/items?"
        "created_before_ts=777.0&page_number=1&page_size=1")
    assert response.json()["previous_page"] is None


def test_get_subscription_items_parses_query_parameters(handlers: Handlers) -> None:
    dummy_handler = AsyncMock(spec=GetSubscriptionItemsHandler)
    dummy_handler.handle.return_value = GetSubscriptionItemsResponse(items=[], subscription=mock_sub())
    handlers.get_subscription_items_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    client.get(
        "/subscriptions/3e9232e7-fa87-4e14-a642-9df94d619c1a/items?"
        "page_number=0&page_size=1&search=test&created_before_ts=0&"
        "max_duration=100&min_duration=10&"
        "include_interactions=without_interactions,recommended,viewed,hidden,discouraged")
    dummy_handler.handle.assert_called_once_with(
        user_id=USER_UUID,
        subscription_id=uuid.UUID("3e9232e7-fa87-4e14-a642-9df94d619c1a"),
        created_before=datetime.fromtimestamp(0, tz=timezone.utc),
        page_number=0,
        page_size=1,
        text_filter="test",
        min_duration=10,
        max_duration=100,
        include_items_without_interactions=True,
        include_recommended_items=True,
        include_discouraged_items=True,
        include_viewed_items=True,
        include_hidden_items=True)


def test_get_subscription_items_recommended_and_without_interactions(handlers: Handlers) -> None:
    sub = mock_sub()
    dummy_get_subscription_items_handler = AsyncMock(spec=GetSubscriptionItemsHandler)
    dummy_get_subscription_items_handler.handle.return_value = GetSubscriptionItemsResponse(
        items=[], subscription=sub,
    )
    handlers.get_subscription_items_handler = dummy_get_subscription_items_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    client.get(
        f"/subscriptions/{sub.uuid}/items?"
        "page_number=0&page_size=1&search=test&created_before_ts=0&"
        "include_interactions=without_interactions,recommended")
    dummy_get_subscription_items_handler.handle.assert_called_once_with(
        user_id=USER_UUID,
        subscription_id=sub.uuid,
        created_before=datetime.fromtimestamp(0, tz=timezone.utc),
        page_number=0,
        page_size=1,
        text_filter="test",
        min_duration=None,
        max_duration=None,
        include_items_without_interactions=True,
        include_recommended_items=True,
        include_discouraged_items=False,
        include_viewed_items=False,
        include_hidden_items=False)


def test_create_user_topic_returns_201(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        "/topics/",
        json={
            "uuid": "ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8",
            "name": "topic1",
            "subscriptions_ids": [],
        })
    assert response.status_code == 201
    assert response.content == b""


def test_delete_topic_returns_204(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete("/topics/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 204
    assert response.content == b""


def test_delete_non_existing_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = TopicNotFoundError
    handlers.delete_topic_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete("/topics/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 404


def test_get_topics_returns_200(handlers: Handlers) -> None:
    curator = mock_user(uuid=uuid.UUID("24060726-9ee6-450e-bec2-0edf8e7b33b2"))

    topic = mock_topic(
        uuid=uuid.UUID("f22b92da-5b90-455f-8141-fb4a37f07805"),
        name="topic1",
        user_uuid=curator.uuid,
    )
    handlers.get_user_topics_handler = AsyncMock(spec=GetUserTopicsHandler)
    handlers.get_user_topics_handler.handle.return_value = [CuratorTopic(topic=topic, curator=curator)]

    handlers.get_user_profile_handler = AsyncMock(spec=GetUserProfileHandler)
    handlers.get_user_profile_handler.handle.return_value = None

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/topics")
    assert response.status_code == 200
    assert len(response.json()["elements"]) == 1
    assert response.json()["next_page"] is None
    assert response.json()["previous_page"] is None


def test_get_topic_returns_200(handlers: Handlers) -> None:
    curator = mock_user(uuid=uuid.UUID("f5b11947-0203-45b5-9c55-f3bd391ed150"))
    topic = mock_topic(
        uuid=uuid.UUID("f8be01d6-98b3-4ba7-a540-d2f008d1adbc"),
        name="topic1",
        user_uuid=curator.uuid,
        subscription_uuids=[uuid.UUID("00ff1b4a-aeed-4321-8e40-53e78c13685d")],
    )
    handlers.get_topic_handler = AsyncMock(spec=GetTopicHandler)
    handlers.get_topic_handler.handle.return_value = GetTopicResponse(topic=topic, curator=curator)

    handlers.get_user_profile_handler = AsyncMock(spec=GetUserProfileHandler)
    handlers.get_user_profile_handler.handle.return_value = None

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/topics/f8be01d6-98b3-4ba7-a540-d2f008d1adbc")
    assert response.status_code == 200
    assert response.json()["uuid"] == "f8be01d6-98b3-4ba7-a540-d2f008d1adbc"
    assert response.json()["name"] == "topic1"
    assert response.json()["user_id"] == "f5b11947-0203-45b5-9c55-f3bd391ed150"
    assert response.json()["subscriptions_ids"] == ["00ff1b4a-aeed-4321-8e40-53e78c13685d"]
    assert response.json()["followed"] is False


def test_get_followed_topic_returns_200(handlers: Handlers) -> None:
    curator = mock_user()
    topic = mock_topic(user_uuid=curator.uuid)
    user = mock_user(topics={topic.uuid})

    handlers.get_topic_handler = AsyncMock(spec=GetTopicHandler)
    handlers.get_topic_handler.handle.return_value = GetTopicResponse(topic=topic, curator=curator)

    handlers.get_user_profile_handler = AsyncMock(spec=GetUserProfileHandler)
    handlers.get_user_profile_handler.handle.return_value = user

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/topics/f8be01d6-98b3-4ba7-a540-d2f008d1adbc")
    assert response.status_code == 200
    assert response.json()["followed"] is True


def test_get_topic_returns_404_when_topic_not_found(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = TopicNotFoundError
    handlers.get_topic_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/topics/925df229-e3cf-4435-88f0-9153b7ff37d6")
    assert response.status_code == 404


def test_get_topic_items_returns_200(handlers: Handlers) -> None:
    dummy_handler = AsyncMock(spec=GetTopicItemsHandler)
    sub = mock_sub()
    item1 = Item.new(
        uuid=uuid.UUID("1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac"),
        name="item1",
        description="",
        subscription_uuid=sub.uuid,
        provider="youtube",
        url=utils.parse_url("https://ae1b82ee.com"),
        thumbnail=utils.parse_url("https://test.com/thumbnail.png"),
        published_at=datetime.fromtimestamp(0, tz=timezone.utc))
    dummy_handler.handle.return_value = [
        ItemWithInteractions(item=item1, subscription=sub, interactions=[]),
    ]
    handlers.get_topic_items_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get(
        "/topics/1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac/items?"
        "created_before_ts=888.0&page_number=0&page_size=1")
    assert response.status_code == 200
    assert len(response.json()["elements"]) == 1
    assert response.json()["next_page"] == ("http://testserver/topics/1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac/items?"
                                            "created_before_ts=888.0&page_number=1&page_size=1")
    assert response.json()["previous_page"] is None


def test_get_topic_items_for_non_existing_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = TopicNotFoundError
    handlers.get_topic_items_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/topics/925df229-e3cf-4435-88f0-9153b7ff37d6/items?page_number=0&page_size=1")
    assert response.status_code == 404


def test_get_topic_items_parses_query_parameters(handlers: Handlers) -> None:
    dummy_get_topic_items_handler = AsyncMock(spec=GetTopicItemsHandler)
    dummy_get_topic_items_handler.handle.return_value = []
    handlers.get_topic_items_handler = dummy_get_topic_items_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    client.get(
        "/topics/3e9232e7-fa87-4e14-a642-9df94d619c1a/items?"
        "page_number=0&page_size=1&search=test&created_before_ts=0&"
        "max_duration=100&min_duration=10&"
        "include_interactions=without_interactions,recommended,viewed,hidden,discouraged&"
        "excluded_subscriptions=1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac,0fe0fb76-6312-4468-b61d-e0834bf99ff2",
    )
    dummy_get_topic_items_handler.handle.assert_called_once_with(
        user_id=USER_UUID,
        topic_id=uuid.UUID("3e9232e7-fa87-4e14-a642-9df94d619c1a"),
        created_before=datetime.fromtimestamp(0, tz=timezone.utc),
        page_number=0,
        page_size=1,
        text_filter="test",
        min_duration=10,
        max_duration=100,
        include_items_without_interactions=True,
        include_recommended_items=True,
        include_discouraged_items=True,
        include_viewed_items=True,
        include_hidden_items=True,
        excluded_subscriptions={uuid.UUID("1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac"),
                                uuid.UUID("0fe0fb76-6312-4468-b61d-e0834bf99ff2")},
    )


def test_get_topic_items_recommended_and_without_interactions(handlers: Handlers) -> None:
    dummy_get_topic_items_handler = AsyncMock(spec=GetTopicItemsHandler)
    dummy_get_topic_items_handler.handle.return_value = []
    handlers.get_topic_items_handler = dummy_get_topic_items_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    client.get(
        "/topics/3e9232e7-fa87-4e14-a642-9df94d619c1a/items?"
        "page_number=0&page_size=1&search=test&created_before_ts=0&"
        "include_interactions=without_interactions,recommended")
    dummy_get_topic_items_handler.handle.assert_called_once_with(
        user_id=USER_UUID,
        topic_id=uuid.UUID("3e9232e7-fa87-4e14-a642-9df94d619c1a"),
        created_before=datetime.fromtimestamp(0, tz=timezone.utc),
        page_number=0,
        page_size=1,
        text_filter="test",
        min_duration=None,
        max_duration=None,
        include_items_without_interactions=True,
        include_recommended_items=True,
        include_discouraged_items=False,
        include_viewed_items=False,
        include_hidden_items=False,
        excluded_subscriptions=None,
    )


def test_assign_subscription_to_topic_returns_200(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        "/topics/f22b92da-5b90-455f-8141-fb4a37f07805/subscriptions/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 201
    assert response.content == b""


def test_assign_non_existing_subscription_to_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = SubscriptionNotFoundError
    handlers.assign_subscription_to_topic_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        "/topics/f22b92da-5b90-455f-8141-fb4a37f07805/subscriptions/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 404


def test_assign_subscription_to_non_existing_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = TopicNotFoundError
    handlers.assign_subscription_to_topic_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        "/topics/f22b92da-5b90-455f-8141-fb4a37f07805/subscriptions/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 404


def test_unassign_subscription_from_topic_returns_204(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete(
        "/topics/f22b92da-5b90-455f-8141-fb4a37f07805/subscriptions/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 204
    assert response.content == b""


def test_unassign_non_existing_subscription_from_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = SubscriptionNotFoundError
    handlers.unassign_subscription_from_topic_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete(
        "/topics/f22b92da-5b90-455f-8141-fb4a37f07805/subscriptions/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 404


def test_unassign_subscription_from_non_existing_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = TopicNotFoundError
    handlers.unassign_subscription_from_topic_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete(
        "/topics/f22b92da-5b90-455f-8141-fb4a37f07805/subscriptions/ae1b82ee-f870-4a1f-a1c8-898c10ce9eb8")
    assert response.status_code == 404


def test_get_subscriptions_items_returns_200(handlers: Handlers) -> None:
    sub = mock_sub()
    dummy_handler = AsyncMock(spec=GetSubscriptionItemsHandler)
    item1 = Item.new(
        uuid=uuid.UUID("1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac"),
        name="item1",
        description="",
        subscription_uuid=sub.uuid,
        provider="youtube",
        url=utils.parse_url("https://ae1b82ee.com"),
        thumbnail=utils.parse_url("https://test.com/thumbnail.png"),
        published_at=datetime.fromtimestamp(0, tz=timezone.utc))
    dummy_handler.handle.return_value = GetSubscriptionItemsResponse(
        items=[ItemWithInteractions(item=item1, subscription=sub, interactions=[])], subscription=sub)
    handlers.get_subscription_items_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get(
        f"/subscriptions/{sub.uuid}/items?"
        "created_before_ts=999.0&page_number=0&page_size=1")
    assert response.status_code == 200
    assert len(response.json()["elements"]) == 1
    assert response.json()["next_page"] == (
        f"http://testserver/subscriptions/{sub.uuid}/items?"
        "created_before_ts=999.0&page_number=1&page_size=1")
    assert response.json()["previous_page"] is None


def test_find_by_invalid_username_returns_bad_request_error(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/curators/username/a%20a")

    assert response.status_code == HTTP_400_BAD_REQUEST


def test_register_new_user_with_invalid_username_returns_bad_request_error(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        "/register_email",
        json={
            "email": "johndoe@email.com",
            "password": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
            "first_name": "John",
            "last_name": "Doe",
            "username": "a a",
            "validation_base_url": "https://linkurator-test.com/validate",
        })

    assert response.status_code == HTTP_400_BAD_REQUEST


def test_unfollow_subscription_returns_204(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.return_value = None
    handlers.unfollow_subscription_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete("/subscriptions/36477a42-3874-45c8-9472-baab09204484/follow")
    assert response.status_code == 204
    assert response.content == b""


@pytest.mark.parametrize(("method", "is_discontinued"), [("POST", True), ("DELETE", False)])
def test_change_subscription_discontinued_mark_returns_204(
        handlers: Handlers, method: str, is_discontinued: bool,
) -> None:
    dummy_handler = AsyncMock()
    handlers.set_subscription_discontinued_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})
    subscription_id = uuid.UUID("36477a42-3874-45c8-9472-baab09204484")

    response = client.request(method, f"/subscriptions/{subscription_id}/discontinued")

    assert response.status_code == 204
    dummy_handler.handle.assert_called_once_with(
        admin_id=USER_UUID, subscription_id=subscription_id, is_discontinued=is_discontinued)


@pytest.mark.parametrize(("error", "status_code"), [
    (UserIsNotAdminError(), 403),
    (SubscriptionNotFoundError(), 404),
])
def test_mark_subscription_as_discontinued_maps_errors(handlers: Handlers, error: Exception, status_code: int) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = error
    handlers.set_subscription_discontinued_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/subscriptions/36477a42-3874-45c8-9472-baab09204484/discontinued")

    assert response.status_code == status_code


def test_mark_subscription_as_discontinued_without_authentication_returns_401(handlers: Handlers) -> None:
    dummy_validate_token = AsyncMock()
    dummy_validate_token.handle.return_value = None
    handlers.validate_token = dummy_validate_token
    client = TestClient(create_app_from_handlers(handlers))

    response = client.post("/subscriptions/36477a42-3874-45c8-9472-baab09204484/discontinued")

    assert response.status_code == 401


def test_refresh_subscription_returns_204(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    handlers.refresh_subscription_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})
    subscription_id = uuid.UUID("36477a42-3874-45c8-9472-baab09204484")

    response = client.post(f"/subscriptions/{subscription_id}/refresh")

    assert response.status_code == 204
    dummy_handler.handle.assert_called_once_with(admin_id=USER_UUID, subscription_id=subscription_id)


def test_refresh_subscription_by_non_admin_returns_403(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = UserIsNotAdminError()
    handlers.refresh_subscription_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/subscriptions/36477a42-3874-45c8-9472-baab09204484/refresh")

    assert response.status_code == 403


def test_import_opml_subscriptions_returns_200(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.return_value = ImportOpmlResult(
        imported=2, already_followed=1, failed=0, topics_created=1)
    handlers.import_opml_subscriptions_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        "/subscriptions/import/opml",
        files={"file": ("feeds.opml", b"<opml><body/></opml>", "text/xml")},
        data={"create_topics": "true"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "imported": 2,
        "already_followed": 1,
        "failed": 0,
        "topics_created": 1,
    }
    assert dummy_handler.handle.call_args.kwargs["create_topics"] is True


def test_import_opml_subscriptions_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.post(
        "/subscriptions/import/opml",
        files={"file": ("feeds.opml", b"<opml><body/></opml>", "text/xml")},
    )

    assert response.status_code == 401


SPOTIFY_ACCOUNT = {"name": "John Doe", "email": "john@example.com", "redirect_uri": "https://linkurator.com/subs"}
SPOTIFY_STATE = "app:nonce"


def _spotify_user_auth_client(access_token: str | None) -> MagicMock:
    spotify_user_auth_client = MagicMock()
    spotify_user_auth_client.authorization_url.return_value = "https://accounts.spotify.com/authorize?x=y"
    spotify_user_auth_client.exchange_code_for_token = AsyncMock(return_value=access_token)
    return spotify_user_auth_client


def test_sync_spotify_allows_the_account_and_the_callback_imports_its_saved_shows(handlers: Handlers) -> None:
    spotify_user_auth_client = _spotify_user_auth_client(access_token="access_token")
    handlers.spotify_user_auth_client = spotify_user_auth_client
    allow_handler = AsyncMock()
    allow_handler.handle.return_value = "chosen_app"
    handlers.allow_spotify_import_handler = allow_handler
    import_handler = AsyncMock()
    import_handler.handle.return_value = 3
    handlers.import_spotify_subscriptions_handler = import_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/subscriptions/sync/spotify", json=SPOTIFY_ACCOUNT)

    assert response.status_code == 200
    assert response.json() == {"authorization_url": "https://accounts.spotify.com/authorize?x=y"}
    allow_handler.handle.assert_called_once_with(name="John Doe", email="john@example.com")
    authorization_kwargs = spotify_user_auth_client.authorization_url.call_args.kwargs
    assert authorization_kwargs["client_id"] == "chosen_app"
    assert authorization_kwargs["redirect_uri"] == "http://testserver/subscriptions/sync/spotify_auth"
    assert authorization_kwargs["state"].client_id == "chosen_app"
    state = response.cookies["spotify_sync_state"]
    assert state == authorization_kwargs["state"].encode()

    response = client.get(f"/subscriptions/sync/spotify_auth?code=the_code&state={state}", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://linkurator.com/subs?imported_subscriptions=3"
    assert spotify_user_auth_client.exchange_code_for_token.call_args.kwargs == {
        "client_id": "chosen_app", "code": "the_code",
        "redirect_uri": "http://testserver/subscriptions/sync/spotify_auth"}
    import_handler.handle.assert_called_once_with(user_id=USER_UUID, access_token="access_token")


def test_sync_spotify_returns_503_when_the_allowlist_is_unavailable(handlers: Handlers) -> None:
    allow_handler = AsyncMock()
    allow_handler.handle.side_effect = SpotifyAllowlistUnavailableError("full")
    handlers.allow_spotify_import_handler = allow_handler
    handlers.spotify_user_auth_client = _spotify_user_auth_client(access_token="access_token")
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/subscriptions/sync/spotify", json=SPOTIFY_ACCOUNT)

    assert response.status_code == 503
    assert "tomorrow" in response.json()["detail"]
    assert "spotify_sync_state" not in response.cookies


def test_sync_spotify_returns_404_when_the_import_is_disabled(handlers: Handlers) -> None:
    handlers.spotify_user_auth_client = None
    handlers.allow_spotify_import_handler = None
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/subscriptions/sync/spotify", json=SPOTIFY_ACCOUNT)

    assert response.status_code == 404


def test_sync_spotify_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.post("/subscriptions/sync/spotify", json=SPOTIFY_ACCOUNT)

    assert response.status_code == 401


def test_sync_spotify_rejects_an_invalid_email(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/subscriptions/sync/spotify", json={"name": "John Doe", "email": "not-an-email"})

    assert response.status_code == 422


def test_sync_spotify_auth_does_not_import_when_the_user_cancels(handlers: Handlers) -> None:
    spotify_user_auth_client = _spotify_user_auth_client(access_token="access_token")
    handlers.spotify_user_auth_client = spotify_user_auth_client
    import_handler = AsyncMock()
    handlers.import_spotify_subscriptions_handler = import_handler
    client = TestClient(create_app_from_handlers(handlers),
                        cookies={"token": "token", "spotify_sync_state": SPOTIFY_STATE})

    response = client.get(f"/subscriptions/sync/spotify_auth?error=access_denied&state={SPOTIFY_STATE}",
                          follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/subscriptions"
    spotify_user_auth_client.exchange_code_for_token.assert_not_called()
    import_handler.handle.assert_not_called()


def test_sync_spotify_auth_does_not_import_when_the_code_cannot_be_exchanged(handlers: Handlers) -> None:
    handlers.spotify_user_auth_client = _spotify_user_auth_client(access_token=None)
    import_handler = AsyncMock()
    handlers.import_spotify_subscriptions_handler = import_handler
    client = TestClient(create_app_from_handlers(handlers),
                        cookies={"token": "token", "spotify_sync_state": SPOTIFY_STATE})

    response = client.get(f"/subscriptions/sync/spotify_auth?code=the_code&state={SPOTIFY_STATE}",
                          follow_redirects=False)

    assert response.status_code == 307
    import_handler.handle.assert_not_called()


@pytest.mark.parametrize("query", ["code=the_code", "code=the_code&state=app:other_nonce"])
def test_sync_spotify_auth_does_not_import_when_the_state_does_not_match_the_cookie(
    handlers: Handlers, query: str,
) -> None:
    spotify_user_auth_client = _spotify_user_auth_client(access_token="access_token")
    handlers.spotify_user_auth_client = spotify_user_auth_client
    import_handler = AsyncMock()
    handlers.import_spotify_subscriptions_handler = import_handler
    client = TestClient(create_app_from_handlers(handlers),
                        cookies={"token": "token", "spotify_sync_state": SPOTIFY_STATE})

    response = client.get(f"/subscriptions/sync/spotify_auth?{query}", follow_redirects=False)

    assert response.status_code == 307
    spotify_user_auth_client.exchange_code_for_token.assert_not_called()
    import_handler.handle.assert_not_called()


def test_sync_spotify_auth_without_authentication_redirects_to_login(handlers: Handlers) -> None:
    import_handler = AsyncMock()
    handlers.import_spotify_subscriptions_handler = import_handler
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get("/subscriptions/sync/spotify_auth?code=the_code", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/login"
    import_handler.handle.assert_not_called()


def test_favorite_topic_returns_201(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/topics/f22b92da-5b90-455f-8141-fb4a37f07805/favorite")
    assert response.status_code == 201
    assert response.content == b""


def test_favorite_non_existing_topic_returns_404(handlers: Handlers) -> None:
    dummy_handler = AsyncMock()
    dummy_handler.handle.side_effect = TopicNotFoundError
    handlers.favorite_topic_handler = dummy_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post("/topics/f22b92da-5b90-455f-8141-fb4a37f07805/favorite")
    assert response.status_code == 404


def test_favorite_topic_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.post("/topics/f22b92da-5b90-455f-8141-fb4a37f07805/favorite")
    assert response.status_code == 401


def test_unfavorite_topic_returns_204(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete("/topics/f22b92da-5b90-455f-8141-fb4a37f07805/favorite")
    assert response.status_code == 204
    assert response.content == b""


def test_unfavorite_topic_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.delete("/topics/f22b92da-5b90-455f-8141-fb4a37f07805/favorite")
    assert response.status_code == 401


def test_get_followed_subscriptions_items_returns_200(handlers: Handlers) -> None:
    sub1 = mock_sub()
    sub2 = mock_sub()
    dummy_handler = AsyncMock(spec=GetFollowedSubscriptionsItemsHandler)
    item1 = Item.new(
        uuid=uuid.UUID("1f897d4d-e4bc-40fb-8b58-5d7168c5c5ac"),
        name="item1",
        description="description1",
        subscription_uuid=sub1.uuid,
        provider="youtube",
        url=utils.parse_url("https://item1.com"),
        thumbnail=utils.parse_url("https://item1.com/thumbnail.png"),
        published_at=datetime.fromtimestamp(0, tz=timezone.utc))
    item2 = Item.new(
        uuid=uuid.UUID("2f897d4d-e4bc-40fb-8b58-5d7168c5c5ad"),
        name="item2",
        description="description2",
        subscription_uuid=sub2.uuid,
        provider="youtube",
        url=utils.parse_url("https://item2.com"),
        thumbnail=utils.parse_url("https://item2.com/thumbnail.png"),
        published_at=datetime.fromtimestamp(1, tz=timezone.utc))

    dummy_handler.handle.return_value = GetFollowedSubscriptionsItemsResponse(
        items=[
            ItemWithInteractions(
                item=item1,
                subscription=sub1,
                interactions=[],
            ),
            ItemWithInteractions(
                item=item2,
                subscription=sub2,
                interactions=[],
            ),
        ],
    )
    handlers.get_followed_subscriptions_items_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/subscriptions/items?created_before_ts=999.0&page_number=0&page_size=10")
    assert response.status_code == 200
    assert len(response.json()["elements"]) == 2
    # Since we have 2 items and page size is 10, there's no next page
    assert response.json()["next_page"] is None
    assert response.json()["previous_page"] is None


def test_get_followed_subscriptions_items_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get("/subscriptions/items")
    assert response.status_code == 401


def test_get_followed_subscriptions_items_parses_query_parameters(handlers: Handlers) -> None:
    dummy_handler = AsyncMock(spec=GetFollowedSubscriptionsItemsHandler)
    dummy_handler.handle.return_value = GetFollowedSubscriptionsItemsResponse(items=[])
    handlers.get_followed_subscriptions_items_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    client.get(
        "/subscriptions/items?"
        "page_number=0&page_size=1&search=test&created_before_ts=0&"
        "max_duration=100&min_duration=10&"
        "include_interactions=without_interactions,recommended,viewed,hidden,discouraged")
    dummy_handler.handle.assert_called_once_with(
        user_id=USER_UUID,
        created_before=datetime.fromtimestamp(0, tz=timezone.utc),
        page_number=0,
        page_size=1,
        text_filter="test",
        min_duration=10,
        max_duration=100,
        include_items_without_interactions=True,
        include_recommended_items=True,
        include_discouraged_items=True,
        include_viewed_items=True,
        include_hidden_items=True,
    )


def test_get_user_chats_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get("/chats")

    assert response.status_code == 401


def test_get_user_chats_passes_pagination_and_search_to_handler(handlers: Handlers) -> None:
    dummy_handler = AsyncMock(spec=GetUserChatsHandler)
    dummy_handler.handle.return_value = [
        mock_chat(user_id=USER_UUID, title="First"),
        mock_chat(user_id=USER_UUID, title="Second"),
    ]
    handlers.get_user_chats_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/chats?page_number=1&page_size=2&search=foo")

    assert response.status_code == 200
    dummy_handler.handle.assert_called_once_with(
        user_id=USER_UUID, page_number=1, page_size=2, title_filter="foo",
    )
    body = response.json()
    assert [chat["title"] for chat in body["elements"]] == ["First", "Second"]
    assert "page_number=2" in body["next_page"]
    assert "search=foo" in body["next_page"]


def test_get_user_chats_ignores_blank_search(handlers: Handlers) -> None:
    dummy_handler = AsyncMock(spec=GetUserChatsHandler)
    dummy_handler.handle.return_value = []
    handlers.get_user_chats_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/chats?search=%20%20")

    assert response.status_code == 200
    dummy_handler.handle.assert_called_once_with(
        user_id=USER_UUID, page_number=0, page_size=20, title_filter=None,
    )
    assert response.json()["next_page"] is None


def test_query_agent_with_scope_passes_domain_scope_to_handler(handlers: Handlers) -> None:
    dummy_query_agent_handler = AsyncMock(spec=QueryAgentHandler)
    handlers.query_agent_handler = dummy_query_agent_handler

    chat_id = uuid.uuid4()
    topic_id = uuid.uuid4()
    scoped_message = mock_chat_message(scope=ChatScope(topic_ids=[topic_id]))
    scoped_chat = mock_chat(uuid=chat_id, user_id=USER_UUID, messages=[scoped_message])

    dummy_get_chat_handler = AsyncMock(spec=GetChatHandler)
    dummy_get_chat_handler.handle.return_value = EnrichedChat(
        chat=scoped_chat,
        enriched_messages=[EnrichedChatMessage(message=scoped_message, items=[], subscriptions=[], topics=[])],
        is_waiting_for_response=False,
    )
    handlers.get_chat_handler = dummy_get_chat_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(
        f"/chats/{chat_id}/messages",
        json={
            "query": "Recommend me something",
            "scope": {"topic_ids": [str(topic_id)]},
        },
    )

    assert response.status_code == 202
    dummy_query_agent_handler.handle.assert_called_once()
    call_kwargs = dummy_query_agent_handler.handle.call_args.kwargs
    assert call_kwargs["scope"] is not None
    assert call_kwargs["scope"].topic_ids == [topic_id]

    body = response.json()
    assert body["messages"][0]["scope"]["topic_ids"] == [str(topic_id)]


def test_query_agent_without_scope_passes_none_to_handler(handlers: Handlers) -> None:
    dummy_query_agent_handler = AsyncMock(spec=QueryAgentHandler)
    handlers.query_agent_handler = dummy_query_agent_handler

    chat_id = uuid.uuid4()
    unscoped_chat = mock_chat(uuid=chat_id, user_id=USER_UUID)

    dummy_get_chat_handler = AsyncMock(spec=GetChatHandler)
    dummy_get_chat_handler.handle.return_value = EnrichedChat(
        chat=unscoped_chat, enriched_messages=[], is_waiting_for_response=False,
    )
    handlers.get_chat_handler = dummy_get_chat_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(f"/chats/{chat_id}/messages", json={"query": "Hello"})

    assert response.status_code == 202
    call_kwargs = dummy_query_agent_handler.handle.call_args.kwargs
    assert call_kwargs["scope"] is None


def test_get_curator_topics_without_authentication_returns_200(handlers: Handlers) -> None:
    curator = mock_user()
    topic = mock_topic(user_uuid=curator.uuid)

    dummy_handler = AsyncMock(spec=GetCuratorTopicsHandler)
    dummy_handler.handle.return_value = GetCuratorTopicsResponse(topics=[topic], curator=curator)
    handlers.get_curator_topics_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers))

    response = client.get(f"/curators/{curator.uuid}/topics")
    assert response.status_code == 200
    topics = response.json()
    assert len(topics) == 1
    assert topics[0]["uuid"] == str(topic.uuid)
    assert topics[0]["followed"] is False
    assert topics[0]["is_owner"] is False


def test_get_curator_suggestions_returns_topics_and_subscriptions(handlers: Handlers) -> None:
    user = mock_user(uuid=USER_UUID)
    curator = mock_user()
    shared_sub = mock_sub()
    candidate_sub = mock_sub()
    curator_topic = mock_topic(user_uuid=curator.uuid, subscription_uuids=[shared_sub.uuid, candidate_sub.uuid])
    user_topic_id = uuid.uuid4()
    user.follow_subscription(shared_sub.uuid)

    dummy_handler = AsyncMock(spec=GetCuratorSuggestionsHandler)
    dummy_handler.handle.return_value = GetCuratorSuggestionsResponse(
        suggestions=SubscriptionSuggestions(
            common_subscription_ids=[shared_sub.uuid],
            topics=[TopicSuggestion(
                topic=curator_topic,
                shared_subscription_ids=[shared_sub.uuid],
                candidate_subscription_ids=[candidate_sub.uuid],
                affinity=0.5,
                matching_user_topic_id=user_topic_id,
            )],
            candidate_scores={candidate_sub.uuid: 0.5},
        ),
        subscriptions=[shared_sub, candidate_sub],
        curator=curator,
        user=user,
    )
    handlers.get_curator_suggestions_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get(f"/curators/{curator.uuid}/suggestions")
    assert response.status_code == 200
    body = response.json()
    assert body["common_subscription_ids"] == [str(shared_sub.uuid)]
    assert body["topics"][0]["topic"]["uuid"] == str(curator_topic.uuid)
    assert body["topics"][0]["candidate_subscription_ids"] == [str(candidate_sub.uuid)]
    assert body["topics"][0]["matching_user_topic_id"] == str(user_topic_id)
    assert body["candidate_scores"] == {str(candidate_sub.uuid): 0.5}
    followed_by_sub = {sub["uuid"]: sub["followed"] for sub in body["subscriptions"]}
    assert followed_by_sub == {str(shared_sub.uuid): True, str(candidate_sub.uuid): False}


def test_get_curator_suggestions_without_authentication_returns_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    response = client.get(f"/curators/{uuid.uuid4()}/suggestions")
    assert response.status_code == 401


def test_get_curator_suggestions_for_unknown_curator_returns_404(handlers: Handlers) -> None:
    curator_id = uuid.uuid4()
    dummy_handler = AsyncMock(spec=GetCuratorSuggestionsHandler)
    dummy_handler.handle.side_effect = UserNotFoundError(curator_id)
    handlers.get_curator_suggestions_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get(f"/curators/{curator_id}/suggestions")
    assert response.status_code == 404


def test_get_notifications_returns_curator_and_item(handlers: Handlers) -> None:
    notification = mock_notification(user_id=USER_UUID)
    dummy_handler = AsyncMock(spec=GetUserNotificationsHandler)
    dummy_handler.handle.return_value = [notification]
    handlers.get_user_notifications_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/notifications?page_number=0&page_size=1")
    assert response.status_code == 200
    elements = response.json()["elements"]
    assert len(elements) == 1
    assert elements[0]["id"] == str(notification.uuid)
    assert elements[0]["type"] == "curator_recommended_item"
    assert elements[0]["curator"] == {
        "id": str(notification.curator.uuid),
        "username": notification.curator.username,
        "avatar_url": str(notification.curator.avatar_url),
    }
    assert elements[0]["item"] == {
        "id": str(notification.item.uuid),
        "name": notification.item.name,
        "url": str(notification.item.url),
        "thumbnail": str(notification.item.thumbnail),
        "duration": notification.item.duration,
        "published_at": notification.item.published_at.isoformat(),
        "subscription": {
            "id": str(notification.item.subscription.uuid),
            "name": notification.item.subscription.name,
            "thumbnail": str(notification.item.subscription.thumbnail),
            "provider": notification.item.subscription.provider,
        },
    }
    assert elements[0]["read"] is False
    assert response.json()["next_page"] is not None
    dummy_handler.handle.assert_called_once_with(user_id=USER_UUID, page_number=0, page_size=1)


def test_count_unread_notifications(handlers: Handlers) -> None:
    dummy_handler = AsyncMock(spec=CountUnreadNotificationsHandler)
    dummy_handler.handle.return_value = 3
    handlers.count_unread_notifications_handler = dummy_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/notifications/unread/count")
    assert response.status_code == 200
    assert response.json() == {"count": 3}


def test_mark_all_notifications_as_read(handlers: Handlers) -> None:
    mark_all_handler = AsyncMock(spec=MarkAllNotificationsAsReadHandler)
    handlers.mark_all_notifications_as_read_handler = mark_all_handler

    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    assert client.post("/notifications/read").status_code == 204
    mark_all_handler.handle.assert_called_once_with(USER_UUID)


def test_notifications_without_authentication_return_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    assert client.get("/notifications").status_code == 401
    assert client.get("/notifications/unread/count").status_code == 401
    assert client.post("/notifications/read").status_code == 401


def test_sync_youtube_auth_redirects_with_the_number_of_imported_subscriptions(handlers: Handlers) -> None:
    google_youtube_client = MagicMock()
    google_youtube_client.validate_code = AsyncMock(return_value=MagicMock(access_token="access_token"))
    handlers.google_youtube_client = google_youtube_client
    update_handler = AsyncMock()
    update_handler.handle.return_value = 5
    handlers.update_youtube_user_subscriptions_handler = update_handler
    client = TestClient(create_app_from_handlers(handlers),
                        cookies={"token": "token", "redirect_uri_youtube_sync": "https://linkurator.com/subs?a=b"})

    response = client.get("/subscriptions/sync/youtube_auth?code=the_code", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "https://linkurator.com/subs?a=b&imported_subscriptions=5"
    update_handler.handle.assert_called_once_with(user_id=USER_UUID, access_token="access_token")


def test_user_profile_includes_whether_the_user_is_admin(handlers: Handlers) -> None:
    get_user_profile_handler = AsyncMock(spec=GetUserProfileHandler)
    get_user_profile_handler.handle.return_value = mock_user(uuid=USER_UUID, is_admin=True)
    handlers.get_user_profile_handler = get_user_profile_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/profile")

    assert response.status_code == 200
    assert response.json()["is_admin"] is True


def test_admin_statistics_are_returned_to_admins(handlers: Handlers) -> None:
    get_platform_statistics_handler = AsyncMock(spec=GetPlatformStatisticsHandler)
    get_platform_statistics_handler.handle.return_value = PlatformStatistics(
        users=UserPlatformStatistics(registered=3, active=1),
        subscriptions=SubscriptionsPlatformStatistics(total=4, per_provider={"youtube": 4}),
        items=ItemsPlatformStatistics(total=10, per_provider={"youtube": 10}),
    )
    handlers.get_platform_statistics = get_platform_statistics_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/admin/statistics")

    assert response.status_code == 200
    assert response.json() == {
        "users": {"registered": 3, "active": 1},
        "subscriptions": {"total": 4, "per_provider": {"youtube": 4}},
        "items": {"total": 10, "per_provider": {"youtube": 10}},
    }
    get_platform_statistics_handler.handle.assert_called_once_with(admin_id=USER_UUID)


def test_statistics_with_the_api_credentials_do_not_require_an_admin(handlers: Handlers) -> None:
    get_platform_statistics_handler = AsyncMock(spec=GetPlatformStatisticsHandler)
    get_platform_statistics_handler.handle.return_value = PlatformStatistics(
        users=UserPlatformStatistics(registered=3, active=1),
        subscriptions=SubscriptionsPlatformStatistics(total=4, per_provider={"youtube": 4}),
        items=ItemsPlatformStatistics(total=10, per_provider={"youtube": 10}),
    )
    handlers.get_platform_statistics = get_platform_statistics_handler
    app = create_app_from_handlers(handlers)
    app.dependency_overrides[check_basic_auth] = lambda: None
    client = TestClient(app)

    response = client.get("/statistics")

    assert response.status_code == 200
    get_platform_statistics_handler.handle.assert_called_once_with(admin_id=None)


def test_admin_endpoints_return_403_to_non_admins(handlers: Handlers) -> None:
    handlers.get_platform_statistics = AsyncMock(spec=GetPlatformStatisticsHandler)
    handlers.get_platform_statistics.handle.side_effect = UserIsNotAdminError()
    handlers.search_users_handler = AsyncMock(spec=SearchUsersHandler)
    handlers.search_users_handler.handle.side_effect = UserIsNotAdminError()
    handlers.get_admins_handler = AsyncMock(spec=GetAdminsHandler)
    handlers.get_admins_handler.handle.side_effect = UserIsNotAdminError()
    handlers.grant_admin_handler = AsyncMock(spec=GrantAdminHandler)
    handlers.grant_admin_handler.handle.side_effect = UserIsNotAdminError()
    handlers.revoke_admin_handler = AsyncMock(spec=RevokeAdminHandler)
    handlers.revoke_admin_handler.handle.side_effect = UserIsNotAdminError()
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    assert client.get("/admin/statistics").status_code == 403
    assert client.get("/admin/users?username=john").status_code == 403
    assert client.get("/admin/admins").status_code == 403
    assert client.post(f"/admin/admins/{uuid.uuid4()}").status_code == 403
    assert client.delete(f"/admin/admins/{uuid.uuid4()}").status_code == 403


def test_admin_endpoints_without_authentication_return_401(handlers: Handlers) -> None:
    client = TestClient(create_app_from_handlers(handlers))

    assert client.get("/admin/statistics").status_code == 401
    assert client.get("/admin/users?username=john").status_code == 401
    assert client.get("/admin/admins").status_code == 401
    assert client.post(f"/admin/admins/{uuid.uuid4()}").status_code == 401
    assert client.delete(f"/admin/admins/{uuid.uuid4()}").status_code == 401


def test_admin_searches_users(handlers: Handlers) -> None:
    found_user = mock_user(username=Username("john"))
    search_users_handler = AsyncMock(spec=SearchUsersHandler)
    search_users_handler.handle.return_value = [found_user]
    handlers.search_users_handler = search_users_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/admin/users?username=jo")

    assert response.status_code == 200
    assert [user["uuid"] for user in response.json()] == [str(found_user.uuid)]
    assert response.json()[0]["is_admin"] is False
    search_users_handler.handle.assert_called_once_with(admin_id=USER_UUID, username_part="jo")


def test_admin_gets_the_admins(handlers: Handlers) -> None:
    admin = mock_user(uuid=USER_UUID, is_admin=True)
    get_admins_handler = AsyncMock(spec=GetAdminsHandler)
    get_admins_handler.handle.return_value = [admin]
    handlers.get_admins_handler = get_admins_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.get("/admin/admins")

    assert response.status_code == 200
    assert [user["uuid"] for user in response.json()] == [str(USER_UUID)]
    assert response.json()[0]["is_admin"] is True


def test_admin_grants_admin_to_a_user(handlers: Handlers) -> None:
    user_id = uuid.uuid4()
    grant_admin_handler = AsyncMock(spec=GrantAdminHandler)
    handlers.grant_admin_handler = grant_admin_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.post(f"/admin/admins/{user_id}")

    assert response.status_code == 204
    grant_admin_handler.handle.assert_called_once_with(admin_id=USER_UUID, user_id=user_id)


def test_granting_admin_to_unknown_user_returns_404(handlers: Handlers) -> None:
    grant_admin_handler = AsyncMock(spec=GrantAdminHandler)
    grant_admin_handler.handle.side_effect = UserNotFoundError()
    handlers.grant_admin_handler = grant_admin_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    assert client.post(f"/admin/admins/{uuid.uuid4()}").status_code == 404


def test_admin_revokes_admin_from_a_user(handlers: Handlers) -> None:
    user_id = uuid.uuid4()
    revoke_admin_handler = AsyncMock(spec=RevokeAdminHandler)
    handlers.revoke_admin_handler = revoke_admin_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    response = client.delete(f"/admin/admins/{user_id}")

    assert response.status_code == 204
    revoke_admin_handler.handle.assert_called_once_with(admin_id=USER_UUID, user_id=user_id)


def test_revoking_the_last_admin_returns_409(handlers: Handlers) -> None:
    revoke_admin_handler = AsyncMock(spec=RevokeAdminHandler)
    revoke_admin_handler.handle.side_effect = LastAdminError()
    handlers.revoke_admin_handler = revoke_admin_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    assert client.delete(f"/admin/admins/{USER_UUID}").status_code == 409


def test_revoking_admin_from_unknown_user_returns_404(handlers: Handlers) -> None:
    revoke_admin_handler = AsyncMock(spec=RevokeAdminHandler)
    revoke_admin_handler.handle.side_effect = UserNotFoundError()
    handlers.revoke_admin_handler = revoke_admin_handler
    client = TestClient(create_app_from_handlers(handlers), cookies={"token": "token"})

    assert client.delete(f"/admin/admins/{uuid.uuid4()}").status_code == 404
