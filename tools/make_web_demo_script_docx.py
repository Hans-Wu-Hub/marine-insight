"""生成《船擎智检网页演示讲解文稿》DOCX 与 Markdown。

这是不插入 PPT 的纯网页实操版，原《船擎智检演示讲解文稿》已改为 PPT 逐页配合版。
内容口径与当前 Java 后端交付材料保持一致：
Java 17 + Spring Boot、ONNX Runtime Java bge、llama.cpp Java 绑定 Qwen2.5-0.5B-Instruct、
内部 74 题自动回归（非专家盲评）。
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
OUT_DIR = ROOT / "deliverables"
DOCX_PATH = OUT_DIR / "船擎智检_网页演示讲解文稿.docx"
MD_PATH = OUT_DIR / "船擎智检_网页演示讲解文稿.md"

TITLE = "船擎智检系统演示讲解文稿"
SUBTITLE = "面向船舶装备故障诊断的智能问答系统 · 答辩现场与三分钟演示视频通用"

NAVY = "1F3A5F"
TEXT = "202631"
MUTED = "555F6E"
AMBER = "8A5A00"
TEAL = "0F6B63"
GRID = "D9E1EA"


INTRO = (
    "这份文稿按答辩现场边操作边讲解的方式编写。每个环节分成【操作】【口播】【画面】三类提示："
    "操作是手上要做的事，口播是可以直接念的话，画面是评委同时应该看到的结果。"
    "全文提供 3 分钟、6 分钟和 60 秒三个版本，共用同一条演示主线；正式上台前，先过一遍第二部分的演示前检查清单。"
)

OVERVIEW_NOTE = (
    "先练熟 3 分钟标准版，它可以直接作为三分钟演示视频的配音稿，也适合限时路演；"
    "现场时间宽裕时用 6 分钟完整版，把知识库、设备监测、诊断报告和系统设置补齐；"
    "如果评委临时要求压缩时间，用 60 秒应急版收口。三个版本的事实口径完全一致。"
)

OVERVIEW_HEADERS = ["顺序", "页面与操作", "要讲清的核心点", "出现的版本"]
OVERVIEW_ROWS = [
    ("1", "智能诊断：点“滑油压力异常”并等待回答", "三路混合检索 + 本地生成；原因、步骤、来源由后端回填，可追溯", "3 分钟、6 分钟"),
    ("2", "智能诊断：看历史对话，点“导出答案”", "历史本地保留最近 50 组；答案导出 Markdown，附检索证据和融合分", "3 分钟、6 分钟"),
    ("3", "知识图谱：主机滑油 → 舵机液压 → 电气定子", "1,096 个实体 / 7,248 条关系；六类实体、五类关系；结构分参与排序", "3 分钟、6 分钟"),
    ("4", "故障知识库 + 设备监测", "645 条知识可检索；监测告警可一键转诊断；演示数据源为船端模拟工况", "3 分钟一句带过，6 分钟展开"),
    ("5", "诊断报告：生成维修工单并改状态", "诊断建议转工单；状态下拉修改后，右侧预览和闭环率同步更新并本地保存", "仅 6 分钟"),
    ("6", "系统设置：本地模型与检索模式", "Java 全链路离线、不调用 Python；Qwen 0.49B + bge ONNX 本地加载", "3 分钟口播带过，6 分钟展开"),
]

PREFLIGHT_HEADERS = ["检查项", "操作与通过标准", "不通过怎么办"]
PREFLIGHT_ROWS = [
    (
        "启动 Java 后端",
        "在 E:\\Project 运行 .\\start.ps1；或在 java-backend 目录运行 java -jar target\\marine-insight-java.jar。启动日志应出现 Spring Boot、Local Qwen GGUF ready、ONNX bge ready。",
        "首次运行需要先准备好模型缓存（约 742 MB）。没把握就提前启动，演示中途不要关闭进程。",
    ),
    (
        "打开页面并确认连接",
        "浏览器访问 http://127.0.0.1:4173。右上角应显示“诊断服务已连接”，而不是“离线模式 · 内置知识”。",
        "显示离线模式说明浏览器没连上 Java 后端，此时回答来自前端内置知识回退。重启后端并刷新页面，确认连接后再开始。",
    ),
    (
        "预热并清场",
        "先问一个领域内的问题（例如“主机排气温度异常升高”），等回答返回、本地模型完成一次生成后，再点“新建对话”回到欢迎页。",
        "浏览器缩放到 100%–110%，关闭系统通知和输入法弹窗；提前清理或留好历史对话与诊断报告。",
    ),
    (
        "准备兜底素材",
        "提前录好一遍完整演示；把 团队分工\\网站快照\\ 里的十张页面截图放在手边备用。",
        "现场后端异常时切到录屏或截图，并如实说明“这是提前录制的 Java 后端实测画面”。",
    ),
    (
        "核对口径",
        "口播里出现 97.3%、97.1% 时，要带上“内部自动回归”或“内部自动评分”。",
        "不要把 97.3% 说成专家评审结果，不要声称 645 条知识都是从命题单位手册自动抽取的。",
    ),
]

PREFLIGHT_NOTE = (
    "不要用双击 index.html 的方式演示。前端需要访问 4173 端口上的 Java 服务才能调用本地模型和三路检索；"
    "直接打开文件看不到真实的问答链路。"
)


THREE_MIN_TITLE = "3 分钟标准版：约 785 字，建议先练这一版"
THREE_MIN_NOTE = (
    "按正常答辩语速约 3 分钟，也可以直接作为三分钟系统演示视频的配音稿。标题上的时间只作彩排参考；"
    "操作和口播同步进行，不要停下来等画面。若彩排超过 3 分 10 秒，可省略第 5 段整段。"
)

THREE_MIN = [
    {
        "time": "0:00–0:21",
        "title": "开场：一句话说清是什么",
        "op": "停在“智能诊断”欢迎页，鼠标轻扫左侧导航和右侧知识库概况。",
        "speech": "各位评委老师好，这是船擎智检，一套面向船舶装备故障诊断的智能问答系统。船员用一句话描述故障现象，系统从本地知识库找到依据，给出原因、处置步骤和来源。后端用 Java 实现，支持完全离线运行。",
        "screen": "左侧七个模块：智能诊断、故障知识库、知识图谱、设备监测、诊断报告、数据源管理、系统设置；右侧知识库概况显示 645 条知识、1,096 个图谱实体、7,248 条关系。",
    },
    {
        "time": "0:21–1:06",
        "title": "智能诊断：三路检索与证据回填",
        "op": "点击欢迎页第一张常见问题卡片“滑油压力异常”，系统会自动发送：“主机滑油压力持续偏低，伴随滑油温度升高，可能是什么原因？”等待回答出现。",
        "speech": "我先点一个常见问题：主机滑油压力持续偏低，伴随滑油温度升高。系统同时做三路检索：关键词、语义向量和知识图谱结构分，融合排序后交给本地 Qwen 模型。看这条回答，顶部标明了混合检索、本地模型和响应时间，我们 74 题的平均响应是 0.53 秒。它先给结论，再列可能原因、实时工况、判断依据和处置步骤，最后是参考来源。模型只写一句结论，原因、步骤和来源都是后端从知识库回填的，每条建议都能追溯到具体条目。",
        "screen": "回答标题“主机滑油压力持续偏低”，副标题应显示“关键词 + 语义 + 知识图谱融合检索 · 本地 Qwen2.5-0.5B · 响应 0.x s”；正文依次为可能原因排序、实时工况依据、判断依据、建议处置步骤、参考来源（知识条目 KB-00184）。",
    },
    {
        "time": "1:06–1:27",
        "title": "历史对话与答案导出",
        "op": "点“历史对话”展示刚才自动保存的本轮对话，关闭弹窗；点“导出答案”。时间允许时打开下载的 Markdown，指一下文末的“检索证据”。",
        "speech": "这一轮对话已经自动保存在浏览器本地，最多保留最近 50 组，刷新页面也在。点导出答案，会下载一份 Markdown，问题、结论、原因、步骤、来源都在里面，最后还带着检索证据，方便归档和复核。",
        "screen": "浏览器下载文件名为 船擎智检_诊断答案_YYYYMMDD_HHmm.md；文件末尾“检索证据”列出前十条候选和融合分。",
    },
    {
        "time": "1:27–2:11",
        "title": "知识图谱：主机、液压、电气",
        "op": "点左侧“知识图谱”。先看默认的“主机系统 · 主机滑油压力持续偏低”，指顶部统计、图例和右侧详情；再在下拉框切换到“舵机系统 · 舵机液压压力波动”；最后切到“电气系统 · 发电机定子绕组绝缘降低”。",
        "speech": "这是知识图谱。当前有 1096 个实体、7248 条关系，超过赛题要求的 500 和 80。本体分六类实体：设备系统、零部件、故障现象、故障原因、维修步骤和注意事项；箭头分别表示导致、解决方案、发生于、包含部件和安全注意。现在这条是主机滑油。我切到舵机液压，再切到电气系统的发电机定子绕组绝缘降低，主机、液压、电气三类装备的原因、步骤和注意事项都能看到。图谱算出的结构分也参与了刚才的问答排序。",
        "screen": "顶部统计：实体总数 1,096（指标 ≥500）、关系总数 7,248（指标 ≥80）；右侧详情标题“故障原因—解决方案”，依次为可能原因、对应维修步骤、注意事项；下方图例为六类节点。",
    },
    {
        "time": "2:11–2:22",
        "title": "监测与知识库：一句带过",
        "op": "点“设备监测”，指一下趋势图和告警；再点“故障知识库”，指一下知识条目总数与搜索框。时间紧时这一页可以只口头带过，不点开。",
        "speech": "平时还可以在设备监测页看趋势和告警，直接发起诊断；645 条知识都在故障知识库里，支持搜索和筛选。",
        "screen": "设备监测：滑油压力 / 滑油温度 / 增压器振动三个趋势页签及实时事件列表；故障知识库：知识条目 645 条、搜索框与分类筛选。",
    },
    {
        "time": "2:22–3:00",
        "title": "收尾：用实测数据说明跑成什么样",
        "op": "切回诊断结果页或任一全景页面，语速放缓。",
        "speech": "最后是验证数据。Java 后端用 74 道题做了内部回归：Recall@5 百分之百，自动口径解答准确率 97.3%，Top-1 精确匹配 97.1%；平均响应 0.53 秒，最慢 1.45 秒，启动约 6 秒，内存约 0.9 GB。要说明的是，这是内部自动评分，不是专家盲评。向量和生成模型都在本机，缓存约 742 MB，断网也能用。我的演示到这里，谢谢各位老师。",
        "screen": "此段不切换页面，可停在回答卡片或知识图谱全景；如评委看得到数字，可配合手势指向上方统计。",
    },
]


SIX_MIN_TITLE = "6 分钟完整版：约 1,460 字，覆盖全部页面"
SIX_MIN_NOTE = (
    "按 250–270 字/分钟口播，加上切换页面与等待回答，全程约 6 分钟。时间紧时可不念第 2 段最后一句、第 7 段最后一句；"
    "其余段落建议完整保留。"
)

SIX_MIN = [
    {
        "time": "0:00–0:30",
        "title": "开场与项目定位",
        "op": "停在“智能诊断”欢迎页，站定后再开口；鼠标轻扫左侧导航和右侧概况即可。",
        "speech": "各位评委老师好，我是船擎智检项目组的演示人。我们做的是船舶装备故障诊断智能问答系统。船员遇到设备异常，往往要翻手册、问老师傅或等岸上支援。我们的做法是：用一句话描述现象，系统从本地知识库找依据，给出原因、处置步骤和来源。下面按实际使用流程完整演示一遍。",
        "screen": "欢迎页标题“请输入设备名称、故障现象或报警信息”；左侧七个模块齐全，右侧为“远海”轮设备概况与知识库概况。",
    },
    {
        "time": "0:30–1:45",
        "title": "智能诊断：从提问到结构化证据",
        "op": "先指右侧“知识库概况”；点击第一张常见问题卡片“滑油压力异常”；回答出现后，鼠标依次指顶部小字、可能原因、实时工况、判断依据、建议处置步骤和参考来源。",
        "speech": "这是智能诊断工作台。右边是“远海”轮的设备概况和知识库统计：645 条知识、1096 个图谱实体、7248 条关系。我直接点常见问题里的“滑油压力异常”，问题就发出去了。收到问题后，Java 后端同时做三路检索：关键词、bge 中文语义向量和知识图谱结构分，按公式融合排序取前十，再把排名第一并且过阈值的知识交给本地 Qwen 模型。大家看这条回答：顶部标明了混合检索、本地 Qwen2.5-0.5B 和响应时间；先是一句短结论，然后是按可能性排序的原因、实时工况、判断依据、四条可勾选的处置步骤，最后是参考来源。模型只写开头那句结论，原因、步骤、来源编号都由 Java 后端从知识库回填，所以能追到 KB-00184 这个条目。如果问的是无关问题，检索分过不了阈值，系统会直接提示信息不足，不会硬答。",
        "screen": "回答顶部显示“关键词 + 语义 + 知识图谱融合检索 · 本地 Qwen2.5-0.5B · 响应 0.x s”；响应时间随机器负载会有波动，不必念具体数字，念 74 题均值 0.53 秒即可。",
    },
    {
        "time": "1:45–2:10",
        "title": "历史对话与答案导出",
        "op": "点工具栏“历史对话”，指一下刚才那条对话记录，关闭弹窗；点“导出答案”，打开下载的 Markdown 文件，滚动到文末“检索证据”，再切回浏览器。",
        "speech": "这一轮对话已经自动存进浏览器本地，最多保留最近 50 组，刷新也在。点“导出答案”会下载一份 Markdown，问题、结论、原因、步骤、来源都在里面，最后还带着检索证据和融合分，便于归档和专家复核。",
        "screen": "历史弹窗显示标题、更新时间、轮数与最后命中的条目；Markdown 末尾列出前十条证据及融合分。",
    },
    {
        "time": "2:10–3:00",
        "title": "知识图谱：六类实体、五类关系、三类装备",
        "op": "点左侧“知识图谱”。默认即“主机系统 · 主机滑油压力持续偏低”，先指顶部四组统计和图下方图例；再用“故障知识条目”下拉切换到“舵机系统 · 舵机液压压力波动”，最后切到“电气系统 · 发电机定子绕组绝缘降低”。",
        "speech": "这是知识图谱。当前有 1096 个实体、7248 条关系，赛题要求分别是 500 和 80。本体有六类实体：设备系统、零部件、故障现象、故障原因、维修步骤和注意事项；关系有五类：导致、解决方案、发生于、包含部件和安全注意。当前是主机滑油：红色箭头是原因导致现象，绿色是维修步骤解决现象。我切到液压的舵机液压压力波动，再切到电气的发电机定子绕组绝缘降低，三类关键装备都能看到原因、步骤和注意事项。图谱结构分也参与了刚才的问答排序。",
        "screen": "顶部统计为 1,096 个实体、7,248 条关系；右侧标题“故障原因—解决方案”，依次显示可能原因、对应维修步骤、注意事项；选中不同条目时节点和关系数随之变化。",
    },
    {
        "time": "3:00–3:35",
        "title": "知识库与设备监测：知识来源和告警联动",
        "op": "点“故障知识库”，在搜索框输入“绝缘”，列表会实时筛选出电气相关条目；再点“设备监测”，指滑油压力趋势与右侧实时事件。时间允许可点横幅上的“智能诊断”，系统会跳回诊断并再次提交滑油问题。",
        "speech": "故障知识库有 645 条知识，支持分类筛选和搜索。这里如实说明：其中 5 条是人工整理的核心案例，560 条通用船机知识和 80 条电气知识是按规则构造的。设备监测页汇总滑油压力、温度和增压器振动趋势，告警可以直接发起诊断；演示用的是船端模拟工况。",
        "screen": "故障知识库顶部显示知识条目 645 条；设备监测横幅写明数据源为“船端模拟工况”或“外部实时接口”，演示环境默认是模拟工况。",
    },
    {
        "time": "3:35–4:10",
        "title": "从诊断到维修工单：诊断报告与状态管理",
        "op": "回到智能诊断的回答区，点回答底部“生成维修工单”，屏幕出现提示；点左侧“诊断报告”，列表最上方新增一条“主机滑油压力异常维修工单”，把该行状态下拉从“跟进中”改为“已完成”，指右侧预览和上方“已闭环 / 闭环率”。",
        "speech": "诊断之后点“生成维修工单”，它就会出现在诊断报告里。最上面这条主机滑油工单初始状态是跟进中，我把状态下拉改成已完成，右侧预览和闭环率同步更新，刷新后也保留。",
        "screen": "报告列表新增 RPT-2026-XXXXXX 编号的工单；状态下拉整块可点，右侧预览同步变为已完成，已闭环数量和闭环率随之变化；记录保存在浏览器本地。",
    },
    {
        "time": "4:10–5:45",
        "title": "技术架构、离线能力与实测指标",
        "op": "点“系统设置”，指“生成式大模型”一节的本地离线说明与“检索引擎”下拉；不要修改接口地址、模型名称和 API Key。随后切回任意一页或回到诊断结果页。",
        "speech": "最后说明架构和验证。当前后端是 Java 17 加 Spring Boot，运行时不调用 Python，也不依赖外网。语义向量用 ONNX Runtime Java 加载 bge-small-zh，生成用 llama.cpp 的 Java 绑定加载 Qwen2.5-0.5B-Instruct 的量化权重：0.49B，低于 7B 上限。图谱配置 Neo4j 时通过 Java Driver 同步，没配时用同定义的内存本体。两个模型缓存约 742 MB。团队在一台 Windows 电脑上用 74 道题做了内部回归：Recall@5 100%，自动口径解答准确率 97.3%，Top-1 精确匹配 97.1%，非领域拒绝率 100%；平均响应 532 毫秒，最慢 1450.8 毫秒，启动约 6 秒，工作集约 921 MB，私有提交约 1357 MB，都在 8 GB 内。要说明的是，这是内部自动评分，不是专家盲评，专家评测表的判定栏留空，交给专家填写。系统设置里也能切换关键词匹配模式，用来做检索对照。",
        "screen": "系统设置“生成式大模型”说明默认使用本地 Qwen2.5-0.5B-Instruct 离线生成；“检索引擎”默认“语义向量（bge-small-zh）”，后端名称为 hybrid，可切“关键词匹配”做对照。",
    },
    {
        "time": "5:45–6:10",
        "title": "收尾：回到船员最需要的东西",
        "op": "从系统设置切回智能诊断或知识图谱，停在画面上，看着评委讲最后一段。",
        "speech": "船员需要的不是漂亮话，而是马上能用、能追到依据的建议。船擎智检把知识、图谱和本地模型放进一个离线工作台，帮助船员缩短排查时间。后续我们会继续补真实手册抽取、专家盲评和更多设备案例。演示到这里，谢谢各位老师。",
        "screen": "不需要新操作；画面保持稳定，留出评委提问的时间。",
    },
]


SIXTY_NOTE = (
    "适用场景：评委说“简单介绍一下”“给你一分钟”，或前面环节已经超时。不用操作，站在欢迎页或知识图谱全景前直接讲。"
)
SIXTY_TEXT = (
    "船擎智检是一套面向船舶装备故障诊断的离线问答系统。船员用一句话描述故障现象，"
    "Java 后端同时做关键词、语义向量和知识图谱三路检索，再由本地 Qwen 模型生成简短结论；"
    "原因、步骤和来源都由后端从知识库回填，可以追到具体条目。系统有智能诊断、历史对话与答案导出、"
    "故障知识库、知识图谱、设备监测和诊断报告。图谱有 1096 个实体、7248 条关系，覆盖主机、液压、电气三类装备。"
    "74 题内部回归中，Recall@5 100%，自动口径解答准确率 97.3%，平均响应 0.53 秒，内存约 0.9 GB，支持离线运行。"
    "这组数字是内部自动评分，专家盲评仍待完成。"
)


EMERGENCY_HEADERS = ["现场情况", "可以这样接"]
EMERGENCY_ROWS = [
    (
        "页面显示“离线模式 · 内置知识”，或回答开头出现“离线浏览器模式已匹配到知识条目…”",
        "这是浏览器没连上 Java 后端、走了前端内置知识回退。先把话接住：“现在浏览器没有连上本地服务，这一页先不往下讲了。” 直接切到提前录好的演示视频或截图，同时让队友重启 Java 后端。回退模式下的回答不能当作 RAG 结果讲。",
    ),
    (
        "第一次回答比预期慢",
        "“刚开机时第一次生成会慢一点，模型进入状态后就稳定了；74 题实测平均 0.53 秒、最慢 1.45 秒。” 演示前先问一题预热即可避免。",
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
        "“其中 5 条是人工整理的核心故障案例，560 条通用船机知识和 80 条电气知识是按统一模板规则构造的；真实手册的自动抽取还没有完成，报告里已经如实注明。”",
    ),
    (
        "评委问“后端真的是 Java 吗，还在用 Python 吗”",
        "“当前默认后端是 Java 17 加 Spring Boot，运行时不会导入或调用 Python。Python 只用于模型下载与 ONNX 导出、旧版对照和 HTTP 评测客户端。”",
    ),
    (
        "评委临时让“再问一个别的设备”",
        "推荐顺序：①“发电机定子绕组绝缘电阻偏低是什么原因”（应命中 KB-200010）；②“转舵时舵机液压压力周期性波动”（应命中 KB-00306）；③“主机单缸排气温度高于其他缸35度”（应命中 KB-00217）。这三题都在 74 题里且实测命中，答完就回到参考来源，不做过多延伸。",
    ),
    (
        "评委追问“有没有答错的题”",
        "“报告里保留了两条边界失败：增压器效率下降导致排温高被归到了增压器条目，操舵时油压忽高忽低被归到了滑油条目。我们保留失败样本，后续会补同义别名和负样本。”",
    ),
]


PITFALLS = [
    "不要用双击 index.html 的方式演示。前端必须通过 http://127.0.0.1:4173 访问 Java 后端；一旦看到“离线模式 · 内置知识”，就不要把它当作正式 RAG 演示继续讲。",
    "诊断问答固定用“滑油压力异常”这张卡。回答卡片底部的安全提醒目前是围绕滑油压力写的固定文案；液压、电气放到“知识图谱”页展示更稳妥。临时加问其他题目后，也不要逐个点评页面底部的安全提示。",
    "“生成维修工单”目前生成的是“主机滑油压力异常维修工单”，所以先问滑油题，再点它；顺序反过来，工单标题会和问题不匹配。",
        "只有“导出答案”会真实下载 Markdown 文件。知识目录导出、监测数据导出、报告批量导出、下载报告、知识导入、数据源同步等按钮目前只是提示或演示入口，不要对着评委说“已经下载 / 解析完成”。",
    "如果临时切过检索引擎（例如切到“关键词匹配”），演示完要切回默认的“语义向量（bge-small-zh）”并保存；不要改接口地址、模型名称和 API Key。",
    "所有阶段的数字口径保持一致：97.3%、97.1%、Recall@5 100% 都是内部自动回归结果；645 条知识中只有 5 条是人工核心案例。",
]


REFERENCE_HEADERS = ["项目", "数字或说法", "口径与备注"]
REFERENCE_ROWS = [
    ("知识条目", "645 条", "5 条人工核心 + 560 条通用船机规则构造 + 80 条电气规则构造"),
    ("图谱规模", "1,096 个实体、7,248 条关系", "六类实体、五类关系；赛题要求 ≥500 实体、≥80 关系"),
    ("图谱入口", "6 条", "主机滑油、主机排温、舵机液压、海水冷却、增压器振动、发电机定子绝缘"),
    ("后端", "Java 17 + Spring Boot 3.4.5", "运行时不导入、不调用 Python；Python 仅模型准备、旧版对照、HTTP 评测客户端"),
    ("语义向量", "BAAI/bge-small-zh-v1.5（ONNX）", "ONNX Runtime Java 1.20.0 本地加载，向量 512 维"),
    ("生成模型", "Qwen2.5-0.5B-Instruct GGUF Q4_K_M", "参数 0.49B，低于 7B 上限；Apache-2.0；llama.cpp Java 绑定（de.kherud:llama 4.2.0）；只写一句结论"),
    ("检索融合", "semantic + 0.025 × keyword + 0.08 × graph", "三路分数融合，取 Top-10 证据；仅 Top-1 过阈值时调用生成模型"),
    ("内部 74 题回归", "68 正例 + 6 负例", "Recall@5 100%；自动口径解答准确率 97.3%（72/74）；Top-1 精确匹配 97.1%（66/68）；非领域拒绝率 100%"),
    ("响应与资源", "平均 532.2 ms；P95 1,336.6 ms；最大 1,450.8 ms", "启动约 6 秒（实测 5.9 秒）；工作集约 921 MB；私有提交约 1,357 MB；模型缓存约 742.5 MB"),
    ("评测口径", "内部自动回归，非专家盲评", "专家评测记录表 74 行、专家判定栏留空，由真实领域专家独立填写；测试报告保留 2 条边界失败题"),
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
    """禁止单行跨页；表头行在跨页时自动重复。"""
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)
    if is_header:
        tbl_header = OxmlElement("w:tblHeader")
        tr_pr.append(tbl_header)


def add_table(doc, headers, rows, widths, header_size=10, body_size=9.5):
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
            if index == 0 and len(str(value)) <= 16:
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
        paragraph.paragraph_format.space_before = Pt(13)
        paragraph.paragraph_format.space_after = Pt(5)
    else:
        set_run_font(run, "微软雅黑", 12, True, TEXT)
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


def add_segment(doc, segment):
    heading = doc.add_paragraph()
    heading.paragraph_format.space_before = Pt(9)
    heading.paragraph_format.space_after = Pt(3)
    heading.paragraph_format.line_spacing = 1.1
    heading.paragraph_format.keep_with_next = True
    time_run = heading.add_run(segment["time"] + "　")
    set_run_font(time_run, "微软雅黑", 11.5, True, TEAL)
    title_run = heading.add_run(segment["title"])
    set_run_font(title_run, "微软雅黑", 12.2, True, NAVY)

    op = doc.add_paragraph()
    op.paragraph_format.left_indent = Cm(0.15)
    op.paragraph_format.space_before = Pt(2)
    op.paragraph_format.space_after = Pt(2)
    op.paragraph_format.line_spacing = 1.2
    op.paragraph_format.keep_with_next = True
    op.paragraph_format.keep_together = True
    shade_paragraph(op, "F2F6FA")
    label = op.add_run("【操作】")
    set_run_font(label, "微软雅黑", 10, True, AMBER)
    run = op.add_run(segment["op"])
    set_run_font(run, "微软雅黑", 10, False, "445063")

    speech = doc.add_paragraph()
    speech.paragraph_format.left_indent = Cm(0.15)
    speech.paragraph_format.space_before = Pt(3)
    speech.paragraph_format.space_after = Pt(3)
    speech.paragraph_format.line_spacing = 1.36
    speech.paragraph_format.keep_with_next = True
    speech.paragraph_format.keep_together = True
    label = speech.add_run("【口播】")
    set_run_font(label, "微软雅黑", 10.5, True, NAVY)
    run = speech.add_run(segment["speech"])
    set_run_font(run, "微软雅黑", 11.5, False, "111827")

    screen = doc.add_paragraph()
    screen.paragraph_format.left_indent = Cm(0.15)
    screen.paragraph_format.space_before = Pt(2)
    screen.paragraph_format.space_after = Pt(4)
    screen.paragraph_format.line_spacing = 1.2
    screen.paragraph_format.keep_together = True
    shade_paragraph(screen, "F1FAF8")
    label = screen.add_run("【画面】")
    set_run_font(label, "微软雅黑", 9.5, True, TEAL)
    run = screen.add_run(segment["screen"])
    set_run_font(run, "微软雅黑", 9.5, False, MUTED)


def add_bullets(doc, items, size=10.5):
    for index, item in enumerate(items, start=1):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.55)
        paragraph.paragraph_format.first_line_indent = Cm(-0.45)
        paragraph.paragraph_format.space_before = Pt(1)
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.paragraph_format.line_spacing = 1.28
        marker = paragraph.add_run(f"{index}. ")
        set_run_font(marker, "微软雅黑", size, True, NAVY)
        run = paragraph.add_run(item)
        set_run_font(run, "微软雅黑", size, False, TEXT)


def add_page_number_footer(section):
    footer_paragraph = section.footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_paragraph.add_run("船擎智检项目组 · 演示讲解文稿　　")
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
    subtitle_paragraph.paragraph_format.space_after = Pt(10)
    subtitle_run = subtitle_paragraph.add_run(SUBTITLE)
    set_run_font(subtitle_run, "微软雅黑", 11, False, MUTED)

    intro = add_body(doc, INTRO, size=10.8, color=TEXT, space_after=5, line_spacing=1.32)

    add_heading(doc, "一、先看：演示主线与三个版本", 1)
    add_body(doc, OVERVIEW_NOTE)
    add_table(doc, OVERVIEW_HEADERS, OVERVIEW_ROWS, [1.25, 4.5, 8.4, 3.75])

    doc.add_page_break()
    add_heading(doc, "二、演示前检查清单（提前 5–10 分钟）", 1)
    add_table(doc, PREFLIGHT_HEADERS, PREFLIGHT_ROWS, [2.55, 8.3, 7.05])
    add_body(doc, PREFLIGHT_NOTE, size=10.5, color=AMBER)

    add_heading(doc, "三、" + THREE_MIN_TITLE, 1)
    note_paragraph = add_body(doc, THREE_MIN_NOTE, size=10.5, color=MUTED)
    note_paragraph.paragraph_format.keep_with_next = True
    for segment in THREE_MIN:
        add_segment(doc, segment)

    add_heading(doc, "四、" + SIX_MIN_TITLE, 1)
    note_paragraph = add_body(doc, SIX_MIN_NOTE, size=10.5, color=MUTED)
    note_paragraph.paragraph_format.keep_with_next = True
    for segment in SIX_MIN:
        add_segment(doc, segment)

    add_heading(doc, "五、60 秒应急版", 1)
    note_paragraph = add_body(doc, SIXTY_NOTE, size=10.5, color=MUTED)
    note_paragraph.paragraph_format.keep_with_next = True
    block = doc.add_paragraph()
    block.paragraph_format.left_indent = Cm(0.15)
    block.paragraph_format.space_before = Pt(4)
    block.paragraph_format.space_after = Pt(4)
    block.paragraph_format.line_spacing = 1.36
    block.paragraph_format.keep_together = True
    shade_paragraph(block, "F2F6FA")
    label = block.add_run("【口播】")
    set_run_font(label, "微软雅黑", 10.5, True, NAVY)
    run = block.add_run(SIXTY_TEXT)
    set_run_font(run, "微软雅黑", 11.5, False, "111827")

    add_heading(doc, "六、现场应急：出现状况时怎么接", 1)
    add_table(doc, EMERGENCY_HEADERS, EMERGENCY_ROWS, [4.25, 13.65])

    add_heading(doc, "七、演示时不要踩的坑", 1)
    add_bullets(doc, PITFALLS)

    add_heading(doc, "八、关键数据口径速查", 1)
    add_body(doc, "答辩现场只需要记住下面这张表。数字不必每个都念，但被问到时必须说清口径。", size=10.5, color=MUTED)
    add_table(doc, REFERENCE_HEADERS, REFERENCE_ROWS, [2.75, 5.15, 10.0], body_size=9.2)

    add_heading(doc, "附：3 分钟版纯口播连读（便于提词器或配音）", 1)
    add_body(
        doc,
        "下面把 3 分钟版六段口播按顺序连在一起，不含操作和画面提示。录制视频配音或放进提词器时直接用这一段。",
        size=10.5,
        color=MUTED,
    )
    for index, segment in enumerate(THREE_MIN, start=1):
        paragraph = add_body(doc, segment["speech"], size=11.3, color="111827", space_after=4, line_spacing=1.36)
        paragraph.paragraph_format.keep_together = True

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


def md_segments(segments) -> str:
    parts = []
    for segment in segments:
        parts.append(f"### {segment['time']}　{segment['title']}\n")
        parts.append(f"> **【操作】** {segment['op']}\n>")
        parts.append(f"> **【口播】** {segment['speech']}\n>")
        parts.append(f"> **【画面】** {segment['screen']}\n")
    return "\n".join(parts)


def build_markdown() -> None:
    lines = [f"# {TITLE}", "", f"*{SUBTITLE}*", "", INTRO, ""]
    lines += ["## 一、先看：演示主线与三个版本", "", OVERVIEW_NOTE, "", md_table(OVERVIEW_HEADERS, OVERVIEW_ROWS), ""]
    lines += ["## 二、演示前检查清单（提前 5–10 分钟）", "", md_table(PREFLIGHT_HEADERS, PREFLIGHT_ROWS), "", f"> {PREFLIGHT_NOTE}", ""]
    lines += [f"## 三、{THREE_MIN_TITLE}", "", THREE_MIN_NOTE, "", md_segments(THREE_MIN)]
    lines += [f"## 四、{SIX_MIN_TITLE}", "", SIX_MIN_NOTE, "", md_segments(SIX_MIN)]
    lines += ["## 五、60 秒应急版", "", SIXTY_NOTE, "", f"> **【口播】** {SIXTY_TEXT}", ""]
    lines += ["## 六、现场应急：出现状况时怎么接", "", md_table(EMERGENCY_HEADERS, EMERGENCY_ROWS), ""]
    lines += ["## 七、演示时不要踩的坑", ""]
    lines += [f"{index}. {item}" for index, item in enumerate(PITFALLS, start=1)]
    lines += ["", "## 八、关键数据口径速查", "", "答辩现场只需要记住下面这张表。数字不必每个都念，但被问到时必须说清口径。", "", md_table(REFERENCE_HEADERS, REFERENCE_ROWS), ""]
    lines += ["## 附：3 分钟版纯口播连读（便于提词器或配音）", "", "下面把 3 分钟版六段口播按顺序连在一起，不含操作和画面提示。录制视频配音或放进提词器时直接用这一段。", ""]
    for segment in THREE_MIN:
        lines += [segment["speech"], ""]
    MD_PATH.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    print(f"saved: {MD_PATH}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_docx()
    build_markdown()


if __name__ == "__main__":
    main()
