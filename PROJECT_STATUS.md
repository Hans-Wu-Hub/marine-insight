# 赛题要求与Java后端实现对照

| 要求 | 当前Java实现 | 状态 |
| --- | --- | --- |
| 后端语言 | Java17、Spring Boot3.4.5；运行时不调用Python | 完成 |
| 前端不变 | 原HTML/CSS/JS七页、历史、导出、报告状态与图谱保留 | 完成 |
| 本体 | OntologyService六类实体、五类关系 | 完成 |
| 图谱规模 | 1,096实体、7,248关系 | 达标 |
| Neo4j | Java Driver可选同步；已验证Neo4j5.26.2与回退 | 完成 |
| 语义检索 | ONNX Runtime Java + bge-small-zh-v1.5 | 完成 |
| 关键词检索 | KeywordRetriever按原规则Java重写 | 完成 |
| 图谱检索 | OntologyService.retrievalScores三路融合 | 完成 |
| 开源生成模型 | llama.cpp Java绑定，Qwen2.5-0.5B-Instruct GGUF Q4_K_M | 完成 |
| 证据回填 | Java QaService返回原因、步骤、来源、工况、三路Top10 | 完成 |
| 向量/模型离线 | 本机ONNX与GGUF缓存，约742.5MB | 完成 |
| 单轮响应 | Java74题平均532ms，最大1451ms | 内部达标 |
| 启动 | Spring Boot+ONNX+llama.cpp约6秒 | 达标 |
| 内存 | 工作集约921MB、私有约1357MB | 达标 |
| 自动回归 | Recall@5 100%，解答97.3%，Top-1 97.1%，拒绝100% | 内部达标 |
| JUnit | 5个集成测试，mvn test通过 | 达标 |
| 专家评测 | 74题记录表空白待真实专家填写 | 待外部完成 |
| 成员分包 | 五包已改为Java主责源码、说明、学习文档、快照、归属表 | 完成 |
| 旧Python | backend保留legacy，只作对照与模型准备，默认运行不使用 | 已隔离 |
| 3分钟正式视频 | 旧短视频为Python阶段素材，需按Java版重新录制 | 待外部完成 |

完整Java验证数据见data/java_evaluation_results.json，测试报告见deliverables/测试报告.md，架构见java-backend/README.md。
