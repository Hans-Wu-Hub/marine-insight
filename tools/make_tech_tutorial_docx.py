"""Generate the non-Spring Boot technology tutorial in DOCX and Markdown.

The tutorial is source-controlled here so its content, tables and code excerpts
stay aligned with the current Java backend implementation.
"""

PART_TAIL = r"""
# 08 本地生成：Qwen、GGUF、llama.cpp 与 Java 绑定

检索解决“给模型看哪条知识”，生成解决“把这条知识写成一句通顺结论”。如果把整个大模型比作会阅读和续写的助手，llama.cpp 是让它在普通 CPU 上运行起来的推理引擎，GGUF 是给这个引擎读取的模型文件格式，Java 绑定则是项目调用引擎的接口。

## 生成模型为什么能一个字一个字往外写

Qwen 属于因果语言模型。它读取提示词后预测下一个 token 的概率分布，选出一个 token 接到序列末尾，再用新序列预测下一个，如此循环，直到生成结束符或达到最大新 token 数。项目设置最多生成 28 个新 token，所以这里所谓“生成”是短文本续写，不是数据库查询，也不是把整段知识复制出来。

模型参数是它在训练中得到的权重。Qwen2.5-0.5B-Instruct 是约 0.49B 参数的指令微调版本，许可 Apache-2.0。Instruct 表示它学会了按聊天格式理解系统指令和用户消息，所以代码需要先应用 Qwen 聊天模板，再调用 complete。

## GGUF 与 Q4_K_M 是什么

| 名词 | 含义 | 在本项目中的体现 |
| --- | --- | --- |
| GGUF | llama.cpp 生态使用的单文件模型容器格式，保存权重、元数据和结构信息 | qwen2.5-0.5b-instruct-q4_k_m.gguf，491,400,032 字节，约 491.40 MB |
| 量化 | 用更少位数表示权重，降低文件体积与内存带宽需求 | 模型名中的 Q4_K_M 表示约 4 位的一组 k-quant 混合量化方案 |
| 原始浮点权重 | 常见为 FP16 等更高精度，占空间更大 | 本项目运行时直接加载已经量化好的 GGUF |

Q4_K_M 不是每个参数都恰好 4 bit，也不是把模型简单截成四分之一大小；它按块使用不同精度，兼顾体积与效果。0.49B 模型经过该量化后约 491 MB，比部署一个 7B 浮点模型轻得多，适合普通 PC 的 CPU 推理。量化会带来一定精度损失，因此项目不把生成短句当作维修事实来源，而把事实字段交给结构化知识回填。

## Java 代码怎样调用 llama.cpp

Maven 依赖是 `de.kherud:llama:4.2.0`，它是对 llama.cpp 的 Java 绑定。应用代码只看到 LlamaModel、ModelParameters、InferenceParameters 等 Java 类；底层推理由 llama.cpp 的本地库完成。实际启动日志会出现从 JAR 中提取 `jllama.dll` 到临时目录 `marine-jllama-进程号` 的信息，说明运行时确实加载了本地动态库。

更准确的说法是：业务后端由 Java 编写，运行时不需要 Python，也不需要独立模型服务进程；生成阶段通过 JNI 调用 Java 线程内的本地 llama.cpp 库，本地库运行在同一个 JVM 进程里。ONNX Runtime Java 同样通过本地库执行算子，但两者加载的模型格式不同、任务也不同。

## 加载参数与生命周期

LocalLlamaService 启动时先找模型文件，再创建模型参数并加载。

| 参数 | 当前值 | 含义 |
| --- | --- | --- |
| 模型路径 | Qwen2.5-0.5B-Instruct Q4_K_M GGUF | 可由 MARINE_LOCAL_LLM_GGUF_PATH 覆盖 |
| threads | 默认 12 | CPU 推理线程数，可由 MARINE_LLM_THREADS 覆盖，最小按 1 处理 |
| context size | 2048 | 历史与本次提示词可占用的上下文 token 数 |
| gpuLayers | 0 | 全部层在 CPU 上跑，不把可用 GPU 当必要条件 |
| 加载时机 | 启动时加载一次 | 构造参数后建立 LlamaModel |
| 预热 | 用第一条知识和典型滑油问题生成一次 | 让权重页面与推理路径进入状态，样例输出会出现在日志 |
| 关闭 | @PreDestroy 调用 close | 释放本地模型资源 |

日志 `Local Qwen GGUF ready in ... ms, warmup=... ms, sample=...` 表示加载和预热完成。启动日志中的 `no usable GPU found` 是 llama.cpp 提示未使用 GPU，当前配置本来就设 gpuLayers=0，因此 CPU 运行是预期行为。模型文件不存在时 `loaded=false`，接口仍可启动并走模板回退，问题中 `model_provider` 会变为 template，而不是 local。

## 模型缓存放在哪里

权重约 491 MB，不适合塞进 Git，也没有打进 131 MB 的可执行 JAR。默认从 `~/.cache/modelscope/models/Qwen--Qwen2.5-0.5B-Instruct-GGUF/snapshots/master/` 查找，也可用环境变量指定。bge 的完整缓存约 287 MB，Qwen 缓存约 491 MB，两者按 MiB 计算合计约 742.5 MB。复制离线部署包时要把这些模型缓存单独准备好，或者挂载到容器对应目录。

# 09 受控生成：模型只写一句，证据由 Java 回填

大模型可能把不存在的阈值、零件或处置步骤写得像真的。船机维修涉及高温高压和电气安全，系统不能把整份建议交给模型自由发挥。受控生成的目标是把模型限制在一条已命中的知识内，只让它完成语言概括这件小事。

## 模型实际看到了什么

只有 Top-1 命中且通过门槛时，QaService 才把该条知识交给 LocalLlamaService。它构造的用户消息包含条目标题、summary、symptoms、causes 标签、前两条 actions，以及用户原始问题；系统消息要求模型是船舶装备故障诊断专家，只能使用提供的知识，不得补充知识外事实、参数或原因。最后再明确要求只回答最可能的一项原因，不超过 24 个汉字，不输出步骤、编号、标题或免责声明。

注意，本地生成器只接收 Top-1 这一条知识，不把 Top-10 全部塞进上下文。Top-10 用于排序、证据展示与复核；把十条都塞给 0.5B 小模型既增加上下文长度，也容易让不同故障的原因混在一起。远程兼容接口若被启用，则走另一条可选路径，构造更长一点的 context，但默认演示不配置远端密钥。

模型拿到消息后，先通过 `model.applyTemplate(messages)` 套用 Qwen 聊天模板，把 system、user 角色标记转换成模型训练时认识的 token 序列，再送入推理。聊天模板属于模型使用规范，漏掉它可能让指令模型输出格式变形。

## 参数为什么这样设

| 采样或约束参数 | 当前值 | 作用 |
| --- | --- | --- |
| temperature | 0 | 不在概率分布中随机采样，等价于尽量选最可能的 token，输出更稳定 |
| TopK | 1 | 只在最高概率的候选里选择；与温度 0 配合使贪心解码更明确 |
| nPredict | 28 | 最多生成 28 个新 token，限制长度和延迟 |
| repeat_penalty | 1.05 | 轻微抑制重复用词 |
| seed | 42 | 给采样器固定随机种子，便于复现实验 |

提示词里的“不超过 24 个汉字”是自然语言要求，不是 tokenizer 层的硬截断；真正可靠的长度上限来自最多生成 28 个新 token 以及 clean 方法对空白、前缀、引号和尾标点的整理。小模型偶尔仍可能输出超过 24 字或表达不够标准，所以评估看的是整条回答是否命中正确条目、原因和步骤是否一致，不能宣称提示词具有数学上的绝对约束力。

## Java 回填了哪些字段

| 响应字段 | 来源 |
| --- | --- |
| assessment | 本地 Qwen 生成的一句结论；失败时为知识摘要模板或远程结果 |
| title、matched_id | Top-1 知识条目的标题与编号 |
| causes、actions | 直接取知识条目的结构化原因排序与处置步骤 |
| sources | “知识条目 KB 编号”、条目 source 字段，以及可用时的船端实时工况 |
| live_metrics、reason | SensorService 按条目编号匹配到的测点及阈值说明 |
| retrieved | Top-10 每条知识的融合分、语义分、关键词分、图谱分 |
| generation_ms、generation_cached、model、model_provider | 生成耗时、是否命中 LRU、模型标识或来源 |
| confidence | 根据 Top-1 融合分压缩到 60 至 98 的整数，不是模型概率 |

confidence 的计算是先把融合分限制在 [0.60, 0.98] 再乘 100 四舍五入，它只是界面排序强度的展示值，没有经过概率校准，不能解释为“有 98% 的概率修得好”。真正的可靠性来自知识条目来源、可展开的融合证据和专家评审，而不是这个数字。

## 降级链与生成边界

QaService 的生成顺序是：若系统设置或环境变量配置了兼容远端模型地址和密钥，先尝试远端 `/chat/completions`，超时 6 秒，失败或返回空内容则忽略；随后调用本地 GGUF；本地不可用或输出无效时回退为条目 summary 模板。未过检索门槛时根本不进入生成链，`model_provider=none`。

这种设计降低了错误建议风险，但没有消除所有风险。内部自动回归中仍有两条边界失败：某些“增压器效率下降导致排温高”的问题被归到增压器条目，操舵时油压异常被归到滑油条目。报告保留失败样本，后续需要补同义别名、负样本与专家盲评。答辩时应说“受控、有依据、可追溯”，不要说“模型绝不会出错”。

# 10 工程化：原生资源、并发、缓存与降级

离线模型不是创建一个对象就结束。ONNX Session 与 llama.cpp 模型都持有本地内存和线程资源，使用不当会造成并发风险、内存占用升高或每次请求都重复加载。工程化部分处理的是让这些能力在普通 PC 上稳定、可测量地服务。

## 模型生命周期

bge 的 ONNX Session 与 Qwen 的 LlamaModel 都在应用启动时初始化一次。ONNX 创建后立即准备 645 条文档向量；Qwen 创建后做一次真实预热调用。每个问答复用已加载对象，避免逐请求读取 94 MB 或 491 MB 权重。应用关闭时，OnnxEmbeddingService 关闭 Session，LocalLlamaService 关闭模型，SensorService 关闭定时线程池，Neo4j Driver 关闭连接。

## 为什么推理入口要 synchronized

本地模型对象在多个 Tomcat 请求线程之间共享。ONNX 的 `embed` 实例方法加 synchronized，本地 Qwen 的推理块也用 `synchronized (this)` 保护。它们本质上是把同一进程内的推理串行化，保护共享原生资源与内部状态，代价是高并发时生成请求需要排队。ONNX 算子内部仍可使用多线程并行计算单个张量，这与应用层“同时只进入一个 embed 调用”不矛盾。

设置与遥测快照使用 synchronized 读写；传感器轮询标记用 volatile 保证跨线程可见。查询向量缓存使用 Collections.synchronizedMap 包装，生成结果缓存也使用同步 Map。对单用户 PC 演示，这种简单保护降低了复杂性；若扩展为多船员高并发服务，应评估推理队列、模型副本与超时策略，而不是直接认为当前同步实现能承受任意并发。

## 三类缓存怎样区别

| 缓存 | 键或内容 | 容量、位置与失效 |
| --- | --- | --- |
| 文档向量 | 645 条知识各自一个 512 维向量 | 常驻 `float[][]`；先读 java_bge_embeddings.bin，再读 NPZ，否则计算并写 bin |
| 查询向量 | trim 后的问题文本→向量 | LinkedHashMap 访问顺序 LRU，最多 256；重启清空 |
| 生成结果 | 问题文本＋空字符分隔＋条目 id →结果 Map | LRU 最多 256；命中时返回副本并标记 cached=true；重启清空 |

LRU 是最近最少使用淘汰策略。LinkedHashMap 构造时 accessOrder=true，每次 get 会把命中项移到最近使用位置，removeEldestEntry 在 size 超过 256 时删除最旧条目。生成缓存键包含条目 id，避免同一问题因为检索结果变化却复用了旧条目的句子。知识库更新后应清理或重建相关缓存，不能把旧向量矩阵当成新知识。

## 实测资源与速度怎样读

当前 `data/runtime_measurement.json` 记录在 Windows 11、Intel Core Ultra 7 155H、22 逻辑处理器上的内部测量：启动 5.901 秒，Qwen 加载与预热约 2.171 秒，ONNX 加载约 0.203 秒，工作集内存 920.6 MB，私有提交 1357.4 MB，可执行 JAR 131,514,162 字节。模型缓存 778,517,389 字节，换算约 742.5 MiB。

工作集是进程当前驻留物理内存的规模，私有提交还包括为进程预留的虚拟内存额度，两者不是同一个指标。赛题内存上限 8 GB 对应实际占用远低于上限；模型加载约 6 秒也低于 30 秒要求。以上是单台测试机测量，不应写成所有普通 PC 的保证值。

## 出故障时按哪条降级链运行

| 异常情形 | 代码行为 | 响应中的可见证据 |
| --- | --- | --- |
| 未配置 NEO4J_URI 或 Neo4j 连接失败 | 图谱统计标记 backend=java-memory，检索用内存本体 | graph.backend；服务和问答继续 |
| 本地 GGUF 缺失、关闭或被禁用 | LocalLlamaService 返回 null，QaService 回退模板 | model_provider=template、model=grounded-template-fallback |
| 配置了远端接口但超时或返回非 2xx | 捕获异常并返回 null，继续尝试本地 | 远端不可用不阻断问答 |
| 问题未过阈值 | answerWithoutEntry，不调用任何生成模型 | matched_id=null、model_provider=none |
| bge ONNX 文件缺失 | OnnxEmbeddingService 构造失败，应用启动失败 | 启动日志可定位模型路径；需先准备模型 |

本地模型环境变量 `MARINE_LOCAL_LLM=0`、false、off 或 no 可显式关闭生成模型，便于在没有 GGUF 的机器上仍提供检索与模板摘要。完整离线问答演示则必须同时准备好 bge ONNX 与 Qwen GGUF，并以日志、model_provider=local 和断网实测证明。
"""

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
DELIVERABLES = ROOT / "deliverables"
DOCX_PATH = DELIVERABLES / "船擎智检_非SpringBoot技术教程.docx"
MD_PATH = DELIVERABLES / "船擎智检_非SpringBoot技术教程.md"

TITLE = "船擎智检非 Spring Boot 技术教程"
SUBTITLE = "从 ONNX 向量检索到 llama.cpp 本地生成的项目实践"
META = "船擎智检项目组　·　Java 后端开发技术课程设计　·　2026 年 12 月"
FONT_CN = "微软雅黑"
FONT_CODE = "Consolas"
TEXT = "202631"
MUTED = "555F6E"

CONTENT = r"""
# 阅读导航

这份教程讲船擎智检 Java 后端中除 Spring Boot 基础用法之外的关键技术。Spring Boot 负责把 Web 服务启动起来，真正决定系统能否找到依据、能否离线生成、能否解释结果的内容，主要集中在向量模型、ONNX Runtime、关键词与图谱评分、llama.cpp 本地推理、遥测和工程化实现上。教程把这些内容放回项目代码中讲解，读者不需要先学深度学习或 C++。

教程面向参与课程设计、需要继续维护后端或准备答辩的同学。建议已经能读懂 Java 类、方法和 Maven 依赖；对向量、Transformer、模型量化、JNI 等名词没有基础也可以从第 1 章顺序读。每章先说明技术解决什么问题，再对应到项目文件和真实参数，最后给出容易混淆的边界。

## 学完以后应该能够说清

- ONNX 和 ONNX Runtime 各自是什么，为什么导出模型时需要 Python，而 Java 运行时不需要。
- 一句中文怎样经过清洗、WordPiece、特殊符号、张量和 bge 模型，变成 512 维向量。
- 为什么向量归一化以后，余弦相似度可以直接用点积计算。
- 关键词分、语义分、图谱分各有什么强弱项，融合公式为什么要给不同权重。
- Qwen 模型、GGUF 文件、Q4_K_M 量化、llama.cpp 和 Java 绑定之间是什么关系。
- 模型到底生成了什么，哪些原因、步骤、来源和工况是由 Java 回填的。
- 离线运行时模型放在哪里，数据放在哪里，为什么可执行 JAR 不能单独代替全部运行环境。
- 项目里的准确率、置信度、平均响应时间应该怎样向老师解释。

## 建议阅读顺序

| 学习目标 | 建议章节 | 读完后的检查方式 |
| --- | --- | --- |
| 先建立整体认识 | 第 1、6、9 章 | 能不看稿画出“问题→三路检索→Top-1→受控生成→证据回填” |
| 弄懂向量检索 | 第 2 至 5 章 | 能解释一条知识怎样变成向量，查询为什么能和它比较 |
| 弄懂本地生成 | 第 6、8、9 章 | 能区分 bge 与 Qwen，能解释温度 0、TopK 1、28 token |
| 负责部署和答辩 | 第 10 至 13 章 | 能定位模型、数据、日志和性能指标，知道系统边界 |
| 准备被追问代码 | 第 14 章与附录 | 能对着类名说明职责，完成 12 道自测题 |

# 01 先建立全貌：一次问答经过了哪些组件

船员在页面里输入“主机滑油压力持续偏低，伴随滑油温度升高，可能是什么原因？”。浏览器只发出一条 HTTP 请求，后端返回的却是一份包含标题、原因、步骤、实时工况、来源、置信度、耗时和十条检索证据的结构化 JSON。Spring Boot 只在入口把请求交给 Java 方法，中间每一步都由独立组件完成。

## 一条问题的后端旅程

| 顺序 | 发生的事情 | 输入与输出 | 项目中的实现 |
| --- | --- | --- | --- |
| 1 | 启动时读取知识库 | JSONL 文本→内存中的知识条目 | KnowledgeRepository、Jackson |
| 2 | 问题分词并编码成整数 | 中文句子→token id 序列 | BertTokenizer、vocab.txt |
| 3 | 运行 ONNX 向量模型 | token 张量→512 维查询向量 | OnnxEmbeddingService、ONNX Runtime Java |
| 4 | 计算语义相似度 | 查询向量与 645 条文档向量→645 个分数 | 归一化向量点积 |
| 5 | 计算规则关键词分 | 查询与词条、标题、组合规则匹配→关键词分 | KeywordRetriever |
| 6 | 计算图谱结构分 | 查询与本体名称、二元组匹配→归一化结构分 | OntologyService |
| 7 | 融合、排序、判定 | 三路分数→Top-10 与是否命中 | RetrieverService、QaService |
| 8 | 本地生成一句结论 | 命中条目与问题→一段很短的中文 | LocalLlamaService、llama.cpp |
| 9 | 回填并组装响应 | 模型短句＋知识条目＋工况→完整 JSON | QaService |

这里最容易误解的是“模型回答了一切”。实际上本地 Qwen 只生成 `assessment` 这一句概括；原因排序来自条目里的 `causes`，处置步骤来自 `actions`，来源来自条目编号和 `source`，实时工况由 SensorService 单独匹配。即使生成模型不可用，系统仍能回退到知识库摘要模板，说明主体内容并不依赖模型自由发挥。

## 为什么需要两套模型

项目同时使用 bge 和 Qwen，它们不是同一个模型的两个版本，而是承担两种任务。

| 对比项 | bge-small-zh-v1.5 | Qwen2.5-0.5B-Instruct |
| --- | --- | --- |
| 任务 | 把文本编码成向量，用于比较语义距离 | 根据提示词逐 token 生成自然语言 |
| 类型 | 编码器类向量模型 | 因果语言模型、指令微调模型 |
| 项目输出 | 512 个浮点数 | 一句短诊断结论 |
| 运行引擎 | ONNX Runtime Java 1.20.0 | de.kherud:llama 4.2.0，底层 llama.cpp |
| 文件格式 | ONNX，当前文件约 94.85 MB | GGUF，Q4_K_M，当前文件约 491.40 MB |
| 参数规模 | 约 24M 参数 | 约 0.49B 参数 |
| 是否生成文字 | 不生成文字 | 生成文字，但被限制为很短的一句 |

bge 的作用类似“把意思放到坐标系里”：意思相近的故障描述，向量方向更接近。Qwen 的作用类似“看一份限定材料后写一句摘要”：它接收已经命中的知识和问题，只写最可能原因。两者通过 Java 代码衔接，不通过 Python 服务衔接。

## RAG 中谁负责什么

RAG 是检索增强生成。它先检索知识，再把检索结果放进生成阶段，而不是让模型只凭参数记忆作答。在船擎智检中，检索负责决定“哪条知识最相关”，生成负责把这条知识浓缩成一句话，Java 回填负责保证事实字段可追溯。

```java
// QaService 的调用关系，省略异常和字段拼装后的简化表达
List<Map<String,Object>> ranked = retriever.rank(question, 10);
Map<String,Object> top = ranked.get(0).get("matched") ? entry(ranked.get(0)) : null;
if (top == null) return answerWithoutEntry(question, evidence, liveMetrics);
Map<String,Object> generated = generate(question, top);  // 远程可选 → 本地 Qwen → 模板
return answerWithEntry(question, top, generated, evidence, liveMetrics);
```

未命中时进入拒答话术，`model_provider` 为 `none`，不会调用生成模型。命中时默认 `retriever=hybrid`、`model_provider=local`，返回值还带 `retrieval_fusion=semantic+keyword+knowledge_graph`，说明三路信号都参与了排序。

# 02 知识库：JSONL 与 Jackson 怎样保存诊断依据

语义检索需要先有一批可检索的文档。船擎智检把每条故障知识称为一个知识单元 KnowledgeUnit。当前 `data/knowledge_units.jsonl` 有 645 行，一行对应一个完整知识条目。JSONL 是 JSON Lines 的缩写，每行都是独立 JSON 对象，行末换行即可，不需要把全部条目包成一个大数组。

## 一条知识包含什么

下面是从 KB-00184 节选并压缩后的结构，字段名与真实文件一致。

```json
{
  "id": "KB-00184", "title": "主机滑油压力持续偏低",
  "equipment": "主机系统", "category": "动力系统",
  "summary": "主机主滑油进口压力低于 0.22 MPa，并伴随滑油温度缓慢上升。",
  "symptoms": ["压力低于 0.22 MPa", "滑油温度持续升高"],
  "causes": [{"label": "滑油泵容积效率下降", "percent": 46}],
  "actions": ["先降低主机负荷，保持转速稳定，并确认滑油压力是否恢复。"],
  "keywords": ["滑油", "压力", "偏低", "油压", "润滑"],
  "relation": ["主机系统", "滑油泵", "主滑油滤器", "调压阀"],
  "tags": ["滑油压力", "主机", "润滑系统"]
}
```

| 字段 | 含义 | 后续用途 |
| --- | --- | --- |
| id、title、equipment、category | 编号、现象标题、设备、业务类别 | 定位条目、关键词、图谱与界面筛选 |
| summary、symptoms | 结构化描述与可观察表现 | 语义文档文本、原因解释、图谱现象属性 |
| causes | 原因标签与权重 | 返回原因排序，构建原因节点 |
| actions | 可执行的检查或处置步骤 | 返回步骤，构建维修步骤节点 |
| keywords、tags | 人工或规则整理的术语 | 关键词召回和语义文本 |
| relation | 核心案例中的设备与部件名称 | 抽取零部件、建立包含和发生于关系 |
| source、version、updated | 来源声明、版本与更新时间 | 来源展示、数据审计 |

## Jackson 把一行 JSON 读成 Java Map

项目没有为每个字段单独写实体类，而是使用 Jackson 的 ObjectMapper 把一行 JSON 反序列化成嵌套的 LinkedHashMap 和 ArrayList。这样字段增减比较灵活，适合知识条目这种半结构化数据。核心读取逻辑如下。

```java
var file = paths.data().resolve("knowledge_units.jsonl");
for (String line : Files.readAllLines(file, StandardCharsets.UTF_8)) {
    if (line.isBlank()) continue;
    Map<String,Object> item = mapper.readValue(line,
        new TypeReference<LinkedHashMap<String,Object>>() {});
    entries.add(item);
    byId.put(text(item, "id"), item);
}
```

这段代码在启动时执行一次。`entries` 保存顺序列表，`byId` 保存编号到对象的映射，按编号查询不用遍历 645 条。`LinkedHashMap` 保留插入顺序，所以文档向量矩阵的行号与知识列表顺序一一对应。若 `knowledge_units.jsonl` 不存在或某行 JSON 格式错误，应用会启动失败，日志会指出 `knowledgeRepository` 初始化异常。

## 哪些文字真正进入语义向量

OnnxEmbeddingService 的 `documentText` 把标题、摘要、设备、标签和症状拼成一段文本，再喂给 bge。它没有把 actions、causes、source 全部拼进去，因此语义向量的主要职责是匹配“故障现象与设备语境”；原因和步骤更多通过关键词、图谱或命中后的结构化回填影响结果。

这个设计意味着，修改了处置步骤并不一定改变文档向量；若希望新字段参与语义召回，需要修改 `documentText`，重新生成 645 条文档向量。只删除旧查询缓存不足以重建文档向量。

## 数据来源必须如实说明

645 条知识中，5 条是人工整理的核心故障案例，560 条通用船机知识和 80 条电气知识按统一模板规则构造。它证明了知识结构、检索与问答链路可以运行，但不能表述为已经从命题单位全部原始手册自动抽取。真实手册解析与专家校验仍是后续工作。

# 03 文本预处理：中文怎样变成 token id

神经网络不能直接接收“主机滑油压力偏低”这样的字符串。它接收固定类型的数值张量。BertTokenizer 的任务是把字符串变成词表编号，同时生成模型需要的三个数组。它只负责编码，不负责推理，也不负责算相似度。

## 清洗与基本切分

BertTokenizer 先做 Unicode NFD 规范化，去掉组合音标，再转小写；控制字符和替换字符会被丢弃，空白用来切分英文片段。中文汉字和各类标点按单个字符切出，连续的拉丁字母或数字先组成一个片段，再交给 WordPiece 细分。

因此中文在项目里先按单字处理，例如“主机滑油压力偏低”的基本单位是“主、机、滑、油、压、力、偏、低”。这不是传统中文分词，单字仍然带有上下文语义，因为后面的 bge Transformer 会结合整句计算表示。

## 特殊符号与 WordPiece

词表文件是模型目录下的 `vocab.txt`，一行一个 token，行号就是 id。当前词表沿用 BERT 常用约定：`[PAD]` 为 0，`[UNK]` 为 100，`[CLS]` 为 101，`[SEP]` 为 102。代码从词表读取这些值，没有在业务逻辑里硬编码。

| 符号 | 作用 | 在本项目中的位置 |
| --- | --- | --- |
| [CLS] | 序列起始；其最终隐藏状态被当作整句向量 | encode 时固定放在最前 |
| [SEP] | 序列结束标记 | encode 时放在最后 |
| [UNK] | 词表里找不到任何可匹配片段时的未知 token | WordPiece 失败时使用 |
| [PAD] | 批处理对齐长度时的填充符号 | 词表保留，当前单条编码不主动填充 |

WordPiece 先查完整 token 是否在词表；如果不在，就从最长的前缀开始尝试，逐次缩短，找到词表中的子词后再匹配剩余部分。非首片子词带 `##` 前缀，表示它要接在前一个片段后面。例如英文复数可能切成 `bearing` 与 `##s`，是否真的这样切取决于当前词表，但这个例子能说明子词机制。

## encode 的结果长什么样

`encode(text, 256)` 先放入 `[CLS]`，再依次加入每个基本片段及其 WordPiece 子词；当长度接近上限时停止并截断，最后补 `[SEP]`。所以长度不超过 256，包含两个特殊符号。可把一句短中文概念化为下面的整数序列。

```text
[CLS]  主  机  滑  油  压  力  偏  低  [SEP]
 101   ?   ?   ?   ?   ?   ?   ?   ?   102     （问号表示由 vocab.txt 查出的真实 id）
```

## 三个输入数组的分工

| 输入名 | 项目中的 dtype 与形状 | 含义 |
| --- | --- | --- |
| input_ids | long，[1, L] | 每个 token 在词表中的整数编号 |
| attention_mask | long，[1, L] | 哪些位置需要关注；当前所有真实 token 都置 1 |
| token_type_ids | long，[1, L] | 区分句子段；当前只有一个句子，全部置 0 |

代码没有做批处理填充，因为每次只编码一个查询或一条文档，序列长度就是实际长度 L；因此 attention_mask 全部是 1。最大长度 256 是截断上限，不是每条都必须 256。若问题特别长，尾部可能被截掉，关键故障现象应尽量放在问题前面。

# 04 语义向量：bge 怎样表示“意思相近”

完成 token 编码后，bge 把一段文本映射到一个高维向量。向量可以理解为 512 个有顺序的浮点数，例如 `[0.018, -0.027, 0.041, ...]`。这些数的具体含义不由人逐维解释，而是由模型训练得到；整体方向编码了这段文字的语义特征。

## 项目中的 bge 模型

bge-small-zh-v1.5 是中文文本嵌入模型，本项目使用其 ONNX 版本做前向推理。约 24M 参数，许可为 MIT。当前 `onnx/model.onnx` 文件为 94,852,481 字节，约 94.85 MB；整个联网下载的原始模型缓存约 287 MB，里面还含 PyTorch 权重、词表、配置等，Java 运行时主要读取 ONNX 文件与 vocab.txt。

ONNX 推理得到的是每个 token 的隐藏状态，张量形状可以理解为 `[批量, 序列长度, 512]`。项目取第一条样本、第一个 token，也就是 `[CLS]` 位置的向量 `output[0][0]`，作为整句的语义表示。这是当前代码明确实现的池化方式，不需要再运行一个额外的分类头。

## 为什么要 L2 归一化

L2 归一化把向量每个分量除以向量的长度，使结果的 L2 范数等于 1。设原向量为 v，归一化公式为：

```text
||v||₂ = sqrt(v₁² + v₂² + ... + vₙ²)
normalize(v)ᵢ = vᵢ / ||v||₂
```

例如向量 `[3, 4]` 的长度是 5，归一化后为 `[0.6, 0.8]`。两个都归一化的向量夹角越接近 0，方向越接近。余弦相似度定义是点积除以两者长度乘积；当长度都为 1 时，分母为 1，余弦相似度就退化成点积。代码里同时保存归一化后的文档向量和查询向量，因此检索循环只需要逐维相乘再求和。

```text
归一化后 a = [0.6, 0.8]，b = [0.8, 0.6]
dot(a, b) = 0.6×0.8 + 0.8×0.6 = 0.96
```

点积越高表示方向越接近，0 附近可理解为关系较弱，负值表示方向相反。这里的 0.96 是演示用数学例子，不是某一对故障的真实得分。

## 一次语义检索的具体过程

第一步，启动时准备 645 条文档表示：若没有可用缓存，就逐条调用 `embed(documentText(entry))`，写入 Java 二进制缓存 `data/java_bge_embeddings.bin`；也兼容读取 `data/BAAI__bge-small-zh-v1.5_embeddings.npz` 中名为 embeddings.npy 的矩阵。第二步，新问题经过同一个 tokenizer 和同一个 bge 模型，得到查询向量并缓存。第三步，`similarities(query)` 对 645 行逐一调用 `dot(documentEmbeddings[i], queryVector)`，得到 645 个语义分。

| 缓存 | 键与内容 | 容量与生命周期 |
| --- | --- | --- |
| 文档向量 | 645×512 浮点矩阵，对应每条知识 | 启动加载或首次计算，常驻内存并持久化 |
| 查询向量 | 去首尾空白后的问题→512 维向量 | 访问顺序 LRU，最多 256 条；进程重启清空 |

实测向量模型加载很快，日志 `ONNX bge ready in ... ms, docs=645` 表示会话创建完成、645 条文档向量已经加载。语义分只是混合排序的一部分，不是最终概率，也不能直接乘 100 当作诊断准确率。

## 语义检索擅长什么，不擅长什么

它擅长处理“油压不足”和“润滑油压力偏低”这类字面不同、语义相近的表达。它不擅长稳定执行精确数值条件，也不能保证把设备编号、部件名之间的硬约束完全分清。例如问题同时出现多个设备和现象时，仅看向量可能把高频故障排得过高。这就是关键词规则和知识图谱还要参与的原因。

# 05 ONNX 与 ONNX Runtime：模型导出一次，Java 本地推理

ONNX 是开放神经网络交换格式。它把模型的前向计算表示成计算图：节点是算子，边是张量，权重保存在模型文件里。ONNX Runtime 是执行这个图的推理引擎。可以把 ONNX 文件理解为编译后的模型程序，把 ONNX Runtime 理解为能运行这份程序的引擎；两者都不是训练框架。

## PyTorch 导出与 Java 运行的分工

| 阶段 | 使用工具 | 做了什么 | 是否属于日常运行 |
| --- | --- | --- | --- |
| 模型准备 | Python、PyTorch、Transformers | 读取本机 bge 缓存，定义 Encoder 前向，调用 torch.onnx.export | 否，只在准备模型时执行 |
| 导出产物 | onnx/model.onnx | 保存算子计算图与权重，本机导出使用 opset 17 | 是，随模型缓存提供 |
| Java 推理 | ONNX Runtime Java 1.20.0 | 读取 ONNX，创建 Session，输入 token 张量，取输出 | 是，每次问答使用 |

仓库中的 `tools/export_bge_onnx.py` 会加载 bge 的 PyTorch 模型，包装出只返回 last_hidden_state 的 Encoder，并声明 batch 与 sequence 两个动态维度。导出时传入 input_ids、attention_mask、token_type_ids 三个输入名，Java 端就按这些名字传入张量。Python 在准备阶段完成转换后就退出；服务启动后不导入 Python，也不调用 Python 进程。

## Java 端一次 ONNX 推理做了什么

`OnnxEmbeddingService` 构造时先获取 OrtEnvironment，设置线程与图优化级别，再用 `environment.createSession(modelPath, options)` 创建会话。以后每次嵌入都复用这个 Session，不会为每条文档重新加载 94.85 MB 模型。核心推理步骤如下。

```java
List<Integer> ids = tokenizer.encode(text, 256);
long[] idValues = new long[ids.size()];
long[] maskValues = new long[ids.size()];   // 全部为 1
long[] typeValues = new long[ids.size()];   // 全部为 0
long[] shape = {1, ids.size()};
try (OnnxTensor idsTensor = OnnxTensor.createTensor(env, LongBuffer.wrap(idValues), shape);
     OnnxTensor maskTensor = OnnxTensor.createTensor(env, LongBuffer.wrap(maskValues), shape);
     OnnxTensor typeTensor = OnnxTensor.createTensor(env, LongBuffer.wrap(typeValues), shape);
     OrtSession.Result result = session.run(Map.of("input_ids", idsTensor,
             "attention_mask", maskTensor, "token_type_ids", typeTensor))) {
    float[][][] output = (float[][][]) result.get(0).getValue();
    float[] vector = output[0][0].clone();    // [CLS] 的 512 维向量
    normalize(vector);
    return vector;
}
```

这段代码体现了三个工程细节。第一，token id 用 long 张量，长度由当前序列决定，形状是二维 `[1, L]`。第二，`session.run` 返回的是模型输出列表，当前导出只有一个输出 `last_hidden_state`，Java 用 `get(0)` 取它并转换为三维 float 数组。第三，OnnxTensor 与 Result 都放在 try-with-resources 中，每次推理后及时释放本地张量内存。

## 会话为什么在启动时只创建一次

创建 Session 需要解析计算图、分配权重、选择内核，成本远高于一次普通矩阵调用；但同一个会话可以反复推理。项目因此把 Session 作为服务字段复用。`setIntraOpNumThreads(Math.min(8, availableProcessors))` 限制单次算子内部使用的线程数，避免在 22 逻辑处理器机器上盲目抢占线程；`OptLevel.ALL_OPT` 让运行时尽量做图优化。

代码把 `embed` 方法声明为 synchronized，使同一 Session 上的查询与文档编码串行执行，避免并发访问共享原生资源。应用关闭时，`@PreDestroy` 调用 `session.close()`。ONNX Runtime Java 在内部依赖本地动态库执行算子，但业务代码始终是 Java API；这与“Java 运行时需要启动一个 Python 模型服务”是两回事。

## 离线运行怎样确认

正常日志会出现 `ONNX bge ready in ... ms, docs=645`。模型目录可被环境变量 `MARINE_EMBEDDING_MODEL_PATH` 或 `MARINE_EMBEDDING_ONNX_PATH` 覆盖；默认从当前用户 `.cache/modelscope` 查找。与生成模型不同，bge 是启动必需组件，ONNX 文件或词表缺失时构造函数失败，应用无法完成启动。离线验收应确认 `GET /api/health` 中 embedding.engine 为 ONNX Runtime Java，并确认 Java 进程运行期间没有依赖外部端口。

# 06 三路检索：关键词、语义和图谱怎样合成分数

RAG 的检索质量决定后续生成有没有可靠材料。单一信号都有明显盲区，项目用三个独立打分器分别计算，再在 RetrieverService 中融合。理解这一章的关键不是背公式，而是知道每一路的单位、量级和职责不同。

## 第一路：可解释的关键词规则

KeywordRetriever 先把查询和词条转小写并去掉空白，然后做包含匹配。它不使用分词模型，也不计算词频矩阵，规则都直接写在 Java 代码里。

| 规则 | 分数 | 例子与说明 |
| --- | --- | --- |
| 查询包含该条目的某个 keyword | 每个 +4 | 词表来自每条知识自身的 keywords 字段 |
| 查询与标题同时出现领域词 | 每个 +2 | 词表为滑油、排气、舵机、海水、增压、压力、温度、流量、振动 |
| 滑油与温度偏高组合命中 KB-00184 | +12 | 强化典型主机滑油题 |
| 舵机与波动压力组合命中 KB-00306 | +10 | 强化舵机液压题 |
| 冷却或海水与流量下降命中 KB-00412 | +10 | 强化海水冷却题 |
| 增压喘振振动命中 KB-00538，排气排温排烟命中 KB-00217 | +10 | 覆盖典型故障现象 |

规则分的优点是毫秒级、每条加分都能解释，缺点是只认识写进词表和规则的表达。例如“润滑压力不够”没有出现“滑油”，纯关键词就可能拿不到分；反过来，一个问题包含多个领域词时，固定组合规则也可能偏向已被照顾的条目。因此规则分只作信号之一，不直接当最终答案。

## 第二路与第三路的差异

| 信号 | 主要强项 | 主要盲区 | 原始分范围与处理 |
| --- | --- | --- | --- |
| 关键词规则 | 专业术语、关键组合、完全可解释 | 同义改写、未登录表达 | 非负整数，可能十几到几十分 |
| bge 语义相似度 | 同义改写、上下文相近 | 精确编号、数值条件、多实体混淆 | 归一化向量点积，通常在 -1 到 1 |
| 图谱结构分 | 设备、部件、原因、步骤的结构匹配 | 依赖本体名称和规则，不懂复杂推理 | 原始非负分除以本轮最大值，落在 0 到 1 |

## 融合公式与量级设计

RetrieverService 对每条知识 i 计算：

```text
fused_i = semantic_i + 0.025 × keyword_i + 0.08 × graph_i
```

语义分本身已接近最终量级，所以系数是 1。关键词分一个词条就加 4，关键组合能到 12，而语义分通常不到 1；乘 0.025 后，一个词条贡献 0.1，关键组合贡献约 0.3。图谱被归一化到 1 以内，乘 0.08 表示它主要做小幅修正，不压过语义主排序。

内部回归中的滑油问题，Top-1 的三路原始分为 semantic=0.8689、keyword=32、graph=1.0，因此 0.8689 + 0.025×32 + 0.08×1.0 = 0.8689 + 0.8 + 0.08 = 1.7489，命中 KB-00184。三路分项会随 `retrieved` 数组返回，答辩时可以直接展示融合分不是黑盒。

## 命中门槛与拒答

排序取融合分最高的 10 条，但只有同时满足两个条件才算命中。第一，全部候选中不能出现“最大关键词分为 0 且最大语义分低于 0.62”，否则认为问题与领域无关，不调用模型。第二，Top-1 的融合分必须不低于 0.32。门槛不满足时进入 `answerWithoutEntry`，系统建议补充设备、工况和参数，`model_provider=none`。

这些阈值与权重是在内部 74 题回归上通过表现调整的经验参数，不是对所有船机问题都最优的定理。更换知识库、加入更多装备后应重新做回归。系统设置中的检索引擎切到关键词模式时走 keywordMode，直接按规则分排序，便于课堂对照，但默认演示应保持语义向量模式，此时返回的 `retriever` 为 hybrid。

# 07 知识图谱：六类实体、五类关系与结构分

知识图谱在本项目有两个作用。界面上，它把一条故障的现象、部件、原因、维修步骤和注意事项画成可点击的关联图；算法上，它把问题中的结构词与条目本体进行匹配，产生第三路检索分。二者使用同一份 OntologyService 数据。

## 本体模型

| 实体标签 | 中文含义 | 典型内容 |
| --- | --- | --- |
| Equipment | 设备或系统 | 主机系统、舵机系统、电气系统等 |
| Component | 零部件 | 滑油泵、主滑油滤器、调压阀等 |
| FaultPhenomenon | 可观察故障现象 | 主机滑油压力持续偏低 |
| FaultCause | 可能原因 | 滑油泵容积效率下降 |
| RepairStep | 检查、隔离、修理或验证步骤 | 切换备用滑油泵 |
| Precaution | 安全注意事项 | 高温、高压、电气等作业风险 |

| 关系名 | 方向 | 表达的语义 |
| --- | --- | --- |
| HAS_COMPONENT | 设备→零部件 | 设备包含该部件 |
| OCCURS_ON | 故障现象→零部件 | 故障发生在哪个部件 |
| CAUSES | 原因→现象 | 该原因可能导致该现象 |
| SOLUTION_FOR | 维修步骤→现象 | 该步骤用于处理该现象 |
| HAS_PRECAUTION | 现象→注意事项 | 处置该现象时的安全要求 |

OntologyService 从 645 条知识构建内存节点和边，同一实体名用 SHA-1 摘要前 6 字节生成稳定前缀 id，重复节点和重复边用 Map 去重。当前共 1,096 个实体、7,248 条关系。每条知识还保存一份 byEntry 索引，子图只取与当前条目相连的节点和边；例如 KB-00184 返回 15 个节点、16 条关系。

## 二元组重合度：一种轻量的结构相似度

`phraseSimilarity(query, phrase)` 先把文本转小写并去掉标点符号和空白。若一方包含另一方，直接得 1；否则切成相邻两字组成的二元组集合，用交集大小除以较短短语的二元组数。

```text
query = 滑油压力         二元组 = {滑油, 油压, 压力}，共 3 个
phrase = 主机滑油压力偏低 二元组 = {主机, 机滑, 滑油, 油压, 压力, 力偏, 偏低}，共 7 个
交集 = {滑油, 油压, 压力}，交集大小 3；min(3, 7)=3；相似度 = 3÷3 = 1.0
```

它是字符级规则，不是 bge 神经网络，也不需要训练。好处是透明、启动快；不足是对完全不同的同义表达不敏感，所以它只算图谱结构分。

## retrievalScores 怎样给每条知识打分

| 匹配来源 | 原始加分规则 |
| --- | --- |
| 现象标题 | 相似度达到 1 加 8；达到 0.45 时加 相似度×3.5 |
| 设备名 | 规范化查询包含设备名加 1.5 |
| 零部件 | 直接包含加 min(4.5, 1.2+长度×0.25)；否则相似度≥0.7 时加 相似度×1.2 |
| 可能原因 | 原因短语相似度≥0.75 时加 相似度×3 |
| 维修步骤 | 长度至少 4 且查询直接包含步骤文本加 1 |

每条知识的原始分都算完后，用本体自己记录的最高原始分做分母，得到 0 到 1 的 graph_score。这个归一化让不同问题的图谱分处于同一量级，再参与融合。它只依赖 Java 内存本体，不要求 Neo4j 在线。

## Neo4j 在其中做什么

Neo4j 是图数据库，用来持久化图模型并支持 Cypher 查询。当前项目在配置 NEO4J_URI 后，由 GraphDatabaseService 通过 Neo4j Java Driver 连接，先用 `CREATE CONSTRAINT ... IF NOT EXISTS` 为六类标签的 id 建唯一约束，再用 `UNWIND $rows AS row MERGE ...` 批量同步：节点每批 200，关系每批 500。MERGE 配合唯一 id 使重复同步保持幂等，不会产生重复节点和关系。

未配置 Neo4j 或连接失败时，backend 标记为 java-memory，检索和图谱接口继续使用 OntologyService 的同一套内存本体。已验证的 Neo4j Community 5.26.2 环境返回 1,096 个节点、7,248 条关系。对答辩应准确表述：Neo4j 是可选持久化与查询后端，三路检索中的图谱结构分由 Java 内存本体计算，即使没有 Neo4j 也能离线问答。
"""

CONTENT += PART_TAIL

CONTENT += r"""
# 11 遥测：实时工况怎样进入诊断

故障知识回答的是“可能是什么原因”，实时测点回答的是“当前工况是否支持这个判断”。QaService 命中条目后调用 SensorService.metricsFor(top)，把与条目相关的压力、温度、振动或流量放进 live_metrics，并在 reason 中拼出当前值、单位和阈值范围。模型不生成这些数字，它们来自遥测快照。

## 一个遥测快照长什么样

`data/sensor_snapshot.json` 是当前默认快照。它保存船名、来源、生成时间与 metrics 数组。每个测点包含 id、name、unit、value、min、max、baseline、status、trend。默认数据标注船舶为“远海”轮，source 为 simulation，表示课堂演示用模拟工况，不是真实船端实采记录。

| 测点 id | 名称与单位 | 当前值 | 正常范围 | 状态 |
| --- | --- | --- | --- | --- |
| me-lube-pressure | 主机滑油压力，MPa | 0.18 | 0.22 至 0.45 | warning |
| me-lube-temperature | 主机滑油温度，°C | 69.2 | 45 至 68 | warning |
| tc-vibration | 增压器振动，mm/s | 3.4 | 0 至 6 | normal |
| sw-cooling-flow | 海水冷却流量，m³/h | 38.6 | 40 至 55 | danger |

## 状态与阈值怎样计算

普通测点的 statusFor 规则是：value 小于 min 或大于 max 为 danger；否则取区间跨度 `(max-min)` 的 15% 作为边缘带，落入靠近下限或上限的边缘带为 warning；其余为 normal。这套规则用当前 min、max 而不是固定绝对偏差，因此不同单位的测点可以共用同一套判断。UCI 适配器对性能衰减系数使用自己的阈值：小于 0.95 为 danger，小于 0.98 为 warning。

阅读随包数据时要注意初始快照与刷新重算的区别：`sensor_snapshot.json` 中滑油压力 0.18 MPa、滑油温度 69.2°C 的 status 保存为 warning，属于演示初始展示值；调用 `/api/sensors/refresh` 后会用 statusFor 重新计算，这两个值仍越界时会变为 danger。理解这一点，就不会把静态文件里的状态字段误当成实时阈值算法的必然结果。

## 模拟刷新、远程轮询与外部推送

SensorService 启动时先读取快照文件。用户点击刷新且远程地址为空时，refresh 对每个值加上不超过区间范围 1.2% 的随机偏移，限制不小于 0 后四舍五入，再重算 status。这是为了让演示中的曲线和告警可见地变化，不能用于声称系统正在接收实船数据。

生产者也可按三种方式提供数据。第一，设置传感器 HTTP URL，后台轮询通过 Java 11+ 自带的 HttpClient 发 GET，连接超时 5 秒；若配置 token，则加 Bearer 头，响应必须包含 metrics 数组。第二，把 URL 设为 `uci://` 启动时读取 UCI Naval Propulsion 文本数据，每次刷新按顺序取一条 18 列记录并映射成测点。第三，调用 `/api/sensors/ingest` 推送 JSON，服务校验 metrics 存在后规范化数值、阈值和状态。

定时轮询由 `Executors.newSingleThreadScheduledExecutor` 创建单线程 daemon 线程池，线程名 java-sensor-poller。任务每秒醒来一次，但只有距离上次轮询达到 `sensor_interval` 秒（默认 10）才真正发请求。daemon 线程不会阻止 JVM 退出，应用关闭时 shutdownNow。`lastPollMillis` 使用 volatile，避免工作线程读取过期标记。

## 实时工况怎样和知识条目关联

metricsFor 根据知识编号维护映射。KB-00184 对应 me-lube-pressure 与 me-lube-temperature；KB-00217 对应滑油温度和增压器振动；KB-00306 与 KB-00538 取增压器振动；KB-00412 取海水冷却流量和滑油温度。没有命中条目时只返回 warning 或 danger 的异常测点。返回结构是快照的防御性副本，避免调用方修改内部状态。

答辩时若被问“这些数值是真实船端数据吗”，应回答默认演示使用模拟工况快照，代码支持 HTTP 轮询、外部推送与 UCI 数据适配，但当前没有实船传感器接入，不能把模拟值说成真实采集。

# 12 构建与离线运行：Maven、JAR、模型缓存和启动脚本

项目最终交付的是 Java 17 可执行 JAR。理解 JAR、依赖、运行时数据和模型缓存四者的区别，就能独立处理大多数“为什么我电脑上能跑、换目录就不能跑”的问题。

## pom.xml 中的非 Spring Boot 依赖

| Maven 依赖 | 版本 | 工作内容 |
| --- | --- | --- |
| com.microsoft.onnxruntime:onnxruntime | 1.20.0 | 在 JVM 中运行 bge 的 ONNX 计算图 |
| de.kherud:llama | 4.2.0 | Java 调用 llama.cpp，加载 Qwen GGUF 并生成短句 |
| org.neo4j.driver:neo4j-java-driver | 5.26.2 | 可选连接 Neo4j，建约束、批量 MERGE、查统计 |
| spring-boot-starter-web 等 | 3.4.5 | 提供 Web 服务、依赖管理、配置与测试骨架 |

Jackson 随 Web 依赖提供，用于 JSON 序列化与反序列化；JDK 自带的 java.net.http.HttpClient 用于远端模型与遥测请求；JDK 并发包提供线程池、同步集合基础。Java 版本在 pom 的 java.version 固定为 17。

## 可执行 JAR 里有什么、没有什么

Maven 的 spring-boot-maven-plugin 把项目类、依赖 JAR 与本地运行库打进 fat JAR，当前约 131.5 MB。因此目标机器只需要合适的 Java 17 运行时即可执行，不必单独安装 Maven、Python、PyTorch 或 ONNX Runtime。可执行 JAR 并不包含全部运行材料：它不读取 E 盘项目路径写死的数据，也不内嵌大模型权重。

| 运行材料 | 是否在 JAR 内 | 运行时从哪里找 |
| --- | --- | --- |
| Java 类与第三方库 | 是 | java -jar 的类路径 |
| 知识库、图谱快照、测点快照 | 否 | `src` 根目录的 data 文件夹 |
| 前端 HTML、CSS、JavaScript | 否 | 项目根目录下静态文件 |
| bge ONNX 与 vocab.txt | 否 | 用户缓存或 MARINE_EMBEDDING_* 环境变量 |
| Qwen GGUF | 否 | 用户缓存或 MARINE_LOCAL_LLM_GGUF_PATH |

`start.ps1` 把 `PSScriptRoot` 作为项目根，设置 `MARINE_PROJECT_ROOT`、`PORT`，然后运行 `java -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -jar java-backend/target/marine-insight-java.jar`。AppPaths 根据该根路径找 data；StaticController 根据同一根路径提供 index.html、app.js、styles.css。D 盘 `05_纯代码文件` 现在同时附带 data 与预构建 JAR，所以可以直接运行脚本。

## 最短启动与检查命令

在包含 start.ps1 的目录打开 PowerShell，执行以下命令。模型已缓存时启动日志应在数秒内出现 Qwen、ONNX 和 Tomcat 就绪信息。

```powershell
cd E:\Project
.\start.ps1
# 浏览器访问 http://127.0.0.1:4173
# 另开一个 PowerShell 可检查服务
Invoke-RestMethod http://127.0.0.1:4173/api/health
# 停止前台服务：回到运行 start.ps1 的窗口按 Ctrl+C
```

若脚本被策略阻止，可在该次终端用 `powershell -ExecutionPolicy Bypass -File .\start.ps1`；若 4173 被占用用 `.\start.ps1 -Port 4174`；需要强制重编译加 `-Rebuild`。不要在未启动后端时直接双击 index.html 当完整演示，浏览器会进入前端离线回退，无法证明本地 RAG 正常。

## 常用配置项

| 环境变量 | 作用 |
| --- | --- |
| PORT、MARINE_PROJECT_ROOT | start.ps1 设置的端口与项目根 |
| MARINE_EMBEDDING_MODEL_PATH | bge 模型目录，内含 vocab.txt 与 onnx/model.onnx |
| MARINE_EMBEDDING_ONNX_PATH | 直接指定 ONNX 文件位置 |
| MARINE_LOCAL_LLM_GGUF_PATH | 直接指定 Qwen GGUF 文件位置 |
| MARINE_LLM_THREADS | 本地 llama.cpp 线程数，默认 12 |
| MARINE_LOCAL_LLM | 设为 0/false/off/no 可关闭本地生成，走模板 |
| NEO4J_URI、NEO4J_USER、NEO4J_PASSWORD | 可选启用 Neo4j 同步；未配置时不阻断 |
| MARINE_LLM_BASE_URL、MARINE_LLM_API_KEY、MARINE_LLM_MODEL | 可选远端兼容模型配置；未配置或失败时走本地 |
| MARINE_SENSOR_URL、MARINE_SENSOR_TOKEN | 可选遥测 HTTP 地址与 Bearer 令牌；URL 可设 uci:// 启用数据集适配 |
| MARINE_RETRIEVER | 检索模式覆盖；默认 semantic 返回 hybrid，也可切 keyword 等对照模式 |

## 常见故障怎样定位

| 日志或现象 | 原因 | 处理方法 |
| --- | --- | --- |
| NoSuchFileException ... data\knowledge_units.jsonl | 启动目录或复制包缺 data，或只拿了 JAR/源码 | 用完整项目根或更新后的 05_纯代码文件；确认知识文件存在 |
| Need at least one of vocab.txt / ONNX session 创建失败 | bge 缓存缺失或路径错误 | 准备模型或设置 MARINE_EMBEDDING_MODEL_PATH |
| Local Qwen GGUF model is not available | GGUF 缺失，但服务仍可能启动 | 准备 Qwen 缓存；临时演示可接受 template，但需如实说明 |
| warning: no usable GPU found | llama.cpp 编译或环境没有可用 GPU | 正常提示；当前 gpuLayers=0，本就走 CPU |
| Neo4j unavailable, using Java in-memory ontology | 未装或未启动 Neo4j、密码错误 | 不影响内存本体问答；要用 Neo4j 则配置并启动服务 |
| 端口被占用 | 4173 已有进程 | 停旧进程或 start.ps1 -Port 4174 并访问对应端口 |
| 页面显示离线模式 · 内置知识 | 浏览器未连到 4173 的 Java 服务，或打开了旧缓存 | 确认服务健康与地址；刷新页面，不要把前端回退当模型输出 |

# 13 指标怎样读：准确率、召回率、延迟与置信度

项目文档中数字很多，答辩时最容易出错的是把不同口径混在一起。理解每个指标的分子、分母和来源，比记住 97.3 这个数字更重要。以下均为团队内部 74 题 HTTP 自动回归，实际启动可执行 JAR 逐题调用 `/api/query`，不是领域专家盲评。

## 质量指标

| 指标 | 当前结果 | 怎样理解 |
| --- | --- | --- |
| Recall@5 检索召回率 | 100% | 68 道领域正例的正确知识条目都出现在融合排序前五名；分母是 68 道正例 |
| Top-1 精确匹配准确率 | 97.1%，66/68 | 68 道正例中第一名直接命中正确条目的有 66 道；这是条目级匹配 |
| 最终解答准确率（自动口径） | 97.3%，72/74 | 按自动协议检查回答的结构化字段、命中、原因步骤、来源与模型结论；分母为 74 道含正负例 |
| 非领域拒绝率 | 100% | 6 道与船机无关的负例均未命中，model_provider=none，没有调用生成模型 |

自动解答口径关注“回答材料是否与正确条目一致”，不能替代专家判断维修建议在真实工况下是否正确、可执行、完整。`专家评测记录表.csv` 保留 74 行，判定栏仍留空给专家填写。报告也保留两条边界失败题，所以更严谨的表述是“内部自动回归达到指标，专家盲评待完成”。

## 性能指标

| 指标 | 实测 | 说明 |
| --- | --- | --- |
| 单轮平均响应 | 532.2 ms | 74 题逐题 HTTP 调用平均值，包含检索、判定、生成与回填 |
| P95 | 1366.6 ms | 95% 请求不高于该值，反映大多数请求尾部表现 |
| 最大值 | 1450.8 ms | 74 题中的最慢一轮，仍低于赛题 3 秒上限 |
| 启动时间 | 约 5.9 秒，报告记为约 6 秒 | 包括加载 ONNX、Qwen 与预热；赛题上限 30 秒 |
| 工作集内存 | 约 921 MB | 进程驻留内存测量；私有提交约 1,357 MB，赛题上限 8 GB |

均值受每一题耗时影响，最大与 P95 说明尾部延迟。单次演示出现一点波动很正常，首次未命中缓存的生成可能比缓存命中慢；报告的是固定环境下 74 题测量，不是每次都恰好 532 ms。ONNX 推理、查询向量缓存、生成结果缓存、同步锁竞争和 CPU 后台负载都会影响单次时间。

## 置信度与准确率不是一回事

界面里的 confidence 由 Top-1 融合分线性压缩得到，范围 60 至 98，只能帮助用户比较当前结果强弱，没有校准为“正确概率”。例如 97% 的自动解答准确率来自 74 题统计，confidence=97 只是融合分映射后的整数，两者含义完全不同。同样，Recall@5 100% 只说明正确答案排在前五，不等于任何模型都能给出专家级维修方案。

## 图谱规模与内容指标

图谱写出 1096 个实体、7248 条关系，是内存本体实际构建并由 Neo4j 验证的规模；六类节点五类关系满足赛题核心实体覆盖。知识数量 645 条达到召回分母的规模，但质量边界仍是 5 条人工核心加规则构造知识。规模达标不等于真实手册覆盖率已经很高，后续还要扩充真实装备类型与专家校验。

# 14 复习与答辩：把知识讲成一条完整链路

到这一章，技术名词应该已经能回到具体文件和运行时行为。复习时不要孤立背 ONNX、GGUF、Cypher，而要围绕一句话串起来：系统先用三种信号找到最相关的故障知识，再让本地小模型写一句受控结论，其余事实由 Java 回填并可追溯。

## 一分钟完整表述

船员的问题进入 Java 后端后，BertTokenizer 先把中文编码成 token id，ONNX Runtime Java 运行 bge ONNX，取 CLS 的 512 维向量并做 L2 归一，与 645 条文档向量点积得到语义分。KeywordRetriever 按词表与关键组合算规则分，OntologyService 用现象、设备、部件、原因、步骤的二元组匹配算结构分。RetrieverService 按 semantic + 0.025×keyword + 0.08×graph 融合排序。只有 Top-1 过阈值且不是“关键词为零且语义过低”时，LocalLlamaService 才通过 de.kherud:llama 调用 llama.cpp，加载 Qwen2.5-0.5B-Instruct GGUF Q4_K_M，以温度 0、TopK 1、最多 28 token 生成一句结论。原因、步骤、来源、实时工况由 QaService 回填。Neo4j 可选同步，缺失时回退 Java 内存本体；bge 与 Qwen 权重本地缓存，运行时不调用 Python。当前指标是内部自动回归，不是专家盲评。

## 十二道自测与参考答案

| 序号 | 自测问题 | 参考答案要点 |
| --- | --- | --- |
| 1 | ONNX 是模型还是运行时 | ONNX 是模型交换格式，保存计算图与权重；ONNX Runtime 执行它 |
| 2 | 为什么准备模型用 Python、运行不用 | PyTorch/Transformers 只用于下载和导出 ONNX；Java 只读导出产物，启动后无 Python 调用 |
| 3 | bge 的输入输出是什么 | 三个 long 输入数组；输出每 token 隐藏状态，取 [CLS] 得 512 维，归一化成查询或文档向量 |
| 4 | 为什么归一化后可以直接点积 | 余弦相似度分母是两向量长度乘积；单位向量长度为 1，余弦等于点积 |
| 5 | WordPiece 中 ## 表示什么 | 后续子词，需要接在前一个片段后；当前中文先按单字基本切分 |
| 6 | 三路检索各自解决什么 | 关键词精确术语与组合；bge 同义语义；图谱结构约束设备/部件/现象 |
| 7 | 融合权重是多少，滑油实测例如何算 | semantic + 0.025×keyword + 0.08×graph；0.8689 + 0.8 + 0.08 = 1.7489，命中 KB-00184 |
| 8 | 何时拒答，模型会调用吗 | 最大关键词为 0 且最大语义低于 .62，或 Top-1 融合低于 .32；走 answerWithoutEntry，不调用模型 |
| 9 | Neo4j 不可用还能问答吗 | 能；检索用 Java 内存本体，Neo4j 是可选同步与统计验证后端 |
| 10 | Q4_K_M、GGUF、llama.cpp 分别是什么 | 近似 4 位 k-quant 混合量化；llama.cpp 的模型容器格式；CPU 推理引擎，Java 通过 JNI 绑定调用 |
| 11 | 模型生成整条维修建议吗 | 不；只生成 assessment 短结论，原因、步骤、来源、工况、置信度由 Java 回填 |
| 12 | 97.3% 与 confidence=97 是一回事吗 | 不是；前者是内部 74 题自动口径统计，后者是融合分线性映射，不是概率或准确率 |

## 答辩时主动说清的边界

第一，运行时是 Java 17，Spring Boot 提供 Web 服务，ONNX Runtime Java 与 llama.cpp Java 绑定在 JVM 进程里通过本地库做推理；没有 Python 后端调用。第二，645 条知识只有 5 条人工核心，其他按规则构造，不能说是命题单位手册自动抽取的成果。第三，默认遥测是模拟数据，代码具备远程与 UCI 适配能力但未接实船传感器。第四，97.3% 是团队内部自动回归，专家盲评尚未完成，两条边界失败题仍保留。第五，系统是辅助决策原型，真实检修要由具备资质的人员确认。

# 附录 A 代码阅读地图

| 文件或类 | 主要职责 | 阅读时先看什么 |
| --- | --- | --- |
| data/knowledge_units.jsonl | 645 条知识数据 | 第一条 KB-00184 的字段 |
| data/KnowledgeRepository.java | 启动读取 JSONL，维护列表与索引 | load 方法 |
| ml/BertTokenizer.java | 文本清洗、基本切分、WordPiece、特殊符号 | encode 与 wordpiece |
| ml/OnnxEmbeddingService.java | bge ONNX 会话、文档向量缓存、相似度 | embed、similarities、normalize |
| retrieval/KeywordRetriever.java | 规则关键词打分 | score |
| graph/OntologyService.java | 六类节点五类关系、子图、图谱分 | build、phraseSimilarity、retrievalScores |
| graph/GraphDatabaseService.java | Neo4j Driver、约束、批量 MERGE、回退 | init 与 syncNeo4j |
| retrieval/RetrieverService.java | 开关模式、三路融合、阈值、Top-10 | rank |
| rag/QaService.java | 编排、证据回填、模型降级、拒答 | query、answerWithEntry、generate |
| ml/LocalLlamaService.java | GGUF 加载、提示词、采样、缓存、预热 | init、generate、clean |
| sensor/SensorService.java | 快照、轮询、刷新、状态、工况映射 | init、refresh、ingest、metricsFor |
| sensor/UciNavalService.java | UCI 数值文本加载与测点映射 | load、nextSnapshot |
| config/AppPaths.java | 用环境变量或目录特征确定项目根 | 构造方法与 looksLikeRoot |
| web/ApiController.java | 对前端暴露 REST 接口 | query、graph、settings、sensors 方法 |

# 附录 B 术语速查

| 术语 | 简明解释 |
| --- | --- |
| RAG | 检索增强生成：先查知识再生成，让答案有外部依据 |
| token | 模型处理文本的基本单位，可以是字、子词或标点，对应词表 id |
| embedding | 把文本映射成语义向量，用于相似度计算 |
| ONNX | 开放神经网络交换格式，用计算图表示可移植模型 |
| ONNX Runtime | 执行 ONNX 计算图的推理引擎，本项目用 Java API 与本地库 |
| CLS pooling | 取序列起始 [CLS] 的最终隐藏向量表示整句 |
| L2 归一化 | 向量除以自身 L2 长度，使范数为 1 |
| 余弦相似度 | 两个向量夹角的余弦，归一化后等于点积 |
| LRU | 最近最少使用缓存淘汰，容量超限时移除最久未访问项 |
| GGUF | llama.cpp 使用的单文件模型格式，含权重与元数据 |
| 量化 | 用低位数表示权重以减小体积与所需内存，如 Q4_K_M |
| llama.cpp | 面向本地 CPU/GPU 推理的 C/C++ 引擎，本项目通过 Java 绑定调用 |
| JNI | Java Native Interface，让 Java 调用本地 C/C++ 动态库 |
| tokenizer | 将字符串切成 token 并映射为词表 id 的组件 |
| 二元组 bigram | 相邻两个字组成的片段，如“滑油压力”得到滑油、油压、压力 |
| 上下文 context | 模型一次可处理的 token 窗口，本项目 Llama 设置为 2048 |
| 贪心解码 | 每步选概率最高 token，温度 0、TopK 1 使输出更稳定 |
| Neo4j Driver | Neo4j 官方 Java 驱动，通过 Bolt 等协议执行 Cypher 查询 |
"""

TABLE_WIDTHS = {
    ("学习目标", "建议章节", "读完后的检查方式"): [3.4, 3.2, 11.1],
    ("顺序", "发生的事情", "输入与输出", "项目中的实现"): [1.3, 3.5, 5.0, 7.9],
    ("对比项", "bge-small-zh-v1.5", "Qwen2.5-0.5B-Instruct"): [2.8, 7.4, 7.5],
    ("字段", "含义", "后续用途"): [4.4, 5.8, 7.5],
    ("符号", "作用", "在本项目中的位置"): [2.3, 6.6, 8.8],
    ("输入名", "项目中的 dtype 与形状", "含义"): [3.2, 5.2, 9.3],
    ("缓存", "键与内容", "容量与生命周期"): [2.6, 6.4, 8.7],
    ("阶段", "使用工具", "做了什么", "是否属于日常运行"): [2.6, 4.1, 7.6, 3.4],
    ("规则", "分数", "例子与说明"): [6.2, 1.8, 9.7],
    ("信号", "主要强项", "主要盲区", "原始分范围与处理"): [2.6, 4.6, 4.6, 5.9],
    ("实体标签", "中文含义", "典型内容"): [4.4, 5.3, 8.0],
    ("关系名", "方向", "表达的语义"): [5.3, 4.0, 8.4],
    ("匹配来源", "原始加分规则"): [3.2, 14.5],
    ("名词", "含义", "在本项目中的体现"): [2.9, 7.0, 7.8],
    ("参数", "当前值", "含义"): [3.2, 6.1, 8.4],
    ("采样或约束参数", "当前值", "作用"): [4.1, 2.8, 10.8],
    ("响应字段", "来源"): [5.0, 12.7],
    ("缓存", "键或内容", "容量、位置与失效"): [2.6, 6.4, 8.7],
    ("异常情形", "代码行为", "响应中的可见证据"): [5.2, 6.2, 6.3],
    ("测点 id", "名称与单位", "当前值", "正常范围", "状态"): [4.3, 4.7, 1.8, 2.9, 4.0],
    ("Maven 依赖", "版本", "工作内容"): [7.2, 1.8, 8.7],
    ("运行材料", "是否在 JAR 内", "运行时从哪里找"): [4.7, 3.1, 9.9],
    ("环境变量", "作用"): [6.2, 11.5],
    ("日志或现象", "原因", "处理方法"): [6.4, 4.8, 6.5],
    ("指标", "当前结果", "怎样理解"): [4.8, 3.0, 9.9],
    ("指标", "实测", "说明"): [3.6, 5.3, 8.8],
    ("序号", "自测问题", "参考答案要点"): [1.2, 5.2, 11.3],
    ("文件或类", "主要职责", "阅读时先看什么"): [6.2, 6.4, 5.1],
    ("术语", "简明解释"): [5.2, 12.5],
}


def set_run_font(run, name=FONT_CN, size=None, bold=None, color=TEXT):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def set_style_font(style, name, size, color="000000", bold=None):
    style.font.name = name
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        style.font.bold = bold


def add_rich_text(paragraph, text, size=10.5, color=TEXT, bold=False):
    parts = re.split(r"(\*\*.+?\*\*|`[^`]+`)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            set_run_font(run, FONT_CN, size, True, color)
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            set_run_font(run, FONT_CODE, max(9.0, size - 1.0), bold, TEXT)
        else:
            run = paragraph.add_run(part)
            set_run_font(run, FONT_CN, size, bold, color)


def shade_paragraph(paragraph, fill):
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    p_pr.append(shd)


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=95, bottom=80, end=95):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for edge, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = OxmlElement(f"w:{edge}")
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "D9D9D9")
        borders.append(element)
    table._tbl.tblPr.append(borders)


def set_repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:tblHeader")
    marker.set(qn("w:val"), "true")
    tr_pr.append(marker)


def keep_row_together(row):
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:cantSplit")
    tr_pr.append(marker)


def add_table(doc, headers, rows):
    widths = TABLE_WIDTHS.get(tuple(headers))
    if widths is None:
        widths = [17.75 / len(headers)] * len(headers)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
    header_row = table.rows[0]
    set_repeat_header(header_row)
    keep_row_together(header_row)
    for index, header in enumerate(headers):
        cell = header_row.cells[index]
        cell.width = Cm(widths[index])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        shade_cell(cell, "1F3A5F")
        set_cell_margins(cell)
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(0)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.12
        add_rich_text(paragraph, header, 9.3, "FFFFFF", True)
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        keep_row_together(table.rows[-1])
        fill = "F1F6FA" if row_index % 2 else "FFFFFF"
        for index, value in enumerate(row):
            cell = cells[index]
            cell.width = Cm(widths[index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade_cell(cell, fill)
            set_cell_margins(cell)
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if index == 0 and len(value) <= 16 else WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.16
            add_rich_text(paragraph, value, 9.2, TEXT, False)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(4)


def add_code_block(doc, lines):
    # A single-row table with cantSplit keeps every code excerpt on one page.
    # Word can otherwise break a shaded multi-line paragraph across pages.
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.columns[0].width = Cm(17.2)
    set_table_borders(table)
    row = table.rows[0]
    keep_row_together(row)
    cell = row.cells[0]
    cell.width = Cm(17.2)
    shade_cell(cell, "F2F5F7")
    set_cell_margins(cell, top=105, start=130, bottom=105, end=130)
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.07
    for index, line in enumerate(lines):
        run = paragraph.add_run(line)
        set_run_font(run, FONT_CODE, 8.9, False, "172B3A")
        if index < len(lines) - 1:
            run.add_break()
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(1)
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.line_spacing = Pt(4)


def add_page_number_footer(section):
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("船擎智检非 Spring Boot 技术教程　·　第 ")
    set_run_font(run, FONT_CN, 8.5, False, MUTED)
    field_run = paragraph.add_run()
    set_run_font(field_run, FONT_CN, 8.5, False, MUTED)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        field_run._r.append(node)
    tail = paragraph.add_run(" 页")
    set_run_font(tail, FONT_CN, 8.5, False, MUTED)


def parse_blocks(text):
    lines = text.strip().splitlines()
    blocks = []
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        if not line.strip():
            index += 1
            continue
        if line.startswith("```"):
            code_lines = []
            index += 1
            while index < len(lines) and not lines[index].startswith("```"):
                code_lines.append(lines[index].rstrip())
                index += 1
            index += 1
            blocks.append(("code", code_lines))
            continue
        if line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
            index += 1
            continue
        if line.startswith("# "):
            blocks.append(("h1", line[2:].strip()))
            index += 1
            continue
        if line.startswith("- "):
            items = []
            while index < len(lines) and lines[index].startswith("- "):
                items.append(lines[index][2:].strip())
                index += 1
            blocks.append(("bullets", items))
            continue
        if line.startswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            rows = [[cell.strip() for cell in raw.strip("|").split("|")] for raw in table_lines]
            headers = rows[0]
            body = [row for row in rows[2:] if len(row) == len(headers)]
            blocks.append(("table", (headers, body)))
            continue
        blocks.append(("p", line.strip()))
        index += 1
    return blocks


def render_docx(blocks):
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.59)
    section.page_height = Cm(27.94)
    section.left_margin = Cm(1.9)
    section.right_margin = Cm(1.9)
    section.top_margin = Cm(1.75)
    section.bottom_margin = Cm(1.65)
    section.footer_distance = Cm(0.75)
    styles = doc.styles
    for style_name in ("Title", "Heading 1", "Heading 2", "Normal"):
        if style_name in styles:
            set_style_font(styles[style_name], FONT_CN, 10.5 if style_name == "Normal" else 15, "000000", style_name != "Normal")
    # The stock Title style carries a bottom rule; remove it so the cover is
    # determined only by typography and spacing.
    title_style_ppr = styles["Title"]._element.get_or_add_pPr()
    for border in title_style_ppr.findall(qn("w:pBdr")):
        title_style_ppr.remove(border)

    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_before = Pt(42)
    title.paragraph_format.space_after = Pt(8)
    title_run = title.add_run(TITLE)
    set_run_font(title_run, FONT_CN, 25, True, "000000")
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(12)
    sub_run = subtitle.add_run(SUBTITLE)
    set_run_font(sub_run, FONT_CN, 14, False, "333B44")
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.paragraph_format.space_after = Pt(24)
    meta_run = meta.add_run(META)
    set_run_font(meta_run, FONT_CN, 9.8, False, MUTED)
    overview = doc.add_paragraph()
    overview.paragraph_format.line_spacing = 1.38
    overview.paragraph_format.space_after = Pt(10)
    add_rich_text(
        overview,
        "这份教程用于学习船擎智检 Java 后端中除 Spring Boot 基础用法之外的关键技术。内容从一条故障问题出发，依次讲清知识数据、中文分词、bge 语义向量、ONNX Runtime Java、关键词与图谱融合、Qwen GGUF 与 llama.cpp 本地生成、遥测、离线部署和指标口径，并给出与源码对应的阅读地图和自测题。",
        10.8,
    )
    audience = doc.add_paragraph()
    audience.paragraph_format.line_spacing = 1.38
    add_rich_text(
        audience,
        "**适用读者**　已经学过 Java 基础、需要理解或维护本项目的同学，以及准备课程答辩的团队成员。每章的代码和参数以当前 Java 17 后端为准；准确率与性能数字均为团队内部自动回归口径。",
        10.8,
    )
    add_page_number_footer(section)

    first_heading = True
    for index, (kind, payload) in enumerate(blocks):
        if kind == "h1":
            paragraph = doc.add_paragraph(style="Heading 1")
            paragraph.paragraph_format.page_break_before = True
            first_heading = False
            paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(8)
            run = paragraph.add_run(payload)
            set_run_font(run, FONT_CN, 17, True, "000000")
        elif kind == "h2":
            paragraph = doc.add_paragraph(style="Heading 2")
            paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.space_before = Pt(10)
            paragraph.paragraph_format.space_after = Pt(4)
            run = paragraph.add_run(payload)
            set_run_font(run, FONT_CN, 12.5, True, "000000")
        elif kind == "p":
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.line_spacing = 1.34
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(5)
            paragraph.paragraph_format.widow_control = True
            paragraph.paragraph_format.keep_with_next = index + 1 < len(blocks) and blocks[index + 1][0] == "code"
            add_rich_text(paragraph, payload, 10.5)
        elif kind == "bullets":
            for item in payload:
                paragraph = doc.add_paragraph()
                paragraph.paragraph_format.left_indent = Cm(0.5)
                paragraph.paragraph_format.first_line_indent = Cm(-0.35)
                paragraph.paragraph_format.line_spacing = 1.3
                paragraph.paragraph_format.space_after = Pt(3)
                marker = paragraph.add_run("•　")
                set_run_font(marker, FONT_CN, 10.5, False, TEXT)
                add_rich_text(paragraph, item, 10.5)
        elif kind == "code":
            add_code_block(doc, payload)
        elif kind == "table":
            add_table(doc, payload[0], payload[1])

    doc.core_properties.title = TITLE
    doc.core_properties.subject = SUBTITLE
    doc.core_properties.author = "船擎智检项目组"
    doc.core_properties.keywords = "船擎智检,ONNX,ONNX Runtime,bge,GGUF,llama.cpp,RAG,教程"
    doc.save(DOCX_PATH)
    print(f"saved: {DOCX_PATH}")


def render_markdown():
    lines = [f"# {TITLE}", "", f"*{SUBTITLE}*", "", META, "", "---", ""]
    lines.extend(CONTENT.strip().splitlines())
    MD_PATH.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print(f"saved: {MD_PATH}")


def main():
    blocks = parse_blocks(CONTENT)
    render_docx(blocks)
    render_markdown()
    print(f"blocks: {len(blocks)}")


if __name__ == "__main__":
    main()

