import abc
import datetime
from typing import List, Optional
from uuid import UUID

from linkurator_core.domain.common.exceptions import UserNotFoundError
from linkurator_core.domain.users.user import User, Username


class EmailAlreadyInUse(Exception):
    pass


class UserRepository(abc.ABC):
    async def register(self, user: User) -> None:
        if await self.count_registered_users() == 0:
            user.is_admin = True
        await self.add(user)

    async def ensure_admin(self, user_id: UUID) -> None:
        user = await self.get(user_id)
        if user is None:
            raise UserNotFoundError(user_id)
        user.ensure_is_admin()

    @abc.abstractmethod
    async def add(self, user: User) -> None: ...

    @abc.abstractmethod
    async def get(self, user_id: UUID) -> Optional[User]: ...

    @abc.abstractmethod
    async def get_all(self) -> List[User]: ...

    @abc.abstractmethod
    async def get_by_email(self, email: str) -> Optional[User]: ...

    @abc.abstractmethod
    async def get_by_username(self, username: Username) -> Optional[User]: ...

    @abc.abstractmethod
    async def delete(self, user_id: UUID) -> None: ...

    @abc.abstractmethod
    async def delete_all(self) -> None: ...

    @abc.abstractmethod
    async def update(self, user: User) -> None: ...

    @abc.abstractmethod
    async def find_latest_scan_before(self, timestamp: datetime.datetime) -> List[User]: ...

    @abc.abstractmethod
    async def find_users_subscribed_to_subscription(self, subscription_id: UUID) -> List[User]: ...

    @abc.abstractmethod
    async def find_followers_of_curator(self, curator_id: UUID) -> List[User]: ...

    @abc.abstractmethod
    async def count_registered_users(self) -> int: ...

    @abc.abstractmethod
    async def count_active_users(self) -> int: ...

    @abc.abstractmethod
    async def search_by_username(self, username_part: str, limit: Optional[int] = None) -> List[User]: ...

    @abc.abstractmethod
    async def find_admins(self) -> List[User]: ...
