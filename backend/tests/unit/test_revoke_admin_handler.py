from uuid import uuid4

import pytest

from linkurator_core.application.admin.revoke_admin_handler import RevokeAdminHandler
from linkurator_core.domain.common.exceptions import LastAdminError, UserIsNotAdminError, UserNotFoundError
from linkurator_core.domain.common.mock_factory import mock_user
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


@pytest.mark.asyncio()
async def test_admin_removes_admin_privileges_from_another_admin() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    other_admin = mock_user(is_admin=True)
    await user_repository.add(admin)
    await user_repository.add(other_admin)
    handler = RevokeAdminHandler(user_repository=user_repository)

    await handler.handle(admin_id=admin.uuid, user_id=other_admin.uuid)

    updated_user = await user_repository.get(other_admin.uuid)
    assert updated_user is not None
    assert not updated_user.is_admin


@pytest.mark.asyncio()
async def test_admin_removes_its_own_privileges_when_another_admin_remains() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    await user_repository.add(admin)
    await user_repository.add(mock_user(is_admin=True))
    handler = RevokeAdminHandler(user_repository=user_repository)

    await handler.handle(admin_id=admin.uuid, user_id=admin.uuid)

    updated_admin = await user_repository.get(admin.uuid)
    assert updated_admin is not None
    assert not updated_admin.is_admin


@pytest.mark.asyncio()
async def test_the_last_admin_cannot_lose_its_privileges() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    await user_repository.add(admin)
    handler = RevokeAdminHandler(user_repository=user_repository)

    with pytest.raises(LastAdminError):
        await handler.handle(admin_id=admin.uuid, user_id=admin.uuid)

    unchanged_admin = await user_repository.get(admin.uuid)
    assert unchanged_admin is not None
    assert unchanged_admin.is_admin


@pytest.mark.asyncio()
async def test_revoking_admin_from_a_regular_user_does_nothing() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    user = mock_user(is_admin=False)
    await user_repository.add(admin)
    await user_repository.add(user)
    handler = RevokeAdminHandler(user_repository=user_repository)

    await handler.handle(admin_id=admin.uuid, user_id=user.uuid)

    unchanged_user = await user_repository.get(user.uuid)
    assert unchanged_user is not None
    assert not unchanged_user.is_admin


@pytest.mark.asyncio()
async def test_non_admin_cannot_revoke_admin_privileges() -> None:
    user_repository = InMemoryUserRepository()
    requester = mock_user(is_admin=False)
    admin = mock_user(is_admin=True)
    await user_repository.add(requester)
    await user_repository.add(admin)
    handler = RevokeAdminHandler(user_repository=user_repository)

    with pytest.raises(UserIsNotAdminError):
        await handler.handle(admin_id=requester.uuid, user_id=admin.uuid)


@pytest.mark.asyncio()
async def test_revoking_admin_from_unknown_user_raises_not_found() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    await user_repository.add(admin)
    handler = RevokeAdminHandler(user_repository=user_repository)

    with pytest.raises(UserNotFoundError):
        await handler.handle(admin_id=admin.uuid, user_id=uuid4())
