"""把五人代码归属CSV渲染为可放入报告的高清表格快照，并冻结CSV副本。"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "团队分工" / "07_代码归属清单.csv"
OUT_DIR = ROOT / "团队分工" / "快照"
PNG_PATH = OUT_DIR / "代码归属清单_快照.png"
FONT_DIR = Path("C:/Windows/Fonts")

MEMBER_COLORS = {
    "成员一": ("#e7f6f3", "#007c70"),
    "成员二": ("#f0eafd", "#6434b5"),
    "成员三": ("#e9f1ff", "#1f5fc4"),
    "成员四": ("#fff2dd", "#a75b00"),
    "成员五": ("#edf0f4", "#3f4b5f"),
}


def _version() -> str:
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, encoding="utf-8").strip()
        subject = subprocess.check_output(["git", "log", "-1", "--pretty=%s"], cwd=ROOT, encoding="utf-8", errors="replace").strip()
        return f"{commit} {subject}"
    except (OSError, subprocess.CalledProcessError):
        return "未从Git读取版本"


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines = []
    current = ""
    for char in str(text):
        candidate = current + char
        if current and draw.textlength(candidate, font=font) > width:
            lines.append(current)
            current = char
        else:
            current = candidate
    lines.append(current or " ")
    return lines


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = CSV_PATH.read_bytes()
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    width = 1660
    margin = 48
    title_height = 104
    columns = [
        ("成员", 92),
        ("角色", 224),
        ("主责路径", 488),
        ("职责说明", 610),
        ("主要协作人", 150),
    ]
    header_height = 48
    line_height = 23
    cell_padding_x = 10
    cell_padding_y = 9
    regular = ImageFont.truetype(str(FONT_DIR / "msyh.ttc"), 15)
    bold = ImageFont.truetype(str(FONT_DIR / "msyhbd.ttc"), 15)
    title_font = ImageFont.truetype(str(FONT_DIR / "msyhbd.ttc"), 30)
    subtitle_font = ImageFont.truetype(str(FONT_DIR / "msyh.ttc"), 14)
    header_font = ImageFont.truetype(str(FONT_DIR / "msyhbd.ttc"), 15)
    measure = ImageDraw.Draw(Image.new("RGB", (10, 10), "white"))

    prepared = []
    for row in rows:
        cells = []
        max_lines = 1
        for column, column_width in columns:
            lines = _wrap(measure, row[column], regular, column_width - 2 * cell_padding_x)
            cells.append(lines)
            max_lines = max(max_lines, len(lines))
        row_height = max(38, max_lines * line_height + 2 * cell_padding_y)
        prepared.append((row, cells, row_height))
    table_height = header_height + sum(item[2] for item in prepared)
    height = title_height + table_height + 58
    image = Image.new("RGB", (width, height), "#f2f3f5")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, title_height), fill="#22252e")
    draw.rectangle((0, 0, 6, title_height), fill="#009688")
    draw.text((margin, 22), "五人分工 · 代码归属清单快照", font=title_font, fill="white")
    version = _version()
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    subtitle = f"共 {len(rows)} 条归属记录  ·  {generated}  ·  {version}"
    subtitle_width = draw.textlength(subtitle, font=subtitle_font)
    draw.text((width - margin - subtitle_width, 65), subtitle, font=subtitle_font, fill="#bac3d0")

    table_x = margin
    table_y = title_height + 20
    table_width = sum(item[1] for item in columns)
    draw.rectangle((table_x, table_y, table_x + table_width, table_y + header_height), fill="#303542")
    x = table_x
    for column, column_width in columns:
        draw.text((x + cell_padding_x, table_y + 13), column, font=header_font, fill="#ffffff")
        x += column_width
        if x < table_x + table_width:
            draw.line((x, table_y, x, table_y + table_height), fill="#d9dde4", width=1)

    y = table_y + header_height
    previous_member = None
    for index, (row, cells, row_height) in enumerate(prepared):
        member = row["成员"]
        base = "#ffffff" if index % 2 == 0 else "#f8fafc"
        draw.rectangle((table_x, y, table_x + table_width, y + row_height), fill=base)
        bg, fg = MEMBER_COLORS.get(member, (base, "#333333"))
        x = table_x
        for column_index, ((column, column_width), lines) in enumerate(zip(columns, cells)):
            if column_index == 0:
                draw.rectangle((x, y, x + column_width, y + row_height), fill=bg)
                font = bold
                color = fg
            else:
                font = regular
                color = "#333b48" if column_index != 2 else "#1f4f8a"
            for line_index, line in enumerate(lines):
                draw.text(
                    (x + cell_padding_x, y + cell_padding_y + line_index * line_height),
                    line,
                    font=font,
                    fill=color,
                )
            x += column_width
        y += row_height
        draw.line((table_x, y, table_x + table_width, y), fill="#d9dde4", width=1)
        if member != previous_member and index > 0:
            draw.line((table_x, y - 1, table_x + 5, y - 1), fill=MEMBER_COLORS[member][1], width=3)
        previous_member = member

    draw.rectangle((table_x, table_y, table_x + table_width, y), outline="#cbd1d9", width=1)
    footer = "来源：团队分工/07_代码归属清单.csv  ·  快照仅记录当前版本分工，成员修改代码后请同步更新CSV并重新生成"
    draw.text((margin, height - 34), footer, font=subtitle_font, fill="#687384")
    image.save(PNG_PATH, optimize=True)
    frozen_csv = OUT_DIR / f"代码归属清单_{version.split()[0]}.csv"
    shutil.copyfile(CSV_PATH, frozen_csv)
    print(f"saved: {PNG_PATH} size={image.size}")
    print(f"saved: {frozen_csv}")


if __name__ == "__main__":
    main()
