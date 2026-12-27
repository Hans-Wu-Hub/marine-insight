"""生成成员一（项目负责人、Java RAG架构）的AI合成配音讲解视频。

使用Windows已安装的Microsoft Huihui中文合成语音，离线生成配音；
使用Pillow绘制讲解幻灯片，用imageio-ffmpeg编码MP4。
"""

from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "deliverables" / "成员一_负责人分工与Java_RAG架构_AI讲解.mp4"
SCRIPT_OUT = ROOT / "deliverables" / "成员一_AI讲解口播稿.md"
WORK = Path(tempfile.gettempdir()) / "marine-member1-ai-video"
FONT_DIR = Path("C:/Windows/Fonts")
W, H = 1920, 1080
TEAL = "#009688"
DARK = "#202631"
INK = "#16202e"
MUTED = "#637083"
BG = "#f1f5f7"
CARD = "#ffffff"
ORANGE = "#e89116"
BLUE = "#2878c8"
PURPLE = "#7650c8"

SCENES = [
    {
        "key": "cover",
        "title": "成员一｜项目负责人 & Java RAG架构",
        "text": "大家好，这里是船擎智检五人分工AI讲解。本期介绍成员一，也就是项目负责人、Java RAG与后端架构负责人。他将带头完成整体方案、接口协调、三路检索、本地生成和后端语言重写，保证前端和原有功能不变。",
    },
    {
        "key": "role",
        "title": "01 角色定位：技术负责人",
        "text": "成员一首先是项目负责人。他要确定总体技术路线，统一知识字段和接口JSON，安排联调节点，并及时处理跨模块阻塞。作为技术负责人，他不仅写自己的模块，还要确认成员二的数据与图谱、成员三的前端、成员四的测试和成员五的部署能够组成完整系统。",
    },
    {
        "key": "modules",
        "title": "02 负责的Java后端模块",
        "text": "在本次重写中，成员一负责Spring Boot入口和全部REST接口。核心类包括ApiController、QaService、RetrieverService、KeywordRetriever、OnnxEmbeddingService和LocalLlamaService。原前端仍由现有的HTML、CSS和JavaScript实现，只把数据来源切换到Java接口。",
    },
    {
        "key": "fusion",
        "title": "03 三路检索如何融合",
        "text": "每次提问只检索一次，同时计算三路分数。第一路是关键词规则分；第二路用ONNX Runtime Java运行bge模型，计算语义余弦相似度；第三路由成员二的本体提供现象、部件、原因和步骤结构分。融合公式是语义分加零点零二五乘关键词分，再加零点零八乘图谱分，最后保留前十名证据。",
    },
    {
        "key": "generation",
        "title": "04 本地模型如何可靠作答",
        "text": "只有排名第一且通过阈值的知识会进入本地Qwen模型。Java通过llama.cpp绑定加载零点四九B的GGUF量化权重，按系统提示和知识上下文生成一句简短结论。原因、步骤、注意事项和来源编号由Java从知识库回填，因此模型不能脱离证据自由编造。",
    },
    {
        "key": "team",
        "title": "05 作为负责人如何协作",
        "text": "成员一负责把大家的成果接起来。对成员二，约定本体节点、结构分和遥测接口；对成员三，保持原API字段和页面行为；对成员四，提供可测试的本地问答链路，并共同分析失败题；对成员五，提供模型清单、构建参数和健康检查接口，最后由负责人确认版本冻结。",
    },
    {
        "key": "acceptance",
        "title": "06 Java后端功能验收",
        "text": "Java重写后，内部回归七十四题的召回率百分之百，自动口径解答准确率百分之九十七点三，Top1百分之九十七点一。HTTP平均响应约五百三十二毫秒，最大约一点四五秒。启动约六秒，工作集约九百二十一兆。注意，这些是内部自动结果，专家盲评仍待真实专家完成。",
    },
    {
        "key": "boundary",
        "title": "07 分工边界与交付责任",
        "text": "成员一确认Java运行时不导入Python，也不调用Python服务。Python只用于模型下载、ONNX导出、旧版对照和HTTP评测客户端。两条边界失败题继续保留，专家评分不得预填。最终交付包括Java源码、JUnit测试、可执行JAR、接口文档和分工材料。",
    },
    {
        "key": "closing",
        "title": "成员一分工总结",
        "text": "总结成员一的职责：统筹项目和接口，负责Java问答编排、三路检索、本地模型与证据回填，协调四位成员完成联调，对回答准确性、可追溯性和响应性能负责。本期讲解结束，谢谢观看。",
    },
]


def font(size: int, bold: bool = False, mono: bool = False):
    if mono:
        return ImageFont.truetype(str(FONT_DIR / "consola.ttf"), size)
    return ImageFont.truetype(str(FONT_DIR / ("msyhbd.ttc" if bold else "msyh.ttc")), size)


def rounded(draw, box, fill=CARD, outline="#d9e1e8", radius=24, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def wrap(draw, text: str, fnt, width: int) -> list[str]:
    lines, current = [], ""
    for char in text:
        if char == "\n":
            lines.append(current); current = ""; continue
        candidate = current + char
        if current and draw.textlength(candidate, font=fnt) > width:
            lines.append(current); current = char
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_lines(draw, lines, x, y, fnt, fill=INK, line_height=52, bullet=False):
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += line_height
    return y


def base_slide(section: str, index: int, dark=False):
    image = Image.new("RGB", (W, H), "#142330" if dark else BG)
    draw = ImageDraw.Draw(image)
    if dark:
        draw.ellipse((1330, -320, 2170, 520), fill="#183846")
        draw.ellipse((-380, 720, 480, 1580), fill="#18343f")
        draw.rectangle((0, 0, 16, H), fill=TEAL)
    else:
        draw.ellipse((1430, -260, 2170, 480), fill="#e3eef0")
        draw.ellipse((-300, 760, 360, 1420), fill="#e4ecef")
        draw.rectangle((0, 0, W, 78), fill=DARK)
        draw.rectangle((0, 0, 10, 78), fill=TEAL)
        draw.text((54, 19), "船擎智检 ｜ 五人分工 AI讲解", font=font(28, True), fill="white")
        meta = f"成员一 · 项目负责人 / Java RAG架构   {index:02d}/09"
        meta_w = draw.textlength(meta, font=font(23))
        draw.text((W - meta_w - 54, 24), meta, font=font(23), fill="#b7c2ce")
        draw.line((72, 1035, W - 72, 1035), fill="#d4dde4", width=2)
        draw.text((72, 1048), "Java后端重写版 · 内部资料", font=font(20), fill="#7c8998")
    return image, draw


def slide_title(draw, title, subtitle="", dark=False):
    draw.text((92, 125), title, font=font(58, True), fill="white" if dark else INK)
    if subtitle:
        draw.text((96, 207), subtitle, font=font(27), fill="#b7c8d2" if dark else MUTED)
    draw.rounded_rectangle((96, 252, 210, 260), radius=4, fill=TEAL)


def cover():
    image, draw = base_slide("cover", 1, dark=True)
    draw.text((128, 230), "MEMBERSHIP BRIEF · 01", font=font(27, True, mono=True), fill="#66d8cb")
    draw.text((122, 312), "成员一", font=font(112, True), fill="white")
    draw.text((126, 466), "项目负责人 · Java RAG与后端架构", font=font(52, True), fill="#d8e5ea")
    draw.text((130, 590), "船擎智检｜五人分工 AI讲解", font=font(36), fill="#8edbd2")
    draw.rounded_rectangle((130, 700, 1680, 842), radius=22, fill="#203847", outline="#35606d", width=2)
    draw.text((170, 742), "职责关键词：统筹架构  ｜  三路检索  ｜  本地Qwen  ｜  证据回填  ｜  团队协调", font=font(34), fill="white")
    draw.text((132, 930), "AI合成配音：Microsoft Huihui  ｜  Java 17 + Spring Boot", font=font(25), fill="#9cb0bd")
    return image


def role():
    image, draw = base_slide("role", 2)
    slide_title(draw, "01  角色定位：项目负责人与技术统筹", "从技术路线、接口契约到跨模块联调，对系统能否整体运行负责。")
    cards = [
        ("定方案", "确定Java后端技术路线，保留原前端", TEAL),
        ("定接口", "统一 /api/query、图谱、遥测与设置JSON", BLUE),
        ("定节奏", "安排联调节点，处理阻塞和接口变更", ORANGE),
        ("定标准", "以JUnit、三路证据和内部回归验收", PURPLE),
    ]
    for i, (head, body, color) in enumerate(cards):
        x = 96 + (i % 2) * 880; y = 320 + (i // 2) * 288
        rounded(draw, (x, y, x + 822, y + 240), radius=26)
        draw.rounded_rectangle((x + 32, y + 34, x + 104, y + 106), radius=18, fill=color)
        draw.text((x + 46, y + 48), f"0{i+1}", font=font(30, True, mono=True), fill="white")
        draw.text((x + 132, y + 34), head, font=font(42, True), fill=INK)
        body_lines = wrap(draw, body, font(30), 660)
        draw_lines(draw, body_lines, x + 132, y + 108, font(30), MUTED, 46)
    return image


def modules():
    image, draw = base_slide("modules", 3)
    slide_title(draw, "02  成员一主责的 Java RAG 模块", "不调用Python后端；Spring Boot直接组织模型推理与证据返回。")
    rows = [
        ("Spring Web", "MarineInsightApplication · ApiController · StaticController", "原路径REST / 原前端托管", TEAL),
        ("RAG编排", "QaService", "检索→生成→结构化回填→耗时", BLUE),
        ("三路检索", "RetrieverService · KeywordRetriever", "语义 + 关键词 + 图谱结构", ORANGE),
        ("Java推理", "OnnxEmbeddingService · LocalLlamaService · BertTokenizer", "bge ONNX / Qwen GGUF", PURPLE),
        ("基础配置", "SettingsService · AppPaths · WebConfig", "路径、配置、CORS与并发", "#3d8f78"),
    ]
    y = 316
    for name, classes, note, color in rows:
        rounded(draw, (96, y, 1824, y + 112), radius=18)
        draw.rounded_rectangle((116, y + 18, 330, y + 94), radius=14, fill=color)
        draw.text((154, y + 37), name, font=font(31, True), fill="white")
        draw.text((374, y + 24), classes, font=font(29, True, mono=True), fill=INK)
        draw.text((378, y + 68), note, font=font(24), fill=MUTED)
        y += 132
    return image


def fusion():
    image, draw = base_slide("fusion", 4)
    slide_title(draw, "03  三路检索：一次编码，融合排名", "关键词解释性 + bge语义泛化 + 故障图谱结构约束。")
    cards = [
        ("语义向量", "semantic", "ONNX Runtime Java\nbge-small-zh-v1.5\nCLS池化 + L2归一", BLUE),
        ("关键词", "keyword", "领域同义词与组合信号\n如滑油+温度、舵机+压力\n规则可解释", ORANGE),
        ("图谱结构", "graph", "现象、设备、部件、原因\n步骤名称匹配\nOntologyService评分", PURPLE),
    ]
    for i, (name, key, body, color) in enumerate(cards):
        x = 96 + i * 372
        rounded(draw, (x, 324, x + 340, 680), radius=24)
        draw.ellipse((x + 28, 350, x + 84, 406), fill=color)
        draw.text((x + 104, 350), name, font=font(34, True), fill=INK)
        draw_lines(draw, body.split("\n"), x + 30, 454, font(26), MUTED, 48)
    rounded(draw, (96, 742, 1190, 880), fill="#182c3b", outline="#182c3b")
    draw.text((130, 772), "fused = semantic + 0.025 × keyword + 0.08 × graph", font=font(34, True, mono=True), fill="#80ddd2")
    draw.text((130, 828), "一次检索返回 Top-10 与三个原始分项", font=font(29), fill="white")
    docs = ROOT / "docs" / "code_retrieval_fusion.png"
    if docs.exists():
        shot = Image.open(docs).convert("RGB")
        crop = shot.crop((0, 0, shot.width, min(shot.height, 890)))
        crop.thumbnail((650, 590))
        image.paste(crop, (1230, 320))
        draw.rectangle((1228, 318, 1230 + crop.width, 320 + crop.height), outline="#b8c5ce", width=2)
    return image


def generation():
    image, draw = base_slide("generation", 5)
    slide_title(draw, "04  本地模型生成：结论有依据，字段可追溯", "模型只写一句结论；原因、步骤、来源由Java从知识库回填。")
    steps = [
        ("1", "取命中知识", "仅Top-1且通过阈值"),
        ("2", "约束提示", "只允许使用给定知识"),
        ("3", "本地Qwen GGUF", "Qwen2.5-0.5B-Instruct Q4_K_M"),
        ("4", "证据回填", "原因3项 / 步骤4条 / 来源编号"),
    ]
    y = 325
    for num, head, body in steps:
        rounded(draw, (96, y, 900, y + 142), radius=20)
        draw.ellipse((124, y + 37, 192, y + 105), fill=TEAL if num != "3" else PURPLE)
        draw.text((147, y + 50), num, font=font(31, True, mono=True), fill="white")
        draw.text((222, y + 29), head, font=font(35, True), fill=INK)
        draw.text((224, y + 80), body, font=font(27), fill=MUTED)
        y += 164
    shot_path = ROOT / "docs" / "code_local_llm.png"
    if shot_path.exists():
        shot = Image.open(shot_path).convert("RGB")
        crop = shot.crop((0, 0, shot.width, min(shot.height, 980)))
        crop.thumbnail((820, 680))
        image.paste(crop, (1010, 320))
        draw.rectangle((1008, 318, 1010 + crop.width, 320 + crop.height), outline="#b8c5ce", width=2)
    return image


def team():
    image, draw = base_slide("team", 6)
    slide_title(draw, "05  负责人视角：把四位成员的接口接起来", "成员一负责接口裁决与整体集成，不替其他成员重写主责模块。")
    rounded(draw, (700, 420, 1220, 668), fill=DARK, outline=DARK, radius=32)
    draw.text((944, 464), "成员一", font=font(48, True), fill="white")
    draw.text((948, 532), "Java RAG / API", font=font(30, True, mono=True), fill="#70ddd0")
    draw.text((948, 590), "接口契约与集成", font=font(28), fill="#c1ccd6")
    parts = [
        (92, 318, "成员二｜图谱与数据", "提供OntologyService结构分\nSensorService实时工况", PURPLE),
        (1270, 318, "成员三｜前端与交互", "保持原HTML/CSS/JS\n按原JSON展示、历史与导出", BLUE),
        (92, 720, "成员四｜测试与质量", "JUnit集成测试\n74题HTTP回归与失败分析", "#d45a4a"),
        (1270, 720, "成员五｜部署与交付", "Maven/JAR、JRE17、Docker\n模型清单、文档与分包", ORANGE),
    ]
    for x, y, head, body, color in parts:
        rounded(draw, (x, y, x + 550, y + 224), radius=24)
        rounded(draw, (x + 26, y + 28, x + 38, y + 192), radius=6, fill=color)
        draw.text((x + 62, y + 26), head, font=font(34, True), fill=INK)
        draw_lines(draw, body.split("\n"), x + 62, y + 92, font(27), MUTED, 48)
    draw.line((642, 530, 700, 530), fill=TEAL, width=6)
    draw.line((1220, 530, 1270, 530), fill=TEAL, width=6)
    draw.line((975, 668, 975, 720), fill=TEAL, width=6)
    return image


def acceptance():
    image, draw = base_slide("acceptance", 7)
    slide_title(draw, "06  Java后端功能验收：内部回归实测", "相同前端与知识数据，后端改为Java后重跑74题。")
    snap = ROOT / "团队分工" / "网站快照" / "02_主机故障诊断结果.png"
    if snap.exists():
        shot = Image.open(snap).convert("RGB")
        crop = shot.crop((0, 0, shot.width, min(shot.height, 1030)))
        crop.thumbnail((835, 700))
        image.paste(crop, (85, 285))
        draw.rectangle((83, 283, 85 + crop.width, 285 + crop.height), outline="#b8c5ce", width=2)
    metrics = [
        ("74", "内部回归题", TEAL), ("100%", "Recall@5", BLUE),
        ("97.3%", "自动解答口径", ORANGE), ("97.1%", "Top-1精确匹配", PURPLE),
        ("532 ms", "HTTP平均响应", TEAL), ("1.45 s", "最大响应", BLUE),
        ("≈6 s", "Java启动预热", ORANGE), ("≈921 MB", "工作集内存", PURPLE),
    ]
    for i, (value, label, color) in enumerate(metrics):
        x = 990 + (i % 2) * 405; y = 314 + (i // 2) * 163
        rounded(draw, (x, y, x + 372, y + 136), radius=20)
        draw.text((x + 28, y + 22), value, font=font(41, True, mono=False), fill=color)
        draw.text((x + 30, y + 84), label, font=font(25), fill=MUTED)
    draw.text((992, 986), "内部自动结果 · 非官方测试 · 专家盲评待完成", font=font(24, True), fill="#a15244")
    return image


def boundary():
    image, draw = base_slide("boundary", 8)
    slide_title(draw, "07  分工边界与交付责任", "负责人必须把“能运行、能复现、能说明”同时交付。")
    rounded(draw, (96, 322, 900, 880), radius=26)
    draw.text((134, 354), "成员一必须保证", font=font(40, True), fill=TEAL)
    must = ["Java运行时Python调用为0", "Qwen只依据命中知识生成", "三路证据可解释、可回归", "JUnit与74题结果可复现", "接口变化同步全组并冻结版本"]
    y = 444
    for item in must:
        draw.ellipse((138, y + 7, 162, y + 31), fill=TEAL)
        draw.text((184, y), item, font=font(31), fill=INK); y += 76
    rounded(draw, (982, 322, 1824, 880), radius=26)
    draw.text((1020, 354), "必须如实说明", font=font(40, True), fill="#b24b3d")
    facts = ["Python仅用于模型准备/旧版/HTTP测试", "两条边界失败题保留不删除", "专家盲评表保持空白待填写", "旧Python EXE/报告不算Java实测", "Q4量化自然语言句子可与PyTorch略异"]
    y = 444
    for item in facts:
        draw.ellipse((1024, y + 7, 1048, y + 31), fill="#d45a4a")
        draw.text((1070, y), item, font=font(30), fill=INK); y += 76
    return image


def closing():
    image, draw = base_slide("closing", 9, dark=True)
    draw.text((128, 160), "成员一｜分工总结", font=font(61, True), fill="white")
    draw.rounded_rectangle((130, 270, 250, 280), radius=5, fill="#5bdfd1")
    lines = [
        ("统筹", "总体架构、接口契约、联调节点与版本冻结"),
        ("主责", "Java RAG编排、三路检索、ONNX向量、llama.cpp本地生成"),
        ("结果", "答案有依据、字段可追溯、性能可测量、团队可协作"),
    ]
    y = 356
    for head, body in lines:
        draw.rounded_rectangle((130, y, 285, y + 68), radius=18, fill="#1e8f85")
        draw.text((174, y + 15), head, font=font(34, True), fill="white")
        draw.text((330, y + 12), body, font=font(37), fill="#e3edf2")
        y += 150
    draw.text((132, 876), "船擎智检 · 五人分工 AI讲解", font=font(34, True), fill="#75d9ce")
    draw.text((132, 936), "谢谢观看", font=font(28), fill="#a6b9c4")
    return image


RENDERERS = {
    "cover": cover, "role": role, "modules": modules, "fusion": fusion,
    "generation": generation, "team": team, "acceptance": acceptance,
    "boundary": boundary, "closing": closing,
}


def synthesize(text: str, output: Path, voice="Microsoft Huihui Desktop", rate=1):
    text_file = output.with_suffix(".txt")
    script_file = output.with_suffix(".ps1")
    text_file.write_text(text, encoding="utf-8-sig")
    script = f"""Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('{voice}')
$s.Rate = {rate}
$s.Volume = 100
$s.SetOutputToWaveFile('{str(output).replace("'", "''")}')
$text = [System.IO.File]::ReadAllText('{str(text_file).replace("'", "''")}', [System.Text.Encoding]::UTF8)
$s.Speak($text)
$s.Dispose()
"""
    script_file.write_text(script, encoding="utf-8-sig")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_file)], check=True)
    with wave.open(str(output), "rb") as wav:
        return wav.getnframes() / wav.getframerate()


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    manifest = WORK / "concat.txt"
    scene_paths, durations = [], []
    script_lines = ["# 成员一负责人分工与Java RAG架构 AI讲解口播稿", ""]
    for index, scene in enumerate(SCENES, 1):
        image = RENDERERS[scene["key"]]()
        png = WORK / f"scene-{index:02d}.png"
        image.save(png, optimize=True)
        wav = WORK / f"scene-{index:02d}.wav"
        duration = synthesize(scene["text"], wav)
        durations.append(duration)
        scene_mp4 = WORK / f"scene-{index:02d}.mp4"
        total = duration + 0.65
        subprocess.run([
            ffmpeg, "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-i", str(wav),
            "-vf", f"fade=t=in:st=0:d=0.35,fade=t=out:st={max(0, total-0.35):.3f}:d=0.35,format=yuv420p",
            "-af", "apad=pad_dur=0.65", "-t", f"{total:.3f}", "-r", "24", "-c:v", "libx264",
            "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k", "-ar", "22050",
            "-movflags", "+faststart", str(scene_mp4),
        ], check=True)
        scene_paths.append(scene_mp4)
        script_lines.extend([f"## {index:02d} {scene['title']}", "", scene["text"], ""])
        print(f"{index:02d} {scene['key']} voice={duration:.1f}s total={total:.1f}s", flush=True)
    manifest.write_text("".join(f"file '{p.as_posix()}'\n" for p in scene_paths), encoding="utf-8")
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(manifest),
                    "-c", "copy", "-movflags", "+faststart", str(OUT)], check=True)
    SCRIPT_OUT.write_text("\n".join(script_lines) + "\n", encoding="utf-8")
    total = sum(d + 0.65 for d in durations)
    print(f"video: {OUT}")
    print(f"duration: {total:.1f}s voice: Microsoft Huihui Desktop")
    print(f"script: {SCRIPT_OUT}")


if __name__ == "__main__":
    main()
