# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont
import textwrap

def draw_lyric_line(draw, text, x, y, max_width, font, fill, is_current=False, bar_color=None):
    """画一行歌词，当前行左侧加彩色竖条"""
    if is_current and bar_color:
        draw.rounded_rectangle([x-16, y-2, x-8, y+font.size+2], radius=3, fill=bar_color)
    char_w = max(1, draw.textlength("好", font=font))
    chars_per_line = max(1, int(max_width / char_w))
    lines = textwrap.wrap(text, width=chars_per_line)
    if not lines:
        lines = [text]
    line_h = font.size + 8
    for i, line in enumerate(lines):
        draw.text((x, y + i * line_h), line, fill=fill, font=font)
    return len(lines) * line_h

def main():
    base_image_path = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/视频帧_0012.jpg"
    output_image_path = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/竖屏设计效果图.jpg"
    font_path = "/System/Library/Fonts/STHeiti Medium.ttc"

    try:
        orig_img = Image.open(base_image_path).convert("RGBA")
    except Exception as e:
        print(f"Error: {e}"); return

    # 视频保持原始比例
    orig_w, orig_h = orig_img.size
    video_w = 720
    video_h = int(video_w * orig_h / orig_w)     # ≈ 542

    canvas_w, canvas_h = 720, 1280

    # ── 顶部框加高，底部框压缩 ──
    # 总黑边 = 1280 - 542 = 738px，顶部给 480px，底部给 258px
    top_h   = 480
    video_y = top_h                               # 视频从 480 开始
    bottom_h = canvas_h - video_y - video_h       # = 258

    video_resized = orig_img.resize((video_w, video_h), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (canvas_w, canvas_h), (26, 30, 42, 255))
    canvas.paste(video_resized, (0, video_y), video_resized)
    draw = ImageDraw.Draw(canvas)

    # 字体
    try:
        font_label   = ImageFont.truetype(font_path, 26)
        font_name    = ImageFont.truetype(font_path, 36)
        font_current = ImageFont.truetype(font_path, 32)   # 当前句
        font_nearby  = ImageFont.truetype(font_path, 27)   # 上/下句
        font_far     = ImageFont.truetype(font_path, 24)   # 再下一句
        font_sub     = ImageFont.truetype(font_path, 24)
        font_next    = ImageFont.truetype(font_path, 34)
        font_hint    = ImageFont.truetype(font_path, 26)
    except:
        font_label = font_name = font_current = font_nearby = font_far = font_sub = font_next = font_hint = ImageFont.load_default()

    gender_map = {
        "何俊":"female","张艳":"female","何继业":"male",
        "杨榕":"female","吴岷":"male","王一茜":"female",
        "朱文峰":"male","吴佳臻":"male","吴佳雯":"female","齐唱":"chorus"
    }
    color_map = {
        "male":   (56,189,248,255),
        "female": (251,113,133,255),
        "chorus": (251,191,36,255),
        "default":(244,244,245,255)
    }

    PAD = 14

    # ══════════════════════════════════════
    # 顶部卡片（0 ~ top_h=480）提词器滚动
    # ══════════════════════════════════════
    singer1_name = "朱文峰"
    s1_color = color_map[gender_map.get(singer1_name, "default")]

    # 模拟滚动歌词窗口（实际渲染时根据当前帧时间动态决定）
    lyrics_window = [
        ("曾经", False, 3),           # -1: 上一句（已唱完）
        ("春风不解风情，吹动少年的心", True,  2),  #  0: 当前句（高亮）
        ("为什么不把别人的悲伤放在心上", False, 1),  # +1: 下一句
        ("遥远的路程昨日的梦以及远去的笑声", False, 0),  # +2: 再下一句
    ]
    # 不透明度档次 (3=暗, 2=较亮, 1=半亮, 0=很暗)
    alpha_map = {3: 80, 2: 255, 1: 160, 0: 90}

    c1x1, c1y1 = PAD, PAD
    c1x2, c1y2 = canvas_w - PAD, top_h - PAD

    draw.rounded_rectangle([c1x1,c1y1,c1x2,c1y2],
        radius=20, fill=(20,25,40,250), outline=(255,255,255,80), width=2)
    draw.rounded_rectangle([c1x1+3,c1y1+3,c1x1+13,c1y2-3], radius=5, fill=s1_color)

    ix1 = c1x1 + 26
    max_w1 = c1x2 - ix1 - 12

    # 第1行：标题 + 姓名
    draw.text((ix1, c1y1+14), "🎤 正在演唱 · 寿诞献礼", fill=(165,169,185,230), font=font_label)
    draw.text((ix1, c1y1+14+font_label.size+10), singer1_name, fill=s1_color, font=font_name)

    # 分割线
    div_y = c1y1 + 14 + font_label.size + 10 + font_name.size + 12
    draw.line([ix1, div_y, c1x2-12, div_y], fill=(255,255,255,40), width=1)

    # 滚动歌词区域
    lyric_area_y = div_y + 14
    cursor_y = lyric_area_y

    for (text, is_current, alpha_key) in lyrics_window:
        a = alpha_map[alpha_key]
        if is_current:
            font = font_current
            fill = (*s1_color[:3], a)      # 用性别色高亮当前句
        elif alpha_key == 3:
            font = font_nearby
            fill = (160, 163, 175, a)      # 上一句：暗灰
        elif alpha_key == 1:
            font = font_nearby
            fill = (200, 203, 215, a)      # 下一句：中灰
        else:
            font = font_far
            fill = (150, 153, 165, a)      # 下下一句：很暗

        h = draw_lyric_line(draw, text, ix1, cursor_y, max_w1, font, fill,
                            is_current=is_current, bar_color=s1_color if is_current else None)
        cursor_y += h + (16 if is_current else 10)

    # ══════════════════════════════════════
    # 底部卡片（video_y+video_h ~ 1280）压缩版
    # ══════════════════════════════════════
    singer2_name = "王一茜"
    s2_color = color_map[gender_map.get(singer2_name, "default")]

    c2x1 = PAD
    c2y1 = video_y + video_h + PAD
    c2x2 = canvas_w - PAD
    c2y2 = canvas_h - PAD

    draw.rounded_rectangle([c2x1,c2y1,c2x2,c2y2],
        radius=20, fill=(20,25,40,220), outline=(255,255,255,50), width=2)

    ix2 = c2x1 + 20

    # 标签 + 姓名 + 倒计时（一行搞定，底部框压缩了所以竖向空间有限）
    row_y = c2y1 + 16
    draw.text((ix2, row_y), "⏱️ 准备接麦: ", fill=(140,143,158,255), font=font_sub)
    sw = draw.textlength("⏱️ 准备接麦: ", font=font_sub)
    draw.text((ix2+sw, row_y-4), singer2_name, fill=s2_color, font=font_next)
    nw = draw.textlength(singer2_name, font=font_next)
    draw.text((ix2+sw+nw+10, row_y+2), "(3秒后唱)", fill=(251,191,36,255), font=font_hint)

    # 首句几字
    hint_y = row_y + font_next.size + 12
    draw.text((ix2, hint_y), "首句: 让昨日脸上...", fill=(190,193,205,200), font=font_hint)

    canvas.convert("RGB").save(output_image_path, "JPEG", quality=95)
    print(f"Saved: {output_image_path}")

if __name__ == "__main__":
    main()
