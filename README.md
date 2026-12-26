# 船擎智检

面向船舶装备故障诊断的离线检索增强问答系统。系统覆盖主机、舵机液压、辅助设备、增压和电气系统，提供知识图谱、混合检索、本地生成、对话管理和测试报告。

## 快速运行

推荐 Python 3.11 至 3.13。首次部署时执行：

~~~powershell
python -m pip install -r backend/requirements.txt
python -m tools.download_models
python -m backend.app
~~~

服务启动后访问 http://127.0.0.1:4173 。也可以运行 .\start.ps1。

首次部署需要联网下载一次模型，之后模型从本机缓存加载。默认加载两个本地模型：

| 用途 | 模型 | 规模 | 许可 |
| --- | --- | --- | --- |
| 语义向量 | BAAI/bge-small-zh-v1.5 | 24M | MIT |
| 诊断生成 | Qwen/Qwen2.5-0.5B-Instruct | 0.49B | Apache-2.0 |

服务主进程启动时预热混合检索和本地生成模型，含长上下文预热推理实测约 18.1 秒后开始监听端口。可用环境变量调整：

~~~powershell
$env:MARINE_LOCAL_LLM_PATH = "D:\models\Qwen2.5-0.5B-Instruct"
$env:MARINE_EMBEDDING_MODEL_PATH = "D:\models\bge-small-zh-v1.5"
$env:MARINE_LLM_THREADS = "16"
$env:MARINE_LLM_DTYPE = "float32"
$env:MARINE_PRELOAD_LOCAL_LLM = "1"
~~~

权重目录不存在或模型加载失败时，问答会回退到结构化知识模板。若填写了 OpenAI 兼容接口，系统优先使用远端模型，否则默认使用本地 Qwen。

## 知识与图谱

知识库共 645 条，包含 5 条高可信核心案例、560 条通用船机故障知识和 80 条电气专用故障知识。数据文件：

- data/knowledge_units.jsonl：统一表示的知识单元，每行一条。
- data/knowledge_graph.json：本体实例快照。
- data/ontology_schema.json：六类实体和五类关系的机器可读定义。
- docs/知识体系与术语规范.md：本体、术语、抽取、清洗和标注规范。

本体包含 Equipment、Component、FaultPhenomenon、FaultCause、RepairStep、Precaution 六类实体。当前图谱有 1,096 个实体、7,248 条关系，覆盖主机、舵机液压、辅助设备、增压、电气五类装备。

默认使用与 Neo4j 相同的本体构建 NetworkX 内存图。接入 Neo4j 时设置：

~~~powershell
$env:NEO4J_URI = "bolt://localhost:7687"
$env:NEO4J_USER = "neo4j"
$env:NEO4J_PASSWORD = "password"
python -m backend.graph_test
~~~

后端会自动创建六类节点的唯一约束，并批量同步全部节点和关系。未配置 NEO4J_URI 时不需要数据库服务。已使用 Neo4j Community 5.26.2 实际内核完成 Bolt 导入验证，数据库内为 1,096 个节点、7,248 条关系并创建六个唯一约束，证据见 docs/Neo4j验证报告.md 与 data/neo4j_verification.json。

## 混合检索与生成

默认检索器把 bge-small-zh-v1.5 语义余弦分、规范化关键词命中分和故障图谱结构分融合，一次查询返回 Top-10 证据、三路分项得分和是否达到匹配阈值。图谱结构分由本体中的现象、设备、零部件、原因、步骤和注意事项名称计算，实际参与问答排序。生成流程只把排名第一且通过阈值的知识交给 Qwen，结构化原因、维修步骤和注意事项直接取自命中的知识条目，来源包含知识编号和手册或案例类别，避免模型脱离证据自由发挥。

可通过环境变量切换降级模式：

~~~powershell
$env:MARINE_RETRIEVER = "semantic" # 语义向量 + 关键词 + 图谱结构融合
$env:MARINE_RETRIEVER = "tfidf"    # 字符 n-gram 向量
$env:MARINE_RETRIEVER = "keyword"  # 纯关键词
$env:MARINE_RETRIEVER = "qdrant"   # Qdrant 向量 + 关键词
~~~

重建索引：POST /api/rebuild-index。

## 界面功能

- 智能诊断：自然语言输入、快捷故障问题、本地模型结论、原因排序、处置步骤、参考来源和检索证据。
- 历史对话：保存在浏览器本地存储，最多 50 组，可重新打开、新建和删除。
- 答案导出：将最近一轮答案、依据、检索证据和模型信息导出为 Markdown 文档。
- 知识图谱：选择主机、液压或电气条目，查看原因、维修步骤、零部件和注意事项之间的关系。
- 故障知识库、设备监测、诊断报告、数据源管理、系统设置：保留筛选、预览、监测曲线、报告新建和配置功能；报告状态可直接在列表中切换为草稿、跟进中或已完成，并保存在浏览器本地。

## 接口

| 接口 | 说明 |
| --- | --- |
| GET /api/health | 服务、检索器、图谱和本地模型状态 |
| POST /api/query | 混合检索、本地生成和证据回传 |
| GET /api/knowledge | 知识列表与筛选 |
| GET /api/graph/stats | 本体规模和类型统计 |
| GET /api/graph/ontology | 实体、关系定义 |
| GET /api/graph/subgraph/<id> | 某条故障知识的可视化子图 |
| GET /api/monitoring、/api/sensors | 工况与告警 |
| POST /api/sensors/refresh、/api/sensors/ingest | 刷新或推送船端数据 |
| GET、PUT /api/settings | 读取或保存运行时配置 |

## 测试与复现

~~~powershell
python -m backend.evaluate
python -m tools.export_test_report
python -m backend.smoke_test
python -m backend.integration_test
python -m backend.load_test
~~~

python -m tools.export_test_report 会重新运行完整问答链路，生成 deliverables/测试报告.md 和 data/evaluation_results.json。当前 74 条评测问题含 68 条正例与 6 条非领域负例，覆盖主机、液压、冷却、增压和电气；报告保留边界案例的失败记录。评测指标定义见 backend/evaluate.py，实测结果见交付目录中的测试报告。

## 数据与设置

工况默认读取 data/sensor_snapshot.json。外部遥测设置 MARINE_SENSOR_URL、MARINE_SENSOR_TOKEN、MARINE_SENSOR_INTERVAL，响应格式为包含 vessel 和 metrics 的 JSON。设置 MARINE_SENSOR_URL=uci://naval-propulsion 可读取 UCI 船用推进装置公开数据。

设置持久化到 data/settings.json，敏感字段通过 API 返回时会掩码。

## 交付物

- 项目概要：docs/项目概要介绍.md
- 项目详细方案：docs/项目详细方案.md
- 知识体系与术语规范：docs/知识体系与术语规范.md
- 数据来源与标注审计：docs/数据来源与标注审计说明.md、docs/03-实体抽取与关系标注.md
- Neo4j 实际运行验证：docs/Neo4j验证报告.md
- 离线部署与模型清单：docs/离线部署与模型清单.md、data/model_manifest.json
- 专家评测工具：docs/专家评测说明.md、deliverables/专家评测记录表.csv
- 源代码调用关系图与关键代码截图：docs/源代码调用关系图.png、docs/code_*.png
- 测试报告：deliverables/测试报告.md
- 项目 PPT：deliverables/船擎智检_项目简介.pptx
- 演示视频：deliverables/船擎智检_项目演示视频.mp4
- Windows 可执行程序：deliverables/MarineInsight.exe
- 完整压缩包：deliverables/船擎智检_提交包_full.zip

MarineInsight.exe 是轻量演示包，内置全部 645 条知识和图谱页面，使用关键词检索与结构化模板，便于在未安装 Python 的 Windows 电脑上双击运行。完整混合检索、本地开源生成模型及对话存储位于 Python 完整版中。模型权重约 1 GB，不写入 Git 仓库和源码压缩包，按上面的模型下载命令缓存到本机即可离线使用。

## 容器运行

docker compose up --build -d 可启动服务。容器内使用本地模型时，把宿主机的 ModelScope 缓存目录挂载到 /root/.cache/modelscope；未挂载时使用 TF-IDF/模板回退。Qdrant 可通过 docker compose --profile qdrant 启动。
