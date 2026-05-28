"""把自动生成的文章和配图导出为可发布预览 PDF。"""

from __future__ import annotations

from difflib import SequenceMatcher
from pathlib import Path
from re import search, sub
from uuid import uuid4

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Flowable, Image, Paragraph, SimpleDocTemplate, Spacer

from game_wechat_agent.workflows.game_article.state import GameArticleState, GeneratedImageAsset


def export_article_pdf(state: GameArticleState) -> GameArticleState:
    """导出只包含发布正文和嵌入配图的 PDF 文件。"""

    article = state["article_output"]
    output_dir = Path("outputs") / "game_article" / "pdfs"
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{_slug(state.get('game_name', 'game-article'))}-{uuid4().hex[:8]}.pdf"

    font_name = _register_chinese_font()
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = _styles(font_name)
    story: list[Flowable] = []

    title = (
        article.title_candidates[0]
        if article.title_candidates
        else state["selected_topic"].title
    )
    story.append(Paragraph(title, styles["Title"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(article.summary, styles["Summary"]))
    story.append(Spacer(1, 12))

    cover_asset = next(
        (
            item
            for item in state.get("generated_images", [])
            if item.role == "cover" and item.output_path
        ),
        None,
    )
    if cover_asset:
        assert cover_asset.output_path is not None
        _append_image(story, cover_asset.output_path, max_width=160 * mm)
        story.append(Spacer(1, 12))

    inline_assets = [
        item
        for item in state.get("generated_images", [])
        if item.role == "inline" and item.output_path
    ]
    blocks = _publish_markdown_blocks(article.markdown)
    image_insertions = _inline_image_insertions(blocks, inline_assets)
    for index, block in enumerate(blocks):
        _append_markdown_block(story, block, styles)
        story.append(Spacer(1, _space_after_block(block)))
        for asset in image_insertions.get(index, []):
            assert asset.output_path is not None
            story.append(Spacer(1, 8))
            _append_image(
                story,
                asset.output_path,
                max_width=_inline_image_width(asset.size),
            )
            story.append(Spacer(1, 14))

    doc.build(story)
    return {"pdf_path": str(pdf_path)}


def _register_chinese_font() -> str:
    """注册常见中文字体，避免 PDF 中文乱码。"""

    candidates = [
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ]
    for path in candidates:
        if path.exists():
            pdfmetrics.registerFont(TTFont("ChineseFont", str(path)))
            return "ChineseFont"
    return "Helvetica"


def _styles(font_name: str) -> dict[str, ParagraphStyle]:
    """创建 PDF 段落样式。"""

    base = getSampleStyleSheet()
    return {
        "Title": ParagraphStyle(
            "Title",
            parent=base["Title"],
            fontName=font_name,
            fontSize=24,
            leading=34,
            spaceAfter=10,
            textColor=colors.HexColor("#202124"),
        ),
        "Summary": ParagraphStyle(
            "Summary",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=12,
            leading=21,
            textColor=colors.HexColor("#4b5563"),
            backColor=colors.HexColor("#f3f4f6"),
            borderPadding=10,
        ),
        "Heading1": ParagraphStyle(
            "Heading1",
            parent=base["Heading1"],
            fontName=font_name,
            fontSize=20,
            leading=28,
            spaceBefore=16,
            spaceAfter=8,
            textColor=colors.HexColor("#111827"),
        ),
        "Heading2": ParagraphStyle(
            "Heading2",
            parent=base["Heading2"],
            fontName=font_name,
            fontSize=18,
            leading=26,
            spaceBefore=18,
            spaceAfter=8,
            textColor=colors.HexColor("#1f2937"),
        ),
        "Heading3": ParagraphStyle(
            "Heading3",
            parent=base["Heading3"],
            fontName=font_name,
            fontSize=15,
            leading=22,
            spaceBefore=12,
            spaceAfter=6,
            textColor=colors.HexColor("#374151"),
        ),
        "Body": ParagraphStyle(
            "Body",
            parent=base["BodyText"],
            fontName=font_name,
            fontSize=12,
            leading=22,
            firstLineIndent=24,
            spaceAfter=6,
        ),
    }


def _publish_markdown_blocks(markdown: str) -> list[str]:
    """把发布 Markdown 切成段落，并过滤内部工作流栏目。"""

    internal_headers = {
        "## 标题候选",
        "## 推荐标题",
        "## 文章摘要",
        "## 关键事实与来源映射",
        "## 视觉重点建议",
        "## 写作风险",
        "## 待人工确认",
        "## 图片提示词",
        "## 来源",
    }
    blocks: list[str] = []
    skip_internal = False
    for raw_block in markdown.splitlines():
        block = raw_block.strip()
        if not block:
            continue
        if block in internal_headers:
            skip_internal = True
            continue
        if skip_internal and block.startswith("## "):
            skip_internal = block in internal_headers
            if skip_internal:
                continue
        if not skip_internal:
            blocks.append(block)
    return blocks


def _append_markdown_block(
    story: list[Flowable],
    block: str,
    styles: dict[str, ParagraphStyle],
) -> None:
    """把单个 Markdown 段落转换成 PDF 段落。"""

    if block.startswith("# "):
        return
    if block.startswith("## "):
        story.append(Paragraph(_escape_text(block[3:].strip()), styles["Heading2"]))
    elif block.startswith("### "):
        story.append(Paragraph(_escape_text(block[4:].strip()), styles["Heading3"]))
    elif block.startswith("- "):
        story.append(Paragraph("• " + _escape_text(block[2:].strip()), styles["Body"]))
    else:
        story.append(Paragraph(_escape_text(block), styles["Body"]))


def _inline_image_insertions(
    blocks: list[str],
    assets: list[GeneratedImageAsset],
) -> dict[int, list[GeneratedImageAsset]]:
    """根据图片提示词里的目标小节，把正文图插到对应段落附近。"""

    insertions: dict[int, list[GeneratedImageAsset]] = {}
    unmatched_assets: list[GeneratedImageAsset] = []
    for asset in assets:
        target_heading = _extract_target_heading(asset.prompt)
        target_index = (
            _target_insertion_index(blocks, target_heading) if target_heading else None
        )
        if target_index is None:
            unmatched_assets.append(asset)
            continue
        insertions.setdefault(target_index, []).append(asset)

    for asset, fallback_index in zip(
        unmatched_assets,
        _fallback_image_insertion_points(len(blocks), len(unmatched_assets)),
        strict=False,
    ):
        insertions.setdefault(fallback_index, []).append(asset)
    return insertions


def _extract_target_heading(prompt: str) -> str | None:
    """从“适合插入某某小节”这类提示词中提取目标小标题。"""

    quoted = search(r"适合插入[“\"]([^”\"]+)[”\"]", prompt)
    if quoted:
        return quoted.group(1).strip()

    unquoted = search(r"适合插入([^，,。:：]+?)(?:小节|段落|部分)", prompt)
    if unquoted:
        return unquoted.group(1).strip()
    return None


def _target_insertion_index(blocks: list[str], target_heading: str) -> int | None:
    """找到与目标标题最接近的小节，并返回适合插图的正文块索引。"""

    best_index: int | None = None
    best_score = 0.0
    for index, block in enumerate(blocks):
        if not block.startswith(("## ", "### ")):
            continue
        heading = block.lstrip("#").strip()
        score = _heading_similarity(heading, target_heading)
        if score > best_score:
            best_index = index
            best_score = score
    if best_index is None or best_score < 0.58:
        return None
    return _after_section_opening_index(blocks, best_index)


def _heading_similarity(heading: str, target: str) -> float:
    """计算两个中文标题的宽松相似度，允许模型提示词和正文标题略有差异。"""

    normalized_heading = _normalize_heading(heading)
    normalized_target = _normalize_heading(target)
    if not normalized_heading or not normalized_target:
        return 0.0
    if normalized_heading in normalized_target or normalized_target in normalized_heading:
        return 1.0
    return SequenceMatcher(None, normalized_heading, normalized_target).ratio()


def _normalize_heading(value: str) -> str:
    """去掉标题里的符号和空白，提升小标题匹配容错度。"""

    return sub(r"[\s，,。.!！?？:：;；“”\"'‘’《》、—\-#]+", "", value).lower()


def _after_section_opening_index(blocks: list[str], heading_index: int) -> int:
    """把图片放到目标小节的开头正文之后，而不是粗暴堆到文章尾部。"""

    next_index = heading_index + 1
    if next_index < len(blocks) and not blocks[next_index].startswith("#"):
        return next_index
    return heading_index


def _fallback_image_insertion_points(block_count: int, image_count: int) -> list[int]:
    """没有匹配到小标题时，才用均匀插入作为兜底。"""

    if block_count == 0 or image_count == 0:
        return []
    return [
        max(0, min(block_count - 1, round((index + 1) * block_count / (image_count + 1))))
        for index in range(image_count)
    ]


def _space_after_block(block: str) -> float:
    """根据段落类型控制留白，提升 PDF 阅读节奏。"""

    if block.startswith("## "):
        return 8
    if block.startswith("### "):
        return 7
    if block.startswith("- "):
        return 5
    return 7


def _append_image(story: list[Flowable], path: str, *, max_width: float) -> None:
    """按最大宽度等比插入图片。"""

    image = Image(path)
    ratio = max_width / image.imageWidth
    image.drawWidth = max_width
    image.drawHeight = image.imageHeight * ratio
    story.append(image)


def _inline_image_width(size: str) -> float:
    """按图片画幅调整正文图显示宽度，减少满篇同质感。"""

    if size == "1024x1536":
        return 105 * mm
    if size == "1024x1024":
        return 125 * mm
    return 150 * mm


def _escape_text(text: str) -> str:
    """转义 ReportLab Paragraph 支持的 XML 特殊字符。"""

    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _slug(value: str) -> str:
    """生成适合文件名的短标识。"""

    slug = sub(r"[^\w\u4e00-\u9fff-]+", "-", value.strip()).strip("-")
    return slug or "game-article"
