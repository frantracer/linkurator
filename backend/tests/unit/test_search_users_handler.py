import pytest

from linkurator_core.application.admin.search_users_handler import MAX_SEARCH_RESULTS, SearchUsersHandler
from linkurator_core.domain.common.exceptions import UserIsNotAdminError
from linkurator_core.domain.common.mock_factory import mock_user
from linkurator_core.domain.users.user import Username
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


@pytest.mark.asyncio()
async def test_admin_searches_users_by_username_sorted_alphabetically() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True, username=Username("admin"))
    bob = mock_user(username=Username("bob_smith"))
    alice = mock_user(username=Username("alice_smith"))
    carol = mock_user(username=Username("carol"))
    for user in [admin, bob, alice, carol]:
        await user_repository.add(user)
    handler = SearchUsersHandler(user_repository=user_repository)

    users = await handler.handle(admin_id=admin.uuid, username_part="smith")

    assert [user.uuid for user in users] == [alice.uuid, bob.uuid]


@pytest.mark.asyncio()
async def test_search_users_results_are_limited() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True, username=Username("admin"))
    await user_repository.add(admin)
    for index in range(MAX_SEARCH_RESULTS + 5):
        await user_repository.add(mock_user(username=Username(f"user{index:03d}")))
    handler = SearchUsersHandler(user_repository=user_repository)

    users = await handler.handle(admin_id=admin.uuid, username_part="user")

    assert len(users) == MAX_SEARCH_RESULTS


@pytest.mark.asyncio()
async def test_non_admin_cannot_search_users() -> None:
    user_repository = InMemoryUserRepository()
    user = mock_user(is_admin=False)
    await user_repository.add(user)
    handler = SearchUsersHandler(user_repository=user_repository)

    with pytest.raises(UserIsNotAdminError):
        await handler.handle(admin_id=user.uuid, username_part="user")
