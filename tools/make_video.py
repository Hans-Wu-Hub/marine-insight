"""把界面截图合成演示视频。"""

from __future__ import annotations

from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
VIDEO_DIR = ROOT / ".video"
OUT_DIR = ROOT / "deliverables"
OUTPUT = OUT_DIR / "船擎智检_项目演示视频.mp4"

CAPTIONS = [
    "智能诊断：自然语言提问，返回原因排序与处置建议",
    "故障知识库：搜索、分类筛选与知识详情",
    "知识图谱：查看故障原因、维修步骤与安全注意事项",
    "设备监测：实时工况、趋势图与告警事件",
    "诊断报告：报告创建、预览与导出",
    "数据与知识源：文档、案例与传感器接入状态",
    "系统设置：模型、检索引擎与传感器配置",
]


def _font(size: int):
    candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _make_cover(width: int, height: int) -> Image.Image:
    image = Image.new("RGB", (width, height), (7, 24, 38))
    draw = ImageDraw.Draw(image)
    title_font = _font(78)
    sub_font = _font(34)
    draw.text((80, 210), "船擎智检", font=title_font, fill=(255, 255, 255))
    draw.text((84, 330), "船舶装备故障诊断智能问答系统", font=sub_font, fill=(200, 220, 235))
    return image


def _make_results(width: int, height: int) -> Image.Image:
    image = Image.new("RGB", (width, height), (250, 250, 250))
    draw = ImageDraw.Draw(image)
    title_font = _font(48)
    body_font = _font(30)
    draw.text((80, 80), "系统测试结果", font=title_font, fill=(16, 34, 54))
    rows = [
        "精确匹配 Top-1：97.0%",
        "MRR：98.3%",
        "NDCG@1：96.7%",
        "非领域拒绝率：100%",
        "实体数 693，关系数 1695",
    ]
    for index, text in enumerate(rows):
        draw.text((80, 200 + index * 72), text, font=body_font, fill=(66, 87, 107))
    return image


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    frames = [_make_cover(1280, 720)]
    app_images = sorted(VIDEO_DIR.glob("app-*.png"))
    for index, path in enumerate(app_images):
        image = Image.open(path).convert("RGB")
        overlay = Image.new("RGB", (1280, 90), (7, 24, 38))
        draw = ImageDraw.Draw(overlay)
        draw.text((40, 26), CAPTIONS[index], font=_font(30), fill=(255, 255, 255))
        image.paste(overlay, (0, 630))
        frames.append(image)
    frames.append(_make_results(1280, 720))

    with imageio.get_writer(OUTPUT, fps=24, codec="libx264", quality=7) as writer:
        for frame in frames:
            array = np.array(frame)
            for _ in range(72):
                writer.append_data(array)
    print(f"video: {OUTPUT}")
    print(f"duration_s: {len(frames) * 3}")


if __name__ == "__main__":
    main()
