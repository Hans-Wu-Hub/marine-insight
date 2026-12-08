# 项目进度对照

| 赛题要求 | 当前实现 | 状态 |
| --- | --- | --- |
| 知识图谱构建（Neo4j/GraphDB） | Neo4j 驱动接入 + 内存 networkx 回退，693 实体 / 1695 关系 | 完成 |
| 知识库规模（实体数 ≥ 500） | 5 条核心案例 + 560 条结构化知识，共 565 条 | 完成 |
| 知识检索能力 | 本地语义向量（bge-small-zh）+ TF-IDF 回退 + Qdrant | 完成 |
| 问答生成能力 | 内置模板；支持 OpenAI 兼容模型生成 | 可配置 |
| 自然语言处理 | Python + LangChain 编排 + 语义检索 + 混合重排 | 完成 |
| 前后端开发 | Flask API + 原生 HTML/CSS/JS 单页应用 | 完成 |
| 系统集成 | 传感器接入层、设置 API、遥测模拟器、Neo4j 图谱 | 完成 |
| 部署 | Dockerfile + docker-compose（含可选 Qdrant） | 配置完成，待 Docker 机器验证 |
| 评测指标 | 66 条回归：Top-1 87.9%、Top-3 90.9%、召回率 100%，平均 18ms / P95 24ms | 通过 |
| 并发能力 | 100 请求 / 10 并发：成功率 100%，37.4 req/s，P95 364ms | 通过 |
| 系统资源占用 | 启动约 3 秒，模型加载后内存约 583 MB | 通过 |
| 离线运行 | 模型本地缓存优先，默认模板无需外网 | 通过 |
| 高并发 | Docker 内 gunicorn 双 worker，预留横向扩展 | 配置完成 |

## 一键检查

```powershell
python -m backend.smoke_test
python -m backend.evaluate
python -m backend.integration_test
python -m backend.load_test
```

当前未完成项仅剩：在有 Docker 的机器上执行镜像构建，以及将遥测模拟器替换为真实船端数据地址。
