from decimal import Decimal
from typing import ClassVar

from zhenxun.services.log import logger

from ..models.galgame_user import GalgameUser


class AffinityEngine:
    """好感度计算引擎"""

    MIN_AFFINITY = -500
    MAX_AFFINITY = 1000

    STATUS_THRESHOLDS: ClassVar[dict[str, int]] = {
        "hatred": -300,
        "dislike": -150,
        "uncomfortable": -50,
        "awkward": 0,
        "stranger": 0,
        "acquaintance": 100,
        "friend": 300,
        "close": 500,
        "lover": 800,
        "soulmate": 950,
    }

    STATUS_NAMES: ClassVar[dict[str, str]] = {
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

    INTERACTION_BASE_CHANGE: ClassVar[dict[str, float]] = {
        "chat": 1.0,
        "positive_chat": 2.0,
        "negative_chat": -1.0,
        "gift_normal": 10.0,
        "gift_liked": 20.0,
        "gift_disliked": -5.0,
        "help": 5.0,
        "tease": -2.0,
        "conflict": -10.0,
        "revelation_success": 50.0,
        "revelation_fail": -20.0,
        "comfort": 3.0,
        "praise": 2.0,
        "criticize": -3.0,
    }

    @classmethod
    async def calculate_affinity_change(
        cls,
        galgame_user: GalgameUser,
        interaction_type: str,
        content: str = "",
        sentiment: float = 0.0,
        extra_factors: dict | None = None,
    ) -> float:
        """计算好感度变化"""
        base_change = cls.INTERACTION_BASE_CHANGE.get(interaction_type, 0.0)

        mood_factor = cls._calculate_mood_factor(float(galgame_user.mood))

        sentiment_factor = 1 + sentiment * 0.3

        trust_bonus = float(galgame_user.trust) / 100 * 0.5

        intimacy_factor = 1 + float(galgame_user.intimacy) / 200

        extra_multiplier = 1.0
        if extra_factors:
            if extra_factors.get("is_birthday"):
                extra_multiplier *= 2.0
            if extra_factors.get("is_special_day"):
                extra_multiplier *= 1.5
            if extra_factors.get("is_first_gift"):
                extra_multiplier *= 1.5

        change = (
            base_change
            * mood_factor
            * sentiment_factor
            * (1 + trust_bonus)
            * intimacy_factor
            * extra_multiplier
        )

        return round(change, 3)

    @classmethod
    def _calculate_mood_factor(cls, mood: float) -> float:
        """计算心情修正因子"""
        if mood >= 80:
            return 1.3
        elif mood >= 60:
            return 1.1
        elif mood >= 40:
            return 1.0
        elif mood >= 20:
            return 0.8
        else:
            return 0.5

    @classmethod
    async def apply_affinity_change(
        cls,
        galgame_user: GalgameUser,
        change: float,
        update_mood: float | None = None,
    ) -> dict:
        """应用好感度变化"""
        old_affinity = float(galgame_user.affinity)
        old_status = galgame_user.status

        new_affinity = max(
            cls.MIN_AFFINITY, min(cls.MAX_AFFINITY, old_affinity + change)
        )
        galgame_user.affinity = Decimal(str(new_affinity))

        if update_mood is not None:
            new_mood = max(0, min(100, float(galgame_user.mood) + update_mood))
            galgame_user.mood = Decimal(str(new_mood))

        if change > 0:
            new_trust = min(100, float(galgame_user.trust) + change * 0.1)
            galgame_user.trust = Decimal(str(new_trust))
        elif change < 0:
            new_trust = max(0, float(galgame_user.trust) + change * 0.05)
            galgame_user.trust = Decimal(str(new_trust))

        new_status = cls._get_status_by_affinity(new_affinity, galgame_user.status)
        galgame_user.status = new_status

        await galgame_user.save()

        result = {
            "old_affinity": old_affinity,
            "new_affinity": new_affinity,
            "change": change,
            "old_status": old_status,
            "new_status": new_status,
            "status_changed": old_status != new_status,
        }

        if old_status != new_status:
            logger.info(
                f"用户 {galgame_user.user_id} 与 {galgame_user.player_id} 的关系从 "
                f"{cls.STATUS_NAMES.get(old_status, old_status)} 变为 "
                f"{cls.STATUS_NAMES.get(new_status, new_status)}"
            )
            from ..services.achievement_system import achievement_system

            await achievement_system.check_soulmate(galgame_user.player_id, new_status)

        return result

    @classmethod
    def _get_status_by_affinity(cls, affinity: float, current_status: str = "") -> str:
        """根据好感度获取状态

        注意：恋人状态只能通过告白获得，不能自动升级
        """
        if current_status == "lover":
            return "lover"

        if affinity < 0:
            negative_thresholds = [
                ("hatred", -300),
                ("dislike", -150),
                ("uncomfortable", -50),
                ("awkward", 0),
            ]
            for status, threshold in negative_thresholds:
                if affinity < threshold:
                    return status
            return "awkward"
        else:
            for status, threshold in sorted(
                cls.STATUS_THRESHOLDS.items(), key=lambda x: x[1], reverse=True
            ):
                if status == "lover":
                    continue
                if affinity >= threshold:
                    return status
            return "stranger"

    @classmethod
    def calculate_confession_penalty(
        cls,
        galgame_user: GalgameUser,
    ) -> dict:
        """计算告白失败的惩罚

        基于多个因素动态计算：
        - 当前好感度：越高惩罚越小
        - 信任度：越高惩罚越小
        - 心情：心情差时惩罚更大
        - 互动次数：了解越深惩罚越小
        - 告白时机：好感度不够时强行告白惩罚更大

        Returns:
            dict: 包含惩罚值和原因说明
        """
        affinity = float(galgame_user.affinity)
        trust = float(galgame_user.trust)
        mood = float(galgame_user.mood)
        interaction_count = galgame_user.interaction_count

        base_penalty = 50.0

        factors = []
        total_multiplier = 1.0

        if affinity < 300:
            multiplier = 1.5 + (300 - affinity) / 300
            total_multiplier *= multiplier
            factors.append(f"好感度过低({affinity:.0f}<300)")
        elif affinity < 500:
            multiplier = 1.2
            total_multiplier *= multiplier
            factors.append("好感度尚未达到亲密阶段")
        else:
            multiplier = max(0.3, 1.0 - (affinity - 500) / 1000)
            total_multiplier *= multiplier
            factors.append("好感度较高，惩罚减轻")

        if trust < 30:
            total_multiplier *= 1.3
            factors.append("信任度不足")
        elif trust > 70:
            total_multiplier *= 0.7
            factors.append("信任度较高，惩罚减轻")

        if mood < 30:
            total_multiplier *= 1.5
            factors.append("对方心情很差")
        elif mood < 50:
            total_multiplier *= 1.2
            factors.append("对方心情不太好")
        elif mood > 80:
            total_multiplier *= 0.8
            factors.append("对方心情不错，惩罚减轻")

        if interaction_count < 5:
            total_multiplier *= 1.5
            factors.append("了解不够深入")
        elif interaction_count > 30:
            total_multiplier *= 0.8
            factors.append("彼此了解较深，惩罚减轻")

        final_penalty = base_penalty * total_multiplier
        final_penalty = max(10, min(150, final_penalty))

        return {
            "penalty": round(final_penalty, 1),
            "base_penalty": base_penalty,
            "multiplier": round(total_multiplier, 2),
            "factors": factors,
            "explanation": "、".join(factors) if factors else "正常惩罚",
        }

    @classmethod
    def calculate_confession_success_rate(
        cls,
        galgame_user: GalgameUser,
    ) -> float:
        """计算告白成功率

        基于多个因素：
        - 好感度：主要因素
        - 信任度：加成
        - 心情：加成/减成
        - 互动次数：小幅加成

        Returns:
            float: 成功率 (0.0 - 1.0)
        """
        affinity = float(galgame_user.affinity)
        trust = float(galgame_user.trust)
        mood = float(galgame_user.mood)
        interaction_count = galgame_user.interaction_count

        if affinity < 500:
            base_rate = max(0.05, affinity / 1000)
        else:
            base_rate = 0.5 + (affinity - 500) / 1000

        trust_bonus = trust / 200

        mood_modifier = (mood - 50) / 200

        interaction_bonus = min(0.1, interaction_count / 500)

        final_rate = base_rate + trust_bonus + mood_modifier + interaction_bonus
        final_rate = max(0.05, min(0.95, final_rate))

        return final_rate

    @classmethod
    async def get_affinity_rank(cls, user_id: str) -> tuple[int, int]:
        """获取用户的好感度排名"""
        targets = await GalgameUser.filter(user_id=user_id).order_by("-affinity")

        total = len(targets)
        if total == 0:
            return 0, 0

        top_affinity = int(float(targets[0].affinity))
        return top_affinity, total

    @classmethod
    async def check_special_event_trigger(
        cls, galgame_user: GalgameUser
    ) -> dict | None:
        """检查是否触发特殊事件"""
        affinity = float(galgame_user.affinity)

        if affinity >= 500 and galgame_user.status == "close":
            return {
                "event_type": "confession_available",
                "message": "你们的关系已经足够亲密，或许可以尝试表白...",
            }

        if affinity >= 800 and galgame_user.status != "lover":
            return {
                "event_type": "love_confession",
                "message": "对方似乎对你有特别的感情...",
            }

        if galgame_user.interaction_count == 1:
            return {
                "event_type": "first_meet",
                "message": "这是你们第一次互动！",
            }

        if galgame_user.interaction_count == 10:
            return {
                "event_type": "milestone_10",
                "message": "你们已经互动10次了！",
            }

        if galgame_user.interaction_count == 50:
            return {
                "event_type": "milestone_50",
                "message": "你们已经互动50次了！关系越来越好了呢~",
            }

        return None

    @classmethod
    def get_status_display(cls, galgame_user: GalgameUser) -> str:
        """获取状态显示文本"""
        status_name = cls.STATUS_NAMES.get(galgame_user.status, galgame_user.status)
        affinity = float(galgame_user.affinity)

        if affinity < 0:
            negative_thresholds = [
                ("hatred", -300),
                ("dislike", -150),
                ("uncomfortable", -50),
                ("awkward", 0),
            ]
            current_threshold = 0
            next_threshold = 0
            next_status = None

            for i, (status, threshold) in enumerate(negative_thresholds):
                if affinity < threshold:
                    if i > 0:
                        current_threshold = negative_thresholds[i - 1][1]
                    next_threshold = threshold
                    if i < len(negative_thresholds) - 1:
                        next_status = negative_thresholds[i + 1][0]
                    break

            if next_status:
                progress_pct = (
                    (affinity - current_threshold)
                    / (next_threshold - current_threshold)
                    * 100
                )
                next_name = cls.STATUS_NAMES.get(next_status, next_status)
                progress = f" (距离{next_name}还需{abs(progress_pct):.1f}%)"
            else:
                progress = ""
        else:
            next_status = None
            next_threshold = 1000
            for status, threshold in sorted(
                cls.STATUS_THRESHOLDS.items(), key=lambda x: x[1]
            ):
                if status == "lover" and galgame_user.status == "lover":
                    continue
                if threshold > affinity:
                    next_status = status
                    next_threshold = threshold
                    break

            progress = ""
            if next_status:
                if galgame_user.status == "lover":
                    current = affinity
                else:
                    current = cls.STATUS_THRESHOLDS.get(galgame_user.status, 0)
                if next_threshold - current != 0:
                    progress_pct = (
                        (affinity - current) / (next_threshold - current) * 100
                    )
                    progress_pct = max(0, min(100, progress_pct))
                    next_name = cls.STATUS_NAMES.get(next_status, next_status)
                    remaining = 100 - progress_pct
                    progress = f" (距离{next_name}还需{remaining:.1f}%)"
                else:
                    next_name = cls.STATUS_NAMES.get(next_status, next_status)
                    progress = f" (已达{next_name}条件)"

        return f"{status_name}{progress}"

    @classmethod
    async def interact(cls, galgame_user: GalgameUser, action_type: str) -> str:
        """互动处理"""
        action_map = {
            "打招呼": "chat",
            "聊天": "chat",
            "安慰": "comfort",
            "夸奖": "praise",
            "调侃": "tease",
            "吐槽": "tease",
            "批评": "criticize",
            "帮助": "help",
        }

        interaction_type = action_map.get(action_type, "chat")
        change = await cls.calculate_affinity_change(galgame_user, interaction_type)

        result = await cls.apply_affinity_change(galgame_user, change)

        galgame_user.interaction_count += 1
        await galgame_user.save(update_fields=["interaction_count"])

        status_text = cls.STATUS_NAMES.get(result["new_status"], result["new_status"])
        return (
            f"{action_type}成功！\n"
            f"好感度变化: {'+' if change > 0 else ''}{change:.1f}\n"
            f"当前关系: {status_text}\n"
            f"心情: {float(galgame_user.mood):.1f}"
        )


affinity_engine = AffinityEngine()
