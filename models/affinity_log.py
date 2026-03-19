# pyright: reportIncompatibleVariableOverride=false
from datetime import datetime
from typing import ClassVar

from tortoise import fields

from zhenxun.services.db_context import Model


class AffinityLog(Model):
    """好感度变化日志

    注意：全局同步，不再按群区分
    """

    id = fields.IntField(pk=True)
    user_id = fields.CharField(255, description="被攻略的用户ID")
    player_id = fields.CharField(255, description="攻略者ID")

    change = fields.DecimalField(10, 3, description="好感度变化值")
    reason = fields.CharField(255, description="变化原因")
    old_value = fields.DecimalField(10, 3, description="变化前的值")
    new_value = fields.DecimalField(10, 3, description="变化后的值")

    create_time = fields.DatetimeField(auto_now_add=True, description="创建时间")

    class Meta:
        table = "galgame_affinity_logs"
        indexes: ClassVar[list] = [("user_id", "player_id", "create_time")]

    @classmethod
    async def create_log(
        cls,
        user_id: str,
        player_id: str,
        change: float,
        reason: str,
        old_value: float,
        new_value: float,
    ) -> "AffinityLog":
        """创建好感度变化日志"""
        return await cls.create(
            user_id=user_id,
            player_id=player_id,
            change=change,
            reason=reason,
            old_value=old_value,
            new_value=new_value,
        )

    @classmethod
    async def get_recent_logs(
        cls,
        user_id: str,
        player_id: str,
        limit: int = 20,
    ) -> list["AffinityLog"]:
        """获取最近的好感度变化日志"""
        return list(
            await cls.filter(user_id=user_id, player_id=player_id)
            .order_by("-create_time")
            .limit(limit)
        )

    @classmethod
    async def get_logs_by_date(
        cls,
        user_id: str,
        player_id: str,
        date: datetime,
    ) -> list["AffinityLog"]:
        """获取指定日期的好感度变化日志"""
        return list(
            await cls.filter(
                user_id=user_id,
                player_id=player_id,
                create_time__date=date.date(),
            ).order_by("-create_time")
        )

    def __str__(self) -> str:
        return (
            f"AffinityLog(user={self.user_id}, player={self.player_id}, "
            f"change={self.change}, reason={self.reason})"
        )
