from collections import OrderedDict
from decimal import Decimal

from nonebot import on_message
from nonebot.adapters.onebot.v11 import GroupMessageEvent

from zhenxun.services.llm import chat
from zhenxun.services.log import logger

from .models.daily_task import DailyTask
from .models.galgame_user import GalgameUser
from .models.user_persona import UserPersona
from .services.galgame_memory import galgame_memory
from .services.persona_generator import persona_generator

chat_watcher = on_message(priority=99, block=False)

AUTO_ANALYSIS_INTERVAL = 50
_MAX_COUNTER_SIZE = 1000


class _LRUCounter:
    """带大小限制的LRU计数器，防止内存泄漏"""

    def __init__(self, max_size: int = _MAX_COUNTER_SIZE):
        self._data: OrderedDict[str, int] = OrderedDict()
        self._max_size = max_size

    def get(self, key: str, default: int = 0) -> int:
        return self._data.get(key, default)

    def increment(self, key: str) -> int:
        if key in self._data:
            self._data.move_to_end(key)
            self._data[key] += 1
        else:
            if len(self._data) >= self._max_size:
                self._data.popitem(last=False)
            self._data[key] = 1
        return self._data[key]

    def reset(self, key: str):
        if key in self._data:
            del self._data[key]


_AUTO_ANALYSIS_COUNTERS = _LRUCounter()


@chat_watcher.handle()
async def _(event: GroupMessageEvent):
    """监听群聊消息，自动更新攻略数据和人设"""
    user_id = str(event.user_id)
    group_id = str(event.group_id)
    message = event.get_plaintext()

    if not message:
        return

    logger.info(
        f"聊天监听器触发: user_id={user_id}, "
        f"group_id={group_id}, message={message[:50]}"
    )

    galgame_users = list(await GalgameUser.filter(user_id=user_id))
    player_ids = [gu.player_id for gu in galgame_users]
    logger.info(f"正在攻略该用户的人: {player_ids}")
    for pid in player_ids:
        await DailyTask.increment_chat(pid)
        logger.info(f"为玩家 {pid} 增加聊天计数")

    await DailyTask.increment_chat(user_id)
    logger.info(f"为发言者 {user_id} 增加聊天计数")

    sentiment = await _analyze_sentiment(message)

    for galgame_user in galgame_users:
        try:
            mood_change = sentiment * 3
            new_mood = max(0, min(100, float(galgame_user.mood) + mood_change))
            galgame_user.mood = Decimal(str(new_mood))

            if sentiment > 0.3:
                trust_change = 0.5
            elif sentiment < -0.3:
                trust_change = -0.2
            else:
                trust_change = 0.1

            new_trust = max(0, min(100, float(galgame_user.trust) + trust_change))
            galgame_user.trust = Decimal(str(new_trust))

            await galgame_user.save(update_fields=["mood", "trust"])

            await galgame_memory.add_memory(
                user_id=user_id,
                player_id=galgame_user.player_id,
                memory_type="chat",
                content=message[:200],
                custom_importance=2,
                sentiment=sentiment,
            )

        except Exception as e:
            logger.warning(f"更新攻略数据失败: {e}")

    await _maybe_auto_analyze_persona(user_id, message)


async def _analyze_sentiment(message: str, use_ai: bool = False) -> float:
    """分析情感，默认使用本地分析，复杂情况自动切换AI

    Args:
        message: 消息内容
        use_ai: 是否强制使用AI分析
    """
    local_result = _local_sentiment_analysis(message)

    if use_ai:
        return await _ai_sentiment_analysis(message)

    if abs(local_result) < 0.1 and len(message) > 20:
        return await _ai_sentiment_analysis(message, fallback=local_result)

    return local_result


async def _ai_sentiment_analysis(message: str, fallback: float = 0.0) -> float:
    """AI情感分析"""
    try:
        prompt = """分析以下消息的情感倾向，返回一个-1到1之间的数值：
-1 表示非常负面
0 表示中性
1 表示非常正面

消息内容：
{message}"""
        response = await chat(
            message=prompt.format(message=message),
        )

        if response.text is None:
            return fallback
        text = response.text.strip()
        try:
            sentiment = float(text)
            return max(-1.0, min(1.0, sentiment))
        except ValueError:
            return fallback

    except Exception as e:
        logger.debug(f"AI情感分析失败: {e}")
        return fallback


async def _maybe_auto_analyze_persona(user_id: str, message: str):
    """可能自动分析人设"""
    counter_key = user_id
    count = _AUTO_ANALYSIS_COUNTERS.increment(counter_key)

    if count < AUTO_ANALYSIS_INTERVAL:
        return

    _AUTO_ANALYSIS_COUNTERS.reset(counter_key)

    persona = await UserPersona.get_or_none(user_id=user_id)

    if persona and not persona.is_ai_generated:
        logger.debug(f"用户 {user_id} 已手动设置人设，跳过自动分析")
        return

    if len(message) < 10:
        return

    try:
        await persona_generator.auto_update_persona(user_id, message)
        logger.info(f"自动分析用户 {user_id} 的人设")
    except Exception as e:
        logger.warning(f"自动分析人设失败: {e}")


def _local_sentiment_analysis(text: str) -> float:
    """本地简单情感分析"""
    positive_words = [
        "开心",
        "高兴",
        "快乐",
        "喜欢",
        "爱",
        "棒",
        "好",
        "太好了",
        "谢谢",
        "感谢",
        "哈哈",
        "嘻嘻",
        "可爱",
        "厉害",
        "牛逼",
        "666",
        "赞",
        "优秀",
        "完美",
        "太棒了",
        "真棒",
        "好的",
        "好的呢",
        "好呀",
        "好哒",
        "么么哒",
        "爱你",
        "想你",
        "嘿嘿",
        "哇",
        "太强了",
        "绝了",
        "牛",
        "厉害了",
    ]
    negative_words = [
        "难过",
        "伤心",
        "不开心",
        "讨厌",
        "烦",
        "累",
        "困",
        "无聊",
        "无语",
        "服了",
        "醉了",
        "恶心",
        "垃圾",
        "滚",
        "闭嘴",
        "烦人",
        "吵死了",
        "好烦",
        "心累",
        "崩溃",
        "气死",
        "烦死",
        "讨厌死",
        "恶心死",
        "滚蛋",
        "傻",
    ]

    text_lower = text.lower()
    positive_count = sum(1 for word in positive_words if word in text_lower)
    negative_count = sum(1 for word in negative_words if word in text_lower)

    total = positive_count + negative_count
    if total == 0:
        sentiment = 0.0

    else:
        sentiment = (positive_count - negative_count) / total

    return sentiment
