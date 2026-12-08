# 参考资料

- 开源知识图谱构建工具：Neo4j 官方文档
  https://neo4j.com/docs/

- RAG 技术实践：LangChain 官方教程
  https://python.langchain.com/docs/get_started/introduction

- 船舶工程参考资料：《船舶电气设备维护与修理》（人民交通出版社）

- 评估指标参考：信息检索领域标准指标（Precision@k、MRR、NDCG）

本项目中的使用位置：

- Neo4j：`backend/graph_store.py` 负责实体关系图的构建与写入，`backend/graph_test.py` 负责连通性与规模校验。
- LangChain：`backend/qa_chain.py` 用 LangChain Runnable 编排“检索 → 工况 → 答案生成”。
- 检索评估：`backend/evaluate.py` 计算 Precision@k、MRR、NDCG@k、精确匹配 Top-1 准确率和延迟分布。
