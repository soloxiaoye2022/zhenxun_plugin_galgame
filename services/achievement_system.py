from datetime import datetime, timedelta

from zhenxun.models.user_console import UserConsole
from zhenxun.services.log import logger

from ..models.achievement import ACHIEVEMENT_DEFINITIONS, Achievement
from ..models.daily_task import DailyTask


class AchievementSystem:
    """成就系统"""

    @classmethod
    async def check_and_unlock(
        cls, player_id: str, achievement_id: str, condition: bool
    ) -> dict | None:
        """检查条件并解锁成就"""
        if not condition:
            return None

        if achievement_id not in ACHIEVEMENT_DEFINITIONS:
            logger.warning(f"未知成就ID: {achievement_id}")
            return None

        result = await Achievement.check_and_unlock(
            player_id, achievement_id, condition
        )

        if result:
            _, newly_unlocked = result
            if newly_unlocked:
                definition = ACHIEVEMENT_DEFINITIONS[achievement_id]
                logger.info(f"玩家 {player_id} 解锁成就: {definition['name']}")

                reward_gold = definition.get("reward_gold", 0)
                if reward_gold > 0:
                    user_console = await UserConsole.get_user(player_id)
                    user_console.gold += reward_gold
                    await user_console.save(update_fields=["gold"])
                    logger.info(f"成就奖励: 玩家 {player_id} 获得 {reward_gold} 金币")

                return {
                    "id": achievement_id,
                    "name": definition["name"],
                    "description": definition["description"],
                    "icon": definition["icon"],
                    "reward_gold": reward_gold,
                    "reward_affinity": definition.get("reward_affinity", 0),
                }

        return None

    @classmethod
    async def check_persistent(cls, player_id: str) -> dict | None:
        """检查坚持不懈成就（连续7天完成每日任务）"""
        today = datetime.now().date()
        consecutive_days = 0

        for i in range(7):
            check_date = today - timedelta(days=i)
            task = await DailyTask.get_or_none(
                player_id=player_id, task_date=check_date
            )
            if task and task.all_rewarded:
                consecutive_days += 1
            else:
                break

        if consecutive_days >= 7:
            return await cls.check_and_unlock(player_id, "persistent", True)

        return None

    @classmethod
    async def check_first_love(cls, player_id: str, created: bool) -> dict | None:
        """检查初恋成就"""
        return await cls.check_and_unlock(player_id, "first_love", created)

    @classmethod
    async def check_gift_achievements(
        cls, player_id: str, total_gifts: int
    ) -> list[dict]:
        """检查送礼相关成就"""
        unlocked = []

        if total_gifts >= 10:
            result = await cls.check_and_unlock(player_id, "gift_master", True)
            if result:
                unlocked.append(result)

        if total_gifts >= 50:
            result = await cls.check_and_unlock(player_id, "gift_legend", True)
            if result:
                unlocked.append(result)

        return unlocked

    @classmethod
    async def check_legendary_gift(cls, player_id: str) -> dict | None:
        """检查传说礼物成就"""
        return await cls.check_and_unlock(player_id, "legendary_gift", True)

    @classmethod
    async def check_confession_success(cls, player_id: str) -> dict | None:
        """检查告白成功成就"""
        return await cls.check_and_unlock(player_id, "confession_success", True)

    @classmethod
    async def check_soulmate(cls, player_id: str, status: str) -> dict | None:
        """检查灵魂伴侣成就"""
        return await cls.check_and_unlock(player_id, "soulmate", status == "soulmate")

    @classmethod
    async def check_social_butterfly(
        cls, player_id: str, target_count: int
    ) -> dict | None:
        """检查社交达人成就"""
        return await cls.check_and_unlock(
            player_id, "social_butterfly", target_count >= 5
        )

    @classmethod
    async def check_heart_thief(cls, user_id: str, admirer_count: int) -> dict | None:
        """检查偷心大盗成就"""
        return await cls.check_and_unlock(user_id, "heart_thief", admirer_count >= 10)

    @classmethod
    async def check_interact_achievements(
        cls, player_id: str, total_interacts: int
    ) -> list[dict]:
        """检查互动成就"""
        unlocked = []

        if total_interacts >= 100:
            result = await cls.check_and_unlock(player_id, "interact_100", True)
            if result:
                unlocked.append(result)

        if total_interacts >= 500:
            result = await cls.check_and_unlock(player_id, "interact_500", True)
            if result:
                unlocked.append(result)

        return unlocked

    @classmethod
    async def check_mood_master(cls, player_id: str, mood: float) -> dict | None:
        """检查心情管理师成就"""
        return await cls.check_and_unlock(player_id, "mood_master", mood >= 100)

    @classmethod
    async def check_trust_builder(cls, player_id: str, trust: float) -> dict | None:
        """检查信任建立者成就"""
        return await cls.check_and_unlock(player_id, "trust_builder", trust >= 100)

    @classmethod
    async def get_player_achievements(cls, player_id: str) -> list[dict]:
        """获取玩家所有成就"""
        achievements = await Achievement.get_player_achievements(player_id)
        result = []
        for ach in achievements:
            if ach.achievement_id in ACHIEVEMENT_DEFINITIONS:
                definition = ACHIEVEMENT_DEFINITIONS[ach.achievement_id]
                result.append(
                    {
                        "id": ach.achievement_id,
                        "name": definition["name"],
                        "description": definition["description"],
                        "icon": definition["icon"],
                        "unlock_time": ach.unlock_time,
                    }
                )
        return result

    @classmethod
    def format_achievements_display(cls, achievements: list[dict]) -> str:
        """格式化成就显示"""
        if not achievements:
            return "暂无成就，继续努力吧！"

        lines = ["=== 我的成就 ==="]
        for ach in achievements:
            lines.append(f"{ach['icon']} {ach['name']}")
            lines.append(f"   {ach['description']}")

        lines.append(f"\n共 {len(achievements)} 个成就")
        return "\n".join(lines)


achievement_system = AchievementSystem()
