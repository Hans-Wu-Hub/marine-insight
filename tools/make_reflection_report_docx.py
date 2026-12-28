"""生成《管理后端开发小组完成项目的心得报告及课程改进建议》DOCX 源稿。"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "船擎智检_管理小组心得与课程改进建议.docx"

FONT = "微软雅黑"
INK = "1F2937"
NAVY = "1F3A5F"
MUTED = "5B6776"
LINE = "D6DEE7"


def font(run, size=11, bold=False, color=INK, name=FONT):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_borders(table):
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), LINE)
        borders.append(el)
    table._tbl.tblPr.append(borders)


def heading(doc, text, level=1):
    p = doc.add_heading(level=level)
    p.paragraph_format.keep_with_next = True
    if level == 1:
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        font(p.add_run(text), 15, True, NAVY)
    else:
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(4)
        font(p.add_run(text), 12.3, True, "0F5F59")
    return p


def para(doc, text, *, first_indent=True, size=11, color=INK, bold=False, before=0, after=5, line=1.55, align=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if first_indent:
        pf.first_line_indent = Cm(0.74)
    font(p.add_run(text), size, bold, color)
    return p


def bullet(doc, lead, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.6)
    pf.first_line_indent = Cm(-0.3)
    pf.space_before = Pt(1)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.5
    font(p.add_run("• "), 11, True, NAVY)
    if lead:
        font(p.add_run(lead), 11, True, INK)
    font(p.add_run(text), 11, False, INK)
    return p


def add_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    font(p.add_run("船擎智检项目组 · 小组管理心得与课程改进建议　　"), 8.5, False, "8A94A6")
    run = p.add_run()
    font(run, 8.5, False, "8A94A6")
    b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
    i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = " PAGE "
    e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
    run._r.append(b); run._r.append(i); run._r.append(e)


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.35)
    sec.right_margin = Cm(2.35)
    sec.top_margin = Cm(2.15)
    sec.bottom_margin = Cm(2.0)
    sec.footer_distance = Cm(0.9)
    style = doc.styles["Normal"]
    style.font.name = FONT
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), FONT)
    style.font.size = Pt(11)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    font(p.add_run("管理后端开发小组完成项目的心得报告"), 21, True, "111827")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(3)
    font(p.add_run("及对本课程的改进建议"), 17, True, "111827")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    font(p.add_run("——以“船擎智检”船舶装备故障诊断智能问答系统为例"), 11.5, False, MUTED)

    info = doc.add_table(rows=3, cols=4)
    info.alignment = WD_TABLE_ALIGNMENT.CENTER
    info.autofit = False
    set_borders(info)
    entries = [
        ("班级", "24 软工 03 班", "项目名称", "船擎智检——船舶装备故障诊断智能问答系统"),
        ("项目组", "吴忧、李浚加、邓荣祺、李睿峰、王晨屹", "报告类型", "小组管理心得与课程改进建议"),
        ("执笔", "吴忧（项目负责人，学号 20244350305）", "日期", "2026 年 12 月 28 日"),
    ]
    widths = [1.65, 7.05, 1.7, 5.8]
    for r_idx, row in enumerate(entries):
        for c_idx, value in enumerate(row):
            cell = info.cell(r_idx, c_idx)
            cell.width = Cm(widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade(cell, "EEF4F6" if c_idx % 2 == 0 else "FFFFFF")
            cp = cell.paragraphs[0]
            cp.paragraph_format.space_before = Pt(4)
            cp.paragraph_format.space_after = Pt(4)
            font(cp.add_run(value), 9.7, c_idx % 2 == 0, NAVY if c_idx % 2 == 0 else INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    para(
        doc,
        "本报告从项目负责人的视角，回顾“船擎智检”Java 后端开发小组在课程设计中的组织方式、协作机制、质量控制、风险管理与交付过程，"
        "既总结仍然有效的做法，也如实记录暴露出的不足，并结合团队亲身体验提出对后端开发技术课程的改进建议，供任课教师和后续同学参考。",
        first_indent=True,
    )

    heading(doc, "一、项目概况与小组分工", 1)
    para(
        doc,
        "“船擎智检”是一套面向船舶装备故障诊断的智能问答系统。项目最初以 Python 原型验证业务流程，后来按照课程要求只重写后端，"
        "将默认运行后端完整迁移到 Java 17 + Spring Boot 3.4.5，同时保持原有 HTML、CSS、JavaScript 前端及七个页面的接口路径和字段不变。"
        "迁移后的 Java 后端负责 REST 接口、三路混合检索、本地 ONNX 语义向量、llama.cpp 本地生成、知识图谱、设备遥测、配置持久化与降级回退。"
        "对课程设计而言，这不仅是一次语言替换，更是一次围绕“接口不能乱、功能不能少、指标还要能复现”的工程协作训练。",
    )
    para(
        doc,
        "小组共有五名成员，按技术模块划分职责。分工不是简单按“谁写哪几个文件”切块，而是按可验收的交付物确定主责人：每个人既要完成自己的代码，也要说明接口、测试方法、交付材料和已知边界。",
    )

    member_rows = [
        ("成员一", "吴忧", "20244350305", "项目负责人、Java RAG 与后端架构", "总体方案、Spring Boot 接口与问答编排、三路检索、ONNX bge、llama.cpp Qwen、接口协调与版本汇总"),
        ("成员二", "李浚加", "20244350303", "Java 知识图谱与数据工程", "OntologyService、GraphDatabaseService、知识仓储、遥测与 UCI 数据、本体的六类实体和五类关系"),
        ("成员三", "邓荣祺", "20244350309", "前端与交互设计", "保留原七个页面并与 Java API 联调，历史对话、答案导出、图谱可视化、诊断报告状态管理"),
        ("成员四", "李睿峰", "20244350320", "算法评测与质量保障", "JUnit 集成测试、74 题 HTTP 回归、延迟与资源统计、失败题分析、专家评测记录表"),
        ("成员五", "王晨屹", "20244350332", "部署、文档与展示", "Maven/JAR、JRE 17 与 Docker、模型清单、调用关系图、代码截图、说明文档与成员分包"),
    ]
    t = doc.add_table(rows=1, cols=5)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_borders(t)
    ws = [1.3, 1.35, 2.65, 2.8, 8.2]
    heads = ["成员", "姓名", "学号", "角色", "主要分工与交付"]
    for i, h in enumerate(heads):
        c = t.rows[0].cells[i]; c.width = Cm(ws[i]); shade(c, NAVY)
        cp = c.paragraphs[0]; cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(3); cp.paragraph_format.space_after = Pt(3)
        font(cp.add_run(h), 9.6, True, "FFFFFF")
    for r_idx, row in enumerate(member_rows, start=1):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            c = cells[i]; c.width = Cm(ws[i]); shade(c, "F3F7F9" if r_idx % 2 == 0 else "FFFFFF")
            cp = c.paragraphs[0]; cp.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cp.paragraph_format.space_before = Pt(3); cp.paragraph_format.space_after = Pt(3)
            cp.paragraph_format.line_spacing = 1.22
            if i < 3:
                cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            font(cp.add_run(str(val)), 9.2, i == 1, INK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

    heading(doc, "二、管理小组完成项目的主要做法", 1)
    heading(doc, "（一）先把交付物说清楚，再倒排任务", 2)
    para(
        doc,
        "项目启动时，小组没有急着平均分配代码行数，而是先把最终要交的东西列出来：可启动的 Java 后端、可访问的七个前端页面、645 条知识数据、1,096 个实体和 7,248 条关系、74 题回归数据、测试报告、专家评测记录表、概要介绍、详细方案、PPT 与演示文稿，以及五位成员各自可独立阅读的代码包。"
        "交付物明确后，再把任务倒排到“知识数据与图谱、检索与生成、接口与前端联调、测试与性能、部署与文档”几个阶段。这样安排的好处是，每个人知道自己做到什么程度才算完成，也避免最后阶段才发现接口、数据格式和文档口径对不上。",
    )
    para(
        doc,
        "负责人在这方面的主要工作不是替成员写完代码，而是持续确认三件事：当前最关键的风险是什么、谁负责把它消掉、消掉以后用什么证据验收。比如把后端从 Python 迁移到 Java 时，最重要的风险不是某个算法暂时写得慢，而是接口字段变化导致前端整条链路失效，因此我们把“前端不改、接口路径与字段兼容、原有功能不回退”作为迁移阶段的硬验收条件。",
    )

    heading(doc, "（二）用接口契约、代码归属和统一入口划清协作边界", 2)
    para(
        doc,
        "后端项目最容易出现的协作问题，是模块之间对数据结构理解不一致。为了解决这个问题，小组把接口和数据契约放在实现之前：前端只通过既有 REST 接口取数据，Java 后端保持 /api/query、/api/knowledge、/api/graph、/api/monitoring、/api/settings 等路径和字段不变；知识单元以 JSONL 存储，每条记录固定包含编号、标题、设备、分类、概述、原因权重、处置步骤、注意事项、标签、关键词、来源与版本；本体层统一使用设备系统、零部件、故障现象、故障原因、维修步骤、注意事项六类实体，以及包含部件、发生于、导致、解决方案、安全注意五类关系。"
        "接口和字段先稳定下来，成员三的前端联调、成员四的 HTTP 测试和成员二的图谱展示才能在同一个契约上推进。",
    )
    para(
        doc,
        "与此同时，我们用代码归属清单和 README 分工表记录每个文件的主责人。成员可以修改其他模块的接口调用，但涉及字段、路径或评分逻辑的变更要先沟通，再由主责人确认。最终交付的成员包并不是把同一套代码重复复制五份，而是每个人主责源码、说明文档、学习操作文档和网站快照的组合，便于教师检查“谁做了什么”，也便于成员在答辩时讲清自己的部分。",
    )

    heading(doc, "（三）把测试、指标和口径管理与功能开发放在同等位置", 2)
    para(
        doc,
        "在这个项目里，最容易让一个演示看起来“很聪明”的地方，是模型生成的句子；但最容易在答辩中暴露问题的，也是这句话到底有没有依据、指标到底怎么算。因此小组在分工中专门设置了评测与质量保障角色，把测试设计、失败题保留和口径说明作为独立交付物，而不是开发完成后的附带工作。",
    )
    para(
        doc,
        "具体做法包括：用 JUnit 5 与 Spring Boot Test 编写五个集成测试，覆盖健康检查、知识与图谱接口契约、本地 RAG 三路证据、电气题命中与无关问题拒答、监测刷新和设置读取；再实际启动可执行 JAR，经 HTTP 逐题调用 /api/query 完成 74 题回归，其中 68 道领域正例、6 道非领域负例。测试报告明确写出 Recall@5、自动口径最终解答准确率、Top-1 精确匹配、非领域拒绝率、平均响应、P95、最大响应、启动时间、工作集和私有提交内存等指标，同时也把两条边界失败题原样保留下来。"
        "我们统一了一个原则：凡是内部自动回归结果，都标注“内部自动回归，不是专家盲评”；专家评测表的判定栏保持空白，交给真正的领域专家独立填写。这个原则看起来让汇报数字没那么“漂亮”，但避免了把内部评测包装成专家结论，也让后续改进有真实依据。",
    )

    heading(doc, "（四）用文档、运行截图和打包清单固化阶段成果", 2)
    para(
        doc,
        "课程设计末期，很多小组会把大量时间花在“最终到底交哪个版本”上。我们的做法是把文档和打包当成独立阶段，指定成员五负责统一版本与交付清单：所有成员先冻结自己主责的代码和说明，再进行 Maven 构建、JUnit 与 74 题回归，随后更新测试报告、调用关系图、代码截图、网站快照、PPT 和演示讲解文稿，最后统一打包。"
        "为了让答辩和后续使用更直观，我们在文档中加入了当前 Java 后端实际运行时的页面截图，并在新版答辩 PPT 中使用真实的智能诊断、设备监测、知识图谱、系统设置等页面，而不是只放概念图或设计稿。历史 Python 原型、旧版 PPT、旧版视频和轻量可执行程序被单独放入 legacy-python 目录并标注阶段，避免与当前 Java 版本混淆。",
    )

    heading(doc, "（五）对关键变更做隔离，保留可回退路径", 2)
    para(
        doc,
        "本项目中途经历了从 Python 后端到 Java 后端的完整重写，这是最大的范围变更之一。回头看，能够平稳完成迁移，主要依靠三条隔离原则：第一，保留旧版代码和数据作为对照，不把旧文件直接删掉；第二，先验证接口是否兼容，再迁移内部算法；第三，迁移后沿用同一批 74 题数据、同一个前端页面和同一套指标口径重新测试。"
        "在系统设计上，同样保留了降级路径：没有配置 Neo4j 时使用 Java 内存本体，没有可用远端模型时回退到本地 Qwen GGUF，本地模型不可用时回退到知识库摘要模板，检索分数低于阈值时直接拒答而不调用生成模型。对小组协作而言，这种“主路径清楚、异常路径有兜底、切换有明确标识”的思路，也减少了联调时互相等待的情况。",
    )

    heading(doc, "三、项目完成情况", 1)
    para(
        doc,
        "经过多轮迭代，Java 后端主代码形成 17 个 Java 源文件、8 个包，对外提供 14 个 REST 端点；前端保持七个页面和原有交互不变。知识库包含 645 条知识，图谱由同一批知识构建为六类实体、1,096 个实体和 7,248 条关系；语义检索由 ONNX Runtime Java 加载 bge-small-zh-v1.5，生成由 llama.cpp Java 绑定加载 Qwen2.5-0.5B-Instruct 的 Q4_K_M 量化权重，运行时不导入或调用 Python，也不依赖公网 API。"
    )
    para(
        doc,
        "在内部 74 题自动回归中，Recall@5 达到 100%，自动口径最终解答准确率 97.3%（72/74），Top-1 精确匹配 97.1%（66/68 正例），非领域拒绝率 100%；平均单轮响应 532.2 毫秒，P95 为 1,336.6 毫秒，最大 1,450.8 毫秒；启动约 6 秒，工作集约 921 MB，私有提交约 1,357 MB。需要再次说明，这些数据是团队内部自动回归结果，不是领域专家盲评，也不能替代正式比赛或课程专家组的评分。",
    )
    para(
        doc,
        "从课程学习角度看，小组完成了从“能演示的原型”到“结构清楚、可测试、可离线部署、材料可复核的工程原型”的转变。成员一和成员二更深入地理解了 Spring Boot 服务组织、ONNX Runtime Java、llama.cpp Java 绑定、图谱建模和结构化检索；成员三完成了前后端多轮联调；成员四建立了以数据为依据的测试与汇报口径；成员五通过打包、截图、模型清单和文档同步，训练了把工程成果转化为可交付材料的能力。",
    )

    heading(doc, "四、问题、不足与反思", 1)
    heading(doc, "（一）知识数据来源仍是最大短板", 2)
    para(
        doc,
        "645 条知识中，只有 5 条是人工整理的核心故障案例，560 条通用船机知识和 80 条电气知识按照统一模板规则构造。这样的结构适合验证系统流程、检索融合和离线部署，却不能等同于从命题单位真实维护手册、维修报告和海损案例中完成的高质量知识抽取。项目过程中，小组在文档和汇报里始终保留了“真实手册自动抽取尚未完成”的说明。反思来看，如果时间允许，应在项目早期就建立标注规范、抽取样本和人工复核表，把“数据从哪来、标注谁负责、版本怎么管”与代码开发同步推进，而不是在系统功能基本完成后再补数据说明。",
    )
    heading(doc, "（二）评测严谨性还需要加强", 2)
    para(
        doc,
        "内部 74 题回归说明系统在同口径下可复现、可比较，但数据集由团队维护，不是命题单位官方测试集；自动口径的 97.3% 与领域专家盲评也不是一回事。项目保留了“增压器效率下降导致排温高被匹配到增压器条目”和“操舵时油压忽高忽低被匹配到滑油条目”两条边界失败题。它们提醒我们，检索系统在语义相近、设备相近的边界场景下仍会混淆。后续应提前设计独立测试题、盲评流程、评分一致性检查和错误分析表，把失败样本作为知识库别名扩充和负样本训练的依据，而不是只追求指标好看。",
    )
    heading(doc, "（三）对关键成员的依赖与交接成本", 2)
    para(
        doc,
        "虽然 README、代码归属清单和成员说明已经较完整，但部分底层细节仍集中在少数主责成员手中，例如 ONNX 文档向量缓存、llama.cpp 原生库加载、Neo4j 同步脚本和历史评测脚本。一旦需要大改模型、缓存格式或图谱同步策略，其他成员往往需要重新阅读较多代码才能接手。反思来看，分工可以按照模块划分，但关键模块至少应有两名成员理解其运行链路；交接时应留下最小复现命令、输入输出样例和常见错误说明，而不只是文件列表。",
    )
    heading(doc, "（四）工程化能力还有提升空间", 2)
    para(
        doc,
        "当前数据层以 JSONL 文件加只读内存索引为主，图谱可选同步 Neo4j，这种设计适合单机离线演示和课程设计，但在真实生产环境中仍缺少关系数据库的事务管理、集中式鉴权、审计日志、服务监控、限流熔断和高并发压测。项目虽然为本地模型推理加入同步保护、LRU 缓存和降级回退，并做了 74 题单轮响应统计，但没有完成长时间稳定性与多并发请求测试。对“后端开发技术”课程而言，这些恰好是可以进一步增加训练深度的方向。",
    )
    heading(doc, "（五）过程材料和版本管理需要更早规范化", 2)
    para(
        doc,
        "项目迭代过程中，曾出现旧版 PPT、旧版演示视频、旧版可执行程序与当前 Java 后端口径不一致的问题，后来通过把所有旧材料移入 legacy-python 并标注阶段、重新生成 Java 版介绍材料、统一 README 和演示文稿来解决。这个过程让我们体会到，文档和演示材料如果只在最后补齐，很容易残留旧版本的模型、技术栈或指标。最稳妥的方法是从项目开始就建立版本清单、变更记录和报废材料目录，让“当前版”和“历史版”始终分开。",
    )

    heading(doc, "五、小组协作与个人心得", 1)
    para(
        doc,
        "作为项目负责人，我最大的体会是，技术负责人不等于“写得最多的人”，更重要的是把目标拆清楚、把接口定下来、把风险提前摆到桌面上，并让每个成员都能独立完成自己那一块。项目早期，我也曾习惯直接看功能是否跑通，后来逐渐意识到，没有纳入测试、指标和交付物清单的功能并不稳固；没有写进 README 和说明文档的分工，在答辩时也很难解释清楚。"
    )
    para(
        doc,
        "从整个小组来看，三条经验最有价值。第一，先写清楚接口和分工，再动手写代码，协作成本会明显下降；第二，测试和文档不是负担，它们把“我觉得能跑”变成“别人也能验证”，尤其是 74 题回归、失败题保留和真实页面截图，让项目从口头说明变成可检查的证据；第三，面对能力边界要实事求是，模型小、数据有限、专家评测未完成并不可怕，可怕的是把这些限制藏起来。把限制讲清楚，反而能赢得评委的信任，也为后续改进指明方向。"
    )

    heading(doc, "六、对本课程改进建议", 1)
    suggestions = [
        ("在课程中增加“小型工程管理”训练。", "很多同学第一次做多人项目时，只会把任务按文件平均分开，结果在接口、命名、数据格式和文档上反复返工。建议在课程前半段安排一次 WBS、角色分工表、接口约定和里程碑评审，让每个组提交团队协作规则，并在期中和期末按同一套规则验收。" ),
        ("补充数据库事务、缓存、并发、安全和可观测性等后端实验。", "课程设计目前容易集中在 REST 接口和业务功能，本次项目的数据层仍以文件为主，虽然能够说明离线部署，但距离生产后端还有差距。建议在课程中增加关系数据库建模与事务、Redis 缓存、消息队列、接口鉴权、日志追踪、健康检查和压测等模块，并要求学生至少在一个综合项目中贯通使用。" ),
        ("把版本控制和代码评审纳入过程考核。", "建议要求学生使用 GitHub、Gitee 或校内 Git 平台提交代码，保留有意义的 commit、分支、Issue 或 Pull Request 记录，并开展至少一次同伴代码评审。评价时不只看最终仓库是否“能跑”，也看提交是否体现真实分工、修改说明是否清楚、是否留有回滚和版本记录。" ),
        ("强化测试设计与评测方法教学。", "除了给出功能测试示例，建议课程系统讲解单元测试、集成测试、接口测试、端到端测试和性能测试的区别，并引导学生编写独立测试集、记录失败样例、分析边界条件。对于 AI/RAG 类项目，还应补充自动化评测与专家盲评的差异、准确率口径和可复现实验记录。" ),
        ("增加 AI 后端与本地部署专题。", "本次项目使用 ONNX Runtime Java 和 llama.cpp Java 绑定加载本地模型，涉及模型导出、量化格式、线程数、上下文长度、内存占用、生成约束和回退链。建议课程在选做模块中增加“轻量化模型部署与推理服务”专题，讲解模型服务化、限流、超时、缓存、降级和离线交付，同时提醒学生避免把生成式模型的自由输出直接当成可靠业务结论。" ),
        ("统一文档模板，并把演示材料纳入版本冻结。", "建议课程提供 README、接口文档、测试报告、部署说明、项目简介 PPT 和演示视频的格式模板，要求所有图片来自真实运行截图或可复现实验，旧版材料须明确标注。答辩前可设置一次“材料一致性检查”，重点核对技术栈、模型名称、数据来源、测试指标和分工表是否一致。" ),
        ("完善团队评价与过程支持机制。", "建议课程采用“过程评价 + 最终成果 + 现场答辩 + 组内互评”的综合方式，允许组内互评反映实际投入和贡献；同时安排阶段性答疑、教师或助教代码走查，对方向偏差和进度风险及时提醒。对于表现突出的工程实践、测试深度或文档质量，可以设置加分项而不是只按功能数量评分。" ),
    ]
    for i, (lead, body) in enumerate(suggestions, start=1):
        bullet(doc, f"建议 {i}：{lead}", body)

    heading(doc, "七、结语", 1)
    para(
        doc,
        "“船擎智检”项目让我们第一次完整经历了从需求理解、数据准备、后端实现、前后端联调、测试评测到文档交付的全过程。项目仍有知识数据不够真实、专家评测尚未完成、高并发和长时稳定测试不足等遗憾，但小组已经把能够验证的部分做扎实，把还不能保证的部分如实标注。对后端开发小组而言，真正的收获不是做出一个看起来功能很多的演示，而是学会用工程方法把不确定的问题拆开、验证、记录并交给下一位同学继续推进。感谢任课老师和助教在课程中的指导，也感谢每位成员在分工和联调中的投入。"
    )

    add_footer(sec)
    doc.core_properties.title = "管理后端开发小组完成项目的心得报告及对本课程的改进建议"
    doc.core_properties.author = "船擎智检项目组（执笔：吴忧）"
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
