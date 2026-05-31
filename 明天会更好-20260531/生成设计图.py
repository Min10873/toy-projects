# -*- coding: utf-8 -*-
from PIL import Image, ImageDraw, ImageFont

def main():
    base_image_path = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/视频帧_0012.jpg"
    output_image_path = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/设计效果图.jpg"
    font_path = "/System/Library/Fonts/STHeiti Medium.ttc"

    # 加载底图
    try:
        img = Image.open(base_image_path).convert("RGBA")
    except Exception as e:
        print(f"Error loading image: {e}")
        return

    # 创建半透明画布层
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # 字体设置
    try:
        # 大小设为14，适配576x434的分辨率
        font_main = ImageFont.truetype(font_path, 15)
        font_sub = ImageFont.truetype(font_path, 13)
    except Exception as e:
        print(f"Error loading font: {e}")
        font_main = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    # 1. 正在演唱标签 (左上角)
    # 尺寸和位置
    card1_x1, card1_y1 = 20, 20
    card1_x2, card1_y2 = 220, 60
    # 绘制带透明度的卡片底色 (深色毛玻璃感)
    draw.rounded_rectangle([card1_x1, card1_y1, card1_x2, card1_y2], radius=12, fill=(15, 23, 42, 210), outline=(255, 255, 255, 80), width=1)
    # 绘制高亮前缀指示条
    draw.rounded_rectangle([card1_x1+2, card1_y1+2, card1_x1+8, card1_y2-2], radius=3, fill=(244, 63, 94, 255)) # 活力红
    # 绘制文字
    draw.text((card1_x1 + 18, card1_y1 + 10), "🎤 正在演唱: ", fill=(244, 244, 245, 255), font=font_sub)
    draw.text((card1_x1 + 110, card1_y1 + 8), "朱文峰", fill=(251, 113, 133, 255), font=font_main) # 亮粉红字

    # 2. 下一位预告标签 (右上角)
    card2_x1, card2_y1 = img.width - 320, 20
    card2_x2, card2_y2 = img.width - 20, 60
    # 绘制带透明度的卡片底色 (淡色毛玻璃感)
    draw.rounded_rectangle([card2_x1, card2_y1, card2_x2, card2_y2], radius=12, fill=(15, 23, 42, 160), outline=(255, 255, 255, 50), width=1)
    # 绘制文字
    draw.text((card2_x1 + 12, card2_y1 + 11), "⏱️ 下一位: ", fill=(161, 161, 170, 255), font=font_sub)
    draw.text((card2_x1 + 88, card2_y1 + 9), "王一茜 (3秒后: 让昨日脸上...)", fill=(56, 189, 248, 255), font=font_main) # 亮天蓝字并带倒计时和首字提示

    # 合并图层
    combined = Image.alpha_composite(img, overlay).convert("RGB")
    combined.save(output_image_path, "JPEG", quality=95)
    print(f"Design mockup successfully generated at: {output_image_path}")

if __name__ == "__main__":
    main()
