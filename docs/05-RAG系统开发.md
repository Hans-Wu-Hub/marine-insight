# 05 RAG系统开发（Java后端）

## 处理流程

Java 17 Spring Boot接收POST /api/query，QaService调用RetrieverService一次完成三路检索：

1. KeywordRetriever计算规范关键词与关键故障组合分。
2. OnnxEmbeddingService用BertTokenizer编码，ONNX Runtime Java运行bge-small-zh-v1.5，取CLS向量并L2归一，与645条文档向量点积。
3. OntologyService.retrievalScores根据本体中的现象、设备、部件、原因、步骤、注意事项名称计算结构分并归一。
4. 融合分 = semantic + 0.025×keyword + 0.08×graph，排序返回Top-10。
5. 仅排名第一且通过阈值时进入LocalLlamaService；否则返回信息不足、不调用生成模型。
6. llama.cpp Java绑定用Qwen2.5-0.5B-Instruct GGUF Q4_K_M和Qwen聊天模板生成一句简短结论，温度0、TopK1、最大28 token。
7. QaService回填原始知识的原因、步骤、症状、来源、传感器工况和三路证据，计算elapsed_ms。

## Java类

- web/ApiController：REST接口。
- rag/QaService：RAG编排。
- retrieval/RetrieverService、KeywordRetriever：三路融合。
- ml/BertTokenizer、OnnxEmbeddingService：ONNX语义向量。
- ml/LocalLlamaService：GGUF加载、提示词、推理锁、LRU缓存与预热。
- graph/OntologyService：结构检索与图谱。
- sensor/SensorService：实时工况。

## 离线与证据

bge ONNX与Qwen GGUF均本地读取。生成模型只接收命中知识，禁止补充知识外事实；原因和步骤直接来自结构化知识条目。Python旧版只作对照，不参与Java运行。

Java实测74题Recall@5 100%、自动解答准确率97.3%、Top-1 97.1%，平均532ms、最大1451ms。报告中的自动口径不是专家评分。
