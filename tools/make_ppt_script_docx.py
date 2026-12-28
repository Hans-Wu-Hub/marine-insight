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
SUBTITLE = "后端开发技术课设答辩 · PPT 逐页讲解 + 可选现场演示 · 配套《船擎智检_项目简介_Java版.pptx》"

NAVY = "1F3A5F"
TEXT = "202631"
MUTED = "555F6E"
AMBER = "8A5A00"
TEAL = "0F6B63"
GRID = "D9E1EA"


INTRO = (
    "这份文稿配合《船擎智检_项目简介_Java版.pptx》使用。新版 PPT 共 12 页，按后端开发技术课设答辩组织："
    "从需求指标、总体架构、数据模型、API 契约，到一次问答的后端链路、检索与生成实现、工程化、测试和性能。"
    "文稿把每页幻灯片直接插进来，每页下方给出【放映与操作】【口播】：前者是手上要做的事，后者可以直接照着念。"
    "第 6 页讲完请求链路后留了一个可选演示点：时间允许就切到浏览器做 90 秒演示，完成后回第 7 页继续；只看 PPT 就直接翻页。"
)

USAGE_NOTE = (
    "逐页完整讲完约 10 分钟；在第 6 页后插入 90 秒网页演示，总时长约 11 分半。若答辩限时 8 分钟或更短，"
    "按本页“时间不够怎么删”处理；只做书面答辩、不现场操作时，按 PPT 页码顺序讲即可。"
)

OVERVIEW_HEADERS = ["页码", "幻灯片主题", "配合的动作与要讲清的核心点", "建议时长"]
OVERVIEW_ROWS = [
    ("P1", "封面：船擎智检", "停封面：项目定位；本次从 Java 后端设计与实现角度汇报", "约 25 秒"),
    ("P2", "需求与实现指标", "指表格：图谱、召回、解答、响应、资源、离线逐项对应赛题", "约 35 秒"),
    ("P3", "总体架构与模块职责", "自上而下讲四层；17 个 Java 文件 / 8 个包；Controller 薄", "约 55 秒"),
    ("P4", "数据模型与存储设计", "左 JSONL 字段与索引；右六类实体、五类关系与知识构成", "约 55 秒"),
    ("P5", "API 设计与接口契约", "左端点表；右请求/响应字段与 400 / 404 错误契约", "约 55 秒"),
    ("P6", "一次问答的后端链路", "按 01–06 讲请求链路；可选：讲完切浏览器做 90 秒演示", "约 45 秒 + 可选 90 秒"),
    ("P7", "混合检索算法实现", "三路特征与融合公式；实测 1.7489 命中 KB-00184；阈值条件", "约 70 秒"),
    ("P8", "本地生成与受控输出", "Qwen 参数、生命周期与并发；证据边界与远程/本地/模板降级", "约 60 秒"),
    ("P9", "工程化设计", "六行表：分层、生命周期、并发、缓存、配置、降级容错", "约 55 秒"),
    ("P10", "测试设计与结果", "5 项 Spring Boot 集成测试 + 74 题 HTTP 回归；柱状图与口径", "约 50 秒"),
    ("P11", "性能、资源与离线部署", "四个大数字；三列：响应与生成、资源与交付、离线部署", "约 60 秒"),
    ("P12", "总结、不足与下一步", "已完成、如实边界、下一步；指右侧实际联调截图", "约 45 秒"),
]

CUT_NOTE = (
    "时间不够时按这个顺序删：第 3 页只讲四层名称与“17 文件 / 8 包”；第 4 页知识构成可留到问答；第 7 页保留融合公式与实测例，略过 Tokenizer 细节；"
    "第 9 页保留并发、缓存、降级三行；第 11 页只讲四个大数字与离线结论；第 12 页只讲已完成的边界与下一步。"
    "不要删：第 5 页 400 / 404 契约、第 6 页阈值与降级、第 8 页证据边界、第 10 页“内部自动回归、非专家盲评”。"
)

USAGE_BULLETS = [
    "逐页配合：先放幻灯片，再念【口播】；【放映与操作】是该页的手上动作。PPT 演示者视图的备注区也同步放入了每页口播。",
    "只讲 PPT：按 P1 到 P12 顺序翻页，完整约 10 分钟；答辩限时按上面的删减顺序处理。",
    "可选现场演示：第 6 页讲完问答链路后切到浏览器，按附录一的 90 秒精简版用滑油问题走一遍，完成后回 PPT 第 7 页继续。",
]


SLIDES = [
    {
        "num": 1,
        "time": "约 25 秒",
        "title": "封面：船擎智检",
        "action": "停在第 1 页封面，站定后再开口；先报项目名和本次从 Java 后端角度汇报。",
        "speech": "各位评委老师好，我们是船擎智检项目组。我们做的是船舶装备故障诊断智能问答系统，今天从后端开发的角度汇报：船员用一句话描述故障现象，Java 后端如何完成三路检索、受控生成、证据回填和离线部署。下面分十二个部分展开。",
        "image": "slide-01.png",
    },
    {
        "num": 2,
        "time": "约 35 秒",
        "title": "需求与实现指标",
        "action": "翻到第 2 页；按表格逐行指一下：图谱、检索、解答、精确匹配、响应、资源、离线、负例。",
        "speech": "先看需求与指标。图谱做到 1,096 个实体、7,248 条关系；74 题内部自动回归中，Recall@5 100%，自动口径解答准确率 97.3%，Top-1 精确匹配 97.1%，非领域拒绝率 100%；平均响应 532.2 毫秒，最大 1.45 秒，启动约 6 秒，内存约 921 MB，支持离线。指标是团队内部自动回归，不是专家盲评。",
        "image": "slide-02.png",
    },
    {
        "num": 3,
        "time": "约 55 秒",
        "title": "总体架构与模块职责",
        "action": "翻到第 3 页；沿四层架构从上往下讲：接入层 → 应用编排层 → 领域与检索层 → 数据与基础设施层。",
        "speech": "这一页是总体架构。接入层保持原前端七页，ApiController 提供 14 个 REST 接口。应用层由 QaService 负责问答编排、阈值判定、证据回填与降级，SensorService 负责遥测轮询和告警聚合。领域层是检索融合、语义向量、知识图谱和本地生成四个组件；底层是 KnowledgeRepository、SettingsService、GraphDatabaseService 与本地模型和缓存。主代码 17 个 Java 文件、8 个包，构造器注入解耦，Controller 不直接加载模型。",
        "image": "slide-03.png",
    },
    {
        "num": 4,
        "time": "约 55 秒",
        "title": "数据模型与存储设计",
        "action": "翻到第 4 页；先指左侧 JSONL 字段与 KnowledgeRepository，再指右侧实体计数表、五类关系和子图说明。",
        "speech": "数据层以知识单元为核心，knowledge_units.jsonl 一行一条，包含标题、设备、原因权重、处置步骤、注意事项和来源等字段。KnowledgeRepository 启动时全量读取 645 条，构建只读列表和 byId 索引，按编号查询是 O(1)。OntologyService 由同一批知识构建图谱，共六类实体、五类关系，节点按条目裁剪子图并可分批同步 Neo4j。六类实体共 1,096 个、关系 7,248 条。需要说明，645 条中只有 5 条人工核心，560 条通用船机和 80 条电气知识是规则构造的。",
        "image": "slide-04.png",
    },
    {
        "num": 5,
        "time": "约 55 秒",
        "title": "API 设计与接口契约",
        "action": "翻到第 5 页；先指左侧接口分组表，再指右侧请求示例和响应字段契约，最后念左下 400 / 404 错误处理。",
        "speech": "接口层采用 REST 风格、JSON 传输，共 14 个端点：核心是 POST /api/query，其他分知识、图谱、配置、遥测与健康检查。请求体只需 question 等字段；响应保留前端既有契约，同时返回匹配编号、原因步骤、来源、Top-10 三路证据、实时工况以及 model_provider、elapsed_ms。异常也更清晰：空 question 返回 400 和 question is required，不存在的知识 ID 返回 404 和 not found；设置读取时 API Key 会掩码。",
        "image": "slide-05.png",
    },
    {
        "num": 6,
        "time": "约 45 秒（可选现场演示 +90 秒）",
        "title": "核心流程：一次问答请求的后端链路",
        "action": "翻到第 6 页；按 01–06 依次指左侧步骤，再指右侧命中对象与未命中分支。",
        "speech": "一次问答请求先由 Controller 校验 question，空值直接 400；RetrieverService 一次计算关键词、语义、图谱三路分数，按融合分取 Top-10。融合分至少 0.32，且不能关键词为零又语义过低，否则直接拒答、不调用模型。命中 Top-1 后，按远程可选、本地 Qwen GGUF、知识库摘要模板的顺序生成；Java 回填原因、步骤、来源、实时工况、置信度和耗时，最后返回统一 JSON。",
        "note": "可选现场演示：按附录一《90 秒网页演示精简版》，用滑油问题把刚才的链路实际走一遍；完成后回 PPT 第 7 页。只讲 PPT 就直接翻到第 7 页。",
        "image": "slide-06.png",
    },
    {
        "num": 7,
        "time": "约 70 秒",
        "title": "混合检索算法实现",
        "action": "翻到第 7 页；按 01 关键词、02 语义、03 图谱三列讲，最后指融合公式与实测例。",
        "speech": "检索实现有三路。关键词规则来自 KeywordRetriever：命中词条加 4，领域词与标题匹配加 2，关键故障组合最高加 12。语义向量用 BertTokenizer 分词，最大长度 256，ONNX Runtime 运行 bge-small-zh-v1.5，取 CLS 的 512 维向量做 L2 归一，再与 645 条文档向量点积；文档向量有本地缓存，查询向量有 LRU 256。图谱结构分按现象、设备、零部件、原因、步骤的名称与二元组重合度计算，并按最高分归一。最终融合分等于 semantic 加 0.025 倍 keyword 加 0.08 倍 graph，取 Top-10。实测滑油题是 0.8689 加 0.8 加 0.08，等于 1.7489，Top-1 命中 KB-00184。",
        "image": "slide-07.png",
    },
    {
        "num": 8,
        "time": "约 60 秒",
        "title": "本地生成与受控输出",
        "action": "翻到第 8 页；左栏讲本地推理参数与资源管理，右栏讲证据边界与降级链，最后指底部结论句。",
        "speech": "本地生成用 LocalLlamaService。模型是 Qwen2.5-0.5B-Instruct 四位量化 GGUF，0.49B 参数，通过 llama.cpp 的 Java 绑定在 CPU 上运行，默认 12 线程、上下文 2048；采样温度 0、TopK 1、最多 28 个新 token，结果进入 LRU 256 缓存。模型启动加载一次并预热，生成 synchronized 保护。提示词要求只能使用给定知识，只回答最可能的一项原因，不超过 24 个汉字；原因、步骤、来源和置信度由 QaService 从知识条目回填。生成策略是远程可选、本地优先，失败回退知识库摘要模板，未命中不调用模型。",
        "image": "slide-08.png",
    },
    {
        "num": 9,
        "time": "约 55 秒",
        "title": "工程化设计：稳定性、资源与降级",
        "action": "翻到第 9 页；按表格六行依次讲：分层、生命周期、并发、缓存、配置、降级容错。",
        "speech": "工程实现上主要做了六件事：一是分层和构造器注入，17 个源文件、8 个包，Controller 不直接加载模型；二是模型启动时加载并预热、关闭时释放 native 资源，启动约 6 秒；三是并发保护，生成和 ONNX 推理 synchronized，设置与遥测快照同步访问；四是缓存，查询向量和生成结果都是 LRU 256，文档向量持久化；五是配置持久化与环境变量覆盖，读取设置时密钥掩码；六是多级降级，Neo4j 不可用回退内存本体，模型不可用回退模板，远端失败回退本地，空参 400、ID 不存在 404。",
        "image": "slide-09.png",
    },
    {
        "num": 10,
        "time": "约 50 秒",
        "title": "测试设计与结果",
        "action": "翻到第 10 页；先指左侧集成测试清单与 HTTP 回归设计，再指右侧柱状图和脚注口径。",
        "speech": "测试分两层：JUnit 5 加 Spring Boot Test 的随机端口集成测试共 5 项，覆盖健康检查、知识与图谱契约、本地 RAG 三路证据、电气命中与无关拒答、监测与设置接口。HTTP 回归 74 题：实际启动 JAR，逐题调用 /api/query，包含 68 道正例、6 道负例。结果 Recall@5 100%、自动口径解答准确率 97.3%、Top-1 精确匹配 97.1%、非领域拒绝率 100%。专家评测表 74 行、判定栏留空，报告保留两条边界失败题。",
        "image": "slide-10.png",
    },
    {
        "num": 11,
        "time": "约 60 秒",
        "title": "性能、资源与离线部署",
        "action": "翻到第 11 页；先指上方四个大数字，再按下方三列讲响应、资源、离线部署。",
        "speech": "性能与资源来自同一台 Windows 11 测试机，处理器 Intel Core Ultra 7 155H。74 题 HTTP 实测平均响应 532.2 毫秒，P95 1,336.6 毫秒，最大 1,450.8 毫秒；本地生成平均 545.5 毫秒、占比 100%。启动约 6 秒，工作集约 921 MB，私有提交约 1,357 MB，模型缓存约 742.5 MB，可执行 JAR 约 131 MB。部署用 Java 17 可执行 JAR，支持 start.ps1、java -jar 和 Dockerfile；bge 用 ONNX、Qwen 用 GGUF，运行时不调用 Python、不访问公网，Neo4j 可选并带内存回退。",
        "image": "slide-11.png",
    },
    {
        "num": 12,
        "time": "约 45 秒",
        "title": "总结、不足与下一步",
        "action": "翻到第 12 页；左栏依次讲已完成、如实边界、下一步，右栏指端到端联调截图，最后停在致谢。",
        "speech": "最后总结。已完成 Java 全链路后端：14 个接口、三路检索、本地生成、图谱与遥测，以及证据回填和多级降级；5 个集成测试和 74 题回归通过。不足也如实保留：645 条知识中仅 5 条人工核心，真实手册抽取未完成；97.3% 是内部自动口径，专家盲评待完成；报告保留两条边界失败题。下一步接入真实手册、补别名和负样本、组织专家盲评，并扩充装备类型与并发长稳测试。我的汇报到这里，谢谢各位老师。",
        "image": "slide-12.png",
    },
]


WEB_DEMO_TITLE = "附录一：第 6 页后可选——90 秒网页演示精简版"
WEB_DEMO_NOTE = (
    "适用场景：PPT 第 6 页讲完一次问答的后端链路后，用真实页面把请求链路走一遍。提前在浏览器打开 http://127.0.0.1:4173，"
    "并确认右上角显示“诊断服务已连接”。完成第 4 步后切回 PPT 第 7 页继续讲混合检索算法；只看 PPT 时整份附录可跳过。"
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
        "title": "返回 PPT 第 7 页",
        "op": "切换回 PowerPoint，翻到第 7 页“混合检索算法实现”。",
        "speech": "演示先到这里，我们回到 PPT 第 7 页看混合检索算法。",
        "screen": "切回 PowerPoint 放映窗口，确认当前页为第 7 页。",
    },
]


PREFLIGHT_HEADERS = ["检查项", "操作与通过标准", "不通过怎么办"]
PREFLIGHT_ROWS = [
    (
        "PPT 放映检查",
        "打开 船擎智检_项目简介_Java版.pptx，确认共 12 页；用演示者视图可以在备注区看到每页口播。提前测试翻页器或投影比例。",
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
        "提前录好一遍完整演示；PPT 第 12 页含实际诊断结果截图，必要时可直接指着 PPT 讲。",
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
        "这是浏览器没连上 Java 后端、走了前端内置知识回退。先把话接住：“现在浏览器没有连上本地服务，这一页先不往下讲了。”直接切到提前录好的演示视频或 PPT 第 12 页的截图，同时让队友重启 Java 后端。回退模式下的回答不能当作 RAG 结果讲。",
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
        "评委问“后端工作量体现在哪里”",
        "“主代码 17 个 Java 源文件、8 个包，覆盖 14 个 REST 接口、三路检索、ONNX 语义向量、llama.cpp 本地生成、图谱与遥测、配置与降级；另有 5 个 Spring Boot 集成测试和 74 题 HTTP 回归。”",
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

    add_heading(doc, "一、使用方法与时间控制", 1)
    add_body(doc, USAGE_NOTE, size=10.4, color=MUTED)
    add_bullets(doc, USAGE_BULLETS, size=10.3)
    add_body(doc, CUT_NOTE, size=10.0, color=AMBER, space_after=4)

    section2_heading = add_heading(doc, "二、12 页 PPT 动线一览", 1)
    section2_heading.paragraph_format.page_break_before = True
    add_table(doc, OVERVIEW_HEADERS, OVERVIEW_ROWS, [1.3, 2.85, 10.75, 2.9], header_size=9.2, body_size=8.4)
    add_body(doc, "逐页完整口播合计约 610 秒（约 10 分钟）；第 6 页后加 90 秒现场演示，合计约 11 分 40 秒。", size=10.0, color=MUTED, space_after=4)

    section3_heading = add_heading(doc, "三、PPT 逐页讲解（共 12 页，幻灯片已插入）", 1)
    section3_heading.paragraph_format.page_break_before = True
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
    lines += ["## 一、使用方法与时间控制", "", USAGE_NOTE, ""]
    lines += [f"{index}. {item}" for index, item in enumerate(USAGE_BULLETS, start=1)]
    lines += ["", f"> {CUT_NOTE}", ""]
    lines += ["## 二、12 页 PPT 动线一览", "", md_table(OVERVIEW_HEADERS, OVERVIEW_ROWS), "", "逐页完整口播合计约 610 秒（约 10 分钟）；第 6 页后加 90 秒现场演示，合计约 11 分 40 秒。", ""]
    lines += ["## 三、PPT 逐页讲解（共 12 页，幻灯片已插入）", "", "下面每一页先放 PPT 的原始幻灯片，再给放映操作和对应口播。", ""]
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
