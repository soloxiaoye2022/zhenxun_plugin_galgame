# pyright: reportIncompatibleVariableOverride=false
from datetime import date

from tortoise import fields
from tortoise.expressions import F

from zhenxun.services.db_context import Model


class DailyTask(Model):
    """每日任务数据

    注意：全局同步，不再按群区分
    player_id: 玩家ID
    唯一约束: (player_id, task_date)
    """

    id = fields.IntField(pk=True)
    player_id = fields.CharField(255, description="玩家ID")
    task_date = fields.DateField(description="任务日期")

    interact_count = fields.IntField(default=0, description="今日互动次数")
    gift_count = fields.IntField(default=0, description="今日送礼次数")
    chat_count = fields.IntField(default=0, description="今日聊天次数")

    interact_rewarded = fields.BooleanField(default=False, description="互动任务已领奖")
    gift_rewarded = fields.BooleanField(default=False, description="送礼任务已领奖")
    chat_rewarded = fields.BooleanField(default=False, description="聊天任务已领奖")
    all_rewarded = fields.BooleanField(default=False, description="全部完成已领奖")

    create_time = fields.DatetimeField(auto_now_add=True)
    update_time = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "galgame_daily_tasks"
        unique_together = ("player_id", "task_date")

    @classmethod
    async def get_or_create_today(cls, player_id: str) -> "DailyTask":
        """获取或创建今日任务"""
        today = date.today()
        tasks = await cls.filter(player_id=player_id, task_date=today).all()
        if tasks:
            if len(tasks) > 1:
                primary = tasks[0]
                for t in tasks[1:]:
                    primary.interact_count = max(
                        primary.interact_count, t.interact_count
                    )
                    primary.gift_count = max(primary.gift_count, t.gift_count)
                    primary.chat_count = max(primary.chat_count, t.chat_count)
                    primary.interact_rewarded = (
                        primary.interact_rewarded or t.interact_rewarded
                    )
                    primary.gift_rewarded = primary.gift_rewarded or t.gift_rewarded
                    primary.chat_rewarded = primary.chat_rewarded or t.chat_rewarded
                    primary.all_rewarded = primary.all_rewarded or t.all_rewarded
                    await t.delete()
                await primary.save()
                return primary
            return tasks[0]
        task = await cls.create(player_id=player_id, task_date=today)
        return task

    @classmethod
    async def increment_interact(cls, player_id: str):
        """增加互动计数并自动领取奖励"""

        task = await cls.get_or_create_today(player_id)
        await cls.filter(id=task.id).update(interact_count=F("interact_count") + 1)
        await task.refresh_from_db(fields=["interact_count"])

        if task.interact_count >= 3 and not task.interact_rewarded:
            task.interact_rewarded = True
            await task.save(update_fields=["interact_rewarded"])
            from zhenxun.models.user_console import UserConsole

            console = await UserConsole.get_user(player_id)
            console.gold += 100
            await console.save(update_fields=["gold"])

        await task.check_all_completed_and_reward(player_id)

    @classmethod
    async def increment_gift(cls, player_id: str):
        """增加送礼计数并自动领取奖励"""

        task = await cls.get_or_create_today(player_id)
        await cls.filter(id=task.id).update(gift_count=F("gift_count") + 1)
        await task.refresh_from_db(fields=["gift_count"])

        if task.gift_count >= 1 and not task.gift_rewarded:
            task.gift_rewarded = True
            await task.save(update_fields=["gift_rewarded"])
            from zhenxun.models.user_console import UserConsole

            console = await UserConsole.get_user(player_id)
            console.gold += 200
            await console.save(update_fields=["gold"])

        await task.check_all_completed_and_reward(player_id)

    @classmethod
    async def increment_chat(cls, player_id: str):
        """增加聊天计数并自动领取奖励"""

        task = await cls.get_or_create_today(player_id)
        await cls.filter(id=task.id).update(chat_count=F("chat_count") + 1)
        await task.refresh_from_db(fields=["chat_count"])

        if task.chat_count >= 10 and not task.chat_rewarded:
            task.chat_rewarded = True
            await task.save(update_fields=["chat_rewarded"])
            from zhenxun.models.user_console import UserConsole

            console = await UserConsole.get_user(player_id)
            console.gold += 150
            await console.save(update_fields=["gold"])

        await task.check_all_completed_and_reward(player_id)

    async def check_all_completed_and_reward(self, player_id: str):
        """检查是否全部任务完成并发放奖励"""
        if (
            self.interact_count >= 3
            and self.gift_count >= 1
            and self.chat_count >= 10
            and not self.all_rewarded
        ):
            self.all_rewarded = True
            await self.save(update_fields=["all_rewarded"])
            from zhenxun.models.user_console import UserConsole

            console = await UserConsole.get_user(player_id)
            console.gold += 500
            await console.save(update_fields=["gold"])
            from ..services.achievement_system import achievement_system

            await achievement_system.check_persistent(player_id)
            return True
        return False

    def get_progress(self) -> dict:
        """获取任务进度"""
        return {
            "interact": {
                "current": self.interact_count,
                "target": 3,
                "completed": self.interact_count >= 3,
                "rewarded": self.interact_rewarded,
                "reward": {"gold": 100, "affinity_bonus": 2.0},
            },
            "gift": {
                "current": self.gift_count,
                "target": 1,
                "completed": self.gift_count >= 1,
                "rewarded": self.gift_rewarded,
                "reward": {"gold": 200, "affinity_bonus": 5.0},
            },
            "chat": {
                "current": self.chat_count,
                "target": 10,
                "completed": self.chat_count >= 10,
                "rewarded": self.chat_rewarded,
                "reward": {"gold": 150, "affinity_bonus": 3.0},
            },
            "all_completed": (
                self.interact_count >= 3
                and self.gift_count >= 1
                and self.chat_count >= 10
            ),
            "all_rewarded": self.all_rewarded,
            "all_reward": {"gold": 500, "affinity_bonus": 10.0},
        }

    def get_progress_with_rewards(self, rewards: dict) -> dict:
        """获取任务进度（使用动态奖励配置）"""
        return {
            "interact": {
                "current": self.interact_count,
                "target": 3,
                "completed": self.interact_count >= 3,
                "rewarded": self.interact_rewarded,
                "reward": rewards.get("interact", {"gold": 100, "affinity_bonus": 2.0}),
                "description": rewards.get("interact", {}).get("description", ""),
            },
            "gift": {
                "current": self.gift_count,
                "target": 1,
                "completed": self.gift_count >= 1,
                "rewarded": self.gift_rewarded,
                "reward": rewards.get("gift", {"gold": 200, "affinity_bonus": 5.0}),
                "description": rewards.get("gift", {}).get("description", ""),
            },
            "chat": {
                "current": self.chat_count,
                "target": 10,
                "completed": self.chat_count >= 10,
                "rewarded": self.chat_rewarded,
                "reward": rewards.get("chat", {"gold": 150, "affinity_bonus": 3.0}),
                "description": rewards.get("chat", {}).get("description", ""),
            },
            "all_completed": (
                self.interact_count >= 3
                and self.gift_count >= 1
                and self.chat_count >= 10
            ),
            "all_rewarded": self.all_rewarded,
            "all_reward": rewards.get("all", {"gold": 500, "affinity_bonus": 10.0}),
            "all_description": rewards.get("all", {}).get("description", ""),
            "daily_fortune": rewards.get("daily_fortune", ""),
        }

    def __str__(self) -> str:
        return f"DailyTask(player={self.player_id}, date={self.task_date})"
