from decimal import Decimal
import random
from typing import ClassVar

from ..models.affinity_log import AffinityLog
from ..models.galgame_user import GalgameUser
from ..models.user_persona import UserPersona
from .affinity_engine import affinity_engine


class AdvancedFeatures:
    """高级功能系统"""

    COUPLE_ACTIONS: ClassVar[dict] = {
        "拥抱": {"affinity": 3.0, "mood": 5.0, "trust": 2.0, "intimacy": 5.0},
        "亲吻": {"affinity": 5.0, "mood": 8.0, "trust": 3.0, "intimacy": 10.0},
        "牵手": {"affinity": 2.0, "mood": 3.0, "trust": 1.5, "intimacy": 3.0},
        "约会": {"affinity": 8.0, "mood": 10.0, "trust": 5.0, "intimacy": 15.0},
        "看电影": {"affinity": 4.0, "mood": 6.0, "trust": 2.0, "intimacy": 5.0},
        "散步": {"affinity": 3.0, "mood": 5.0, "trust": 2.0, "intimacy": 4.0},
        "共进晚餐": {"affinity": 5.0, "mood": 7.0, "trust": 3.0, "intimacy": 6.0},
        "看星星": {"affinity": 6.0, "mood": 10.0, "trust": 4.0, "intimacy": 12.0},
        "告白纪念": {"affinity": 10.0, "mood": 15.0, "trust": 8.0, "intimacy": 20.0},
    }

    COUPLE_SKILLS: ClassVar[dict] = {
        "心灵感应": {
            "description": "查看对方当前心情和信任度",
            "required_affinity": 850,
            "cooldown": 3600,
        },
        "情感探测": {
            "description": "查看对方对你的好感度趋势",
            "required_affinity": 900,
            "cooldown": 7200,
        },
        "心灵相通": {
            "description": "双方互动效果+50%",
            "required_affinity": 950,
            "cooldown": 0,
            "passive": True,
        },
    }

    GIFT_RECIPES: ClassVar[dict] = {
        ("棒棒糖", "棒棒糖"): {"result": "甜蜜糖果盒", "rarity": "RARE"},
        ("鲜花饼", "玫瑰花"): {"result": "花语礼盒", "rarity": "RARE"},
        ("奶茶", "巧克力"): {"result": "甜蜜下午茶", "rarity": "RARE"},
        ("情书", "玫瑰花"): {"result": "浪漫告白套装", "rarity": "EPIC"},
        ("项链", "情侣对戒"): {"result": "永恒之约套装", "rarity": "LEGENDARY"},
        ("香水", "口红"): {"result": "魅力套装", "rarity": "EPIC"},
        ("手工围巾", "情书"): {"result": "温暖告白", "rarity": "EPIC"},
        ("星空投影灯", "情书"): {"result": "星空告白", "rarity": "LEGENDARY"},
    }

    ROUTE_TYPES: ClassVar[dict] = {
        "gentle": {
            "name": "温柔型",
            "description": "温柔体贴，细水长流",
            "affinity_bonus": 1.2,
            "mood_bonus": 1.3,
            "trust_bonus": 1.5,
            "special_actions": ["关心", "陪伴", "倾听", "温柔告白"],
            "unlock_affinity": 0,
        },
        "passionate": {
            "name": "热情型",
            "description": "热情奔放，大胆直接",
            "affinity_bonus": 1.5,
            "mood_bonus": 1.1,
            "trust_bonus": 0.9,
            "special_actions": ["表白", "热吻", "惊喜", "激情告白"],
            "unlock_affinity": 200,
        },
        "funny": {
            "name": "搞笑型",
            "description": "幽默风趣，快乐源泉",
            "affinity_bonus": 1.0,
            "mood_bonus": 2.0,
            "trust_bonus": 1.2,
            "special_actions": ["讲笑话", "逗乐", "恶作剧", "搞笑告白"],
            "unlock_affinity": 100,
        },
        "mysterious": {
            "name": "神秘型",
            "description": "若即若离，引人探索",
            "affinity_bonus": 1.3,
            "mood_bonus": 0.8,
            "trust_bonus": 1.8,
            "special_actions": ["神秘礼物", "惊喜约会", "深情告白"],
            "unlock_affinity": 400,
        },
        "devoted": {
            "name": "专一型",
            "description": "一心一意，忠贞不渝",
            "affinity_bonus": 1.4,
            "mood_bonus": 1.2,
            "trust_bonus": 2.0,
            "special_actions": ["守护", "承诺", "永恒告白"],
            "unlock_affinity": 600,
        },
    }

    @classmethod
    async def breakup(cls, galgame_user: GalgameUser, initiator_id: str) -> dict:
        """分手处理"""
        if galgame_user.status != "lover":
            return {
                "success": False,
                "message": "你们还不是恋人关系，无法分手！",
            }

        old_affinity = float(galgame_user.affinity)
        penalty = random.uniform(100, 200)
        new_affinity = max(-500, old_affinity - penalty)

        galgame_user.affinity = Decimal(str(new_affinity))
        galgame_user.status = affinity_engine._get_status_by_affinity(new_affinity, "")
        galgame_user.trust = Decimal(str(max(0, float(galgame_user.trust) - 30)))
        galgame_user.mood = Decimal(str(max(0, float(galgame_user.mood) - 40)))
        galgame_user.intimacy = Decimal(str(max(0, float(galgame_user.intimacy) - 50)))

        await galgame_user.save()

        await AffinityLog.create_log(
            user_id=galgame_user.user_id,
            player_id=galgame_user.player_id,
            change=-penalty,
            reason="分手",
            old_value=old_affinity,
            new_value=new_affinity,
        )

        status_name = affinity_engine.STATUS_NAMES.get(
            galgame_user.status, galgame_user.status
        )

        return {
            "success": True,
            "penalty": penalty,
            "old_affinity": old_affinity,
            "new_affinity": new_affinity,
            "new_status": status_name,
            "message": f"💔 分手成功...\n"
            f"好感度 -{penalty:.1f}，当前: {new_affinity:.1f}\n"
            f"当前关系: {status_name}\n"
            f"信任度和心情大幅下降...",
        }

    @classmethod
    async def couple_interact(cls, galgame_user: GalgameUser, action: str) -> dict:
        """情侣专属互动"""
        if galgame_user.status != "lover":
            return {
                "success": False,
                "message": "只有恋人才能使用情侣互动哦~",
            }

        if action not in cls.COUPLE_ACTIONS:
            available = ", ".join(cls.COUPLE_ACTIONS.keys())
            return {
                "success": False,
                "message": f"未知的情侣互动: {action}\n可用互动: {available}",
            }

        effects = cls.COUPLE_ACTIONS[action]
        old_affinity = float(galgame_user.affinity)

        mood_factor = float(galgame_user.mood) / 100
        trust_factor = 1 + float(galgame_user.trust) / 200

        affinity_change = effects["affinity"] * mood_factor * trust_factor
        mood_change = effects["mood"]
        trust_change = effects["trust"]
        intimacy_change = effects["intimacy"]

        new_affinity = min(1000, old_affinity + affinity_change)
        new_mood = min(100, float(galgame_user.mood) + mood_change)
        new_trust = min(100, float(galgame_user.trust) + trust_change)
        new_intimacy = min(100, float(galgame_user.intimacy) + intimacy_change)

        galgame_user.affinity = Decimal(str(new_affinity))
        galgame_user.mood = Decimal(str(new_mood))
        galgame_user.trust = Decimal(str(new_trust))
        galgame_user.intimacy = Decimal(str(new_intimacy))
        galgame_user.interaction_count += 1

        await galgame_user.save()

        await AffinityLog.create_log(
            user_id=galgame_user.user_id,
            player_id=galgame_user.player_id,
            change=affinity_change,
            reason=f"情侣互动:{action}",
            old_value=old_affinity,
            new_value=new_affinity,
        )

        responses = {
            "拥抱": "紧紧相拥，感受彼此的温暖...",
            "亲吻": "轻轻一吻，心跳加速...",
            "牵手": "十指相扣，温暖传递...",
            "约会": "美好的约会时光~",
            "看电影": "一起看电影的甜蜜时光~",
            "散步": "漫步在夕阳下...",
            "共进晚餐": "浪漫的晚餐时光~",
            "看星星": "仰望星空，许下心愿...",
            "告白纪念": "回忆起告白的那个瞬间...",
        }

        return {
            "success": True,
            "action": action,
            "affinity_change": affinity_change,
            "mood_change": mood_change,
            "trust_change": trust_change,
            "intimacy_change": intimacy_change,
            "new_affinity": new_affinity,
            "new_mood": new_mood,
            "new_trust": new_trust,
            "new_intimacy": new_intimacy,
            "response": responses.get(action, "甜蜜的互动~"),
            "message": f"💕 {action}\n"
            f"{responses.get(action, '甜蜜的互动~')}\n"
            f"好感度 +{affinity_change:.1f}，当前: {new_affinity:.1f}\n"
            f"心情 +{mood_change:.1f}，信任度 +{trust_change:.1f}\n"
            f"亲密度 +{intimacy_change:.1f}",
        }

    @classmethod
    async def use_couple_skill(cls, galgame_user: GalgameUser, skill_name: str) -> dict:
        """使用情侣技能"""
        if galgame_user.status != "lover":
            return {
                "success": False,
                "message": "只有恋人才能使用情侣技能！",
            }

        if skill_name not in cls.COUPLE_SKILLS:
            available = ", ".join(cls.COUPLE_SKILLS.keys())
            return {
                "success": False,
                "message": f"未知技能: {skill_name}\n可用技能: {available}",
            }

        skill = cls.COUPLE_SKILLS[skill_name]
        affinity = float(galgame_user.affinity)

        if affinity < skill["required_affinity"]:
            required = skill["required_affinity"]
            return {
                "success": False,
                "message": f"好感度不足！需要 {required}，当前 {affinity:.1f}",
            }

        if skill.get("passive"):
            desc = skill["description"]
            return {
                "success": True,
                "skill": skill_name,
                "message": f"✨ {skill_name}（被动技能）\n{desc}\n已自动生效！",
            }

        if skill_name == "心灵感应":
            return {
                "success": True,
                "skill": skill_name,
                "mood": float(galgame_user.mood),
                "trust": float(galgame_user.trust),
                "message": f"✨ 心灵感应\n"
                f"对方当前心情: {float(galgame_user.mood):.1f}/100\n"
                f"对方对你的信任度: {float(galgame_user.trust):.1f}/100",
            }

        if skill_name == "情感探测":
            trend = "上升中" if affinity > 500 else "稳定"
            status_name = affinity_engine.STATUS_NAMES.get(
                galgame_user.status, galgame_user.status
            )
            return {
                "success": True,
                "skill": skill_name,
                "affinity": affinity,
                "trend": trend,
                "message": f"✨ 情感探测\n"
                f"当前好感度: {affinity:.1f}/1000\n"
                f"好感度趋势: {trend}\n"
                f"关系状态: {status_name}",
            }

        return {
            "success": True,
            "skill": skill_name,
            "message": f"✨ {skill_name}\n{skill['description']}",
        }

    @classmethod
    def get_available_couple_skills(cls, affinity: float) -> list:
        """获取可用的情侣技能列表"""
        available = []
        for name, skill in cls.COUPLE_SKILLS.items():
            available.append(
                {
                    "name": name,
                    "description": skill["description"],
                    "required_affinity": skill["required_affinity"],
                    "unlocked": affinity >= skill["required_affinity"],
                    "passive": skill.get("passive", False),
                }
            )
        return available

    @classmethod
    async def check_trigger(
        cls, galgame_user: GalgameUser, content: str
    ) -> dict | None:
        """检查是否触发雷点"""
        persona = await UserPersona.get_or_none(user_id=galgame_user.user_id)

        if not persona or not persona.triggers:
            return None

        triggers = persona.triggers.strip().split("\n")
        triggers = [t.strip() for t in triggers if t.strip()]

        for trigger in triggers:
            if trigger.lower() in content.lower():
                old_affinity = float(galgame_user.affinity)
                penalty = random.uniform(20, 50)
                new_affinity = max(-500, old_affinity - penalty)

                galgame_user.affinity = Decimal(str(new_affinity))
                galgame_user.mood = Decimal(str(max(0, float(galgame_user.mood) - 30)))
                galgame_user.trust = Decimal(
                    str(max(0, float(galgame_user.trust) - 20))
                )

                await galgame_user.save()

                await AffinityLog.create_log(
                    user_id=galgame_user.user_id,
                    player_id=galgame_user.player_id,
                    change=-penalty,
                    reason=f"触雷:{trigger}",
                    old_value=old_affinity,
                    new_value=new_affinity,
                )

                return {
                    "triggered": True,
                    "trigger": trigger,
                    "penalty": penalty,
                    "new_affinity": new_affinity,
                    "message": f"⚠️ 触碰了对方的雷点「{trigger}」！\n"
                    f"好感度 -{penalty:.1f}，当前: {new_affinity:.1f}\n"
                    f"对方心情和信任度大幅下降...",
                }

        return None

    @classmethod
    def can_combine_gifts(cls, gift1: str, gift2: str) -> dict | None:
        """检查礼物是否可以合成"""
        key1 = (gift1, gift2)
        key2 = (gift2, gift1)

        if key1 in cls.GIFT_RECIPES:
            return cls.GIFT_RECIPES[key1]
        if key2 in cls.GIFT_RECIPES:
            return cls.GIFT_RECIPES[key2]

        return None

    @classmethod
    def get_gift_recipes_list(cls) -> list:
        """获取所有合成配方"""
        recipes = []
        for (g1, g2), result in cls.GIFT_RECIPES.items():
            recipes.append(
                {
                    "gifts": [g1, g2],
                    "result": result["result"],
                    "rarity": result["rarity"],
                }
            )
        return recipes

    @classmethod
    def get_available_routes(cls, affinity: float) -> list:
        """获取可用的攻略路线"""
        routes = []
        for route_id, route in cls.ROUTE_TYPES.items():
            routes.append(
                {
                    "id": route_id,
                    "name": route["name"],
                    "description": route["description"],
                    "affinity_bonus": route["affinity_bonus"],
                    "mood_bonus": route["mood_bonus"],
                    "trust_bonus": route["trust_bonus"],
                    "unlock_affinity": route["unlock_affinity"],
                    "unlocked": affinity >= route["unlock_affinity"],
                }
            )
        return routes

    @classmethod
    async def set_route(cls, galgame_user: GalgameUser, route_id: str) -> dict:
        """设置攻略路线"""
        if route_id not in cls.ROUTE_TYPES:
            available = ", ".join([r["name"] for r in cls.ROUTE_TYPES.values()])
            return {
                "success": False,
                "message": f"未知路线: {route_id}\n可用路线: {available}",
            }

        route = cls.ROUTE_TYPES[route_id]
        affinity = float(galgame_user.affinity)

        if affinity < route["unlock_affinity"]:
            required = route["unlock_affinity"]
            return {
                "success": False,
                "message": f"好感度不足！需要 {required}，当前 {affinity:.1f}",
            }

        old_route = galgame_user.route
        galgame_user.route = route_id
        await galgame_user.save(update_fields=["route"])

        old_route_name = (
            cls.ROUTE_TYPES.get(old_route, {}).get("name", "无") if old_route else "无"
        )

        return {
            "success": True,
            "route_id": route_id,
            "route_name": route["name"],
            "old_route": old_route_name,
            "description": route["description"],
            "message": f"已切换攻略路线: {route['name']}\n"
            f"路线特点: {route['description']}\n"
            f"好感度加成: ×{route['affinity_bonus']}\n"
            f"心情加成: ×{route['mood_bonus']}\n"
            f"信任度加成: ×{route['trust_bonus']}",
        }

    @classmethod
    def get_route_bonus(cls, galgame_user: GalgameUser) -> dict:
        """获取当前路线的加成"""
        route_id = galgame_user.route
        if not route_id or route_id not in cls.ROUTE_TYPES:
            return {
                "affinity_bonus": 1.0,
                "mood_bonus": 1.0,
                "trust_bonus": 1.0,
            }

        route = cls.ROUTE_TYPES[route_id]
        return {
            "affinity_bonus": route["affinity_bonus"],
            "mood_bonus": route["mood_bonus"],
            "trust_bonus": route["trust_bonus"],
        }


advanced_features = AdvancedFeatures()
