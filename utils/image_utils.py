import io
import math

from PIL import Image, ImageDraw, ImageFont

from zhenxun.models.group_member_info import GroupInfoUser


async def generate_relation_graph_image(relation_map: dict) -> bytes:
    width = 900
    max_players = len(relation_map)
    cards_per_row = 2
    card_width = (width - 60) // cards_per_row
    card_height = 220
    spacing = 20
    header_height = 100
    padding = 20

    rows = math.ceil(max_players / cards_per_row)
    height = header_height + rows * (card_height + spacing) + padding

    background_color = (255, 255, 255)
    card_background = (255, 255, 255)
    text_color = (30, 30, 30)
    primary_color = (45, 55, 72)
    accent_color = (59, 130, 246)
    border_color = (229, 231, 235)

    image = Image.new("RGB", (width, height), background_color)
    draw = ImageDraw.Draw(image)

    font_paths = [
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/root/.local/share/fonts/FZSEJW.ttf",
    ]
    font = ImageFont.load_default()
    header_font = ImageFont.load_default()
    title_font = ImageFont.load_default()

    for font_path in font_paths:
        try:
            font = ImageFont.truetype(font_path, 14)
            header_font = ImageFont.truetype(font_path, 16)
            title_font = ImageFont.truetype(font_path, 24)
            break
        except OSError:
            continue

    title = "关系图谱"
    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_width = title_bbox[2] - title_bbox[0]
    title_x = width // 2 - title_width // 2
    title_y = 30
    draw.text((title_x, title_y), title, font=title_font, fill=primary_color)

    stats = f"共 {len(relation_map)} 人有攻略关系"
    stats_bbox = draw.textbbox((0, 0), stats, font=font)
    stats_width = stats_bbox[2] - stats_bbox[0]
    stats_x = width // 2 - stats_width // 2
    stats_y = 70
    draw.text((stats_x, stats_y), stats, font=font, fill=text_color)

    draw.line([(50, 90), (width - 50, 90)], fill=border_color, width=1)

    sorted_players = sorted(
        relation_map.items(),
        key=lambda x: x[1]["total_affinity"],
        reverse=True,
    )

    for index, (player_id, data) in enumerate(sorted_players):
        row = index // cards_per_row
        col = index % cards_per_row
        card_x = padding + col * (card_width + spacing)
        card_y = header_height + row * (card_height + spacing) + padding

        draw.rectangle(
            (card_x, card_y, card_x + card_width, card_y + card_height),
            fill=card_background,
            outline=border_color,
            width=1,
        )

        draw.rectangle(
            (card_x, card_y, card_x + card_width, card_y + 40),
            fill=accent_color,
            outline=accent_color,
        )

        group_user = await GroupInfoUser.filter(user_id=player_id).first()
        player_name = (
            group_user.nickname or group_user.user_name or player_id
            if group_user
            else player_id
        )

        name_bbox = draw.textbbox((0, 0), player_name, font=header_font)
        name_width = name_bbox[2] - name_bbox[0]
        name_x = card_x + (card_width - name_width) // 2
        name_y = card_y + 10
        draw.text((name_x, name_y), player_name, font=header_font, fill=(255, 255, 255))

        lover_count = data["lovers"]
        target_count = len(data["targets"])
        total_affinity = data["total_affinity"]

        stats_y = card_y + 50
        draw.text(
            (card_x + 20, stats_y),
            f"目标数: {target_count}人",
            font=font,
            fill=text_color,
        )
        draw.text(
            (card_x + 20, stats_y + 22),
            f"恋人数: {lover_count}人",
            font=font,
            fill=text_color,
        )
        draw.text(
            (card_x + 20, stats_y + 44),
            f"总好感: {total_affinity:.1f}",
            font=font,
            fill=text_color,
        )

        top_targets = sorted(
            data["targets"], key=lambda x: x["affinity"], reverse=True
        )[:3]

        if top_targets:
            draw.text(
                (card_x + 20, stats_y + 66),
                "Top目标:",
                font=font,
                fill=text_color,
            )
            target_y = stats_y + 86
            for t in top_targets:
                target_user_id = t["user_id"]
                target_group_user = await GroupInfoUser.filter(
                    user_id=target_user_id
                ).first()
                target_name = (
                    target_group_user.nickname
                    or target_group_user.user_name
                    or target_user_id[-4:]
                    if target_group_user
                    else target_user_id[-4:]
                )
                target_text = f"- {target_name}: {t['affinity']:.0f}"
                if len(target_text) > 25:
                    target_text = target_text[:22] + "..."
                draw.text(
                    (card_x + 30, target_y),
                    target_text,
                    font=font,
                    fill=accent_color,
                )
                target_y += 20

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer.getvalue()
