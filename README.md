# 船擎智检

面向船舶装备故障诊断的智能问答与运维决策系统。

## 运行

### 本地运行

先安装后端依赖（Flask、requests），然后启动服务：

```powershell
python -m pip install -r backend/requirements.txt
python -m backend.app
```

然后访问 `http://127.0.0.1:4173`。

也可以使用一键启动脚本：

```powershell
.\start.ps1
```

服务会同时托管前端页面和 `/api` 接口。也可以直接用浏览器打开 `index.html`，
页面会自动尝试连接 `http://127.0.0.1:4173` 的诊断服务。

### Docker 运行

```powershell
docker compose up --build -d
```

访问 `http://127.0.0.1:4173`。需要额外启动 Qdrant 服务时：

```powershell
$env:MARINE_RETRIEVER = "qdrant"
$env:QDRANT_URL = "http://qdrant:6333"
docker compose --profile qdrant up --build -d
```

国内网络构建较慢时，可改用镜像源：

```powershell
$env:PIP_INDEX_URL = "https://pypi.tuna.tsinghua.edu.cn/simple"
docker compose build --build-arg PIP_INDEX_URL=$env:PIP_INDEX_URL
```

## 接入大模型（可选）

默认使用内置模板生成回答。可在系统设置页直接填写 OpenAI 兼容接口信息并保存，
也可以设置环境变量后重启：

```powershell
$env:MARINE_LLM_BASE_URL = "https://api.example.com/v1"
$env:MARINE_LLM_API_KEY = "sk-..."
$env:MARINE_LLM_MODEL = "gpt-4o-mini"
```

未配置时系统自动保持离线可用。若使用公网 API，请在提交材料中注明服务商与模型来源。

保存设置会写入 [data/settings.json](E:/Project/data/settings.json)，也可通过
`GET /api/settings` 与 `PUT /api/settings` 读写。

## 检索后端

默认使用本地中文语义模型（BAAI/bge-small-zh-v1.5）做稠密向量检索。
模型会优先从 ModelScope 下载，后续可从本地缓存加载。可通过环境变量切换：

```powershell
$env:MARINE_RETRIEVER = "semantic" # 默认，语义向量
# $env:MARINE_RETRIEVER = "tfidf"    # 本地 TF-IDF 回退
# $env:MARINE_RETRIEVER = "keyword"  # 纯关键词回退
# $env:MARINE_RETRIEVER = "qdrant"   # Qdrant 向量库
# $env:MARINE_EMBEDDING_MODEL_PATH = "C:\path\to\bge-small-zh-v1.5"
```

重建索引：

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:4173/api/rebuild-index
```

知识库由 5 条高可信核心案例与 560 条结构化船机知识组成（共 565 条），
可通过 `GET /api/knowledge?query=&category=&limit=&offset=` 分页检索。

## 知识图谱

默认使用内存 networkx 图，也可接入 Neo4j：

```powershell
$env:NEO4J_URI = "bolt://localhost:7687"
$env:NEO4J_USER = "neo4j"
$env:NEO4J_PASSWORD = "password"
python -m backend.graph_test
```

图谱规模：693 个实体、1695 条关系，满足实体数 ≥500、关系数 ≥80 的要求。

### Qdrant

切换为 `qdrant` 后，系统默认使用本地持久化的 Qdrant 索引（`data/qdrant_local`），
无需额外服务。接入外部 Qdrant 时配置：

```powershell
$env:QDRANT_URL = "http://127.0.0.1:6333"
$env:QDRANT_API_KEY = "optional"
$env:QDRANT_COLLECTION = "marine_knowledge"
```

## 传感器数据

默认读取 [data/sensor_snapshot.json](E:/Project/data/sensor_snapshot.json) 中的工况快照，
并在刷新时模拟缓慢漂移。接入真实船端数据时设置：

```powershell
$env:MARINE_SENSOR_URL = "http://ship-edge:8080/api/telemetry"
$env:MARINE_SENSOR_TOKEN = "可选令牌"
$env:MARINE_SENSOR_INTERVAL = "10"
```

接口约定返回 `{"vessel": "...", "metrics": [{"id", "name", "unit", "value", "min", "max", "baseline"}]}`。
刷新接口：`POST /api/sensors/refresh`。

也支持边缘节点主动推送：

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:4173/api/sensors/ingest `
  -ContentType 'application/json' `
  -Body '{"vessel":"远海轮","source":"edge-push","metrics":[{"id":"me-lube-pressure","name":"主机滑油压力","unit":"MPa","value":0.17,"min":0.22,"max":0.45}]}'
```

### UCI 船用推进装置公开数据集

已接入 UCI Naval Propulsion Plants 数据集作为外部真实数据源：

```powershell
$env:MARINE_SENSOR_URL = "uci://naval-propulsion"
python -m backend.app
```

系统会按顺序读取 18 个燃气轮机推进装置测点，包括航速、轴扭矩、转速、
高压涡轮温度压力、压气机参数、燃油流量和性能衰减系数。监测页会展示前四路工况，
诊断问答会引用该数据源。

需要联调时，可先启动本地遥测模拟器：

```powershell
python -m tools.telemetry_simulator
```

然后把 `MARINE_SENSOR_URL` 指向 `http://127.0.0.1:8080/api/telemetry`。

## 评测

运行本地回归评测，统计 Top-1 命中率与平均响应时间：

```powershell
python -m backend.smoke_test
python -m backend.evaluate
```

评测集含 66 条故障描述（含 6 条非领域负例），输出精确匹配 Top-1、Precision@k、
MRR、NDCG@k、非领域拒绝率和延迟分布。

端到端联调：

```powershell
python -m backend.integration_test
python -m backend.load_test
```

第一个脚本启动遥测模拟器，验证“传感器接入 → 诊断问答 → 实时工况依据”整条链路；
第二个脚本模拟 100 个请求、10 并发，输出成功率、吞吐和延迟分位数。

一键执行全部检查：

```powershell
.\run_checks.ps1
```

推送代码到 GitHub 后，[.github/workflows/ci.yml](E:/Project/.github/workflows/ci.yml)
会自动运行测试并构建 Docker 镜像。

完整的赛题对照见 [PROJECT_STATUS.md](E:/Project/PROJECT_STATUS.md)。
参考资料见 [REFERENCES.md](E:/Project/REFERENCES.md)。
交付文档见 [docs](E:/Project/docs)。

提交材料：

- 项目概要：[项目概要介绍.md](E:/Project/docs/项目概要介绍.md)
- 项目 PPT：[船擎智检_项目简介.pptx](E:/Project/deliverables/船擎智检_项目简介.pptx)
- 演示视频：[船擎智检_项目演示视频.mp4](E:/Project/deliverables/船擎智检_项目演示视频.mp4)
- 可执行程序：[MarineInsight.exe](E:/Project/deliverables/MarineInsight.exe)
- 测试报告：[测试报告.md](E:/Project/deliverables/测试报告.md)
- 完整压缩包：[船擎智检_提交包_full.zip](E:/Project/deliverables/船擎智检_提交包_full.zip)

## 已实现

- 智能故障问答：TF-IDF 向量检索 + 前端对话，展示原因排序、置信度、判断依据、处置步骤和参考来源。
- 故障知识库：支持关键词搜索、分类筛选与知识详情查看。
- 设备监测：展示设备实时状态、异常事件和可切换的趋势图。
- 诊断报告：支持报告筛选、预览、新建和从诊断结果生成维修工单。
- 数据与知识源：展示文档、历史案例和传感器数据接入状态。
- 系统设置：提供模型、检索、安全策略与告警阈值配置。
- 响应式布局：适配桌面、平板与手机。
- 后端 API：`/api/health`、`/api/query`、`/api/knowledge`、`/api/monitoring`、`/api/sensors`、`/api/sensors/refresh`、`/api/settings`、`/api/rebuild-index`。

前端在诊断服务不可用时自动回退到浏览器内置知识，保证离线场景也能演示。
