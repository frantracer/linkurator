from __future__ import annotations

from psycopg import AsyncConnection
from psycopg.rows import TupleRow

from linkurator_core.infrastructure.postgres.migrations.base import BaseMigration


class Migration(BaseMigration):
    async def upgrade(self, conn: AsyncConnection[TupleRow]) -> None:
        await conn.execute("""
            UPDATE users SET is_admin = TRUE
            WHERE uuid = (SELECT uuid FROM users ORDER BY created_at LIMIT 1)
            AND NOT EXISTS (SELECT 1 FROM users WHERE is_admin)
        """)
