# 项目进度对照

| 赛题要求 | 当前实现 | 状态 |
| --- | --- | --- |
| 知识库规模（实体数 ≥ 500） | 5 条核心案例 + 560 条结构化知识，共 565 条 | 完成 |
| 知识检索能力 | 本地语义向量（bge-small-zh）+ TF-IDF 回退 + Qdrant | 完成 |
| 问答生成能力 | 内置模板；支持 OpenAI 兼容模型生成 | 可配置 |
| 自然语言处理 | Python + 语义检索 + 混合重排 | 完成 |
| 前后端开发 | Flask API + 原生 HTML/CSS/JS 单页应用 | 完成 |
| 系统集成 | 传感器接入层、设置 API、遥测模拟器 | 完成 |
| 部署 | Dockerfile + docker-compose（含可选 Qdrant） | 配置完成，待 Docker 机器验证 |
| 评测指标 | Top-1 准确率 100%（10 条回归），预热后平均响应约 20 ms | 通过 |
| 高并发 | Docker 内 gunicorn 双 worker，预留横向扩展 | 配置完成 |

## 一键检查

```powershell
python -m backend.smoke_test
python -m backend.evaluate
python -m backend.integration_test
```

当前未完成项仅剩：在有 Docker 的机器上执行镜像构建，以及将遥测模拟器替换为真实船端数据地址。
