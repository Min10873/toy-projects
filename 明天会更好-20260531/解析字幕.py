# -*- coding: utf-8 -*-
import json
import re
import os

def parse_time(time_str):
    if not time_str:
        return None
    time_str = str(time_str).strip()
    # 匹配：数字 + (各种单引号或冒号) + 数字
    match = re.search(r'(\d+)[‘\'’"”:：](\d+)', time_str)
    if match:
        mins = int(match.group(1))
        secs_str = match.group(2)
        # 处理类似 0'014 这种三位秒数（通常是多打了一个0）
        if len(secs_str) == 3 and secs_str.startswith('0'):
            secs = int(secs_str[1:])
        else:
            secs = int(secs_str)
        return f"{mins:02d}:{secs:02d}"
    return None

def parse_lyric(lyric_val):
    if not lyric_val:
        return ""
    if isinstance(lyric_val, list):
        # 处理富文本格式
        text_segments = []
        for item in lyric_val:
            if isinstance(item, dict) and "text" in item:
                text_segments.append(item["text"])
        return "".join(text_segments).strip()
    return str(lyric_val).strip()

def main():
    json_path = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/sheet_data.json"
    output_path = "/Users/wumin/Documents/Min/toy-projects/明天会更好-20260531/字幕.md"

    if not os.path.exists(json_path):
        print(f"错误: 找不到文件 {json_path}")
        return

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    values = data.get("data", {}).get("valueRange", {}).get("values", [])
    
    # 二代人名映射表
    names_map = {
        "1": "何俊",
        "2": "张艳",
        "3": "何继业",
        "4": "杨榕",
        "5": "吴岷",
        "6": "王一茜",
        "7": "朱文峰",
        "8": "吴佳臻",
        "9": "吴佳雯",
        "齐唱": "齐唱"
    }

    # 解析结果
    lines = []
    
    # 跳过前两行（说明和表头）
    for row in values[2:]:
        if not row:
            continue
        
        # 补全行长度
        while len(row) < 3:
            row.append(None)
            
        raw_time = row[0]
        raw_lyric = row[1]
        raw_id = row[2]
        
        # 如果时间、歌词、分工全部为空，则跳过
        if not raw_time and not raw_lyric and not raw_id:
            continue
            
        time_formatted = parse_time(raw_time)
        lyric_clean = parse_lyric(raw_lyric)
        
        # 获取人名
        person_name = ""
        if raw_id is not None:
            id_str = str(raw_id).strip()
            person_name = names_map.get(id_str, id_str)
            
        # 如果只有歌词但没有时间或人名（例如最后一行的段落）
        # 我们仍旧保留，只是时间和人名可能为空
        lines.append({
            "raw_time": raw_time,
            "time": time_formatted,
            "lyric": lyric_clean,
            "name": person_name
        })

    # 生成 字幕.md 的内容
    md_content = []
    md_content.append("# 《明天会更好》排练字幕与分工\n")
    md_content.append("## 简易排练字幕对照 (时间 - 人名)\n")
    
    # 1. 输出纯净版 时间-人名 列表
    for item in lines:
        if item["time"] and item["name"]:
            md_content.append(f"- **{item['time']}**：{item['name']}")
            
    md_content.append("\n---\n")
    md_content.append("## 完整歌词与分工明细表\n")
    md_content.append("| 标准时间 | 飞书原始时间 | 演唱人员 | 歌词内容 |")
    md_content.append("| :--- | :--- | :--- | :--- |")
    
    for item in lines:
        t_fmt = item["time"] if item["time"] else "-"
        t_raw = item["raw_time"] if item["raw_time"] else "-"
        name = item["name"] if item["name"] else "-"
        lyric = item["lyric"] if item["lyric"] else "-"
        md_content.append(f"| {t_fmt} | {t_raw} | **{name}** | {lyric} |")

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(md_content))

    print(f"成功生成字幕文件: {output_path}")

if __name__ == "__main__":
    main()
