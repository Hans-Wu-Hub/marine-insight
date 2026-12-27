# 船擎智检 Java 后端

这是当前默认后端，原有前端HTML、CSS、JavaScript不改。运行时不导入或启动Python，也不通过HTTP调用Python服务。

## 技术栈

| 功能 | Java实现 |
| --- | --- |
| Web与JSON API | Java 17、Spring Boot 3.4.5、嵌入式Tomcat |
| 中文语义向量 | com.microsoft.onnxruntime:onnxruntime 1.20.0加载bge-small-zh-v1.5 ONNX |
| 本地生成 | de.kherud:llama 4.2.0，llama.cpp JNI加载同源Qwen2.5-0.5B-Instruct GGUF Q4_K_M |
| 知识图谱 | Java本体构建、结构检索评分、子图；Neo4j Java Driver 5.26.2可选同步 |
| 遥测 | Java HttpClient、定时轮询、UCI数据适配 |
| 测试 | JUnit 5、Spring Boot Test |

## 构建

~~~powershell
cd E:\Project\java-backend
mvn -DskipTests package
~~~

产物为target/marine-insight-java.jar。首次Maven构建需联网下载依赖，之后可离线构建。

## 模型准备

联网电脑准备Java使用的模型：

~~~powershell
cd E:\Project
python -m tools.download_models
python -m tools.build_model_manifest
~~~

该Python工具只用于模型下载和格式导出，不属于后端运行时。Java后端实际读取：

- ~/.cache/modelscope/models/BAAI--bge-small-zh-v1.5/snapshots/master/onnx/model.onnx 与vocab.txt。
- ~/.cache/modelscope/models/Qwen--Qwen2.5-0.5B-Instruct-GGUF/snapshots/master/qwen2.5-0.5b-instruct-q4_k_m.gguf。

可用MARINE_EMBEDDING_MODEL_PATH或MARINE_EMBEDDING_ONNX_PATH、MARINE_LOCAL_LLM_GGUF_PATH指定位置。模型与推理引擎不放入Git仓库。

## 启动

~~~powershell
cd E:\Project\java-backend
$env:PORT="4173"
java "-Dfile.encoding=UTF-8" -jar target\marine-insight-java.jar
~~~

或者从仓库根目录运行：

~~~powershell
.\start.ps1
~~~

打开 http://127.0.0.1:4173 。首次加载和预热本地Qwen与ONNX约6秒。

## API

与旧后端保持相同路径和语义：/api/health、/api/query、/api/knowledge、/api/knowledge/{id}、/api/graph/stats、/api/graph/ontology、/api/graph/subgraph/{id}、/api/monitoring、/api/sensors、/api/sensors/refresh、/api/sensors/ingest、/api/settings、/api/rebuild-index。

/api/query返回matched_id、assessment、causes、actions、sources、retrieved三路证据、model_provider=local、retriever=hybrid及elapsed_ms。

## 测试

~~~powershell
mvn -q test
~~~

JUnit覆盖健康检查、知识与图谱契约、本地Qwen三路问答、电气问题、非领域拒答、监测刷新和设置接口。

启动Java服务后可在仓库根目录运行：

~~~powershell
python -m tools.evaluate_java_backend --base-url http://127.0.0.1:4173
~~~

该脚本只是HTTP测试客户端。最新Java后端内部回归结果见data/java_evaluation_results.json：74题、Recall@5 100%、自动解答准确率97.3%、Top-1 97.1%，平均值约0.53秒、最大约1.45秒。自动结果不替代领域专家盲评。

## Python旧版

仓库backend目录是原始Python原型，保留用于对照、旧报告复现和模型准备工具兼容，不再是start.ps1、Dockerfile或前端演示的默认后端。
