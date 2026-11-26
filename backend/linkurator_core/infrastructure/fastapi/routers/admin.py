from __future__ import annotations

from typing import Any, Callable, Coroutine
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status

from linkurator_core.application.admin.get_admins_handler import GetAdminsHandler
from linkurator_core.application.admin.grant_admin_handler import GrantAdminHandler
from linkurator_core.application.admin.revoke_admin_handler import RevokeAdminHandler
from linkurator_core.application.admin.search_users_handler import SearchUsersHandler
from linkurator_core.application.statistics.get_platform_statistics import (
    GetPlatformStatisticsHandler,
    PlatformStatistics,
)
from linkurator_core.domain.common.exceptions import LastAdminError, UserIsNotAdminError, UserNotFoundError
from linkurator_core.domain.users.session import Session
from linkurator_core.infrastructure.fastapi.models import default_responses
from linkurator_core.infrastructure.fastapi.models.default_responses import EmptyResponse
from linkurator_core.infrastructure.fastapi.models.profile import ProfileSchema

ONLY_ADMINS_MESSAGE = "Only administrators can access this resource"


def get_router(
        get_session: Callable[[Request], Coroutine[Any, Any, Session | None]],
        get_platform_statistics_handler: GetPlatformStatisticsHandler,
        search_users_handler: SearchUsersHandler,
        get_admins_handler: GetAdminsHandler,
        grant_admin_handler: GrantAdminHandler,
        revoke_admin_handler: RevokeAdminHandler,
) -> APIRouter:
    router = APIRouter()

    @router.get("/statistics",
                responses={
                    status.HTTP_401_UNAUTHORIZED: {"model": None},
                    status.HTTP_403_FORBIDDEN: {"model": None},
                })
    async def get_statistics(
            session: Session | None = Depends(get_session),
    ) -> PlatformStatistics:
        if session is None:
            raise default_responses.not_authenticated()

        try:
            return await get_platform_statistics_handler.handle(admin_id=session.user_id)
        except UserIsNotAdminError as error:
            raise default_responses.forbidden(ONLY_ADMINS_MESSAGE) from error

    @router.get("/users",
                responses={
                    status.HTTP_401_UNAUTHORIZED: {"model": None},
                    status.HTTP_403_FORBIDDEN: {"model": None},
                })
    async def search_users(
            username: str,
            session: Session | None = Depends(get_session),
    ) -> list[ProfileSchema]:
        if session is None:
            raise default_responses.not_authenticated()

        try:
            users = await search_users_handler.handle(admin_id=session.user_id, username_part=username)
        except UserIsNotAdminError as error:
            raise default_responses.forbidden(ONLY_ADMINS_MESSAGE) from error
        return [ProfileSchema.from_domain_user(user) for user in users]

    @router.get("/admins",
                responses={
                    status.HTTP_401_UNAUTHORIZED: {"model": None},
                    status.HTTP_403_FORBIDDEN: {"model": None},
                })
    async def get_admins(
            session: Session | None = Depends(get_session),
    ) -> list[ProfileSchema]:
        if session is None:
            raise default_responses.not_authenticated()

        try:
            admins = await get_admins_handler.handle(admin_id=session.user_id)
        except UserIsNotAdminError as error:
            raise default_responses.forbidden(ONLY_ADMINS_MESSAGE) from error
        return [ProfileSchema.from_domain_user(admin) for admin in admins]

    @router.post("/admins/{user_id}",
                 status_code=status.HTTP_204_NO_CONTENT,
                 responses={
                     status.HTTP_401_UNAUTHORIZED: {"model": None},
                     status.HTTP_403_FORBIDDEN: {"model": None},
                     status.HTTP_404_NOT_FOUND: {"model": None},
                 })
    async def grant_admin(
            user_id: UUID,
            session: Session | None = Depends(get_session),
    ) -> EmptyResponse:
        if session is None:
            raise default_responses.not_authenticated()

        try:
            await grant_admin_handler.handle(admin_id=session.user_id, user_id=user_id)
        except UserIsNotAdminError as error:
            raise default_responses.forbidden(ONLY_ADMINS_MESSAGE) from error
        except UserNotFoundError as error:
            msg = "User not found"
            raise default_responses.not_found(msg) from error
        return EmptyResponse()

    @router.delete("/admins/{user_id}",
                   status_code=status.HTTP_204_NO_CONTENT,
                   responses={
                       status.HTTP_401_UNAUTHORIZED: {"model": None},
                       status.HTTP_403_FORBIDDEN: {"model": None},
                       status.HTTP_404_NOT_FOUND: {"model": None},
                       status.HTTP_409_CONFLICT: {"model": None},
                   })
    async def revoke_admin(
            user_id: UUID,
            session: Session | None = Depends(get_session),
    ) -> EmptyResponse:
        if session is None:
            raise default_responses.not_authenticated()

        try:
            await revoke_admin_handler.handle(admin_id=session.user_id, user_id=user_id)
        except UserIsNotAdminError as error:
            raise default_responses.forbidden(ONLY_ADMINS_MESSAGE) from error
        except UserNotFoundError as error:
            msg = "User not found"
            raise default_responses.not_found(msg) from error
        except LastAdminError as error:
            msg = "The platform must have at least one administrator"
            raise default_responses.conflict(msg) from error
        return EmptyResponse()

    return router
