# pyright: reportIncompatibleVariableOverride=false
from typing import ClassVar

from tortoise import fields

from zhenxun.services.db_context import Model


class UserMemory(Model):
    """持久化记忆存储

    注意：全局同步，不再按群区分
    """

    id = fields.IntField(pk=True)
    user_id = fields.CharField(255, description="被攻略用户ID")
    player_id = fields.CharField(255, description="攻略者ID")

    memory_type = fields.CharField(50, description="记忆类型")
    content = fields.TextField(description="记忆内容")
    importance = fields.IntField(default=1, description="重要性 1-10")

    sentiment = fields.DecimalField(5, 2, null=True, description="情感值 -1到1")
    emotion_tags = fields.JSONField(default=list, description="情感标签")

    embedding = fields.BinaryField(null=True, description="向量嵌入")

    create_time = fields.DatetimeField(auto_now_add=True, description="创建时间")
    expire_time = fields.DatetimeField(null=True, description="过期时间")

    class Meta:
        table = "galgame_memories"
        indexes: ClassVar = [("user_id", "player_id", "importance")]

    @classmethod
    async def get_recent_memories(
        cls,
        user_id: str,
        player_id: str,
        limit: int = 20,
        min_importance: int = 1,
    ) -> list["UserMemory"]:
        """获取最近的记忆"""
        return list(
            await cls.filter(
                user_id=user_id,
                player_id=player_id,
                importance__gte=min_importance,
            )
            .order_by("-create_time")
            .limit(limit)
        )

    @classmethod
    async def get_important_memories(
        cls,
        user_id: str,
        player_id: str,
        limit: int = 10,
    ) -> list["UserMemory"]:
        """获取重要记忆"""
        return list(
            await cls.filter(
                user_id=user_id,
                player_id=player_id,
            )
            .order_by("-importance", "-create_time")
            .limit(limit)
        )

    @classmethod
    async def create_memory(
        cls,
        user_id: str,
        player_id: str,
        memory_type: str,
        content: str,
        importance: int = 5,
        sentiment: float | None = None,
        emotion_tags: list | None = None,
    ) -> "UserMemory":
        """创建新记忆"""
        return await cls.create(
            user_id=user_id,
            player_id=player_id,
            memory_type=memory_type,
            content=content,
            importance=importance,
            sentiment=sentiment,
            emotion_tags=emotion_tags or [],
        )

    @classmethod
    async def cleanup_old_memories(
        cls,
        user_id: str,
        player_id: str,
        keep_count: int = 100,
    ):
        """清理旧记忆"""
        memories = list(
            await cls.filter(
                user_id=user_id,
                player_id=player_id,
                importance__lt=5,
            )
            .order_by("-create_time")
            .offset(keep_count)
            .values_list("id", flat=True)
        )

        if memories:
            await cls.filter(id__in=memories).delete()
            return len(memories)
        return 0

    def __str__(self) -> str:
        return f"UserMemory(type={self.memory_type}, importance={self.importance})"
