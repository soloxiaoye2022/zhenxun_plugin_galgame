from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from tortoise.transactions import in_transaction

from zhenxun.services.llm import chat
from zhenxun.services.log import logger

from ..models.galgame_user import GalgameUser
from ..models.user_persona import UserPersona


class GiftRarity(Enum):
    """礼物稀有度"""

    COMMON = "普通"
    RARE = "稀有"
    EPIC = "史诗"
    LEGENDARY = "传说"


@dataclass
class GiftInfo:
    """礼物信息"""

    name: str
    price: int
    rarity: GiftRarity
    base_affinity: float
    description: str
    tags: list[str]
    mood_bonus: float = 0


GIFTS: dict[str, GiftInfo] = {
    "棒棒糖": GiftInfo(
        name="棒棒糖",
        price=50,
        rarity=GiftRarity.COMMON,
        base_affinity=3.0,
        description="甜甜的棒棒糖，简单的小确幸",
        tags=["甜食", "零食", "可爱"],
        mood_bonus=3,
    ),
    "鲜花饼": GiftInfo(
        name="鲜花饼",
        price=80,
        rarity=GiftRarity.COMMON,
        base_affinity=4.0,
        description="云南特色鲜花饼，花香四溢",
        tags=["食物", "特色"],
        mood_bonus=5,
    ),
    "玫瑰花": GiftInfo(
        name="玫瑰花",
        price=100,
        rarity=GiftRarity.COMMON,
        base_affinity=5.0,
        description="一束鲜艳的玫瑰花，表达爱意的经典之选",
        tags=["浪漫", "花卉", "表白"],
        mood_bonus=5,
    ),
    "奶茶": GiftInfo(
        name="奶茶",
        price=120,
        rarity=GiftRarity.COMMON,
        base_affinity=5.0,
        description="一杯温暖的奶茶，甜蜜又暖心",
        tags=["饮品", "甜食"],
        mood_bonus=6,
    ),
    "巧克力": GiftInfo(
        name="巧克力",
        price=150,
        rarity=GiftRarity.COMMON,
        base_affinity=6.0,
        description="甜蜜的巧克力，甜到心里",
        tags=["甜食", "零食", "浪漫"],
        mood_bonus=8,
    ),
    "小蛋糕": GiftInfo(
        name="小蛋糕",
        price=200,
        rarity=GiftRarity.COMMON,
        base_affinity=7.0,
        description="精致的小蛋糕，美味可口",
        tags=["甜食", "食物"],
        mood_bonus=10,
    ),
    "毛绒抱枕": GiftInfo(
        name="毛绒抱枕",
        price=300,
        rarity=GiftRarity.COMMON,
        base_affinity=8.0,
        description="柔软的毛绒抱枕，陪伴入眠",
        tags=["可爱", "家居", "陪伴"],
        mood_bonus=12,
    ),
    "音乐盒": GiftInfo(
        name="音乐盒",
        price=600,
        rarity=GiftRarity.RARE,
        base_affinity=14.0,
        description="精致的音乐盒，旋律悠扬动听",
        tags=["浪漫", "收藏", "音乐"],
        mood_bonus=18,
    ),
    "手工围巾": GiftInfo(
        name="手工围巾",
        price=800,
        rarity=GiftRarity.RARE,
        base_affinity=16.0,
        description="温暖的手工围巾，一针一线都是心意",
        tags=["温暖", "手工", "心意"],
        mood_bonus=20,
    ),
    "玩偶": GiftInfo(
        name="玩偶",
        price=500,
        rarity=GiftRarity.RARE,
        base_affinity=12.0,
        description="可爱的玩偶，陪伴左右",
        tags=["可爱", "收藏", "陪伴"],
        mood_bonus=15,
    ),
    "情书": GiftInfo(
        name="情书",
        price=500,
        rarity=GiftRarity.RARE,
        base_affinity=10.0,
        description="一封真挚的情书，告白时使用可增加成功率20%",
        tags=["浪漫", "表白", "心意"],
        mood_bonus=15,
    ),
    "口红": GiftInfo(
        name="口红",
        price=800,
        rarity=GiftRarity.RARE,
        base_affinity=15.0,
        description="大牌口红，让她更美丽",
        tags=["化妆品", "美丽"],
        mood_bonus=12,
    ),
    "香水": GiftInfo(
        name="香水",
        price=1200,
        rarity=GiftRarity.RARE,
        base_affinity=18.0,
        description="淡雅的香水，令人陶醉",
        tags=["化妆品", "浪漫", "气质"],
        mood_bonus=15,
    ),
    "项链": GiftInfo(
        name="项链",
        price=1500,
        rarity=GiftRarity.RARE,
        base_affinity=20.0,
        description="精美的项链，永恒的纪念",
        tags=["饰品", "贵重", "浪漫"],
        mood_bonus=20,
    ),
    "拍立得相机": GiftInfo(
        name="拍立得相机",
        price=1800,
        rarity=GiftRarity.RARE,
        base_affinity=22.0,
        description="拍立得相机，记录美好瞬间",
        tags=["摄影", "纪念", "爱好"],
        mood_bonus=18,
    ),
    "星空投影灯": GiftInfo(
        name="星空投影灯",
        price=2000,
        rarity=GiftRarity.EPIC,
        base_affinity=28.0,
        description="浪漫的星空投影，营造梦幻氛围",
        tags=["浪漫", "氛围", "夜晚"],
        mood_bonus=30,
    ),
    "游戏卡带": GiftInfo(
        name="游戏卡带",
        price=2500,
        rarity=GiftRarity.EPIC,
        base_affinity=25.0,
        description="热门游戏卡带，一起玩游戏吧",
        tags=["游戏", "娱乐", "爱好"],
        mood_bonus=20,
    ),
    "手办": GiftInfo(
        name="手办",
        price=3000,
        rarity=GiftRarity.EPIC,
        base_affinity=30.0,
        description="精致的手办，收藏佳品",
        tags=["二次元", "收藏", "爱好"],
        mood_bonus=25,
    ),
    "定制相册": GiftInfo(
        name="定制相册",
        price=3500,
        rarity=GiftRarity.EPIC,
        base_affinity=35.0,
        description="记录你们点点滴滴的相册",
        tags=["纪念", "浪漫", "回忆"],
        mood_bonus=35,
    ),
    "限量手办": GiftInfo(
        name="限量手办",
        price=5000,
        rarity=GiftRarity.EPIC,
        base_affinity=40.0,
        description="限量版珍藏手办，二次元的终极梦想",
        tags=["二次元", "收藏", "稀有"],
        mood_bonus=40,
    ),
    "情侣对戒": GiftInfo(
        name="情侣对戒",
        price=8000,
        rarity=GiftRarity.EPIC,
        base_affinity=60.0,
        description="一对情侣戒指，象征彼此的承诺",
        tags=["饰品", "浪漫", "情侣"],
        mood_bonus=45,
    ),
    "名牌包包": GiftInfo(
        name="名牌包包",
        price=15000,
        rarity=GiftRarity.LEGENDARY,
        base_affinity=80.0,
        description="奢华名牌包包，彰显品味",
        tags=["奢侈品", "时尚", "贵重"],
        mood_bonus=60,
    ),
    "钻戒": GiftInfo(
        name="钻戒",
        price=10000,
        rarity=GiftRarity.LEGENDARY,
        base_affinity=100.0,
        description="璀璨的钻戒，象征永恒的爱",
        tags=["贵重", "求婚", "浪漫", "饰品"],
        mood_bonus=50,
    ),
    "求婚钻戒": GiftInfo(
        name="求婚钻戒",
        price=20000,
        rarity=GiftRarity.LEGENDARY,
        base_affinity=200.0,
        description="求婚专用钻戒，告白成功率+50%",
        tags=["求婚", "浪漫", "终极"],
        mood_bonus=80,
    ),
    "环球旅行券": GiftInfo(
        name="环球旅行券",
        price=50000,
        rarity=GiftRarity.LEGENDARY,
        base_affinity=300.0,
        description="双人环球旅行券，一起看世界",
        tags=["旅行", "浪漫", "终极"],
        mood_bonus=100,
    ),
    "甜蜜糖果盒": GiftInfo(
        name="甜蜜糖果盒",
        price=200,
        rarity=GiftRarity.RARE,
        base_affinity=15.0,
        description="精心搭配的糖果礼盒，甜蜜满满",
        tags=["食物", "甜蜜", "礼物"],
        mood_bonus=20,
    ),
    "花语礼盒": GiftInfo(
        name="花语礼盒",
        price=500,
        rarity=GiftRarity.RARE,
        base_affinity=20.0,
        description="鲜花与糕点的完美组合",
        tags=["浪漫", "甜蜜", "礼物"],
        mood_bonus=25,
    ),
    "甜蜜下午茶": GiftInfo(
        name="甜蜜下午茶",
        price=300,
        rarity=GiftRarity.RARE,
        base_affinity=18.0,
        description="奶茶与巧克力的甜蜜搭配",
        tags=["食物", "甜蜜", "约会"],
        mood_bonus=22,
    ),
    "浪漫告白套装": GiftInfo(
        name="浪漫告白套装",
        price=2000,
        rarity=GiftRarity.EPIC,
        base_affinity=50.0,
        description="情书与玫瑰的浪漫组合",
        tags=["浪漫", "告白", "礼物"],
        mood_bonus=40,
    ),
    "永恒之约套装": GiftInfo(
        name="永恒之约套装",
        price=15000,
        rarity=GiftRarity.LEGENDARY,
        base_affinity=120.0,
        description="项链与戒指的永恒承诺",
        tags=["饰品", "浪漫", "终极"],
        mood_bonus=70,
    ),
    "魅力套装": GiftInfo(
        name="魅力套装",
        price=3000,
        rarity=GiftRarity.EPIC,
        base_affinity=45.0,
        description="香水与口红的魅力组合",
        tags=["美妆", "魅力", "礼物"],
        mood_bonus=35,
    ),
    "温暖告白": GiftInfo(
        name="温暖告白",
        price=2500,
        rarity=GiftRarity.EPIC,
        base_affinity=40.0,
        description="围巾与情书的温暖告白",
        tags=["温暖", "告白", "礼物"],
        mood_bonus=38,
    ),
    "星空告白": GiftInfo(
        name="星空告白",
        price=8000,
        rarity=GiftRarity.LEGENDARY,
        base_affinity=80.0,
        description="星空灯与情书的浪漫告白",
        tags=["浪漫", "告白", "终极"],
        mood_bonus=55,
    ),
}


class GiftSystem:
    """礼物系统"""

    COMBINED_PROMPT = """你现在要扮演一个收到礼物的角色，
决定是否接受这个礼物并生成回复。

【角色人设】
{persona_context}

【当前状态】
- 好感度: {affinity:.1f}/1000
- 关系: {status}
- 心情: {mood:.1f}/100
- 信任度: {trust:.1f}/100

【礼物信息】
- 名称: {gift_name}
- 稀有度: {rarity}
- 描述: {gift_desc}
- 是否符合喜好: {is_liked}

【决策要求】
根据你的性格、心情、与对方的关系，决定是否接受这个礼物并生成回复。
返回JSON格式：
{{
    "accept": true/false,
    "reason": "接受/拒绝的简短原因（内心独白）",
    "response": "对送礼者的回复（1-3句话，符合角色性格，使用口头禅）"
}}

注意：
1. 如果好感度很低（<50），对于贵重礼物可能会感到压力而拒绝
2. 如果心情很差（<20），可能会拒绝不想理的人
3. 如果礼物符合喜好，更容易接受，回复更热情
4. 傲娇角色可能会口是心非
5. 高冷角色对普通礼物可能不屑一顾
6. 回复要简短自然，不要使用emoji"""

    ACCEPT_PROMPT = """你现在要扮演一个收到礼物的角色，决定是否接受这个礼物。

【角色人设】
{persona_context}

【当前状态】
- 好感度: {affinity:.1f}/1000
- 关系: {status}
- 心情: {mood:.1f}/100
- 信任度: {trust:.1f}/100

【礼物信息】
- 名称: {gift_name}
- 稀有度: {rarity}
- 描述: {gift_desc}
- 是否符合喜好: {is_liked}

【决策要求】
根据你的性格、心情、与对方的关系，决定是否接受这个礼物。
返回JSON格式：
{{
    "accept": true/false,
    "reason": "接受/拒绝的简短原因（内心独白）"
}}

注意：
1. 如果好感度很低（<50），对于贵重礼物可能会感到压力而拒绝
2. 如果心情很差（<20），可能会拒绝不想理的人
3. 如果礼物符合喜好，更容易接受
4. 傲娇角色可能会口是心非
5. 高冷角色对普通礼物可能不屑一顾"""

    RESPONSE_PROMPT = """根据以下信息生成角色对礼物的回复：

【角色人设】
{persona_context}

【当前状态】
- 好感度: {affinity:.1f}
- 关系: {status}
- 心情: {mood:.1f}

【礼物情况】
- 礼物: {gift_name}
- 是否接受: {accept}
- 是否喜欢: {is_liked}
- 内心想法: {reason}

【回复要求】
1. 符合角色性格，使用口头禅
2. 如果接受：表达感谢，根据好感度调整热情程度
3. 如果拒绝：委婉或直接地拒绝（根据性格）
4. 简短自然（1-3句话）
5. 不要使用emoji

请直接生成回复："""

    def get_gift_info(self, gift_name: str) -> GiftInfo | None:
        """获取礼物信息"""
        return GIFTS.get(gift_name)

    def calculate_accept_probability(
        self,
        galgame_user: GalgameUser,
        gift: GiftInfo,
        is_liked: bool,
        is_hated: bool,
    ) -> float:
        """计算接受礼物的概率"""
        base_prob = 0.5

        affinity = float(galgame_user.affinity)
        mood = float(galgame_user.mood)
        trust = float(galgame_user.trust)

        affinity_bonus = min(0.4, affinity / 1000 * 0.4)
        mood_bonus = (mood - 50) / 100 * 0.2
        trust_bonus = trust / 100 * 0.1

        rarity_modifier = {
            GiftRarity.COMMON: 1.0,
            GiftRarity.RARE: 0.95,
            GiftRarity.EPIC: 0.85,
            GiftRarity.LEGENDARY: 0.7,
        }
        rarity_factor = rarity_modifier.get(gift.rarity, 1.0)

        if affinity < 50 and gift.rarity in [GiftRarity.EPIC, GiftRarity.LEGENDARY]:
            rarity_factor *= 0.5

        like_bonus = 0.15 if is_liked else 0
        hate_penalty = -0.3 if is_hated else 0

        status_modifier = {
            "stranger": 0.6,
            "acquaintance": 0.8,
            "friend": 0.9,
            "close": 1.0,
            "lover": 1.1,
            "soulmate": 1.2,
        }
        status_factor = status_modifier.get(galgame_user.status, 1.0)

        final_prob = (
            (
                base_prob
                + affinity_bonus
                + mood_bonus
                + trust_bonus
                + like_bonus
                + hate_penalty
            )
            * rarity_factor
            * status_factor
        )

        return max(0.05, min(0.98, final_prob))

    async def decide_and_respond(
        self,
        galgame_user: GalgameUser,
        persona: UserPersona | None,
        gift: GiftInfo,
        is_liked: bool,
    ) -> tuple[bool, str, str]:
        """一次性决定是否接受礼物并生成回复（优化版，减少LLM调用）"""
        try:
            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.COMBINED_PROMPT.format(
                    persona_context=persona_context,
                    affinity=float(galgame_user.affinity),
                    status=galgame_user.get_status_name(),
                    mood=float(galgame_user.mood),
                    trust=float(galgame_user.trust),
                    gift_name=gift.name,
                    rarity=gift.rarity.value,
                    gift_desc=gift.description,
                    is_liked="是" if is_liked else "否",
                ),
            )

            import json

            if response.text is None:
                logger.debug("LLM 返回空响应，使用备用逻辑")
                raise ValueError("Empty response")

            result = json.loads(response.text)
            return (
                result.get("accept", True),
                result.get("reason", ""),
                result.get(
                    "response", self._fallback_response(True, is_liked, galgame_user)
                ),
            )

        except Exception as e:
            logger.debug(f"AI决策失败，使用备用逻辑: {e}")

            is_hated = False
            if persona:
                hates = persona.get_dislikes() + persona.get_hated_gifts()
                is_hated = any(h in gift.name for h in hates)

            prob = self.calculate_accept_probability(
                galgame_user, gift, is_liked, is_hated
            )
            import random

            accepted = random.random() < prob
            response = self._fallback_response(accepted, is_liked, galgame_user)
            return accepted, "", response

    async def decide_accept(
        self,
        galgame_user: GalgameUser,
        persona: UserPersona | None,
        gift: GiftInfo,
        is_liked: bool,
    ) -> tuple[bool, str]:
        """决定是否接受礼物"""
        try:
            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.ACCEPT_PROMPT.format(
                    persona_context=persona_context,
                    affinity=float(galgame_user.affinity),
                    status=galgame_user.get_status_name(),
                    mood=float(galgame_user.mood),
                    trust=float(galgame_user.trust),
                    gift_name=gift.name,
                    rarity=gift.rarity.value,
                    gift_desc=gift.description,
                    is_liked="是" if is_liked else "否",
                ),
            )

            import json

            if response.text is None:
                logger.debug("LLM 返回空响应，使用备用逻辑")
                raise ValueError("Empty response")

            result = json.loads(response.text)
            return result.get("accept", True), result.get("reason", "")

        except Exception as e:
            logger.debug(f"AI决策失败: {e}")

            is_hated = False
            if persona:
                hates = persona.get_dislikes() + persona.get_hated_gifts()
                is_hated = any(h in gift.name for h in hates)

            prob = self.calculate_accept_probability(
                galgame_user, gift, is_liked, is_hated
            )
            import random

            return random.random() < prob, ""

    async def calculate_affinity_change(
        self,
        galgame_user: GalgameUser,
        gift: GiftInfo,
        accepted: bool,
        is_liked: bool,
        is_hated: bool,
    ) -> float:
        """计算好感度变化"""
        if not accepted:
            return -2.0

        base = gift.base_affinity

        rarity_multiplier = {
            GiftRarity.COMMON: 1.0,
            GiftRarity.RARE: 1.2,
            GiftRarity.EPIC: 1.5,
            GiftRarity.LEGENDARY: 2.0,
        }
        base *= rarity_multiplier.get(gift.rarity, 1.0)

        if is_liked:
            base *= 1.5
        elif is_hated:
            base *= 0.3

        affinity = float(galgame_user.affinity)
        if affinity < 100:
            base *= 1.2
        elif affinity > 800:
            base *= 0.8

        mood = float(galgame_user.mood)
        mood_factor = 0.8 + (mood / 100) * 0.4
        base *= mood_factor

        trust = float(galgame_user.trust)
        trust_factor = 1.0 + (trust / 100) * 0.3
        base *= trust_factor

        import random

        variation = random.uniform(0.9, 1.1)
        base *= variation

        return round(base, 2)

    async def generate_response(
        self,
        galgame_user: GalgameUser,
        persona: UserPersona | None,
        gift: GiftInfo,
        accepted: bool,
        is_liked: bool,
        reason: str,
    ) -> str:
        """生成回复"""
        try:
            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.RESPONSE_PROMPT.format(
                    persona_context=persona_context,
                    affinity=float(galgame_user.affinity),
                    status=galgame_user.get_status_name(),
                    mood=float(galgame_user.mood),
                    gift_name=gift.name,
                    accept="接受" if accepted else "拒绝",
                    is_liked="是" if is_liked else "否",
                    reason=reason,
                ),
            )

            if response.text is None:
                return self._fallback_response(accepted, is_liked, galgame_user)
            return response.text.strip()

        except Exception as e:
            logger.error(f"生成回复失败: {e}")
            return self._fallback_response(accepted, is_liked, galgame_user)

    def _fallback_response(
        self, accepted: bool, is_liked: bool, galgame_user: GalgameUser
    ) -> str:
        """备用回复"""
        affinity = float(galgame_user.affinity)

        if accepted:
            if is_liked:
                if affinity > 500:
                    return "谢谢！我很喜欢！"
                else:
                    return "谢谢你的礼物..."
            else:
                return "谢谢..."
        else:
            if affinity < 100:
                return "抱歉，我不能收这个..."
            else:
                return "这个...我还是不收了吧"

    async def send_gift(
        self,
        galgame_user: GalgameUser,
        gift_name: str,
        user_console,
        gift_uuid: str,
    ) -> str:
        """发送礼物"""
        from ..models.affinity_log import AffinityLog
        from .galgame_memory import galgame_memory

        gift = self.get_gift_info(gift_name)
        if not gift:
            return f"未知的礼物「{gift_name}」"

        persona = await UserPersona.get_or_none(user_id=galgame_user.user_id)

        is_liked = False
        is_hated = False
        if persona:
            likes = persona.get_likes() + persona.get_favorite_gifts()
            hates = persona.get_dislikes() + persona.get_hated_gifts()
            is_liked = any(item in gift_name for item in likes)
            is_hated = any(h in gift_name for h in hates)

        accepted, _, response = await self.decide_and_respond(
            galgame_user, persona, gift, is_liked
        )

        old_affinity = float(galgame_user.affinity)
        affinity_change = await self.calculate_affinity_change(
            galgame_user, gift, accepted, is_liked, is_hated
        )

        new_affinity = max(
            -500, min(1000, float(galgame_user.affinity) + affinity_change)
        )
        galgame_user.affinity = Decimal(str(new_affinity))
        galgame_user.gift_count += 1
        galgame_user.mood = Decimal(
            str(min(100.0, float(galgame_user.mood) + gift.mood_bonus))
        )

        async with in_transaction():
            await galgame_user.save(update_fields=["affinity", "gift_count", "mood"])

            user_console.props[gift_uuid] -= 1
            await user_console.save(update_fields=["props"])

            await AffinityLog.create_log(
                user_id=galgame_user.user_id,
                player_id=galgame_user.player_id,
                change=affinity_change,
                reason=f"送礼:{gift_name}",
                old_value=old_affinity,
                new_value=float(galgame_user.affinity),
            )

        await galgame_memory.add_memory(
            user_id=galgame_user.user_id,
            player_id=galgame_user.player_id,
            memory_type="gift",
            content=f"收到礼物: {gift_name}",
            custom_importance=5 if is_liked else 3,
        )

        if gift.rarity == GiftRarity.LEGENDARY:
            from ..services.achievement_system import achievement_system

            await achievement_system.check_legendary_gift(galgame_user.player_id)

        result_parts = [
            f"送出礼物: {gift_name}",
            f"好感度变化: {'+' if affinity_change > 0 else ''}{affinity_change:.1f}",
            f"心情: {float(galgame_user.mood):.1f}",
            f"\n{response}",
        ]

        return "\n".join(result_parts)


gift_system = GiftSystem()
