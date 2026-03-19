# pyright: reportIncompatibleVariableOverride=false
from datetime import datetime

from tortoise import fields

from zhenxun.services.db_context import Model


class Achievement(Model):
    """成就数据

    注意：全局同步，不再按群区分
    """

    id = fields.IntField(pk=True)
    player_id = fields.CharField(255, description="玩家ID")
    achievement_id = fields.CharField(100, description="成就ID")

    unlocked = fields.BooleanField(default=False, description="是否解锁")
    unlock_time = fields.DatetimeField(null=True, description="解锁时间")

    create_time = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "galgame_achievements"
        unique_together = ("player_id", "achievement_id")

    @classmethod
    async def unlock(
        cls, player_id: str, achievement_id: str
    ) -> tuple["Achievement", bool]:
        """解锁成就，返回 (成就, 是否新解锁)"""
        achievement, _ = await cls.get_or_create(
            player_id=player_id, achievement_id=achievement_id
        )
        if achievement.unlocked:
            return achievement, False
        achievement.unlocked = True
        achievement.unlock_time = datetime.now()
        await achievement.save(update_fields=["unlocked", "unlock_time"])
        return achievement, True

    @classmethod
    async def get_player_achievements(cls, player_id: str) -> list["Achievement"]:
        """获取玩家所有成就"""
        return list(
            await cls.filter(player_id=player_id, unlocked=True).order_by(
                "-unlock_time"
            )
        )

    @classmethod
    async def check_and_unlock(
        cls, player_id: str, achievement_id: str, condition: bool
    ) -> tuple["Achievement", bool] | None:
        """检查条件并解锁成就"""
        if not condition:
            return None
        return await cls.unlock(player_id, achievement_id)

    def __str__(self) -> str:
        return (
            f"Achievement(player={self.player_id}, "
            f"id={self.achievement_id}, unlocked={self.unlocked})"
        )


ACHIEVEMENT_DEFINITIONS = {
    "first_love": {
        "name": "初恋",
        "description": "开始第一次攻略",
        "icon": "💕",
        "reward_gold": 100,
        "reward_affinity": 5.0,
    },
    "gift_master": {
        "name": "送礼达人",
        "description": "累计送礼10次",
        "icon": "🎁",
        "reward_gold": 300,
        "reward_affinity": 10.0,
    },
    "gift_legend": {
        "name": "送礼传说",
        "description": "累计送礼50次",
        "icon": "🏆",
        "reward_gold": 1000,
        "reward_affinity": 30.0,
    },
    "social_butterfly": {
        "name": "社交达人",
        "description": "同时攻略5个目标",
        "icon": "🦋",
        "reward_gold": 500,
        "reward_affinity": 15.0,
    },
    "heart_thief": {
        "name": "偷心大盗",
        "description": "被10人同时攻略",
        "icon": "💘",
        "reward_gold": 800,
        "reward_affinity": 20.0,
    },
    "confession_success": {
        "name": "告白成功",
        "description": "成功告白一次",
        "icon": "💑",
        "reward_gold": 500,
        "reward_affinity": 50.0,
    },
    "soulmate": {
        "name": "灵魂伴侣",
        "description": "与某人达成灵魂伴侣关系",
        "icon": "🌟",
        "reward_gold": 2000,
        "reward_affinity": 100.0,
    },
    "legendary_gift": {
        "name": "传说之礼",
        "description": "送出传说品质礼物",
        "icon": "💎",
        "reward_gold": 1000,
        "reward_affinity": 25.0,
    },
    "persistent": {
        "name": "坚持不懈",
        "description": "连续7天完成每日任务",
        "icon": "🔥",
        "reward_gold": 700,
        "reward_affinity": 20.0,
    },
    "millionaire": {
        "name": "百万富翁",
        "description": "累计消费金币超过100000",
        "icon": "💰",
        "reward_gold": 0,
        "reward_affinity": 50.0,
    },
    "interact_100": {
        "name": "百次互动",
        "description": "累计互动100次",
        "icon": "💬",
        "reward_gold": 500,
        "reward_affinity": 15.0,
    },
    "interact_500": {
        "name": "千言万语",
        "description": "累计互动500次",
        "icon": "🗣️",
        "reward_gold": 1500,
        "reward_affinity": 40.0,
    },
    "mood_master": {
        "name": "心情管理师",
        "description": "让目标心情达到100",
        "icon": "😊",
        "reward_gold": 300,
        "reward_affinity": 10.0,
    },
    "trust_builder": {
        "name": "信任建立者",
        "description": "让目标信任度达到100",
        "icon": "🤝",
        "reward_gold": 400,
        "reward_affinity": 15.0,
    },
    "anniversary_30": {
        "name": "一月之约",
        "description": "与某人相识满30天",
        "icon": "📅",
        "reward_gold": 500,
        "reward_affinity": 20.0,
    },
    "anniversary_100": {
        "name": "百日情深",
        "description": "与某人相识满100天",
        "icon": "🎊",
        "reward_gold": 1500,
        "reward_affinity": 50.0,
    },
}
