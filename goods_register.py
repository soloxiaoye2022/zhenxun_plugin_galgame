from decimal import Decimal

from zhenxun.models.user_console import UserConsole
from zhenxun.utils.decorator.shop import shop_register

from .services.gift_system import GIFTS

ACTIVE_PROPS = ["情书"]
GIFT_NAMES = [g for g in GIFTS.keys() if g not in ACTIVE_PROPS]

gift_icon_map = {
    "棒棒糖": "rainbow_lollipop.png",
    "鲜花饼": "flower_pie.png",
    "玫瑰花": "magic_rose.png",
    "奶茶": "cute_bubble_tea.png",
    "巧克力": "moon_chocolate_bar.png",
    "小蛋糕": "magic_cupcake.png",
    "毛绒抱枕": "unicorn_pillow.png",
    "音乐盒": "ballerina_music_box.png",
    "手工围巾": "rainbow_scarf.png",
    "玩偶": "plush_pegasus.png",
    "情书": "love_letter.png",
    "口红": "crystal_lipstick.png",
    "香水": "fairy_potion.png",
    "项链": "amethyst_necklace.png",
    "拍立得相机": "polaroid_camera.png",
    "星空投影灯": "star_projector.png",
    "游戏卡带": "magic_game_cartridge.png",
    "手办": "rainbow_fairy_doll.png",
    "定制相册": "fantasy_photo_album.png",
    "限量手办": "limited_unicorn_doll.png",
    "情侣对戒": "couple_rings.png",
    "名牌包包": "moon_handbag.png",
    "钻戒": "diamond_ring.png",
    "求婚钻戒": "pink_gem_ring.png",
    "环球旅行券": "world_travel_ticket.png",
}


@shop_register(
    name=tuple(GIFT_NAMES),
    price=tuple(GIFTS[g].price for g in GIFT_NAMES),
    des=tuple(GIFTS[g].description for g in GIFT_NAMES),
    partition="攻略礼物",
    icon=tuple(gift_icon_map.get(name, "mysterious_potion.png") for name in GIFT_NAMES),
    is_passive=True,
)
async def _(user_id: str, goods_name: str):
    """礼物道具 - 被动道具，通过送礼命令使用"""
    pass


@shop_register(
    name="道歉信",
    price=300,
    des="一封诚恳的道歉信,可恢复对方10点心情",
    partition="攻略道具",
    icon="apology_letter.png",
    is_passive=True,
)
async def _(user_id: str):
    """道歉信道具 - 对方心情低时使用"""
    pass


@shop_register(
    name="约会券",
    price=2000,
    des="一张约会券，使用后可获得大量好感度",
    partition="攻略道具",
    icon="fantasy_date_ticket.png",
)
async def _(user_id: str):
    """约会券 - 直接使用获得好感度"""
    from .models.galgame_user import GalgameUser
    from .services.affinity_engine import affinity_engine

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").limit(1)
    if not targets:
        return "你还没有开始攻略任何人哦~"

    target = targets[0]
    change = await affinity_engine.calculate_affinity_change(
        galgame_user=target,
        interaction_type="help",
        content="约会",
    )
    result = await affinity_engine.apply_affinity_change(target, change + 20)

    return (
        f"约会成功！好感度 +{change + 20:.1f}，当前好感度: {result['new_affinity']:.1f}"
    )


@shop_register(
    name="鲜花速递",
    price=300,
    des="快速送花服务，随机送出一束花",
    partition="攻略礼物",
    icon="fantasy_flower_delivery.png",
)
async def _(user_id: str):
    """鲜花速递 - 随机获得花"""
    import random

    flowers = ["玫瑰花", "百合花", "向日葵", "郁金香", "康乃馨"]
    flower = random.choice(flowers)

    await UserConsole.add_props(user_id, f"galgame_{flower}", 1)
    return f"收到一束{flower}！已放入背包"


@shop_register(
    name="好感探测仪",
    price=5000,
    des="探测目标的好感度和心情状态",
    partition="攻略道具",
    icon="detector.png",
)
async def _(user_id: str):
    """好感探测仪 - 查看攻略目标状态"""
    from .models.galgame_user import GalgameUser
    from .models.user_persona import UserPersona

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").first()
    if not targets:
        return "你还没有开始攻略任何人哦~"

    persona = await UserPersona.get_or_none(user_id=targets.user_id)
    name = persona.name if persona and persona.name else targets.user_id

    return (
        f"=== 好感探测结果 ===\n"
        f"目标: {name}\n"
        f"好感度: {float(targets.affinity):.1f}/1000\n"
        f"心情: {float(targets.mood):.1f}/100\n"
        f"信任度: {float(targets.trust):.1f}/100\n"
        f"关系: {targets.get_status_name()}"
    )


@shop_register(
    name="情书",
    price=500,
    des="一封甜蜜的情书，使用后可大幅增加对方好感度",
    partition="攻略道具",
    icon="love_letter.png",
)
async def _(user_id: str):
    """情书 - 直接使用获得大量好感度"""
    from .models.galgame_user import GalgameUser
    from .services.affinity_engine import affinity_engine

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").limit(1)
    if not targets:
        return "你还没有开始攻略任何人哦~"

    target = targets[0]
    change = await affinity_engine.calculate_affinity_change(
        galgame_user=target,
        interaction_type="compliment",
        content="情书",
    )
    result = await affinity_engine.apply_affinity_change(target, change + 30)

    return (
        f"情书送达！好感度 +{change + 30:.1f}，当前好感度: {result['new_affinity']:.1f}"
    )


@shop_register(
    name="魔法药水",
    price=800,
    des="神奇的魔法药水，使用后恢复对方满心情",
    partition="攻略道具",
    icon="fairy_potion.png",
)
async def _(user_id: str):
    """魔法药水 - 恢复对方满心情"""
    from .models.galgame_user import GalgameUser

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").limit(1)
    if not targets:
        return "你还没有开始攻略任何人哦~"

    target = targets[0]
    target.mood = Decimal("100")
    await target.save(update_fields=["mood"])

    return "魔法药水生效！对方心情已恢复至满值！"


@shop_register(
    name="魔法奶茶",
    price=200,
    des="一杯暖心的魔法奶茶，增加对方心情和少量好感度",
    partition="攻略礼物",
    icon="magic_milk_tea.png",
)
async def _(user_id: str):
    """魔法奶茶 - 增加心情和好感度"""
    from .models.galgame_user import GalgameUser
    from .services.affinity_engine import affinity_engine

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").limit(1)
    if not targets:
        return "你还没有开始攻略任何人哦~"

    target = targets[0]
    target.mood = Decimal(str(min(100.0, float(target.mood) + 15)))
    change = await affinity_engine.calculate_affinity_change(
        galgame_user=target,
        interaction_type="gift",
        content="魔法奶茶",
    )
    await affinity_engine.apply_affinity_change(target, change + 5)
    await target.save(update_fields=["mood"])

    return f"魔法奶茶送达！心情 +15，好感度 +{change + 5:.1f}"


@shop_register(
    name="情侣戒指",
    price=5000,
    des="一对精美的情侣戒指，使用后可大幅增加好感度和信任度",
    partition="攻略道具",
    icon="couple_rings.png",
)
async def _(user_id: str):
    """情侣戒指 - 大幅增加好感度和信任度"""
    from .models.galgame_user import GalgameUser
    from .services.affinity_engine import affinity_engine

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").limit(1)
    if not targets:
        return "你还没有开始攻略任何人哦~"

    target = targets[0]
    target.trust = Decimal(str(min(100.0, float(target.trust) + 20)))
    change = await affinity_engine.calculate_affinity_change(
        galgame_user=target,
        interaction_type="gift",
        content="情侣戒指",
    )
    await affinity_engine.apply_affinity_change(target, change + 50)
    await target.save(update_fields=["trust"])

    return f"情侣戒指送出！信任度 +20，好感度 +{change + 50:.1f}"


@shop_register(
    name="心情糖果",
    price=100,
    des="甜蜜的糖果，犒劳自己，增加心情值",
    partition="攻略道具",
    icon="candy.png",
)
async def _(user_id: str):
    """心情糖果 - 增加自己的心情值"""
    from .models.galgame_user import GalgameUser

    relations = await GalgameUser.filter(player_id=user_id).all()
    if not relations:
        return "你还没有任何攻略记录，无法使用~"

    import random

    mood_boost = random.randint(5, 15)

    for rel in relations:
        rel.mood = Decimal(str(min(100.0, float(rel.mood) + mood_boost)))

    await GalgameUser.bulk_update(relations, ["mood"])

    return f"甜蜜的心情糖果！你的心情值 +{mood_boost} 💕"


@shop_register(
    name="魔法玫瑰",
    price=600,
    des="一朵神奇的魔法玫瑰，使用后增加大量好感度",
    partition="攻略礼物",
    icon="magic_rose.png",
)
async def _(user_id: str):
    """魔法玫瑰 - 增加大量好感度"""
    from .models.galgame_user import GalgameUser
    from .services.affinity_engine import affinity_engine

    targets = await GalgameUser.filter(player_id=user_id).order_by("-affinity").limit(1)
    if not targets:
        return "你还没有开始攻略任何人哦~"

    target = targets[0]
    change = await affinity_engine.calculate_affinity_change(
        galgame_user=target,
        interaction_type="gift",
        content="魔法玫瑰",
    )
    await affinity_engine.apply_affinity_change(target, change + 25)

    return f"魔法玫瑰送出！好感度 +{change + 25:.1f}"
