# pyright: reportIncompatibleVariableOverride=false
from tortoise import fields

from zhenxun.services.db_context import Model


class RelationEdge(Model):
    """关系图谱边

    注意：全局同步，不再按群区分
    """

    id = fields.IntField(pk=True)
    user_id_1 = fields.CharField(255, description="用户1")
    user_id_2 = fields.CharField(255, description="用户2")

    relation_type = fields.CharField(50, description="关系类型")
    strength = fields.DecimalField(5, 2, default=0.5, description="关系强度 0-1")

    description = fields.TextField(null=True, description="关系描述")
    source = fields.CharField(50, default="auto", description="来源")

    create_time = fields.DatetimeField(auto_now_add=True)
    update_time = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "galgame_relations"
        unique_together = ("user_id_1", "user_id_2")

    @classmethod
    async def get_or_create_relation(
        cls,
        user_id_1: str,
        user_id_2: str,
        relation_type: str = "stranger",
    ) -> tuple["RelationEdge", bool]:
        """获取或创建关系"""
        u1, u2 = sorted([user_id_1, user_id_2])
        return await cls.get_or_create(
            user_id_1=u1,
            user_id_2=u2,
            defaults={"relation_type": relation_type},
        )

    @classmethod
    async def get_user_relations(cls, user_id: str) -> list["RelationEdge"]:
        """获取用户的所有关系"""
        relations1 = list(await cls.filter(user_id_1=user_id).all())
        relations2 = list(await cls.filter(user_id_2=user_id).all())
        seen_ids = set()
        result = []
        for r in relations1 + relations2:
            if r.id not in seen_ids:
                seen_ids.add(r.id)
                result.append(r)
        return result

    @classmethod
    async def get_relation_between(
        cls, user_id_1: str, user_id_2: str
    ) -> "RelationEdge | None":
        """获取两个用户之间的关系"""
        u1, u2 = sorted([user_id_1, user_id_2])
        return await cls.get_or_none(user_id_1=u1, user_id_2=u2)

    async def update_strength(self, delta: float):
        """更新关系强度"""
        new_strength = float(self.strength) + delta
        self.strength = max(0, min(1, new_strength))
        await self.save(update_fields=["strength", "update_time"])

    def get_relation_name(self) -> str:
        """获取关系中文名"""
        relation_map = {
            "stranger": "陌生人",
            "acquaintance": "相识",
            "friend": "朋友",
            "close_friend": "好友",
            "best_friend": "挚友",
            "rival": "情敌",
            "couple": "情侣",
            "ex": "前任",
        }
        return relation_map.get(self.relation_type, self.relation_type or "未知")

    def __str__(self) -> str:
        return (
            f"RelationEdge({self.user_id_1} <-> {self.user_id_2}, "
            f"type={self.relation_type}, strength={self.strength})"
        )
