"""生成《船擎智检演示讲解文稿》PPT 逐页配合版 DOCX 与 Markdown。

文稿把《船擎智检_项目简介_Java版.pptx》的 9 页幻灯片逐页插入，
并在每页下方给出对应的放映操作、口播和时间提示。内容口径与当前 Java 后端一致。
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
DELIVERABLES = ROOT / "deliverables"
PREVIEW_DIR = DELIVERABLES / "PPT页面预览"
DOCX_PATH = DELIVERABLES / "船擎智检演示讲解文稿.docx"
MD_PATH = DELIVERABLES / "船擎智检演示讲解文稿.md"
PPTX_NAME = "船擎智检_项目简介_Java版.pptx"

TITLE = "船擎智检系统演示讲解文稿"
SUBTITLE = "PPT 逐页讲解 + 现场网页演示配合版 · 配套《船擎智检_项目简介_Java版.pptx》"

NAVY = "1F3A5F"
TEXT = "202631"
MUTED = "555F6E"
AMBER = "8A5A00"
TEAL = "0F6B63"
GRID = "D9E1EA"


INTRO = (
    "这份文稿配合《船擎智检_项目简介_Java版.pptx》使用。PPT 共 9 页，下面把每页幻灯片直接插进文稿，"
    "每页下方都给出【放映与操作】【口播】和【时间提示】：放映与操作是手要做的动作，口播是可以照着念的话。"
    "第 6 页《交互界面与演示入口》之后留了一个现场演示接口：时间允许就切到浏览器操作，按附录一的 90 秒精简版讲完，"
    "再回 PPT 第 7 页继续；只看 PPT 就按第 6 页的替代说法直接翻页。"
)

USAGE_NOTE = (
    "整套 PPT 逐页讲完约 6 分 15 秒到 6 分 30 秒；在第 6 页后插入 90 秒现场网页演示，总时长约 7 分 45 秒到 8 分钟。"
    "时间充裕用完整版；如果被压缩到 5 分钟左右，按“时间不够怎么删”一栏处理。"
)

OVERVIEW_HEADERS = ["页码", "幻灯片主题", "配合的动作与要讲清的核心点", "建议时长"]
OVERVIEW_ROWS = [
    ("P1", "封面：船擎智检", "停在封面：一句话描述故障，本地找依据；Java 后端、可离线", "约 25 秒"),
    ("P2", "背景与目标", "指左右两栏：知识分散、响应滞后、网络受限；目标离线且 ≤3 秒", "约 30 秒"),
    ("P3", "技术方案", "沿表格：Java 17 + Spring Boot；ONNX bge + llama.cpp Qwen；不调 Python", "约 60 秒"),
    ("P4", "知识图谱", "指统计与实拍图：1,096 实体 / 7,248 关系；六类实体、五类关系；结构分参与排序", "约 50 秒"),
    ("P5", "混合检索与可信生成", "按 01/02/03 三列：三路融合 Top-10；Top-1 过阈值生成，其余由后端回填", "约 40 秒"),
    ("P6", "交互界面与演示入口", "指两张截图：七个页面；可切浏览器做 90 秒演示，再回第 7 页", "约 30 秒 + 可选 90 秒"),
    ("P7", "系统测试结果", "先柱状图再指标：74 题内部回归，解答 97.3%、Top-1 97.1%；非专家盲评", "约 55 秒"),
    ("P8", "轻量化与离线运行", "左模型右边界：bge ONNX + Qwen GGUF（0.49B）；缓存约 742.5 MB；断网可用", "约 55 秒"),
    ("P9", "交付与后续", "左已交付、右后续：源码/JAR、知识图谱、测试与分工包；待真实手册抽取与专家盲评", "约 35 秒"),
]

CUT_NOTE = (
    "时间不够时按这个顺序删：第 8 页只读首尾两句；第 7 页只读四个指标和“内部自动回归”口径；第 3 页略过模型参数细节；"
    "第 4 页的知识构成可以留到问答环节。不要删：第 5 页“模型只写结论、其余由后端回填”，第 7 页“不是专家盲评”，第 9 页待完成项。"
)


SLIDES = [
    {
        "num": 1,
        "time": "约 25 秒",
        "title": "封面：船擎智检",
        "action": "显示第 1 页封面，站定后再开口；语速平稳，不要急着翻页。",
        "speech": "各位评委老师好，我们是船擎智检项目组。我们做的是船舶装备故障诊断智能问答系统：船员描述故障现象，系统从本地知识库和图谱中找依据，给出原因、处置步骤和来源。后端全部用 Java 实现，支持离线运行。下面按九个部分汇报。",
        "image": "slide-01.png",
    },
    {
        "num": 2,
        "time": "约 30 秒",
        "title": "背景与目标",
        "action": "翻到第 2 页；先指上方一句话，再左右两栏扫过，不用逐字念完页面。",
        "speech": "先看背景。远洋船舶设备多、维护窗口短，手册、案例和工程师经验分散在不同载体里；海上网络受限，遇到故障很难随时等专家。所以目标定得很具体：一句话描述故障现象，系统在本地检索依据，返回原因、步骤和来源，每条建议都能追溯。普通 PC 离线运行，单轮响应不超过 3 秒。",
        "image": "slide-02.png",
    },
    {
        "num": 3,
        "time": "约 60 秒",
        "title": "技术方案",
        "action": "翻到第 3 页；沿表格从上往下讲：前端保持不动，后端全部用 Java，落到 ONNX、llama.cpp 与运行时边界。",
        "speech": "这是技术方案。前端保持原生 HTML、CSS、JavaScript，七个页面与接口不变；后端用 Java 17 加 Spring Boot 3.4.5 提供接口和问答编排。语义检索由 ONNX Runtime Java 加载 bge-small-zh-v1.5，输出 512 维中文向量；本地生成由 llama.cpp 的 Java 绑定加载 Qwen2.5-0.5B-Instruct，四位量化，参数 0.49B，低于 7B 上限。图谱可同步 Neo4j，没有数据库时使用 Java 内存本体。Java 运行时不导入、不调用 Python；Python 只用于模型准备、旧版对照和 HTTP 评测。",
        "image": "slide-03.png",
    },
    {
        "num": 4,
        "time": "约 50 秒",
        "title": "知识图谱：六类实体与五类关系",
        "action": "翻到第 4 页；先指左上 1,096 / 7,248，再指右侧实际图谱，最后回到左下六类实体与五类关系。",
        "speech": "这一页是知识图谱：1,096 个实体、7,248 条关系，超过赛题的 500 和 80。本体包含六类实体：设备系统、零部件、故障现象、故障原因、维修步骤、注意事项；五类关系是导致、解决方案、发生于、包含部件和安全注意。右边是系统实际页面，红色箭头表示原因导致现象，绿色表示维修步骤解决现象。图谱覆盖主机、舵机液压、电气三类装备，结构分也参与问答排序。需要说明，645 条知识中 5 条是人工核心案例，560 条通用船机和 80 条电气知识按规则构造。",
        "image": "slide-04.png",
    },
    {
        "num": 5,
        "time": "约 40 秒",
        "title": "混合检索与可信生成",
        "action": "翻到第 5 页；按 01、02、03 三列依次讲，最后指下方“模型生成 / 后端回填”两行。",
        "speech": "第五页是检索增强生成。每次提问，Java 后端同时计算关键词、bge 语义向量和图谱结构分，按“语义分 + 0.025 倍关键词分 + 0.08 倍图谱分”融合排序，保留前十证据。只有排名第一且过阈值的知识才交给本地 Qwen；模型只写一句结论，原因、步骤、注意事项和来源编号都由 Java 后端从知识库回填。检索不到可靠知识时，系统直接提示补充工况，不调用模型硬答。",
        "image": "slide-05.png",
    },
    {
        "num": 6,
        "time": "约 30 秒（接着网页演示约 90 秒）",
        "title": "交互界面与演示入口",
        "action": "翻到第 6 页；指左侧工作台和右侧诊断结果。口播最后一句是切浏览器的提示。",
        "speech": "第六页是交互界面。左边是智能诊断工作台，可以输入故障现象，也可以点常见问题；右边是主机滑油问题的实际结果，包含原因排序、实时工况、判断依据、处置步骤和参考来源，还能生成维修工单、保留历史对话、导出 Markdown。七个页面交互保持不变。接下来我切到系统实际演示，完成后回到第 7 页。",
        "note": (
            "切浏览器：按附录一《90 秒网页演示精简版》操作，完成后切回 PPT 第 7 页。"
            "只讲 PPT：把最后一句改成“界面就介绍到这里，下面看测试结果”，直接翻到第 7 页。"
        ),
        "image": "slide-06.png",
    },
    {
        "num": 7,
        "time": "约 55 秒",
        "title": "系统测试结果",
        "action": "翻到第 7 页；先指左侧柱状图四项指标，再指右侧响应、启动、内存和缓存；最后停在脚注读口径。",
        "speech": "回到 PPT 看测试结果。团队在同一台 Windows 电脑上，用 74 道题通过 HTTP 调用 Java 后端，含 68 道领域正例、6 道非领域负例：Recall@5 100%，自动口径解答准确率 97.3%，Top-1 精确匹配 97.1%，非领域拒绝率 100%。平均响应 532.2 毫秒，P95 1,336.6 毫秒，最慢 1,450.8 毫秒；启动约 6 秒，工作集约 921 MB，私有提交约 1,357 MB。这是内部自动回归，不是专家盲评；专家判定栏留空交给专家填写，报告保留两条边界失败题。",
        "image": "slide-07.png",
    },
    {
        "num": 8,
        "time": "约 55 秒",
        "title": "轻量化与离线运行",
        "action": "翻到第 8 页；左栏讲两个本地模型，右栏讲运行边界，最后指底部离线验证一句。",
        "speech": "第八页是轻量化与离线运行。语义模型 bge-small-zh-v1.5 以 ONNX 格式由 ONNX Runtime Java 本地加载；生成模型是 Qwen2.5-0.5B-Instruct 的 GGUF 四位量化版本，0.49B 参数，由 llama.cpp Java 绑定在 CPU 上运行。两个模型缓存约 742.5 MB。Java 运行时不调用 Python，也不访问公网；图谱可同步 Neo4j，未配置时用内存本体。当前电脑启动约 6 秒，工作集约 921 MB，断网后访问本机 127.0.0.1 仍可问答。",
        "image": "slide-08.png",
    },
    {
        "num": 9,
        "time": "约 35 秒",
        "title": "交付与后续",
        "action": "翻到第 9 页；左栏扫过已交付内容，右栏讲后续工作，最后停住看评委，说完致谢。",
        "speech": "最后是交付与后续。已交付 Java 源码、JUnit 测试、可执行 JAR，645 条知识数据、知识图谱设计与术语规范，回归测试报告和 74 行专家评测记录表，以及五人分工代码包、PPT 和网站快照。后续会完成真实手册的结构化抽取、组织专家盲评、补同义别名和负样本，处理目前保留的两条边界失败题。我的汇报到这里，谢谢各位评委老师。",
        "image": "slide-09.png",
    },
]


WEB_DEMO_TITLE = "附录一：切到浏览器时的 90 秒网页演示精简版"
WEB_DEMO_NOTE = (
    "适用场景：PPT 第 6 页讲到“接下来我切到系统实际演示”。提前在浏览器打开 http://127.0.0.1:4173，"
    "并确认右上角显示“诊断服务已连接”。完成第 4 步后切回 PPT 第 7 页继续讲测试结果。"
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
        "title": "返回 PPT",
        "op": "切换回 PowerPoint，翻到第 7 页“系统测试结果”。",
        "speech": "演示先到这里，我们回到 PPT 第 7 页看测试结果。",
        "screen": "切回 PowerPoint 放映窗口，确认当前页为第 7 页。",
    },
]


PREFLIGHT_HEADERS = ["检查项", "操作与通过标准", "不通过怎么办"]
PREFLIGHT_ROWS = [
    (
        "PPT 放映检查",
        "打开 船擎智检_项目简介_Java版.pptx，确认共 9 页；用演示者视图可以在备注区看到每页口播。提前测试翻页器或投影比例。",
        "投影比例异常时设为 16:9；不要临时改幻灯片内容，避免版式跑掉。",
    ),
    (
        "启动 Java 后端",
        "在 E:\\Project 运行 .\\start.ps1；或在 java-backend 目录运行 java -jar target\\marine-insight-java.jar。日志应出现 Spring Boot、Local Qwen GGUF ready、ONNX bge ready。",
        "首次运行需先准备好模型缓存（约 742 MB）；没把握就提前启动，演示中途不要关进程。",
    ),
    (
        "打开页面并确认连接",
        "浏览器访问 http://127.0.0.1:4173。右上角应显示“诊断服务已连接”，而不是“离线模式 · 内置知识”。",
        "显示离线模式说明浏览器没连上 Java 后端，此时回答来自前端内置知识回退；重启后端并刷新页面确认后再开始。",
    ),
    (
        "预热并清场",
        "先问一个领域内问题（例如“主机排气温度异常升高”），等回答返回、本地模型完成一次生成后，再点“新建对话”回到欢迎页。",
        "浏览器缩放 100%–110%，关闭系统通知和输入法弹窗；提前清理上轮留下的历史对话与诊断报告。",
    ),
    (
        "准备兜底素材",
        "提前录好一遍完整演示；PPT 第 4、6 页已嵌入清晰页面截图，必要时可直接指着 PPT 讲。",
        "现场后端异常时切到提前录好的操作录屏，并如实说明“这是提前录制的 Java 后端实测画面”。",
    ),
    (
        "核对口径",
        "说到 97.3%、97.1% 要带“内部自动回归”；提到 645 条知识要按 5 条人工核心、560 条通用船机、80 条电气规则构造说明；Java 运行时不调用 Python。",
        "不要把内部自动评分说成专家盲评；不要声称 645 条知识来自命题单位手册自动抽取。",
    ),
]

PREFLIGHT_NOTE = (
    "不要用双击 index.html 的方式演示。前端必须通过 4173 端口访问 Java 后端才能调用本地模型和三路检索；"
    "一旦看到“离线模式 · 内置知识”，就不要把它当作正式 RAG 演示继续讲。"
)


EMERGENCY_HEADERS = ["现场情况", "可以这样接"]
EMERGENCY_ROWS = [
    (
        "页面显示“离线模式 · 内置知识”，或回答开头出现“离线浏览器模式已匹配到知识条目…”",
        "这是浏览器没连上 Java 后端、走了前端内置知识回退。先把话接住：“现在浏览器没有连上本地服务，这一页先不往下讲了。”直接切到提前录好的演示视频或 PPT 第 4、6 页的截图，同时让队友重启 Java 后端。回退模式下的回答不能当作 RAG 结果讲。",
    ),
    (
        "第一次回答比预期慢",
        "“刚开机时第一次生成会慢一点，模型进入状态后就稳定了；74 题实测平均 0.53 秒、最慢 1.45 秒。”演示前先问一题预热即可避免。",
    ),
    (
        "评委要求现场断网",
        "关闭 Wi-Fi 或外网即可，本机 127.0.0.1 的问答服务不受影响；再问一题，回答顶部应仍显示“本地 Qwen2.5-0.5B”。不要把本机回环地址也一起断掉。",
    ),
    (
        "评委问“97.3% 是谁评的”",
        "“这是团队内部 74 道题的自动回归口径，统计的是条目命中、原因和步骤一致、来源正确且结论非空。它不是专家盲评，专家评测表的判定栏我们留空，交给专家填写。”",
    ),
    (
        "评委问“645 条知识是从哪来的”",
        "“其中 5 条是人工整理的核心故障案例，560 条通用船机知识和 80 条电气知识是按统一模板规则构造的；真实手册的自动抽取还没有完成，报告里已如实注明。”",
    ),
    (
        "评委问“后端真的是 Java 吗，还在用 Python 吗”",
        "“当前默认后端是 Java 17 加 Spring Boot，运行时不会导入或调用 Python。Python 只用于模型下载与 ONNX 导出、旧版对照和 HTTP 评测客户端。”",
    ),
    (
        "评委临时让“再问一个别的设备”",
        "推荐顺序：①“发电机定子绕组绝缘电阻偏低是什么原因”（应命中 KB-200010）；②“转舵时舵机液压压力周期性波动”（应命中 KB-00306）；③“主机单缸排气温度高于其他缸35度”（应命中 KB-00217）。三题都在 74 题里且实测命中，答完就回到参考来源，不做过多延伸。",
    ),
    (
        "评委追问“有没有答错的题”",
        "“报告里保留了两条边界失败：增压器效率下降导致排温高被归到了增压器条目，操舵时油压忽高忽低被归到了滑油条目。我们保留失败样本，后续会补同义别名和负样本。”",
    ),
]


PITFALLS = [
    "诊断问答固定用“滑油压力异常”这张卡。回答卡片底部的安全提醒目前是围绕滑油压力写的固定文案；液压、电气放到“知识图谱”页展示更稳妥。临时加问其他题目后，也不要逐个点评页面底部的安全提示。",
    "“生成维修工单”目前生成的是“主机滑油压力异常维修工单”，所以先问滑油题，再点它；顺序反过来，工单标题会和问题不匹配。",
    "只有“导出答案”会真实下载 Markdown 文件。知识目录导出、监测数据导出、报告批量导出、下载报告、知识导入、数据源同步等按钮目前只是提示或演示入口，不要对着评委说“已经下载 / 解析完成”。",
    "如果临时切过检索引擎（例如切到“关键词匹配”），演示完要切回默认的“语义向量（bge-small-zh）”并保存；不要改接口地址、模型名称和 API Key。",
]


def set_run_font(run, name="微软雅黑", size=None, bold=None, color=None, italic=None):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if italic is not None:
        run.font.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def set_style_font(style, name, size, color="000000", bold=None):
    style.font.name = name
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        style.font.bold = bold


def shade_paragraph(paragraph, fill):
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    p_pr.append(shd)


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_table_borders(table):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), GRID)
        borders.append(element)
    tbl_pr.append(borders)


def set_row_no_split(row, is_header=False):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))
    if is_header:
        tr_pr.append(OxmlElement("w:tblHeader"))


def add_table(doc, headers, rows, widths, header_size=10, body_size=9.3):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
    set_row_no_split(table.rows[0], is_header=True)
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.width = Cm(widths[index])
        shade_cell(cell, NAVY)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(4)
        run = paragraph.add_run(header)
        set_run_font(run, "微软雅黑", header_size, True, "FFFFFF")
    for row_index, row in enumerate(rows):
        table_row = table.add_row()
        set_row_no_split(table_row)
        cells = table_row.cells
        fill = "EEF3F8" if row_index % 2 else "FFFFFF"
        for index, value in enumerate(row):
            cell = cells[index]
            cell.width = Cm(widths[index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade_cell(cell, fill)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.space_after = Pt(3)
            paragraph.paragraph_format.line_spacing = 1.12
            if index == 0 and len(str(value)) <= 14:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(str(value))
            set_run_font(run, "微软雅黑", body_size, False, TEXT)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.line_spacing = 1.0
    return table


def add_heading(doc, text, level=1):
    paragraph = doc.add_heading(level=level)
    run = paragraph.add_run(text)
    if level == 1:
        set_run_font(run, "微软雅黑", 15, True, NAVY)
        paragraph.paragraph_format.space_before = Pt(10)
        paragraph.paragraph_format.space_after = Pt(5)
    else:
        set_run_font(run, "微软雅黑", 12.5, True, TEXT)
        paragraph.paragraph_format.space_before = Pt(7)
        paragraph.paragraph_format.space_after = Pt(3)
    paragraph.paragraph_format.keep_with_next = True
    return paragraph


def add_body(doc, text, size=11, color=TEXT, bold=False, space_after=4, line_spacing=1.32):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(1)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.line_spacing = line_spacing
    run = paragraph.add_run(text)
    set_run_font(run, "微软雅黑", size, bold, color)
    return paragraph


def add_labeled_box(doc, label, text, *, fill, label_color, text_color, text_size=11.3, line_spacing=1.36, space_before=2, space_after=4):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Cm(0.15)
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.line_spacing = line_spacing
    paragraph.paragraph_format.keep_together = True
    shade_paragraph(paragraph, fill)
    label_run = paragraph.add_run(label)
    set_run_font(label_run, "微软雅黑", 10.5, True, label_color)
    text_run = paragraph.add_run(text)
    set_run_font(text_run, "微软雅黑", text_size, False, text_color)
    return paragraph


def add_page_number_footer(section):
    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_paragraph.add_run("船擎智检项目组 · 演示讲解文稿（PPT 配合版）　　")
    set_run_font(run, "微软雅黑", 8.5, False, "8A94A6")
    field_begin = OxmlElement("w:fldChar")
    field_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    field_end = OxmlElement("w:fldChar")
    field_end.set(qn("w:fldCharType"), "end")
    run2 = footer_paragraph.add_run()
    set_run_font(run2, "微软雅黑", 8.5, False, "8A94A6")
    run2._r.append(field_begin)
    run2._r.append(instr)
    run2._r.append(field_end)


def add_slide_page(doc, slide):
    heading = doc.add_paragraph()
    heading.paragraph_format.space_before = Pt(2)
    heading.paragraph_format.space_after = Pt(1)
    heading.paragraph_format.keep_with_next = True
    num_run = heading.add_run(f"第 {slide['num']} 页｜")
    set_run_font(num_run, "微软雅黑", 14.5, True, NAVY)
    title_run = heading.add_run(slide["title"])
    set_run_font(title_run, "微软雅黑", 14.5, True, TEXT)
    time_run = heading.add_run(f"　　{slide['time']}")
    set_run_font(time_run, "微软雅黑", 10.2, False, TEAL)

    image_paragraph = doc.add_paragraph()
    image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_paragraph.paragraph_format.space_before = Pt(1)
    image_paragraph.paragraph_format.space_after = Pt(2)
    image_paragraph.paragraph_format.keep_with_next = True
    image_run = image_paragraph.add_run()
    image_run.add_picture(str(PREVIEW_DIR / slide["image"]), width=Cm(17.15))

    add_labeled_box(
        doc,
        "【放映与操作】",
        slide["action"],
        fill="FFF8EB",
        label_color=AMBER,
        text_color="4A5568",
        text_size=10.2,
        line_spacing=1.22,
        space_after=3,
    )
    add_labeled_box(
        doc,
        "【口播】",
        slide["speech"],
        fill="F2F6FA",
        label_color=NAVY,
        text_color="111827",
        text_size=11.8,
        line_spacing=1.38,
        space_after=3,
    )
    if slide.get("note"):
        add_labeled_box(
            doc,
            "【现场演示衔接】",
            slide["note"],
            fill="F0FBF8",
            label_color=TEAL,
            text_color="1D4F4A",
            text_size=10.2,
            line_spacing=1.24,
            space_after=2,
        )


def add_web_demo_segment(doc, segment):
    heading = doc.add_paragraph()
    heading.paragraph_format.space_before = Pt(7)
    heading.paragraph_format.space_after = Pt(2)
    heading.paragraph_format.keep_with_next = True
    time_run = heading.add_run(segment["time"] + "　")
    set_run_font(time_run, "微软雅黑", 11, True, TEAL)
    title_run = heading.add_run(segment["title"])
    set_run_font(title_run, "微软雅黑", 11.8, True, NAVY)
    add_labeled_box(
        doc,
        "【操作】",
        segment["op"],
        fill="FFF8EB",
        label_color=AMBER,
        text_color="4A5568",
        text_size=9.8,
        line_spacing=1.2,
        space_before=1,
        space_after=2,
    )
    add_labeled_box(
        doc,
        "【口播】",
        segment["speech"],
        fill="F2F6FA",
        label_color=NAVY,
        text_color="111827",
        text_size=10.8,
        line_spacing=1.3,
        space_before=1,
        space_after=2,
    )
    add_labeled_box(
        doc,
        "【画面】",
        segment["screen"],
        fill="F0FBF8",
        label_color=TEAL,
        text_color=MUTED,
        text_size=9.2,
        line_spacing=1.18,
        space_before=1,
        space_after=3,
    )


def add_bullets(doc, items, size=10.3):
    for index, item in enumerate(items, start=1):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.55)
        paragraph.paragraph_format.first_line_indent = Cm(-0.45)
        paragraph.paragraph_format.space_before = Pt(1)
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.paragraph_format.line_spacing = 1.26
        marker = paragraph.add_run(f"{index}. ")
        set_run_font(marker, "微软雅黑", size, True, NAVY)
        run = paragraph.add_run(item)
        set_run_font(run, "微软雅黑", size, False, TEXT)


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
            set_style_font(styles[style_name], "微软雅黑", 15, "000000", True)
    set_style_font(styles["Normal"], "微软雅黑", 10.5, TEXT)

    title_paragraph = doc.add_paragraph(style="Title")
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_paragraph.paragraph_format.space_after = Pt(2)
    title_run = title_paragraph.add_run(TITLE)
    set_run_font(title_run, "微软雅黑", 22, True, "000000")

    subtitle_paragraph = doc.add_paragraph()
    subtitle_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_paragraph.paragraph_format.space_after = Pt(9)
    subtitle_run = subtitle_paragraph.add_run(SUBTITLE)
    set_run_font(subtitle_run, "微软雅黑", 11, False, MUTED)

    add_body(doc, INTRO, size=10.6, color=TEXT, space_after=4, line_spacing=1.32)

    add_heading(doc, "一、先看：整套 PPT 怎么讲、怎么切网页演示", 1)
    add_body(doc, USAGE_NOTE, size=10.4, color=MUTED)
    add_table(doc, OVERVIEW_HEADERS, OVERVIEW_ROWS, [1.3, 2.85, 10.75, 2.9], body_size=8.7)
    add_body(doc, CUT_NOTE, size=10.0, color=AMBER, space_after=4)

    section2_heading = add_heading(doc, "二、PPT 逐页讲解（共 9 页，幻灯片已插入）", 1)
    section2_heading.paragraph_format.page_break_before = True
    add_body(
        doc,
        "下面每一页先放 PPT 的原始幻灯片，再给放映操作和对应口播。每页单独成页，方便打印后对页练习，也方便放在平板或手机上边放 PPT 边看。",
        size=10.5,
        color=MUTED,
        space_after=4,
    )
    for slide in SLIDES:
        add_slide_page(doc, slide)
        if slide["num"] != SLIDES[-1]["num"]:
            doc.add_page_break()

    doc.add_page_break()
    add_heading(doc, WEB_DEMO_TITLE, 1)
    add_body(doc, WEB_DEMO_NOTE, size=10.3, color=MUTED, space_after=3)
    for segment in WEB_DEMO:
        add_web_demo_segment(doc, segment)

    add_heading(doc, "附录二：演示前检查清单（提前 5–10 分钟）", 1)
    add_table(doc, PREFLIGHT_HEADERS, PREFLIGHT_ROWS, [2.55, 8.35, 7.0], body_size=9.0)
    add_body(doc, PREFLIGHT_NOTE, size=10.0, color=AMBER)

    add_heading(doc, "附录三：现场应急与常用口径", 1)
    add_table(doc, EMERGENCY_HEADERS, EMERGENCY_ROWS, [4.3, 13.6], body_size=9.0)

    add_heading(doc, "演示时不要踩的坑", 2)
    add_bullets(doc, PITFALLS)

    add_page_number_footer(section)
    doc.core_properties.title = TITLE
    doc.core_properties.subject = SUBTITLE
    doc.core_properties.author = "船擎智检项目组"
    doc.save(DOCX_PATH)
    print(f"saved: {DOCX_PATH}")


def md_escape_cell(value: str) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def md_table(headers, rows) -> str:
    lines = ["| " + " | ".join(md_escape_cell(h) for h in headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(md_escape_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def build_markdown() -> None:
    lines = [f"# {TITLE}", "", f"*{SUBTITLE}*", "", INTRO, ""]
    lines += ["## 一、先看：整套 PPT 怎么讲、怎么切网页演示", "", USAGE_NOTE, "", md_table(OVERVIEW_HEADERS, OVERVIEW_ROWS), "", f"> {CUT_NOTE}", ""]
    lines += ["## 二、PPT 逐页讲解（共 9 页，幻灯片已插入）", "", "下面每一页先放 PPT 的原始幻灯片，再给放映操作和对应口播。", ""]
    for slide in SLIDES:
        lines += [f"### 第 {slide['num']} 页｜{slide['title']}　（{slide['time']}）", ""]
        lines += [f"![第 {slide['num']} 页：{slide['title']}](PPT页面预览/{slide['image']})", ""]
        lines += [f"> **【放映与操作】** {slide['action']}", ">"]
        lines += [f"> **【口播】** {slide['speech']}"]
        if slide.get("note"):
            lines += [">", f"> **【现场演示衔接】** {slide['note']}"]
        lines += [""]
    lines += [f"## {WEB_DEMO_TITLE}", "", WEB_DEMO_NOTE, ""]
    for segment in WEB_DEMO:
        lines += [f"### {segment['time']}　{segment['title']}", ""]
        lines += [f"> **【操作】** {segment['op']}", ">"]
        lines += [f"> **【口播】** {segment['speech']}", ">"]
        lines += [f"> **【画面】** {segment['screen']}", ""]
    lines += ["## 附录二：演示前检查清单（提前 5–10 分钟）", "", md_table(PREFLIGHT_HEADERS, PREFLIGHT_ROWS), "", f"> {PREFLIGHT_NOTE}", ""]
    lines += ["## 附录三：现场应急与常用口径", "", md_table(EMERGENCY_HEADERS, EMERGENCY_ROWS), ""]
    lines += ["### 演示时不要踩的坑", ""]
    lines += [f"{index}. {item}" for index, item in enumerate(PITFALLS, start=1)]
    MD_PATH.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    print(f"saved: {MD_PATH}")


def main() -> None:
    DELIVERABLES.mkdir(parents=True, exist_ok=True)
    missing = [s["image"] for s in SLIDES if not (PREVIEW_DIR / s["image"]).exists()]
    if missing:
        raise FileNotFoundError(f"缺少 PPT 预览图：{missing}。请先运行 .ppt-build/build-java.mjs 并复制预览图到 {PREVIEW_DIR}")
    build_docx()
    build_markdown()


if __name__ == "__main__":
    main()
