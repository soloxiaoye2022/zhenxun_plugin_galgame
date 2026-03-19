from datetime import datetime
from decimal import Decimal
import random
import re

from nonebot import get_driver
from nonebot.adapters.onebot.v11 import GROUP
from nonebot.permission import SUPERUSER
from nonebot.plugin import PluginMetadata
from nonebot_plugin_alconna import (
    Alconna,
    Args,
    At,
    Match,
    Option,
    Subcommand,
    on_alconna,
)
from nonebot_plugin_uninfo import Uninfo
import pytz

from zhenxun import ui
from zhenxun.builtin_plugins.shop._data_source import ShopManage
from zhenxun.configs.utils import Command, PluginExtraData
from zhenxun.models.goods_info import GoodsInfo
from zhenxun.models.group_member_info import GroupInfoUser
from zhenxun.models.user_console import UserConsole
from zhenxun.services.avatar_service import avatar_service
from zhenxun.ui.models import ImageCell, TextCell
from zhenxun.utils.depends import Cooldown
from zhenxun.utils.message import MessageUtils

from ._migration import run_migration
from .models.achievement import ACHIEVEMENT_DEFINITIONS, Achievement
from .models.affinity_log import AffinityLog
from .models.daily_task import DailyTask
from .models.galgame_user import GalgameUser
from .models.user_persona import UserPersona
from .services.achievement_system import achievement_system
from .services.advanced_features import advanced_features
from .services.advanced_system import advanced_system
from .services.affinity_engine import affinity_engine
from .services.event_system import event_system
from .services.galgame_memory import galgame_memory
from .services.gift_system import gift_system
from .services.task_system import task_system
from .utils import (
    check_not_self,
    generate_relation_graph_image,
    generate_report,
    get_group_id,
    get_session_info,
    require_active_target,
    require_galgame_user,
    show_list,
    show_rank,
)

__plugin_meta__ = PluginMetadata(
    name="群友攻略",
    description="攻略群友，体验Galgame般的互动养成系统",
    usage="""
    【群友攻略系统 v2.0】

    想要攻略群友吗？体验Galgame般的互动养成系统！

    ═══════════ 基础指令 ═══════════
    攻略 @目标 - 开始攻略/查看攻略进度
    攻略列表 - 查看自己的攻略列表
    攻略排行 - 查看群内攻略排行榜
    人设 @目标 - 查看目标人设

    ═══════════ 互动指令 ═══════════
    送礼 @目标 [礼物] - 送礼物给目标
    互动 @目标 [动作] - 与目标互动（不指定则随机）
        可用动作：打招呼、聊天、安慰、夸奖、调侃、吐槽、批评、帮助

    ═══════════ 恋爱系统 ═══════════
    告白 @目标 - 向目标告白（需要好感度≥500）
        成功率基于好感度、信任度、心情、互动次数动态计算
        失败惩罚也基于这些因素动态计算
    分手 @目标 - 与恋人分手（好感度大幅下降）
    约会 @目标 - 使用约会券与恋人约会（需约会券道具）
    情侣互动 @目标 [动作] - 恋人专属互动
        可用动作：拥抱、亲吻、牵手、约会、看电影、散步、共进晚餐、看星星、告白纪念
    情侣技能 [技能名] - 查看和使用情侣技能
        心灵感应 - 查看对方心情和信任度（需好感度850+）
        情感探测 - 查看好感度趋势（需好感度900+）
        心灵相通 - 互动效果+50%（需好感度950+，被动）

    ═══════════ 情书系统 ═══════════
    情书 @目标 [内容] - 发送情书给目标（需情书道具）

    ═══════════ 社交系统 ═══════════
    表白墙 - 查看群内情侣排行榜
    关系图谱 - 查看群内攻略关系网络
    好感日志 [@目标] - 查看好感度变化历史

    ═══════════ 礼物系统 ═══════════
    商店 - 打开真寻商店购买礼物
    购买礼物 [名称] [数量] - 购买攻略礼物
    礼物合成 礼物1 礼物2 - 合成两个礼物获得稀有礼物
    礼物DIY 名称 [描述] - 花费1000金币创建自定义礼物

    ═══════════ 道具系统 ═══════════
    使用道具 [名称] - 使用已购买的道具（如：心情糖果）
    心情糖果 - 犒劳自己，增加心情值（100金币）
    约会券 - 使用后与攻略对象约会
    魔法药水 - 恢复对方心情至满值

    ═══════════ 任务系统 ═══════════
    每日任务 - 查看今日任务进度
    领取奖励 [类型] - 领取任务奖励（互动/送礼/聊天/全部）
    我的成就 - 查看已解锁的成就

    ═══════════ 纪念日系统 ═══════════
    纪念日 - 查看所有攻略目标的纪念日
    纪念日 @目标 - 查看与目标的纪念日详情

    ═══════════ 人设系统 ═══════════
    设置人设 [属性] - 查看当前属性值
    设置人设 [属性] [内容] - 追加属性值（用`、`分隔）
    设置人设 [属性] -[内容] - 删除指定的属性值
    设置人设 [属性] 清空 - 清空该属性
        属性：昵称/性别/性格/口头禅/兴趣/喜欢/讨厌/说话风格/背景故事/喜欢的礼物/讨厌的礼物
    设置雷点 [内容] - 设置雷点（最多5个，触碰会大幅降低好感度）
        设置雷点 清空 - 清空所有雷点

    ═══════════ 攻略路线 ═══════════
    攻略路线 - 查看可用路线
    攻略路线 [路线名] - 切换攻略路线
        温柔型 - 好感度×1.2 心情×1.3 信任×1.5（解锁：0）
        搞笑型 - 好感度×1.0 心情×2.0 信任×1.2（解锁：100）
        热情型 - 好感度×1.5 心情×1.1 信任×0.9（解锁：200）
        神秘型 - 好感度×1.3 心情×0.8 信任×1.8（解锁：400）
        专一型 - 好感度×1.4 心情×1.2 信任×2.0（解锁：600）

    ═══════════ 关系等级 ═══════════
    厌恶(<-300) → 讨厌(<-150) → 反感(<-50) → 尴尬(<0)
    陌生人(0) → 相识(100) → 朋友(300) → 亲密(500) → 恋人(800) → 灵魂伴侣(950)

    ═══════════ 小贴士 ═══════════
    • 对方发言时，系统会自动记录并更新心情和信任度
    • 送对方喜欢的东西会获得更多好感度
    • 心情影响互动效果，心情差时效果打折
    • 触碰对方雷点会大幅降低好感度
    • 告白成功率与好感度、信任度、心情、互动次数相关
    • 连续7天完成每日任务可解锁「坚持不懈」成就
    • 特殊节日会有特殊事件触发！
    """.strip(),
    extra=PluginExtraData(
        author="zhenxun",
        version="2.0.0",
        commands=[
            Command(command="攻略"),
            Command(command="送礼"),
            Command(command="互动"),
            Command(command="告白"),
            Command(command="分手"),
            Command(command="约会"),
            Command(command="情侣互动"),
            Command(command="情书"),
            Command(command="表白墙"),
            Command(command="关系图谱"),
            Command(command="好感日志"),
            Command(command="礼物合成"),
            Command(command="礼物DIY"),
            Command(command="攻略路线"),
            Command(command="人设"),
            Command(command="设置人设"),
            Command(command="设置雷点"),
            Command(command="情侣技能"),
            Command(command="每日任务"),
            Command(command="领取奖励"),
            Command(command="我的成就"),
            Command(command="清空攻略"),
            Command(command="纪念日"),
            Command(command="购买礼物"),
        ],
    ).to_dict(),
)

driver = get_driver()


@driver.on_startup
async def _():
    await run_migration()


_matcher = on_alconna(
    Alconna(
        "攻略",
        Args["target?", At],
        Option("--list", dest="list"),
        Option("--rank", dest="rank"),
        Subcommand("列表"),
        Subcommand("排行"),
        Subcommand("追求者"),
        Subcommand("送礼", Args["target", At]["gift?", str]),
        Subcommand("送礼物", Args["target", At]["gift?", str]),
        Subcommand("互动", Args["target", At]["action?", str]),
        Subcommand("告白", Args["target", At]),
        Subcommand("分手", Args["target", At]),
        Subcommand("约会", Args["target", At]),
        Subcommand("情侣互动", Args["target", At]["action?", str]),
        Subcommand("情书", Args["target", At]["content?", str]),
        Subcommand("表白墙"),
        Subcommand("关系图谱"),
        Subcommand("礼物合成", Args["gift1", str]["gift2", str]),
        Subcommand("礼物DIY", Args["name", str]["description?", str]),
        Subcommand("攻略路线", Args["route?", str]),
        Subcommand("人设", Args["target?", At]),
        Subcommand("设置人设", Args["attr", str]["content?", str]),
        Subcommand("设置雷点", Args["trigger?", str]),
        Subcommand("情侣技能", Args["skill?", str]),
        Subcommand("好感日志", Args["target?", At]),
        Subcommand("每日任务"),
        Subcommand("领取奖励", Args["task_type?", str]),
        Subcommand("我的成就"),
        Subcommand("清空攻略", Args["target", At]),
        Subcommand("纪念日", Args["target?", At]),
    ),
    permission=GROUP | SUPERUSER,
    priority=5,
    block=True,
)

_buy_gift_matcher = on_alconna(
    Alconna("购买礼物", Args["name?", str]["num?", str]),
    permission=GROUP | SUPERUSER,
    priority=5,
    block=True,
)
_buy_gift_matcher.shortcut(
    r"购买礼物\s*(?P<name>\S+)(?:\s+(?P<num>\S+))?",
    command="购买礼物",
    arguments=["{name}", "{num}"],
    prefix=False,
)

_matcher.shortcut("攻略列表", command="攻略", arguments=["列表"], prefix=False)
_matcher.shortcut("攻略排行", command="攻略", arguments=["排行"], prefix=False)
_matcher.shortcut(
    r"送礼\s*(?P<target>.*?)\s*(?P<gift>.*)",
    command="攻略",
    arguments=["送礼", "{target}", "{gift}"],
    prefix=False,
)
_matcher.shortcut(
    r"互动\s*(?P<target>.*?)",
    command="攻略",
    arguments=["互动", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"互动\s*(?P<target>.*?)\s+(?P<action>.*)",
    command="攻略",
    arguments=["互动", "{target}", "{action}"],
    prefix=False,
)
_matcher.shortcut(
    r"告白\s*(?P<target>.*)",
    command="攻略",
    arguments=["告白", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"分手\s*(?P<target>.*)",
    command="攻略",
    arguments=["分手", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"约会\s*(?P<target>.*)",
    command="攻略",
    arguments=["约会", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"情侣互动\s*(?P<target>.*?)",
    command="攻略",
    arguments=["情侣互动", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"情侣互动\s*(?P<target>.*?)\s+(?P<action>.*)",
    command="攻略",
    arguments=["情侣互动", "{target}", "{action}"],
    prefix=False,
)
_matcher.shortcut(
    r"情书\s*(?P<target>.*?)\s*(?P<content>.*)",
    command="攻略",
    arguments=["情书", "{target}", "{content}"],
    prefix=False,
)
_matcher.shortcut("表白墙", command="攻略", arguments=["表白墙"], prefix=False)
_matcher.shortcut("关系图谱", command="攻略", arguments=["关系图谱"], prefix=False)
_matcher.shortcut(
    r"礼物合成\s*(?P<gift1>\S+)\s+(?P<gift2>\S+)",
    command="攻略",
    arguments=["礼物合成", "{gift1}", "{gift2}"],
    prefix=False,
)
_matcher.shortcut(
    r"人设\s*(?P<target>.*)",
    command="攻略",
    arguments=["人设", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"设置人设\s*(?P<attr>\S+)\s*(?P<content>.*)",
    command="攻略",
    arguments=["设置人设", "{attr}", "{content}"],
    prefix=False,
)
_matcher.shortcut(
    r"设置雷点\s*(?P<trigger>.*)",
    command="攻略",
    arguments=["设置雷点", "{trigger}"],
    prefix=False,
)
_matcher.shortcut("情侣技能", command="攻略", arguments=["情侣技能"], prefix=False)
_matcher.shortcut(
    r"情侣技能\s*(?P<skill>.*)",
    command="攻略",
    arguments=["情侣技能", "{skill}"],
    prefix=False,
)
_matcher.shortcut("好感日志", command="攻略", arguments=["好感日志"], prefix=False)
_matcher.shortcut(
    r"好感日志\s*(?P<target>.*)",
    command="攻略",
    arguments=["好感日志", "{target}"],
    prefix=False,
)
_matcher.shortcut("每日任务", command="攻略", arguments=["每日任务"], prefix=False)
_matcher.shortcut(
    r"领取奖励\s*(?P<task_type>.*)",
    command="攻略",
    arguments=["领取奖励", "{task_type}"],
    prefix=False,
)
_matcher.shortcut("我的成就", command="攻略", arguments=["我的成就"], prefix=False)
_matcher.shortcut(
    r"清空攻略\s*(?P<target>.*)",
    command="攻略",
    arguments=["清空攻略", "{target}"],
    prefix=False,
)
_matcher.shortcut(
    r"纪念日\s*(?P<target>.*)",
    command="攻略",
    arguments=["纪念日", "{target}"],
    prefix=False,
)


async def _start_or_view(player_id: str, user_id: str):
    if user_id == player_id:
        await MessageUtils.build_message("不能攻略自己哦~").finish()
    galgame_user, created = await GalgameUser.get_or_create_relation(
        user_id=user_id, player_id=player_id
    )
    if created:
        await achievement_system.check_first_love(player_id, created)
        target_count = await GalgameUser.filter(
            player_id=player_id,
        ).count()
        await achievement_system.check_social_butterfly(player_id, target_count)
        admirer_count = await GalgameUser.filter(
            user_id=user_id,
        ).count()
        await achievement_system.check_heart_thief(user_id, admirer_count)
        await event_system.trigger_event(
            galgame_user=galgame_user,
            event_type="first_meet",
            content="第一次相遇",
            importance=10,
        )
        await MessageUtils.build_message(
            f"开始攻略！你们的故事从这里开始...\n"
            f"好感度: {galgame_user.affinity:.1f}\n"
            f"关系: {galgame_user.get_status_name()}"
        ).finish()
    persona = await UserPersona.get_or_none(
        user_id=user_id,
    )
    report = await generate_report(galgame_user, persona)
    await MessageUtils.build_message(report).finish()


@_matcher.assign("$main")
async def _(
    session: Uninfo,
    target: Match[At],
    list: Match[bool],
    rank: Match[bool],
):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    if list.available:
        await show_list(player_id)
        return
    if rank.available:
        await show_rank()
        return
    if target.available:
        await _start_or_view(player_id, str(target.result.target))
    else:
        await MessageUtils.build_message("请@要攻略的目标哦~").finish()


@_matcher.assign("列表")
async def _(session: Uninfo):
    player_id, _ = await get_session_info(session)
    await show_list(player_id)


@_matcher.assign("排行")
async def _(session: Uninfo):
    await show_rank()


@_matcher.assign("追求者")
async def _(session: Uninfo):
    """查看谁在攻略自己（被攻略者视角）"""
    user_id = str(session.user.id)

    admirers = await GalgameUser.filter(user_id=user_id).order_by("-affinity").limit(10)

    if not admirers:
        await MessageUtils.build_message(
            "还没有人在攻略你哦~\n是不是该主动出击呢？"
        ).finish()

    user_ids = [a.player_id for a in admirers]
    group_users = await GroupInfoUser.filter(user_id__in=user_ids).all()
    user_map = {gu.user_id: gu for gu in group_users}

    data_list = []
    for i, admirer in enumerate(admirers, 1):
        group_user = user_map.get(admirer.player_id)
        if group_user:
            name = group_user.nickname or group_user.user_name or admirer.player_id
        else:
            name = admirer.player_id

        status_name = affinity_engine.STATUS_NAMES.get(admirer.status, admirer.status)

        avatar_path = await avatar_service.get_avatar_path(
            platform="qq", identifier=admirer.player_id
        )
        avatar_cell = (
            ImageCell(src=avatar_path.as_uri(), shape="circle")
            if avatar_path
            else TextCell(content="")
        )

        data_list.append(
            [
                TextCell(content=str(i)),
                avatar_cell,
                TextCell(content=name),
                TextCell(content=f"{float(admirer.affinity):.1f}", bold=True),
                TextCell(content=status_name),
                TextCell(content=str(admirer.interaction_count)),
                TextCell(content=str(admirer.gift_count)),
            ]
        )

    table = ui.table("追求者列表", f"共有 {len(admirers)} 人在攻略你")
    table.set_headers(
        ["排名", "头像", "昵称", "好感度", "关系", "互动", "送礼"]
    ).add_rows(data_list)
    image_bytes = await ui.render(table)
    await MessageUtils.build_message(image_bytes).finish()


async def _handle_gift(
    session: Uninfo,
    target: At,
    gift: Match[str],
    cooldown: bool = True,
):
    """处理送礼/送礼物命令的通用逻辑"""
    player_id, _ = await get_session_info(session)
    user_id = str(target.target)
    await check_not_self(player_id, user_id, "不能给自己送礼哦~")
    await require_active_target(user_id)

    gift_name = gift.result.strip() if gift.available else "神秘礼物"
    gift_info = gift_system.get_gift_info(gift_name)
    if not gift_info:
        await MessageUtils.build_message(
            f"未知的礼物「{gift_name}」\n请查看商店可购买的礼物列表"
        ).finish()

    goods_info = await GoodsInfo.get_or_none(goods_name=gift_name)
    if not goods_info:
        await MessageUtils.build_message(f"礼物「{gift_name}」不存在于商店中").finish()

    user_console = await UserConsole.get_user(player_id)
    gift_uuid = goods_info.uuid
    if gift_uuid not in user_console.props or user_console.props[gift_uuid] <= 0:
        galgame_gifts = []
        for uuid, count in user_console.props.items():
            if count > 0:
                g = await GoodsInfo.get_or_none(uuid=uuid)
                if g and g.partition in ["攻略礼物", "攻略道具"]:
                    galgame_gifts.append(g.goods_name)
        if galgame_gifts:
            await MessageUtils.build_message(
                f"你没有「{gift_name}」哦！\n"
                f"请先在商店购买礼物~\n"
                f"你拥有的礼物: {', '.join(galgame_gifts)}"
            ).finish()
        else:
            await MessageUtils.build_message(
                f"你没有「{gift_name}」哦！\n请先在商店购买礼物~"
            ).finish()

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        await MessageUtils.build_message(
            "你还没有攻略TA哦~\n使用「攻略 @TA」开始攻略吧！"
        ).finish()

    result = await gift_system.send_gift(
        galgame_user, gift_name, user_console, gift_uuid
    )

    # 被动奖励：检查对方是否也在攻略你
    passive_galgame = await GalgameUser.get_or_none(
        user_id=player_id, player_id=user_id
    )
    passive_msg = ""
    if passive_galgame:
        passive_affinity = random.uniform(0.5, 2.0)
        old_passive_affinity = float(passive_galgame.affinity)
        new_passive_affinity = min(1000, old_passive_affinity + passive_affinity)
        passive_galgame.affinity = Decimal(str(new_passive_affinity))
        passive_galgame.mood = Decimal(
            str(min(100, float(passive_galgame.mood) + random.uniform(1, 3)))
        )
        passive_galgame.status = affinity_engine._get_status_by_affinity(
            new_passive_affinity, passive_galgame.status
        )
        await passive_galgame.save(update_fields=["affinity", "mood", "status"])
        passive_msg = f"\n💕 对方也对你有好感，TA的好感度 +{passive_affinity:.1f}"

    await DailyTask.increment_gift(player_id)
    users = await GalgameUser.filter(
        player_id=player_id,
    )
    total_gifts = sum(float(u.gift_count or 0) for u in users)
    await achievement_system.check_gift_achievements(player_id, int(total_gifts))
    final_result = result + passive_msg if passive_msg else result
    await MessageUtils.build_message(final_result).finish()


@_matcher.assign("送礼")
async def _(
    session: Uninfo,
    target: At,
    gift: Match[str],
    _cooldown: bool = Cooldown(
        "30s", prompt="送礼太频繁啦，TA会觉得奇怪的~ 请等待 {cd_str}"
    ),
):
    await _handle_gift(session, target, gift, bool(_cooldown))


@_matcher.assign("送礼物")
async def _(
    session: Uninfo,
    target: At,
    gift: Match[str],
    _cooldown: bool = Cooldown(
        "30s", prompt="送礼太频繁啦，TA会觉得奇怪的~ 请等待 {cd_str}"
    ),
):
    await _handle_gift(session, target, gift, bool(_cooldown))


@_matcher.assign("互动")
async def _(
    session: Uninfo,
    target: At,
    action: Match[str],
    _cooldown: bool = Cooldown("10s", prompt="互动太频繁啦，休息一下~ 请等待 {cd_str}"),
):
    player_id, _ = await get_session_info(session)
    user_id = str(target.target)
    await check_not_self(player_id, user_id, "不能和自己互动哦~")

    galgame_user = await require_galgame_user(user_id, player_id)

    valid_actions = ["打招呼", "聊天", "安慰", "夸奖", "调侃", "吐槽", "批评", "帮助"]
    if action.available and action.result.strip():
        action_type = action.result.strip()
        if action_type not in valid_actions:
            await MessageUtils.build_message(
                f"未知的互动类型: {action_type}\n可用互动: {', '.join(valid_actions)}"
            ).finish()
    else:
        action_type = random.choice(valid_actions)

    target_activity = await advanced_system.check_activity(user_id)
    if not target_activity.is_active_today:
        await MessageUtils.build_message(
            "TA今天还没有在群里说过话呢...\n等TA出现再互动吧~"
        ).finish()

    result = await affinity_engine.interact(galgame_user, action_type)

    # 被动奖励：检查对方是否也在攻略你
    passive_galgame = await GalgameUser.get_or_none(
        user_id=player_id, player_id=user_id
    )
    passive_msg = ""
    if passive_galgame:
        passive_affinity = random.uniform(1.0, 3.0)
        passive_galgame.affinity = Decimal(
            str(min(1000, float(passive_galgame.affinity) + passive_affinity))
        )
        passive_galgame.mood = Decimal(
            str(min(100, float(passive_galgame.mood) + random.uniform(2, 5)))
        )
        await passive_galgame.save(update_fields=["affinity", "mood"])
        passive_msg = f"\n💕 对方也对你有好感，好感度 +{passive_affinity:.1f}"

    await DailyTask.increment_interact(player_id)
    users = await GalgameUser.filter(
        player_id=player_id,
    )
    total_interacts = sum(float(u.interaction_count or 0) for u in users)
    await achievement_system.check_interact_achievements(
        player_id, int(total_interacts)
    )
    await achievement_system.check_mood_master(player_id, float(galgame_user.mood))
    await achievement_system.check_trust_builder(player_id, float(galgame_user.trust))
    await galgame_memory.add_memory(
        user_id=user_id,
        player_id=player_id,
        memory_type="interact",
        content=f"互动: {action_type}",
        custom_importance=3,
    )
    final_result = result + passive_msg if passive_msg else result
    await MessageUtils.build_message(final_result).finish()


@_matcher.assign("告白")
async def _(
    session: Uninfo,
    target: At,
    _cooldown: bool = Cooldown(
        "1h", prompt="告白是件大事，请慎重考虑~ 请等待 {cd_str}"
    ),
):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(target.target)
    if user_id == player_id:
        await MessageUtils.build_message("不能向自己告白哦~").finish()

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        await MessageUtils.build_message("你还没有开始攻略TA哦~").finish()

    affinity = float(galgame_user.affinity)

    player_lovers = await GalgameUser.filter(
        player_id=player_id, status="lover"
    ).count()
    if player_lovers > 0:
        await MessageUtils.build_message(
            "你已经有了恋人，不能脚踏多条船哦！\n请先使用「分手」结束当前关系。"
        ).finish()

    target_lover = await GalgameUser.filter(user_id=user_id, status="lover").first()
    rival_affinity = 0.0
    if target_lover:
        if target_lover.player_id == player_id:
            await MessageUtils.build_message("你们已经是恋人了哦~").finish()

        rival_affinity = float(target_lover.affinity)
        if affinity <= rival_affinity:
            group_user = await GroupInfoUser.filter(
                user_id=target_lover.player_id
            ).first()
            rival_name = group_user.nickname if group_user else target_lover.player_id
            await MessageUtils.build_message(
                f"TA已经有恋人了！\n"
                f"现任恋人: {rival_name}\n"
                f"TA对现任的好感度: {rival_affinity:.1f}\n"
                f"你对TA的好感度: {affinity:.1f}\n\n"
                f"你的好感度没有超过现任恋人，无法横刀夺爱！\n"
                f"继续努力提升好感度吧~"
            ).finish()

    if affinity < 300:
        warning_msg = (
            f"[警告] 你的好感度太低了！\n"
            f"当前好感度: {affinity:.1f}/300\n"
            f"现在告白成功率极低，失败惩罚会很严重！\n"
            f"建议好感度达到500以上再告白~"
        )
        await MessageUtils.build_message(warning_msg).finish()

    if affinity < 500:
        warning_msg = (
            f"[提示] 好感度尚未达到亲密阶段\n"
            f"当前好感度: {affinity:.1f}/500\n"
            f"现在告白成功率较低，失败惩罚较大\n"
            f"建议好感度达到500以上再告白~"
        )
        await MessageUtils.build_message(warning_msg).finish()

    rivals = (
        await GalgameUser.filter(user_id=user_id, status__in=["close", "lover"])
        .exclude(player_id=player_id)
        .all()
    )
    rival_count = len(rivals)

    success_rate = affinity_engine.calculate_confession_success_rate(galgame_user)

    if target_lover:
        success_rate *= 0.7
        affinity_advantage = (affinity - rival_affinity) / 100
        success_rate += min(0.2, affinity_advantage * 0.1)

    if rival_count > 0:
        rival_penalty = min(0.3, rival_count * 0.1)
        success_rate *= 1 - rival_penalty

    success_rate = max(0.05, min(0.95, success_rate))

    if random.random() < success_rate:
        if target_lover:
            old_lover = await GalgameUser.get(
                user_id=user_id, player_id=target_lover.player_id
            )
            old_lover.status = affinity_engine._get_status_by_affinity(
                float(old_lover.affinity), ""
            )
            await old_lover.save(update_fields=["status"])

            await AffinityLog.create_log(
                user_id=user_id,
                player_id=target_lover.player_id,
                change=0,
                reason="被横刀夺爱",
                old_value=float(old_lover.affinity),
                new_value=float(old_lover.affinity),
            )

            await galgame_memory.add_memory(
                user_id=user_id,
                player_id=target_lover.player_id,
                memory_type="breakup",
                content="恋人被他人夺走",
                custom_importance=9,
            )

        new_affinity = min(1000, affinity + 100)
        galgame_user.affinity = Decimal(str(new_affinity))
        galgame_user.status = "lover"
        await galgame_user.save(update_fields=["affinity", "status"])

        await achievement_system.check_confession_success(player_id)

        await AffinityLog.create_log(
            user_id=user_id,
            player_id=player_id,
            change=100,
            reason="告白成功" + ("(横刀夺爱)" if target_lover else ""),
            old_value=affinity,
            new_value=new_affinity,
        )

        await event_system.trigger_event(
            galgame_user=galgame_user,
            event_type="confession_success",
            content="告白成功",
            importance=10,
        )

        await galgame_memory.add_memory(
            user_id=user_id,
            player_id=player_id,
            memory_type="confession",
            content="告白成功，成为恋人",
            custom_importance=10,
        )

        result_msg = (
            f"告白成功！\n"
            f"你们成为了恋人关系！\n"
            f"好感度 +100，当前: {new_affinity:.1f}\n"
            f"成功率: {success_rate * 100:.1f}%"
        )
        if target_lover:
            result_msg += "\n\n💫 横刀夺爱成功！前任恋人的关系已解除"
        if rival_count > 0:
            result_msg += f"\n⚔️ 击败了 {rival_count} 位情敌！"

        await MessageUtils.build_message(result_msg).finish()
    else:
        penalty_info = affinity_engine.calculate_confession_penalty(galgame_user)
        penalty = penalty_info["penalty"]

        new_affinity = max(-500, affinity - penalty)
        galgame_user.affinity = Decimal(str(new_affinity))

        new_status = affinity_engine._get_status_by_affinity(
            new_affinity, galgame_user.status
        )
        galgame_user.status = new_status
        await galgame_user.save(update_fields=["affinity", "status"])

        await AffinityLog.create_log(
            user_id=user_id,
            player_id=player_id,
            change=-penalty,
            reason=f"告白失败:{penalty_info['explanation']}",
            old_value=affinity,
            new_value=new_affinity,
        )

        await event_system.trigger_event(
            galgame_user=galgame_user,
            event_type="confession_fail",
            content="告白失败",
            importance=8,
        )

        await galgame_memory.add_memory(
            user_id=user_id,
            player_id=player_id,
            memory_type="confession",
            content="告白失败",
            custom_importance=7,
        )

        status_name = affinity_engine.STATUS_NAMES.get(new_status, new_status)

        fail_msg = (
            f"告白失败...\n"
            f"好感度 -{penalty:.1f}，当前: {new_affinity:.1f}\n"
            f"当前关系: {status_name}\n"
            f"成功率: {success_rate * 100:.1f}%\n"
            f"惩罚原因: {penalty_info['explanation']}"
        )

        if new_affinity < 0:
            fail_msg += "\n\n[注意] 好感度已降为负数！\n你需要更多努力来挽回关系..."

        await MessageUtils.build_message(fail_msg).finish()


@_matcher.assign("分手")
async def _(
    session: Uninfo,
    target: At,
    _cooldown: bool = Cooldown("1h", prompt="分手是大事，请冷静思考~ 请等待 {cd_str}"),
):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(target.target)
    if user_id == player_id:
        await MessageUtils.build_message("不能和自己分手哦~").finish()

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        await MessageUtils.build_message("你还没有攻略TA哦~").finish()

    result = await advanced_features.breakup(galgame_user, player_id)
    await MessageUtils.build_message(result["message"]).finish()


@_matcher.assign("约会")
async def _(
    session: Uninfo,
    target: At,
    _cooldown: bool = Cooldown("1h", prompt="约会需要时间准备~ 请等待 {cd_str}"),
):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(target.target)
    if user_id == player_id:
        await MessageUtils.build_message("不能和自己约会哦~").finish()

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        await MessageUtils.build_message("你还没有攻略TA哦~").finish()

    if galgame_user.status != "lover":
        await MessageUtils.build_message("只有恋人才能约会哦~").finish()

    user_console = await UserConsole.get_user(player_id)
    goods_info = await GoodsInfo.get_or_none(goods_name="约会券")

    if not goods_info:
        await MessageUtils.build_message("约会券道具不存在").finish()

    gift_uuid = goods_info.uuid
    if gift_uuid not in user_console.props or user_console.props[gift_uuid] <= 0:
        await MessageUtils.build_message(
            "你没有约会券哦！\n请先在商店购买约会券~"
        ).finish()

    user_console.props[gift_uuid] -= 1
    await user_console.save(update_fields=["props"])

    old_affinity = float(galgame_user.affinity)
    affinity_change = random.uniform(30, 50)
    new_affinity = min(1000, old_affinity + affinity_change)

    galgame_user.affinity = Decimal(str(new_affinity))
    galgame_user.mood = Decimal(str(min(100, float(galgame_user.mood) + 20)))
    galgame_user.trust = Decimal(str(min(100, float(galgame_user.trust) + 10)))
    galgame_user.intimacy = Decimal(str(min(100, float(galgame_user.intimacy) + 15)))
    galgame_user.interaction_count += 1

    await galgame_user.save()

    await AffinityLog.create_log(
        user_id=user_id,
        player_id=player_id,
        change=affinity_change,
        reason="约会",
        old_value=old_affinity,
        new_value=new_affinity,
    )

    await event_system.trigger_event(
        galgame_user=galgame_user,
        event_type="date",
        content="约会",
        importance=8,
    )

    await galgame_memory.add_memory(
        user_id=user_id,
        player_id=player_id,
        memory_type="date",
        content="约会",
        custom_importance=8,
    )

    await MessageUtils.build_message(
        f"约会成功！\n"
        f"你们度过了一段美好的时光~\n"
        f"好感度 +{affinity_change:.1f}，当前: {new_affinity:.1f}\n"
        f"心情 +20，信任度 +10，亲密度 +15"
    ).finish()


@_matcher.assign("情侣互动")
async def _(
    session: Uninfo,
    target: At,
    action: Match[str],
    _cooldown: bool = Cooldown("30s", prompt="情侣互动太频繁啦~ 请等待 {cd_str}"),
):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(target.target)
    if user_id == player_id:
        await MessageUtils.build_message("不能和自己互动哦~").finish()

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        await MessageUtils.build_message("你还没有攻略TA哦~").finish()

    couple_actions = list(advanced_features.COUPLE_ACTIONS.keys())

    if action.available and action.result.strip():
        action_type = action.result.strip()
        if action_type not in couple_actions:
            await MessageUtils.build_message(
                f"未知的情侣互动: {action_type}\n可用互动: {', '.join(couple_actions)}"
            ).finish()
    else:
        action_type = random.choice(couple_actions)

    result = await advanced_features.couple_interact(galgame_user, action_type)
    await MessageUtils.build_message(result["message"]).finish()


@_matcher.assign("情书")
async def _(
    session: Uninfo,
    target: At,
    content: Match[str],
    _cooldown: bool = Cooldown("10m", prompt="情书需要用心写~ 请等待 {cd_str}"),
):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(target.target)
    if user_id == player_id:
        await MessageUtils.build_message("不能给自己写情书哦~").finish()

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        await MessageUtils.build_message("你还没有攻略TA哦~").finish()

    user_console = await UserConsole.get_user(player_id)
    goods_info = await GoodsInfo.get_or_none(goods_name="情书")

    if not goods_info:
        await MessageUtils.build_message("情书道具不存在").finish()

    gift_uuid = goods_info.uuid
    if gift_uuid not in user_console.props or user_console.props[gift_uuid] <= 0:
        await MessageUtils.build_message("你没有情书哦！\n请先在商店购买情书~").finish()

    user_console.props[gift_uuid] -= 1
    await user_console.save(update_fields=["props"])

    letter_content = content.result if content.available else "我喜欢你..."

    old_affinity = float(galgame_user.affinity)
    affinity_change = random.uniform(15, 30)
    new_affinity = min(1000, old_affinity + affinity_change)

    galgame_user.affinity = Decimal(str(new_affinity))
    galgame_user.mood = Decimal(str(min(100, float(galgame_user.mood) + 15)))
    galgame_user.trust = Decimal(str(min(100, float(galgame_user.trust) + 8)))

    await galgame_user.save()

    await AffinityLog.create_log(
        user_id=user_id,
        player_id=player_id,
        change=affinity_change,
        reason=f"情书:{letter_content[:20]}",
        old_value=old_affinity,
        new_value=new_affinity,
    )

    await galgame_memory.add_memory(
        user_id=user_id,
        player_id=player_id,
        memory_type="letter",
        content=f"收到情书: {letter_content[:50]}",
        custom_importance=6,
    )

    await MessageUtils.build_message(
        f"情书已送达！\n"
        f"[内容] {letter_content}\n"
        f"好感度 +{affinity_change:.1f}，当前: {new_affinity:.1f}\n"
        f"心情 +15，信任度 +8"
    ).finish()


@_matcher.assign("表白墙")
async def _(session: Uninfo):
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    lovers = await GalgameUser.filter(status="lover").order_by("-affinity").limit(10)

    if not lovers:
        await MessageUtils.build_message("本群还没有情侣哦~").finish()

    user_ids = set()
    for rel in lovers:
        user_ids.add(rel.user_id)
        user_ids.add(rel.player_id)

    group_users = await GroupInfoUser.filter(user_id__in=list(user_ids)).all()
    user_map = {gu.user_id: gu for gu in group_users}

    data_list = []
    for i, rel in enumerate(lovers, 1):
        group_user = user_map.get(rel.user_id)
        if group_user:
            name = group_user.nickname or group_user.user_name or rel.user_id
        else:
            name = rel.user_id

        player_group_user = user_map.get(rel.player_id)
        if player_group_user:
            player_name = (
                player_group_user.nickname
                or player_group_user.user_name
                or rel.player_id
            )
        else:
            player_name = rel.player_id

        avatar_path = await avatar_service.get_avatar_path(
            platform="qq", identifier=rel.user_id
        )
        avatar_cell = (
            ImageCell(src=avatar_path.as_uri(), shape="circle")
            if avatar_path
            else TextCell(content="")
        )

        days = 0
        if rel.first_meet:
            days = (datetime.now(pytz.timezone("Asia/Shanghai")) - rel.first_meet).days

        data_list.append(
            [
                TextCell(content=str(i)),
                avatar_cell,
                TextCell(content=f"{player_name} 爱 {name}"),
                TextCell(content=f"{float(rel.affinity):.1f}", bold=True),
                TextCell(content=f"{days}天"),
            ]
        )

    table = ui.table("表白墙", "群内情侣榜")
    table.set_headers(["排名", "头像", "情侣", "好感度", "在一起"]).add_rows(data_list)
    image_bytes = await ui.render(table)
    await MessageUtils.build_message(image_bytes).finish()


@_matcher.assign("礼物合成")
async def _(
    session: Uninfo,
    gift1: str,
    gift2: str,
):
    player_id = str(session.user.id)

    result = advanced_features.can_combine_gifts(gift1, gift2)
    if not result:
        recipes = advanced_features.get_gift_recipes_list()
        data_list = [[r["gifts"][0], r["gifts"][1], r["result"]] for r in recipes]
        table = ui.table("礼物合成配方", f"共 {len(recipes)} 种配方")
        table.set_headers(["礼物1", "礼物2", "合成结果"]).add_rows(
            [
                [
                    TextCell(content=row[0]),
                    TextCell(content=row[1]),
                    TextCell(content=row[2], bold=True),
                ]
                for row in data_list
            ]
        )
        image_bytes = await ui.render(table)
        await MessageUtils.build_message(
            ["这两个礼物无法合成！\n", image_bytes]
        ).finish()

    user_console = await UserConsole.get_user(player_id)

    goods1 = await GoodsInfo.get_or_none(goods_name=gift1)
    goods2 = await GoodsInfo.get_or_none(goods_name=gift2)

    if not goods1 or not goods2:
        await MessageUtils.build_message("礼物不存在").finish()

    uuid1 = goods1.uuid
    uuid2 = goods2.uuid

    if uuid1 not in user_console.props or user_console.props[uuid1] <= 0:
        await MessageUtils.build_message(f"你没有「{gift1}」哦！").finish()

    if uuid2 not in user_console.props or user_console.props[uuid2] <= 0:
        await MessageUtils.build_message(f"你没有「{gift2}」哦！").finish()

    if uuid1 == uuid2 and user_console.props[uuid1] < 2:
        await MessageUtils.build_message(f"你需要2个「{gift1}」才能合成！").finish()

    user_console.props[uuid1] -= 1
    user_console.props[uuid2] -= 1

    result_goods = await GoodsInfo.get_or_none(goods_name=result["result"])
    if result_goods:
        result_uuid = result_goods.uuid
        if result_uuid not in user_console.props:
            user_console.props[result_uuid] = 0
        user_console.props[result_uuid] += 1

    await user_console.save(update_fields=["props"])

    rarity_emoji = {"RARE": "💎", "EPIC": "💜", "LEGENDARY": "🌟"}
    emoji = rarity_emoji.get(result["rarity"], "🎁")

    await MessageUtils.build_message(
        f"{emoji} 合成成功！\n"
        f"{gift1} + {gift2} = {result['result']}\n"
        f"稀有度: {result['rarity']}"
    ).finish()


@_matcher.assign("设置雷点")
async def _(session: Uninfo, trigger: Match[str]):
    user_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    if not trigger.available:
        persona = await UserPersona.get_or_none(
            user_id=user_id,
        )
        if persona and persona.triggers:
            triggers = persona.triggers.strip().split("\n")
            trigger_list = "\n".join([f"  - {t}" for t in triggers if t.strip()])
            await MessageUtils.build_message(
                f"你设置的雷点:\n{trigger_list}\n\n"
                f"使用「设置雷点 [内容]」添加新雷点\n"
                f"使用「设置雷点 清空」清除所有雷点"
            ).finish()
        else:
            await MessageUtils.build_message(
                "你还没有设置雷点哦~\n"
                "使用「设置雷点 [内容]」来设置\n"
                "对方触碰雷点会大幅降低好感度！"
            ).finish()

    trigger_content = trigger.result.strip()

    if trigger_content == "清空":
        persona = await UserPersona.get_or_none(
            user_id=user_id,
        )
        if persona:
            persona.triggers = ""
            await persona.save()
        await MessageUtils.build_message("已清空所有雷点").finish()

    persona, _ = await UserPersona.get_or_create(
        user_id=user_id,
    )

    existing_triggers = []
    if persona.triggers:
        existing_triggers = [
            t.strip() for t in persona.triggers.strip().split("\n") if t.strip()
        ]

    if len(existing_triggers) >= 5:
        await MessageUtils.build_message("最多只能设置5个雷点哦~").finish()

    if trigger_content in existing_triggers:
        await MessageUtils.build_message("这个雷点已经设置过了").finish()

    existing_triggers.append(trigger_content)
    persona.triggers = "\n".join(existing_triggers)
    await persona.save()

    await MessageUtils.build_message(
        f"已设置雷点: {trigger_content}\n"
        f"对方触碰此雷点会大幅降低好感度！\n"
        f"当前雷点数: {len(existing_triggers)}/5"
    ).finish()


@_matcher.assign("情侣技能")
async def _(session: Uninfo, skill: Match[str]):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    if not skill.available:
        skills = advanced_features.get_available_couple_skills(0)
        data_list = []
        for s in skills:
            status = (
                "[已解锁]" if s["unlocked"] else f"[需要好感度{s['required_affinity']}]"
            )
            skill_type = "被动" if s["passive"] else "主动"
            data_list.append(
                [
                    TextCell(content=s["name"], bold=True),
                    TextCell(content=status),
                    TextCell(content=skill_type),
                    TextCell(content=s["description"][:15] if s["description"] else ""),
                ]
            )

        table = ui.table("情侣技能", f"共 {len(skills)} 个技能")
        table.set_headers(["技能", "状态", "类型", "描述"]).add_rows(data_list)
        image_bytes = await ui.render(table)
        await MessageUtils.build_message(image_bytes).finish()

    skill_name = skill.result.strip()

    galgame_users = await GalgameUser.filter(
        player_id=player_id, status="lover"
    ).first()

    if not galgame_users:
        await MessageUtils.build_message("你还没有恋人哦~").finish()

    result = await advanced_features.use_couple_skill(galgame_users, skill_name)
    await MessageUtils.build_message(result["message"]).finish()


@_matcher.assign("好感日志")
async def _(session: Uninfo, target: Match[At]):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(session.user.id)
    if target.available:
        user_id = str(target.result.target)

    logs = await AffinityLog.get_recent_logs(
        user_id=user_id, player_id=player_id, limit=15
    )

    if not logs:
        await MessageUtils.build_message("暂无好感度变化记录").finish()

    data_list = []
    for log in logs:
        change_str = (
            f"+{float(log.change):.1f}"
            if float(log.change) > 0
            else f"{float(log.change):.1f}"
        )
        time_str = log.create_time.strftime("%m-%d %H:%M")
        change_color = "green" if float(log.change) > 0 else "red"
        data_list.append(
            [
                TextCell(content=time_str),
                TextCell(content=change_str, bold=True, color=change_color),
                TextCell(content=log.reason[:15] if log.reason else ""),
            ]
        )

    table = ui.table("好感度变化日志", f"共 {len(logs)} 条记录")
    table.set_headers(["时间", "变化", "原因"]).add_rows(data_list)
    image_bytes = await ui.render(table)
    await MessageUtils.build_message(image_bytes).finish()


@_matcher.assign("关系图谱")
async def _(session: Uninfo):
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    all_relations = await GalgameUser.filter().order_by("-affinity").limit(500)

    if not all_relations:
        await MessageUtils.build_message("还没有任何攻略关系哦~").finish()

    relation_map: dict[str, dict] = {}
    for rel in all_relations:
        player_id = rel.player_id
        user_id = rel.user_id

        if player_id not in relation_map:
            relation_map[player_id] = {
                "targets": [],
                "lovers": 0,
                "total_affinity": 0,
            }

        relation_map[player_id]["targets"].append(
            {
                "user_id": user_id,
                "affinity": float(rel.affinity),
                "status": rel.status,
                "status_name": affinity_engine.STATUS_NAMES.get(rel.status, rel.status),
            }
        )
        relation_map[player_id]["total_affinity"] += float(rel.affinity)
        if rel.status == "lover":
            relation_map[player_id]["lovers"] += 1

    image_bytes = await generate_relation_graph_image(relation_map)
    await MessageUtils.build_message(image_bytes).finish()


@_matcher.assign("礼物DIY")
async def _(
    session: Uninfo,
    name: str,
    description: Match[str],
):
    player_id = str(session.user.id)

    user_console = await UserConsole.get_user(player_id)

    if user_console.gold < 1000:
        await MessageUtils.build_message(
            f"金币不足！DIY礼物需要1000金币，当前: {user_console.gold}"
        ).finish()

    existing = await GoodsInfo.get_or_none(goods_name=name)
    if existing:
        await MessageUtils.build_message(
            f"礼物名称「{name}」已存在，请换一个名字"
        ).finish()

    user_console.gold -= 1000
    await user_console.save(update_fields=["gold"])

    desc = description.result if description.available else "一份特别的礼物"
    desc = desc[:100] if len(desc) > 100 else desc

    new_goods = await GoodsInfo.create(
        goods_name=name,
        goods_description=desc,
        goods_price=500,
        goods_discount=1.0,
        goods_limit=0,
        is_passive=False,
        daily_purchase_limit=0,
    )

    result_uuid = new_goods.uuid
    if result_uuid not in user_console.props:
        user_console.props[result_uuid] = 0
    user_console.props[result_uuid] += 1
    await user_console.save(update_fields=["props"])

    await MessageUtils.build_message(
        f"🎁 DIY礼物创建成功！\n"
        f"名称: {name}\n"
        f"描述: {desc}\n"
        f"花费: 1000金币\n"
        f"你已获得1个「{name}」"
    ).finish()


@_matcher.assign("攻略路线")
async def _(session: Uninfo, route: Match[str]):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    if not route.available:
        routes = advanced_features.get_available_routes(0)
        data_list = []
        for r in routes:
            status = (
                "[已解锁]" if r["unlocked"] else f"[需要好感度{r['unlock_affinity']}]"
            )
            bonuses = f"好感×{r['affinity_bonus']} 心情×{r['mood_bonus']} 信任×{r['trust_bonus']}"  # noqa: E501
            data_list.append(
                [
                    TextCell(content=r["name"], bold=True),
                    TextCell(content=status),
                    TextCell(content=bonuses),
                    TextCell(content=r["description"][:20] if r["description"] else ""),
                ]
            )

        table = ui.table("攻略路线", f"共 {len(routes)} 条路线")
        table.set_headers(["路线", "状态", "加成", "描述"]).add_rows(data_list)
        image_bytes = await ui.render(table)
        await MessageUtils.build_message(image_bytes).finish()

    route_name = route.result.strip()

    route_id = None
    for rid, r in advanced_features.ROUTE_TYPES.items():
        if r["name"] == route_name or rid == route_name:
            route_id = rid
            break

    if not route_id:
        available = ", ".join(
            [r["name"] for r in advanced_features.ROUTE_TYPES.values()]
        )
        await MessageUtils.build_message(
            f"未知路线: {route_name}\n可用路线: {available}"
        ).finish()

    galgame_users = await GalgameUser.filter(
        player_id=player_id,
    ).first()

    if not galgame_users:
        await MessageUtils.build_message(
            "你还没有开始攻略任何人哦~\n使用「攻略 @目标」开始攻略"
        ).finish()

    result = await advanced_features.set_route(galgame_users, route_id)
    await MessageUtils.build_message(result["message"]).finish()


@_matcher.assign("人设")
async def _(session: Uninfo, target: Match[At]):
    user_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    if target.available:
        user_id = str(target.result.target)

    persona = await UserPersona.get_or_none(
        user_id=user_id,
    )
    if not persona:
        await MessageUtils.build_message(
            "还没有设置人设哦~\n使用「设置人设 [属性] [内容]」来设置吧！"
        ).finish()

    group_user = await GroupInfoUser.filter(user_id=user_id).first()
    if group_user:
        display_name = group_user.nickname or group_user.user_name or user_id
    else:
        display_name = user_id

    avatar_path = await avatar_service.get_avatar_path(
        platform="qq", identifier=user_id
    )

    notebook = ui.notebook()
    notebook.head("人设信息", level=1)

    user_block = ui.user_info_block(
        name=display_name,
        avatar_url=avatar_path.as_uri() if avatar_path else "",
        subtitle=persona.gender or "性别未设置",
    )
    notebook.add_component(user_block)
    notebook.add_divider()

    if persona.name:
        notebook.text(f"昵称: {persona.name}")
    if persona.personality:
        notebook.text(f"性格: {persona.personality}")
    hobbies = persona.get_hobbies()
    if hobbies:
        notebook.text(f"兴趣: {', '.join(hobbies)}")
    if persona.likes:
        notebook.text(f"喜欢: {persona.likes}")
    if persona.dislikes:
        notebook.text(f"讨厌: {persona.dislikes}")
    if persona.catchphrase:
        notebook.text(f"口头禅: {persona.catchphrase}")

    image_bytes = await ui.render(notebook)
    await MessageUtils.build_message(image_bytes).finish()


@_matcher.assign("设置人设")
async def _(session: Uninfo, attr: str, content: Match[str]):
    user_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    valid_attrs = [
        "昵称",
        "性别",
        "性格",
        "口头禅",
        "兴趣",
        "喜欢",
        "讨厌",
        "说话风格",
        "背景故事",
        "喜欢的礼物",
        "讨厌的礼物",
    ]
    if attr not in valid_attrs:
        await MessageUtils.build_message(
            f"未知的属性: {attr}\n可用属性: {', '.join(valid_attrs)}"
        ).finish()

    persona, _ = await UserPersona.get_or_create(
        user_id=user_id,
    )
    attr_map = {
        "昵称": "name",
        "性别": "gender",
        "性格": "personality",
        "口头禅": "catchphrase",
        "兴趣": "hobbies",
        "喜欢": "likes",
        "讨厌": "dislikes",
        "说话风格": "speaking_style",
        "背景故事": "background_story",
        "喜欢的礼物": "favorite_gifts",
        "讨厌的礼物": "hated_gifts",
    }

    if content.available and content.result.strip() == "清空":
        setattr(persona, attr_map[attr], "")
        await persona.save()
        await MessageUtils.build_message(f"已清空 {attr}").finish()

    elif not content.available:
        current_value = getattr(persona, attr_map[attr], "")
        if current_value:
            await MessageUtils.build_message(f"当前 {attr}: {current_value}").finish()
        else:
            await MessageUtils.build_message(f"尚未设置 {attr}").finish()

    else:
        current_value = getattr(persona, attr_map[attr], "")
        new_value = content.result.strip()

        if new_value.startswith("-"):
            remove_value = new_value[1:]
            if not current_value:
                await MessageUtils.build_message(f"{attr}尚未设置，无法删除").finish()
            parts = [p.strip() for p in current_value.split("、") if p.strip()]
            if remove_value not in parts:
                await MessageUtils.build_message(
                    f"{attr}中没有「{remove_value}」可删除"
                ).finish()
            parts.remove(remove_value)
            if parts:
                setattr(persona, attr_map[attr], "、".join(parts))
                await persona.save()
                await MessageUtils.build_message(
                    f"已从 {attr} 中删除「{remove_value}」，剩余: {'、'.join(parts)}"
                ).finish()
            else:
                setattr(persona, attr_map[attr], "")
                await persona.save()
                await MessageUtils.build_message(
                    f"已从 {attr} 中删除「{remove_value}」，{attr}已清空"
                ).finish()

        elif current_value:
            combined = f"{current_value}、{new_value}"
            setattr(persona, attr_map[attr], combined)
            await persona.save()
            await MessageUtils.build_message(f"已添加 {attr}: {combined}").finish()

        else:
            setattr(persona, attr_map[attr], new_value)
            await persona.save()
            await MessageUtils.build_message(f"已设置 {attr}: {new_value}").finish()


@_matcher.assign("每日任务")
async def _(session: Uninfo):
    user_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    progress = await task_system.get_task_status(user_id)
    image_bytes = await task_system.format_task_display_image(progress)
    await MessageUtils.build_message(image_bytes).finish()


@_matcher.assign("领取奖励")
async def _(session: Uninfo, task_type: Match[str]):
    user_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    task_type_str = (
        task_type.result.strip()
        if task_type.available and task_type.result.strip()
        else "all"
    )

    TASK_TYPE_MAP = {
        "互动": "interact",
        "送礼": "gift",
        "聊天": "chat",
        "全部": "all",
    }
    task_type_str = TASK_TYPE_MAP.get(task_type_str, task_type_str)

    result = await task_system.claim_reward(user_id, task_type_str)
    if result.get("success"):
        msg = (
            f"领取成功！\n"
            f"金币: +{result['gold']}\n"
            f"好感度加成: +{result['affinity_bonus']}"
        )
        if result.get("achievement_msg"):
            msg += result["achievement_msg"]
        await MessageUtils.build_message(msg).finish()
    else:
        await MessageUtils.build_message(result.get("message", "领取失败")).finish()


@_matcher.assign("我的成就")
async def _(session: Uninfo):
    user_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    achievements = await Achievement.filter(
        player_id=user_id,
    ).all()
    if not achievements:
        await MessageUtils.build_message("还没有解锁任何成就哦~").finish()

    data_list = []
    for i, ach in enumerate(achievements[:10], 1):
        definition = ACHIEVEMENT_DEFINITIONS.get(ach.achievement_id)
        if definition:
            data_list.append(
                [
                    TextCell(content="🏆"),
                    TextCell(content=definition["name"], bold=True),
                    TextCell(content=definition["description"]),
                    TextCell(
                        content=ach.unlock_time.strftime("%Y-%m-%d")
                        if ach.unlock_time
                        else ""
                    ),
                ]
            )

    table = ui.table("我的成就", f"已解锁 {len(achievements)} 个成就")
    table.set_headers(["", "成就名称", "描述", "解锁时间"]).add_rows(data_list)
    image_bytes = await ui.render(table)
    await MessageUtils.build_message(image_bytes).finish()


@_matcher.assign("清空攻略")
async def _(session: Uninfo, target: At):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    user_id = str(target.target)
    deleted = await GalgameUser.filter(user_id=user_id, player_id=player_id).delete()
    if deleted:
        await galgame_memory.clear_memories(
            user_id=user_id,
            player_id=player_id,
            keep_important=False,
        )
        await MessageUtils.build_message("已清空对该用户的攻略数据").finish()
    else:
        await MessageUtils.build_message("你还没有攻略该用户哦~").finish()


@_matcher.assign("纪念日")
async def _(session: Uninfo, target: Match[At]):
    player_id = str(session.user.id)
    try:
        await get_group_id(session)
    except ValueError as e:
        await MessageUtils.build_message(str(e)).finish()

    if target.available:
        user_id = str(target.result.target)
        galgame_user = await GalgameUser.get_or_none(
            user_id=user_id, player_id=player_id
        )
        if not galgame_user:
            await MessageUtils.build_message("你还没有攻略该用户哦~").finish()
        if galgame_user.first_meet:
            days = (
                datetime.now(pytz.timezone("Asia/Shanghai")) - galgame_user.first_meet
            ).days
            from .services.achievement_system import achievement_system

            if days >= 30:
                await achievement_system.check_and_unlock(
                    player_id, "anniversary_30", True
                )
            if days >= 100:
                await achievement_system.check_and_unlock(
                    player_id, "anniversary_100", True
                )
            await MessageUtils.build_message(f"你们已经相识 {days} 天了！").finish()
        else:
            await MessageUtils.build_message("还没有纪念日记录哦~").finish()
    else:
        targets = await GalgameUser.get_player_targets(
            player_id=player_id,
        )
        if not targets:
            await MessageUtils.build_message("你还没有攻略任何人哦~").finish()

        data_list = []
        for t in targets[:5]:
            if t.first_meet:
                days = (
                    datetime.now(pytz.timezone("Asia/Shanghai")) - t.first_meet
                ).days
                group_user = await GroupInfoUser.get_or_none(
                    user_id=t.user_id,
                )
                if group_user:
                    name = group_user.nickname or group_user.user_name or t.user_id
                else:
                    name = t.user_id

                avatar_path = await avatar_service.get_avatar_path(
                    platform="qq", identifier=t.user_id
                )
                avatar_cell = (
                    ImageCell(src=avatar_path.as_uri(), shape="circle")
                    if avatar_path
                    else TextCell(content="")
                )

                data_list.append(
                    [
                        avatar_cell,
                        TextCell(content=name),
                        TextCell(content=f"{days} 天", bold=True),
                        TextCell(
                            content=t.first_meet.strftime("%Y-%m-%d")
                            if t.first_meet
                            else ""
                        ),
                    ]
                )

        if not data_list:
            await MessageUtils.build_message("还没有纪念日记录哦~").finish()

        table = ui.table("纪念日", "记录每一次相遇")
        table.set_headers(["头像", "昵称", "相识时长", "相遇日期"]).add_rows(data_list)
        image_bytes = await ui.render(table)
        await MessageUtils.build_message(image_bytes).finish()


@_buy_gift_matcher.assign("$main")
async def _(session: Uninfo, name: Match[str], num: Match[str]):
    player_id = str(session.user.id)

    if not name.available:
        gifts = await GoodsInfo.filter(partition="攻略礼物").all()
        if gifts:
            data_list = [
                [
                    g.goods_name,
                    f"{g.goods_price}金币",
                    g.goods_description[:15] if g.goods_description else "",
                ]
                for g in gifts[:10]
            ]
            table = ui.table("可用礼物", f"共 {len(gifts)} 种礼物")
            table.set_headers(["礼物名称", "价格", "描述"]).add_rows(
                [
                    [
                        TextCell(content=row[0]),
                        TextCell(content=row[1], bold=True),
                        TextCell(content=row[2]),
                    ]
                    for row in data_list
                ]
            )
            image_bytes = await ui.render(table)
            await MessageUtils.build_message(
                ["请指定要购买的礼物名称\n", image_bytes]
            ).finish()
        else:
            await MessageUtils.build_message("请指定要购买的礼物名称").finish()

    gift_name = name.result.strip()
    buy_num = 1

    num_str = ""
    if num.available:
        num_str = num.result.strip()
        x_match = re.match(r"x(\d+)", num_str, re.IGNORECASE)
        if x_match:
            buy_num = int(x_match.group(1))
        elif num_str.isdigit():
            buy_num = int(num_str)

    num_match = re.search(r"\s*[xX×](\d+)\s*$", gift_name)
    if num_match:
        buy_num = int(num_match.group(1))
        gift_name = gift_name[: num_match.start()].strip()

    goods_list = await GoodsInfo.filter(partition="攻略礼物").all()
    gift_info = None
    goods_info = None

    if gift_name.isdigit():
        idx = int(gift_name) - 1
        if idx >= 0 and idx < len(goods_list):
            goods_info = goods_list[idx]
            gift_info = gift_system.get_gift_info(goods_info.goods_name)
        else:
            await MessageUtils.build_message(
                f"物品序号 {gift_name} 不存在\n当前商店共有 {len(goods_list)} 种礼物"
            ).finish()
    else:
        gift_info = gift_system.get_gift_info(gift_name)
        goods_info = await GoodsInfo.get_or_none(goods_name=gift_name)

    if not gift_info and not goods_info:
        await MessageUtils.build_message(
            f"未知的礼物「{gift_name}」\n请查看商店可购买的礼物列表"
        ).finish()

    if buy_num < 1:
        await MessageUtils.build_message("购买数量必须大于0哦~").finish()
    if buy_num > 99:
        await MessageUtils.build_message("单次最多购买99个哦~").finish()

    if (
        not gift_info
        and goods_info
        and goods_info.partition not in ["攻略礼物", "攻略道具"]
    ):
        await MessageUtils.build_message(
            f"「{gift_name}」不是攻略礼物或道具哦~"
        ).finish()

    final_gift_name = goods_info.goods_name if goods_info else gift_name
    result = await ShopManage.buy_prop(player_id, final_gift_name, buy_num)
    await MessageUtils.build_message(result).finish()
