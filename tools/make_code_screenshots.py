"""从当前真实源码生成关键代码截图，供提交文档引用。"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import JavaLexer, JavascriptLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, String, Token


ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs"
FONT_DIR = Path("C:/Windows/Fonts")

SHOTS = [
    ("code_ontology.png", "java-backend/src/main/java/com/marineinsight/graph/OntologyService.java", "船擎智检 Java · 六类实体、五类关系与安全规则", [(17, 84)], JavaLexer()),
    ("code_graph_store.png", "java-backend/src/main/java/com/marineinsight/graph/GraphDatabaseService.java", "船擎智检 Java · Neo4j Driver 约束、同步与规模统计", [(35, 109)], JavaLexer()),
    ("code_local_llm.png", "java-backend/src/main/java/com/marineinsight/ml/LocalLlamaService.java", "船擎智检 Java · llama.cpp Qwen GGUF 证据约束生成", [(107, 177)], JavaLexer()),
    ("code_retrieval_fusion.png", "java-backend/src/main/java/com/marineinsight/retrieval/RetrieverService.java", "船擎智检 Java · 语义、关键词、图谱三路融合", [(46, 116)], JavaLexer()),
    ("code_qa_chain.png", "java-backend/src/main/java/com/marineinsight/rag/QaService.java", "船擎智检 Java · RAG 编排、工况与证据回填", [(36, 110)], JavaLexer()),
    ("code_app.png", "app.js", "船擎智检 · 图谱加载、历史对话保存与报告状态更新", [(218, 230), (1351, 1370), (1923, 1938)], JavascriptLexer()),
]

COLORS = {
    "plain": "#24292f",
    "comment": "#6e7781",
    "keyword": "#0550ae",
    "string": "#0a7b4b",
    "number": "#b42318",
    "name": "#8250df",
    "operator": "#0969da",
}


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


def _color_for(token_type) -> tuple[str, bool]:
    if token_type in Comment:
        return COLORS["comment"], False
    if token_type in Keyword:
        return COLORS["keyword"], True
    if token_type in String:
        return COLORS["string"], False
    if token_type in Number:
        return COLORS["number"], False
    if token_type in Name.Function or token_type in Name.Class or token_type in Name.Builtin:
        return COLORS["name"], False
    if token_type in Operator:
        return COLORS["operator"], False
    return COLORS["plain"], False


def _ascii_only(text: str) -> bool:
    return all(ord(char) < 128 for char in text)


def _render_shot(filename: str, source: str, title: str, ranges: list[tuple[int, int]], lexer) -> Path:
    source_lines = Path(ROOT / source).read_text(encoding="utf-8").splitlines()
    rows: list[tuple[int | None, str]] = []
    for part_index, (start, end) in enumerate(ranges):
        if part_index:
            rows.append((None, ""))
        for number in range(start, end + 1):
            if number <= len(source_lines):
                rows.append((number, source_lines[number - 1].expandtabs(4)))

    fonts = {
        "regular": _font("consola.ttf", 16),
        "bold": _font("consolab.ttf", 16),
        "cjk": _font("msyh.ttc", 16),
        "cjk_bold": _font("msyhbd.ttc", 16),
        "number": _font("consola.ttf", 13),
        "title": _font("msyhbd.ttc", 16),
        "meta": _font("msyh.ttc", 12),
    }
    prepared = []
    for number, line in rows:
        styled = []
        if number is not None:
            for token_type, value in lex(line, lexer):
                color, bold = _color_for(token_type)
                for char in value:
                    if ord(char) < 32:
                        continue
                    if _ascii_only(char):
                        font = fonts["bold"] if bold else fonts["regular"]
                    else:
                        font = fonts["cjk_bold"] if bold else fonts["cjk"]
                    styled.append((char, font, color))
        prepared.append((number, styled))

    measure = ImageDraw.Draw(Image.new("RGB", (10, 10), "white"))
    code_width = 0
    for _, styled in prepared:
        code_width = max(code_width, sum(measure.textlength(char, font=font) for char, font, _ in styled))
    width = max(1360, int(code_width) + 132)
    header_height = 46
    top_padding = 24
    bottom_padding = 24
    line_height = 23
    height = header_height + top_padding + bottom_padding + len(prepared) * line_height
    image = Image.new("RGB", (width, height), "#ffffff")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, width, header_height), fill="#22252e")
    draw.rectangle((0, 0, 5, header_height), fill="#009688")
    draw.text((22, 11), title, font=fonts["title"], fill="#ffffff")
    meta = f"{source}  ·  {', '.join(f'L{start}–L{end}' for start, end in ranges)}"
    meta_width = draw.textlength(meta, font=fonts["meta"])
    draw.text((width - meta_width - 22, 14), meta, font=fonts["meta"], fill="#c3cad5")

    code_x = 72
    baseline = header_height + top_padding + 15
    for row_index, (number, styled) in enumerate(prepared):
        y = baseline + row_index * line_height
        if number is None:
            draw.line((code_x, y - 4, width - 28, y - 4), fill="#d8dee4", width=1)
            continue
        draw.rectangle((0, y - 17, 52, y + 5), fill="#f6f8fa")
        number_text = str(number)
        number_width = draw.textlength(number_text, font=fonts["number"])
        draw.text((45 - number_width, y - 1), number_text, font=fonts["number"], fill="#8c959f")
        x = code_x
        for char, font, color in styled:
            draw.text((x, y), char, font=font, fill=color, anchor="ls")
            x += draw.textlength(char, font=font)
    output = OUT_DIR / filename
    image.save(output, optimize=True)
    print(f"saved: {output} {image.size}")
    return output


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for shot in SHOTS:
        filename, source, title, ranges, lexer = shot
        _render_shot(filename, source, title, ranges, lexer)


if __name__ == "__main__":
    main()
