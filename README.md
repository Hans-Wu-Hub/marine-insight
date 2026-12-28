# 船擎智检

面向船舶装备故障诊断的离线RAG系统。当前默认后端已经用Java重写，前端页面、接口路径、知识数据和功能保持不变。

## 小组成员与分工

班级：**24 软工 03 班**

| 成员 | 姓名 | 学号 | 角色 | 主要分工 | 验收 / 交付 |
| --- | --- | --- | --- | --- | --- |
| 成员一 | 吴忧 | 20244350305 | 项目负责人、Java RAG 与后端架构 | Spring Boot API、QaService 问答编排、三路检索、ONNX bge、llama.cpp Qwen、接口协调 | JUnit 通过、本地 Qwen、三路证据、74 题回归 |
| 成员二 | 李浚加 | 20244350303 | Java 知识图谱与数据工程 | OntologyService、GraphDatabaseService、KnowledgeRepository、SensorService、UCI、数据本体 | 1,096 个实体、7,248 条关系；图谱子图与遥测 API |
| 成员三 | 邓荣祺 | 20244350309 | 前端与交互设计 | 保持原 HTML/CSS/JS 七个页面并与 Java API 联调；历史对话、答案导出、图谱 SVG、报告状态 | 所有页面与交互通过，保持原前端语言 |
| 成员四 | 李睿峰 | 20244350320 | Java 评测与质量保障 | JUnit 集成测试、74 题 HTTP 回归、延迟与资源测量、失败分析、专家盲评表 | 自动口径解答 97.3%、Top-1 97.1%、最大 1.45 秒 |
| 成员五 | 王晨屹 | 20244350332 | Java 部署、文档与展示 | Maven/JAR、JRE 17、Docker、模型清单、调用关系图、代码截图、文档与成员分包 | Java 启动可复现，材料同步 Java 版 |

默认后端为 `java-backend`，运行时不导入、不调用 Python。Python 只用于模型下载与 ONNX 导出、旧版对照和 HTTP 评测客户端。

## 当前架构

| 层级 | 当前实现 |
| --- | --- |
| 前端 | 原有原生HTML、CSS、JavaScript，未重写 |
| 后端 | Java 17、Spring Boot 3.4.5、Maven |
| 语义向量 | ONNX Runtime Java加载bge-small-zh-v1.5 ONNX |
| 本地生成 | llama.cpp Java绑定加载Qwen2.5-0.5B-Instruct-GGUF Q4_K_M |
| 图谱 | Java六类本体、三路结构检索评分、Neo4j Java Driver |
| 遥测 | Java HttpClient定时拉取、UCI适配、模拟与推送 |
| 测试 | JUnit 5与Spring Boot Test；74题HTTP回归数据 |

Java运行时不会导入Python，也不会调用Python问答服务。backend目录是旧Python原型，只作对照和模型准备参考，不再是默认启动后端。

## 快速启动Java后端

在解压后的项目根目录（包含 `start.ps1` 的目录）打开 PowerShell；已安装 Java 17、Maven 和模型缓存时可直接运行：

~~~powershell
.\start.ps1
~~~

脚本在JAR不存在时自动执行Maven构建，然后启动Java后端。也可以手动：

~~~powershell
cd java-backend
mvn -q -DskipTests package
$env:PORT="4173"
java "-Dfile.encoding=UTF-8" -jar target\marine-insight-java.jar
~~~

浏览器访问 http://127.0.0.1:4173 。启动日志应出现Spring Boot、Local Qwen GGUF ready和ONNX bge ready。实测启动约6秒。

## 离线模型准备

Java后端使用两个本地模型：

| 用途 | 模型 | 大小或规模 | 许可 |
| --- | --- | --- | --- |
| 向量 | BAAI/bge-small-zh-v1.5 ONNX | 约24M | MIT |
| 生成 | Qwen/Qwen2.5-0.5B-Instruct-GGUF Q4_K_M | 0.49B | Apache-2.0 |

联网环境首次准备：

~~~powershell
python -m tools.download_models
python -m tools.build_model_manifest
~~~

这里的Python只负责下载模型并将bge导出为ONNX，不参与后端运行。模型缓存约743MB，不写入Git。可用环境变量：

~~~powershell
$env:MARINE_EMBEDDING_MODEL_PATH="D:\models\bge-small-zh-v1.5"
$env:MARINE_EMBEDDING_ONNX_PATH="D:\models\bge-small-zh-v1.5\onnx\model.onnx"
$env:MARINE_LOCAL_LLM_GGUF_PATH="D:\models\qwen2.5-0.5b-instruct-q4_k_m.gguf"
$env:MARINE_LLM_THREADS="12"
~~~

模型不可用时Java后端仍可回退到关键词与结构化模板，/api/health与回答中的model_provider会标明降级状态。

## 知识与图谱

645条知识与data/knowledge_units.jsonl保持不变。Java的OntologyService在内存中构建六类实体和五类关系：设备系统、零部件、故障现象、故障原因、维修步骤、注意事项；包含部件、发生于、导致、解决方案、安全注意。统计为1,096个实体、7,248条关系。

配置NEO4J_URI、NEO4J_USER、NEO4J_PASSWORD后，Java Driver自动建立六个唯一约束并分批同步节点与关系。未配置或不可用时使用Java内存本体，/api/graph/stats的backend会如实显示java-memory或neo4j。

## RAG流程

1. Java读取问题并计算关键词规则分。
2. ONNX Runtime Java计算32位浮点bge语义余弦分。
3. Java本体计算现象、设备、部件、原因、步骤和注意事项的名称结构分。
4. 融合公式为semantic + 0.025×keyword + 0.08×graph，返回Top-10及三路分项。
5. 排名第一通过阈值时，只把该知识条目交给本地Qwen GGUF生成简短结论。
6. Java后端回填结构化原因、步骤、注意事项、来源编号、传感器工况与模型/耗时。

## 前端功能

原有交互不变：七个后台页面、智能诊断、历史对话本地保存最近50组、最近答案Markdown导出、知识库搜索、主机/液压/电气图谱、设备监测、报告状态下拉编辑与本地保存、数据源和系统设置。

## 测试

Java集成测试：

~~~powershell
cd E:\Project\java-backend
mvn -q test
~~~

启动Java服务后的74题HTTP回归：

~~~powershell
python -m tools.evaluate_java_backend --base-url http://127.0.0.1:4173
~~~

最新Java后端内部结果保存于data/java_evaluation_results.json：Recall@5 100.0%，自动口径最终解答准确率97.3%（72/74），Top-1 97.1%（66/68），拒绝率100%；响应平均约532毫秒、最大约1451毫秒；进程工作集约921MB、私有提交约1357MB，启动约6秒。自动结果不是官方或专家评分。

## 交付材料与分工

- 团队总包：deliverables/船擎智检_五人分工代码包.zip
- 成员独立包：deliverables/团队成员代码包/
- 完整提交包：deliverables/船擎智检_提交包_full.zip
- 团队说明：团队分工/00_先看这里.md
- 五位成员的角色、使用说明、学习与操作文档：团队分工/
- 项目简介PPT（Java版，16页后端开发技术课设答辩版，含系统功能全景、Spring Boot / Neo4j 学习专题与真实网站运行截图）：deliverables/船擎智检_项目简介_Java版.pptx
- PPT逐页演示讲解文稿：deliverables/船擎智检演示讲解文稿.docx（已插入16页幻灯片与真实页面截图，同名.md为Markdown版，页面预览在deliverables/PPT页面预览/）
- 纯网页演示讲解文稿（3分钟/6分钟/60秒版）：deliverables/船擎智检_网页演示讲解文稿.docx
- 答辩问答准备：deliverables/船擎智检答辩问答准备.docx
- 非 Spring Boot 技术教程：deliverables/船擎智检_非SpringBoot技术教程.docx（33页，含 ONNX、bge、WordPiece、混合检索、GGUF、llama.cpp、遥测、离线部署与自测题；同名 .md 为 Markdown 版）

成员包和提交包已按Java后端更新；旧Python版（含旧版项目简介PPT）只保留在deliverables/legacy-python作legacy对照，不计入当前Java后端主责代码。

## Docker

Dockerfile已改为Maven构建Spring Boot JAR、JRE17运行的多阶段镜像。容器离线生成时需将宿主机模型缓存挂载到/root/.cache/modelscope。

## 旧Python版

旧版仍在backend、tools/export_test_report.py等文件中，可用于对照历史测试报告或复现早期PyTorch结果，但不得用它启动当前演示。旧版和Java版的内部回归准确率一致，Java版生成引擎为Q4_K_M，因此模型生成的自然语言句子可能与旧版略有不同，结构化原因、步骤与来源相同。
