from datetime import date, datetime
from decimal import Decimal
import random
from typing import ClassVar

from zhenxun.services.log import logger

from ..models.galgame_user import GalgameUser
from ..models.user_memory import UserMemory
from ..models.user_persona import UserPersona


class EventSystem:
    """事件触发系统"""

    EVENTS: ClassVar[dict] = {
        "first_meet": {
            "condition": lambda u: u.interaction_count == 1,
            "priority": 100,
            "message": "这是你们第一次相遇！",
            "importance": 10,
        },
        "first_gift": {
            "condition": lambda u: u.gift_count == 1,
            "priority": 90,
            "message": "你送出了第一份礼物！",
            "importance": 8,
        },
        "milestone_10": {
            "condition": lambda u: u.interaction_count == 10,
            "priority": 50,
            "message": "你们已经互动10次了！",
            "importance": 6,
        },
        "milestone_50": {
            "condition": lambda u: u.interaction_count == 50,
            "priority": 50,
            "message": "你们已经互动50次了！关系越来越好了呢~",
            "importance": 7,
        },
        "milestone_100": {
            "condition": lambda u: u.interaction_count == 100,
            "priority": 50,
            "message": "100次互动！你们的关系已经非常亲密了！",
            "importance": 8,
        },
        "status_acquaintance": {
            "condition": lambda u: (
                u.status == "acquaintance" and u.interaction_count == 5
            ),
            "priority": 80,
            "message": "你们已经相识了，开始记住彼此的存在...",
            "importance": 7,
        },
        "status_friend": {
            "condition": lambda u: u.status == "friend" and float(u.affinity) >= 300,
            "priority": 85,
            "message": "你们成为了朋友！",
            "importance": 8,
        },
        "status_close": {
            "condition": lambda u: u.status == "close" and float(u.affinity) >= 500,
            "priority": 90,
            "message": "你们的关系变得亲密了...",
            "importance": 9,
        },
        "status_lover": {
            "condition": lambda u: u.status == "lover",
            "priority": 100,
            "message": "你们在一起了！",
            "importance": 10,
        },
        "mood_very_happy": {
            "condition": lambda u: float(u.mood) >= 90,
            "priority": 30,
            "message": "对方心情非常好！",
            "importance": 4,
        },
        "mood_very_sad": {
            "condition": lambda u: float(u.mood) <= 10,
            "priority": 40,
            "message": "对方心情很低落，或许需要安慰...",
            "importance": 5,
        },
    }

    SPECIAL_EVENTS: ClassVar[dict] = {
        "confession_available": {
            "condition": lambda u: float(u.affinity) >= 500 and u.status == "close",
            "priority": 95,
            "message": "你们的关系已经足够亲密，或许可以尝试表白...",
            "importance": 8,
        },
        "jealousy": {
            "condition": lambda u, ctx: ctx.get("has_rival", False),
            "priority": 70,
            "message": "似乎有人在和你竞争...",
            "importance": 6,
        },
        "birthday": {
            "condition": lambda u, ctx: ctx.get("is_birthday", False),
            "priority": 100,
            "message": "今天是TA的生日！",
            "importance": 10,
        },
    }

    RANDOM_EVENTS: ClassVar[dict] = {
        "daily": [
            {
                "id": "good_weather",
                "name": "好天气",
                "message": "今天天气真好，心情也跟着变好了~",
                "mood_change": 5,
                "affinity_change": 1,
                "probability": 0.1,
            },
            {
                "id": "lucky_day",
                "name": "幸运日",
                "message": "今天运气不错，感觉一切都很顺利！",
                "mood_change": 10,
                "affinity_change": 2,
                "probability": 0.05,
            },
            {
                "id": "bad_weather",
                "name": "阴雨天",
                "message": "外面下着雨，心情有点低落...",
                "mood_change": -5,
                "affinity_change": 0,
                "probability": 0.08,
            },
            {
                "id": "busy_day",
                "name": "忙碌的一天",
                "message": "今天事情好多，有点累了...",
                "mood_change": -3,
                "affinity_change": 0,
                "probability": 0.1,
            },
            {
                "id": "sweet_dream",
                "name": "美梦",
                "message": "昨晚做了一个很甜的梦，醒来心情很好~",
                "mood_change": 8,
                "affinity_change": 1,
                "probability": 0.06,
            },
            {
                "id": "found_money",
                "name": "捡到钱",
                "message": "今天在路上捡到了钱，小确幸~",
                "mood_change": 5,
                "affinity_change": 0,
                "probability": 0.03,
            },
        ],
        "romantic": [
            {
                "id": "stargazing",
                "name": "观星",
                "message": "今晚的星空真美，让人想起和你一起看星星的日子...",
                "mood_change": 10,
                "affinity_change": 5,
                "probability": 0.05,
                "min_affinity": 300,
            },
            {
                "id": "love_song",
                "name": "情歌",
                "message": "听到一首情歌，突然想起了你...",
                "mood_change": 8,
                "affinity_change": 3,
                "probability": 0.08,
                "min_affinity": 200,
            },
            {
                "id": "dream_of_you",
                "name": "梦见你",
                "message": "昨晚梦到你了，醒来脸有点红...",
                "mood_change": 12,
                "affinity_change": 5,
                "probability": 0.04,
                "min_affinity": 400,
            },
            {
                "id": "miss_you",
                "name": "想念",
                "message": "突然好想你，不知道你在做什么...",
                "mood_change": 5,
                "affinity_change": 4,
                "probability": 0.06,
                "min_affinity": 300,
            },
        ],
        "special": [
            {
                "id": "valentine",
                "name": "情人节",
                "message": "今天是情人节！空气中弥漫着甜蜜的气息~",
                "mood_change": 15,
                "affinity_change": 10,
                "probability": 1.0,
                "date_check": lambda: (
                    date.today().month == 2 and date.today().day == 14
                ),
            },
            {
                "id": "christmas",
                "name": "圣诞节",
                "message": "圣诞快乐！愿你被温暖包围~",
                "mood_change": 12,
                "affinity_change": 8,
                "probability": 1.0,
                "date_check": lambda: (
                    date.today().month == 12 and date.today().day == 25
                ),
            },
            {
                "id": "new_year",
                "name": "新年",
                "message": "新年快乐！新的一年，希望我们能更亲近~",
                "mood_change": 10,
                "affinity_change": 6,
                "probability": 1.0,
                "date_check": lambda: date.today().month == 1 and date.today().day == 1,
            },
            {
                "id": "white_day",
                "name": "白色情人节",
                "message": "白色情人节到了，是回礼的好日子~",
                "mood_change": 10,
                "affinity_change": 8,
                "probability": 1.0,
                "date_check": lambda: (
                    date.today().month == 3 and date.today().day == 14
                ),
            },
            {
                "id": "qixi",
                "name": "七夕",
                "message": "七夕节快乐！牛郎织女相会的日子~",
                "mood_change": 12,
                "affinity_change": 10,
                "probability": 1.0,
                "date_check": lambda: (
                    date.today().month == 8 and date.today().day == 10
                ),
            },
        ],
    }

    ANNIVERSARY_CONFIG: ClassVar[dict] = {
        "milestones": [7, 30, 100, 365, 500, 1000],
        "messages": {
            7: "相识一周！时间过得真快~",
            30: "相识一个月！我们的故事才刚刚开始~",
            100: "相识100天！感谢有你陪伴~",
            365: "相识一周年！这一年有你的陪伴真好~",
            500: "相识500天！我们的羁绊越来越深了~",
            1000: "相识1000天！时光荏苒，感谢一路有你~",
        },
        "rewards": {
            7: {"gold": 100, "affinity": 5},
            30: {"gold": 300, "affinity": 15},
            100: {"gold": 500, "affinity": 30},
            365: {"gold": 1000, "affinity": 50},
            500: {"gold": 1500, "affinity": 70},
            1000: {"gold": 3000, "affinity": 100},
        },
    }

    @classmethod
    async def check_events(
        cls,
        galgame_user: GalgameUser,
        context: dict | None = None,
        triggered_events: set | None = None,
    ) -> list[dict]:
        """检查可触发的事件"""
        if triggered_events is None:
            triggered_events = set()

        triggered = []

        for event_name, event_config in sorted(
            cls.EVENTS.items(), key=lambda x: x[1]["priority"], reverse=True
        ):
            if event_name in triggered_events:
                continue

            try:
                if event_config["condition"](galgame_user):
                    triggered.append(
                        {
                            "name": event_name,
                            "priority": event_config["priority"],
                            "message": event_config["message"],
                            "importance": event_config["importance"],
                        }
                    )
            except Exception as e:
                logger.debug(f"检查事件 {event_name} 失败: {e}")

        if context:
            for event_name, event_config in cls.SPECIAL_EVENTS.items():
                if event_name in triggered_events:
                    continue

                try:
                    if event_config["condition"](galgame_user, context):
                        triggered.append(
                            {
                                "name": event_name,
                                "priority": event_config["priority"],
                                "message": event_config["message"],
                                "importance": event_config["importance"],
                            }
                        )
                except Exception as e:
                    logger.debug(f"检查特殊事件 {event_name} 失败: {e}")

        return triggered

    @classmethod
    async def trigger_event(
        cls,
        galgame_user: GalgameUser,
        event_type: str,
        content: str,
        importance: int = 7,
    ) -> UserMemory:
        """触发事件并记录"""
        memory = await UserMemory.create_memory(
            user_id=galgame_user.user_id,
            player_id=galgame_user.player_id,
            memory_type="event",
            content=f"[{event_type}] {content}",
            importance=importance,
        )

        galgame_user.event_count += 1
        await galgame_user.save(update_fields=["event_count"])

        logger.info(
            f"触发事件: {event_type} - "
            f"用户 {galgame_user.user_id} 与 {galgame_user.player_id}"
        )

        return memory

    @classmethod
    async def process_status_change(
        cls,
        galgame_user: GalgameUser,
        old_status: str,
        new_status: str,
    ) -> dict | None:
        """处理状态变更事件"""
        if old_status == new_status:
            return None

        status_messages = {
            ("stranger", "acquaintance"): "你们已经相识了，开始记住彼此的存在...",
            ("acquaintance", "friend"): "你们成为了朋友！",
            ("friend", "close"): "你们的关系变得亲密了...",
            ("close", "lover"): "你们在一起了！",
            ("lover", "soulmate"): "你们已经心意相通，成为灵魂伴侣！",
        }

        key = (old_status, new_status)
        if key in status_messages:
            message = status_messages[key]

            persona = await UserPersona.get_or_none(user_id=galgame_user.user_id)
            name = persona.name if persona and persona.name else "TA"

            formatted_message = message.replace("TA", name)

            await cls.trigger_event(
                galgame_user=galgame_user,
                event_type=f"status_change_{new_status}",
                content=formatted_message,
                importance=9,
            )

            return {
                "event_type": "status_change",
                "old_status": old_status,
                "new_status": new_status,
                "message": formatted_message,
            }

        return None

    @classmethod
    async def get_random_event(
        cls, galgame_user: GalgameUser, event_pool: str = "daily"
    ) -> dict | None:
        """获取随机事件"""
        if event_pool not in cls.RANDOM_EVENTS:
            return None

        events = cls.RANDOM_EVENTS[event_pool]
        affinity = float(galgame_user.affinity)

        for event in events:
            if random.random() > event["probability"]:
                continue

            if "min_affinity" in event and affinity < event["min_affinity"]:
                continue

            if "date_check" in event and not event["date_check"]():
                continue

            return event

        return None

    @classmethod
    async def check_anniversary(cls, galgame_user: GalgameUser) -> dict | None:
        """检查纪念日"""
        if not galgame_user.first_meet:
            return None

        today = date.today()
        first_meet = (
            galgame_user.first_meet.date()
            if isinstance(galgame_user.first_meet, datetime)
            else galgame_user.first_meet
        )
        days_together = (today - first_meet).days

        for milestone in cls.ANNIVERSARY_CONFIG["milestones"]:
            if days_together == milestone:
                return {
                    "type": "anniversary",
                    "days": milestone,
                    "message": cls.ANNIVERSARY_CONFIG["messages"].get(
                        milestone, f"相识{milestone}天！"
                    ),
                    "reward": cls.ANNIVERSARY_CONFIG["rewards"].get(milestone, {}),
                }

        return None

    @classmethod
    async def apply_random_event(cls, galgame_user: GalgameUser, event: dict) -> dict:
        """应用随机事件效果"""
        mood_change = event.get("mood_change", 0)
        affinity_change = event.get("affinity_change", 0)

        new_mood = max(0, min(100, float(galgame_user.mood) + mood_change))
        galgame_user.mood = Decimal(str(new_mood))
        await galgame_user.save(update_fields=["mood"])

        await cls.trigger_event(
            galgame_user=galgame_user,
            event_type=f"random_{event['id']}",
            content=event["message"],
            importance=5,
        )

        return {
            "event": event,
            "mood_change": mood_change,
            "affinity_change": affinity_change,
        }

    @classmethod
    def get_special_dates(cls) -> list[dict]:
        """获取今日特殊日期"""
        special_dates = []

        for event in cls.RANDOM_EVENTS.get("special", []):
            if "date_check" in event and event["date_check"]():
                special_dates.append(event)

        return special_dates


event_system = EventSystem()
