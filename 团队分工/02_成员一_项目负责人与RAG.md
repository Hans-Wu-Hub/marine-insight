# 成员一：项目负责人、Java RAG与后端架构

## 负责目标

统筹项目并把原Python问答后端完整重写为Java，保持现有前端和API行为不变。你负责Spring Boot入口、三路检索、ONNX向量、llama.cpp本地生成、问答编排和接口契约。

## 主责Java文件

- java-backend/pom.xml、application.properties、MarineInsightApplication.java。
- config/AppPaths.java、SettingsService.java、WebConfig.java。
- web/ApiController.java、StaticController.java。
- retrieval/KeywordRetriever.java、RetrieverService.java。
- ml/BertTokenizer.java、OnnxEmbeddingService.java、LocalLlamaService.java。
- rag/QaService.java。

## 具体职责

1. 保持 /api/query 等接口字段与前端兼容。
2. 使用ONNX Runtime Java运行bge-small-zh-v1.5，CLS池化并L2归一。
3. 使用llama.cpp Java绑定运行Qwen2.5-0.5B-Instruct GGUF Q4_K_M，只依据命中知识生成。
4. 融合semantic、keyword、graph三路分数，返回Top-10及各分项。
5. 处理本地模型缓存、启动预热、并发推理锁、超时和模板回退。
6. 确认Java运行时不导入Python、不调用Python服务；Python仅作模型准备和旧版对照。

## 验收

- mvn -q test通过；/api/query返回model_provider=local、retriever=hybrid、retrieval_fusion=semantic+keyword+knowledge_graph。
- Java后端74题内部回归：Recall@5 100%、自动解答准确率97.3%、Top-1 97.1%、最大1450.8ms。
- 任意接口变更同步成员二、三、四、五。
