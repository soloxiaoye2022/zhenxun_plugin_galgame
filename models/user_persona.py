# pyright: reportIncompatibleVariableOverride=false
from tortoise import fields

from zhenxun.services.db_context import Model


class UserPersona(Model):
    """用户人设模板 - 支持自定义

    注意：全局同步，不再按群区分
    """

    id = fields.IntField(pk=True)
    user_id = fields.CharField(255, description="用户ID")

    name = fields.CharField(255, null=True, description="昵称")
    gender = fields.CharField(20, null=True, description="性别")

    personality = fields.CharField(
        100, null=True, description="性格标签，如'傲娇/温柔/高冷'"
    )
    catchphrase = fields.TextField(null=True, description="口头禅，每行一个")
    hobbies = fields.TextField(null=True, description="兴趣爱好，每行一个")

    likes = fields.TextField(null=True, description="喜欢的事物，每行一个")
    dislikes = fields.TextField(null=True, description="讨厌的事物，每行一个")
    triggers = fields.TextField(null=True, description="雷点/敏感话题，每行一个")

    speaking_style = fields.TextField(null=True, description="说话风格描述")
    background_story = fields.TextField(null=True, description="背景故事/人设背景")

    favorite_gifts = fields.TextField(null=True, description="最喜欢的礼物，每行一个")
    hated_gifts = fields.TextField(null=True, description="最讨厌的礼物，每行一个")

    custom_responses = fields.JSONField(
        default=dict, description="自定义回复 {场景: 回复}"
    )

    is_public = fields.BooleanField(default=True, description="是否公开人设")
    is_ai_generated = fields.BooleanField(default=False, description="是否AI生成")

    version = fields.IntField(default=1)
    last_updated = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "galgame_personas"
        unique_together = ("user_id",)

    @classmethod
    async def get_or_create_persona(cls, user_id: str) -> tuple["UserPersona", bool]:
        return await cls.get_or_create(user_id=user_id)

    def get_catchphrases(self) -> list[str]:
        """获取口头禅列表"""
        if not self.catchphrase:
            return []
        return [p.strip() for p in self.catchphrase.split("\n") if p.strip()]

    def get_hobbies(self) -> list[str]:
        """获取兴趣列表"""
        if not self.hobbies:
            return []
        return [h.strip() for h in self.hobbies.split("\n") if h.strip()]

    def get_likes(self) -> list[str]:
        """获取喜欢的事物"""
        if not self.likes:
            return []
        return [item.strip() for item in self.likes.split("\n") if item.strip()]

    def get_dislikes(self) -> list[str]:
        """获取讨厌的事物"""
        if not self.dislikes:
            return []
        return [d.strip() for d in self.dislikes.split("\n") if d.strip()]

    def get_favorite_gifts(self) -> list[str]:
        """获取喜欢的礼物"""
        if not self.favorite_gifts:
            return []
        return [g.strip() for g in self.favorite_gifts.split("\n") if g.strip()]

    def get_hated_gifts(self) -> list[str]:
        """获取讨厌的礼物"""
        if not self.hated_gifts:
            return []
        return [g.strip() for g in self.hated_gifts.split("\n") if g.strip()]

    def to_prompt_context(self) -> str:
        """生成用于LLM的人设上下文"""
        parts = []

        if self.name:
            parts.append(f"昵称: {self.name}")
        if self.gender:
            parts.append(f"性别: {self.gender}")
        if self.personality:
            parts.append(f"性格: {self.personality}")

        hobbies = self.get_hobbies()
        if hobbies:
            parts.append(f"兴趣: {','.join(hobbies[:5])}")

        if self.speaking_style:
            parts.append(f"说话风格: {self.speaking_style}")

        catchphrases = self.get_catchphrases()
        if catchphrases:
            parts.append(f"口头禅: {','.join(catchphrases[:3])}")

        likes = self.get_likes()
        if likes:
            parts.append(f"喜欢: {','.join(likes[:3])}")

        dislikes = self.get_dislikes()
        if dislikes:
            parts.append(f"讨厌: {','.join(dislikes[:3])}")

        if self.background_story:
            parts.append(f"背景: {self.background_story[:200]}")

        return "\n".join(parts)

    def __str__(self) -> str:
        return (
            f"UserPersona(user={self.user_id}, "
            f"name={self.name}, personality={self.personality})"
        )
