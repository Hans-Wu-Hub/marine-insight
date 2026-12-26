# 05 RAG系统开发

## 检索

`backend/vector_store.py` 提供四类检索后端：

- semantic：bge-small-zh 语义向量 + 关键词加权
- tfidf：字符 n-gram TF-IDF 回退
- keyword：纯关键词匹配
- qdrant：本地持久化或外部 Qdrant 服务

## 生成

`backend/qa_chain.py` 使用 LangChain Runnable 编排：

1. 检索知识条目
2. 读取关联传感器实时工况
3. 以命中知识为唯一事实上下文，调用本地 Qwen2.5-0.5B-Instruct 生成简短结论
4. 从知识条目回填结构化原因、维修步骤、注意事项、来源编号与 Top-10 检索证据
5. 将完整答案保存到浏览器对话历史，支持重新打开和 Markdown 导出

## 离线能力

bge-small-zh-v1.5 与 Qwen2.5-0.5B-Instruct 均从本机缓存通过 local_files_only 加载，不调用外部服务。未使用公网 API，模型权重来源分别为 BAAI 与 Qwen，Qwen 许可为 Apache-2.0。仅当模型文件或推理依赖不可用时回退到结构化模板并明确标注 provider。
