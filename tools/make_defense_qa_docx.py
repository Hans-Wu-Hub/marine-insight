"""生成答辩问答准备 DOCX，内容与当前 Java 后端交付材料保持一致。"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "deliverables" / "船擎智检答辩问答准备.docx"

TITLE = "船擎智检项目答辩问答准备"
SUBTITLE = "面向船舶装备故障诊断智能问答系统"


def set_run_font(run, name="微软雅黑", size=None, bold=None, color=None):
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


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_table_borders(table):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "D9D9D9")
        borders.append(element)
    tbl_pr.append(borders)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    for index, width in enumerate(widths):
        table.columns[index].width = Cm(width)
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        cell.width = Cm(widths[index])
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_before = Pt(4)
        paragraph.paragraph_format.space_after = Pt(4)
        run = paragraph.add_run(header)
        set_run_font(run, "微软雅黑", 10.5, True, "FFFFFF")
        shade_cell(cell, "1F3A5F")
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        fill = "EEF3F8" if row_index % 2 else "FFFFFF"
        for index, value in enumerate(row):
            cell = cells[index]
            cell.width = Cm(widths[index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            shade_cell(cell, fill)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.space_after = Pt(3)
            if index == 0 or len(str(value)) <= 18:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(str(value))
            set_run_font(run, "微软雅黑", 10, False, "202631")
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return table


def add_question(doc, number, question, answer):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(5)
    paragraph.paragraph_format.line_spacing = 1.25
    question_run = paragraph.add_run(f"{number}. {question}  ")
    set_run_font(question_run, "微软雅黑", 11.5, True, "1F3A5F")
    answer_run = paragraph.add_run(answer)
    set_run_font(answer_run, "微软雅黑", 11.5, False, "202631")


def add_heading(doc, text, level=1):
    paragraph = doc.add_heading(level=level)
    run = paragraph.add_run(text)
    set_run_font(run, "微软雅黑", 15 if level == 1 else 12.5, True, "000000")
    paragraph.paragraph_format.space_before = Pt(10 if level == 1 else 7)
    paragraph.paragraph_format.space_after = Pt(5 if level == 1 else 3)
    return paragraph


def main() -> None:
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21.59)
    section.page_height = Cm(27.94)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)
    section.top_margin = Cm(1.7)
    section.bottom_margin = Cm(1.6)

    styles = doc.styles
    for style_name in ("Title", "Heading 1", "Heading 2"):
        if style_name in styles:
            set_style_font(styles[style_name], "微软雅黑", 15, "000000", True)
    set_style_font(styles["Normal"], "微软雅黑", 11, "202631")

    title_paragraph = doc.add_paragraph(style="Title")
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_paragraph.add_run(TITLE)
    set_run_font(title_run, "微软雅黑", 24, True, "000000")
    subtitle_paragraph = doc.add_paragraph()
    subtitle_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle_paragraph.add_run(SUBTITLE)
    set_run_font(subtitle_run, "微软雅黑", 12, False, "555F6E")
    subtitle_paragraph.paragraph_format.space_after = Pt(12)

    intro = doc.add_paragraph()
    intro.paragraph_format.line_spacing = 1.3
    run = intro.add_run(
        "本材料用于答辩前集中复习，按评委通常发问的顺序整理。它不提供逐字稿，"
        "而是让答辩人记住事实、口径和现场应答方式。凡是涉及数据来源、模型行为与评测口径的说法，"
        "都要与当前 Java 后端、测试报告和分工文档保持一致。"
    )
    set_run_font(run, "微软雅黑", 11.5, False, "202631")

    add_heading(doc, "评委通常怎么提问", 1)
    doc.add_paragraph("评委首先判断项目有没有真实工作量，然后沿着数据、图谱、检索、生成、评测和部署逐层追问。真正难回答的通常不是概念，而是数据来源是否可信、指标怎么算出来、模型会不会误导维修、系统能不能离线复现。").paragraph_format.line_spacing = 1.3
    add_table(
        doc,
        ["关注维度", "评委真正想确认", "答辩准备"],
        [
            ("背景与需求", "为什么不用普通搜索或直接调用大模型", "讲清船舶维修的离线、安全与可追溯约束"),
            ("知识与图谱", "645 条知识从哪来，实体关系是否真实", "明确 5 条人工核心，其余为规则构造"),
            ("RAG与模型", "检索是否有效，模型是否可能编造", "说明三路融合、证据回填和本地 Qwen"),
            ("工程与部署", "能否在普通 PC 离线运行并复现", "给出 Java 启动、内存、延迟与验证数据"),
            ("评测与边界", "97.3% 是否可信，失败题如何解释", "强调内部自动口径，专家盲评尚未完成"),
        ],
        [3.0, 7.2, 6.0],
    )

    add_heading(doc, "背景与需求类问题", 1)
    add_question(doc, 1, "为什么做船舶装备故障诊断这个项目？", "船舶在海上作业时很难随时联系专家，维修手册、故障案例和工程师经验分散，传统经验传递效率低。系统把这些知识整理成图谱，用检索增强生成把问题匹配到有依据的维修建议，目的是缩短响应时间并沉淀知识资产。")
    add_question(doc, 2, "为什么用 RAG，而不是直接让大模型回答？", "通用大模型可能编造设备参数和维修步骤，而船舶维修涉及高温、高压和电气安全，错误建议很危险。RAG 先检索命中知识，只让模型依据这条知识生成一句结论，原因、步骤和来源由后端回填，从而降低自由发挥的范围。")
    add_question(doc, 3, "和传统关键词检索、专家系统相比有什么不同？", "关键词检索能精确命中但难处理同义表达，传统专家系统依赖人工规则维护。本系统把关键词、语义向量和图谱结构三路结果融合，保留关键词的可解释性，又通过语义召回处理多种描述，再用图谱结构约束设备、部件和故障现象。")
    add_question(doc, 4, "为什么强调离线运行和轻量化？", "船端网络可能受限，不能依赖公网 API。项目使用本地 ONNX 向量模型和 Qwen 的 GGUF 量化权重，Java 运行时不需要外部服务。模型缓存约 742.5 MB，普通 CPU 即可运行。")

    add_heading(doc, "知识图谱与数据类问题", 1)
    add_question(doc, 5, "645 条知识是怎么来的？", "其中 5 条是人工整理的核心故障案例，包含设备、现象、原因、步骤和注意事项；560 条通用船机知识和 80 条电气知识按统一模板规则构造。当前没有声称这批模板知识是从命题单位原始手册自动抽取的。")
    add_question(doc, 6, "本体为什么设计成六类实体？", "设备系统、零部件、故障现象、故障原因、维修步骤和注意事项覆盖了诊断和处置的完整链路。现象只写可观测异常，原因拆成单一失效机制，步骤写成可执行动作，注意事项区分动力、液压、电气等风险。")
    add_question(doc, 7, "为什么既有 Neo4j，又有内存回退？", "正式环境配置 NEO4J_URI 后使用 Neo4j Java Driver 建立六个唯一约束并批量同步。未配置数据库时，Java 内存本体使用同一套节点和关系定义，保证离线演示和测试仍能运行。已用 Neo4j Community 5.26.2 实际验证 1,096 个实体和 7,248 条关系。")
    add_question(doc, 8, "知识图谱除了可视化，还参与问答吗？", "参与。本体结构检索会根据问题中的现象标题、设备、部件、原因和步骤名称计算结构分，并与语义分、关键词分融合排序。图谱不只是展示图，还为候选知识提供结构化约束。")
    add_question(doc, 9, "新设备或新案例怎么接入？", "先按术语规范整理现象、原因、步骤和注意事项，生成规范化 JSONL 知识单元，再重建向量缓存。若属于新风险类别，需要同时补充该类别应有的安全注意事项。")

    add_heading(doc, "RAG 与模型类问题", 1)
    add_question(doc, 10, "混合检索公式是什么，权重怎么定？", "融合分等于语义余弦分加 0.025 倍关键词分，再加 0.08 倍图谱结构分。关键词和语义分本身尺度不同，权重把它们调到相近贡献量级。这些是经验超参数，并不是理论最优，实际以 74 题回归结果为依据。")
    add_question(doc, 11, "三个检索信号分别解决什么问题？", "关键词处理行业术语和组合信号，例如滑油压力伴随温度升高；语义向量处理同义改写，例如油压不足和润滑压力低；图谱结构防止错误部件和错误故障相互混淆。")
    add_question(doc, 12, "为什么选 Qwen2.5-0.5B-Instruct？", "参数规模只有 0.49B，低于赛题上限，使用 Apache-2.0 许可，中文可读，CPU 上可运行。Java 端使用 GGUF 的 Q4_K_M 量化，体积约 491 MB，生成速度满足响应要求。")
    add_question(doc, 13, "模型会不会编造维修建议？", "模型只接收排名第一且通过阈值的一条知识，系统提示明确要求只依据给定知识回答，并且只生成一句不超过 24 个汉字的结论。原因、步骤、注意事项和来源编号由后端从知识库回填，不依赖模型自由生成。")
    add_question(doc, 14, "如果检索命中错误知识怎么办？", "系统先通过匹配阈值拒绝低分问题。74 题中仍保留两条边界失败，说明检索不是完美的。现场回答时可以指出失败属于同义竞争，例如增压器效率下降导致排温高被检索成增压器知识，后续可扩充别名和负样本。")
    add_question(doc, 15, "单轮响应为什么能控制在 3 秒内？", "启动时预热本地 Qwen 和 ONNX 向量模型，评测中的慢题不算预热。Java 后端 74 题实测平均约 532 毫秒，最大约 1.45 秒。重复问题还会命中进程内缓存。")

    add_heading(doc, "工程实现与性能类问题", 1)
    add_question(doc, 16, "为什么后端改成了 Java？", "应要求只重写后端并保持前端不变。Java 17 加 Spring Boot 完整复现原 API、三路检索、本地生成和图谱同步，运行时不导入 Python。Python 现在只负责模型下载、ONNX 导出、旧版对照和 HTTP 评测客户端。")
    add_question(doc, 17, "这和赛题要求的 Python 加 LangChain 是否冲突？", "原赛题推荐 Python 加 LangChain，但用户明确要求后端 Java 化。项目实现了等价的 Java RAG 流程，并用相同前端和 74 题数据重新验证。答辩时应承认这是对技术栈的替换，并说明功能与指标没有下降。")
    add_question(doc, 18, "前端为什么不用重写？", "前端只消费 REST 接口。Java 后端保持 /api/query、/api/graph、/api/monitoring、/api/settings 等路径和 JSON 字段不变，因此七个页面、历史对话、答案导出、图谱和报告状态都能直接使用。")
    add_question(doc, 19, "历史对话和答案导出是怎么实现的？", "前端把最近 50 组对话保存在浏览器 localStorage，刷新后仍可恢复。最近一轮答案可导出为 Markdown，内容包括问题、结论、原因、步骤、依据、来源和检索证据。")
    add_question(doc, 20, "Java 后端如何保证多请求安全？", "本地 Qwen 生成放在推理锁中，避免多线程同时操作同一个模型；配置和传感器快照也使用同步访问。Spring Boot 使用 Tomcat 线程池，正常单机并发下保持稳定。")

    add_heading(doc, "评测与口径类问题", 1)
    add_question(doc, 21, "74 题是怎么设计的？", "包含 68 条领域正例和 6 条非领域负例，覆盖主机滑油、排温、舵机液压、海水冷却、增压器和电气设备。题目由团队维护，不是命题单位官方题集。")
    add_question(doc, 22, "97.3% 最终解答准确率是怎么计算的？", "这是内部自动口径，要求命中正确条目、原因列表逐项一致、维修步骤一致、来源包含条目编号且结论非空。它不是领域专家盲评，不能在答辩中写成官方最终准确率。")
    add_question(doc, 23, "为什么还有两条失败题？", "增压器效率下降导致排温高被匹配到 KB-00538，操舵时油压忽高忽低被匹配到 KB-00184。两条题保留在报告中，用于说明边界情况。删除失败题只会让数字变好，但不反映真实检索能力。")
    add_question(doc, 24, "启动时间、内存和延迟怎么验证？", "在同一台 Windows 11 电脑上启动 Java JAR，记录 Spring Boot、llama.cpp 和 ONNX 的加载日志。实测启动约 5.9 秒，工作集约 920.6 MB，私有提交约 1357.4 MB，74 题平均 532.2 毫秒、最大 1450.8 毫秒。")
    add_question(doc, 25, "专家盲评是怎么安排的？", "deliverables 中有一份 74 行专家评测记录表，系统回答已预填，专家判定、评分、意见、代号和日期保持空白。最终准确率应等真实领域专家独立填写后统计，当前不能伪造。")

    add_heading(doc, "可扩展性与现场演示类问题", 1)
    add_question(doc, 26, "系统怎么支持更多装备类型？", "知识层增加新设备目录和故障模板，本体层为新增零部件和注意事项建立节点，向量层重建文档向量缓存。接口和前端不需要改动，知识编号应保持稳定。")
    add_question(doc, 27, "现场演示要注意什么？", "必须启动 Java 后端而不是直接打开 index.html，打开页面后等待右上角显示诊断服务已连接。演示顺序建议为诊断问答、历史导出、知识图谱切换、监测、报告状态更新。")
    add_question(doc, 28, "数据和模型有没有版权或安全问题？", "模型使用 MIT 和 Apache-2.0 许可，来源记录在模型清单中。不会在提交包中上传 API Key、原始敏感资料和模型权重，原始数据若由命题单位提供，应遵守不得外泄的要求。")
    add_question(doc, 29, "当前项目最大的不足是什么？", "真实手册抽取和专家盲评尚未完成，正式测试题还没有拿到，三分钟官方演示视频也未补录。答辩中主动说明这些待办项，比被追问后承认更有说服力。")

    add_heading(doc, "关键数据速查", 1)
    add_table(
        doc,
        ["项目", "当前值", "口径或说明"],
        [
            ("知识条目", "645 条", "5 条人工核心，560 条通用规则构造，80 条电气规则构造"),
            ("图谱实体与关系", "1,096 个实体，7,248 条关系", "六类实体，五类关系，Neo4j 与 Java 内存图一致"),
            ("召回率", "Recall@5 100%", "内部 74 题自动回归"),
            ("最终解答准确率", "97.3%，72/74", "内部自动口径，非专家盲评"),
            ("Top-1 精确匹配", "97.1%，66/68", "仅统计领域正例"),
            ("非领域拒绝率", "100%", "6 条负例全部未匹配"),
            ("单轮响应", "平均 532 ms，最大 1.45 s", "Java 后端 HTTP 实测"),
            ("资源占用", "约 921 MB 工作集", "当前电脑预热完成后"),
        ],
        [3.4, 5.4, 7.4],
    )

    add_heading(doc, "答辩前必须守住的三条口径", 1)
    for line in [
        "645 条知识中只有 5 条是人工核心案例，其余是规则构造，不能声称来自官方手册的完整自动抽取。",
        "97.3% 是内部自动评分口径，不是领域专家盲评，报告和材料中都已注明。",
        "当前交付的 Java 后端运行时不调用 Python；旧的可执行程序、PPT 和视频已标记为 Python 阶段 legacy。",
    ]:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.line_spacing = 1.25
        run = paragraph.add_run(line)
        set_run_font(run, "微软雅黑", 11.5, False, "202631")

    add_heading(doc, "答辩前检查清单", 1)
    add_table(
        doc,
        ["检查项", "通过标准"],
        [
            ("Java 后端启动", "运行 start.ps1 后访问 4173 端口，健康接口显示 Java 与本地模型"),
            ("问答链路", "滑油问题返回 KB-00184，电气问题返回 KB-200010"),
            ("图谱页面", "主机条目 15 节点 16 关系，电气条目 13 节点 12 关系"),
            ("历史与导出", "刷新后历史仍存在，Markdown 文件能下载"),
            ("报告状态", "状态从跟进中改为已完成，右侧预览和闭环数同步变化"),
            ("材料一致性", "PPT、视频、分工文档和测试报告均为 Java 版口径"),
        ],
        [5.0, 11.2],
    )

    doc.core_properties.title = TITLE
    doc.core_properties.subject = SUBTITLE
    doc.core_properties.author = "船擎智检项目组"
    doc.save(OUTPUT)
    print(f"saved: {OUTPUT}")


if __name__ == "__main__":
    main()
