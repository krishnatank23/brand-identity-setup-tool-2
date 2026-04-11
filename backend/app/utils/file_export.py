"""
File export utilities – generate PDF and DOCX brand kits.
"""
from pathlib import Path
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
)

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


EXPORT_DIR = Path("exports")
EXPORT_DIR.mkdir(exist_ok=True)


SECTION_ORDER = [
    ("idea_discovery", "💡 Idea Discovery"),
    ("market_research", "📊 Market Research"),
    ("competitor_analysis", "🔍 Competitor Analysis"),
    ("brand_strategy", "🎯 Brand Strategy"),
    ("visual_identity_agent", "🎨 Visual Identity Direction"),
    ("content_agent", "📝 Brand Content"),
    ("guidelines_agent", "📋 Brand Guidelines"),
    ("export_agent", "📦 Export Summary"),
]

SECTION_INTROS = {
    "idea_discovery": "Business idea clarity, audience fit, and problem framing.",
    "market_research": "Market momentum, growth signals, and demand indicators.",
    "competitor_analysis": "Competitive landscape, positioning pressure, and white-space gaps.",
    "brand_strategy": "Core mission, values, archetype, and brand positioning foundation.",
    "visual_identity_agent": "Visual direction including logo concept, palette, typography, and references.",
    "content_agent": "Voice, key messaging pillars, social bios, and CTA language.",
    "guidelines_agent": "Usage guidance to keep branding consistent across channels.",
    "export_agent": "Export paths and final brand kit packaging details.",
}


# ── PDF Generation ────────────────────────────────────────────────────

def _labelize(key: str) -> str:
    return key.replace("_", " ").strip().title()


def _format_scalar(value) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _build_executive_summary(brand_data: dict) -> list[str]:
    naming = brand_data.get("naming", {}) if isinstance(brand_data.get("naming", {}), dict) else {}
    strategy = brand_data.get("brand_strategy", {}) if isinstance(brand_data.get("brand_strategy", {}), dict) else {}
    personality = strategy.get("brand_personality", {}) if isinstance(strategy.get("brand_personality", {}), dict) else {}
    visual = brand_data.get("visual_identity_agent", {}) if isinstance(brand_data.get("visual_identity_agent", {}), dict) else {}

    items: list[str] = []
    if naming.get("brand_name"):
        items.append(f"Brand Name: {naming.get('brand_name')}")
    if naming.get("tagline"):
        items.append(f"Tagline: {naming.get('tagline')}")
    if visual.get("design_style"):
        items.append(f"Design Style: {visual.get('design_style')}")
    if strategy.get("brand_mission"):
        items.append(f"Mission: {strategy.get('brand_mission')}")
    if strategy.get("positioning_statement"):
        items.append(f"Positioning: {strategy.get('positioning_statement')}")
    if personality.get("archetype"):
        items.append(f"Archetype: {personality.get('archetype')}")

    return items[:5]


def _format_lines(value, indent: int = 0) -> list[str]:
    prefix = "  " * indent

    if isinstance(value, dict):
        lines: list[str] = []
        for key, item in value.items():
            if isinstance(item, (dict, list)):
                lines.append(f"{prefix}{_labelize(key)}:")
                lines.extend(_format_lines(item, indent + 1))
            else:
                lines.append(f"{prefix}{_labelize(key)}: {_format_scalar(item)}")
        return lines

    if isinstance(value, list):
        lines: list[str] = []
        for item in value:
            if isinstance(item, (dict, list)):
                lines.append(f"{prefix}-")
                lines.extend(_format_lines(item, indent + 1))
            else:
                lines.append(f"{prefix}- {_format_scalar(item)}")
        return lines

    return [f"{prefix}{_format_scalar(value)}"]

def _add_section(elements: list, title: str, body: str, styles) -> None:
    elements.append(Paragraph(escape(title), styles["Heading2"]))
    elements.append(Spacer(1, 6))
    for line in body.strip().split("\n"):
        safe_line = escape(line)
        if line.startswith("  "):
            safe_line = f"&nbsp;&nbsp;{safe_line.lstrip()}"
        elements.append(Paragraph(safe_line, styles["BodyText"]))
        elements.append(Spacer(1, 3))
    elements.append(Spacer(1, 12))


def _build_sections(brand_data: dict) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    for key, title in SECTION_ORDER:
        section = brand_data.get(key)
        if section:
            body_lines = []
            intro = SECTION_INTROS.get(key)
            if intro:
                body_lines.append(intro)
                body_lines.append("")
            body_lines.extend(_format_lines(section))
            sections.append((title, "\n".join(body_lines)))

    extra_keys = [key for key in brand_data.keys() if key not in {name for name, _ in SECTION_ORDER}]
    for key in extra_keys:
        section = brand_data.get(key)
        if section:
            sections.append((_labelize(key), "\n".join(_format_lines(section))))

    return sections


def generate_pdf(project_id: str, brand_data: dict) -> str:
    """Create a brand kit PDF and return the file path."""
    filepath = EXPORT_DIR / f"{project_id}_brand_kit.pdf"

    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=A4,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="BrandTitle",
        fontSize=24,
        leading=30,
        textColor=HexColor("#1a1a2e"),
        spaceAfter=20,
        alignment=1,  # center
    ))
    styles.add(ParagraphStyle(
        name="BrandSubTitle",
        fontSize=12,
        leading=17,
        textColor=HexColor("#3f4c6b"),
        alignment=1,
        spaceAfter=14,
    ))
    styles.add(ParagraphStyle(
        name="SectionIntro",
        fontSize=10.5,
        leading=15,
        textColor=HexColor("#4b5563"),
        spaceAfter=6,
    ))

    elements: list = []

    # Title page
    elements.append(Spacer(1, 2 * inch))
    brand_name = brand_data.get("naming", {}).get("brand_name") or "Brand Kit"
    elements.append(Paragraph(f"🎨 {brand_name} – Brand Identity Kit", styles["BrandTitle"]))
    elements.append(Spacer(1, 0.5 * inch))
    elements.append(Paragraph("Client-Friendly Strategic Document", styles["BrandSubTitle"]))
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", styles["BrandSubTitle"]))

    tagline = brand_data.get("naming", {}).get("tagline", "")
    if tagline:
        elements.append(Paragraph(escape(tagline), styles["BodyText"]))

    summary_lines = _build_executive_summary(brand_data)
    if summary_lines:
        elements.append(Spacer(1, 0.35 * inch))
        elements.append(Paragraph("Executive Summary", styles["Heading2"]))
        elements.append(Spacer(1, 4))
        for line in summary_lines:
            elements.append(Paragraph(f"- {escape(line)}", styles["BodyText"]))
            elements.append(Spacer(1, 3))

    elements.append(PageBreak())

    # Sections
    for title, body in _build_sections(brand_data):
        _add_section(elements, title, body, styles)

    doc.build(elements)
    return str(filepath)


# ── DOCX Generation ──────────────────────────────────────────────────

def generate_docx(project_id: str, brand_data: dict) -> str:
    """Create a brand kit DOCX and return the file path."""
    filepath = EXPORT_DIR / f"{project_id}_brand_kit.docx"

    doc = Document()

    # Title
    brand_name = brand_data.get("naming", {}).get("brand_name") or "Brand Kit"
    title = doc.add_heading(f"{brand_name} – Brand Identity Kit", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    subtitle = doc.add_paragraph("Client-Friendly Strategic Document")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if subtitle.runs:
        subtitle.runs[0].font.size = Pt(11)
        subtitle.runs[0].font.color.rgb = RGBColor(90, 100, 125)

    generated = doc.add_paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}")
    generated.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if generated.runs:
        generated.runs[0].font.size = Pt(10)
        generated.runs[0].font.color.rgb = RGBColor(120, 130, 145)

    tagline = brand_data.get("naming", {}).get("tagline", "")
    if tagline:
        p = doc.add_paragraph(tagline)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.runs[0].font.size = Pt(14)
        p.runs[0].font.color.rgb = RGBColor(100, 100, 100)

    summary_lines = _build_executive_summary(brand_data)
    if summary_lines:
        doc.add_paragraph()
        doc.add_heading("Executive Summary", level=1)
        for line in summary_lines:
            doc.add_paragraph(line, style="List Bullet")

    doc.add_page_break()

    for title_text, content in _build_sections(brand_data):
        doc.add_heading(title_text, level=1)
        for line in content.split("\n"):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped == "-":
                continue
            if stripped.startswith("-"):
                doc.add_paragraph(stripped[1:].strip(), style="List Bullet")
            else:
                doc.add_paragraph(stripped)

    doc.save(str(filepath))
    return str(filepath)
