# pyright: reportIncompatibleVariableOverride=false
from datetime import datetime

from tortoise import fields

from zhenxun.services.db_context import Model


class GalgameUser(Model):
    """攻略用户数据

    注意：所有数据全局同步，不再按群区分
    user_id: 被攻略的用户ID
    player_id: 攻略者ID
    唯一约束: (user_id, player_id)
    """

    id = fields.IntField(pk=True)
    user_id = fields.CharField(255, description="被攻略的用户ID")
    player_id = fields.CharField(255, description="攻略者ID")

    affinity = fields.DecimalField(10, 3, default=0, description="好感度 -500~1000")
    mood = fields.DecimalField(10, 3, default=50, description="心情 0-100")
    trust = fields.DecimalField(10, 3, default=0, description="信任度 0-100")
    intimacy = fields.DecimalField(10, 3, default=0, description="亲密度 0-100")

    status = fields.CharField(50, default="stranger", description="关系状态")
    route = fields.CharField(50, null=True, description="攻略路线")

    interaction_count = fields.IntField(default=0, description="交互次数")
    gift_count = fields.IntField(default=0, description="送礼次数")
    event_count = fields.IntField(default=0, description="触发事件次数")

    first_meet = fields.DatetimeField(auto_now_add=True, description="初次相遇时间")
    last_interaction = fields.DatetimeField(null=True, description="最后交互时间")

    class Meta:
        table = "galgame_users"
        unique_together = ("user_id", "player_id")

    @classmethod
    async def get_or_create_relation(
        cls, user_id: str, player_id: str
    ) -> tuple["GalgameUser", bool]:
        """获取或创建攻略关系"""
        return await cls.get_or_create(user_id=user_id, player_id=player_id)

    @classmethod
    async def get_player_targets(
        cls, player_id: str, limit: int = 10
    ) -> list["GalgameUser"]:
        """获取玩家的全部攻略目标列表（跨群）"""
        return list(
            await cls.filter(player_id=player_id).order_by("-affinity").limit(limit)
        )

    @classmethod
    async def get_user_admirers(
        cls, user_id: str, limit: int = 10
    ) -> list["GalgameUser"]:
        """获取用户的全部攻略者列表（跨群）"""
        return list(
            await cls.filter(user_id=user_id).order_by("-affinity").limit(limit)
        )

    async def update_interaction(self):
        """更新交互统计"""
        self.interaction_count += 1
        self.last_interaction = datetime.now()
        await self.save(update_fields=["interaction_count", "last_interaction"])

    def get_status_name(self) -> str:
        """获取状态中文名"""
        status_map = {
            "hatred": "厌恶",
            "dislike": "讨厌",
            "uncomfortable": "反感",
            "awkward": "尴尬",
            "stranger": "陌生人",
            "acquaintance": "相识",
            "friend": "朋友",
            "close": "亲密",
            "lover": "恋人",
            "soulmate": "灵魂伴侣",
        }
        return status_map.get(self.status, self.status or "未知")

    def __str__(self) -> str:
        return (
            f"GalgameUser(user={self.user_id}, player={self.player_id}, "
            f"affinity={self.affinity}, status={self.status})"
        )
