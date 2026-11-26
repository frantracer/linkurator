from uuid import uuid4

import pytest

from linkurator_core.application.admin.grant_admin_handler import GrantAdminHandler
from linkurator_core.domain.common.exceptions import UserIsNotAdminError, UserNotFoundError
from linkurator_core.domain.common.mock_factory import mock_user
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


@pytest.mark.asyncio()
async def test_admin_makes_another_user_admin() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    user = mock_user(is_admin=False)
    await user_repository.add(admin)
    await user_repository.add(user)
    handler = GrantAdminHandler(user_repository=user_repository)

    await handler.handle(admin_id=admin.uuid, user_id=user.uuid)

    updated_user = await user_repository.get(user.uuid)
    assert updated_user is not None
    assert updated_user.is_admin


@pytest.mark.asyncio()
async def test_non_admin_cannot_make_users_admin() -> None:
    user_repository = InMemoryUserRepository()
    requester = mock_user(is_admin=False)
    user = mock_user(is_admin=False)
    await user_repository.add(requester)
    await user_repository.add(user)
    handler = GrantAdminHandler(user_repository=user_repository)

    with pytest.raises(UserIsNotAdminError):
        await handler.handle(admin_id=requester.uuid, user_id=user.uuid)

    unchanged_user = await user_repository.get(user.uuid)
    assert unchanged_user is not None
    assert not unchanged_user.is_admin


@pytest.mark.asyncio()
async def test_granting_admin_to_unknown_user_raises_not_found() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    await user_repository.add(admin)
    handler = GrantAdminHandler(user_repository=user_repository)

    with pytest.raises(UserNotFoundError):
        await handler.handle(admin_id=admin.uuid, user_id=uuid4())
