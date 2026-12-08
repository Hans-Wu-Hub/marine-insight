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
3. 模板生成诊断结论，或调用 OpenAI 兼容模型

## 离线能力

模型和知识均本地化，未配置外部服务时自动使用模板回答。
