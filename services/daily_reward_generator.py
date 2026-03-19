from datetime import date
import random
from typing import ClassVar

from zhenxun.services.llm import chat
from zhenxun.services.log import logger

from ..models.daily_reward_config import DailyRewardConfig
from ..models.galgame_user import GalgameUser


class DailyRewardGenerator:
    """每日奖励生成器 - AI生成个性化奖励"""

    BASE_REWARDS: ClassVar[dict] = {
        "interact": {"gold": 100, "affinity": 2.0},
        "gift": {"gold": 200, "affinity": 5.0},
        "chat": {"gold": 150, "affinity": 3.0},
        "all": {"gold": 500, "affinity": 10.0},
    }

    VARIATION_RANGE: ClassVar[dict] = {
        "gold": (0.8, 1.5),
        "affinity": (0.5, 2.0),
    }

    FORTUNE_TEMPLATES: ClassVar[list] = [
        "今天运势不错，可能会有好事发生哦~",
        "保持好心情，好运自然来！",
        "今天适合多和人交流，会有意外收获~",
        "贵人就在身边，多留意身边的人吧~",
        "今天桃花运不错，要不要主动一点？",
        "心情美美的一天，继续保持！",
        "今天适合送礼，对方会很开心的~",
        "勇敢一点，告白成功率会更高哦！",
        "今天适合互动，好感度会涨得很快~",
        "保持真诚，对方会感受到你的心意~",
    ]

    TASK_DESCRIPTIONS: ClassVar[dict] = {
        "interact": [
            "和TA互动吧，让关系更进一步~",
            "今天的互动会有意外惊喜哦~",
            "多互动能增加好感度~",
            "互动是增进感情的好方法~",
        ],
        "gift": [
            "送一份礼物表达心意吧~",
            "送礼是打动TA的好方法~",
            "精心挑选的礼物会让TA开心~",
            "一份礼物，一份心意~",
        ],
        "chat": [
            "多聊天能增进了解~",
            "聊天是拉近距离的最好方式~",
            "今天多和群里的小伙伴聊天吧~",
            "活跃气氛，让大家开心~",
        ],
        "all": [
            "完成所有任务，奖励翻倍！",
            "今天的努力会有丰厚回报~",
            "全部完成有额外惊喜哦~",
            "坚持就是胜利，加油！",
        ],
    }

    @classmethod
    async def generate_for_player(
        cls, player_id: str, config: DailyRewardConfig
    ) -> None:
        """为玩家生成今日奖励配置"""
        galgame_user = await GalgameUser.filter(player_id=player_id).first()

        player_info = ""
        if galgame_user:
            player_info = f"""
玩家攻略状态：
- 好感度: {float(galgame_user.affinity):.1f}
- 心情: {float(galgame_user.mood):.1f}
- 信任度: {float(galgame_user.trust):.1f}
- 关系状态: {galgame_user.status}
- 互动次数: {galgame_user.interaction_count}
- 送礼次数: {galgame_user.gift_count}
"""

        try:
            ai_result = await cls._generate_with_ai(player_id, player_info)
            if ai_result:
                cls._apply_ai_result(config, ai_result)
                await config.save()
                return
        except Exception as e:
            logger.warning(f"AI生成每日奖励失败，使用随机生成: {e}")

        cls._apply_random_rewards(config)
        await config.save()

    @classmethod
    async def _generate_with_ai(cls, player_id: str, player_info: str) -> dict | None:
        """使用AI生成奖励配置"""
        prompt = f"""你是一个游戏策划，需要为玩家生成今日的任务奖励配置。
{player_info}
请根据玩家状态，生成适合的每日任务奖励。返回JSON格式：
{{
    "interact": {{
        "gold": 金币数量(50-200),
        "affinity": 好感度奖励(1.0-5.0),
        "description": "任务描述(简短鼓励的话)"
    }},
    "gift": {{
        "gold": 金币数量(100-400),
        "affinity": 好感度奖励(2.0-10.0),
        "description": "任务描述"
    }},
    "chat": {{
        "gold": 金币数量(80-300),
        "affinity": 好感度奖励(1.5-6.0),
        "description": "任务描述"
    }},
    "all": {{
        "gold": 金币数量(300-1000),
        "affinity": 好感度奖励(5.0-20.0),
        "description": "任务描述"
    }},
    "daily_fortune": "今日运势/鼓励语(一句话)"
}}

注意：
1. 好感度低的玩家可以给更高奖励鼓励
2. 心情低的玩家可以给鼓励性描述
3. 关系亲密的玩家可以给特殊奖励
4. 只返回JSON，不要其他内容"""

        try:
            response = await chat(message=prompt)
            if response.text:
                import json

                text = response.text.strip()
                if text.startswith("```"):
                    text = text.split("\n", 1)[1]
                    text = text.rsplit("```", 1)[0]
                return json.loads(text)
        except Exception as e:
            logger.debug(f"AI生成解析失败: {e}")

        return None

    @classmethod
    def _apply_ai_result(cls, config: DailyRewardConfig, result: dict) -> None:
        """应用AI生成的结果"""
        if "interact" in result:
            config.interact_gold = result["interact"].get("gold", 100)
            config.interact_affinity = result["interact"].get("affinity", 2.0)
            config.interact_description = result["interact"].get("description", "")

        if "gift" in result:
            config.gift_gold = result["gift"].get("gold", 200)
            config.gift_affinity = result["gift"].get("affinity", 5.0)
            config.gift_description = result["gift"].get("description", "")

        if "chat" in result:
            config.chat_gold = result["chat"].get("gold", 150)
            config.chat_affinity = result["chat"].get("affinity", 3.0)
            config.chat_description = result["chat"].get("description", "")

        if "all" in result:
            config.all_gold = result["all"].get("gold", 500)
            config.all_affinity = result["all"].get("affinity", 10.0)
            config.all_description = result["all"].get("description", "")

        if "daily_fortune" in result:
            config.daily_fortune = result["daily_fortune"]

    @classmethod
    def _apply_random_rewards(cls, config: DailyRewardConfig) -> None:
        """应用随机生成的奖励"""
        gold_range = cls.VARIATION_RANGE["gold"]
        aff_range = cls.VARIATION_RANGE["affinity"]

        config.interact_gold = int(
            cls.BASE_REWARDS["interact"]["gold"]
            * random.uniform(gold_range[0], gold_range[1])
        )
        config.interact_affinity = round(
            cls.BASE_REWARDS["interact"]["affinity"]
            * random.uniform(aff_range[0], aff_range[1]),
            2,
        )
        config.interact_description = random.choice(cls.TASK_DESCRIPTIONS["interact"])

        config.gift_gold = int(
            cls.BASE_REWARDS["gift"]["gold"]
            * random.uniform(gold_range[0], gold_range[1])
        )
        config.gift_affinity = round(
            cls.BASE_REWARDS["gift"]["affinity"]
            * random.uniform(aff_range[0], aff_range[1]),
            2,
        )
        config.gift_description = random.choice(cls.TASK_DESCRIPTIONS["gift"])

        config.chat_gold = int(
            cls.BASE_REWARDS["chat"]["gold"]
            * random.uniform(gold_range[0], gold_range[1])
        )
        config.chat_affinity = round(
            cls.BASE_REWARDS["chat"]["affinity"]
            * random.uniform(aff_range[0], aff_range[1]),
            2,
        )
        config.chat_description = random.choice(cls.TASK_DESCRIPTIONS["chat"])

        config.all_gold = int(
            cls.BASE_REWARDS["all"]["gold"]
            * random.uniform(gold_range[0], gold_range[1])
        )
        config.all_affinity = round(
            cls.BASE_REWARDS["all"]["affinity"]
            * random.uniform(aff_range[0], aff_range[1]),
            2,
        )
        config.all_description = random.choice(cls.TASK_DESCRIPTIONS["all"])

        config.daily_fortune = random.choice(cls.FORTUNE_TEMPLATES)

    @classmethod
    async def regenerate_all(cls) -> int:
        """重新生成所有玩家的今日奖励（用于0点刷新）"""
        today = date.today()
        await DailyRewardConfig.filter(task_date=today).delete()

        all_users = (
            await GalgameUser.all().distinct().values_list("player_id", flat=True)
        )

        count = 0
        for player_id in all_users:
            try:
                await DailyRewardConfig.get_or_create_today(str(player_id))
                count += 1
            except Exception as e:
                logger.warning(f"生成玩家 {player_id} 奖励失败: {e}")

        logger.info(f"已为 {count} 位玩家生成今日奖励配置")
        return count


daily_reward_generator = DailyRewardGenerator()
