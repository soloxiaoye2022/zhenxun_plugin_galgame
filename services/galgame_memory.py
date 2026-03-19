from typing import ClassVar

from zhenxun.services.llm import chat
from zhenxun.services.log import logger

from ..models.user_memory import UserMemory


class GalgameMemory:
    """攻略记忆系统"""

    MEMORY_TYPES: ClassVar[dict[str, dict[str, int]]] = {
        "chat": {"importance": 3, "expire_days": 30},
        "event": {"importance": 8, "expire_days": 365},
        "gift": {"importance": 5, "expire_days": 90},
        "revelation": {"importance": 9, "expire_days": 365},
        "conflict": {"importance": 7, "expire_days": 60},
        "milestone": {"importance": 10, "expire_days": 365},
        "summary": {"importance": 6, "expire_days": 90},
    }

    async def add_memory(
        self,
        user_id: str,
        player_id: str,
        memory_type: str,
        content: str,
        sentiment: float | None = None,
        emotion_tags: list | None = None,
        custom_importance: int | None = None,
    ) -> UserMemory:
        """添加新记忆"""
        config = self.MEMORY_TYPES.get(
            memory_type, {"importance": 3, "expire_days": 30}
        )
        importance = custom_importance or config["importance"]

        return await UserMemory.create_memory(
            user_id=user_id,
            player_id=player_id,
            memory_type=memory_type,
            content=content,
            importance=importance,
            sentiment=sentiment,
            emotion_tags=emotion_tags,
        )

    async def get_context_for_chat(
        self,
        user_id: str,
        player_id: str,
        max_memories: int = 20,
    ) -> str:
        """获取用于聊天的记忆上下文"""
        memories = await UserMemory.get_recent_memories(
            user_id=user_id,
            player_id=player_id,
            limit=max_memories,
            min_importance=3,
        )

        if not memories:
            return ""

        context_parts = []
        for memory in memories:
            type_prefix = {
                "chat": "[对话]",
                "event": "[事件]",
                "gift": "[礼物]",
                "revelation": "[表白]",
                "conflict": "[冲突]",
                "milestone": "[里程碑]",
                "summary": "[摘要]",
            }.get(memory.memory_type, "[记忆]")

            context_parts.append(f"{type_prefix} {memory.content}")

        return "\n".join(context_parts)

    async def get_important_memories_summary(
        self,
        user_id: str,
        player_id: str,
    ) -> str:
        """获取重要记忆摘要"""
        memories = await UserMemory.get_important_memories(
            user_id=user_id,
            player_id=player_id,
            limit=10,
        )

        if not memories:
            return "暂无重要记忆"

        summary_parts = []
        for memory in memories:
            summary_parts.append(f"- {memory.content}")

        return "\n".join(summary_parts)

    async def summarize_old_memories(
        self,
        user_id: str,
        player_id: str,
        batch_size: int = 30,
    ) -> bool:
        """压缩旧记忆为摘要"""
        old_memories = list(
            await UserMemory.filter(
                user_id=user_id,
                player_id=player_id,
                importance__lt=5,
                memory_type="chat",
            )
            .order_by("create_time")
            .limit(batch_size)
            .values_list("content", flat=True)
        )

        if len(old_memories) < batch_size // 2:
            return False

        try:
            content = "\n".join([f"- {m}" for m in old_memories])
            response = await chat(
                message=f"请总结以下对话记录的关键信息，用简洁的语言描述：\n\n{content}",
            )

            if response.text is None:
                logger.warning("LLM 返回空响应，跳过记忆压缩")
                return False

            await self.add_memory(
                user_id=user_id,
                player_id=player_id,
                memory_type="summary",
                content=f"[历史摘要] {response.text}",
                custom_importance=6,
            )

            await UserMemory.cleanup_old_memories(
                user_id=user_id,
                player_id=player_id,
                keep_count=100,
            )

            logger.info(f"压缩了 {len(old_memories)} 条旧记忆")
            return True

        except Exception as e:
            logger.error(f"压缩记忆失败: {e}")
            return False

    async def search_similar_memories(
        self,
        user_id: str,
        player_id: str,
        query: str,
        limit: int = 5,
    ) -> list[UserMemory]:
        """搜索相似记忆（简化版，基于关键词）"""
        keywords = set(query.split())

        memories = await UserMemory.get_recent_memories(
            user_id=user_id,
            player_id=player_id,
            limit=50,
        )

        scored_memories = []
        for memory in memories:
            score = sum(1 for kw in keywords if kw in memory.content)
            if score > 0:
                scored_memories.append((score, memory))

        scored_memories.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored_memories[:limit]]

    async def clear_memories(
        self,
        user_id: str,
        player_id: str,
        keep_important: bool = True,
    ) -> int:
        """清空记忆"""
        if keep_important:
            deleted = await UserMemory.filter(
                user_id=user_id,
                player_id=player_id,
                importance__lt=7,
            ).delete()
        else:
            deleted = await UserMemory.filter(
                user_id=user_id,
                player_id=player_id,
            ).delete()

        logger.info(f"清空了 {deleted} 条记忆")
        return deleted


galgame_memory = GalgameMemory()
