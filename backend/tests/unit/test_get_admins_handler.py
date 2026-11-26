from uuid import uuid4

import pytest

from linkurator_core.application.admin.get_admins_handler import GetAdminsHandler
from linkurator_core.domain.common.exceptions import UserNotFoundError
from linkurator_core.domain.common.mock_factory import mock_user
from linkurator_core.infrastructure.in_memory.user_repository import InMemoryUserRepository


@pytest.mark.asyncio()
async def test_admin_gets_all_the_admins() -> None:
    user_repository = InMemoryUserRepository()
    admin = mock_user(is_admin=True)
    other_admin = mock_user(is_admin=True)
    regular_user = mock_user(is_admin=False)
    for user in [admin, other_admin, regular_user]:
        await user_repository.add(user)
    handler = GetAdminsHandler(user_repository=user_repository)

    admins = await handler.handle(admin_id=admin.uuid)

    assert {user.uuid for user in admins} == {admin.uuid, other_admin.uuid}


@pytest.mark.asyncio()
async def test_unknown_user_cannot_get_the_admins() -> None:
    handler = GetAdminsHandler(user_repository=InMemoryUserRepository())

    with pytest.raises(UserNotFoundError):
        await handler.handle(admin_id=uuid4())
