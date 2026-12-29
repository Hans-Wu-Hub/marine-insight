"""Generate the ppt-master-refined 17-slide presentation script DOCX/Markdown."""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_ppt_script_docx as base  # noqa: E402

DELIV = ROOT / "deliverables"
NOTES = DELIV / "船擎智检演示口播稿.md"
DOCX_PATH = DELIV / "船擎智检演示讲解文稿.docx"
MD_PATH = DELIV / "船擎智检演示讲解文稿.md"
PPTX_NAME = "船擎智检_项目简介_Java版.pptx"

TITLE = "船擎智检系统演示讲解文稿"
SUBTITLE = "后端开发技术课设答辩 · ppt-master 精修版 · 配套《船擎智检_项目简介_Java版.pptx》"

SLIDE_TITLES = [
    "封面：船擎智检",
    "需求与实现指标",
    "真实页面与交互：知识、图谱、历史、报告全部可用",
    "系统功能全景：七个页面贯通诊断、溯源与报告归档",
    "小组分工：五条职责线围绕同一套 Java 后端协作",
    "总体架构与模块职责",
    "Spring Boot：用注解把启动、路由和依赖注入串起来",
    "Neo4j：用图模型表达“现象—原因—步骤”的关联",
    "数据模型与存储设计",
    "API 设计与接口契约",
    "核心流程：一次问答请求的后端链路",
    "混合检索算法实现",
    "本地生成与受控输出",
    "工程化落地：并发保护、缓存、配置边界与降级链",
    "两层测试验证：5 项集成测试 + 74 题 HTTP 回归",
    "实测性能与离线部署",
    "总结、不足与下一步",
]

ACTIONS = [
    "停在第 1 页封面，站定后开口；先报项目名，再点明本次从 Java 后端角度汇报。",
    "翻到第 2 页；先指中间验收表，再指右侧三组大数字，最后停一秒在底部口径脚注。",
    "翻到第 3 页；沿四张真实页面截图和右侧 01–04 编号说明依次扫过，强调是实际运行截图。",
    "翻到第 4 页；先按上排 01–04 讲智能诊断、故障知识库、知识图谱、设备监测，再按下排 05–07 讲诊断报告、数据源管理、系统设置；最后指底部业务闭环，数据源管理说明为界面演示。",
    "翻到第 5 页；按 01–05 依次指吴忧、李浚加、邓荣祺、李睿峰、王晨屹，读清角色与主责内容，再指底部协作方式和分工依据。",
    "翻到第 6 页；按 01 接入层 → 02 应用编排层 → 03 领域与检索层 → 04 数据与基础设施层从上往下讲。",
    "翻到第 7 页；先指左侧真实注解代码，再按 01 启动配置、02 Spring MVC、03 IoC/DI、04 测试与 JSON 的顺序讲。",
    "翻到第 8 页；先指左侧四个知识块，再指右侧 Cypher：唯一约束、UNWIND + MERGE、批量写入与统计验证。",
    "翻到第 9 页；先指左侧深色字段面板，再指右侧 1,096 / 7,248、实体表和五类关系。",
    "翻到第 10 页；先指左侧接口分组表，再指右侧请求示例与响应字段契约，最后指底部错误处理。",
    "翻到第 11 页；先指左侧真实诊断结果截图，再按 01–06 六步指右侧流程。",
    "翻到第 12 页；按 01 关键词、02 语义、03 图谱三列讲，再指融合公式带、实测例与阈值条件。",
    "翻到第 13 页；先指左侧推理实现与证据边界两段，再指右侧真实系统设置页面和底部三个数字。",
    "翻到第 14 页；按表格六行依次讲：分层、生命周期、并发、缓存、配置、降级容错。",
    "翻到第 15 页；先指左侧两层测试设计，再指右侧柱状图与底部口径说明。",
    "翻到第 16 页；先指上方四个大数字，再按三列讲响应与生成、资源与交付、离线部署。",
    "翻到第 17 页；读已完成、如实边界、下一步三列，最后停在致谢。",
]

OVERVIEW_CORES = [
    "停留封面：项目定位、Java 后端设计与实现",
    "表格 + 三组数字：图谱、召回、解答、响应、资源、离线",
    "四张真实运行截图：知识库、电气图谱、历史导出、诊断报告",
    "七个页面功能地图：诊断、知识库、图谱、监测、报告、数据源、设置；说明本地状态与界面演示边界",
    "五人分工：吴忧后端与RAG、李浚加图谱数据、邓荣祺前端交互、李睿峰评测质量、王晨屹部署文档；统一接口与验收",
    "四层架构、17 个 Java 文件 / 8 个包、14 个 REST 接口",
    "Spring Boot 学习：启动配置、MVC 注解、构造器注入、Bean 生命周期、测试",
    "Neo4j 学习：六类标签五类关系、Java Driver、唯一约束、UNWIND/MERGE、降级",
    "JSONL 字段、只读索引、1,096 实体 / 7,248 关系、知识构成",
    "14 个接口分组、请求与响应契约、400 / 404、密钥掩码",
    "六步链路 + 真实诊断截图：校验、检索、阈值、生成、回填、响应",
    "三路信号、融合公式、实测 1.7489、命中条件与拒答",
    "Qwen 参数、采样、生命周期、并发缓存、证据边界、设置页面实拍",
    "工程化六行：分层、生命周期、并发、缓存、配置、降级容错",
    "5 项集成测试 + 74 题 HTTP 回归；四项结果与专家评测口径",
    "平均 532 ms、最大 1.45 s、启动 6 s、内存 921 MB、离线部署",
    "已完成、如实边界、下一步；停在致谢",
]

INTRO = (
    "这份文稿配合经 ppt-master 精修后的《船擎智检_项目简介_Java版.pptx》使用。新版 PPT 共 17 页，"
    "并入当前 Java 后端真实运行时的网站截图：封面主视觉、系统实景页、核心流程页和本地生成页都能看到实际页面。"
    "每页先放对应幻灯片，再给【放映与操作】和【口播】；PPT 演示者视图的备注区也同步写入了逐页口播。"
)


def parse_notes() -> list[tuple[str, str]]:
    raw = NOTES.read_text(encoding="utf-8")
    parts = re.split(r"\n---\n", raw)
    result = []
    for part in parts:
        lines = [line.strip() for line in part.strip().splitlines() if line.strip()]
        if not lines or not lines[0].startswith("#"):
            continue
        result.append((lines[0].lstrip("# ").strip(), " ".join(lines[1:]).strip()))
    if len(result) != 17:
        raise RuntimeError(f"expected 17 notes, got {len(result)}")
    return result


def build_data():
    notes = parse_notes()
    slides = []
    overview = []
    for i, ((_, speech), title, action, core) in enumerate(zip(notes, SLIDE_TITLES, ACTIONS, OVERVIEW_CORES), start=1):
        seconds = int(round(len(re.sub(r"\s", "", speech)) / 4.4 / 5.0) * 5)
        seconds = max(25, seconds)
        time = f"约 {seconds} 秒"
        item = {
            "num": i,
            "time": time,
            "title": title,
            "action": action,
            "speech": speech,
            "image": f"slide-{i:02d}.png",
        }
        if i == 11:
            item["note"] = (
                "可选现场演示：按附录一《90 秒网页演示精简版》，用滑油问题把刚才的六步链路实际走一遍；完成后回到第 12 页讲混合检索算法。只讲 PPT 就直接翻到第 12 页。"
            )
        slides.append(item)
        overview.append((f"P{i}", title, core, time))
    return slides, overview


SLIDES, OVERVIEW_ROWS = build_data()
TOTAL_SECONDS = sum(int(re.search(r"\d+", row[3]).group()) for row in OVERVIEW_ROWS)

USAGE_NOTE = (
    f"逐页完整口播合计约 {TOTAL_SECONDS // 60} 分 {TOTAL_SECONDS % 60} 秒；在第 11 页后插入 90 秒现场网页演示，约再加 1 分 30 秒。"
    "时间充裕时按本稿完整讲；时间被压缩时，优先保留每页的第一句结论和关键数字，把推理细节留给问答环节。"
)

USAGE_BULLETS = [
    "逐页配合：先放幻灯片，再念【口播】；【放映与操作】是该页的手上动作。",
    "只讲 PPT：按 P1 到 P17 顺序翻页；完整逐页口播较详细，可按时间删减例子和展开句，保留结论、关键数字和口径。",
    "可选现场演示：第 11 页讲完问答链路后切到浏览器，按附录一的 90 秒精简版操作，完成后回第 12 页继续。",
]

CUT_NOTE = (
    "时间不够时按这个顺序压缩：第 1 页只保留项目名与汇报角度；第 3 页只讲 2 个画面；第 4 页保留七个功能名称与业务闭环，接口脚注可略；"
    "第 5 页只报姓名、角色与一项代表成果；第 6 页只讲四层名称与 17 文件 / 8 包；第 9 页知识构成可留到问答；第 10 页只讲问答、配置、遥测三组；"
    "第 12 页保留公式与实测例；第 13、14 页只讲粗体要点；第 16 页只读四个大数字与离线结论。不要删：第 4 页七个功能与闭环、第 5 页五人分工、"
    "第 7 页 Spring Boot 注解与 DI、第 8 页 Neo4j 约束与 MERGE、第 11 页阈值与降级、第 15 页“内部自动回归、非专家盲评”、第 17 页待完成项。"
)

WEB_DEMO_TITLE = "附录一：第 11 页后可选——90 秒网页演示精简版"
WEB_DEMO_NOTE = (
    "适用场景：PPT 第 11 页讲完一次问答的六步链路后，用真实页面把它走一遍。提前打开 http://127.0.0.1:4173，"
    "确认右上角显示“诊断服务已连接”。完成第 4 步后切回 PPT 第 12 页继续讲混合检索算法；只看 PPT 时整份附录可跳过。"
)
WEB_DEMO = [
    {
        "time": "约 35 秒",
        "title": "智能诊断：滑油压力问题",
        "op": "在智能诊断页点第一张常见问题卡片“滑油压力异常”（自动发送“主机滑油压力持续偏低，伴随滑油温度升高，可能是什么原因？”），等待回答出现。",
        "speech": "我先点“滑油压力异常”。系统同时做关键词、语义向量和图谱三路检索，再由本地 Qwen 生成一句结论。看这条回答，顶部标明了混合检索、本地模型和响应时间；下面是原因排序、实时工况、处置步骤和参考来源 KB-00184。模型只写结论，其余都是后端从知识库回填的。",
        "screen": "回答顶部显示“关键词 + 语义 + 知识图谱融合检索 · 本地 Qwen2.5-0.5B · 响应 0.x s”；正文含可能原因排序、实时工况依据、判断依据、处置步骤、参考来源（KB-00184）。",
    },
    {
        "time": "约 20 秒",
        "title": "历史对话与答案导出",
        "op": "点工具栏“导出答案”，浏览器下载 Markdown；可打开文件翻到文末“检索证据”示意，不必逐条念。",
        "speech": "这轮对话已经自动保存在浏览器本地，最多保留最近 50 组；点“导出答案”会下载一份 Markdown，最后附上前十条检索证据和融合分，方便归档和复核。",
        "screen": "下载文件名为 船擎智检_诊断答案_YYYYMMDD_HHmm.md；文末“检索证据”列出前十条候选及融合分。",
    },
    {
        "time": "约 30 秒",
        "title": "知识图谱：主机、液压、电气",
        "op": "点左侧“知识图谱”；默认显示“主机系统 · 主机滑油压力持续偏低”，指顶部统计；下拉切到“舵机系统 · 舵机液压压力波动”，再切到“电气系统 · 发电机定子绕组绝缘降低”。",
        "speech": "再看知识图谱。这里是主机滑油，15 个节点、16 条关系；我切到舵机液压，再切到电气的发电机定子绕组绝缘降低。原因、维修步骤和注意事项都在右边，三类关键装备都能查。图谱结构分也参与刚才的排序。",
        "screen": "顶部统计 1,096 个实体 / 7,248 条关系；右侧“故障原因—解决方案”依次列出可能原因、对应维修步骤、注意事项。",
    },
    {
        "time": "约 5 秒",
        "title": "返回 PPT 第 12 页",
        "op": "切换回 PowerPoint，翻到第 12 页“混合检索算法实现”。",
        "speech": "演示先到这里，我们回到 PPT 第 12 页看混合检索算法。",
        "screen": "切回 PowerPoint 放映窗口，确认当前页为第 12 页。",
    },
]

PREFLIGHT_ROWS_PM = [
    (
        "PPT 放映检查",
        "打开 船擎智检_项目简介_Java版.pptx，确认共 17 页；在演示者视图中检查每页备注区已带口播。提前测试翻页器与 16:9 投影比例。",
        "投影比例异常时设为 16:9；不要临时修改幻灯片内容。",
    ),
    (
        "启动 Java 后端",
        "在 E:\\Project 运行 .\\start.ps1；或进入 java-backend 运行 java -jar target\\marine-insight-java.jar。日志应出现 Spring Boot、Local Qwen GGUF ready、ONNX bge ready。",
        "首次运行需准备约 742 MB 模型缓存；演示前提前启动，中途不要关闭进程。",
    ),
    (
        "确认页面已连接",
        "浏览器访问 http://127.0.0.1:4173，右上角应显示“诊断服务已连接”，不能是“离线模式 · 内置知识”。",
        "若显示离线模式，回答来自前端回退；重启 Java 后端并刷新后再演示。",
    ),
    (
        "预热与清场",
        "先问一个领域问题（例如“主机排气温度异常升高”），等回答返回，再点“新建对话”回到欢迎页。",
        "浏览器缩放 100%–110%，关闭系统通知和输入法弹窗；清理上一轮残留的历史对话与报告。",
    ),
    (
        "准备兜底素材",
        "提前录一遍完整演示；新版 PPT 第 1、3、11、13 页已嵌入真实页面截图，可直接用于兜底讲解。",
        "后端异常时切到录屏或截图，并如实说明“这是提前录制的 Java 后端实测画面”。",
    ),
    (
        "核对口径",
        "97.3%、97.1%、Recall@5 100% 都要带“内部自动回归”；645 条知识按 5 条人工核心、560 条通用船机、80 条电气规则构造说明；Java 运行时不调用 Python。",
        "不要把内部自动评分说成专家盲评，不要声称 645 条知识来自命题单位手册自动抽取。",
    ),
]

PREFLIGHT_NOTE = (
    "不要用双击 index.html 的方式演示。前端必须通过 4173 端口访问 Java 后端才能调用本地模型与三路检索；"
    "看到“离线模式 · 内置知识”时，先修复连接再演示。"
)

EMERGENCY_ROWS_PM = [
    (
        "页面显示“离线模式 · 内置知识”，或回答开头出现“离线浏览器模式已匹配到知识条目…”",
        "这是浏览器没连上 Java 后端、走了前端内置知识回退。先把话接住：“现在浏览器没有连上本地服务，这一页先不往下讲了。”切到提前录好的演示视频或 PPT 真实页面截图，同时让队友重启 Java 后端。回退回答不能当作 RAG 结果讲。",
    ),
    (
        "第一次回答比预期慢",
        "“刚开机时第一次生成会慢一点，模型进入状态后就稳定了；74 题实测平均 0.53 秒、最慢 1.45 秒。”演示前先问一题预热即可避免。",
    ),
    (
        "评委要求现场断网",
        "关闭 Wi-Fi 或外网即可，本机 127.0.0.1 的问答服务不受影响；再问一题，回答顶部仍应显示“本地 Qwen2.5-0.5B”。不要把回环地址一起断掉。",
    ),
    (
        "评委问“97.3% 是谁评的”",
        "“这是团队内部 74 道题的自动回归口径，统计条目命中、原因和步骤一致、来源正确且结论非空。它不是专家盲评，专家评测表判定栏留空，交给专家填写。”",
    ),
    (
        "评委问“645 条知识从哪来”",
        "“其中 5 条是人工整理的核心故障案例，560 条通用船机知识和 80 条电气知识是按统一模板规则构造的；真实手册自动抽取还没有完成，报告里已如实注明。”",
    ),
    (
        "评委问“后端真的是 Java 吗，还在用 Python 吗”",
        "“当前默认后端是 Java 17 加 Spring Boot，运行时不会导入或调用 Python。Python 只用于模型下载与 ONNX 导出、旧版对照和 HTTP 评测客户端。”",
    ),
    (
        "评委问“后端工作量体现在哪里”",
        "“主代码 17 个 Java 源文件、8 个包，覆盖 14 个 REST 接口、三路检索、ONNX 语义向量、llama.cpp 本地生成、图谱与遥测、配置与降级；另有 5 个 Spring Boot 集成测试和 74 题 HTTP 回归。”",
    ),
    (
        "评委临时让“再问一个别的设备”",
        "推荐顺序：①“发电机定子绕组绝缘电阻偏低是什么原因”（应命中 KB-200010）；②“转舵时舵机液压压力周期性波动”（应命中 KB-00306）；③“主机单缸排气温度高于其他缸35度”（应命中 KB-00217）。三题都在 74 题里且实测命中。",
    ),
    (
        "评委追问“有没有答错的题”",
        "“报告保留两条边界失败：增压器效率下降导致排温高被归到增压器条目，操舵时油压忽高忽低被归到滑油条目。我们保留失败样本，后续补同义别名和负样本。”",
    ),
]

PITFALLS_PM = [
    "诊断问答固定用“滑油压力异常”这张卡。回答卡片底部的安全提醒目前是围绕滑油压力写的固定文案；液压、电气放到“知识图谱”页展示更稳妥。",
    "“生成维修工单”目前生成的是“主机滑油压力异常维修工单”，所以先问滑油题，再点它；顺序反过来，工单标题会和问题不匹配。",
    "只有“导出答案”会真实下载 Markdown 文件。知识目录导出、监测数据导出、报告批量导出、下载报告、知识导入、数据源同步等按钮目前只是提示或演示入口，不要对评委说“已经下载 / 解析完成”。",
    "如果临时切过检索引擎（例如切到“关键词匹配”），演示完要切回默认的“语义向量（bge-small-zh）”并保存；不要改接口地址、模型名称和 API Key。",
]


def build_docx() -> None:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.59)
    section.page_height = Cm(27.94)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)
    section.top_margin = Cm(1.65)
    section.bottom_margin = Cm(1.6)
    section.footer_distance = Cm(0.8)
    styles = doc.styles
    for style_name in ("Title", "Heading 1", "Heading 2"):
        if style_name in styles:
            base.set_style_font(styles[style_name], "微软雅黑", 15, "000000", True)
    base.set_style_font(styles["Normal"], "微软雅黑", 10.5, base.TEXT)

    title_p = doc.add_paragraph(style="Title")
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_after = Pt(2)
    base.set_run_font(title_p.add_run(TITLE), "微软雅黑", 22, True, "000000")
    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub_p.paragraph_format.space_after = Pt(9)
    base.set_run_font(sub_p.add_run(SUBTITLE), "微软雅黑", 11, False, base.MUTED)

    base.add_body(doc, INTRO, size=10.6, color=base.TEXT, space_after=4, line_spacing=1.32)
    base.add_heading(doc, "一、使用方法与时间控制", 1)
    base.add_body(doc, USAGE_NOTE, size=10.4, color=base.MUTED)
    base.add_bullets(doc, USAGE_BULLETS, size=10.3)
    base.add_body(doc, CUT_NOTE, size=10.0, color=base.AMBER, space_after=4)

    h2 = base.add_heading(doc, "二、17 页 PPT 动线一览", 1)
    h2.paragraph_format.page_break_before = True
    base.add_table(doc, base.OVERVIEW_HEADERS, OVERVIEW_ROWS, [1.15, 3.15, 10.7, 2.8], header_size=9.2, body_size=8.4)
    base.add_body(doc, f"逐页口播合计约 {TOTAL_SECONDS} 秒；第 11 页后加 90 秒网页演示，合计约 {TOTAL_SECONDS + 90} 秒。", size=10.0, color=base.MUTED, space_after=4)

    h3 = base.add_heading(doc, "三、PPT 逐页讲解（共 17 页，幻灯片与真实页面已插入）", 1)
    h3.paragraph_format.page_break_before = True
    base.add_body(
        doc,
        "下面每一页先放新版 PPT 的原始幻灯片，再给放映操作和对应口播；第 1、3、11、13 页可直接看到当前 Java 网站的真实运行页面。",
        size=10.5,
        color=base.MUTED,
        space_after=4,
    )
    for slide in SLIDES:
        base.add_slide_page(doc, slide)
        if slide["num"] != SLIDES[-1]["num"]:
            doc.add_page_break()

    doc.add_page_break()
    base.add_heading(doc, WEB_DEMO_TITLE, 1)
    base.add_body(doc, WEB_DEMO_NOTE, size=10.3, color=base.MUTED, space_after=3)
    for seg in WEB_DEMO:
        base.add_web_demo_segment(doc, seg)

    base.add_heading(doc, "附录二：演示前检查清单（提前 5–10 分钟）", 1)
    base.add_table(doc, base.PREFLIGHT_HEADERS, PREFLIGHT_ROWS_PM, [2.55, 8.35, 7.0], body_size=9.0)
    base.add_body(doc, PREFLIGHT_NOTE, size=10.0, color=base.AMBER)
    base.add_heading(doc, "附录三：现场应急与常用口径", 1)
    base.add_table(doc, base.EMERGENCY_HEADERS, EMERGENCY_ROWS_PM, [4.3, 13.6], body_size=9.0)
    base.add_heading(doc, "演示时不要踩的坑", 2)
    base.add_bullets(doc, PITFALLS_PM)
    base.add_page_number_footer(section)
    doc.core_properties.title = TITLE
    doc.core_properties.subject = SUBTITLE
    doc.core_properties.author = "船擎智检项目组"
    doc.save(DOCX_PATH)
    print(f"saved: {DOCX_PATH}")


def build_markdown() -> None:
    lines = [f"# {TITLE}", "", f"*{SUBTITLE}*", "", INTRO, ""]
    lines += ["## 一、使用方法与时间控制", "", USAGE_NOTE, ""]
    lines += [f"{i}. {item}" for i, item in enumerate(USAGE_BULLETS, start=1)]
    lines += ["", f"> {CUT_NOTE}", "", "## 二、17 页 PPT 动线一览", ""]
    lines += [base.md_table(base.OVERVIEW_HEADERS, OVERVIEW_ROWS), ""]
    lines += [f"逐页口播合计约 {TOTAL_SECONDS} 秒；第 11 页后加 90 秒网页演示，合计约 {TOTAL_SECONDS + 90} 秒。", "", "## 三、PPT 逐页讲解（共 17 页，幻灯片与真实页面已插入）", "", "下面每一页先放新版 PPT 的原始幻灯片，再给放映操作和对应口播；第 1、3、11、13 页可直接看到当前 Java 网站的真实运行页面。", ""]
    for slide in SLIDES:
        lines += [f"### 第 {slide['num']} 页｜{slide['title']}　（{slide['time']}）", "", f"![第 {slide['num']} 页：{slide['title']}](PPT页面预览/{slide['image']})", ""]
        lines += [f"> **【放映与操作】** {slide['action']}", ">", f"> **【口播】** {slide['speech']}"]
        if slide.get("note"):
            lines += [">", f"> **【现场演示衔接】** {slide['note']}"]
        lines += [""]
    lines += [f"## {WEB_DEMO_TITLE}", "", WEB_DEMO_NOTE, ""]
    for seg in WEB_DEMO:
        lines += [f"### {seg['time']}　{seg['title']}", "", f"> **【操作】** {seg['op']}", ">", f"> **【口播】** {seg['speech']}", ">", f"> **【画面】** {seg['screen']}", ""]
    lines += ["## 附录二：演示前检查清单（提前 5–10 分钟）", "", base.md_table(base.PREFLIGHT_HEADERS, PREFLIGHT_ROWS_PM), "", f"> {PREFLIGHT_NOTE}", "", "## 附录三：现场应急与常用口径", "", base.md_table(base.EMERGENCY_HEADERS, EMERGENCY_ROWS_PM), "", "### 演示时不要踩的坑", ""]
    lines += [f"{i}. {item}" for i, item in enumerate(PITFALLS_PM, start=1)]
    MD_PATH.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    print(f"saved: {MD_PATH}")


if __name__ == "__main__":
    build_docx()
    build_markdown()
