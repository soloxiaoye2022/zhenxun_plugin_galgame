from zhenxun import ui
from zhenxun.models.group_member_info import GroupInfoUser
from zhenxun.services.avatar_service import avatar_service
from zhenxun.ui.models import ImageCell, TextCell
from zhenxun.utils.message import MessageUtils

from ..models.galgame_user import GalgameUser
from ..models.user_persona import UserPersona
from ..services.affinity_engine import affinity_engine


async def show_list(player_id: str):
    targets = await GalgameUser.get_player_targets(player_id=player_id)
    if not targets:
        await MessageUtils.build_message(
            "你还没有攻略任何人哦~\n使用「攻略 @目标」开始攻略吧！"
        ).finish()

    data_list = []
    for i, target in enumerate(targets[:10], 1):
        group_user = await GroupInfoUser.filter(user_id=target.user_id).first()
        if group_user:
            name = group_user.nickname or group_user.user_name or target.user_id
        else:
            name = target.user_id
        status = affinity_engine.get_status_display(target)

        avatar_path = await avatar_service.get_avatar_path(
            platform="qq", identifier=target.user_id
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
                TextCell(content=f"{float(target.affinity):.1f}", bold=True),
                TextCell(content=status),
                TextCell(content=str(target.interaction_count)),
                TextCell(content=str(target.gift_count)),
            ]
        )

    table = ui.table("我的攻略列表", f"共攻略 {len(targets)} 人")
    table.set_headers(
        ["排名", "头像", "昵称", "好感度", "状态", "互动", "送礼"]
    ).add_rows(data_list)
    image_bytes = await ui.render(table)
    await MessageUtils.build_message(image_bytes).finish()


async def show_rank():
    all_relations = list(await GalgameUser.all().order_by("-affinity").limit(50))
    if not all_relations:
        await MessageUtils.build_message("还没有人开始攻略哦~").finish()

    data_list = []
    for i, rel in enumerate(all_relations[:20], 1):
        group_user = await GroupInfoUser.filter(user_id=rel.user_id).first()
        if group_user:
            name = group_user.nickname or group_user.user_name or rel.user_id
        else:
            name = rel.user_id
        status = affinity_engine.get_status_display(rel)

        avatar_path = await avatar_service.get_avatar_path(
            platform="qq", identifier=rel.user_id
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
                TextCell(content=f"{float(rel.affinity):.1f}", bold=True),
                TextCell(content=status),
            ]
        )

    table = ui.table("攻略排行榜", f"共 {len(all_relations)} 人正在攻略")
    table.set_headers(["排名", "头像", "昵称", "好感度", "状态"]).add_rows(data_list)
    image_bytes = await ui.render(table)
    await MessageUtils.build_message(image_bytes).finish()


async def generate_report(
    galgame_user: GalgameUser,
    persona: UserPersona | None,
) -> bytes:
    group_user = await GroupInfoUser.filter(user_id=galgame_user.user_id).first()
    if group_user:
        name = group_user.nickname or group_user.user_name or galgame_user.user_id
    else:
        name = galgame_user.user_id

    avatar_path = await avatar_service.get_avatar_path(
        platform="qq", identifier=galgame_user.user_id
    )

    notebook = ui.notebook()
    notebook.head("攻略进度", level=1)

    user_block = ui.user_info_block(
        name=name,
        avatar_url=avatar_path.as_uri() if avatar_path else "",
        subtitle=affinity_engine.get_status_display(galgame_user),
    )
    notebook.add_component(user_block)

    notebook.add_divider()

    notebook.head("属性", level=2)
    notebook.text(f"好感度: {float(galgame_user.affinity):.1f}")
    notebook.text(f"心情: {float(galgame_user.mood):.1f}/100")
    notebook.text(f"信任度: {float(galgame_user.trust):.1f}/100")
    notebook.text(f"亲密度: {float(galgame_user.intimacy):.1f}/100")

    notebook.add_divider()

    notebook.head("统计", level=2)
    notebook.text(f"互动次数: {galgame_user.interaction_count}")
    notebook.text(f"送礼次数: {galgame_user.gift_count}")
    notebook.text(f"事件次数: {galgame_user.event_count}")

    if galgame_user.route:
        notebook.add_divider()
        notebook.head("攻略路线", level=2)
        notebook.text(f"当前路线: {galgame_user.route}")

    notebook.add_divider()
    notebook.head("关系", level=2)
    notebook.text(f"当前状态: {galgame_user.get_status_name()}")

    notebook.add_divider()
    notebook.head("纪念", level=2)
    first_meet = (
        galgame_user.first_meet.strftime("%Y-%m-%d")
        if galgame_user.first_meet
        else "未知"
    )
    last_interaction = (
        galgame_user.last_interaction.strftime("%Y-%m-%d %H:%M")
        if galgame_user.last_interaction
        else "无"
    )
    notebook.text(f"初次相遇: {first_meet}")
    notebook.text(f"最后互动: {last_interaction}")

    return await ui.render(notebook)
