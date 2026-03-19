from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import random
from typing import ClassVar

import pytz

from zhenxun.models.chat_history import ChatHistory

from ..models.galgame_user import GalgameUser
from ..models.user_persona import UserPersona


class RelationshipType(Enum):
    """关系类型"""

    SINGLE = "单向攻略"
    MUTUAL = "相互攻略"
    RIVALRY = "情敌竞争"
    COUPLE = "情侣"
    TRIANGLE = "三角关系"


@dataclass
class ActivityStatus:
    """活跃状态"""

    is_active_today: bool
    last_message_time: datetime | None
    message_count_today: int
    activity_level: str


@dataclass
class RivalryInfo:
    """情敌信息"""

    rival_id: str
    rival_affinity: float
    rival_persona: UserPersona | None
    competition_level: str


@dataclass
class MutualCrushInfo:
    """相互攻略信息"""

    my_affinity: float
    their_affinity: float
    mutual_level: str
    special_events: list[str]


class AdvancedSystem:
    """高级攻略系统"""

    ACTIVITY_THRESHOLDS: ClassVar[dict[str, int]] = {
        "inactive": 0,
        "low": 5,
        "medium": 20,
        "high": 50,
        "super": 100,
    }

    MUTUAL_BONUSES: ClassVar[dict[str, dict[str, float]]] = {
        "双向暗恋": {"affinity_bonus": 1.5, "event_chance": 0.3},
        "互相喜欢": {"affinity_bonus": 2.0, "event_chance": 0.5},
        "心有灵犀": {"affinity_bonus": 3.0, "event_chance": 0.7},
        "命中注定": {"affinity_bonus": 5.0, "event_chance": 0.9},
    }

    RIVALRY_EFFECTS: ClassVar[dict[str, dict[str, float]]] = {
        "无竞争": {"stress": 0, "motivation": 1.0},
        "轻微竞争": {"stress": 0.1, "motivation": 1.1},
        "激烈竞争": {"stress": 0.2, "motivation": 1.3},
        "白热化": {"stress": 0.3, "motivation": 1.5},
    }

    @classmethod
    async def check_activity(cls, user_id: str) -> ActivityStatus:
        """检查用户今日活跃状态"""
        tz = pytz.timezone("Asia/Shanghai")
        now = datetime.now(tz)
        today = now.date()
        today_start = tz.localize(datetime.combine(today, datetime.min.time()))

        messages = list(
            await ChatHistory.filter(
                user_id=user_id,
                create_time__gte=today_start,
            )
            .order_by("-create_time")
            .limit(150)
        )

        message_count = len(messages)
        last_message_time = messages[0].create_time if messages else None

        if message_count == 0:
            activity_level = "inactive"
        elif message_count < cls.ACTIVITY_THRESHOLDS["low"]:
            activity_level = "low"
        elif message_count < cls.ACTIVITY_THRESHOLDS["medium"]:
            activity_level = "medium"
        elif message_count < cls.ACTIVITY_THRESHOLDS["high"]:
            activity_level = "high"
        else:
            activity_level = "super"

        return ActivityStatus(
            is_active_today=message_count > 0,
            last_message_time=last_message_time,
            message_count_today=message_count,
            activity_level=activity_level,
        )

    @classmethod
    async def check_mutual_crush(
        cls, user_id: str, target_id: str
    ) -> MutualCrushInfo | None:
        """检查相互攻略状态"""
        my_relation = await GalgameUser.get_or_none(
            user_id=target_id,
            player_id=user_id,
        )

        their_relation = await GalgameUser.get_or_none(
            user_id=user_id,
            player_id=target_id,
        )

        if not my_relation or not their_relation:
            return None

        my_affinity = float(my_relation.affinity)
        their_affinity = float(their_relation.affinity)

        avg_affinity = (my_affinity + their_affinity) / 2

        if avg_affinity >= 800:
            mutual_level = "命中注定"
        elif avg_affinity >= 500:
            mutual_level = "心有灵犀"
        elif avg_affinity >= 300:
            mutual_level = "互相喜欢"
        elif avg_affinity >= 100:
            mutual_level = "双向暗恋"
        else:
            mutual_level = "初识"

        special_events = []
        if mutual_level != "初识":
            if my_relation.status == "lover" and their_relation.status == "lover":
                special_events.append("双向奔赴")
            if abs(my_affinity - their_affinity) < 50:
                special_events.append("心意相通")
            if my_affinity >= 500 and their_affinity >= 500:
                special_events.append("两情相悦")

        return MutualCrushInfo(
            my_affinity=my_affinity,
            their_affinity=their_affinity,
            mutual_level=mutual_level,
            special_events=special_events,
        )

    @classmethod
    async def check_rivalry(cls, user_id: str, target_id: str) -> list[RivalryInfo]:
        """检查情敌竞争状态"""
        rivals = []

        all_admirers = list(
            await GalgameUser.filter(
                user_id=target_id,
            )
            .exclude(player_id=user_id)
            .order_by("-affinity")
        )

        for admirer in all_admirers:
            rival_persona = await UserPersona.get_or_none(user_id=admirer.player_id)

            affinity = float(admirer.affinity)
            if affinity >= 500:
                competition_level = "白热化"
            elif affinity >= 300:
                competition_level = "激烈竞争"
            elif affinity >= 100:
                competition_level = "轻微竞争"
            else:
                competition_level = "无竞争"

            rivals.append(
                RivalryInfo(
                    rival_id=admirer.player_id,
                    rival_affinity=affinity,
                    rival_persona=rival_persona,
                    competition_level=competition_level,
                )
            )

        return rivals

    @classmethod
    async def get_relationship_type(
        cls, user_id: str, target_id: str
    ) -> tuple[RelationshipType, dict]:
        """获取关系类型"""
        mutual_info = await cls.check_mutual_crush(user_id, target_id)
        rivals = await cls.check_rivalry(user_id, target_id)

        my_relation = await GalgameUser.get_or_none(
            user_id=target_id,
            player_id=user_id,
        )

        context = {
            "mutual_info": mutual_info,
            "rivals": rivals,
            "is_couple": my_relation and my_relation.status == "lover",
        }

        if my_relation and my_relation.status == "lover":
            return RelationshipType.COUPLE, context

        if mutual_info and mutual_info.mutual_level != "初识":
            if len(rivals) > 0:
                return RelationshipType.TRIANGLE, context
            return RelationshipType.MUTUAL, context

        if len(rivals) > 0:
            return RelationshipType.RIVALRY, context

        return RelationshipType.SINGLE, context

    @classmethod
    def calculate_mutual_bonus(cls, mutual_info: MutualCrushInfo | None) -> float:
        """计算相互攻略加成"""
        if not mutual_info or mutual_info.mutual_level == "初识":
            return 1.0

        bonus = cls.MUTUAL_BONUSES.get(mutual_info.mutual_level, {})
        return bonus.get("affinity_bonus", 1.0)

    @classmethod
    def calculate_rivalry_effect(cls, rivals: list[RivalryInfo]) -> dict:
        """计算情敌竞争效果"""
        if not rivals:
            return cls.RIVALRY_EFFECTS["无竞争"]

        max_competition = max(r.competition_level for r in rivals)
        return cls.RIVALRY_EFFECTS.get(max_competition, cls.RIVALRY_EFFECTS["无竞争"])

    @classmethod
    async def generate_rivalry_event(
        cls, user_id: str, target_id: str, rivals: list[RivalryInfo]
    ) -> dict | None:
        """生成情敌竞争事件"""
        if not rivals:
            return None

        top_rival = rivals[0]

        events = [
            {
                "type": "rival_gift",
                "message": "听说有人也在攻略TA，而且送了礼物...",
                "effect": {"mood": -5, "motivation": 0.1},
            },
            {
                "type": "rival_interaction",
                "message": "TA今天和别人的互动很频繁呢...",
                "effect": {"mood": -3, "jealousy": 5},
            },
            {
                "type": "rival_warning",
                "message": f"情敌出现了！好感度: {top_rival.rival_affinity:.1f}",
                "effect": {"alert": True},
            },
        ]

        if random.random() < 0.3:
            return random.choice(events)

        return None

    @classmethod
    async def generate_mutual_event(cls, mutual_info: MutualCrushInfo) -> dict | None:
        """生成相互攻略事件"""
        if not mutual_info or mutual_info.mutual_level == "初识":
            return None

        events = [
            {
                "type": "eye_contact",
                "message": "你们今天的眼神交汇了，心跳加速...",
                "effect": {"affinity_bonus": 2.0, "mood": 10},
            },
            {
                "type": "coincidence",
                "message": "你们同时发了相似的消息，真是心有灵犀！",
                "effect": {"affinity_bonus": 3.0, "trust": 5},
            },
            {
                "type": "mutual_confession",
                "message": "TA似乎也对你有意思...",
                "effect": {"hint": True},
            },
        ]

        bonus = cls.MUTUAL_BONUSES.get(mutual_info.mutual_level, {})
        event_chance = bonus.get("event_chance", 0.3)

        if random.random() < event_chance:
            return random.choice(events)

        return None


advanced_system = AdvancedSystem()
