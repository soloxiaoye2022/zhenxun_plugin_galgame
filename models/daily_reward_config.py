# pyright: reportIncompatibleVariableOverride=false
from datetime import date

from tortoise import fields

from zhenxun.services.db_context import Model


class DailyRewardConfig(Model):
    """每日奖励配置 - AI生成，每人每天不同

    注意：全局同步，不再按群区分
    """

    id = fields.IntField(pk=True)
    player_id = fields.CharField(255, description="玩家ID")
    task_date = fields.DateField(description="任务日期")

    interact_gold = fields.IntField(default=100, description="互动任务金币奖励")
    interact_affinity = fields.DecimalField(
        5, 2, default=2.0, description="互动任务好感度奖励"
    )
    interact_description = fields.TextField(default="", description="互动任务描述")

    gift_gold = fields.IntField(default=200, description="送礼任务金币奖励")
    gift_affinity = fields.DecimalField(
        5, 2, default=5.0, description="送礼任务好感度奖励"
    )
    gift_description = fields.TextField(default="", description="送礼任务描述")

    chat_gold = fields.IntField(default=150, description="聊天任务金币奖励")
    chat_affinity = fields.DecimalField(
        5, 2, default=3.0, description="聊天任务好感度奖励"
    )
    chat_description = fields.TextField(default="", description="聊天任务描述")

    all_gold = fields.IntField(default=500, description="全部完成金币奖励")
    all_affinity = fields.DecimalField(
        5, 2, default=10.0, description="全部完成好感度奖励"
    )
    all_description = fields.TextField(default="", description="全部完成描述")

    daily_fortune = fields.TextField(default="", description="今日运势/鼓励语")

    create_time = fields.DatetimeField(auto_now_add=True)

    class Meta:
        table = "galgame_daily_reward_config"
        unique_together = ("player_id", "task_date")

    @classmethod
    async def get_or_create_today(cls, player_id: str) -> "DailyRewardConfig":
        """获取或创建今日奖励配置"""
        today = date.today()
        config, created = await cls.get_or_create(player_id=player_id, task_date=today)
        if created:
            from ..services.daily_reward_generator import daily_reward_generator

            await daily_reward_generator.generate_for_player(player_id, config)
        return config

    def get_task_rewards(self) -> dict:
        """获取任务奖励配置"""
        return {
            "interact": {
                "gold": self.interact_gold,
                "affinity_bonus": float(self.interact_affinity),
                "description": self.interact_description,
            },
            "gift": {
                "gold": self.gift_gold,
                "affinity_bonus": float(self.gift_affinity),
                "description": self.gift_description,
            },
            "chat": {
                "gold": self.chat_gold,
                "affinity_bonus": float(self.chat_affinity),
                "description": self.chat_description,
            },
            "all": {
                "gold": self.all_gold,
                "affinity_bonus": float(self.all_affinity),
                "description": self.all_description,
            },
            "daily_fortune": self.daily_fortune,
        }
