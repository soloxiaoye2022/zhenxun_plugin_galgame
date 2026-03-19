from typing import ClassVar

from ..models.daily_reward_config import DailyRewardConfig
from ..models.daily_task import DailyTask


class TaskSystem:
    """每日任务系统"""

    TASK_CONFIG: ClassVar[dict[str, dict[str, int | float]]] = {
        "interact": {"target": 3, "gold": 100, "affinity_bonus": 2.0},
        "gift": {"target": 1, "gold": 200, "affinity_bonus": 5.0},
        "chat": {"target": 10, "gold": 150, "affinity_bonus": 3.0},
        "all": {"gold": 500, "affinity_bonus": 10.0},
    }

    @classmethod
    async def get_task_status(cls, player_id: str) -> dict:
        """获取任务状态"""
        task = await DailyTask.get_or_create_today(player_id)
        reward_config = await DailyRewardConfig.get_or_create_today(player_id)
        return task.get_progress_with_rewards(reward_config.get_task_rewards())

    @classmethod
    async def record_interact(cls, player_id: str):
        """记录互动"""
        await DailyTask.increment_interact(player_id)

    @classmethod
    async def record_gift(cls, player_id: str):
        """记录送礼"""
        await DailyTask.increment_gift(player_id)

    @classmethod
    async def record_chat(cls, player_id: str):
        """记录聊天"""
        await DailyTask.increment_chat(player_id)

    @classmethod
    async def claim_reward(cls, player_id: str, task_type: str) -> dict:
        """领取任务奖励"""
        task = await DailyTask.get_or_create_today(player_id)
        progress = task.get_progress()

        if task_type == "interact":
            if not progress["interact"]["completed"]:
                return {"success": False, "message": "任务未完成"}
            if progress["interact"]["rewarded"]:
                return {"success": False, "message": "奖励已领取"}
            task.interact_rewarded = True
            await task.save(update_fields=["interact_rewarded"])
            return {
                "success": True,
                "gold": cls.TASK_CONFIG["interact"]["gold"],
                "affinity_bonus": cls.TASK_CONFIG["interact"]["affinity_bonus"],
            }

        elif task_type == "gift":
            if not progress["gift"]["completed"]:
                return {"success": False, "message": "任务未完成"}
            if progress["gift"]["rewarded"]:
                return {"success": False, "message": "奖励已领取"}
            task.gift_rewarded = True
            await task.save(update_fields=["gift_rewarded"])
            return {
                "success": True,
                "gold": cls.TASK_CONFIG["gift"]["gold"],
                "affinity_bonus": cls.TASK_CONFIG["gift"]["affinity_bonus"],
            }

        elif task_type == "chat":
            if not progress["chat"]["completed"]:
                return {"success": False, "message": "任务未完成"}
            if progress["chat"]["rewarded"]:
                return {"success": False, "message": "奖励已领取"}
            task.chat_rewarded = True
            await task.save(update_fields=["chat_rewarded"])
            return {
                "success": True,
                "gold": cls.TASK_CONFIG["chat"]["gold"],
                "affinity_bonus": cls.TASK_CONFIG["chat"]["affinity_bonus"],
            }

        elif task_type == "all":
            if not progress["all_completed"]:
                return {"success": False, "message": "全部任务未完成"}
            if progress["all_rewarded"]:
                return {"success": False, "message": "奖励已领取"}
            task.all_rewarded = True
            await task.save(update_fields=["all_rewarded"])

            from .achievement_system import achievement_system

            achievement_result = await achievement_system.check_persistent(player_id)
            achievement_msg = ""
            if achievement_result:
                icon = achievement_result["icon"]
                name = achievement_result["name"]
                gold = achievement_result["reward_gold"]
                achievement_msg = f"\n\n[成就解锁] {icon} {name}\n奖励: {gold}金币"

            return {
                "success": True,
                "gold": cls.TASK_CONFIG["all"]["gold"],
                "affinity_bonus": cls.TASK_CONFIG["all"]["affinity_bonus"],
                "achievement_msg": achievement_msg,
            }

        return {"success": False, "message": "未知任务类型"}

    @classmethod
    def format_task_display(cls, progress: dict) -> str:
        """格式化任务显示"""
        lines = ["=== 每日任务 ==="]

        interact = progress["interact"]
        interact_status = "[已完]" if interact["completed"] else "[待完]"
        interact_claimed = " [已领]" if interact["rewarded"] else ""
        lines.append(
            f"{interact_status} 互动3次: {interact['current']}/3{interact_claimed}"
        )

        gift = progress["gift"]
        gift_status = "[已完]" if gift["completed"] else "[待完]"
        gift_claimed = " [已领]" if gift["rewarded"] else ""
        lines.append(f"{gift_status} 送礼1次: {gift['current']}/1{gift_claimed}")

        chat = progress["chat"]
        chat_status = "[已完]" if chat["completed"] else "[待完]"
        chat_claimed = " [已领]" if chat["rewarded"] else ""
        lines.append(f"{chat_status} 聊天10次: {chat['current']}/10{chat_claimed}")

        if progress["all_completed"]:
            all_status = "[全部完成]" if not progress["all_rewarded"] else "[全部已领]"
            lines.append(f"\n{all_status}")

        return "\n".join(lines)

    @classmethod
    async def format_task_display_image(cls, progress: dict) -> bytes:
        """生成任务图片"""
        from zhenxun import ui

        data_list = []

        interact = progress["interact"]
        interact_status = "[已完]" if interact["completed"] else "[待完]"
        if interact["rewarded"]:
            interact_reward = "已领取"
        else:
            interact_reward = (
                f"{interact['reward']['gold']}金币\n"
                f"{interact['reward']['affinity_bonus']}好感"
            )
        data_list.append(
            [
                "互动3次",
                f"{interact['current']}/3",
                interact_status,
                interact_reward,
            ]
        )

        gift = progress["gift"]
        gift_status = "[已完]" if gift["completed"] else "[待完]"
        if gift["rewarded"]:
            gift_reward = "已领取"
        else:
            gift_reward = (
                f"{gift['reward']['gold']}金币\n{gift['reward']['affinity_bonus']}好感"
            )
        data_list.append(
            [
                "送礼1次",
                f"{gift['current']}/1",
                gift_status,
                gift_reward,
            ]
        )

        chat = progress["chat"]
        chat_status = "[已完]" if chat["completed"] else "[待完]"
        if chat["rewarded"]:
            chat_reward = "已领取"
        else:
            chat_reward = (
                f"{chat['reward']['gold']}金币\n{chat['reward']['affinity_bonus']}好感"
            )
        data_list.append(
            [
                "聊天10次",
                f"{chat['current']}/10",
                chat_status,
                chat_reward,
            ]
        )

        tip = "全部任务已完成" if progress["all_completed"] else "继续加油哦"
        if progress["all_completed"] and not progress["all_rewarded"]:
            tip = "可领取奖励！"

        table = ui.table("每日任务", tip)

        from zhenxun.ui.models import TextCell

        table.set_headers(["任务", "进度", "状态", "奖励"]).add_rows(
            [
                [
                    TextCell(content=row[0]),
                    TextCell(content=row[1], bold=True),
                    TextCell(content=row[2]),
                    TextCell(content=row[3]),
                ]
                for row in data_list
            ]
        )
        return await ui.render(table)


task_system = TaskSystem()
