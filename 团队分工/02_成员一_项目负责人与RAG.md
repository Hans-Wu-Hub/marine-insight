# 成员一：项目负责人、RAG与后端架构

## 负责目标

保证原型整体可集成，负责从用户问题到检索、证据、生成和接口返回的完整后端主链路，同时承担进度协调和接口变更裁决。

## 主责文件

- backend/app.py：Flask路由、静态页面、问答与图谱接口。
- backend/qa_chain.py：LangChain编排、Top-10证据、原因步骤回填。
- backend/vector_store.py：语义、关键词、图谱结构三路融合。
- backend/local_llm.py：Qwen2.5-0.5B-Instruct本地加载、提示词和推理。
- backend/retrieval.py：纯关键词匹配。
- backend/settings.py：检索、模型和传感器设置。

## 具体工作

1. 维护 /api/health、/api/query、/api/knowledge、/api/settings 等接口返回格式。
2. 融合 semantic_score、keyword_score、graph_score，输出 Top-10 证据和分项得分。
3. 保证本地模型只接收排名第一且通过阈值的知识，不让模型自由补充知识外事实。
4. 结构化原因、步骤、来源从知识条目回填，返回 model_provider、retriever、elapsed_ms、retrieval_fusion。
5. 检查启动预热、单轮延迟、内存和离线状态，与成员四共同分析失败题。
6. 负责成员的接口协调和代码合并，成员五发布前确认版本号。

## 与其他人接口

- 接收成员二提供的 KNOWLEDGE、ontology.retrieval_scores 与 sensor_store。
- 向成员三提供 /api/query、/api/graph、/api/monitoring 的JSON结构。
- 向成员四提供可重复运行的问答流程与接口状态。
- 向成员五提供模型环境变量、依赖版本与启动说明。

## 验收命令与标准

~~~powershell
python -m backend.smoke_test
python -m backend.evaluate
~~~

- /api/query 返回 matched_id、model_provider=local、retriever=hybrid。
- retrieved 证据同时含 semantic_score、keyword_score、graph_score。
- 当前内部回归：Recall@5 100%、自动口径解答准确率97.3%、最大响应约2.11秒。
- 以上是内部自动回归，不将成员四生成的结果改写成官方或专家结论。
