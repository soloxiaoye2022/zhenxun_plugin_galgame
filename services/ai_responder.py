from datetime import datetime

from zhenxun.services.llm import chat
from zhenxun.services.log import logger

from ..models.galgame_user import GalgameUser
from ..models.user_persona import UserPersona


class AIResponder:
    """AI回复生成器 - 根据人设和关系状态生成动态回复"""

    RESPONSE_PROMPT = """你现在要扮演一个被攻略的角色，根据以下信息生成回复：

【角色人设】
{persona_context}

【当前关系】
- 关系状态: {status}
- 好感度: {affinity}/1000
- 心情: {mood}/100
- 信任度: {trust}/100

【互动场景】
玩家进行了以下互动: {action}
具体内容: {content}

【回复要求】
1. 严格符合角色人设的性格和说话风格
2. 根据好感度调整态度（好感度低时冷淡，高时热情）
3. 根据心情调整语气
4. 回复要简短（1-3句话），像聊天一样自然
5. 可以适当使用表情符号
6. 如果有口头禅，要自然地使用

请直接生成角色的回复，不要有任何解释："""

    GIFT_RESPONSE_PROMPT = """你现在要扮演一个收到礼物的角色：

【角色人设】
{persona_context}

【当前关系】
- 关系状态: {status}
- 好感度: {affinity}/1000

【礼物信息】
玩家送了: {gift}
是否喜欢: {is_liked}

【回复要求】
1. 根据是否喜欢表达相应的情绪
2. 符合角色性格
3. 简短自然（1-2句话）

请直接生成回复："""

    CONFESSION_RESPONSE_PROMPT = """你现在要扮演一个被表白的角色：

【角色人设】
{persona_context}

【当前关系】
- 好感度: {affinity}/1000
- 关系状态: {status}
- 是否接受: {accept}

【回复要求】
1. 如果接受：表达开心和害羞，可以说"我也喜欢你"之类的话
2. 如果拒绝：委婉地表达，可以说"对不起，我还没准备好"之类的话
3. 符合角色性格
4. 简短真诚（1-3句话）

请直接生成回复："""

    DAILY_GREETING_PROMPT = """根据角色人设生成一句日常问候：

【角色人设】
{persona_context}

【时间】
{time_of_day}

【要求】
1. 符合角色性格
2. 简短自然（1句话）
3. 可以使用口头禅

请直接生成问候："""

    async def generate_interaction_response(
        self,
        galgame_user: GalgameUser,
        persona: UserPersona | None,
        action: str,
        content: str = "",
    ) -> str:
        """生成交互回复"""
        try:
            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.RESPONSE_PROMPT.format(
                    persona_context=persona_context,
                    status=galgame_user.get_status_name(),
                    affinity=float(galgame_user.affinity),
                    mood=float(galgame_user.mood),
                    trust=float(galgame_user.trust),
                    action=action,
                    content=content or action,
                )
            )

            if response.text is None:
                return self._fallback_response(action, galgame_user)

            return response.text.strip()

        except Exception as e:
            logger.error(f"生成回复失败: {e}")
            return self._fallback_response(action, galgame_user)

    async def generate_gift_response(
        self,
        galgame_user: GalgameUser,
        persona: UserPersona | None,
        gift: str,
        is_liked: bool,
    ) -> str:
        """生成送礼回复"""
        try:
            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.GIFT_RESPONSE_PROMPT.format(
                    persona_context=persona_context,
                    status=galgame_user.get_status_name(),
                    affinity=float(galgame_user.affinity),
                    gift=gift,
                    is_liked="喜欢" if is_liked else "不太喜欢",
                )
            )

            if response.text is None:
                if is_liked:
                    return f"谢谢你的{gift}！我很喜欢~"
                else:
                    return "谢谢...不过我不太需要这个呢"
            return response.text.strip()

        except Exception as e:
            logger.error(f"生成送礼回复失败: {e}")
            if is_liked:
                return f"谢谢你的{gift}！我很喜欢~"
            else:
                return "谢谢...不过我不太需要这个呢"

    async def generate_confession_response(
        self,
        galgame_user: GalgameUser,
        persona: UserPersona | None,
        accept: bool,
    ) -> str:
        """生成告白回复"""
        try:
            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.CONFESSION_RESPONSE_PROMPT.format(
                    persona_context=persona_context,
                    affinity=float(galgame_user.affinity),
                    status=galgame_user.get_status_name(),
                    accept="接受" if accept else "拒绝",
                )
            )

            if response.text is None:
                if accept:
                    return "我...我也喜欢你！"
                else:
                    return "对不起，我还没准备好..."
            return response.text.strip()

        except Exception as e:
            logger.error(f"生成告白回复失败: {e}")
            if accept:
                return "我...我也喜欢你！"
            else:
                return "对不起，我还没准备好..."

    async def generate_daily_greeting(
        self,
        persona: UserPersona | None,
    ) -> str:
        """生成日常问候"""
        try:
            hour = datetime.now().hour
            if 5 <= hour < 12:
                time_of_day = "早上"
            elif 12 <= hour < 18:
                time_of_day = "下午"
            else:
                time_of_day = "晚上"

            persona_context = (
                persona.to_prompt_context() if persona else "普通群友，性格随和友善"
            )

            response = await chat(
                message=self.DAILY_GREETING_PROMPT.format(
                    persona_context=persona_context,
                    time_of_day=time_of_day,
                )
            )

            if response.text is None:
                return "早安~"
            return response.text.strip()

        except Exception as e:
            logger.error(f"生成问候失败: {e}")
            return "早安~"

    def _fallback_response(self, action: str, galgame_user: GalgameUser) -> str:
        """备用回复"""
        affinity = float(galgame_user.affinity)

        if affinity < 100:
            responses = {
                "打招呼": "嗯，你好。",
                "聊天": "...有什么事吗？",
                "夸奖": "...谢谢。",
                "安慰": "我没事。",
            }
        elif affinity < 300:
            responses = {
                "打招呼": "你好呀~",
                "聊天": "嗯嗯，说说看~",
                "夸奖": "哈哈，谢谢夸奖！",
                "安慰": "谢谢关心~",
            }
        else:
            responses = {
                "打招呼": "你来啦！",
                "聊天": "好呀好呀，聊什么？",
                "夸奖": "嘿嘿，你真会说话~",
                "安慰": "有你在真好~",
            }

        return responses.get(action, "嗯...")


ai_responder = AIResponder()
