from nonebot_plugin_uninfo import Uninfo

from zhenxun.utils.message import MessageUtils


async def get_player_id(session: Uninfo) -> str:
    return str(session.user.id)


async def get_group_id(session: Uninfo) -> str:
    if not session.group or not session.group.id:
        raise ValueError("请在群聊中使用此功能")
    return str(session.group.id)


async def get_session_info(session: Uninfo) -> tuple[str, str]:
    player_id = await get_player_id(session)
    try:
        group_id = await get_group_id(session)
    except ValueError:
        group_id = ""
    return player_id, group_id


async def check_not_self(player_id: str, user_id: str, msg: str = "不能对自己操作哦~"):
    if user_id == player_id:
        await MessageUtils.build_message(msg).finish()


async def require_galgame_user(user_id: str, player_id: str, msg: str | None = None):
    from ..models.galgame_user import GalgameUser

    galgame_user = await GalgameUser.get_or_none(user_id=user_id, player_id=player_id)
    if not galgame_user:
        default_msg = "你还没有攻略TA哦~\n使用「攻略 @TA」开始攻略吧！"
        await MessageUtils.build_message(msg or default_msg).finish()
    return galgame_user


async def require_active_target(user_id: str):
    from ..services.advanced_system import advanced_system

    activity = await advanced_system.check_activity(user_id)
    if not activity.is_active_today:
        await MessageUtils.build_message(
            "TA今天还没有在群里说过话呢...\n等TA出现再互动吧~"
        ).finish()
    return activity


async def get_user_name(user_id: str) -> str:
    from zhenxun.models.group_member_info import GroupInfoUser

    group_user = await GroupInfoUser.filter(user_id=user_id).first()
    if group_user:
        return group_user.nickname or group_user.user_name or user_id
    return user_id
