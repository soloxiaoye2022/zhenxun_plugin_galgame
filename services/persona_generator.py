import json

from zhenxun.models.chat_history import ChatHistory
from zhenxun.services.llm import chat
from zhenxun.services.log import logger

from ..models.user_persona import UserPersona

PERSONA_PROMPT = """分析以下聊天记录，提取用户的人设特征。

聊天记录：
{chat_history}

请以JSON格式返回用户人设信息，格式如下：
{{
    "name": "昵称（如果无法确定填null）",
    "gender": "性别估计：男/女/未知",
    "personality": "性格标签（如：傲娇/温柔/高冷/开朗/腹黑等，最多2个）",
    "catchphrase": "口头禅（如果有明显的重复用语）",
    "hobbies": ["兴趣1", "兴趣2"],
    "likes": ["喜欢的事物"],
    "dislikes": ["讨厌的事物"],
    "speaking_style": "说话风格描述"
}}

注意：
1. 只提取能从聊天记录中明确看出的特征，不要臆测
2. 如果聊天记录太少，可以返回空的特征"""

AUTO_UPDATE_PROMPT = """根据以下新消息，分析用户的性格特征：

消息：{message}

请以JSON格式返回分析结果：
{{
    "personality": "性格标签（如：傲娇/温柔/高冷/开朗/腹黑等）",
    "speaking_style": "说话风格（如：喜欢用表情包/说话简洁/喜欢用语气词等）",
    "catchphrase": "可能的口头禅（如果有明显的重复用语）",
    "interests": ["提到的兴趣或爱好"],
    "likes": ["提到喜欢的事物"],
    "dislikes": ["提到讨厌的事物"]
}}

注意：只返回能从这条消息中看出的特征，不确定的填null"""


class PersonaGenerator:
    """人设提取服务"""

    async def generate_persona(
        self, user_id: str, chat_history: list[str] | None = None
    ) -> dict:
        """从聊天历史生成人设"""
        if chat_history is None:
            chat_history = await self._fetch_chat_history(user_id)

        if not chat_history:
            logger.warning(f"用户 {user_id} 没有聊天记录")
            return {}

        history_text = "\n".join([f"用户: {msg}" for msg in chat_history[-100:]])

        try:
            response = await chat(
                message=PERSONA_PROMPT.format(chat_history=history_text),
            )

            if response.text is None:
                logger.warning("LLM 返回空响应")
                return {}

            persona_data = json.loads(response.text)
            persona_data = self._clean_persona_data(persona_data)

            await self._save_persona(user_id, persona_data, is_ai_generated=True)

            logger.info(f"成功生成用户 {user_id} 的人设")
            return persona_data

        except json.JSONDecodeError as e:
            logger.warning(f"人设JSON解析失败: {e}")
            return {}
        except Exception as e:
            logger.error(f"生成人设失败: {e}")
            return {}

    async def auto_update_persona(
        self, user_id: str, message: str
    ) -> UserPersona | None:
        """根据单条消息自动更新人设"""
        try:
            response = await chat(
                message=AUTO_UPDATE_PROMPT.format(message=message),
            )

            if response.text is None:
                logger.debug("LLM 返回空响应")
                return None

            analysis = json.loads(response.text)

        except Exception as e:
            logger.debug(f"分析消息失败: {e}")
            return None

        persona, created = await UserPersona.get_or_create_persona(user_id=user_id)

        if created:
            persona.is_ai_generated = True

        if analysis.get("personality") and not persona.personality:
            persona.personality = analysis["personality"]

        if analysis.get("speaking_style") and not persona.speaking_style:
            persona.speaking_style = analysis["speaking_style"]

        if analysis.get("catchphrase"):
            existing = persona.catchphrase or ""
            if analysis["catchphrase"] not in existing:
                if existing:
                    persona.catchphrase = existing + "\n" + analysis["catchphrase"]
                else:
                    persona.catchphrase = analysis["catchphrase"]

        if analysis.get("interests"):
            existing_hobbies = set(persona.get_hobbies())
            new_hobbies = [
                h for h in analysis["interests"] if h and h not in existing_hobbies
            ]
            if new_hobbies:
                current = persona.hobbies or ""
                persona.hobbies = (
                    current + "\n" + "\n".join(new_hobbies)
                    if current
                    else "\n".join(new_hobbies)
                )

        if analysis.get("likes"):
            existing_likes = set(persona.get_likes())
            new_likes = [
                item
                for item in analysis["likes"]
                if item and item not in existing_likes
            ]
            if new_likes:
                current = persona.likes or ""
                persona.likes = (
                    current + "\n" + "\n".join(new_likes)
                    if current
                    else "\n".join(new_likes)
                )

        if analysis.get("dislikes"):
            existing_dislikes = set(persona.get_dislikes())
            new_dislikes = [
                d for d in analysis["dislikes"] if d and d not in existing_dislikes
            ]
            if new_dislikes:
                current = persona.dislikes or ""
                persona.dislikes = (
                    current + "\n" + "\n".join(new_dislikes)
                    if current
                    else "\n".join(new_dislikes)
                )

        persona.version += 1
        await persona.save()
        return persona

    async def _fetch_chat_history(self, user_id: str, limit: int = 100) -> list[str]:
        """获取聊天历史"""
        messages = list(
            await ChatHistory.filter(user_id=user_id)
            .order_by("-create_time")
            .limit(limit)
            .values_list("plain_text", flat=True)
        )
        return [str(msg) for msg in messages if msg]

    async def _save_persona(
        self,
        user_id: str,
        persona_data: dict,
        is_ai_generated: bool = False,
    ) -> UserPersona:
        """保存人设到数据库"""
        persona, created = await UserPersona.update_or_create(
            user_id=user_id,
            defaults={
                "name": persona_data.get("name"),
                "gender": persona_data.get("gender"),
                "personality": persona_data.get("personality"),
                "catchphrase": persona_data.get("catchphrase"),
                "hobbies": "\n".join(persona_data.get("hobbies", []))
                if persona_data.get("hobbies")
                else None,
                "likes": "\n".join(persona_data.get("likes", []))
                if persona_data.get("likes")
                else None,
                "dislikes": "\n".join(persona_data.get("dislikes", []))
                if persona_data.get("dislikes")
                else None,
                "speaking_style": persona_data.get("speaking_style"),
                "is_ai_generated": is_ai_generated,
            },
        )
        if not created:
            persona.version += 1
            await persona.save(update_fields=["version"])
        return persona

    def _clean_persona_data(self, data: dict) -> dict:
        """清理人设数据"""
        cleaned = {}

        if data.get("name"):
            cleaned["name"] = str(data["name"])[:255]

        if data.get("gender") in ["男", "女", "未知"]:
            cleaned["gender"] = data["gender"]

        if data.get("personality"):
            cleaned["personality"] = str(data["personality"])[:100]

        if data.get("catchphrase"):
            cleaned["catchphrase"] = str(data["catchphrase"])[:500]

        if isinstance(data.get("hobbies"), list):
            cleaned["hobbies"] = [str(i) for i in data["hobbies"][:20] if i]

        if isinstance(data.get("speaking_style"), str):
            cleaned["speaking_style"] = data["speaking_style"][:500]

        if isinstance(data.get("likes"), list):
            cleaned["likes"] = [str(i) for i in data["likes"][:10] if i]

        if isinstance(data.get("dislikes"), list):
            cleaned["dislikes"] = [str(i) for i in data["dislikes"][:10] if i]

        return cleaned


persona_generator = PersonaGenerator()
