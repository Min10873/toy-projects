# -*- coding: utf-8 -*-
import cv2
import re
import os
import math
import textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# 需要在歌词中标红的特殊词汇
HIGHLIGHT_WORDS = ["全家"]
HIGHLIGHT_COLOR = (245, 74, 69, 255)   # 飞书原色 #f54a45


# ──────────────────────────────────────────
# 工具函数
# ──────────────────────────────────────────
def parse_time_to_seconds(t_str):
    if not t_str:
        return 0.0
    t_str = str(t_str).strip()
    match = re.search(r'(\d+)[\'"":：](\d+)', t_str)
    if match:
        mins = int(match.group(1))
        secs = int(match.group(2))
        return mins * 60.0 + secs
    return 0.0


def split_by_highlights(text):
    """将歌词文本按高亮词切分为 [(片段文字, 是否高亮), ...]"""
    pattern = '(' + '|'.join(re.escape(w) for w in HIGHLIGHT_WORDS) + ')'
    parts = re.split(pattern, text)
    result = []
    for part in parts:
        if part in HIGHLIGHT_WORDS:
            result.append((part, True))
        elif part:
            result.append((part, False))
    return result


def draw_rich_line(draw, text, x, y, font, base_fill):
    """单行渲染：普通文字用 base_fill，高亮词用 HIGHLIGHT_COLOR，返回行总宽度"""
    parts = split_by_highlights(text)
    cursor_x = x
    for (seg, is_highlight) in parts:
        color = HIGHLIGHT_COLOR if is_highlight else base_fill
        draw.text((cursor_x, y), seg, fill=color, font=font)
        cursor_x += draw.textlength(seg, font=font)
    return cursor_x - x


def draw_rich_multiline(draw, text, x, y, font, base_fill, max_width, line_gap=8):
    """多行富文本渲染（自动换行 + 内联高亮），返回总高度"""
    char_w = max(1, draw.textlength("好", font=font))
    chars_per_line = max(1, int(max_width / char_w))
    # 先把全文按行切分（wrap 不感知高亮，但字数结果相同）
    lines = textwrap.wrap(text, width=chars_per_line)
    if not lines:
        lines = [text]
    lh = font.size + line_gap
    for i, line in enumerate(lines):
        draw_rich_line(draw, line, x, y + i * lh, font, base_fill)
    return len(lines) * lh


def wrap_text(draw, text, font, max_width):
    """按像素宽度将文本切割成行列表（仅用于无富文本场合）"""
    char_w = max(1, draw.textlength("好", font=font))
    chars_per_line = max(1, int(max_width / char_w))
    lines = textwrap.wrap(text, width=chars_per_line)
    return lines if lines else [text]


def draw_multiline(draw, lines, x, y, font, fill, line_gap=8):
    """逐行绘制，返回总高度"""
    lh = font.size + line_gap
    for i, line in enumerate(lines):
        draw.text((x, y + i * lh), line, fill=fill, font=font)
    return len(lines) * lh



# ──────────────────────────────────────────
# 主渲染函数
# ──────────────────────────────────────────
def main():
    video_path       = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/明天会更好.mp4"
    audio_path       = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/audio_temp.m4a"
    temp_video_path  = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/temp_no_audio.mp4"
    final_output_path= "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/明天会更好_带字幕.mp4"
    font_path        = "/System/Library/Fonts/STHeiti Medium.ttc"

    if not os.path.exists(video_path):
        print(f"错误: 找不到视频文件 {video_path}")
        return

    # ── 1. 提取音频 ──
    print("正在提取原始视频音频...")
    os.system(f'ffmpeg -y -i "{video_path}" -vn -acodec copy "{audio_path}"')

    # ── 2. 打开视频 ──
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("错误: 无法打开视频文件"); return

    fps          = cap.get(cv2.CAP_PROP_FPS)
    orig_width   = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    orig_height  = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    # ── 3. 竖屏布局参数 ──
    canvas_w, canvas_h = 720, 1280

    # 视频保持原始比例（不拉伸）
    video_w = canvas_w
    video_h = int(video_w * orig_height / orig_width)   # ≈ 542

    # 顶部框更高，底部框更矮
    top_h    = 480          # 顶部黑边高度
    video_y  = top_h        # 视频起始 y
    bottom_h = canvas_h - video_y - video_h   # 底部黑边高度 ≈ 258

    print(f"原视频: {orig_width}x{orig_height} | 竖屏: {canvas_w}x{canvas_h}")
    print(f"顶部框: {top_h}px | 视频: {video_h}px | 底部框: {bottom_h}px")
    print(f"帧率: {fps:.2f} | 总帧数: {total_frames}")

    # ── 4. 字体 ──
    try:
        font_label   = ImageFont.truetype(font_path, 26)   # 小标签
        font_name    = ImageFont.truetype(font_path, 36)   # 演唱者姓名
        font_current = ImageFont.truetype(font_path, 32)   # 当前歌词（高亮）
        font_nearby  = ImageFont.truetype(font_path, 27)   # 前/后一句
        font_far     = ImageFont.truetype(font_path, 24)   # 再远一句
        font_sub     = ImageFont.truetype(font_path, 24)   # 准备接麦标签
        font_next    = ImageFont.truetype(font_path, 34)   # 下一位姓名
        font_hint    = ImageFont.truetype(font_path, 26)   # 倒计时/首句
    except Exception as e:
        print(f"字体加载失败: {e}, 使用默认字体")
        font_label = font_name = font_current = font_nearby = font_far = \
            font_sub = font_next = font_hint = ImageFont.load_default()

    # ── 5. 数据：段落 + 性别 + 颜色 ──
    segments_raw = [
        {"start": "00:00", "end": "00:07", "name": "吴佳雯", "lyric": "轻轻敲醒沉睡的心灵，慢慢张开你的眼睛"},
        {"start": "00:07", "end": "00:14", "name": "吴佳臻", "lyric": "看看忙碌的世界，是否依然孤独地转个不停"},
        {"start": "00:14", "end": "00:20", "name": "朱文峰", "lyric": "春风不解风情，吹动少年的心"},
        {"start": "00:20", "end": "00:28", "name": "王一茜", "lyric": "让昨日脸上的泪痕，随记忆风干了"},
        {"start": "00:28", "end": "00:34", "name": "吴岷",   "lyric": "抬头寻找天空的翅膀，候鸟出现它的影迹"},
        {"start": "00:34", "end": "00:41", "name": "杨榕",   "lyric": "带来远处的饥荒无情的战火，依然存在的消息"},
        {"start": "00:41", "end": "00:47", "name": "何继业", "lyric": "玉山白雪飘零，燃烧少年的心"},
        {"start": "00:47", "end": "00:55", "name": "张艳",   "lyric": "使真情溶化成音符，倾诉遥远的祝福"},
        {"start": "00:55", "end": "01:08", "name": "何俊",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "01:08", "end": "01:21", "name": "吴佳雯", "lyric": "让我们的笑容，充满着青春的骄傲，为明天献出虔诚的祈祷"},
        {"start": "01:21", "end": "01:27", "name": "吴佳臻", "lyric": "谁能不顾自己的家园，抛开记忆中的童年"},
        {"start": "01:27", "end": "01:34", "name": "朱文峰", "lyric": "谁能忍心看那昨日的忧愁，带走我们的笑容"},
        {"start": "01:34", "end": "01:40", "name": "王一茜", "lyric": "青春不解红尘，胭脂沾染了灰"},
        {"start": "01:40", "end": "01:49", "name": "吴岷",   "lyric": "让久违不见的泪水，滋润了你的面容"},
        {"start": "01:49", "end": "02:01", "name": "杨榕",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "02:01", "end": "02:17", "name": "何继业", "lyric": "让我们的笑容，充满着青春的骄傲，为明天献出虔诚的祈祷"},
        {"start": "02:17", "end": "02:24", "name": "张艳",   "lyric": "轻轻敲醒沉睡的心灵，慢慢张开你的眼睛"},
        {"start": "02:24", "end": "02:30", "name": "何俊",   "lyric": "看看忙碌的世界，是否依然孤独地转个不停"},
        {"start": "02:30", "end": "02:37", "name": "吴佳雯", "lyric": "日出唤醒清晨，大地光彩重生"},
        {"start": "02:37", "end": "02:45", "name": "吴佳臻", "lyric": "让和风拂出的音响，谱成生命的乐章"},
        {"start": "02:45", "end": "02:58", "name": "齐唱",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "02:58", "end": "03:11", "name": "齐唱",   "lyric": "让我们的笑容，充满着青春的骄傲，让我们期待明天会更好"},
        {"start": "03:11", "end": "03:23", "name": "齐唱",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "03:23", "end": "03:36", "name": "齐唱",   "lyric": "让我们的笑容，充满着青春的骄傲，让我们期待明天会更好"},
        {"start": "03:36", "end": "03:50", "name": "张艳",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "03:50", "end": "04:02", "name": "杨榕",   "lyric": "让我们的笑容，充满着青春的骄傲，让我们期待明天会更好"},
        {"start": "04:02", "end": "04:15", "name": "何俊",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "04:15", "end": "04:28", "name": "吴佳臻", "lyric": "让我们的笑容，充满着青春的骄傲，让我们期待全家会更好"},
        {"start": "04:28", "end": "04:42", "name": "齐唱",   "lyric": "唱出你的热情，伸出你双手，让我拥抱着你的梦，让我拥有你真心的面孔"},
        {"start": "04:42", "end": "04:56", "name": "齐唱",   "lyric": "让我们的笑容，充满着青春的骄傲，让我们期待全家会更好"},
    ]

    segments = []
    for s in segments_raw:
        segments.append({
            "start_sec": parse_time_to_seconds(s["start"]),
            "end_sec":   parse_time_to_seconds(s["end"]),
            "name":      s["name"],
            "lyric":     s["lyric"]
        })

    gender_map = {
        "何俊": "female", "张艳": "female", "何继业": "male",
        "杨榕": "female", "吴岷": "male",   "王一茜": "female",
        "朱文峰": "male", "吴佳臻": "male", "吴佳雯": "female",
        "齐唱": "chorus"
    }
    color_map = {
        "male":    (56,  189, 248, 255),
        "female":  (251, 113, 133, 255),
        "chorus":  (251, 191, 36,  255),
        "default": (244, 244, 245, 255)
    }

    # ── 6. 写入器 ──
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(temp_video_path, fourcc, fps, (canvas_w, canvas_h))

    # ── 7. 逐帧渲染 ──
    print("开始渲染竖屏字幕层...")
    PAD = 14
    frame_idx = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        t = frame_idx / fps

        # 找到当前段落索引
        curr_idx = None
        for i, s in enumerate(segments):
            if s["start_sec"] <= t < s["end_sec"]:
                curr_idx = i
                break

        # 找下一个不同名的段落
        next_seg = None
        if curr_idx is not None:
            curr_name = segments[curr_idx]["name"]
            for s in segments[curr_idx+1:]:
                if s["start_sec"] > segments[curr_idx]["start_sec"]:
                    next_seg = s
                    break
        else:
            for s in segments:
                if s["start_sec"] > t:
                    next_seg = s
                    break

        # ── 帧 → PIL ──
        pil_frame = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).convert("RGBA")
        video_resized = pil_frame.resize((video_w, video_h), Image.Resampling.LANCZOS)

        canvas = Image.new("RGBA", (canvas_w, canvas_h), (26, 30, 42, 255))
        canvas.paste(video_resized, (0, video_y), video_resized)
        draw = ImageDraw.Draw(canvas)

        # ══════════════════════════════════════
        # 顶部卡片：卡拉OK滚动提词器
        # ══════════════════════════════════════
        c1x1, c1y1 = PAD, PAD
        c1x2, c1y2 = canvas_w - PAD, top_h - PAD

        draw.rounded_rectangle([c1x1,c1y1,c1x2,c1y2],
            radius=20, fill=(20,25,40,250), outline=(255,255,255,80), width=2)

        if curr_idx is not None:
            seg = segments[curr_idx]
            singer_name = seg["name"]
            s_color = color_map[gender_map.get(singer_name, "default")]

            # 左侧色条
            draw.rounded_rectangle([c1x1+3,c1y1+3,c1x1+13,c1y2-3],
                radius=5, fill=s_color)

            ix = c1x1 + 26
            max_w = c1x2 - ix - 12

            # ── 第1行：标签 + 副标题 ──
            draw.text((ix, c1y1+14), "🎤 正在演唱", fill=(175,180,196,230), font=font_label)
            lw = draw.textlength("🎤 正在演唱", font=font_label)
            draw.text((ix+lw, c1y1+16), "  ·  寿诞献礼", fill=(105,110,128,200), font=font_hint)

            # ── 第2行：演唱者姓名 ──
            name_y = c1y1 + 14 + font_label.size + 10
            draw.text((ix, name_y), singer_name, fill=s_color, font=font_name)

            # ── 分割线 ──
            div_y = name_y + font_name.size + 10
            draw.line([ix, div_y, c1x2-12, div_y], fill=(255,255,255,35), width=1)

            # ── 歌词滚动区域 ──
            # 显示窗口：[curr-1, curr, curr+1, curr+2]
            lyric_area_y = div_y + 12
            cursor_y = lyric_area_y

            lyric_entries = []
            # 上一句（已唱）
            if curr_idx > 0:
                lyric_entries.append(("prev", segments[curr_idx-1]["lyric"]))
            else:
                lyric_entries.append(("prev", ""))
            # 当前句
            lyric_entries.append(("current", seg["lyric"]))
            # 下一句
            if curr_idx+1 < len(segments):
                lyric_entries.append(("next1", segments[curr_idx+1]["lyric"]))
            # 再下一句
            if curr_idx+2 < len(segments):
                lyric_entries.append(("next2", segments[curr_idx+2]["lyric"]))

            for (role, lyric_text) in lyric_entries:
                if not lyric_text:
                    cursor_y += 16
                    continue

                if role == "prev":
                    font  = font_nearby
                    fill  = (130, 133, 148, 100)
                    bar   = False
                elif role == "current":
                    font  = font_current
                    fill  = (*s_color[:3], 255)
                    bar   = True
                elif role == "next1":
                    font  = font_nearby
                    fill  = (200, 203, 216, 170)
                    bar   = False
                else:  # next2
                    font  = font_far
                    fill  = (155, 158, 172, 110)
                    bar   = False

                # 当前行左侧小指示条
                if bar:
                    draw.rounded_rectangle(
                        [ix-15, cursor_y, ix-7, cursor_y+font.size],
                        radius=3, fill=s_color)

                # 使用富文本渲染（高亮词会变红）
                h = draw_rich_multiline(draw, lyric_text, ix, cursor_y,
                                        font, fill, max_w, line_gap=8)
                gap = 18 if role == "current" else 10
                cursor_y += h + gap

        else:
            # 片头/片尾无演唱段落时，显示占位提示
            draw.rounded_rectangle([c1x1+3,c1y1+3,c1x1+13,c1y2-3],
                radius=5, fill=(80,84,100,200))
            draw.text((c1x1+26, c1y1+20), "🎵  明天会更好", fill=(160,163,178,200), font=font_name)
            draw.text((c1x1+26, c1y1+20+font_name.size+12), "寿诞献礼", fill=(110,114,130,160), font=font_label)

        # ══════════════════════════════════════
        # 底部卡片：下一位（压缩版，仅首句前几字）
        # ══════════════════════════════════════
        c2x1 = PAD
        c2y1 = video_y + video_h + PAD
        c2x2 = canvas_w - PAD
        c2y2 = canvas_h - PAD

        draw.rounded_rectangle([c2x1,c2y1,c2x2,c2y2],
            radius=20, fill=(20,25,40,220), outline=(255,255,255,50), width=2)

        if next_seg:
            diff = next_seg["start_sec"] - t
            # 齐唱接齐唱不显示
            skip = (curr_idx is not None
                    and segments[curr_idx]["name"] == "齐唱"
                    and next_seg["name"] == "齐唱")

            if not skip:
                n_name   = next_seg["name"]
                n_color  = color_map[gender_map.get(n_name, "default")]
                ix2 = c2x1 + 20

                # 准备接麦标签 + 姓名 + 倒计时（一行）
                row_y = c2y1 + 16
                draw.text((ix2, row_y), "⏱️ 准备接麦: ", fill=(140,143,158,255), font=font_sub)
                sw = draw.textlength("⏱️ 准备接麦: ", font=font_sub)
                draw.text((ix2+sw, row_y-4), n_name, fill=n_color, font=font_next)
                nw = draw.textlength(n_name, font=font_next)

                if diff <= 5.0:
                    secs_left = max(1, math.ceil(diff))
                    tip = f"({secs_left}秒后唱)"
                    tip_color = (251, 191, 36, 255)
                else:
                    m = int(next_seg["start_sec"] // 60)
                    s = int(next_seg["start_sec"] % 60)
                    tip = f"({m:02d}:{s:02d}唱)"
                    tip_color = (155, 158, 172, 255)

                draw.text((ix2+sw+nw+10, row_y+2), tip, fill=tip_color, font=font_hint)

                # 首句前8个字
                hint_y = row_y + font_next.size + 12
                lyric_preview = next_seg["lyric"][:8] + "..." if next_seg["lyric"] else "(纯音乐)"
                draw.text((ix2, hint_y), f"首句: {lyric_preview}", fill=(185,188,200,200), font=font_hint)

        # ── 转换回 OpenCV 写入 ──
        frame_out = cv2.cvtColor(np.array(canvas.convert("RGB")), cv2.COLOR_RGB2BGR)
        out.write(frame_out)

        frame_idx += 1
        if frame_idx % 300 == 0 or frame_idx == total_frames:
            pct = (frame_idx / total_frames) * 100
            print(f"进度: {pct:.1f}% ({frame_idx}/{total_frames})", flush=True)

    cap.release()
    out.release()
    print("渲染完成！正在合并音轨...")

    # ── 合并音画 ──
    os.system(f'ffmpeg -y -i "{temp_video_path}" -i "{audio_path}" '
              f'-c:v libx264 -c:a aac -strict -2 "{final_output_path}"')

    # ── 清理临时文件 ──
    for f in [temp_video_path, audio_path]:
        if os.path.exists(f):
            os.remove(f)

    print(f"✨ 大功告成！最终视频: {final_output_path}")


if __name__ == "__main__":
    main()
