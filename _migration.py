"""
数据迁移模块
"""

from zhenxun.services.log import logger


async def run_migration():
    """运行数据迁移"""
    from tortoise import Tortoise

    if not Tortoise._inited:
        logger.warning("数据库未初始化，跳过迁移")
        return

    conn = Tortoise.get_connection("default")

    logger.info("开始 galgame 插件数据迁移...")

    await _migrate_daily_tasks_schema(conn)
    await _migrate_galgame_users_schema(conn)
    await _migrate_achievements_schema(conn)
    await _migrate_personas_schema(conn)
    await _migrate_memories_schema(conn)
    await _migrate_affinity_logs_schema(conn)
    await _create_indexes(conn)

    logger.info("galgame 插件数据迁移完成!")


async def _migrate_daily_tasks_schema(conn):
    """迁移 DailyTask 结构 - 删除 group_id"""
    try:
        await conn.execute_query(
            """ALTER TABLE galgame_daily_tasks
               DROP CONSTRAINT IF EXISTS uid_galgame_dai_player__7e8547"""
        )
        await conn.execute_query(
            """ALTER TABLE galgame_daily_tasks
               DROP CONSTRAINT IF EXISTS
               galgame_daily_tasks_player_id_group_id_task_date_key"""
        )
        await conn.execute_query(
            "ALTER TABLE galgame_daily_tasks DROP COLUMN IF EXISTS group_id"
        )
        await conn.execute_query(
            """DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'galgame_daily_tasks_player_id_task_date_key'
                ) THEN
                    ALTER TABLE galgame_daily_tasks
                    ADD CONSTRAINT galgame_daily_tasks_player_id_task_date_key
                    UNIQUE (player_id, task_date);
                END IF;
            END $$;"""
        )
        logger.info("DailyTask 结构迁移完成")
    except Exception as e:
        logger.warning(f"DailyTask 结构迁移警告: {e}")


async def _migrate_galgame_users_schema(conn):
    """迁移 GalgameUser 结构 - 删除 group_id"""
    try:
        result = await conn.execute_query(
            """SELECT column_name FROM information_schema.columns
               WHERE table_name = 'galgame_users' AND column_name = 'group_id'"""
        )
        if isinstance(result, tuple):
            result = result[1]
        if result:
            await conn.execute_query(
                "ALTER TABLE galgame_users DROP COLUMN IF EXISTS group_id"
            )
            logger.info("GalgameUser 结构迁移完成")
    except Exception as e:
        logger.warning(f"GalgameUser 结构迁移警告: {e}")


async def _migrate_achievements_schema(conn):
    """迁移 Achievement 结构 - 删除 group_id"""
    try:
        result = await conn.execute_query(
            """SELECT column_name FROM information_schema.columns
               WHERE table_name = 'galgame_achievements' AND column_name = 'group_id'"""
        )
        if isinstance(result, tuple):
            result = result[1]
        if result:
            await conn.execute_query(
                "ALTER TABLE galgame_achievements DROP COLUMN IF EXISTS group_id"
            )
            logger.info("Achievement 结构迁移完成")
    except Exception as e:
        logger.warning(f"Achievement 结构迁移警告: {e}")


async def _migrate_personas_schema(conn):
    """迁移 UserPersona 结构 - 删除 group_id"""
    try:
        result = await conn.execute_query(
            """SELECT column_name FROM information_schema.columns
               WHERE table_name = 'galgame_personas' AND column_name = 'group_id'"""
        )
        if isinstance(result, tuple):
            result = result[1]
        if result:
            await conn.execute_query(
                "ALTER TABLE galgame_personas DROP COLUMN IF EXISTS group_id"
            )
            logger.info("UserPersona 结构迁移完成")
    except Exception as e:
        logger.warning(f"UserPersona 结构迁移警告: {e}")


async def _migrate_memories_schema(conn):
    """迁移 UserMemory 结构 - 删除 group_id"""
    try:
        result = await conn.execute_query(
            """SELECT column_name FROM information_schema.columns
               WHERE table_name = 'galgame_memories' AND column_name = 'group_id'"""
        )
        if isinstance(result, tuple):
            result = result[1]
        if result:
            await conn.execute_query(
                "ALTER TABLE galgame_memories DROP COLUMN IF EXISTS group_id"
            )
            logger.info("UserMemory 结构迁移完成")
    except Exception as e:
        logger.warning(f"UserMemory 结构迁移警告: {e}")


async def _migrate_affinity_logs_schema(conn):
    """迁移 AffinityLog 结构 - 删除 group_id"""
    try:
        result = await conn.execute_query(
            """SELECT column_name FROM information_schema.columns
               WHERE table_name = 'galgame_affinity_logs'
               AND column_name = 'group_id'"""
        )
        if isinstance(result, tuple):
            result = result[1]
        if result:
            await conn.execute_query(
                "ALTER TABLE galgame_affinity_logs DROP COLUMN IF EXISTS group_id"
            )
            logger.info("AffinityLog 结构迁移完成")
    except Exception as e:
        logger.warning(f"AffinityLog 结构迁移警告: {e}")


async def _create_indexes(conn):
    """创建常用查询索引"""
    indexes = [
        ("galgame_users", "player_id", "idx_galgame_users_player_id"),
        ("galgame_users", "status", "idx_galgame_users_status"),
        ("galgame_users", "user_id", "idx_galgame_users_user_id"),
        ("galgame_daily_tasks", "player_id", "idx_galgame_daily_tasks_player_id"),
        ("galgame_achievements", "player_id", "idx_galgame_achievements_player_id"),
        ("galgame_memories", "user_id", "idx_galgame_memories_user_id"),
        ("galgame_memories", "player_id", "idx_galgame_memories_player_id"),
    ]

    for table, column, index_name in indexes:
        try:
            await conn.execute_query(
                f"""DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_indexes WHERE indexname = '{index_name}'
                    ) THEN
                        CREATE INDEX {index_name} ON {table}({column});
                    END IF;
                END $$;"""
            )
        except Exception as e:
            logger.warning(f"创建索引 {index_name} 警告: {e}")

    logger.info("数据库索引创建完成")
